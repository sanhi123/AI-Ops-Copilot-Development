"""Application-owned APScheduler lifecycle."""
import logging
from apscheduler.schedulers.background import BackgroundScheduler
from app.core.config import settings
from app.db.base import SessionLocal
from app.services.report_service import create_weekly_report

logger = logging.getLogger(__name__)

def run_weekly_report() -> None:
    db = SessionLocal()
    try:
        create_weekly_report(db)
    except Exception:
        db.rollback()
        logger.exception("Scheduled weekly report failed")
    finally:
        db.close()

def create_scheduler() -> BackgroundScheduler:
    scheduler = BackgroundScheduler(timezone=settings.REPORT_TIMEZONE)
    scheduler.add_job(run_weekly_report, "cron", id="weekly-commercial-report", day_of_week=settings.REPORT_SCHEDULE_DAY, hour=settings.REPORT_SCHEDULE_HOUR, minute=0, replace_existing=True, coalesce=True, max_instances=1)
    return scheduler
