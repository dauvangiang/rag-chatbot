from celery import Celery
from app.core.config import settings
import os
os.environ["CUDA_VISIBLE_DEVICES"] = "-1"

celery_app = Celery(
    "worker",
    broker=settings.CELERY_BROKER_URL,
    backend=settings.CELERY_RESULT_BACKEND
)

celery_app.conf.task_routes = {"app.worker.*": {"queue": "default"}}
celery_app.autodiscover_tasks(["app.worker"])
