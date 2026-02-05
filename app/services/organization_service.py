from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID
from app.models import Organization, OrganizationMember, OrganizationMemberRole, User
from app.schemas import OrganizationCreate, OrganizationUpdate


class OrganizationService:
    """Service for organization management."""

    @staticmethod
    async def create_organization(
        db: AsyncSession,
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
        await db.commit()
        await db.refresh(org)
        
        # Add creator as admin
        member = OrganizationMember(
            user_id=owner_id,
            organization_id=org.id,
            role=OrganizationMemberRole.ADMIN,
        )
        db.add(member)
        await db.commit()
        
        return org

    @staticmethod
    async def get_organization(db: AsyncSession, org_id: UUID) -> Organization:
        """Get organization by ID."""
        stmt = select(Organization).where(Organization.id == org_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def update_organization(
        db: AsyncSession,
        org_id: UUID,
        org_update: OrganizationUpdate
    ) -> Organization:
        """Update organization."""
        stmt = select(Organization).where(Organization.id == org_id)
        result = await db.execute(stmt)
        org = result.scalar_one_or_none()
        
        if not org:
            raise ValueError("Organization not found")
        
        update_data = org_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(org, field, value)
        
        await db.commit()
        await db.refresh(org)
        return org

    @staticmethod
    async def get_user_organizations(db: AsyncSession, user_id: UUID) -> list[Organization]:
        """Get all organizations user is member of."""
        stmt = select(Organization).join(
            OrganizationMember
        ).where(
            OrganizationMember.user_id == user_id
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def add_member(
        db: AsyncSession,
        org_id: UUID,
        user_id: UUID,
        role: OrganizationMemberRole = OrganizationMemberRole.EDITOR
    ) -> OrganizationMember:
        """Add user to organization."""
        # Check if already member
        stmt = select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        )
        result = await db.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            raise ValueError("User is already a member of this organization")
        
        member = OrganizationMember(
            organization_id=org_id,
            user_id=user_id,
            role=role,
        )
        db.add(member)
        await db.commit()
        await db.refresh(member)
        return member

    @staticmethod
    async def remove_member(db: AsyncSession, org_id: UUID, user_id: UUID) -> None:
        """Remove user from organization."""
        stmt = select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        )
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        
        if not member:
            raise ValueError("User is not a member of this organization")
        
        await db.delete(member)
        await db.commit()

    @staticmethod
    async def update_member_role(
        db: AsyncSession,
        org_id: UUID,
        user_id: UUID,
        role: OrganizationMemberRole
    ) -> OrganizationMember:
        """Update user role in organization."""
        stmt = select(OrganizationMember).where(
            OrganizationMember.organization_id == org_id,
            OrganizationMember.user_id == user_id
        )
        result = await db.execute(stmt)
        member = result.scalar_one_or_none()
        
        if not member:
            raise ValueError("User is not a member of this organization")
        
        member.role = role
        await db.commit()
        await db.refresh(member)
        return member
