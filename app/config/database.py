from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import declarative_base
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.config.settings import settings

# Convert DATABASE_URL to async version if using postgresql
def get_async_database_url(url: str) -> str:
    """Convert a sync database URL to async version"""
    if url.startswith("postgresql://"):
        return url.replace("postgresql://", "postgresql+asyncpg://", 1)
    elif url.startswith("sqlite://"):
        return url.replace("sqlite://", "sqlite+aiosqlite://", 1)
    return url

# Async engine and session
async_database_url = get_async_database_url(settings.DATABASE_URL)
async_engine = create_async_engine(async_database_url, echo=False)
AsyncSessionLocal = async_sessionmaker(
    bind=async_engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False,
)

# Sync engine and session (for migrations and initial setup)
sync_engine = create_engine(settings.DATABASE_URL, echo=False)
SyncSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=sync_engine)

# Keep these for backward compatibility
engine = sync_engine
SessionLocal = SyncSessionLocal

Base = declarative_base()

# Async dependency for FastAPI
async def get_db():
    """Async database session dependency"""
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()

# Sync dependency (for backward compatibility during migration)
def get_sync_db():
    """Sync database session dependency"""
    db = SyncSessionLocal()
    try:
        yield db
    finally:
        db.close()
