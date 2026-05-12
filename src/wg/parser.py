"""
Парсинг вывода wg show и wg0.conf.
Все функции чистые — принимают строку, возвращают данные.

Value objects (ObfuscationParams, WgState) живут в core.value_objects,
чтобы на них могли ссылаться другие слои без зависимости от wg/.
"""

from __future__ import annotations

import re

from src.core.value_objects import ObfuscationParams, WgState


class WgParseError(Exception):
    pass


_OBFS_KEYS = {"jc", "jmin", "jmax", "s1", "s2", "h1", "h2", "h3", "h4"}


def parse_wg_show(output: str) -> WgState:
    """
    Парсит вывод `wg show wg0`.

    Извлекает:
    - публичный ключ сервера
    - порт
    - obfuscation параметры (Amnezia AWG)
    - множество занятых IP (из allowed ips каждого peer)
    """
    server_public_key: str | None = None
    port: int | None = None
    used_ips: set[str] = set()
    obfs_raw: dict[str, str] = {}

    for line in output.splitlines():
        line = line.strip()
        if not line or ":" not in line:
            continue

        key, _, value = line.partition(":")
        key = key.strip().lower()
        value = value.strip()

        if key == "public key" and server_public_key is None:
            server_public_key = value

        elif key == "listening port":
            port = int(value)

        elif key == "allowed ips":
            ip = value.split("/")[0]
            used_ips.add(ip)

        elif key in _OBFS_KEYS:
            obfs_raw[key] = value

    if server_public_key is None:
        raise WgParseError("server public key not found in wg show output")
    if port is None:
        raise WgParseError("listening port not found in wg show output")

    try:
        obfs = ObfuscationParams(
            Jc=obfs_raw["jc"],
            Jmin=obfs_raw["jmin"],
            Jmax=obfs_raw["jmax"],
            S1=obfs_raw["s1"],
            S2=obfs_raw["s2"],
            H1=obfs_raw["h1"],
            H2=obfs_raw["h2"],
            H3=obfs_raw["h3"],
            H4=obfs_raw["h4"],
        )
    except KeyError as e:
        raise WgParseError(f"missing obfuscation parameter: {e}") from e

    return WgState(
        server_public_key=server_public_key,
        port=port,
        obfs=obfs,
        used_ips=used_ips,
    )


def parse_subnet(conf_output: str) -> str:
    """
    Парсит содержимое wg0.conf и возвращает префикс подсети.

    Пример:
        Address = 10.8.1.1/24  →  "10.8.1."
    """
    match = re.search(r"Address\s*=\s*([0-9.]+)/\d+", conf_output)
    if not match:
        raise WgParseError("Address not found in wg0.conf")

    base_ip = match.group(1)
    parts = base_ip.split(".")
    if len(parts) != 4:
        raise WgParseError(f"unexpected IP format: {base_ip}")

    return ".".join(parts[:3]) + "."
