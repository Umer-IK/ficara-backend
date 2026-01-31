"""
Database Models - LLM Configuration, Token Tracking, Invitations
"""

from datetime import datetime
from uuid import uuid4
from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index, Boolean, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSON
from sqlalchemy.orm import relationship

from app.config.database import Base


# ============================================================================
# USER LLM CONFIGURATION
# ============================================================================

class UserLLMConfig(Base):
    __tablename__ = "user_llm_configs"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=False, unique=True)
    provider = Column(String(50), nullable=False)  # "claude", "openai", "gemini"
    model_id = Column(String(100), nullable=False)  # e.g., "gpt-4o"
    api_key_encrypted = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User", back_populates="llm_config")
    
    __table_args__ = (
        Index('idx_user_llm_active', 'user_id', 'is_active'),
    )


# ============================================================================
# ORGANIZATION LLM CONFIGURATION
# ============================================================================

class OrganizationLLMConfig(Base):
    __tablename__ = "organization_llm_configs"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    organization_id = Column(PG_UUID, ForeignKey("organizations.id"), nullable=False, unique=True)
    provider = Column(String(50), nullable=False)
    model_id = Column(String(100), nullable=False)
    api_key_encrypted = Column(String(500), nullable=False)
    is_active = Column(Boolean, default=True)
    set_by_user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    organization = relationship("Organization", back_populates="llm_config")
    set_by_user = relationship("User")
    
    __table_args__ = (
        Index('idx_org_llm_active', 'organization_id', 'is_active'),
    )


# ============================================================================
# TOKEN USAGE LOGS (Immediate - List View)
# ============================================================================

class TokenUsageLog(Base):
    __tablename__ = "token_usage_logs"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    
    # Scope
    scope = Column(String(20), nullable=False)  # "user" or "organization"
    user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    organization_id = Column(PG_UUID, ForeignKey("organizations.id"), nullable=True)
    project_id = Column(PG_UUID, ForeignKey("projects.id"), nullable=True)
    
    # LLM Details
    provider = Column(String(50), nullable=False)
    model_id = Column(String(100), nullable=False)
    
    # Tokens
    input_tokens = Column(Integer, nullable=False, default=0)
    output_tokens = Column(Integer, nullable=False, default=0)
    total_tokens = Column(Integer, nullable=False, default=0)
    
    # Cost
    cost_usd = Column(Float, nullable=False, default=0.0)
    
    # Metadata
    api_request_id = Column(String(255), nullable=True)
    status = Column(String(20), default="success")  # "success", "error", "partial"
    error_message = Column(String(500), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    user = relationship("User")
    organization = relationship("Organization")
    project = relationship("Project")
    
    __table_args__ = (
        Index('idx_user_created', 'user_id', 'created_at'),
        Index('idx_org_created', 'organization_id', 'created_at'),
        Index('idx_project_created', 'project_id', 'created_at'),
        Index('idx_scope_created', 'scope', 'created_at'),
        Index('idx_provider_created', 'provider', 'created_at'),
    )


# ============================================================================
# TOKEN USAGE AGGREGATES (Daily/Weekly/Monthly)
# ============================================================================

class TokenUsageAggregate(Base):
    __tablename__ = "token_usage_aggregates"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    
    # Scope
    scope = Column(String(20), nullable=False)
    user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    organization_id = Column(PG_UUID, ForeignKey("organizations.id"), nullable=True)
    
    # Period
    period = Column(String(20), nullable=False)  # "daily", "weekly", "monthly"
    period_start = Column(DateTime, nullable=False, index=True)
    period_end = Column(DateTime, nullable=False)
    
    # Aggregated Data
    total_input_tokens = Column(Integer, default=0)
    total_output_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    total_cost_usd = Column(Float, default=0.0)
    
    # Provider Breakdown (JSON)
    provider_breakdown = Column(JSON, nullable=True)
    # {
    #   "claude": {
    #     "input_tokens": 1000,
    #     "output_tokens": 500,
    #     "cost_usd": 10.5,
    #     "api_calls": 5,
    #     "error_count": 0,
    #     "models": {
    #       "claude-sonnet-4-20250514": {
    #         "cost_usd": 10.5,
    #         "usage_count": 5
    #       }
    #     }
    #   }
    # }
    
    # Metrics
    api_call_count = Column(Integer, default=0)
    success_count = Column(Integer, default=0)
    error_count = Column(Integer, default=0)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user = relationship("User")
    organization = relationship("Organization")
    
    __table_args__ = (
        Index('idx_agg_user_period', 'user_id', 'period', 'period_start'),
        Index('idx_agg_org_period', 'organization_id', 'period', 'period_start'),
        Index('idx_agg_period_start', 'period_start'),
    )


# ============================================================================
# ORGANIZATION INVITATIONS
# ============================================================================

class OrganizationInvitation(Base):
    __tablename__ = "organization_invitations"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    
    # Invitation Details
    organization_id = Column(PG_UUID, ForeignKey("organizations.id"), nullable=False)
    invited_email = Column(String(255), nullable=False)
    invited_by_user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=False)
    
    # Status
    status = Column(String(20), default="pending")  # "pending", "accepted", "expired", "revoked"
    
    # Expiration
    expires_at = Column(DateTime, nullable=False, index=True)
    
    # Acceptance
    accepted_by_user_id = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    accepted_at = Column(DateTime, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    organization = relationship("Organization")
    invited_by_user = relationship("User", foreign_keys=[invited_by_user_id])
    accepted_by_user = relationship("User", foreign_keys=[accepted_by_user_id])
    
    __table_args__ = (
        UniqueConstraint('organization_id', 'invited_email', 'status', name='uq_org_email_pending'),
        Index('idx_org_invitations', 'organization_id', 'status'),
        Index('idx_email_status', 'invited_email', 'status'),
        Index('idx_expires_at', 'expires_at'),
    )


# ============================================================================
# BACKGROUND JOBS
# ============================================================================

class BackgroundJob(Base):
    __tablename__ = "background_jobs"
    
    id = Column(PG_UUID, primary_key=True, default=uuid4)
    
    # Job Details
    job_type = Column(String(100), nullable=False, index=True)
    status = Column(String(20), default="pending", index=True)  # "pending", "processing", "completed", "failed"
    priority = Column(Integer, default=5)  # 1 (high) to 10 (low)
    
    # Parameters
    params = Column(JSON, nullable=True)
    
    # Execution
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    failed_at = Column(DateTime, nullable=True)
    
    # Result/Error
    result = Column(Text, nullable=True)
    error_message = Column(Text, nullable=True)
    
    # Retries
    retry_count = Column(Integer, default=0)
    max_retries = Column(Integer, default=3)
    
    # Scheduling
    scheduled_for = Column(DateTime, nullable=False, index=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_jobs_status_scheduled', 'status', 'scheduled_for'),
        Index('idx_jobs_created', 'created_at'),
    )
