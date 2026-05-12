"""
HTTP-роутер /api/v1/peers.

POST /peers   — ставит задачу в очередь, возвращает task_id (HTTP 202).
               Клиент поллит GET /tasks/{task_id} для получения результата.

GET  /peers/{id}/config — восстановить конфиг по peer_id (синхронно, из БД).
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from src.api.dependencies import get_peer_repository_dep
from src.api.schemas.peers import CreatePeerRequest, PeerResponse
from src.api.schemas.tasks import TaskAcceptedResponse
from src.config import settings
from src.core.ports.peer_repository import AbstractPeerRepository

router = APIRouter(prefix="/api/v1/peers", tags=["peers"])


@router.post(
    "",
    response_model=TaskAcceptedResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def create_peer(request: CreatePeerRequest) -> TaskAcceptedResponse:
    """
    Ставит задачу создания peer в очередь Celery.
    Возвращает task_id — используй GET /api/v1/tasks/{task_id} для опроса.

    Если Redis недоступен (нет в compose) — выполняет синхронно через eager mode.
    """
    from src.worker.tasks.peers import create_peer as create_peer_task

    task = create_peer_task.apply_async(
        kwargs={"host": request.host},
        # Если Redis не настроен — Celery выполнит задачу синхронно (CELERY_TASK_ALWAYS_EAGER)
    )
    return TaskAcceptedResponse(task_id=task.id)


@router.get("/{peer_id}/config", response_model=PeerResponse)
def get_peer_config(
    peer_id: str,
    repo: AbstractPeerRepository = Depends(get_peer_repository_dep),
) -> PeerResponse:
    """Возвращает конфиг peer по ID — для восстановления потерянной ссылки."""
    peer = repo.get_by_id(peer_id)
    if peer is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Peer not found")
    return PeerResponse.from_peer(peer)
