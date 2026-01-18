from fastapi import APIRouter, HTTPException, status, Depends, BackgroundTasks
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from uuid import UUID
from pydantic import BaseModel
from typing import Optional, List
import json
from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.project_permissions import check_project_access
from app.models import User, Project, Artifact, ArtifactStatus
from app.services import OrchestrationService, OrchestrationPlan, AgentExecutionResult
from app.schemas import ArtifactTypeEnum

router = APIRouter(prefix="/api/v1/projects", tags=["orchestration"])


class GenerateArtifactsRequest(BaseModel):
    """Request to generate artifacts for project."""
    use_mock: bool = True  # Use mock agents for demo
    include_recommended: bool = True  # Include recommended artifacts


class ExecutionResultResponse(BaseModel):
    """Response for single agent execution."""
    artifact_type: str
    agent_role: str
    status: str
    tokens_used: int
    cost_estimate: float
    duration_seconds: Optional[float]
    error: Optional[str] = None


class GenerateArtifactsResponse(BaseModel):
    """Response from generate artifacts endpoint."""
    project_id: str
    status: str
    plan: dict
    results: List[ExecutionResultResponse]
    summary: dict


@router.post("/{project_id}/generate-artifacts", response_model=GenerateArtifactsResponse)
async def generate_artifacts(
    project_id: UUID,
    request: GenerateArtifactsRequest,
    project: Project = Depends(check_project_access),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Generate artifacts for a project using orchestration service.

    This endpoint:
    1. Decides which artifacts are necessary
    2. Creates execution plan
    3. Runs agents in dependency order
    4. Saves artifacts to database
    5. Returns results and summary
    """
    try:
        # Get existing artifacts
        existing_artifacts = {
            a.type for a in db.query(Artifact).filter(
                Artifact.project_id == project_id
            ).all()
        }

        # Create orchestration plan
        plan = OrchestrationService.create_orchestration_plan(
            project_id=project_id,
            project_type=project.project_type,
            requirements=project.description or "",
            existing_artifacts=existing_artifacts,
            use_mock=request.use_mock
        )

        # Execute plan
        results = await OrchestrationService.execute_plan(
            plan=plan,
            db=db,
            user_id=current_user.id,
            org_id=project.organization_id,
            use_mock=request.use_mock,
            requirements=project.description or "",
        )

        # Save artifacts to database
        saved_count = 0
        for result in results:
            if result.content:
                # Check if artifact already exists
                existing = db.query(Artifact).filter(
                    Artifact.project_id == project_id,
                    Artifact.type == result.artifact_type,
                    Artifact.feature_id.is_(None)  # Project-level artifact
                ).first()

                if existing:
                    # Update existing artifact
                    existing.version += 1
                    existing.content = json.loads(result.content)
                    existing.status = ArtifactStatus.ACCEPTED
                else:
                    # Create new artifact
                    artifact = Artifact(
                        project_id=project_id,
                        type=result.artifact_type,
                        status=ArtifactStatus.ACCEPTED,
                        content=json.loads(result.content),
                        created_by=f"{result.agent_role.value}_agent"
                    )
                    db.add(artifact)
                saved_count += 1

        db.commit()

        # Format results
        formatted_results = [
            ExecutionResultResponse(
                artifact_type=str(r.artifact_type),
                agent_role=r.agent_role.value,
                status=r.status.value,
                tokens_used=r.tokens_used,
                cost_estimate=r.cost_estimate,
                duration_seconds=r.duration_seconds,
                error=r.error
            )
            for r in results
        ]

        # Get summary
        summary = OrchestrationService.get_execution_summary(results)

        return GenerateArtifactsResponse(
            project_id=str(project_id),
            status="completed",
            plan={
                "total_artifacts": plan.total_artifacts,
                "execution_order": [str(a) for a in plan.execution_order],
                "dependencies": {
                    str(k): [str(v) for v in vs]
                    for k, vs in plan.dependencies.items()
                }
            },
            results=formatted_results,
            summary=summary
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Orchestration error: {str(e)}"
        )


@router.post("/{project_id}/plan-artifacts")
async def plan_artifacts(
    project_id: UUID,
    project: Project = Depends(check_project_access),
    db: Session = Depends(get_db)
):
    """
    Create execution plan without running agents.
    Useful for previewing what will be generated.
    """
    try:
        existing_artifacts = {
            a.type for a in db.query(Artifact).filter(
                Artifact.project_id == project_id
            ).all()
        }

        plan = OrchestrationService.create_orchestration_plan(
            project_id=project_id,
            project_type=project.project_type,
            requirements=project.description or "",
            existing_artifacts=existing_artifacts,
        )

        return {
            "project_id": str(project_id),
            "project_type": str(project.project_type),
            "total_artifacts": plan.total_artifacts,
            "execution_order": [str(a) for a in plan.execution_order],
            "dependencies": {
                str(k): [str(v) for v in vs]
                for k, vs in plan.dependencies.items()
            },
            "existing_artifacts": [str(a) for a in existing_artifacts]
        }
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Planning error: {str(e)}"
        )


@router.post("/{project_id}/regenerate-artifact/{artifact_type}")
async def regenerate_artifact(
    project_id: UUID,
    artifact_type: str,
    project: Project = Depends(check_project_access),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """
    Regenerate a single artifact using orchestration service.
    """
    try:
        # Validate artifact type
        if artifact_type not in [a.value for a in ArtifactTypeEnum]:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid artifact type: {artifact_type}"
            )

        artifact_enum = ArtifactTypeEnum(artifact_type)

        # Get existing artifacts for context
        existing_artifacts = {}
        for a in db.query(Artifact).filter(
            Artifact.project_id == project_id
        ).all():
            if a.type != artifact_enum:
                existing_artifacts[a.type] = a.content

        # Execute single agent
        result = await OrchestrationService._execute_agent(
            artifact_type=artifact_enum,
            db=db,
            user_id=current_user.id,
            org_id=project.organization_id,
            use_mock=True,  # Default to mock for now
            requirements=project.description or "",
            existing_artifacts=existing_artifacts
        )

        if result.content:
            # Save artifact
            existing = db.query(Artifact).filter(
                Artifact.project_id == project_id,
                Artifact.type == artifact_enum
            ).first()

            if existing:
                existing.version += 1
                existing.content = json.loads(result.content)
            else:
                artifact = Artifact(
                    project_id=project_id,
                    type=artifact_enum,
                    content=json.loads(result.content),
                    created_by=f"{result.agent_role.value}_agent"
                )
                db.add(artifact)

            db.commit()

        return ExecutionResultResponse(
            artifact_type=str(result.artifact_type),
            agent_role=result.agent_role.value,
            status=result.status.value,
            tokens_used=result.tokens_used,
            cost_estimate=result.cost_estimate,
            duration_seconds=result.duration_seconds,
            error=result.error
        )

    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Regeneration error: {str(e)}"
        )
