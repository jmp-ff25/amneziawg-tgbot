"""
Роутер для опроса статуса Celery-задач.

Бот (и любой клиент) после получения task_id поллит этот endpoint
пока статус не станет "done" или "failed".
"""

from __future__ import annotations

from celery.result import AsyncResult
from fastapi import APIRouter, HTTPException, status

from src.api.schemas.tasks import TaskStatus, TaskStatusResponse
from src.worker.celery_app import celery_app

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


@router.get("/{task_id}", response_model=TaskStatusResponse)
def get_task_status(task_id: str) -> TaskStatusResponse:
    result = AsyncResult(task_id, app=celery_app)

    if result.state == "PENDING":
        return TaskStatusResponse(task_id=task_id, status=TaskStatus.PENDING)

    if result.state == "SUCCESS":
        return TaskStatusResponse(
            task_id=task_id,
            status=TaskStatus.DONE,
            result=result.get(),
        )

    if result.state == "FAILURE":
        return TaskStatusResponse(
            task_id=task_id,
            status=TaskStatus.FAILED,
            error=str(result.result),
        )

    # RETRY / STARTED — всё ещё в процессе
    return TaskStatusResponse(task_id=task_id, status=TaskStatus.PENDING)
