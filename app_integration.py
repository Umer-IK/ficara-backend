"""
Main FastAPI Application - Integration
Add this to your main app.py
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from app.routes import router as api_routes
from app.scheduler import start_scheduler, stop_scheduler


# Lifespan event handlers
@asynccontextmanager
async def lifespan(app: FastAPI):
    """App startup and shutdown"""
    # Startup
    start_scheduler()
    print("Application started")
    yield
    # Shutdown
    stop_scheduler()
    print("Application stopped")


# Create FastAPI app
app = FastAPI(
    title="Ficara API",
    version="1.0.0",
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://ficara.io"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include all routes
app.include_router(api_routes, prefix="/api/v1")

# Health check
@app.get("/health")
async def health():
    return {"status": "ok"}


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
