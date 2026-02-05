from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from uuid import UUID
from app.models import Project, ProjectType, User
from app.schemas import ProjectCreate, ProjectUpdate


class ProjectService:
    """Service for project management."""

    @staticmethod
    async def create_project(
        db: AsyncSession,
        project_create: ProjectCreate,
        owner_id: UUID,
        org_id: UUID = None
    ) -> Project:
        """Create a new project."""
        project = Project(
            name=project_create.name,
            description=project_create.description,
            owner_id=owner_id,
            organization_id=org_id,
            project_type=project_create.project_type,
            status="active",
        )
        db.add(project)
        await db.commit()
        await db.refresh(project)
        return project

    @staticmethod
    async def get_project(db: AsyncSession, project_id: UUID) -> Project:
        """Get project by ID."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_projects(db: AsyncSession, user_id: UUID) -> list[Project]:
        """Get all projects owned by user (personal projects)."""
        stmt = select(Project).where(
            Project.owner_id == user_id,
            Project.organization_id.is_(None)
        )
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_org_projects(db: AsyncSession, org_id: UUID) -> list[Project]:
        """Get all projects in organization."""
        stmt = select(Project).where(Project.organization_id == org_id)
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def get_all_accessible_projects(
        db: AsyncSession,
        user_id: UUID,
        org_ids: list[UUID] = None
    ) -> list[Project]:
        """Get all projects user can access (personal + org projects)."""
        # Build conditions
        conditions = []
        
        # Personal projects (owned by user, no organization)
        personal_condition = (Project.owner_id == user_id) & (Project.organization_id.is_(None))
        conditions.append(personal_condition)
        
        # Organization projects user is member of
        if org_ids:
            org_condition = Project.organization_id.in_(org_ids)
            conditions.append(org_condition)
        
        # Combine with OR
        stmt = select(Project).where(or_(*conditions))
        result = await db.execute(stmt)
        return list(result.scalars().all())

    @staticmethod
    async def update_project(
        db: AsyncSession,
        project_id: UUID,
        project_update: ProjectUpdate
    ) -> Project:
        """Update project."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()
        
        if not project:
            raise ValueError("Project not found")
        
        update_data = project_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)
        
        await db.commit()
        await db.refresh(project)
        return project

    @staticmethod
    async def delete_project(db: AsyncSession, project_id: UUID) -> None:
        """Delete project (soft delete - mark as deleted)."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()
        
        if not project:
            raise ValueError("Project not found")
        
        project.status = "deleted"
        await db.commit()

    @staticmethod
    async def archive_project(db: AsyncSession, project_id: UUID) -> Project:
        """Archive project."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()
        
        if not project:
            raise ValueError("Project not found")
        
        project.status = "archived"
        await db.commit()
        await db.refresh(project)
        return project

    @staticmethod
    async def can_access_project(
        db: AsyncSession,
        user_id: UUID,
        project_id: UUID,
        org_ids: list[UUID] = None
    ) -> bool:
        """Check if user can access project."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()
        
        if not project:
            return False
        
        # Owner can always access
        if project.owner_id == user_id:
            return True
        
        # Check org access if it's an org project
        if project.organization_id and org_ids:
            return project.organization_id in org_ids
        
        return False

    @staticmethod
    async def can_edit_project(
        db: AsyncSession,
        user_id: UUID,
        project_id: UUID,
        org_ids: list[UUID] = None,
        is_org_admin: dict = None  # {org_id: bool}
    ) -> bool:
        """Check if user can edit project."""
        stmt = select(Project).where(Project.id == project_id)
        result = await db.execute(stmt)
        project = result.scalar_one_or_none()
        
        if not project:
            return False
        
        # Owner can always edit
        if project.owner_id == user_id:
            return True
        
        # Org admin can edit org projects
        if project.organization_id and is_org_admin:
            if is_org_admin.get(project.organization_id):
                return True
        
        return False
