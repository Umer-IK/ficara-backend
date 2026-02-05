from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, delete as sql_delete
from uuid import UUID
from app.config.database import get_db
from app.middleware.project_permissions import check_project_edit
from app.schemas import ArtifactCreate, ArtifactUpdate, ArtifactResponse, ArtifactVersionResponse
from app.models import Project, Artifact, ArtifactVersion

router = APIRouter(prefix="/api/v1/projects", tags=["artifacts"])


@router.post("/{project_id}/artifacts", response_model=ArtifactResponse)
async def create_artifact(
    project_id: UUID,
    artifact_data: ArtifactCreate,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Create a new artifact (owner or org admin only)."""
    try:
        artifact = Artifact(
            project_id=project_id,
            feature_id=artifact_data.feature_id,
            type=artifact_data.type,
            content=artifact_data.content,
            summary=artifact_data.summary,
            status="draft",
            version=1,
            created_by="user",
        )
        db.add(artifact)
        await db.commit()
        await db.refresh(artifact)
        return ArtifactResponse.model_validate(artifact)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{project_id}/artifacts", response_model=list[ArtifactResponse])
async def get_project_artifacts(
    project_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get all artifacts in project."""
    stmt = select(Artifact).where(Artifact.project_id == project_id)
    result = await db.execute(stmt)
    artifacts = result.scalars().all()
    return [ArtifactResponse.model_validate(a) for a in artifacts]


@router.get("/{project_id}/artifacts/{artifact_id}", response_model=ArtifactResponse)
async def get_artifact(
    project_id: UUID,
    artifact_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get artifact by ID."""
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    return ArtifactResponse.model_validate(artifact)


@router.patch("/{project_id}/artifacts/{artifact_id}", response_model=ArtifactResponse)
async def update_artifact(
    project_id: UUID,
    artifact_id: UUID,
    artifact_data: ArtifactUpdate,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Update artifact (creates new version, owner or org admin only)."""
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    try:
        # Save current version before updating
        old_version = ArtifactVersion(
            artifact_id=artifact_id,
            version=artifact.version,
            content=artifact.content,
            summary=artifact.summary,
            created_by=artifact.created_by,
        )
        db.add(old_version)
        
        # Update artifact
        update_data = artifact_data.model_dump(exclude_unset=True)
        artifact.version += 1
        
        for field, value in update_data.items():
            setattr(artifact, field, value)
        
        await db.commit()
        await db.refresh(artifact)
        return ArtifactResponse.model_validate(artifact)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{project_id}/artifacts/{artifact_id}/versions", response_model=list[ArtifactVersionResponse])
async def get_artifact_versions(
    project_id: UUID,
    artifact_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get all versions of an artifact."""
    # Verify artifact exists and belongs to project
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    stmt = select(ArtifactVersion).where(
        ArtifactVersion.artifact_id == artifact_id
    ).order_by(ArtifactVersion.version)
    result = await db.execute(stmt)
    versions = result.scalars().all()
    
    return [ArtifactVersionResponse.model_validate(v) for v in versions]


@router.get("/{project_id}/artifacts/{artifact_id}/versions/{version}", response_model=ArtifactVersionResponse)
async def get_artifact_version(
    project_id: UUID,
    artifact_id: UUID,
    version: int,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get specific version of artifact."""
    # Verify artifact exists and belongs to project
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    stmt = select(ArtifactVersion).where(
        ArtifactVersion.artifact_id == artifact_id,
        ArtifactVersion.version == version
    )
    result = await db.execute(stmt)
    artifact_version = result.scalar_one_or_none()
    
    if not artifact_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version} not found"
        )
    
    return ArtifactVersionResponse.model_validate(artifact_version)


@router.post("/{project_id}/artifacts/{artifact_id}/revert/{version}", response_model=ArtifactResponse)
async def revert_artifact(
    project_id: UUID,
    artifact_id: UUID,
    version: int,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Revert artifact to previous version (owner or org admin only)."""
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    stmt = select(ArtifactVersion).where(
        ArtifactVersion.artifact_id == artifact_id,
        ArtifactVersion.version == version
    )
    result = await db.execute(stmt)
    artifact_version = result.scalar_one_or_none()
    
    if not artifact_version:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Version {version} not found"
        )
    
    try:
        # Save current version before reverting
        old_version = ArtifactVersion(
            artifact_id=artifact_id,
            version=artifact.version,
            content=artifact.content,
            summary=artifact.summary,
            created_by=artifact.created_by,
        )
        db.add(old_version)
        
        # Revert to old version
        artifact.version += 1
        artifact.content = artifact_version.content
        artifact.summary = artifact_version.summary
        
        await db.commit()
        await db.refresh(artifact)
        return ArtifactResponse.model_validate(artifact)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{project_id}/artifacts/{artifact_id}")
async def delete_artifact(
    project_id: UUID,
    artifact_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Delete artifact (owner or org admin only)."""
    stmt = select(Artifact).where(
        Artifact.id == artifact_id,
        Artifact.project_id == project_id
    )
    result = await db.execute(stmt)
    artifact = result.scalar_one_or_none()
    
    if not artifact:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Artifact not found"
        )
    
    try:
        # Delete all versions first
        stmt = sql_delete(ArtifactVersion).where(
            ArtifactVersion.artifact_id == artifact_id
        )
        await db.execute(stmt)
        
        # Delete the artifact
        await db.delete(artifact)
        await db.commit()
        return {"message": "Artifact deleted successfully"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
