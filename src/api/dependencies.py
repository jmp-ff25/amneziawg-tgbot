"""
FastAPI dependency injection.

Выбор реализаций на основе конфига:
  - WgGateway:       WgManagerHttpGateway (prod) / DockerWgGateway (local dev без compose)
  - PeerRepository:  PostgresPeerRepository (DATABASE_URL задан) / InMemoryPeerRepository
"""

from __future__ import annotations

from collections.abc import Generator

from fastapi import Depends
from sqlalchemy.orm import Session

from src.config import settings
from src.core.ports.peer_repository import AbstractPeerRepository
from src.core.ports.wg_gateway import AbstractWgGateway
from src.core.use_cases.create_peer import CreatePeerUseCase
from src.infrastructure.repositories.in_memory_peer_repository import InMemoryPeerRepository
from src.wg.keygen import SubprocessKeyGenerator

# ── WireGuard Gateway ─────────────────────────────────────────────────────────

def _build_wg_gateway() -> AbstractWgGateway:
    if settings.wg_manager_url and settings.wg_manager_secret:
        from src.wg.http_gateway import WgManagerHttpGateway
        return WgManagerHttpGateway(
            base_url=settings.wg_manager_url,
            secret=settings.wg_manager_secret,
        )
    # Fallback для локального запуска без compose (dev/тесты)
    from src.wg.gateway import DockerWgGateway
    return DockerWgGateway()


# ── Peer Repository ──────────────────────────────────────────────────────────

_in_memory_repo = InMemoryPeerRepository()


if settings.database_url:
    from src.infrastructure.db.session import get_session

    def _get_db_session() -> Generator[Session, None, None]:
        yield from get_session()

    def get_peer_repository_dep(
        session: Session = Depends(_get_db_session),
    ) -> AbstractPeerRepository:
        from src.infrastructure.repositories.postgres_peer_repository import PostgresPeerRepository
        return PostgresPeerRepository(session)

else:
    def get_peer_repository_dep() -> AbstractPeerRepository:  # type: ignore[misc]
        return _in_memory_repo


# ── Синглтоны ────────────────────────────────────────────────────────────────

_wg_gateway = _build_wg_gateway()
_key_generator = SubprocessKeyGenerator()


# ── Use Case Factory ─────────────────────────────────────────────────────────

def get_create_peer_use_case(
    repo: AbstractPeerRepository = Depends(get_peer_repository_dep),
) -> CreatePeerUseCase:
    return CreatePeerUseCase(
        wg_gateway=_wg_gateway,
        key_generator=_key_generator,
        peer_repository=repo,
    )
