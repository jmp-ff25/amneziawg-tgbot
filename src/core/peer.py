"""
Доменная сущность Peer.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone


@dataclass
class Peer:
    id: str
    public_key: str
    ip: str
    vpn_link: str
    private_key: str      # хранится для возможности восстановления конфига
    preshared_key: str
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    user_id: str | None = None
