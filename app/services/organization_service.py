from sqlalchemy.orm import Session
from uuid import UUID
from app.models import Organization, OrganizationMember, OrganizationMemberRole, User
from app.schemas import OrganizationCreate, OrganizationUpdate


class OrganizationService:
    """Service for organization management."""

    @staticmethod
    def create_organization(
        db: Session,
        org_create: OrganizationCreate,
        owner_id: UUID
    ) -> Organization:
        """Create a new organization."""
        org = Organization(
            name=org_create.name,
            description=org_create.description,
            logo_url=org_create.logo_url,
        )
        db.add(org)
        db.commit()
        db.refresh(org)
        
        # Add creator as admin
        member = OrganizationMember(
            user_id=owner_id,
            organization_id=org.id,
            role=OrganizationMemberRole.ADMIN,
        )
        db.add(member)
        db.commit()
        
        return org

    @staticmethod
    def get_organization(db: Session, org_id: UUID) -> Organization:
        """Get organization by ID."""
        return db.query(Organization).filter(Organization.id == org_id).first()

    @staticmethod
    def update_organization(
        db: Session,
        org_id: UUID,
        org_update: OrganizationUpdate
    ) -> Organization:
        """Update organization."""
        org = db.query(Organization).filter(Organization.id == org_id).first()
        
        if not org:
            raise ValueError("Organization not found")
        
        update_data = org_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(org, field, value)
        
        db.commit()
        db.refresh(org)
        return org

    @staticmethod
    def get_user_organizations(db: Session, user_id: UUID) -> list[Organization]:
        """Get all organizations user is member of."""
        organizations = db.query(Organization).join(
            OrganizationMember
        ).filter(
            OrganizationMember.user_id == user_id
        ).all()
        return organizations

    @staticmethod
    def add_member(
        db: Session,
        org_id: UUID,
        user_id: UUID,
        role: OrganizationMemberRole = OrganizationMemberRole.EDITOR
    ) -> OrganizationMember:
        """Add user to organization."""
        # Check if already member
        existing = db.query(OrganizationMember).filter(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        ).first()
        
        if existing:
            raise ValueError("User is already a member of this organization")
        
        member = OrganizationMember(
            organization_id=org_id,
            user_id=user_id,
            role=role,
        )
        db.add(member)
        db.commit()
        db.refresh(member)
        return member

    @staticmethod
    def remove_member(db: Session, org_id: UUID, user_id: UUID) -> None:
        """Remove user from organization."""
        member = db.query(OrganizationMember).filter(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        ).first()
        
        if not member:
            raise ValueError("User is not a member of this organization")
        
        db.delete(member)
        db.commit()

    @staticmethod
    def update_member_role(
        db: Session,
        org_id: UUID,
        user_id: UUID,
        role: OrganizationMemberRole
    ) -> OrganizationMember:
        """Update user role in organization."""
        member = db.query(OrganizationMember).filter(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        ).first()
        
        if not member:
            raise ValueError("User is not a member of this organization")
        
        member.role = role
        db.commit()
        db.refresh(member)
        return member
