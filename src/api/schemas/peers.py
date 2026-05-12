from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from src.core.peer import Peer


class CreatePeerRequest(BaseModel):
    host: str = Field(..., description="Публичный IP или домен сервера")


class PeerResponse(BaseModel):
    peer_id: str
    public_key: str
    ip: str
    created_at: datetime
    vpn_link: str

    @classmethod
    def from_peer(cls, peer: Peer) -> "PeerResponse":
        return cls(
            peer_id=peer.id,
            public_key=peer.public_key,
            ip=peer.ip,
            created_at=peer.created_at,
            vpn_link=peer.vpn_link,
        )
