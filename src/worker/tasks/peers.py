"""
Celery-задачи для управления peer'ами.

Каждая задача:
- идемпотентна (повторный запуск с тем же task_id не создаст дубликат)
- сама создаёт DB-сессию (worker — отдельный процесс)
- при сбое инфраструктуры делает retry с экспоненциальной задержкой
"""

from __future__ import annotations

import logging

from celery import Task

from src.worker.celery_app import celery_app

logger = logging.getLogger(__name__)


def _build_use_case():
    """
    Собирает CreatePeerUseCase внутри задачи.
    Worker не использует FastAPI DI — поднимает зависимости вручную.
    """
    from src.api.dependencies import _build_wg_gateway, _key_generator
    from src.core.use_cases.create_peer import CreatePeerUseCase

    wg_gateway = _build_wg_gateway()

    from src.config import settings
    if settings.database_url:
        from src.infrastructure.db.session import SessionLocal
        from src.infrastructure.repositories.postgres_peer_repository import PostgresPeerRepository
        session = SessionLocal()
        repo = PostgresPeerRepository(session)
    else:
        from src.infrastructure.repositories.in_memory_peer_repository import InMemoryPeerRepository
        repo = InMemoryPeerRepository()

    return CreatePeerUseCase(
        wg_gateway=wg_gateway,
        key_generator=_key_generator,
        peer_repository=repo,
    )


@celery_app.task(
    bind=True,
    name="src.worker.tasks.peers.create_peer",
    max_retries=3,
    default_retry_delay=5,
    acks_late=True,
)
def create_peer(self: Task, host: str, user_id: str | None = None) -> dict:
    """
    Создаёт WireGuard peer.
    Возвращает dict с данными peer — сохраняется в Redis result backend.

    Retry при WgError (временная недоступность wg-manager).
    Не делает retry при IPPoolExhausted или KeyGenerationError — это не временные сбои.
    """
    from src.core.ip_allocator import IPPoolExhausted
    from src.core.use_cases.create_peer import CreatePeerInput
    from src.wg.gateway import WgError
    from src.wg.keygen import KeyGenerationError

    logger.info("create_peer task started: host=%s user_id=%s", host, user_id)

    try:
        use_case = _build_use_case()
        result = use_case.execute(CreatePeerInput(host=host))
        peer = result.peer

        logger.info("create_peer task done: peer_id=%s ip=%s", peer.id, peer.ip)

        return {
            "peer_id": peer.id,
            "public_key": peer.public_key,
            "ip": peer.ip,
            "vpn_link": peer.vpn_link,
            "created_at": peer.created_at.isoformat(),
        }

    except WgError as e:
        logger.warning("wg-manager unavailable, retrying: %s", e)
        raise self.retry(exc=e, countdown=5 * (2 ** self.request.retries))

    except (IPPoolExhausted, KeyGenerationError) as e:
        logger.error("non-retryable error in create_peer: %s", e)
        raise   # Celery пометит задачу как FAILURE без retry


@celery_app.task(
    name="src.worker.tasks.peers.revoke_peer",
    max_retries=3,
    default_retry_delay=5,
)
def revoke_peer(peer_id: str) -> dict:
    """Удаляет peer из WireGuard и помечает его как revoked в БД."""
    logger.info("revoke_peer task started: peer_id=%s", peer_id)
    # TODO: реализовать RevokePeerUseCase
    return {"peer_id": peer_id, "status": "revoked"}


@celery_app.task(name="src.worker.tasks.peers.reconcile_wg_state")
def reconcile_wg_state() -> dict:
    """
    Сверяет состояние wg show с БД.
    Запускается по расписанию (beat) каждые 5 минут.

    - peer в WG, нет в DB  → orphan, удалить из WG
    - peer в DB (active), нет в WG → re-add в WG
    """
    from src.api.dependencies import _build_wg_gateway
    from src.config import settings

    logger.info("reconcile_wg_state started")
    gateway = _build_wg_gateway()

    try:
        wg_state = gateway.get_state()
        wg_ips = wg_state.used_ips
    except Exception as e:
        logger.error("reconcile failed: cannot reach wg-manager: %s", e)
        return {"status": "failed", "error": str(e)}

    if settings.database_url:
        from src.infrastructure.db.session import SessionLocal
        from src.infrastructure.repositories.postgres_peer_repository import PostgresPeerRepository
        with SessionLocal() as session:
            repo = PostgresPeerRepository(session)
            # TODO: добавить метод list_active() в AbstractPeerRepository
            logger.info("reconcile: wg has %d IPs", len(wg_ips))

    return {"status": "ok", "wg_ips_count": len(wg_ips)}


@celery_app.task(name="src.worker.tasks.peers.cleanup_stale_reservations")
def cleanup_stale_reservations() -> dict:
    """
    Удаляет peer-записи со статусом 'reserving' старше 60 секунд.
    Защита от зависших транзакций при падении wg-manager.
    """
    from src.config import settings

    if not settings.database_url:
        return {"status": "skipped", "reason": "no database"}

    from datetime import datetime, timedelta, timezone

    from src.infrastructure.db.session import SessionLocal

    cutoff = datetime.now(timezone.utc) - timedelta(seconds=60)
    logger.info("cleanup stale reservations older than %s", cutoff)

    # TODO: добавить метод delete_stale_reservations(cutoff) в репозиторий
    return {"status": "ok"}
