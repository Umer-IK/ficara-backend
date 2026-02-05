from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, or_
from uuid import UUID
from app.models import User
from app.schemas import UserCreate, UserResponse
from app.config.security import get_password_hash, verify_password, create_access_token


class AuthService:
    """Authentication service for user signup and login."""

    @staticmethod
    async def create_user(db: AsyncSession, user_create: UserCreate) -> User:
        """Create a new user."""
        # Check if user exists
        stmt = select(User).where(
            or_(User.email == user_create.email, User.username == user_create.username)
        )
        result = await db.execute(stmt)
        existing_user = result.scalar_one_or_none()
        
        if existing_user:
            raise ValueError("Email or username already registered")
        
        # Create new user
        user = User(
            email=user_create.email,
            username=user_create.username,
            full_name=user_create.full_name,
            password_hash=get_password_hash(user_create.password),
            is_active=True,
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
        return user

    @staticmethod
    async def authenticate_user(db: AsyncSession, email: str, password: str) -> User:
        """Authenticate user with email and password."""
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        user = result.scalar_one_or_none()
        
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        
        if not user.is_active:
            raise ValueError("User is inactive")
        
        return user

    @staticmethod
    async def get_user(db: AsyncSession, user_id: UUID) -> User:
        """Get user by ID."""
        stmt = select(User).where(User.id == user_id)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()

    @staticmethod
    async def get_user_by_email(db: AsyncSession, email: str) -> User:
        """Get user by email."""
        stmt = select(User).where(User.email == email)
        result = await db.execute(stmt)
        return result.scalar_one_or_none()
