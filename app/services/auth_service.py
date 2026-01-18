from sqlalchemy.orm import Session
from uuid import UUID
from app.models import User
from app.schemas import UserCreate, UserResponse
from app.config.security import get_password_hash, verify_password, create_access_token


class AuthService:
    """Authentication service for user signup and login."""

    @staticmethod
    def create_user(db: Session, user_create: UserCreate) -> User:
        """Create a new user."""
        # Check if user exists
        existing_user = db.query(User).filter(
            (User.email == user_create.email) | (User.username == user_create.username)
        ).first()
        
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
        db.commit()
        db.refresh(user)
        return user

    @staticmethod
    def authenticate_user(db: Session, email: str, password: str) -> User:
        """Authenticate user with email and password."""
        user = db.query(User).filter(User.email == email).first()
        
        if not user or not verify_password(password, user.password_hash):
            raise ValueError("Invalid email or password")
        
        if not user.is_active:
            raise ValueError("User is inactive")
        
        return user

    @staticmethod
    def get_user(db: Session, user_id: UUID) -> User:
        """Get user by ID."""
        return db.query(User).filter(User.id == user_id).first()

    @staticmethod
    def get_user_by_email(db: Session, email: str) -> User:
        """Get user by email."""
        return db.query(User).filter(User.email == email).first()
