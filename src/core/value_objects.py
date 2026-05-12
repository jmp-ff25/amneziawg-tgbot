"""
Доменные value objects.

Живут в core — никаких зависимостей от инфраструктуры.
Импортируются инфраструктурными модулями (wg, vpn), а не наоборот.
"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class ObfuscationParams:
    """Параметры обфускации трафика (Amnezia AWG)."""

    Jc: str
    Jmin: str
    Jmax: str
    S1: str
    S2: str
    H1: str
    H2: str
    H3: str
    H4: str

    def as_dict(self) -> dict[str, str]:
        return {
            "Jc": self.Jc,
            "Jmin": self.Jmin,
            "Jmax": self.Jmax,
            "S1": self.S1,
            "S2": self.S2,
            "H1": self.H1,
            "H2": self.H2,
            "H3": self.H3,
            "H4": self.H4,
        }


@dataclass
class WgState:
    """
    Текущее состояние WireGuard интерфейса.

    Получается из wg show — является source of truth для занятых IP.
    """

    server_public_key: str
    port: int
    obfs: ObfuscationParams
    used_ips: set[str] = field(default_factory=set)


@dataclass(frozen=True)
class WireGuardKeyPair:
    """Сгенерированная пара ключей + pre-shared key."""

    private_key: str
    public_key: str
    preshared_key: str
