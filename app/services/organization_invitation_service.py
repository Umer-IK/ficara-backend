"""
Organization Invitation System
Handles org invitations with 7-day expiry and automatic org joining
"""

from datetime import datetime, timedelta
from typing import Any, Dict, Optional
from uuid import UUID, uuid4
from enum import Enum

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Index, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID


class InvitationStatus(str, Enum):
    """Status of an organization invitation"""
    PENDING = "pending"
    ACCEPTED = "accepted"
    EXPIRED = "expired"
    REVOKED = "revoked"


class OrganizationInvitation:
    """Organization invitation record"""
    
    __tablename__ = "organization_invitations"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=uuid4)
    organization_id: UUID = Column(PG_UUID, ForeignKey("organizations.id"), nullable=False)
    invited_email: str = Column(String(255), nullable=False)  # Email being invited
    invited_by_user_id: UUID = Column(PG_UUID, ForeignKey("users.id"), nullable=False)  # Who sent invite
    
    # Expiration & Status
    expires_at: datetime = Column(DateTime, nullable=False)  # 7 days from creation
    status: str = Column(String(20), default=InvitationStatus.PENDING.value)  # pending, accepted, expired, revoked
    
    # Acceptance
    accepted_by_user_id: Optional[UUID] = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    accepted_at: Optional[datetime] = Column(DateTime, nullable=True)
    
    # Tracking
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Constraints & Indexes
    __table_args__ = (
        UniqueConstraint('organization_id', 'invited_email', 'status', name='uq_org_email_pending'),
        Index('idx_org_invitations', 'organization_id', 'status'),
        Index('idx_email_status', 'invited_email', 'status'),
        Index('idx_expires_at', 'expires_at'),
    )


# ============================================================================
# INVITATION SERVICE
# ============================================================================

class OrganizationInvitationService:
    """Service to manage organization invitations"""
    
    INVITATION_EXPIRY_DAYS = 7
    
    def __init__(self, db_session):
        self.db = db_session
    
    async def send_invitation(
        self,
        organization_id: UUID,
        invited_email: str,
        invited_by_user_id: UUID
    ) -> OrganizationInvitation:
        """
        Send an invitation to join organization
        
        Returns: InvitationCreate with invitation details for email
        """
        
        from app.models import Organization, User
        
        # Validate organization exists
        org = await self.db.query(Organization).filter(
            Organization.id == organization_id
        ).first()
        
        if not org:
            raise ValueError(f"Organization {organization_id} not found")
        
        # Validate inviter is org admin
        inviter = await self.db.query(User).filter(
            User.id == invited_by_user_id
        ).first()
        
        if not inviter or inviter.organization_id != organization_id or not inviter.is_org_admin:
            raise ValueError("Only organization admins can send invitations")
        
        # Check if invitation already exists (and is still pending)
        existing = await self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.organization_id == organization_id,
            OrganizationInvitation.invited_email == invited_email.lower(),
            OrganizationInvitation.status == InvitationStatus.PENDING.value
        ).first()
        
        if existing:
            # Update expiry (allow resend)
            existing.expires_at = datetime.utcnow() + timedelta(days=self.INVITATION_EXPIRY_DAYS)
            existing.updated_at = datetime.utcnow()
            await self.db.commit()
            return existing
        
        # Create new invitation
        invitation = OrganizationInvitation(
            organization_id=organization_id,
            invited_email=invited_email.lower(),
            invited_by_user_id=invited_by_user_id,
            expires_at=datetime.utcnow() + timedelta(days=self.INVITATION_EXPIRY_DAYS),
            status=InvitationStatus.PENDING.value
        )
        
        self.db.add(invitation)
        await self.db.commit()
        
        return invitation
    
    async def resend_invitation(
        self,
        invitation_id: UUID
    ) -> OrganizationInvitation:
        """Resend an invitation (extend expiry)"""
        
        invitation = await self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.id == invitation_id
        ).first()
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        if invitation.status != InvitationStatus.PENDING.value:
            raise ValueError(f"Cannot resend invitation with status: {invitation.status}")
        
        # Extend expiry
        invitation.expires_at = datetime.utcnow() + timedelta(days=self.INVITATION_EXPIRY_DAYS)
        invitation.updated_at = datetime.utcnow()
        await self.db.commit()
        
        return invitation
    
    async def accept_invitation(
        self,
        invitation_id: UUID,
        user_id: UUID
    ) -> OrganizationInvitation:
        """
        Accept an invitation and add user to organization
        
        Called when:
        1. User clicks invite link (already has account)
        2. User signs up with invited email (new account)
        """
        
        from app.models import User, Organization, OrganizationMember
        
        invitation = await self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.id == invitation_id
        ).first()
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        # Check expiry
        if datetime.utcnow() > invitation.expires_at:
            invitation.status = InvitationStatus.EXPIRED.value
            await self.db.commit()
            raise ValueError("Invitation has expired")
        
        # Verify email matches
        user = await self.db.query(User).filter(User.id == user_id).first()
        if not user:
            raise ValueError("User not found")
        
        if user.email.lower() != invitation.invited_email.lower():
            raise ValueError(
                f"Invitation email ({invitation.invited_email}) does not match user email ({user.email})"
            )
        
        # Check if already member
        org = await self.db.query(Organization).filter(
            Organization.id == invitation.organization_id
        ).first()
        
        # Add user to organization
        user.organization_id = invitation.organization_id
        user.role = "member"  # Default role
        user.is_org_admin = False
        
        # Update invitation status
        invitation.status = InvitationStatus.ACCEPTED.value
        invitation.accepted_by_user_id = user_id
        invitation.accepted_at = datetime.utcnow()
        invitation.updated_at = datetime.utcnow()
        
        self.db.add(user)
        await self.db.commit()
        
        return invitation
    
    async def get_organization_invitations(
        self,
        organization_id: UUID,
        status: Optional[str] = None,
        limit: int = 50,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get all invitations for an organization"""
        
        query = self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.organization_id == organization_id
        )
        
        if status:
            query = query.filter(OrganizationInvitation.status == status)
        
        total = await query.count()
        invitations = await query.order_by(
            OrganizationInvitation.created_at.desc()
        ).limit(limit).offset(offset).all()
        
        return {
            "total": total,
            "count": len(invitations),
            "offset": offset,
            "invitations": [
                {
                    "id": str(inv.id),
                    "email": inv.invited_email,
                    "status": inv.status,
                    "expires_at": inv.expires_at.isoformat(),
                    "accepted_at": inv.accepted_at.isoformat() if inv.accepted_at else None,
                    "invited_by": inv.invited_by_user_id,
                    "created_at": inv.created_at.isoformat()
                }
                for inv in invitations
            ]
        }
    
    async def revoke_invitation(
        self,
        invitation_id: UUID
    ) -> OrganizationInvitation:
        """Revoke a pending invitation"""
        
        invitation = await self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.id == invitation_id
        ).first()
        
        if not invitation:
            raise ValueError("Invitation not found")
        
        if invitation.status != InvitationStatus.PENDING.value:
            raise ValueError(f"Cannot revoke invitation with status: {invitation.status}")
        
        invitation.status = InvitationStatus.REVOKED.value
        invitation.updated_at = datetime.utcnow()
        await self.db.commit()
        
        return invitation
    
    async def cleanup_expired_invitations(self):
        """
        Background job to mark expired invitations
        Run periodically (e.g., daily)
        """
        
        now = datetime.utcnow()
        
        expired = await self.db.query(OrganizationInvitation).filter(
            OrganizationInvitation.status == InvitationStatus.PENDING.value,
            OrganizationInvitation.expires_at <= now
        ).all()
        
        for invitation in expired:
            invitation.status = InvitationStatus.EXPIRED.value
            invitation.updated_at = now
        
        await self.db.commit()
        
        return len(expired)
