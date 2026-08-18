from __future__ import annotations

import logging

from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger

from .config import get_settings
from .db.session import init_db
from .logging_config import setup_logging
from .pipeline import run_daily

logger = logging.getLogger(__name__)


def start() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    init_db(settings.database_url)

    daily_time = settings.schedule.get("daily_time", "08:00")
    hour, minute = (int(p) for p in daily_time.split(":"))

    scheduler = BlockingScheduler()
    scheduler.add_job(
        lambda: run_daily(settings),
        CronTrigger(hour=hour, minute=minute),
        id="daily_leadgen_run",
        name="Taeglicher Lead-Generation-Lauf",
    )
    logger.info("Scheduler gestartet - taeglicher Lauf um %02d:%02d Uhr", hour, minute)
    scheduler.start()


if __name__ == "__main__":
    start()
