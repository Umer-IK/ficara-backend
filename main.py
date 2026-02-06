from dotenv import load_dotenv

# Load .env and .env.local into os.environ (local overrides)
load_dotenv(".env")
load_dotenv(".env.local")

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.config.database import Base, engine
from app.models import User
from app.routes import (
    auth_router,
    org_router,
    user_router,
    project_router,
    feature_router,
    artifact_router,
    agent_router,
    decision_router,
    orchestration_router,
    llm_models_router,
    llm_config_router,
    token_usage_router,
    invitations_router,
)

# Create all tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="Ficara API",
    version="0.1.0",
    description="Multi-agent system for software design"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(auth_router)
app.include_router(org_router)
app.include_router(user_router)
app.include_router(project_router)
app.include_router(feature_router)
app.include_router(artifact_router)
app.include_router(agent_router)
app.include_router(decision_router)
app.include_router(orchestration_router)
app.include_router(llm_models_router)
app.include_router(llm_config_router)
app.include_router(token_usage_router)
app.include_router(invitations_router)

@app.get("/")
def read_root():
    return {
        "message": "Ficara API - Multi-agent system for software design",
        "version": "0.1.0",
        "docs": "/docs"
    }

@app.get("/health")
def health_check():
    return {"status": "healthy"}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)
