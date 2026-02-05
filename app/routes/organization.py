from fastapi import APIRouter, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.config.database import get_db
from app.services import OrganizationService
from app.middleware.auth import get_current_user
from app.middleware.permissions import check_org_access, check_org_admin
from app.schemas import (
    OrganizationCreate,
    OrganizationUpdate,
    OrganizationResponse,
    OrganizationMemberCreate,
    OrganizationMemberResponse,
)
from app.models import User, Organization

router = APIRouter(prefix="/api/v1/organizations", tags=["organizations"])


@router.post("", response_model=OrganizationResponse)
async def create_organization(
    org_data: OrganizationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Create a new organization."""
    try:
        org = await OrganizationService.create_organization(db, org_data, current_user.id)
        return OrganizationResponse.model_validate(org)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.get("/user", response_model=list[OrganizationResponse])
async def get_user_organizations(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all organizations user is member of."""
    orgs = await OrganizationService.get_user_organizations(db, current_user.id)
    return [OrganizationResponse.model_validate(org) for org in orgs]


@router.get("/{org_id}", response_model=OrganizationResponse)
async def get_organization(
    org_id: UUID,
    org: Organization = Depends(check_org_access),
):
    """Get organization by ID."""
    return OrganizationResponse.model_validate(org)


@router.patch("/{org_id}", response_model=OrganizationResponse)
async def update_organization(
    org_id: UUID,
    org_data: OrganizationUpdate,
    org: Organization = Depends(check_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update organization (admin only)."""
    try:
        updated_org = await OrganizationService.update_organization(db, org_id, org_data)
        return OrganizationResponse.model_validate(updated_org)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.post("/{org_id}/members", response_model=OrganizationMemberResponse)
async def add_member(
    org_id: UUID,
    member_data: OrganizationMemberCreate,
    org: Organization = Depends(check_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """Add member to organization (admin only)."""
    try:
        member = await OrganizationService.add_member(
            db,
            org_id,
            member_data.user_id,
            member_data.role
        )
        return OrganizationMemberResponse.model_validate(member)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.delete("/{org_id}/members/{user_id}")
async def remove_member(
    org_id: UUID,
    user_id: UUID,
    org: Organization = Depends(check_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """Remove member from organization (admin only)."""
    try:
        await OrganizationService.remove_member(db, org_id, user_id)
        return {"message": "Member removed successfully"}
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )


@router.patch("/{org_id}/members/{user_id}/role")
async def update_member_role(
    org_id: UUID,
    user_id: UUID,
    role_data: dict,
    org: Organization = Depends(check_org_admin),
    db: AsyncSession = Depends(get_db)
):
    """Update member role (admin only)."""
    try:
        from app.schemas import OrganizationMemberRoleEnum
        role = OrganizationMemberRoleEnum(role_data.get("role"))
        member = await OrganizationService.update_member_role(db, org_id, user_id, role)
        return OrganizationMemberResponse.model_validate(member)
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
