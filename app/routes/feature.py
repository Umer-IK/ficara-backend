from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.project_permissions import check_project_edit
from app.services import ProjectService
from app.schemas import FeatureCreate, FeatureUpdate, FeatureResponse
from app.models import User, Project, Feature

router = APIRouter(prefix="/api/v1/projects", tags=["features"])


@router.post("/{project_id}/features", response_model=FeatureResponse)
async def create_feature(
    project_id: UUID,
    feature_data: FeatureCreate,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Create a new feature in project (owner or org admin only)."""
    try:
        feature = Feature(
            project_id=project_id,
            name=feature_data.name,
            description=feature_data.description,
            status="experimental",
        )
        db.add(feature)
        await db.commit()
        await db.refresh(feature)
        return FeatureResponse.model_validate(feature)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/{project_id}/features", response_model=list[FeatureResponse])
async def get_project_features(
    project_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get all features in project."""
    stmt = select(Feature).where(Feature.project_id == project_id)
    result = await db.execute(stmt)
    features = result.scalars().all()
    return [FeatureResponse.model_validate(f) for f in features]


@router.get("/{project_id}/features/{feature_id}", response_model=FeatureResponse)
async def get_feature(
    project_id: UUID,
    feature_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Get feature by ID."""
    stmt = select(Feature).where(
        Feature.id == feature_id,
        Feature.project_id == project_id
    )
    result = await db.execute(stmt)
    feature = result.scalar_one_or_none()
    
    if not feature:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature not found"
        )
    
    return FeatureResponse.model_validate(feature)


@router.patch("/{project_id}/features/{feature_id}", response_model=FeatureResponse)
async def update_feature(
    project_id: UUID,
    feature_id: UUID,
    feature_data: FeatureUpdate,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Update feature (owner or org admin only)."""
    stmt = select(Feature).where(
        Feature.id == feature_id,
        Feature.project_id == project_id
    )
    result = await db.execute(stmt)
    feature = result.scalar_one_or_none()
    
    if not feature:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature not found"
        )
    
    try:
        update_data = feature_data.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(feature, field, value)
        
        await db.commit()
        await db.refresh(feature)
        return FeatureResponse.model_validate(feature)
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{project_id}/features/{feature_id}")
async def delete_feature(
    project_id: UUID,
    feature_id: UUID,
    project: Project = Depends(check_project_edit),
    db: AsyncSession = Depends(get_db)
):
    """Delete feature (owner or org admin only)."""
    stmt = select(Feature).where(
        Feature.id == feature_id,
        Feature.project_id == project_id
    )
    result = await db.execute(stmt)
    feature = result.scalar_one_or_none()
    
    if not feature:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Feature not found"
        )
    
    try:
        await db.delete(feature)
        await db.commit()
        return {"message": "Feature deleted successfully"}
    except Exception as e:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
