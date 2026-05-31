from fastapi import APIRouter, HTTPException

from app.schemas.tasks import TaskStatusResponse
from app.services.task_service import task_service

router = APIRouter()


@router.get("/{task_id}", response_model=TaskStatusResponse)
async def get_task_status(task_id: str):
    """
    Check the status of a background task.
    """
    task = task_service.get_task(task_id)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    return task
