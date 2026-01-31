"""
Main API Router - Include all route modules
"""

from fastapi import APIRouter

# Import all route modules
from app.routes.llm_models import router as llm_models_router
from app.routes.llm_config_user_org import router as llm_config_router
from app.routes.token_usage import router as token_usage_router
from app.routes.invitations import router as invitations_router

# Create main router
router = APIRouter()

# Include all routers
router.include_router(llm_models_router)
router.include_router(llm_config_router)
router.include_router(token_usage_router)
router.include_router(invitations_router)


__all__ = ["router"]
