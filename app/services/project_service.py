from sqlalchemy.orm import Session
from uuid import UUID
from app.models import Project, ProjectType, User
from app.schemas import ProjectCreate, ProjectUpdate


class ProjectService:
    """Service for project management."""

    @staticmethod
    def create_project(
        db: Session,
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
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def get_project(db: Session, project_id: UUID) -> Project:
        """Get project by ID."""
        return db.query(Project).filter(Project.id == project_id).first()

    @staticmethod
    def get_user_projects(db: Session, user_id: UUID) -> list[Project]:
        """Get all projects owned by user (personal projects)."""
        return db.query(Project).filter(
            Project.owner_id == user_id,
            Project.organization_id.is_(None)
        ).all()

    @staticmethod
    def get_org_projects(db: Session, org_id: UUID) -> list[Project]:
        """Get all projects in organization."""
        return db.query(Project).filter(
            Project.organization_id == org_id
        ).all()

    @staticmethod
    def get_all_accessible_projects(
        db: Session,
        user_id: UUID,
        org_ids: list[UUID] = None
    ) -> list[Project]:
        """Get all projects user can access (personal + org projects)."""
        query = db.query(Project)
        
        # User's personal projects
        personal_projects = query.filter(
            Project.owner_id == user_id,
            Project.organization_id.is_(None)
        )
        
        # Organization projects user is member of
        if org_ids:
            org_projects = query.filter(Project.organization_id.in_(org_ids))
            # Combine queries
            from sqlalchemy import or_
            return db.query(Project).filter(
                or_(
                    Project.owner_id == user_id and Project.organization_id.is_(None),
                    Project.organization_id.in_(org_ids)
                )
            ).all()
        
        return personal_projects.all()

    @staticmethod
    def update_project(
        db: Session,
        project_id: UUID,
        project_update: ProjectUpdate
    ) -> Project:
        """Update project."""
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        update_data = project_update.model_dump(exclude_unset=True)
        for field, value in update_data.items():
            setattr(project, field, value)
        
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def delete_project(db: Session, project_id: UUID) -> None:
        """Delete project (soft delete - mark as deleted)."""
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        project.status = "deleted"
        db.commit()

    @staticmethod
    def archive_project(db: Session, project_id: UUID) -> Project:
        """Archive project."""
        project = db.query(Project).filter(Project.id == project_id).first()
        
        if not project:
            raise ValueError("Project not found")
        
        project.status = "archived"
        db.commit()
        db.refresh(project)
        return project

    @staticmethod
    def can_access_project(
        db: Session,
        user_id: UUID,
        project_id: UUID,
        org_ids: list[UUID] = None
    ) -> bool:
        """Check if user can access project."""
        project = db.query(Project).filter(Project.id == project_id).first()
        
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
    def can_edit_project(
        db: Session,
        user_id: UUID,
        project_id: UUID,
        org_ids: list[UUID] = None,
        is_org_admin: dict = None  # {org_id: bool}
    ) -> bool:
        """Check if user can edit project."""
        project = db.query(Project).filter(Project.id == project_id).first()
        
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
