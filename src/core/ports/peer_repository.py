from __future__ import annotations

from abc import ABC, abstractmethod

from src.core.peer import Peer


class AbstractPeerRepository(ABC):
    """Хранение и получение peer'ов."""

    @abstractmethod
    def save(self, peer: Peer) -> None: ...

    @abstractmethod
    def get_by_id(self, peer_id: str) -> Peer | None: ...
