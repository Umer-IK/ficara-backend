from fastapi import HTTPException, status, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.models import User, Organization, OrganizationMember, OrganizationMemberRole
from app.config.database import get_db
from app.middleware.auth import get_current_user


async def check_org_access(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Organization:
    """Verify user has access to organization."""
    org = db.query(Organization).filter(Organization.id == org_id).first()
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check if user is member of organization
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user.id,
        OrganizationMember.organization_id == org_id
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You don't have access to this organization"
        )
    
    return org


async def check_org_admin(
    org_id: UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
) -> Organization:
    """Verify user is admin of organization."""
    org = db.query(Organization).filter(Organization.id == org_id).first()
    
    if not org:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Organization not found"
        )
    
    # Check if user is admin of organization
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == user.id,
        OrganizationMember.organization_id == org_id,
        OrganizationMember.role == OrganizationMemberRole.ADMIN
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be an organization admin to perform this action"
        )
    
    return org
