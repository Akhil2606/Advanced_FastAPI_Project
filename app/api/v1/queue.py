from fastapi import APIRouter

from app.tasks.heavy_task import process_heavy_task


router = APIRouter()


@router.post("/queue/tasks")
def create_queue_task(
    task_name: str
):
    task = process_heavy_task.delay(
        task_name
    )

    return {
        "message": "Task submitted successfully",
        "task_id": task.id,
        "status": "QUEUED"
    }


@router.get("/queue/tasks/{task_id}")
def get_queue_task_status(
    task_id: str
):
    task = process_heavy_task.AsyncResult(
        task_id
    )

    response = {
        "task_id": task_id,
        "status": task.status
    }

    if task.ready():
        response["result"] = task.result

    return response