"""Development worker/scheduler wiring; no domain mutations."""
import os

from celery import Celery

app = Celery("redai", broker=os.environ["REDIS_URL"])
app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    task_ignore_result=True,
    timezone="UTC",
    enable_utc=True,
)
