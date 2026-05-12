from __future__ import annotations

from abc import ABC, abstractmethod

from src.core.value_objects import WireGuardKeyPair


class AbstractKeyGenerator(ABC):
    """Генерация WireGuard ключей."""

    @abstractmethod
    def generate_keypair(self) -> WireGuardKeyPair: ...
