from fastapi import HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from app.models import User, Project, OrganizationMember, OrganizationMemberRole
from app.config.database import get_db
from app.middleware.auth import get_current_user


async def check_project_access(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Project:
    """Verify user has access to project."""
    stmt = select(Project).where(Project.id == project_id)
    result = await db.execute(stmt)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Owner can always access
    if project.owner_id == user.id:
        return project
    
    # Check org access if it's an org project
    if project.organization_id:
        stmt = select(OrganizationMember).where(
            OrganizationMember.user_id == user.id,
            OrganizationMember.organization_id == project.organization_id
        )
        result = await db.execute(stmt)
        membership = result.scalar_one_or_none()
        
        if membership:
            return project
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You don't have access to this project"
    )


async def check_project_edit(
    project_id: UUID,
    user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
) -> Project:
    """Verify user can edit project."""
    stmt = select(Project).where(Project.id == project_id)
    result = await db.execute(stmt)
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found"
        )
    
    # Owner can always edit
    if project.owner_id == user.id:
        return project
    
    # Org admin can edit org projects
    if project.organization_id:
        stmt = select(OrganizationMember).where(
            OrganizationMember.user_id == user.id,
            OrganizationMember.organization_id == project.organization_id,
            OrganizationMember.role == OrganizationMemberRole.ADMIN
        )
        result = await db.execute(stmt)
        membership = result.scalar_one_or_none()
        
        if membership:
            return project
    
    raise HTTPException(
        status_code=status.HTTP_403_FORBIDDEN,
        detail="You don't have permission to edit this project"
    )
