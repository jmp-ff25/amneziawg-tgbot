from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel


class TaskStatus(StrEnum):
    PENDING = "pending"
    DONE = "done"
    FAILED = "failed"


class TaskAcceptedResponse(BaseModel):
    """Возвращается при постановке задачи в очередь (HTTP 202)."""
    task_id: str
    status: TaskStatus = TaskStatus.PENDING


class TaskStatusResponse(BaseModel):
    """Возвращается при опросе статуса задачи."""
    task_id: str
    status: TaskStatus
    result: dict[str, Any] | None = None
    error: str | None = None
