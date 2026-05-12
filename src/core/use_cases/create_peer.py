"""
Use case: создание нового WireGuard peer.

Зависит только от абстракций (ports.py) — никакого docker, subprocess, FastAPI.
Порядок операций гарантирует consistency:
    wg show (source of truth) → IP → keygen → wg set → persist
"""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from src.core.ip_allocator import allocate_ip
from src.core.peer import Peer
from src.core.ports.key_generator import AbstractKeyGenerator
from src.core.ports.peer_repository import AbstractPeerRepository
from src.core.ports.wg_gateway import AbstractWgGateway
from src.vpn.link_builder import generate_vpn_link


@dataclass(frozen=True)
class CreatePeerInput:
    host: str


@dataclass(frozen=True)
class CreatePeerOutput:
    peer: Peer


class CreatePeerUseCase:
    def __init__(
        self,
        wg_gateway: AbstractWgGateway,
        key_generator: AbstractKeyGenerator,
        peer_repository: AbstractPeerRepository,
    ) -> None:
        self._wg = wg_gateway
        self._keys = key_generator
        self._repo = peer_repository

    def execute(self, input: CreatePeerInput) -> CreatePeerOutput:
        wg_state = self._wg.get_state()
        subnet = self._wg.get_subnet()

        client_ip = allocate_ip(wg_state.used_ips, subnet)
        keys = self._keys.generate_keypair()

        # Точка частичного сбоя: если wg set упал — ни peer, ни запись в repo не создаются.
        self._wg.add_peer(
            public_key=keys.public_key,
            preshared_key=keys.preshared_key,
            allowed_ip=client_ip,
        )

        vpn_link = generate_vpn_link(
            client_private_key=keys.private_key,
            client_public_key=keys.public_key,
            preshared_key=keys.preshared_key,
            client_ip=client_ip,
            server_public_key=wg_state.server_public_key,
            host=input.host,
            port=wg_state.port,
            obfs=wg_state.obfs,
        )

        peer = Peer(
            id=str(uuid.uuid4()),
            public_key=keys.public_key,
            ip=client_ip,
            vpn_link=vpn_link,
            private_key=keys.private_key,
            preshared_key=keys.preshared_key,
        )

        self._repo.save(peer)

        return CreatePeerOutput(peer=peer)
