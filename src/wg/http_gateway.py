"""
HTTP-клиент к wg-manager микросервису.

Реализует AbstractWgGateway — app не знает что за ним стоит docker exec.
В тестах заменяется на MockWgGateway без изменений в use case.
"""

from __future__ import annotations

import httpx

from src.core.ports.wg_gateway import AbstractWgGateway
from src.core.value_objects import ObfuscationParams, WgState
from src.wg.gateway import WgError


class WgManagerHttpGateway(AbstractWgGateway):
    """
    Проксирует вызовы AbstractWgGateway в HTTP-запросы к wg-manager.
    app использует именно этот класс в production.
    """

    def __init__(self, base_url: str, secret: str) -> None:
        self._base_url = base_url.rstrip("/")
        self._headers = {"X-Internal-Secret": secret}

    def _client(self) -> httpx.Client:
        return httpx.Client(base_url=self._base_url, headers=self._headers, timeout=15.0)

    def get_state(self) -> WgState:
        with self._client() as client:
            response = client.get("/internal/state")
            self._raise_for_status(response)
            data = response.json()

        obfs = ObfuscationParams(**data["obfs"])
        return WgState(
            server_public_key=data["server_public_key"],
            port=data["port"],
            obfs=obfs,
            used_ips=set(data["used_ips"]),
        )

    def get_subnet(self) -> str:
        with self._client() as client:
            response = client.get("/internal/subnet")
            self._raise_for_status(response)
            return response.json()["subnet"]

    def add_peer(self, public_key: str, preshared_key: str, allowed_ip: str) -> None:
        with self._client() as client:
            response = client.post(
                "/internal/peers",
                json={
                    "public_key": public_key,
                    "preshared_key": preshared_key,
                    "allowed_ip": allowed_ip,
                },
            )
            self._raise_for_status(response)

    def remove_peer(self, public_key: str) -> None:
        with self._client() as client:
            response = client.delete(f"/internal/peers/{public_key}")
            self._raise_for_status(response)

    @staticmethod
    def _raise_for_status(response: httpx.Response) -> None:
        if not response.is_success:
            detail = response.json().get("detail", response.text)
            raise WgError(f"wg-manager error {response.status_code}: {detail}")
