from celery import Celery
from celery.schedules import crontab
from app.core.config import settings

celery_app = Celery(
    "daily_report",
    broker=settings.REDIS_URL,
    backend=settings.REDIS_URL,
)

celery_app.conf.update(
    timezone="Asia/Shanghai",
    enable_utc=True,
    beat_schedule={
        # 每天 17:30 首次提醒
        "daily-reminder-1730": {
            "task": "app.tasks.reminder.send_daily_reminder",
            "schedule": crontab(hour=9, minute=30),  # UTC 9:30 = CST 17:30
            "args": ["first"],
        },
        # 每天 20:00 二次提醒
        "daily-reminder-2000": {
            "task": "app.tasks.reminder.send_daily_reminder",
            "schedule": crontab(hour=12, minute=0),  # UTC 12:00 = CST 20:00
            "args": ["second"],
        },
    },
)

celery_app.autodiscover_tasks(["app.tasks"])
