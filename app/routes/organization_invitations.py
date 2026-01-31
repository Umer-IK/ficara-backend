"""
Organization Invitation API Routes
"""

from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.models import User
from app.routes.auth import get_current_user
from app.config.database import get_db
from app.services.organization_invitation_service import OrganizationInvitationService
from app.services.email_service import send_invitation_email

router = APIRouter(prefix="/organizations", tags=["Organization Invitations"])


@router.post("/{org_id}/invitations/send")
async def send_invitation(
    org_id: UUID,
    email: str,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Send invitation to join organization"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    if not current_user.is_org_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.send_invitation(org_id, email, current_user.id)
        
        # Send email asynchronously
        await send_invitation_email(
            email=invitation.invited_email,
            org_name=current_user.organization.name,
            invitation_id=str(invitation.id),
            expires_at=invitation.expires_at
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
async def get_invitations(
    org_id: UUID,
    status: str = Query(None, regex="^(pending|accepted|expired|revoked)$"),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get organization's invitations"""
    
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


@router.post("/invitations/{invitation_id}/resend")
async def resend_invitation(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Resend an invitation (extend expiry)"""
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.resend_invitation(invitation_id)
        
        # Verify user has permission
        if str(invitation.organization_id) != str(current_user.organization_id):
            raise HTTPException(status_code=403, detail="Not your organization")
        
        # Resend email
        await send_invitation_email(
            email=invitation.invited_email,
            org_name=current_user.organization.name,
            invitation_id=str(invitation.id),
            expires_at=invitation.expires_at
        )
        
        return {
            "success": True,
            "message": "Invitation resent",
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
    """Revoke a pending invitation"""
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.revoke_invitation(invitation_id)
        
        if str(invitation.organization_id) != str(current_user.organization_id):
            raise HTTPException(status_code=403, detail="Not your organization")
        
        if not current_user.is_org_admin:
            raise HTTPException(status_code=403, detail="Admin access required")
        
        return {"success": True, "message": "Invitation revoked"}
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/invitations/{invitation_id}/accept")
async def accept_invitation(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Accept an invitation and join organization"""
    
    try:
        service = OrganizationInvitationService(db)
        invitation = await service.accept_invitation(invitation_id, current_user.id)
        
        return {
            "success": True,
            "message": "Successfully joined organization",
            "organization_id": str(invitation.organization_id)
        }
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/invitations/{invitation_id}")
async def get_invitation_status(
    invitation_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get invitation status"""
    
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
        "organization_id": str(invitation.organization_id),
        "expires_at": invitation.expires_at.isoformat(),
        "accepted_at": invitation.accepted_at.isoformat() if invitation.accepted_at else None,
        "created_at": invitation.created_at.isoformat()
    }
