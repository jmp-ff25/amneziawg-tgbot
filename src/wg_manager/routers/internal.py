"""
Внутренний API wg-manager.
Доступен только из backend-net — не экспонируется наружу.
"""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from src.wg_manager.docker_gateway import DockerGatewayError, DockerWgManagerGateway
from src.wg_manager.schemas import AddPeerRequest, WgStateResponse

router = APIRouter(prefix="/internal", tags=["internal"])


def _get_gateway() -> DockerWgManagerGateway:
    return DockerWgManagerGateway()


@router.get("/state", response_model=WgStateResponse)
def get_state(gateway: DockerWgManagerGateway = Depends(_get_gateway)) -> WgStateResponse:
    try:
        state = gateway.get_state()
    except DockerGatewayError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))

    peers = [
        {"public_key": ip, "allowed_ip": ip}   # заменить на реальный парсинг
        for ip in state.used_ips
    ]
    return WgStateResponse(
        server_public_key=state.server_public_key,
        port=state.port,
        used_ips=list(state.used_ips),
        peers=peers,
        obfs=state.obfs.as_dict(),
    )


@router.get("/subnet")
def get_subnet(gateway: DockerWgManagerGateway = Depends(_get_gateway)) -> dict:
    try:
        return {"subnet": gateway.get_subnet()}
    except DockerGatewayError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))


@router.post("/peers", status_code=status.HTTP_201_CREATED)
def add_peer(
    request: AddPeerRequest,
    gateway: DockerWgManagerGateway = Depends(_get_gateway),
) -> dict:
    try:
        gateway.add_peer(
            public_key=request.public_key,
            preshared_key=request.preshared_key,
            allowed_ip=request.allowed_ip,
        )
    except DockerGatewayError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
    return {"status": "ok"}


@router.delete("/peers/{public_key}", status_code=status.HTTP_204_NO_CONTENT)
def remove_peer(
    public_key: str,
    gateway: DockerWgManagerGateway = Depends(_get_gateway),
) -> None:
    try:
        gateway.remove_peer(public_key)
    except DockerGatewayError as e:
        raise HTTPException(status_code=status.HTTP_503_SERVICE_UNAVAILABLE, detail=str(e))
