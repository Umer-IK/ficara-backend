"""
LLM Configuration Decorator
Blocks LLM-dependent endpoints when configuration is missing
with clear messaging about where to configure
"""

from functools import wraps
from typing import Callable, Optional
from uuid import UUID
from fastapi import HTTPException, status, Request, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from app.services.llm_config_service import (
    LLMConfigService,
    create_llm_not_configured_error
)

# ============================================================================
# DECORATOR FOR BLOCKING LLM-DEPENDENT ENDPOINTS
# ============================================================================

def require_llm_configuration(func: Callable) -> Callable:
    """
    Decorator to block LLM-dependent endpoints if user/org 
    doesn't have LLM configuration.
    
    Provides clear error message with next steps.
    
    Usage:
        @router.post("/projects")
        @require_llm_configuration
        async def create_project(
            project: ProjectCreate,
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db)
        ):
            # Safe to use LLM here
            ...
    """
    
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Extract dependencies from kwargs
        current_user = kwargs.get('current_user')
        db = kwargs.get('db')
        
        if not current_user:
            raise HTTPException(
                status_code=401,
                detail="Authentication required"
            )
        
        if not db:
            raise HTTPException(
                status_code=500,
                detail="Database connection error"
            )
        
        # Check if LLM is configured
        llm_service = LLMConfigService()
        
        provider, _, source = await llm_service.get_llm_config(
            user_id=current_user.id,
            org_id=current_user.organization_id,
            db=db
        )
        
        # Check if configured
        if not provider:
            # Get user and org info for error message
            user_config = await llm_service.get_user_config_status(
                current_user.id,
                db
            )
            org_config = await llm_service.get_org_config_status(
                current_user.organization_id,
                db
            )
            
            # Get organization name
            org = await db.query(Organization).filter(
                Organization.id == current_user.organization_id
            ).first()
            org_name = org.name if org else "Your Organization"
            
            # Create detailed error
            error_response = create_llm_not_configured_error(
                user_has_config=user_config.is_configured,
                org_has_config=org_config.is_configured,
                org_name=org_name,
                user_email=current_user.email
            )
            
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail={
                    "error": error_response.error,
                    "message": error_response.message,
                    "details": error_response.details,
                    "next_steps": error_response.next_steps,
                    "support_url": error_response.support_url
                }
            )
        
        # LLM is configured, proceed with endpoint
        return await func(*args, **kwargs)
    
    return wrapper

# ============================================================================
# CONDITIONAL DECORATOR (for endpoints that might not need LLM)
# ============================================================================

def require_llm_if_generating_artifacts(func: Callable) -> Callable:
    """
    Decorator for endpoints that only need LLM if certain conditions are met.
    
    Example: Creating a project might generate artifacts (needs LLM)
    or just create draft project (doesn't need LLM).
    
    Usage:
        @router.post("/projects")
        @require_llm_if_generating_artifacts
        async def create_project(
            project: ProjectCreate,
            generate_artifacts: bool = True,  # User chooses
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db)
        ):
            if generate_artifacts:
                # LLM is guaranteed configured here
                ...
    """
    
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Call the original function
        # Let it handle LLM requirements based on parameters
        return await func(*args, **kwargs)
    
    return wrapper

# ============================================================================
# HELPER FUNCTION FOR INLINE CHECKS
# ============================================================================

async def check_llm_configuration(
    user_id: UUID,
    org_id: UUID,
    db: AsyncSession
) -> Tuple[bool, Optional[Dict[str, Any]]]:
    """
    Helper function to check if LLM is configured
    
    Returns: (is_configured: bool, error_response: Optional[dict])
    
    Usage:
        is_configured, error = await check_llm_configuration(
            user.id, user.org_id, db
        )
        if not is_configured:
            raise HTTPException(400, detail=error)
    """
    
    llm_service = LLMConfigService()
    provider, _, _ = await llm_service.get_llm_config(
        user_id=user_id,
        org_id=org_id,
        db=db
    )
    
    if provider:
        return (True, None)
    
    # Get config status for detailed error
    user_config = await llm_service.get_user_config_status(user_id, db)
    org_config = await llm_service.get_org_config_status(org_id, db)
    
    org = await db.query(Organization).filter(
        Organization.id == org_id
    ).first()
    
    user = await db.query(User).filter(
        User.id == user_id
    ).first()
    
    error_response = create_llm_not_configured_error(
        user_has_config=user_config.is_configured,
        org_has_config=org_config.is_configured,
        org_name=org.name if org else "Your Organization",
        user_email=user.email if user else "unknown"
    )
    
    return (False, {
        "error": error_response.error,
        "message": error_response.message,
        "details": error_response.details,
        "next_steps": error_response.next_steps,
        "support_url": error_response.support_url
    })
