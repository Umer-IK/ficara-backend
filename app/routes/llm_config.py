"""
LLM Configuration Routes
User and Organization level API key management
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from uuid import UUID
from app.services.llm_config_service import (
    LLMConfigService,
    LLMConfigRequest,
    LLMConfigResponse
)
from app.models import User
from app.routes.auth import get_current_user
from app.config.database import get_db

router = APIRouter(prefix="/llm-config", tags=["LLM Configuration"])

# ============================================================================
# USER-LEVEL LLM CONFIGURATION
# ============================================================================

@router.post("/user/set", response_model=dict)
async def set_user_llm_config(
    config: LLMConfigRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Set personal LLM API key configuration
    This overrides organization-level configuration
    
    Example request:
    {
        "provider": "claude",
        "api_key": "sk-ant-...",
        "provider_name": "Claude 3.5 Opus"
    }
    
    Response: Configuration saved, user-level key will be used
    """
    
    try:
        llm_service = LLMConfigService()
        result = await llm_service.set_user_llm_config(
            user_id=current_user.id,
            org_id=current_user.organization_id,
            config=config,
            db=db
        )
        return {
            "success": True,
            **result
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save configuration: {str(e)}"
        )


@router.get("/user/status", response_model=LLMConfigResponse)
async def get_user_llm_config_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check if user has personal LLM configuration
    
    Response:
    {
        "is_configured": true,
        "provider": "claude",
        "provider_name": "Claude 3.5 Opus",
        "source": "user",
        "configured_at": "2026-01-31T10:00:00"
    }
    """
    
    llm_service = LLMConfigService()
    status_response = await llm_service.get_user_config_status(
        current_user.id,
        db
    )
    return status_response


@router.delete("/user/remove")
async def remove_user_llm_config(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove personal LLM configuration
    Falls back to organization configuration (if available)
    """
    
    try:
        llm_service = LLMConfigService()
        result = await llm_service.disable_user_llm_config(
            current_user.id,
            db
        )
        return {
            "success": True,
            **result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove configuration: {str(e)}"
        )

# ============================================================================
# ORGANIZATION-LEVEL LLM CONFIGURATION
# ============================================================================

@router.post("/organization/{org_id}/set", response_model=dict)
async def set_org_llm_config(
    org_id: UUID,
    config: LLMConfigRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Set organization-level LLM API key (Admin only)
    All team members will use this by default
    Team members can override with personal keys
    
    Example request:
    {
        "provider": "claude",
        "api_key": "sk-ant-...",
        "provider_name": "Claude 3.5 Opus"
    }
    
    Response: Configuration saved for organization
    """
    
    # Verify user is org admin
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Can only configure LLM for your own organization"
        )
    
    if not current_user.is_org_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization admins can set LLM configuration"
        )
    
    try:
        llm_service = LLMConfigService()
        result = await llm_service.set_org_llm_config(
            org_id=org_id,
            config=config,
            set_by_user_id=current_user.id,
            db=db
        )
        return {
            "success": True,
            **result
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e)
        )
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to save configuration: {str(e)}"
        )


@router.get("/organization/{org_id}/status", response_model=LLMConfigResponse)
async def get_org_llm_config_status(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check organization's LLM configuration
    Anyone in the org can view this (no personal keys exposed)
    
    Response:
    {
        "is_configured": true,
        "provider": "claude",
        "provider_name": "Claude 3.5 Opus",
        "source": "organization",
        "configured_at": "2026-01-30T15:00:00"
    }
    """
    
    # Verify user is in this organization
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Can only view LLM config for your own organization"
        )
    
    llm_service = LLMConfigService()
    status_response = await llm_service.get_org_config_status(
        org_id,
        db
    )
    return status_response


@router.delete("/organization/{org_id}/remove")
async def remove_org_llm_config(
    org_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Remove organization LLM configuration (Admin only)
    Warning: This will block LLM features for all team members
    unless they have personal API keys configured
    """
    
    # Verify user is org admin
    if str(current_user.organization_id) != str(org_id):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Can only modify LLM config for your own organization"
        )
    
    if not current_user.is_org_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Only organization admins can remove LLM configuration"
        )
    
    try:
        llm_service = LLMConfigService()
        result = await llm_service.disable_org_llm_config(
            org_id,
            db
        )
        return {
            "success": True,
            **result
        }
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to remove configuration: {str(e)}"
        )

# ============================================================================
# CHECK CONFIGURATION STATUS (used by frontend)
# ============================================================================

@router.get("/check-status")
async def check_current_llm_status(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """
    Check current LLM configuration status for current user
    Shows which tier is being used and configuration status
    
    Response:
    {
        "is_configured": true,
        "source": "user",  // or "organization"
        "provider": "claude",
        "user_configured": true,
        "org_configured": true,
        "user_status": { ... },
        "org_status": { ... }
    }
    """
    
    llm_service = LLMConfigService()
    
    # Get user config
    user_status = await llm_service.get_user_config_status(
        current_user.id,
        db
    )
    
    # Get org config
    org_status = await llm_service.get_org_config_status(
        current_user.organization_id,
        db
    )
    
    # Get which one is being used
    provider, _, source = await llm_service.get_llm_config(
        current_user.id,
        current_user.organization_id,
        db
    )
    
    return {
        "is_configured": provider is not None,
        "source": source,  # "user" or "organization"
        "provider": provider,
        "user_configured": user_status.is_configured,
        "org_configured": org_status.is_configured,
        "user_status": user_status,
        "org_status": org_status,
        "priority_order": [
            "1. User-level key (personal override)",
            "2. Organization-level key (team default)",
            "3. Blocked (no LLM features available)"
        ]
    }

# ============================================================================
# AVAILABLE PROVIDERS
# ============================================================================

@router.get("/providers")
async def get_available_providers():
    """
    Get list of available LLM providers
    
    Response:
    {
        "providers": [
            {
                "id": "claude",
                "name": "Claude 3.5 Opus",
                "description": "Most capable, fastest...",
                "docs_url": "https://docs.anthropic.com",
                "pricing_url": "https://anthropic.com/pricing"
            },
            ...
        ]
    }
    """
    
    return {
        "providers": [
            {
                "id": "claude",
                "name": "Claude 3.5 Opus",
                "description": "Anthropic's most capable model - excellent for complex tasks",
                "docs_url": "https://docs.anthropic.com/en/api/getting-started",
                "pricing_url": "https://anthropic.com/pricing",
                "how_to_get_key": "https://console.anthropic.com/account/keys"
            },
            {
                "id": "openai",
                "name": "GPT-4o",
                "description": "OpenAI's flagship model - excellent vision capabilities",
                "docs_url": "https://platform.openai.com/docs",
                "pricing_url": "https://openai.com/pricing",
                "how_to_get_key": "https://platform.openai.com/api-keys"
            },
            {
                "id": "gemini",
                "name": "Google Gemini",
                "description": "Google's multimodal model - strong for text and image",
                "docs_url": "https://ai.google.dev/docs",
                "pricing_url": "https://ai.google.dev/pricing",
                "how_to_get_key": "https://aistudio.google.com/app/apikey"
            }
        ]
    }
