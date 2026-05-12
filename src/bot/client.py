"""
HTTP-клиент для обращения к FastAPI из Telegram-бота.

Бот не вызывает use cases напрямую — только через API.
Это позволяет запускать бота и API как отдельные процессы.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import httpx


class ApiError(Exception):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        super().__init__(f"API error {status_code}: {detail}")


@dataclass
class PeerData:
    peer_id: str
    public_key: str
    ip: str
    created_at: datetime
    vpn_link: str


@dataclass
class TaskResult:
    task_id: str
    status: str                    # "pending" | "done" | "failed"
    peer: PeerData | None = None
    error: str | None = None


class ApiClient:
    def __init__(self, base_url: str) -> None:
        self._base_url = base_url.rstrip("/")

    async def enqueue_create_peer(self, host: str) -> str:
        """Ставит задачу в очередь, возвращает task_id."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.post(
                f"{self._base_url}/api/v1/peers",
                json={"host": host},
            )
            if not response.is_success:
                detail = response.json().get("detail", response.text)
                raise ApiError(response.status_code, detail)
            return response.json()["task_id"]

    async def get_task_status(self, task_id: str) -> TaskResult:
        """Возвращает текущий статус и результат задачи."""
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(f"{self._base_url}/api/v1/tasks/{task_id}")
            if not response.is_success:
                detail = response.json().get("detail", response.text)
                raise ApiError(response.status_code, detail)

        data = response.json()
        peer = None
        if data["status"] == "done" and data.get("result"):
            r = data["result"]
            peer = PeerData(
                peer_id=r["peer_id"],
                public_key=r["public_key"],
                ip=r["ip"],
                created_at=datetime.fromisoformat(r["created_at"]),
                vpn_link=r["vpn_link"],
            )
        return TaskResult(
            task_id=task_id,
            status=data["status"],
            peer=peer,
            error=data.get("error"),
        )

    async def create_peer(self, host: str) -> PeerData:
        async with httpx.AsyncClient(timeout=30.0) as client:
            response = await client.post(
                f"{self._base_url}/api/v1/peers",
                json={"host": host},
            )
            if not response.is_success:
                detail = response.json().get("detail", response.text)
                raise ApiError(response.status_code, detail)

            data = response.json()
            return PeerData(
                peer_id=data["peer_id"],
                public_key=data["public_key"],
                ip=data["ip"],
                created_at=datetime.fromisoformat(data["created_at"]),
                vpn_link=data["vpn_link"],
            )

    async def get_peer_config(self, peer_id: str) -> PeerData:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                f"{self._base_url}/api/v1/peers/{peer_id}/config",
            )
            if not response.is_success:
                detail = response.json().get("detail", response.text)
                raise ApiError(response.status_code, detail)

            data = response.json()
            return PeerData(
                peer_id=data["peer_id"],
                public_key=data["public_key"],
                ip=data["ip"],
                created_at=datetime.fromisoformat(data["created_at"]),
                vpn_link=data["vpn_link"],
            )
