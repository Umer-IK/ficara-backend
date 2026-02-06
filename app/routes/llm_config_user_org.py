"""
User & Organization LLM Configuration Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID

from app.models import User, UserLLMConfig, OrganizationLLMConfig
from app.routes.auth import get_current_user
from app.config.database import get_db
from app.config.llm_models import validate_model_for_provider, get_default_model, LLMProvider
from app.services.llm_config_service import LLMConfigService

router = APIRouter(prefix="/llm-config", tags=["LLM Configuration"])


class SetLLMConfigRequest(BaseModel):
    provider: str
    model_id: str = None
    api_key: str


@router.post("/user")
async def set_user_config(
    data: SetLLMConfigRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set user LLM configuration"""
    
    # Validate provider
    try:
        prov = LLMProvider(data.provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {data.provider}")
    
    # Set default model if not provided
    model_id = data.model_id or get_default_model(prov).model_id
    
    # Validate model
    if not validate_model_for_provider(data.provider, model_id):
        raise HTTPException(
            status_code=400,
            detail=f"Model {model_id} not available for {data.provider}"
        )
    
    try:
        service = LLMConfigService(db)
        await service.set_user_llm_config(
            user_id=current_user.id,
            provider=data.provider,
            model_id=model_id,
            api_key=data.api_key
        )
        
        return {
            "success": True,
            "provider": data.provider,
            "model_id": model_id
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/user")
async def get_user_config(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get user LLM configuration"""
    
    stmt = select(UserLLMConfig).where(UserLLMConfig.user_id == current_user.id)
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        return {"configured": False}
    
    return {
        "configured": True,
        "provider": config.provider,
        "model_id": config.model_id
    }


@router.delete("/user")
async def delete_user_config(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete user LLM configuration"""
    
    stmt = select(UserLLMConfig).where(UserLLMConfig.user_id == current_user.id)
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    await db.delete(config)
    await db.commit()
    
    return {"success": True}


@router.post("/organization/{org_id}")
async def set_org_config(
    org_id: UUID,
    data: SetLLMConfigRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Set organization LLM configuration (admin only)"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    if not current_user.is_org_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    try:
        prov = LLMProvider(data.provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {data.provider}")
    
    model_id = data.model_id or get_default_model(prov).model_id
    
    if not validate_model_for_provider(data.provider, model_id):
        raise HTTPException(
            status_code=400,
            detail=f"Model {model_id} not available for {data.provider}"
        )
    
    try:
        service = LLMConfigService(db)
        await service.set_org_llm_config(
            org_id=org_id,
            provider=data.provider,
            model_id=model_id,
            api_key=data.api_key,
            set_by_user_id=current_user.id
        )
        
        return {
            "success": True,
            "provider": data.provider,
            "model_id": model_id
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/organization/{org_id}")
async def get_org_config(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get organization LLM configuration"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    stmt = select(OrganizationLLMConfig).where(
        OrganizationLLMConfig.organization_id == org_id
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        return {"configured": False}
    
    return {
        "configured": True,
        "provider": config.provider,
        "model_id": config.model_id
    }


@router.delete("/organization/{org_id}")
async def delete_org_config(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Delete organization LLM configuration (admin only)"""
    
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(status_code=403, detail="Not your organization")
    
    if not current_user.is_org_admin:
        raise HTTPException(status_code=403, detail="Admin access required")
    
    stmt = select(OrganizationLLMConfig).where(
        OrganizationLLMConfig.organization_id == org_id
    )
    result = await db.execute(stmt)
    config = result.scalar_one_or_none()
    if not config:
        raise HTTPException(status_code=404, detail="Configuration not found")
    
    await db.delete(config)
    await db.commit()
    
    return {"success": True}
