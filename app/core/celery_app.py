from celery import Celery


celery_app = Celery(
    "advanced_fastapi_project",
    broker="redis://redis:6379/0",
    backend="redis://redis:6379/0",
    include=[
        "app.tasks.heavy_task"
    ]
)

celery_app.conf.update(
    task_serializer="json",
    result_serializer="json",
    accept_content=["json"],
    timezone="Asia/Kolkata",
    enable_utc=False
)