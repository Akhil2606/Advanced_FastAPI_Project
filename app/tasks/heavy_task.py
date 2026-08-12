import time

from app.core.celery_app import celery_app


@celery_app.task
def process_heavy_task(
    task_name: str
):
    time.sleep(10)

    return {
        "message": "Heavy task completed successfully",
        "task_name": task_name
    }