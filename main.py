from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.config.settings import settings
from app.config.database import engine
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
)

# Create all tables
Base = type(User).__bases__[0]  # Get declarative_base from User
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
