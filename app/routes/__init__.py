"""
Main API Router - Include all route modules
"""

from fastapi import APIRouter

# Routers used by main.py
from app.routes.auth import router as auth_router
from app.routes.organization import router as org_router
from app.routes.user import router as user_router
from app.routes.project import router as project_router
from app.routes.feature import router as feature_router
from app.routes.artifact import router as artifact_router
from app.routes.agent import router as agent_router
from app.routes.decision import router as decision_router
from app.routes.orchestration import router as orchestration_router

# Additional route modules
from app.routes.llm_models import router as llm_models_router
from app.routes.llm_config_user_org import router as llm_config_router
from app.routes.token_usage import router as token_usage_router
from app.routes.invitations import router as invitations_router

# Create main router (for optional single mount)
router = APIRouter()
router.include_router(llm_models_router)
router.include_router(llm_config_router)
router.include_router(token_usage_router)
router.include_router(invitations_router)

__all__ = [
    "router",
    "auth_router",
    "org_router",
    "user_router",
    "project_router",
    "feature_router",
    "artifact_router",
    "agent_router",
    "decision_router",
    "orchestration_router",
    "llm_models_router",
    "llm_config_router",
    "token_usage_router",
    "invitations_router",
]
