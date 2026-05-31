from typing import Any, Optional

from pydantic import BaseModel


class TaskStatusResponse(BaseModel):
    task_id: str
    status: str  # PENDING, PROCESSING, COMPLETED, FAILED
    result: Optional[Any] = None
    error: Optional[str] = None
