"""
Pydantic-схемы внутреннего API wg-manager.

Строгая валидация: никакого произвольного input не проходит дальше.
"""

from __future__ import annotations

import re
from ipaddress import IPv4Address

from pydantic import BaseModel, field_validator

# WireGuard public key — 44 символа base64
_WG_KEY_RE = re.compile(r"^[A-Za-z0-9+/]{43}=$")


def _validate_wg_key(v: str) -> str:
    if not _WG_KEY_RE.match(v):
        raise ValueError("invalid WireGuard key format")
    return v


class AddPeerRequest(BaseModel):
    public_key: str
    preshared_key: str
    allowed_ip: str    # например "10.8.1.5"

    @field_validator("public_key", "preshared_key")
    @classmethod
    def validate_key(cls, v: str) -> str:
        return _validate_wg_key(v)

    @field_validator("allowed_ip")
    @classmethod
    def validate_ip(cls, v: str) -> str:
        IPv4Address(v)   # бросит ValueError если невалидный
        return v


class PeerInfo(BaseModel):
    public_key: str
    allowed_ip: str


class WgStateResponse(BaseModel):
    server_public_key: str
    port: int
    used_ips: list[str]
    peers: list[PeerInfo]
    obfs: dict[str, str]
