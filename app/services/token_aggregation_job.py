"""
Background job for aggregating token usage
Processes TokenUsageLog records and creates daily/weekly/monthly aggregates
"""

from datetime import datetime, timedelta
from typing import Dict, Any, Optional
from uuid import UUID
from collections import defaultdict

from app.config.llm_models import get_model_pricing


class TokenAggregationJob:
    """Background job to aggregate token usage"""
    
    def __init__(self, db_session):
        self.db = db_session
    
    async def aggregate_token_usage(
        self,
        scope: str,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        lookback_days: int = 1
    ):
        """
        Aggregate token usage logs into daily/weekly/monthly summaries
        
        Args:
            scope: "user" or "organization"
            user_id: User ID (if scope is "user")
            organization_id: Organization ID (if scope is "organization")
            lookback_days: Number of days to look back for aggregation
        """
        
        if scope == "user" and not user_id:
            raise ValueError("user_id required for user scope")
        if scope == "organization" and not organization_id:
            raise ValueError("organization_id required for organization scope")
        
        # Process daily aggregates
        await self._aggregate_period(
            scope, user_id, organization_id, "daily", lookback_days
        )
        
        # Process weekly aggregates
        await self._aggregate_period(
            scope, user_id, organization_id, "weekly", lookback_days * 7
        )
        
        # Process monthly aggregates
        await self._aggregate_period(
            scope, user_id, organization_id, "monthly", lookback_days * 30
        )
    
    async def _aggregate_period(
        self,
        scope: str,
        user_id: Optional[UUID],
        organization_id: Optional[UUID],
        period: str,
        lookback_days: int
    ):
        """Aggregate for a specific period"""
        
        from app.services.token_usage_service import TokenUsageLog, TokenUsageAggregate
        
        # Calculate period boundaries
        now = datetime.utcnow()
        
        if period == "daily":
            period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=1)
        elif period == "weekly":
            # Start of week (Monday)
            period_start = now - timedelta(days=now.weekday())
            period_start = period_start.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=7)
        elif period == "monthly":
            # Start of month
            period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Calculate next month
            if now.month == 12:
                period_end = period_start.replace(year=now.year + 1, month=1)
            else:
                period_end = period_start.replace(month=now.month + 1)
        else:
            raise ValueError(f"Unknown period: {period}")
        
        # Query logs for this period
        query = self.db.query(TokenUsageLog).filter(
            TokenUsageLog.created_at >= period_start,
            TokenUsageLog.created_at < period_end
        )
        
        if scope == "user":
            query = query.filter(TokenUsageLog.user_id == user_id)
        elif scope == "organization":
            query = query.filter(TokenUsageLog.organization_id == organization_id)
        
        logs = await query.all()
        
        if not logs:
            return  # No usage for this period
        
        # Aggregate data
        total_input = 0
        total_output = 0
        api_calls = 0
        success_count = 0
        error_count = 0
        provider_breakdown = defaultdict(lambda: {
            "input_tokens": 0,
            "output_tokens": 0,
            "cost_usd": 0.0,
            "models": defaultdict(lambda: {"cost_usd": 0.0, "usage_count": 0}),
            "api_calls": 0,
            "error_count": 0,
        })
        
        for log in logs:
            total_input += log.input_tokens
            total_output += log.output_tokens
            api_calls += 1
            
            if log.status == "success":
                success_count += 1
            else:
                error_count += 1
            
            # Provider breakdown
            provider_data = provider_breakdown[log.provider]
            provider_data["input_tokens"] += log.input_tokens
            provider_data["output_tokens"] += log.output_tokens
            provider_data["cost_usd"] += log.cost_usd
            provider_data["api_calls"] += 1
            
            if log.status == "error":
                provider_data["error_count"] += 1
            
            # Model breakdown
            model_data = provider_data["models"][log.model_id]
            model_data["cost_usd"] += log.cost_usd
            model_data["usage_count"] += 1
        
        # Convert defaultdict to regular dict
        provider_breakdown = {
            k: {
                **v,
                "models": dict(v["models"])
            }
            for k, v in provider_breakdown.items()
        }
        
        total_cost = sum(v["cost_usd"] for v in provider_breakdown.values())
        
        # Check if aggregate already exists
        existing = await self.db.query(TokenUsageAggregate).filter(
            TokenUsageAggregate.period == period,
            TokenUsageAggregate.period_start == period_start,
            TokenUsageAggregate.period_end == period_end,
            (
                (TokenUsageAggregate.user_id == user_id) if scope == "user"
                else (TokenUsageAggregate.organization_id == organization_id)
            )
        ).first()
        
        if existing:
            # Update existing
            existing.total_input_tokens = total_input
            existing.total_output_tokens = total_output
            existing.total_tokens = total_input + total_output
            existing.total_cost_usd = total_cost
            existing.provider_breakdown = provider_breakdown
            existing.api_call_count = api_calls
            existing.success_count = success_count
            existing.error_count = error_count
            existing.updated_at = datetime.utcnow()
        else:
            # Create new
            aggregate = TokenUsageAggregate(
                scope=scope,
                user_id=user_id if scope == "user" else None,
                organization_id=organization_id if scope == "organization" else None,
                period=period,
                period_start=period_start,
                period_end=period_end,
                total_input_tokens=total_input,
                total_output_tokens=total_output,
                total_tokens=total_input + total_output,
                total_cost_usd=total_cost,
                provider_breakdown=provider_breakdown,
                api_call_count=api_calls,
                success_count=success_count,
                error_count=error_count
            )
            self.db.add(aggregate)
        
        await self.db.commit()


# ============================================================================
# SCHEDULED JOB HANDLER
# ============================================================================

async def run_token_aggregation_job(db_session):
    """
    Scheduled job to run periodically (e.g., every hour)
    
    This should be triggered by a scheduler (Celery, APScheduler, etc.)
    Example:
    - APScheduler: schedule this to run every 1 hour
    - Celery: create a periodic task
    """
    
    from app.models import User, Organization
    
    job = TokenAggregationJob(db_session)
    
    # Aggregate all users' token usage
    users = await db_session.query(User).all()
    for user in users:
        try:
            await job.aggregate_token_usage("user", user_id=user.id, lookback_days=1)
        except Exception as e:
            print(f"Error aggregating user {user.id} token usage: {e}")
    
    # Aggregate all organizations' token usage
    orgs = await db_session.query(Organization).all()
    for org in orgs:
        try:
            await job.aggregate_token_usage("organization", organization_id=org.id, lookback_days=1)
        except Exception as e:
            print(f"Error aggregating org {org.id} token usage: {e}")
