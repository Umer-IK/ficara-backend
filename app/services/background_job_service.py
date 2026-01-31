"""
Background Job Queue System
For token usage aggregation and other async tasks
"""

from datetime import datetime, timedelta
from typing import Optional, Dict, Any
from uuid import UUID
from enum import Enum
import json

from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, Index, Text
from sqlalchemy.dialects.postgresql import UUID as PG_UUID, JSON


class JobStatus(str, Enum):
    """Status of a background job"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"


class BackgroundJob:
    """Background job record"""
    
    __tablename__ = "background_jobs"
    
    id: UUID = Column(PG_UUID, primary_key=True, default=uuid4)
    
    # Job details
    job_type: str = Column(String(100), nullable=False)  # e.g., "token_aggregation", "invitation_cleanup"
    status: str = Column(String(20), default=JobStatus.PENDING.value)
    priority: int = Column(Integer, default=5)  # 1 (high) to 10 (low)
    
    # Parameters for the job
    params: Dict[str, Any] = Column(JSON, nullable=True)
    
    # Execution info
    started_at: Optional[datetime] = Column(DateTime, nullable=True)
    completed_at: Optional[datetime] = Column(DateTime, nullable=True)
    failed_at: Optional[datetime] = Column(DateTime, nullable=True)
    
    # Result/Error
    result: Optional[str] = Column(Text, nullable=True)  # JSON stringified result
    error_message: Optional[str] = Column(Text, nullable=True)
    retry_count: int = Column(Integer, default=0)
    max_retries: int = Column(Integer, default=3)
    
    # Scheduling
    scheduled_for: datetime = Column(DateTime, nullable=False)  # When to run
    created_at: datetime = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at: datetime = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Indexes
    __table_args__ = (
        Index('idx_jobs_status_scheduled', 'status', 'scheduled_for'),
        Index('idx_jobs_type', 'job_type'),
        Index('idx_jobs_created', 'created_at'),
    )


# ============================================================================
# BACKGROUND JOB SERVICE
# ============================================================================

class BackgroundJobService:
    """Service to manage background jobs"""
    
    def __init__(self, db_session):
        self.db = db_session
    
    async def queue_job(
        self,
        job_type: str,
        params: Optional[Dict[str, Any]] = None,
        priority: int = 5,
        delay_seconds: int = 0,
        max_retries: int = 3
    ) -> BackgroundJob:
        """Queue a new background job"""
        
        job = BackgroundJob(
            job_type=job_type,
            params=params or {},
            priority=priority,
            max_retries=max_retries,
            scheduled_for=datetime.utcnow() + timedelta(seconds=delay_seconds),
            status=JobStatus.PENDING.value
        )
        
        self.db.add(job)
        await self.db.commit()
        
        return job
    
    async def get_pending_jobs(self, limit: int = 10) -> list[BackgroundJob]:
        """Get pending jobs that are ready to run"""
        
        now = datetime.utcnow()
        jobs = await self.db.query(BackgroundJob).filter(
            BackgroundJob.status == JobStatus.PENDING.value,
            BackgroundJob.scheduled_for <= now
        ).order_by(
            BackgroundJob.priority.asc(),  # Lower number = higher priority
            BackgroundJob.created_at.asc()  # FIFO for same priority
        ).limit(limit).all()
        
        return jobs
    
    async def start_job(self, job_id: UUID) -> BackgroundJob:
        """Mark job as processing"""
        
        job = await self.db.query(BackgroundJob).filter(
            BackgroundJob.id == job_id
        ).first()
        
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        job.status = JobStatus.PROCESSING.value
        job.started_at = datetime.utcnow()
        await self.db.commit()
        
        return job
    
    async def complete_job(
        self,
        job_id: UUID,
        result: Optional[Dict[str, Any]] = None
    ) -> BackgroundJob:
        """Mark job as completed"""
        
        job = await self.db.query(BackgroundJob).filter(
            BackgroundJob.id == job_id
        ).first()
        
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        job.status = JobStatus.COMPLETED.value
        job.completed_at = datetime.utcnow()
        if result:
            job.result = json.dumps(result)
        await self.db.commit()
        
        return job
    
    async def fail_job(
        self,
        job_id: UUID,
        error_message: str
    ) -> BackgroundJob:
        """Mark job as failed and retry if possible"""
        
        job = await self.db.query(BackgroundJob).filter(
            BackgroundJob.id == job_id
        ).first()
        
        if not job:
            raise ValueError(f"Job {job_id} not found")
        
        job.retry_count += 1
        job.error_message = error_message
        job.failed_at = datetime.utcnow()
        
        if job.retry_count < job.max_retries:
            # Reschedule with exponential backoff
            delay = min(300, 60 * (2 ** (job.retry_count - 1)))  # Max 5 minutes
            job.status = JobStatus.PENDING.value
            job.scheduled_for = datetime.utcnow() + timedelta(seconds=delay)
        else:
            # Max retries exceeded
            job.status = JobStatus.FAILED.value
        
        await self.db.commit()
        
        return job
    
    async def cleanup_old_jobs(self, days: int = 30):
        """Clean up completed/failed jobs older than N days"""
        
        cutoff_date = datetime.utcnow() - timedelta(days=days)
        
        deleted = await self.db.query(BackgroundJob).filter(
            BackgroundJob.updated_at < cutoff_date,
            BackgroundJob.status.in_([JobStatus.COMPLETED.value, JobStatus.FAILED.value])
        ).delete()
        
        await self.db.commit()
        
        return deleted


# ============================================================================
# JOB HANDLERS
# ============================================================================

class JobHandlers:
    """Handlers for specific job types"""
    
    @staticmethod
    async def handle_token_aggregation(db_session, params: Dict[str, Any]):
        """Handle token usage aggregation job"""
        
        from app.services.token_aggregation_job import TokenAggregationJob
        
        scope = params.get("scope")
        user_id = params.get("user_id")
        organization_id = params.get("organization_id")
        
        job = TokenAggregationJob(db_session)
        await job.aggregate_token_usage(
            scope=scope,
            user_id=user_id,
            organization_id=organization_id,
            lookback_days=1
        )
        
        return {"status": "success", "scope": scope}
    
    @staticmethod
    async def handle_invitation_cleanup(db_session, params: Dict[str, Any]):
        """Handle expired invitation cleanup"""
        
        from app.services.organization_invitation_service import OrganizationInvitationService
        
        service = OrganizationInvitationService(db_session)
        count = await service.cleanup_expired_invitations()
        
        return {"status": "success", "expired_count": count}
    
    # Add more handlers as needed


# ============================================================================
# JOB RUNNER
# ============================================================================

class BackgroundJobRunner:
    """Runner to process background jobs"""
    
    JOB_HANDLERS = {
        "token_aggregation": JobHandlers.handle_token_aggregation,
        "invitation_cleanup": JobHandlers.handle_invitation_cleanup,
    }
    
    def __init__(self, db_session):
        self.db = db_session
        self.service = BackgroundJobService(db_session)
    
    async def run_pending_jobs(self, limit: int = 10):
        """Get and run pending jobs"""
        
        jobs = await self.service.get_pending_jobs(limit)
        
        for job in jobs:
            await self.run_job(job.id)
    
    async def run_job(self, job_id: UUID):
        """Run a specific job"""
        
        try:
            # Start job
            job = await self.service.start_job(job_id)
            
            # Get handler
            handler = self.JOB_HANDLERS.get(job.job_type)
            if not handler:
                raise ValueError(f"Unknown job type: {job.job_type}")
            
            # Execute handler
            result = await handler(self.db, job.params)
            
            # Mark as complete
            await self.service.complete_job(job_id, result)
            
        except Exception as e:
            # Mark as failed (with retry)
            await self.service.fail_job(job_id, str(e))
