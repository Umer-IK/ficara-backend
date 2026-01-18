from app.routes.auth import router as auth_router
from app.routes.organization import router as org_router
from app.routes.user import router as user_router
from app.routes.project import router as project_router
from app.routes.feature import router as feature_router
from app.routes.artifact import router as artifact_router
from app.routes.agent import router as agent_router
from app.routes.decision import router as decision_router
from app.routes.orchestration import router as orchestration_router

__all__ = [
    "auth_router",
    "org_router",
    "user_router",
    "project_router",
    "feature_router",
    "artifact_router",
    "agent_router",
    "decision_router",
    "orchestration_router",
]
