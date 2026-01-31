"""
Token Usage Tracking Service
Tracks LLM API calls and calculates costs
Includes background job for aggregation
"""

from typing import Optional, Dict, Any
from uuid import UUID
from datetime import datetime, timedelta
from enum import Enum

from sqlalchemy import Column, String, Integer, Float, DateTime, ForeignKey, Index
from sqlalchemy.orm import relationship
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSON

from app.config.llm_models import calculate_cost, get_model_pricing


class TokenUsageScope(str, Enum):
    """Scope of token usage"""
    USER = "user"
    ORGANIZATION = "organization"


class TokenUsageLog:
    """Individual token usage record (list view)"""
    
    __tablename__ = "token_usage_logs"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=lambda: uuid4())
    
    # Scope identification
    scope: str = Column(String(20), nullable=False)  # "user" or "organization"
    user_id: UUID = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    organization_id: UUID = Column(PG_UUID, ForeignKey("organizations.id"), nullable=True)
    
    # Project & context
    project_id: UUID = Column(PG_UUID, ForeignKey("projects.id"), nullable=True)
    
    # LLM Details
    provider: str = Column(String(50), nullable=False)  # "claude", "openai", "gemini"
    model_id: str = Column(String(100), nullable=False)  # e.g., "gpt-4o"
    
    # Token counts
    input_tokens: int = Column(Integer, nullable=False)
    output_tokens: int = Column(Integer, nullable=False)
    total_tokens: int = Column(Integer, nullable=False)
    
    # Cost (USD)
    cost_usd: float = Column(Float, nullable=False)
    
    # Metadata
    api_request_id: Optional[str] = Column(String(255), nullable=True)  # Provider's request ID
    status: str = Column(String(20), default="success")  # "success", "error", "partial"
    error_message: Optional[str] = Column(String(500), nullable=True)
    
    # Timestamps
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Indexes for efficient querying
    __table_args__ = (
        Index('idx_user_created', 'user_id', 'created_at'),
        Index('idx_org_created', 'organization_id', 'created_at'),
        Index('idx_project_created', 'project_id', 'created_at'),
        Index('idx_scope_created', 'scope', 'created_at'),
    )


class TokenUsageAggregate:
    """Daily/weekly/monthly aggregated token usage"""
    
    __tablename__ = "token_usage_aggregates"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=lambda: uuid4())
    
    # Scope
    scope: str = Column(String(20), nullable=False)  # "user" or "organization"
    user_id: UUID = Column(PG_UUID, ForeignKey("users.id"), nullable=True)
    organization_id: UUID = Column(PG_UUID, ForeignKey("organizations.id"), nullable=True)
    
    # Aggregation period
    period: str = Column(String(20), nullable=False)  # "daily", "weekly", "monthly"
    period_start: datetime = Column(DateTime, nullable=False)
    period_end: datetime = Column(DateTime, nullable=False)
    
    # Aggregated data
    total_input_tokens: int = Column(Integer, default=0)
    total_output_tokens: int = Column(Integer, default=0)
    total_tokens: int = Column(Integer, default=0)
    total_cost_usd: float = Column(Float, default=0.0)
    
    # Breakdown by provider
    provider_breakdown: Dict[str, Any] = Column(JSON, nullable=True)
    # Example:
    # {
    #   "claude": {
    #     "input_tokens": 1000,
    #     "output_tokens": 500,
    #     "cost_usd": 10.5,
    #     "models": {
    #       "claude-3-5-sonnet-20241022": {
    #         "cost_usd": 10.5,
    #         "usage_count": 5
    #       }
    #     }
    #   },
    #   "openai": {...},
    #   "gemini": {...}
    # }
    
    # Metadata
    api_call_count: int = Column(Integer, default=0)
    error_count: int = Column(Integer, default=0)
    success_count: int = Column(Integer, default=0)
    created_at: datetime = Column(DateTime, default=datetime.utcnow)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_agg_user_period', 'user_id', 'period', 'period_start'),
        Index('idx_agg_org_period', 'organization_id', 'period', 'period_start'),
    )


# ============================================================================
# TOKEN USAGE SERVICE
# ============================================================================

class TokenUsageService:
    """Service to track and aggregate token usage"""
    
    def __init__(self, db_session):
        self.db = db_session
    
    async def log_token_usage(
        self,
        scope: str,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        provider: str = None,
        model_id: str = None,
        input_tokens: int = 0,
        output_tokens: int = 0,
        api_request_id: Optional[str] = None,
        status: str = "success",
        error_message: Optional[str] = None
    ) -> TokenUsageLog:
        """
        Log an LLM API call and calculate cost
        
        This immediately creates a log record.
        Background job will aggregate these into daily/weekly/monthly summaries.
        """
        
        # Validate scope
        if scope not in ["user", "organization"]:
            raise ValueError(f"Invalid scope: {scope}")
        
        # Calculate cost
        total_tokens = input_tokens + output_tokens
        cost_usd = 0.0
        
        if status == "success" and provider and model_id:
            try:
                cost_usd = calculate_cost(provider, model_id, input_tokens, output_tokens)
            except Exception as e:
                # Log the error but don't fail
                error_message = f"Cost calculation error: {str(e)}"
        
        # Create log record
        log = TokenUsageLog(
            scope=scope,
            user_id=user_id if scope == "user" else None,
            organization_id=organization_id if scope == "organization" else None,
            project_id=project_id,
            provider=provider,
            model_id=model_id,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=total_tokens,
            cost_usd=cost_usd,
            api_request_id=api_request_id,
            status=status,
            error_message=error_message,
            created_at=datetime.utcnow()
        )
        
        self.db.add(log)
        await self.db.commit()
        
        # Queue background job to update aggregates
        await self._queue_aggregation_job(scope, user_id, organization_id)
        
        return log
    
    async def get_usage_logs(
        self,
        scope: str,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        days: int = 30,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get token usage logs (list view)"""
        
        query = self.db.query(TokenUsageLog)
        
        # Filter by scope
        if scope == "user" and user_id:
            query = query.filter(TokenUsageLog.user_id == user_id)
        elif scope == "organization" and organization_id:
            query = query.filter(TokenUsageLog.organization_id == organization_id)
        
        if project_id:
            query = query.filter(TokenUsageLog.project_id == project_id)
        
        # Filter by date range
        start_date = datetime.utcnow() - timedelta(days=days)
        query = query.filter(TokenUsageLog.created_at >= start_date)
        
        # Get total count
        total_count = await query.count()
        
        # Get paginated results
        logs = await query.order_by(TokenUsageLog.created_at.desc()).limit(limit).offset(offset).all()
        
        return {
            "total": total_count,
            "count": len(logs),
            "offset": offset,
            "logs": [
                {
                    "id": str(log.id),
                    "provider": log.provider,
                    "model": log.model_id,
                    "input_tokens": log.input_tokens,
                    "output_tokens": log.output_tokens,
                    "total_tokens": log.total_tokens,
                    "cost_usd": log.cost_usd,
                    "status": log.status,
                    "created_at": log.created_at.isoformat(),
                }
                for log in logs
            ]
        }
    
    async def get_aggregated_usage(
        self,
        scope: str,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        period: str = "monthly"  # "daily", "weekly", "monthly"
    ) -> Dict[str, Any]:
        """Get aggregated usage by period"""
        
        query = self.db.query(TokenUsageAggregate).filter(
            TokenUsageAggregate.period == period
        )
        
        if scope == "user" and user_id:
            query = query.filter(TokenUsageAggregate.user_id == user_id)
        elif scope == "organization" and organization_id:
            query = query.filter(TokenUsageAggregate.organization_id == organization_id)
        
        # Get last 12 periods
        aggregates = await query.order_by(TokenUsageAggregate.period_start.desc()).limit(12).all()
        
        return {
            "period": period,
            "data": [
                {
                    "period_start": agg.period_start.isoformat(),
                    "period_end": agg.period_end.isoformat(),
                    "total_tokens": agg.total_tokens,
                    "total_cost_usd": agg.total_cost_usd,
                    "api_calls": agg.api_call_count,
                    "success_count": agg.success_count,
                    "error_count": agg.error_count,
                    "provider_breakdown": agg.provider_breakdown or {}
                }
                for agg in reversed(aggregates)
            ]
        }
    
    async def _queue_aggregation_job(
        self,
        scope: str,
        user_id: Optional[UUID],
        organization_id: Optional[UUID]
    ):
        """
        Queue a background job to recalculate aggregates
        This will be processed by Redis queue or similar
        """
        # TODO: Implement Redis queue integration
        # For now, this is a placeholder
        pass
