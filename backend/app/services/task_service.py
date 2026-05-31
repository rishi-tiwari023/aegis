import asyncio
import uuid
from typing import Any, Callable, Dict

from loguru import logger

_tasks: Dict[str, Dict[str, Any]] = {}


class TaskService:
    @staticmethod
    def create_task() -> str:
        task_id = str(uuid.uuid4())
        _tasks[task_id] = {
            "task_id": task_id,
            "status": "PENDING",
            "result": None,
            "error": None,
        }
        return task_id

    @staticmethod
    def get_task(task_id: str) -> Dict[str, Any]:
        return _tasks.get(task_id)

    @staticmethod
    def update_task(
        task_id: str, status: str, result: Any = None, error: str = None
    ):
        if task_id in _tasks:
            _tasks[task_id]["status"] = status
            if result is not None:
                _tasks[task_id]["result"] = result
            if error is not None:
                _tasks[task_id]["error"] = error

    @staticmethod
    async def run_task_async(task_id: str, func: Callable, *args, **kwargs):
        TaskService.update_task(task_id, status="PROCESSING")
        try:
            if asyncio.iscoroutinefunction(func):
                result = await func(*args, **kwargs)
            else:
                result = await asyncio.to_thread(func, *args, **kwargs)

            TaskService.update_task(task_id, status="COMPLETED", result=result)
        except Exception as e:
            logger.error(f"Task {task_id} failed: {str(e)}")
            TaskService.update_task(task_id, status="FAILED", error=str(e))


task_service = TaskService()
