"""
LLM Configuration Decorator & Middleware
Blocks LLM-dependent endpoints with CLEAR USER MESSAGING
when LLM is not configured at user or organization level
"""

from functools import wraps
from typing import Callable
from uuid import UUID
from fastapi import HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.llm_config_service import LLMConfigService, LLMNotConfiguredError
from app.models import User, Organization


def require_llm_configuration(func: Callable) -> Callable:
    """
    Decorator to BLOCK LLM-dependent endpoints when:
    - User has NO personal API key configured
    - AND Organization has NO default API key configured
    
    Provides CRYSTAL-CLEAR error message with:
    ✓ What's missing
    ✓ Where to fix it
    ✓ Why it's required
    ✓ How to do it (step-by-step)
    
    Usage:
        @router.post("/projects")
        @require_llm_configuration
        async def create_project(
            project: ProjectCreate,
            current_user: User = Depends(get_current_user),
            db: AsyncSession = Depends(get_db)
        ):
            # LLM is GUARANTEED to be configured here
            llm_service = LLMConfigService(db)
            provider, api_key = await llm_service.get_llm_config(
                current_user.id,
                current_user.organization_id
            )
            # Use provider & api_key safely
    """
    
    @wraps(func)
    async def wrapper(*args, **kwargs):
        # Extract dependencies from kwargs
        current_user: User = kwargs.get('current_user')
        db: AsyncSession = kwargs.get('db')
        
        # Validate dependencies
        if not current_user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication required"
            )
        
        if not db:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="Database connection error"
            )
        
        # Initialize LLM config service
        llm_service = LLMConfigService(db)
        
        # Check if LLM is configured
        try:
            # This will raise LLMNotConfiguredError if not configured
            await llm_service.get_llm_config(
                current_user.id,
                current_user.organization_id
            )
            # LLM is configured, proceed with the endpoint
            return await func(*args, **kwargs)
        
        except LLMNotConfiguredError as e:
            # LLM is NOT configured - return detailed error
            
            # Get configuration status
            status_info = await llm_service.get_configuration_status(
                current_user.id,
                current_user.organization_id
            )
            
            # Get organization name for context
            org = await db.query(Organization).filter(
                Organization.id == current_user.organization_id
            ).first()
            org_name = org.name if org else "Your Organization"
            
            # BUILD CLEAR ERROR RESPONSE
            error_response = {
                "status": "error",
                "error_code": "LLM_NOT_CONFIGURED",
                "http_status": 400,
                
                # ============================================================
                # MAIN MESSAGE - BIG & CLEAR
                # ============================================================
                "title": "🔴 LLM Configuration Required",
                "message": (
                    "This action requires an LLM (Large Language Model) API key to be configured. "
                    "We use your API key to generate artifacts on your behalf."
                ),
                
                # ============================================================
                # CURRENT STATUS - So user knows what's missing
                # ============================================================
                "current_status": {
                    "organization": org_name,
                    "user_email": current_user.email,
                    "your_personal_key": "❌ NOT CONFIGURED" if not status_info['configured_at_levels']['user_level']['configured'] else "✅ CONFIGURED",
                    "organization_key": "❌ NOT CONFIGURED" if not status_info['configured_at_levels']['organization_level']['configured'] else "✅ CONFIGURED"
                },
                
                # ============================================================
                # PRIORITY EXPLANATION - User understands the system
                # ============================================================
                "priority_order": [
                    {
                        "level": 1,
                        "tier": "USER LEVEL (Personal API Key)",
                        "status": "configured" if status_info['configured_at_levels']['user_level']['configured'] else "not_configured",
                        "description": "Your personal API key that only you use and control",
                        "who_can_set": "You",
                        "who_can_see": "Only you",
                        "benefits": [
                            "Full control over your API quota",
                            "Can use your preferred LLM provider",
                            "Overrides organization default",
                            "Can revoke anytime"
                        ]
                    },
                    {
                        "level": 2,
                        "tier": "ORGANIZATION LEVEL (Team Default)",
                        "status": "configured" if status_info['configured_at_levels']['organization_level']['configured'] else "not_configured",
                        "description": "Default API key for entire organization (set by admin)",
                        "who_can_set": "Organization Admin",
                        "who_can_see": "All team members (status only, not the key)",
                        "benefits": [
                            "Team collaboration with shared quota",
                            "Admin controls which provider the team uses",
                            "Reduces setup friction for team members",
                            "Team members can still override with personal keys"
                        ]
                    },
                    {
                        "level": 3,
                        "tier": "BLOCKED (No LLM Available)",
                        "status": "current",
                        "description": "Neither you nor your organization has configured an API key"
                    }
                ],
                
                # ============================================================
                # ACTION ITEMS - EXACTLY what to do
                # ============================================================
                "quick_start": [
                    {
                        "option": "Option A: Set Your Personal API Key (Recommended if testing)",
                        "steps": [
                            {
                                "step": 1,
                                "action": "Go to Settings",
                                "url": "/settings/llm-configuration"
                            },
                            {
                                "step": 2,
                                "action": "Click 'Add Personal API Key' tab"
                            },
                            {
                                "step": 3,
                                "action": "Choose provider: Claude, OpenAI, or Google Gemini",
                                "links": {
                                    "claude": "https://console.anthropic.com/account/keys",
                                    "openai": "https://platform.openai.com/api-keys",
                                    "gemini": "https://aistudio.google.com/app/apikey"
                                }
                            },
                            {
                                "step": 4,
                                "action": "Paste your API key"
                            },
                            {
                                "step": 5,
                                "action": "Click 'Save and Enable'"
                            },
                            {
                                "step": 6,
                                "action": "Retry your action",
                                "should_work": True
                            }
                        ],
                        "time_to_complete": "2 minutes",
                        "cost": "Uses your own API quota"
                    },
                    {
                        "option": "Option B: Ask Admin to Set Organization Key",
                        "steps": [
                            {
                                "step": 1,
                                "action": "Share this message with your organization admin"
                            },
                            {
                                "step": 2,
                                "action": "Admin goes to Admin Panel → Organization Settings → LLM Configuration",
                                "url": "/admin/organization/llm-configuration"
                            },
                            {
                                "step": 3,
                                "action": "Admin chooses provider and enters API key"
                            },
                            {
                                "step": 4,
                                "action": "You retry your action (no setup needed)",
                                "should_work": True
                            }
                        ],
                        "time_to_complete": "Depends on admin availability",
                        "cost": "Uses organization's API quota"
                    },
                    {
                        "option": "Option C: Combine Both (Best for Teams)",
                        "description": "Org sets team default, you use personal key for flexibility",
                        "benefits": [
                            "Team has fallback if you're offline",
                            "You have full control of your usage",
                            "Most flexible and recommended for teams"
                        ]
                    }
                ],
                
                # ============================================================
                # WHY THIS MATTERS - User understands the cost
                # ============================================================
                "why_required": [
                    "Generating artifacts requires calling an LLM API service",
                    "LLM services (Claude, OpenAI, Google) charge per API call",
                    "We need your API credentials to make these calls",
                    "We will NOT charge you - we pass through your credentials",
                    "You maintain full control and visibility of your usage",
                    "This is the industry standard approach (same as ChatGPT, Copilot, etc.)"
                ],
                
                # ============================================================
                # ADDITIONAL HELP
                # ============================================================
                "help": {
                    "documentation": "https://ficara.io/docs/llm-configuration",
                    "video_tutorial": "https://ficara.io/tutorials/setup-llm",
                    "faq": "https://ficara.io/help/llm-setup",
                    "support_email": "support@ficara.io",
                    "community": "https://slack.ficara.io"
                },
                
                # ============================================================
                # DIRECT LINKS - Make it super easy
                # ============================================================
                "direct_links": {
                    "my_settings": "/settings/llm-configuration",
                    "admin_settings": "/admin/organization/llm-configuration",
                    "documentation": "https://ficara.io/docs/llm-configuration",
                    "support": "mailto:support@ficara.io"
                }
            }
            
            # Return DETAILED error response
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=error_response
            )
        
        except Exception as e:
            # Unexpected error
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"Error checking LLM configuration: {str(e)}"
            )
    
    return wrapper
