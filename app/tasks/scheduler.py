import logging

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

logger = logging.getLogger("app.tasks")
_scheduler: BackgroundScheduler | None = None


def start_scheduler() -> None:
    global _scheduler
    _scheduler = BackgroundScheduler()

    # Check deadlines every 4 hours and send reminder emails for missing submissions
    from app.tasks.deadline_checker import check_deadlines_and_remind
    _scheduler.add_job(
        check_deadlines_and_remind,
        trigger=IntervalTrigger(hours=4),
        id="deadline_checker",
        name="Deadline Checker",
        replace_existing=True,
        misfire_grace_time=3600,
    )

    _scheduler.start()
    logger.info("APScheduler started with %d jobs", len(_scheduler.get_jobs()))


def stop_scheduler() -> None:
    if _scheduler and _scheduler.running:
        _scheduler.shutdown()
        logger.info("APScheduler stopped")
