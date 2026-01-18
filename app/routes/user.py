from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from uuid import UUID
from app.config.database import get_db
from app.services import AuthService
from app.middleware.auth import get_current_user
from app.schemas import UserResponse
from app.models import User

router = APIRouter(prefix="/api/v1/users", tags=["users"])


@router.get("/{user_id}", response_model=UserResponse)
async def get_user(
    user_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Get user by ID (authenticated users only)."""
    user = AuthService.get_user(db, user_id)
    
    if not user:
        from fastapi import HTTPException, status
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )
    
    return UserResponse.model_validate(user)
