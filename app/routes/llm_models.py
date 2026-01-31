"""
LLM Models & Configuration API Endpoints
"""

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.config.llm_models import (
    get_all_providers,
    get_models_by_provider,
    get_default_model,
    LLMProvider,
    PRICING_DISCLAIMER
)
from app.routes.auth import get_current_user
from app.config.database import get_db

router = APIRouter(prefix="/llm", tags=["LLM Configuration"])


@router.get("/providers")
async def get_providers(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all available LLM providers"""
    return {
        "providers": [
            {
                "id": p.value,
                "name": p.value.upper(),
                "display_name": {
                    "claude": "Anthropic Claude",
                    "openai": "OpenAI GPT",
                    "gemini": "Google Gemini"
                }.get(p.value)
            }
            for p in get_all_providers()
        ]
    }


@router.get("/models/{provider}")
async def get_models(
    provider: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get all models for a provider"""
    try:
        prov = LLMProvider(provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider}")
    
    models = get_models_by_provider(prov)
    
    return {
        "provider": provider,
        "models": [
            {
                "model_id": m.model_id,
                "display_name": m.display_name,
                "is_default": m.is_default,
                "input_cost_per_1m": float(m.input_cost_per_1m_tokens),
                "output_cost_per_1m": float(m.output_cost_per_1m_tokens),
                "context_window": m.context_window,
                "capabilities": {
                    "vision": m.vision_capable,
                    "function_calling": m.supports_function_calling
                }
            }
            for m in models
        ]
    }


@router.get("/models/{provider}/default")
async def get_default(
    provider: str,
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get default model for a provider"""
    try:
        prov = LLMProvider(provider)
    except ValueError:
        raise HTTPException(status_code=400, detail=f"Unknown provider: {provider}")
    
    model = get_default_model(prov)
    
    return {
        "provider": provider,
        "model_id": model.model_id,
        "display_name": model.display_name,
        "input_cost_per_1m": float(model.input_cost_per_1m_tokens),
        "output_cost_per_1m": float(model.output_cost_per_1m_tokens)
    }


@router.get("/pricing-disclaimer")
async def pricing_disclaimer(
    current_user = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    """Get pricing disclaimer"""
    return {
        "disclaimer": PRICING_DISCLAIMER
    }
