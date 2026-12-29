import os
from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

celery_app = Celery(
    "imgproc",
    broker=REDIS_URL,        # where tasks are queued
    backend=REDIS_URL,       # where task status/results are stored
    include=["app.tasks"],
)

celery_app.conf.update(
    task_acks_late=True,             # ack only AFTER the task finishes -> if a worker dies, task is redelivered
    worker_prefetch_multiplier=1,    # each worker takes one job at a time -> fair distribution
    task_track_started=True,         # lets us report STARTED (otherwise only PENDING/SUCCESS)
)
