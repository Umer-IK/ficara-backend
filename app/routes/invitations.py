"""
Organization Invitation Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, EmailStr
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.models import User
from app.routes.auth import get_current_user
from app.config.database import get_db
from app.services.organization_invitation_service import OrganizationInvitationService

router = APIRouter(prefix="/organizations", tags=["Invitations"])


class InviteRequest(BaseModel):
    email: EmailStr


@router.post("/{org_id}/invitations/send")
async def send_invitation(
    org_id: UUID,
    data: InviteRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Send organization invitation"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    if not current_user.is_org_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.send_invitation(
            org_id, data.email, current_user.id
        )
        
        return {
            "success": True,
            "invitation_id": str(invitation.id),
            "email": invitation.invited_email,
            "expires_at": invitation.expires_at.isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/{org_id}/invitations")
async def list_invitations(
    org_id: UUID,
    status: str = Query(None),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """List organization invitations"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    if not current_user.is_org_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        service = OrganizationInvitationService(db)
        result = await service.get_organization_invitations(
            org_id, status=status, limit=limit, offset=offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/invitations/{invitation_id}/accept")
async def accept_invitation(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Accept invitation and join organization"""
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.accept_invitation(invitation_id, current_user.id)
        
        return {
            "success": True,
            "organization_id": str(invitation.organization_id)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/invitations/{invitation_id}/resend")
async def resend_invitation(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Resend invitation"""
    
    try:
        from app.models import OrganizationInvitation
        
        invitation = await db.query(OrganizationInvitation).filter(
            OrganizationInvitation.id == invitation_id
        ).first()
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        if str(invitation.organization_id) != str(current_user.organization_id):
            raise HTTPException(status_code=403, detail="Not your organization")
        
        if not current_user.is_org_admin:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        service = OrganizationInvitationService(db)
        invitation = await service.resend_invitation(invitation_id)
        
        return {
            "success": True,
            "expires_at": invitation.expires_at.isoformat()
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.delete("/invitations/{invitation_id}")
async def revoke_invitation(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Revoke invitation"""
    
    try:
        from app.models import OrganizationInvitation
        
        invitation = await db.query(OrganizationInvitation).filter(
            OrganizationInvitation.id == invitation_id
        ).first()
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        if str(invitation.organization_id) != str(current_user.organization_id):
            raise HTTPException(status_code=403, detail="Not your organization")
        
        if not current_user.is_org_admin:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        service = OrganizationInvitationService(db)
        await service.revoke_invitation(invitation_id)
        
        return {"success": True}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/invitations/{invitation_id}")
async def get_invitation_status(
    invitation_id: UUID,
    db: AsyncSession = Depends(get_db)
):
    """Get invitation status (public - no auth required for checking)"""
    
    from app.models import OrganizationInvitation
    
    invitation = await db.query(OrganizationInvitation).filter(
        OrganizationInvitation.id == invitation_id
    ).first()
    
    if not invitation:
        raise HTTPException(status_code=404, detail="Invitation not found")
    
    return {
        "id": str(invitation.id),
        "email": invitation.invited_email,
        "status": invitation.status,
        "expires_at": invitation.expires_at.isoformat(),
        "created_at": invitation.created_at.isoformat()
    }
