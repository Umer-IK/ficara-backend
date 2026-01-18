from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from pydantic import BaseModel
from typing import Optional, Dict
from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.project_permissions import check_project_access
from app.models import User, Project, ProjectType
from app.services import DecisionEngine, ArtifactNecessity
from app.schemas import ArtifactTypeEnum

router = APIRouter(prefix="/api/v1/projects", tags=["decision-engine"])


class DecideArtifactsRequest(BaseModel):
    """Request to decide which artifacts are needed."""
    requirements: Optional[str] = None


class ArtifactDecision(BaseModel):
    """Decision for a single artifact."""
    artifact_type: str
    necessity: str  # required, recommended, optional, not_needed
    description: Optional[str] = None


class DecideArtifactsResponse(BaseModel):
    """Response with artifact decisions."""
    artifacts: list[ArtifactDecision]
    generation_order: list[str]
    total_required: int
    total_recommended: int


@router.post("/{project_id}/decide-artifacts", response_model=DecideArtifactsResponse)
async def decide_artifacts(
    project_id: UUID,
    request: DecideArtifactsRequest,
    project: Project = Depends(check_project_access),
    db: Session = Depends(get_db)
):
    """
    Decide which artifacts are necessary for project based on type and requirements.
    
    Runs decision engine to determine:
    - Which artifacts are required/recommended/optional
    - Optimal order to generate them
    - Dependencies between artifacts
    """
    try:
        # Get existing artifacts for this project
        from app.models import Artifact
        existing = set(
            a.type for a in db.query(Artifact).filter(
                Artifact.project_id == project_id
            ).all()
        )

        # Run decision engine
        decisions = DecisionEngine.decide_artifacts(
            project_type=project.project_type,
            requirements=request.requirements or project.description or "",
            existing_artifacts=existing
        )

        # Get generation order
        order = DecisionEngine.get_artifact_generation_order(decisions)

        # Format response
        artifacts = []
        total_required = 0
        total_recommended = 0

        descriptions = {
            ArtifactTypeEnum.USER_STORIES: "User stories and acceptance criteria",
            ArtifactTypeEnum.DESIGN_CONTRACT: "Design system, branding, and UI guidelines",
            ArtifactTypeEnum.FRONTEND_DESIGN: "Page layouts, components, and user flows",
            ArtifactTypeEnum.BACKEND_DESIGN: "API contracts, database schema, and architecture",
            ArtifactTypeEnum.STACK_RECOMMENDATIONS: "Technology stack and library recommendations",
            ArtifactTypeEnum.STATE_MACHINE: "State transitions and workflow diagrams",
        }

        for artifact_type, necessity in decisions.items():
            if necessity != ArtifactNecessity.NOT_NEEDED:
                artifact = ArtifactDecision(
                    artifact_type=str(artifact_type),
                    necessity=necessity.value,
                    description=descriptions.get(artifact_type)
                )
                artifacts.append(artifact)

                if necessity == ArtifactNecessity.REQUIRED:
                    total_required += 1
                elif necessity == ArtifactNecessity.RECOMMENDED:
                    total_recommended += 1

        return DecideArtifactsResponse(
            artifacts=artifacts,
            generation_order=[str(a) for a in order],
            total_required=total_required,
            total_recommended=total_recommended
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Decision engine error: {str(e)}"
        )


@router.post("/{project_id}/validate-artifacts")
async def validate_artifacts(
    project_id: UUID,
    project: Project = Depends(check_project_access),
    db: Session = Depends(get_db)
):
    """
    Validate that all necessary artifacts exist and are complete.
    """
    try:
        from app.models import Artifact
        
        # Get all artifacts for project
        artifacts = {
            a.type: a.content
            for a in db.query(Artifact).filter(
                Artifact.project_id == project_id
            ).all()
        }

        # Validate
        is_valid, issues = DecisionEngine.validate_artifacts(
            artifacts,
            project.project_type
        )

        return {
            "is_valid": is_valid,
            "issues": issues,
            "artifacts_count": len(artifacts)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Validation error: {str(e)}"
        )


@router.post("/{project_id}/get-dependencies/{artifact_type}")
async def get_artifact_dependencies(
    project_id: UUID,
    artifact_type: str,
    project: Project = Depends(check_project_access),
):
    """
    Get dependencies for an artifact type.
    """
    try:
        if artifact_type not in [a.value for a in ArtifactTypeEnum]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid artifact type: {artifact_type}"
            )

        deps = DecisionEngine.get_artifact_dependencies(
            ArtifactTypeEnum(artifact_type)
        )

        return {
            "artifact_type": artifact_type,
            "dependencies": [str(d) for d in deps],
            "has_dependencies": len(deps) > 0
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)}"
        )


@router.post("/{project_id}/artifacts-to-regenerate")
async def get_artifacts_to_regenerate(
    project_id: UUID,
    change_data: Dict,
    project: Project = Depends(check_project_access),
    db: Session = Depends(get_db)
):
    """
    Determine which artifacts should be regenerated after project changes.
    
    Expected change_data:
    {
        "changed_fields": ["description"],
        "new_requirements": "Updated requirements text"
    }
    """
    try:
        from app.models import Artifact
        
        # Get existing artifacts
        artifacts = {
            a.type: a.content
            for a in db.query(Artifact).filter(
                Artifact.project_id == project_id
            ).all()
        }

        # Determine what needs regeneration
        regenerate = DecisionEngine.should_regenerate_artifacts(
            artifacts,
            change_data.get("new_requirements", ""),
            set(change_data.get("changed_fields", []))
        )

        return {
            "artifacts_to_regenerate": {
                str(k): v for k, v in regenerate.items()
            },
            "total_to_regenerate": sum(1 for v in regenerate.values() if v)
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Error: {str(e)}"
        )
