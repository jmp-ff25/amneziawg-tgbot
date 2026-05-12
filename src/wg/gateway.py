"""
DockerWgGateway — управление WireGuard внутри Docker-контейнера.

Реализует AbstractWgGateway (src/core/ports.py) через structural subtyping.
Все docker exec вызовы — через subprocess.run со списком аргументов (без shell=True).
PSK передаётся через stdin.
"""

from __future__ import annotations

import subprocess

from src.core.ports.wg_gateway import AbstractWgGateway
from src.core.value_objects import WgState
from src.wg.parser import parse_subnet, parse_wg_show


class WgError(Exception):
    pass


class DockerWgGateway(AbstractWgGateway):
    """
    Реализует AbstractWgGateway через docker exec + subprocess.

    Чтобы сменить транспорт (Docker SDK, SSH, mock) — достаточно написать
    другой класс с теми же четырьмя методами.
    """

    def __init__(self, container: str = "amnezia-awg", interface: str = "wg0") -> None:
        self._container = container
        self._interface = interface

    def _exec(self, cmd: list[str], stdin: str | None = None) -> str:
        args = ["docker", "exec"]
        if stdin is not None:
            args.append("-i")
        args += [self._container] + cmd

        result = subprocess.run(
            args,
            input=stdin,
            capture_output=True,
            text=True,
        )
        if result.returncode != 0:
            raise WgError(
                f"docker exec failed (exit {result.returncode}): {result.stderr.strip()}"
            )
        return result.stdout

    def get_state(self) -> WgState:
        """Читает текущее состояние WireGuard: ключи, порт, obfs, занятые IP."""
        output = self._exec(["wg", "show", self._interface])
        return parse_wg_show(output)

    def get_subnet(self) -> str:
        """Возвращает префикс подсети из wg0.conf, например '10.8.1.'"""
        output = self._exec(["cat", f"/opt/amnezia/awg/{self._interface}.conf"])
        return parse_subnet(output)

    def add_peer(self, public_key: str, preshared_key: str, allowed_ip: str) -> None:
        """PSK передаётся через stdin (/dev/stdin) — не светится в аргументах процесса."""
        self._exec(
            [
                "wg", "set", self._interface,
                "peer", public_key,
                "preshared-key", "/dev/stdin",
                "allowed-ips", f"{allowed_ip}/32",
            ],
            stdin=preshared_key,
        )

    def remove_peer(self, public_key: str) -> None:
        self._exec(["wg", "set", self._interface, "peer", public_key, "remove"])
