from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.config.database import get_db
from app.middleware.auth import get_current_user
from app.middleware.permissions import check_org_access
from app.middleware.project_permissions import check_project_access, check_project_edit
from app.services import ProjectService, OrganizationService
from app.schemas import ProjectCreate, ProjectUpdate, ProjectResponse
from app.models import User, Project, OrganizationMember

router = APIRouter(prefix="/api/v1/projects", tags=["projects"])


@router.post("", response_model=ProjectResponse)
async def create_personal_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Create a personal project (no organization)."""
    if project_data.organization_id:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Use POST /api/v1/organizations/{org_id}/projects to create org projects"
        )
    
    try:
        project = ProjectService.create_project(
            db,
            project_data,
            current_user.id,
            org_id=None
        )
        return ProjectResponse.model_validate(project)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/organizations/{org_id}/projects", response_model=ProjectResponse)
async def create_org_project(
    org_id: UUID,
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    org: Project = Depends(check_org_access),
    db: Session = Depends(get_db)
):
    """Create a project in an organization."""
    # Verify user is member of org
    membership = db.query(OrganizationMember).filter(
        OrganizationMember.user_id == current_user.id,
        OrganizationMember.organization_id == org_id
    ).first()
    
    if not membership:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You must be a member of this organization"
        )
    
    try:
        project = ProjectService.create_project(
            db,
            project_data,
            current_user.id,
            org_id=org_id
        )
        return ProjectResponse.model_validate(project)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/me", response_model=list[ProjectResponse])
async def get_user_projects(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    """Get all projects accessible to current user (personal + org projects)."""
    # Get user's organizations
    user_orgs = OrganizationService.get_user_organizations(db, current_user.id)
    org_ids = [org.id for org in user_orgs]
    
    # Get all accessible projects
    projects = ProjectService.get_all_accessible_projects(db, current_user.id, org_ids)
    
    return [ProjectResponse.model_validate(p) for p in projects]


@router.get("/{project_id}", response_model=ProjectResponse)
async def get_project(
    project: Project = Depends(check_project_access)
):
    """Get project by ID."""
    return ProjectResponse.model_validate(project)


@router.patch("/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectUpdate,
    project: Project = Depends(check_project_edit),
    db: Session = Depends(get_db)
):
    """Update project (owner or org admin only)."""
    try:
        updated_project = ProjectService.update_project(db, project_id, project_data)
        return ProjectResponse.model_validate(updated_project)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{project_id}")
async def delete_project(
    project_id: UUID,
    project: Project = Depends(check_project_edit),
    db: Session = Depends(get_db)
):
    """Delete project (owner or org admin only)."""
    try:
        ProjectService.delete_project(db, project_id)
        return {"message": "Project deleted successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{project_id}/archive", response_model=ProjectResponse)
async def archive_project(
    project_id: UUID,
    project: Project = Depends(check_project_edit),
    db: Session = Depends(get_db)
):
    """Archive project (owner or org admin only)."""
    try:
        archived_project = ProjectService.archive_project(db, project_id)
        return ProjectResponse.model_validate(archived_project)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/organization/{org_id}", response_model=list[ProjectResponse])
async def get_org_projects(
    org_id: UUID,
    org = Depends(check_org_access),
    db: Session = Depends(get_db)
):
    """Get all projects in organization."""
    projects = ProjectService.get_org_projects(db, org_id)
    return [ProjectResponse.model_validate(p) for p in projects]
