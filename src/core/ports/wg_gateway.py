from __future__ import annotations

from abc import ABC, abstractmethod

from src.core.value_objects import WgState


class AbstractWgGateway(ABC):
    """Взаимодействие с WireGuard: чтение состояния и управление peers."""

    @abstractmethod
    def get_state(self) -> WgState: ...

    @abstractmethod
    def get_subnet(self) -> str: ...

    @abstractmethod
    def add_peer(self, public_key: str, preshared_key: str, allowed_ip: str) -> None: ...

    @abstractmethod
    def remove_peer(self, public_key: str) -> None: ...
