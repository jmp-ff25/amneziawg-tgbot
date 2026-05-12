from __future__ import annotations

from sqlalchemy.orm import Session

from src.core.peer import Peer
from src.core.ports.peer_repository import AbstractPeerRepository
from src.infrastructure.db.models.peer import PeerModel


class PostgresPeerRepository(AbstractPeerRepository):
    def __init__(self, session: Session) -> None:
        self._session = session

    def save(self, peer: Peer) -> None:
        model = PeerModel(
            id=peer.id,
            public_key=peer.public_key,
            private_key=peer.private_key,
            preshared_key=peer.preshared_key,
            ip=peer.ip,
            vpn_link=peer.vpn_link,
            created_at=peer.created_at,
            user_id=peer.user_id,
        )
        self._session.add(model)
        self._session.commit()

    def get_by_id(self, peer_id: str) -> Peer | None:
        model = self._session.get(PeerModel, peer_id)
        if model is None:
            return None
        return Peer(
            id=model.id,
            public_key=model.public_key,
            private_key=model.private_key,
            preshared_key=model.preshared_key,
            ip=model.ip,
            vpn_link=model.vpn_link,
            created_at=model.created_at,
            user_id=model.user_id,
        )
