"""
Scheduler Configuration - Background Jobs & Token Aggregation
"""

from datetime import datetime, timedelta
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger

from app.services.token_aggregation_job import run_token_aggregation_job
from app.services.background_job_service import BackgroundJobRunner
from app.services.organization_invitation_service import OrganizationInvitationService
from app.config.database import SessionLocal


class SchedulerManager:
    """Manages background job scheduler"""
    
    def __init__(self):
        self.scheduler = BackgroundScheduler()
    
    def start(self):
        """Start the scheduler with all jobs"""
        
        # Token aggregation job - every hour
        self.scheduler.add_job(
            self._run_token_aggregation,
            trigger=IntervalTrigger(hours=1),
            id='token_aggregation',
            name='Token Usage Aggregation',
            coalesce=True,
            max_instances=1
        )
        
        # Background job processor - every 5 minutes
        self.scheduler.add_job(
            self._run_background_jobs,
            trigger=IntervalTrigger(minutes=5),
            id='background_job_processor',
            name='Background Job Processor',
            coalesce=True,
            max_instances=1
        )
        
        # Cleanup expired invitations - daily at 2 AM
        self.scheduler.add_job(
            self._cleanup_invitations,
            trigger=CronTrigger(hour=2, minute=0),
            id='cleanup_invitations',
            name='Cleanup Expired Invitations',
            coalesce=True,
            max_instances=1
        )
        
        # Cleanup old background jobs - daily at 3 AM
        self.scheduler.add_job(
            self._cleanup_jobs,
            trigger=CronTrigger(hour=3, minute=0),
            id='cleanup_jobs',
            name='Cleanup Old Jobs',
            coalesce=True,
            max_instances=1
        )
        
        self.scheduler.start()
        print("Scheduler started with 4 jobs")
    
    def stop(self):
        """Stop the scheduler"""
        if self.scheduler.running:
            self.scheduler.shutdown()
            print("Scheduler stopped")
    
    @staticmethod
    async def _run_token_aggregation():
        """Run token aggregation for all users and orgs"""
        db = SessionLocal()
        try:
            await run_token_aggregation_job(db)
        except Exception as e:
            print(f"Token aggregation error: {e}")
        finally:
            db.close()
    
    @staticmethod
    async def _run_background_jobs():
        """Process pending background jobs"""
        db = SessionLocal()
        try:
            runner = BackgroundJobRunner(db)
            await runner.run_pending_jobs(limit=10)
        except Exception as e:
            print(f"Background job error: {e}")
        finally:
            db.close()
    
    @staticmethod
    async def _cleanup_invitations():
        """Mark expired invitations"""
        db = SessionLocal()
        try:
            service = OrganizationInvitationService(db)
            count = await service.cleanup_expired_invitations()
            print(f"Marked {count} invitations as expired")
        except Exception as e:
            print(f"Invitation cleanup error: {e}")
        finally:
            db.close()
    
    @staticmethod
    async def _cleanup_jobs():
        """Cleanup old background jobs"""
        db = SessionLocal()
        try:
            from app.services.background_job_service import BackgroundJobService
            service = BackgroundJobService(db)
            deleted = await service.cleanup_old_jobs(days=30)
            print(f"Deleted {deleted} old jobs")
        except Exception as e:
            print(f"Job cleanup error: {e}")
        finally:
            db.close()


# Global scheduler instance
scheduler_manager = SchedulerManager()


def start_scheduler():
    """Start scheduler on app startup"""
    scheduler_manager.start()


def stop_scheduler():
    """Stop scheduler on app shutdown"""
    scheduler_manager.stop()
