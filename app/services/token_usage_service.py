"""
Token Usage Tracking Service
Tracks LLM API calls and calculates costs
Includes background job for aggregation
"""

from typing import Optional, Dict, Any, List
from uuid import UUID
from datetime import datetime, timedelta

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, and_, desc, func

from app.models.llm_and_tracking import TokenUsageLog, TokenUsageAggregate
from app.config.llm_models import calculate_cost


class TokenUsageService:
    """Service to track and aggregate token usage"""
    
    def __init__(self, db_session: AsyncSession):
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
                if not error_message:
                    error_message = f"Cost calculation error: {str(e)}"
        
        # Create log record
        log = TokenUsageLog(
            scope=scope,
            user_id=user_id if scope == "user" else None,
            organization_id=organization_id if scope == "organization" else None,
            project_id=project_id,
            provider=provider or "unknown",
            model_id=model_id or "unknown",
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
        await self.db.refresh(log)
        
        return log
    
    async def get_usage_logs(
        self,
        scope: str = None,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        project_id: Optional[UUID] = None,
        days: int = 30,
        limit: int = 100,
        offset: int = 0
    ) -> Dict[str, Any]:
        """Get token usage logs (list view)"""
        
        # Build base query
        conditions = []
        
        # Filter by scope and IDs
        if scope == "user" and user_id:
            conditions.append(TokenUsageLog.user_id == user_id)
        elif scope == "organization" and organization_id:
            conditions.append(TokenUsageLog.organization_id == organization_id)
        
        if project_id:
            conditions.append(TokenUsageLog.project_id == project_id)
        
        # Filter by date range
        start_date = datetime.utcnow() - timedelta(days=days)
        conditions.append(TokenUsageLog.created_at >= start_date)
        
        # Get total count
        count_stmt = select(func.count()).select_from(TokenUsageLog)
        if conditions:
            count_stmt = count_stmt.where(and_(*conditions))
        result = await self.db.execute(count_stmt)
        total_count = result.scalar() or 0
        
        # Get paginated results
        stmt = select(TokenUsageLog)
        if conditions:
            stmt = stmt.where(and_(*conditions))
        stmt = stmt.order_by(desc(TokenUsageLog.created_at)).limit(limit).offset(offset)
        
        result = await self.db.execute(stmt)
        logs = result.scalars().all()
        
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
                    "cost_usd": float(log.cost_usd) if log.cost_usd else 0.0,
                    "status": log.status,
                    "created_at": log.created_at.isoformat() if log.created_at else None,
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
        
        # Build query conditions
        conditions = [TokenUsageAggregate.period == period]
        
        if scope == "user" and user_id:
            conditions.append(TokenUsageAggregate.user_id == user_id)
        elif scope == "organization" and organization_id:
            conditions.append(TokenUsageAggregate.organization_id == organization_id)
        
        # Build and execute query
        stmt = select(TokenUsageAggregate).where(
            and_(*conditions)
        ).order_by(desc(TokenUsageAggregate.period_start)).limit(12)
        
        result = await self.db.execute(stmt)
        aggregates = result.scalars().all()
        
        # Reverse to show chronological order
        aggregates = list(reversed(aggregates))
        
        return {
            "period": period,
            "data": [
                {
                    "period_start": agg.period_start.isoformat() if agg.period_start else None,
                    "period_end": agg.period_end.isoformat() if agg.period_end else None,
                    "total_tokens": agg.total_tokens or 0,
                    "total_cost_usd": float(agg.total_cost_usd) if agg.total_cost_usd else 0.0,
                    "api_calls": agg.api_call_count or 0,
                    "success_count": agg.success_count or 0,
                    "error_count": agg.error_count or 0,
                    "provider_breakdown": agg.provider_breakdown or {}
                }
                for agg in aggregates
            ]
        }
    
    async def recalculate_aggregates(
        self,
        scope: str,
        user_id: Optional[UUID] = None,
        organization_id: Optional[UUID] = None,
        period: str = "daily"
    ) -> TokenUsageAggregate:
        """
        Recalculate aggregates for a specific period.
        Called by background jobs.
        """
        now = datetime.utcnow()
        
        # Determine period boundaries
        if period == "daily":
            period_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(days=1)
        elif period == "weekly":
            # Start of week (Monday)
            period_start = now - timedelta(days=now.weekday())
            period_start = period_start.replace(hour=0, minute=0, second=0, microsecond=0)
            period_end = period_start + timedelta(weeks=1)
        else:  # monthly
            period_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
            # Next month
            if now.month == 12:
                period_end = period_start.replace(year=now.year + 1, month=1)
            else:
                period_end = period_start.replace(month=now.month + 1)
        
        # Build conditions for logs query
        conditions = [
            TokenUsageLog.created_at >= period_start,
            TokenUsageLog.created_at < period_end
        ]
        
        if scope == "user" and user_id:
            conditions.append(TokenUsageLog.user_id == user_id)
        elif scope == "organization" and organization_id:
            conditions.append(TokenUsageLog.organization_id == organization_id)
        
        # Get logs for this period
        stmt = select(TokenUsageLog).where(and_(*conditions))
        result = await self.db.execute(stmt)
        logs = result.scalars().all()
        
        # Calculate aggregates
        total_input = sum(log.input_tokens or 0 for log in logs)
        total_output = sum(log.output_tokens or 0 for log in logs)
        total_cost = sum(float(log.cost_usd or 0) for log in logs)
        success_count = sum(1 for log in logs if log.status == "success")
        error_count = sum(1 for log in logs if log.status == "error")
        
        # Provider breakdown
        provider_breakdown = {}
        for log in logs:
            provider = log.provider or "unknown"
            if provider not in provider_breakdown:
                provider_breakdown[provider] = {
                    "input_tokens": 0,
                    "output_tokens": 0,
                    "cost_usd": 0.0,
                    "api_calls": 0,
                    "error_count": 0,
                    "models": {}
                }
            
            provider_breakdown[provider]["input_tokens"] += log.input_tokens or 0
            provider_breakdown[provider]["output_tokens"] += log.output_tokens or 0
            provider_breakdown[provider]["cost_usd"] += float(log.cost_usd or 0)
            provider_breakdown[provider]["api_calls"] += 1
            
            if log.status == "error":
                provider_breakdown[provider]["error_count"] += 1
            
            # Model breakdown
            model = log.model_id or "unknown"
            if model not in provider_breakdown[provider]["models"]:
                provider_breakdown[provider]["models"][model] = {
                    "cost_usd": 0.0,
                    "usage_count": 0
                }
            provider_breakdown[provider]["models"][model]["cost_usd"] += float(log.cost_usd or 0)
            provider_breakdown[provider]["models"][model]["usage_count"] += 1
        
        # Find existing aggregate record
        existing_conditions = [
            TokenUsageAggregate.period == period,
            TokenUsageAggregate.period_start == period_start
        ]
        if scope == "user":
            existing_conditions.append(TokenUsageAggregate.user_id == user_id)
            existing_conditions.append(TokenUsageAggregate.organization_id.is_(None))
        else:
            existing_conditions.append(TokenUsageAggregate.organization_id == organization_id)
            existing_conditions.append(TokenUsageAggregate.user_id.is_(None))
        
        stmt = select(TokenUsageAggregate).where(and_(*existing_conditions))
        result = await self.db.execute(stmt)
        existing = result.scalar_one_or_none()
        
        if existing:
            existing.total_input_tokens = total_input
            existing.total_output_tokens = total_output
            existing.total_tokens = total_input + total_output
            existing.total_cost_usd = total_cost
            existing.api_call_count = len(logs)
            existing.success_count = success_count
            existing.error_count = error_count
            existing.provider_breakdown = provider_breakdown
            existing.updated_at = datetime.utcnow()
            aggregate = existing
        else:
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
                api_call_count=len(logs),
                success_count=success_count,
                error_count=error_count,
                provider_breakdown=provider_breakdown,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow()
            )
            self.db.add(aggregate)
        
        await self.db.commit()
        await self.db.refresh(aggregate)
        
        return aggregate
