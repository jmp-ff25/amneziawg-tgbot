"""
Генератор vpn:// ссылок в формате Amnezia.

Чистая функция: принимает все параметры, возвращает строку.
Импортирует ObfuscationParams из core (не из wg/) — направление зависимости правильное.
"""

from __future__ import annotations

import base64
import json
import zlib

from src.core.value_objects import ObfuscationParams


def generate_vpn_link(
    *,
    client_private_key: str,
    client_public_key: str,
    preshared_key: str,
    client_ip: str,
    server_public_key: str,
    host: str,
    port: int,
    obfs: ObfuscationParams,
    dns1: str = "1.1.1.1",
    dns2: str = "1.0.0.1",
    mtu: str = "1376",
    keepalive: str = "25",
) -> str:
    """
    Генерирует vpn:// ссылку в формате Amnezia.

    Формат: vpn:// + base64url(0x00000000 + zlib(json))
    """
    obfs_dict = obfs.as_dict()

    wg_config = _build_wg_config(
        client_ip=client_ip,
        client_private_key=client_private_key,
        obfs=obfs_dict,
        server_public_key=server_public_key,
        preshared_key=preshared_key,
        host=host,
        port=port,
        dns1=dns1,
        dns2=dns2,
        keepalive=keepalive,
    )

    last_config = {
        **obfs_dict,
        "allowed_ips": ["0.0.0.0/0", "::/0"],
        "clientId": client_public_key,
        "client_ip": client_ip,
        "client_priv_key": client_private_key,
        "client_pub_key": client_public_key,
        "config": wg_config,
        "hostName": host,
        "mtu": mtu,
        "persistent_keep_alive": keepalive,
        "port": port,
        "psk_key": preshared_key,
        "server_pub_key": server_public_key,
    }

    payload = {
        "containers": [
            {
                "awg": {
                    **obfs_dict,
                    "last_config": json.dumps(last_config, indent=4),
                    "port": str(port),
                    "transport_proto": "udp",
                },
                "container": "amnezia-awg",
            }
        ],
        "defaultContainer": "amnezia-awg",
        "description": "My VPN",
        "dns1": dns1,
        "dns2": dns2,
        "hostName": host,
    }

    raw = json.dumps(payload, separators=(",", ":")).encode()
    compressed = zlib.compress(raw)
    encoded = base64.urlsafe_b64encode(b"\x00\x00\x00\x00" + compressed).decode().rstrip("=")

    return f"vpn://{encoded}"


def _build_wg_config(
    *,
    client_ip: str,
    client_private_key: str,
    obfs: dict[str, str],
    server_public_key: str,
    preshared_key: str,
    host: str,
    port: int,
    dns1: str,
    dns2: str,
    keepalive: str,
) -> str:
    obfs_lines = "\n".join(f"{k} = {v}" for k, v in obfs.items())
    return (
        f"[Interface]\n"
        f"Address = {client_ip}/32\n"
        f"DNS = {dns1}, {dns2}\n"
        f"PrivateKey = {client_private_key}\n"
        f"{obfs_lines}\n"
        f"\n"
        f"[Peer]\n"
        f"PublicKey = {server_public_key}\n"
        f"PresharedKey = {preshared_key}\n"
        f"AllowedIPs = 0.0.0.0/0, ::/0\n"
        f"Endpoint = {host}:{port}\n"
        f"PersistentKeepalive = {keepalive}\n"
    )
