"""
LLM Configuration Service
Manages user-level and organization-level LLM API keys
Priority: User Level > Organization Level > ERROR (strict, no env var fallback)
"""

from typing import Tuple, Optional, Dict, Any
from uuid import UUID
from datetime import datetime
from enum import Enum
import os

from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from cryptography.fernet import Fernet, InvalidToken

# ============================================================================
# DATABASE MODELS
# ============================================================================

class LLMProvider(str, Enum):
    CLAUDE = "claude"
    OPENAI = "openai"
    GEMINI = "gemini"


class OrganizationLLMConfig:
    """Organization-level LLM API key configuration"""
    
    __tablename__ = "organization_llm_configs"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=lambda: uuid4())
    organization_id: UUID = Column(PG_UUID, ForeignKey("organizations.id"), nullable=False)
    provider: str = Column(String(50), nullable=False)  # "claude", "openai", "gemini"
    api_key_encrypted: str = Column(String(1000), nullable=False)  # Encrypted
    is_active: bool = Column(Boolean, default=True)
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by_user_id: UUID = Column(PG_UUID, ForeignKey("users.id"), nullable=False)
    
    # Relationship
    organization = relationship("Organization", back_populates="llm_configs")
    
    __table_args__ = (
        UniqueConstraint('organization_id', 'is_active', name='uq_org_active_config'),
    )


class UserLLMConfig:
    """User-level LLM API key configuration (overrides org level)"""
    
    __tablename__ = "user_llm_configs"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=lambda: uuid4())
    user_id: UUID = Column(PG_UUID, ForeignKey("users.id"), nullable=False, unique=True)
    organization_id: UUID = Column(PG_UUID, ForeignKey("organizations.id"), nullable=False)
    provider: str = Column(String(50), nullable=False)  # "claude", "openai", "gemini"
    api_key_encrypted: str = Column(String(1000), nullable=False)  # Encrypted
    is_active: bool = Column(Boolean, default=True)
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    user = relationship("User", back_populates="llm_config")
    
    __table_args__ = (
        UniqueConstraint('user_id', 'is_active', name='uq_user_active_config'),
    )


# ============================================================================
# ERROR RESPONSES
# ============================================================================

class LLMNotConfiguredError(Exception):
    """Raised when LLM is not configured at user or org level"""
    
    def __init__(self, user_id: UUID, org_id: UUID):
        self.user_id = user_id
        self.org_id = org_id
        self.error_code = "LLM_NOT_CONFIGURED"
        self.http_status = 400
        
        self.message = (
            "LLM Provider Not Configured\n\n"
            "This operation requires an LLM API key to be configured."
        )
        
        self.details = {
            "error_code": self.error_code,
            "message": self.message,
            "configuration_priority": [
                "1. USER LEVEL (highest priority) - your personal API key",
                "2. ORGANIZATION LEVEL (fallback) - provided by your organization admin"
            ],
            "what_to_do": [
                "Option A: Configure YOUR personal API key:",
                "  → Go to Settings → LLM Configuration → Add Personal Key",
                "  → Select provider (Claude, OpenAI, or Gemini)",
                "  → Paste your API key",
                "  → Click Save",
                "",
                "Option B: Ask your organization admin to configure organization-level key:",
                "  → Share the Settings → LLM Configuration page with your admin",
                "  → They can set the default provider and key for the entire organization"
            ],
            "why_this_is_required": [
                "• Artifact generation requires an LLM provider",
                "• We need your API key to make requests on your behalf",
                "• You have full control - can use your own key or your org's key",
                "• Organization-level keys allow team collaboration",
                "• User-level keys allow you to use your own quota/preferences"
            ],
            "learn_more": {
                "documentation": "https://ficara.io/docs/llm-configuration",
                "faq": "https://ficara.io/help/llm-setup",
                "support": "support@ficara.io"
            }
        }
        
        super().__init__(str(self.details))


# ============================================================================
# ENCRYPTION/DECRYPTION
# ============================================================================

class KeyEncryption:
    """Handle encryption/decryption of API keys at rest"""
    
    def __init__(self):
        # In production, this should come from a secure key management service
        # For now, derive from environment variable
        master_key = os.getenv("LLM_KEY_ENCRYPTION_KEY")
        
        if not master_key:
            raise ValueError(
                "LLM_KEY_ENCRYPTION_KEY environment variable must be set\n"
                "Generate with: python -c 'from cryptography.fernet import Fernet; "
                "print(Fernet.generate_key().decode())'"
            )
        
        self.cipher = Fernet(master_key.encode() if isinstance(master_key, str) else master_key)
    
    def encrypt(self, plaintext: str) -> str:
        """Encrypt API key"""
        encrypted = self.cipher.encrypt(plaintext.encode())
        return encrypted.decode()
    
    def decrypt(self, ciphertext: str) -> str:
        """Decrypt API key"""
        try:
            decrypted = self.cipher.decrypt(ciphertext.encode())
            return decrypted.decode()
        except InvalidToken:
            raise ValueError("Failed to decrypt API key - encryption key may have changed")


# ============================================================================
# LLM CONFIG SERVICE
# ============================================================================

class LLMConfigService:
    """
    Service to manage LLM configuration with strict priority:
    1. User Level (if configured)
    2. Organization Level (if user not configured)
    3. ERROR (raise LLMNotConfiguredError)
    
    NO FALLBACK TO ENVIRONMENT VARIABLES
    """
    
    def __init__(self, db_session):
        self.db = db_session
        self.encryption = KeyEncryption()
    
    async def get_llm_config(
        self,
        user_id: UUID,
        org_id: UUID
    ) -> Tuple[str, str]:
        """
        Get LLM provider and API key with priority order.
        
        Returns: (provider, api_key)
        Raises: LLMNotConfiguredError if not configured
        """
        
        # Priority 1: User Level Configuration
        user_config = await self.db.query(UserLLMConfig).filter(
            UserLLMConfig.user_id == user_id,
            UserLLMConfig.is_active == True
        ).first()
        
        if user_config:
            decrypted_key = self.encryption.decrypt(user_config.api_key_encrypted)
            return (user_config.provider, decrypted_key)
        
        # Priority 2: Organization Level Configuration
        org_config = await self.db.query(OrganizationLLMConfig).filter(
            OrganizationLLMConfig.organization_id == org_id,
            OrganizationLLMConfig.is_active == True
        ).first()
        
        if org_config:
            decrypted_key = self.encryption.decrypt(org_config.api_key_encrypted)
            return (org_config.provider, decrypted_key)
        
        # Priority 3: ERROR - Not Configured
        raise LLMNotConfiguredError(user_id, org_id)
    
    async def is_llm_configured(
        self,
        user_id: UUID,
        org_id: UUID
    ) -> bool:
        """
        Check if user or org has LLM configured.
        Returns True if either level is configured.
        """
        try:
            await self.get_llm_config(user_id, org_id)
            return True
        except LLMNotConfiguredError:
            return False
    
    async def get_configuration_status(
        self,
        user_id: UUID,
        org_id: UUID
    ) -> Dict[str, Any]:
        """
        Get detailed configuration status for UI display.
        Shows which level (if any) is currently configured.
        """
        
        user_config = await self.db.query(UserLLMConfig).filter(
            UserLLMConfig.user_id == user_id,
            UserLLMConfig.is_active == True
        ).first()
        
        org_config = await self.db.query(OrganizationLLMConfig).filter(
            OrganizationLLMConfig.organization_id == org_id,
            OrganizationLLMConfig.is_active == True
        ).first()
        
        return {
            "is_configured": user_config is not None or org_config is not None,
            "configured_at_levels": {
                "user_level": {
                    "configured": user_config is not None,
                    "provider": user_config.provider if user_config else None,
                    "created_at": user_config.created_at if user_config else None,
                    "created_by": "You (personal override)",
                    "priority": "Highest - Your personal API key"
                },
                "organization_level": {
                    "configured": org_config is not None,
                    "provider": org_config.provider if org_config else None,
                    "created_at": org_config.created_at if org_config else None,
                    "created_by_user_id": str(org_config.created_by_user_id) if org_config else None,
                    "priority": "Medium - Organization default (if user level not set)"
                }
            },
            "effective_configuration": {
                "level": "user" if user_config else ("organization" if org_config else None),
                "provider": user_config.provider if user_config else (org_config.provider if org_config else None),
                "message": (
                    "Using your personal API key (user level)" if user_config
                    else ("Using organization's API key" if org_config else "NOT CONFIGURED")
                )
            },
            "configuration_steps": [
                {
                    "step": 1,
                    "action": "Configure User Level (Recommended for control)",
                    "path": "/settings/llm-configuration",
                    "required": False
                },
                {
                    "step": 2,
                    "action": "Ask Admin to Configure Org Level (If no personal key)",
                    "path": "/admin/organization/llm-configuration",
                    "required": user_config is None
                }
            ]
        }
    
    async def set_user_llm_config(
        self,
        user_id: UUID,
        org_id: UUID,
        provider: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Set user-level LLM configuration"""
        
        # Validate provider
        if provider not in [p.value for p in LLMProvider]:
            raise ValueError(f"Invalid provider: {provider}")
        
        # Validate API key format (basic)
        if not api_key or len(api_key.strip()) < 10:
            raise ValueError("API key appears to be invalid")
        
        # Encrypt key
        encrypted_key = self.encryption.encrypt(api_key)
        
        # Deactivate any existing user config
        existing = await self.db.query(UserLLMConfig).filter(
            UserLLMConfig.user_id == user_id
        ).all()
        
        for config in existing:
            config.is_active = False
        
        # Create new config
        new_config = UserLLMConfig(
            user_id=user_id,
            organization_id=org_id,
            provider=provider,
            api_key_encrypted=encrypted_key,
            is_active=True
        )
        
        self.db.add(new_config)
        await self.db.commit()
        
        return {
            "status": "configured",
            "level": "user",
            "provider": provider,
            "message": f"Personal LLM configuration set to {provider}",
            "next_steps": [
                "You can now generate artifacts",
                "This configuration overrides your organization's default",
                "You can change it anytime in Settings"
            ]
        }
    
    async def set_organization_llm_config(
        self,
        org_id: UUID,
        admin_user_id: UUID,
        provider: str,
        api_key: str
    ) -> Dict[str, Any]:
        """Set organization-level LLM configuration (admin only)"""
        
        # Validate provider
        if provider not in [p.value for p in LLMProvider]:
            raise ValueError(f"Invalid provider: {provider}")
        
        # Validate API key format
        if not api_key or len(api_key.strip()) < 10:
            raise ValueError("API key appears to be invalid")
        
        # Encrypt key
        encrypted_key = self.encryption.encrypt(api_key)
        
        # Deactivate any existing org config
        existing = await self.db.query(OrganizationLLMConfig).filter(
            OrganizationLLMConfig.organization_id == org_id
        ).all()
        
        for config in existing:
            config.is_active = False
        
        # Create new config
        new_config = OrganizationLLMConfig(
            organization_id=org_id,
            provider=provider,
            api_key_encrypted=encrypted_key,
            is_active=True,
            created_by_user_id=admin_user_id
        )
        
        self.db.add(new_config)
        await self.db.commit()
        
        return {
            "status": "configured",
            "level": "organization",
            "provider": provider,
            "message": f"Organization LLM configuration set to {provider}",
            "next_steps": [
                "All team members can now generate artifacts",
                "Team members can override with their own API key in Settings",
                "You can change this anytime in Admin panel"
            ]
        }
    
    async def remove_user_llm_config(self, user_id: UUID) -> Dict[str, Any]:
        """Remove user-level LLM configuration"""
        
        config = await self.db.query(UserLLMConfig).filter(
            UserLLMConfig.user_id == user_id
        ).first()
        
        if not config:
            raise ValueError("No user-level LLM configuration found")
        
        await self.db.delete(config)
        await self.db.commit()
        
        return {
            "status": "removed",
            "level": "user",
            "message": "Your personal LLM configuration has been removed",
            "fallback": "Will now use organization-level configuration (if available)"
        }
    
    async def remove_organization_llm_config(
        self,
        org_id: UUID,
        admin_user_id: UUID
    ) -> Dict[str, Any]:
        """Remove organization-level LLM configuration (admin only)"""
        
        config = await self.db.query(OrganizationLLMConfig).filter(
            OrganizationLLMConfig.organization_id == org_id
        ).first()
        
        if not config:
            raise ValueError("No organization-level LLM configuration found")
        
        await self.db.delete(config)
        await self.db.commit()
        
        return {
            "status": "removed",
            "level": "organization",
            "message": "Organization LLM configuration has been removed",
            "warning": "Team members without personal API keys will not be able to generate artifacts"
        }
