"""
In-memory реализация AbstractPeerRepository.

Используется до подключения PostgreSQL (Фаза 4).
Данные хранятся в памяти процесса — теряются при перезапуске.
"""

from __future__ import annotations

from src.core.peer import Peer
from src.core.ports.peer_repository import AbstractPeerRepository


class InMemoryPeerRepository(AbstractPeerRepository):
    def __init__(self) -> None:
        self._store: dict[str, Peer] = {}

    def save(self, peer: Peer) -> None:
        self._store[peer.id] = peer

    def get_by_id(self, peer_id: str) -> Peer | None:
        return self._store.get(peer_id)
