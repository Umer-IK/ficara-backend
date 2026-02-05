"""
Token Usage Tracking Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from uuid import UUID

from app.models import User, OrganizationMember
from app.routes.auth import get_current_user
from app.config.database import get_db
from app.services.token_usage_service import TokenUsageService

router = APIRouter(prefix="/token-usage", tags=["Token Usage"])


async def check_org_membership(db: AsyncSession, user_id: UUID, org_id: UUID) -> bool:
    """Check if user is a member of the organization"""
    stmt = select(OrganizationMember).where(
        OrganizationMember.user_id == user_id,
        OrganizationMember.organization_id == org_id
    )
    result = await db.execute(stmt)
    return result.scalar_one_or_none() is not None


@router.post("/log")
async def log_token_usage(
    scope: str,
    provider: str,
    model_id: str,
    input_tokens: int,
    output_tokens: int,
    user_id: UUID = None,
    organization_id: UUID = None,
    project_id: UUID = None,
    api_request_id: str = None,
    status: str = "success",
    error_message: str = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Log token usage (internal)"""
    
    if scope not in ["user", "organization"]:
        raise HTTPException(status_code=400, detail="Invalid scope")
    
    try:
        service = TokenUsageService(db)
        log = await service.log_token_usage(
            scope=scope,
            user_id=user_id,
            organization_id=organization_id,
            project_id=project_id,
            provider=provider,
            model_id=model_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            api_request_id=api_request_id,
            status=status,
            error_message=error_message
        )
        return {
            "success": True,
            "log_id": str(log.id),
            "cost_usd": float(log.cost_usd) if log.cost_usd else 0.0
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/user/logs")
async def get_user_logs(
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user token logs"""
    
    try:
        service = TokenUsageService(db)
        result = await service.get_usage_logs(
            scope="user",
            user_id=current_user.id,
            days=days,
            limit=limit,
            offset=offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/user/aggregates")
async def get_user_aggregates(
    period: str = Query("monthly", regex="^(daily|weekly|monthly)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user token aggregates"""
    
    try:
        service = TokenUsageService(db)
        result = await service.get_aggregated_usage(
            scope="user",
            user_id=current_user.id,
            period=period
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/organization/{org_id}/logs")
async def get_org_logs(
    org_id: UUID,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get organization token logs"""
    
    # Check if user is member of organization
    is_member = await check_org_membership(db, current_user.id, org_id)
    if not is_member:
        raise HTTPException(status_code=403, detail="You are not a member of this organization")
    
    try:
        service = TokenUsageService(db)
        result = await service.get_usage_logs(
            scope="organization",
            organization_id=org_id,
            days=days,
            limit=limit,
            offset=offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/organization/{org_id}/aggregates")
async def get_org_aggregates(
    org_id: UUID,
    period: str = Query("monthly", regex="^(daily|weekly|monthly)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get organization token aggregates"""
    
    # Check if user is member of organization
    is_member = await check_org_membership(db, current_user.id, org_id)
    if not is_member:
        raise HTTPException(status_code=403, detail="You are not a member of this organization")
    
    try:
        service = TokenUsageService(db)
        result = await service.get_aggregated_usage(
            scope="organization",
            organization_id=org_id,
            period=period
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/project/{project_id}/logs")
async def get_project_logs(
    project_id: UUID,
    days: int = Query(30, ge=1, le=365),
    limit: int = Query(50, ge=1, le=500),
    offset: int = Query(0, ge=0),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get project token logs"""
    
    try:
        service = TokenUsageService(db)
        result = await service.get_usage_logs(
            project_id=project_id,
            days=days,
            limit=limit,
            offset=offset
        )
        return result
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/recalculate")
async def recalculate_aggregates(
    scope: str = Query(..., regex="^(user|organization)$"),
    org_id: UUID = Query(None),
    period: str = Query("daily", regex="^(daily|weekly|monthly)$"),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Manually trigger aggregate recalculation for current user/org"""
    
    try:
        service = TokenUsageService(db)
        
        if scope == "user":
            aggregate = await service.recalculate_aggregates(
                scope="user",
                user_id=current_user.id,
                period=period
            )
        else:
            if not org_id:
                raise HTTPException(status_code=400, detail="org_id is required for organization scope")
            
            # Check if user is member of organization
            is_member = await check_org_membership(db, current_user.id, org_id)
            if not is_member:
                raise HTTPException(status_code=403, detail="You are not a member of this organization")
            
            aggregate = await service.recalculate_aggregates(
                scope="organization",
                organization_id=org_id,
                period=period
            )
        
        return {
            "success": True,
            "period": period,
            "total_tokens": aggregate.total_tokens,
            "total_cost_usd": float(aggregate.total_cost_usd) if aggregate.total_cost_usd else 0.0,
            "api_calls": aggregate.api_call_count
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
