"""
Взаимодействие с контейнером amnezia-awg через Docker SDK.

Только whitelist-команды. Никакого shell=True, никакого произвольного input.
docker.sock монтируется только в этот сервис.
"""

from __future__ import annotations

from src.core.value_objects import WgState
from src.wg.parser import parse_subnet, parse_wg_show


class DockerGatewayError(Exception):
    pass


class DockerWgManagerGateway:
    """
    Использует Docker SDK (не subprocess) для взаимодействия с amnezia-awg.
    Команды строго фиксированы — никакой параметризации shell-строк.
    """

    def __init__(self, container_name: str = "amnezia-awg", interface: str = "wg0") -> None:
        self._container_name = container_name
        self._interface = interface
        # Ленивый импорт — docker SDK устанавливается только в образе wg-manager
        import docker  # noqa: PLC0415
        from docker.errors import DockerException as _DockerException  # noqa: PLC0415
        self._docker_exception = _DockerException
        self._client = docker.from_env()

    def _exec(self, cmd: list[str], stdin: str | None = None) -> str:
        try:
            container = self._client.containers.get(self._container_name)
            if stdin is not None:
                # Docker SDK exec с stdin через socket
                exec_id = self._client.api.exec_create(
                    container.id, cmd, stdin=True
                )
                socket = self._client.api.exec_start(exec_id, socket=True)
                socket._sock.sendall(stdin.encode())
                socket._sock.shutdown(1)
                output = socket.read().decode(errors="replace")
            else:
                result = container.exec_run(cmd)
                if result.exit_code != 0:
                    raise DockerGatewayError(
                        f"exec {cmd[0]} failed (exit {result.exit_code}): {result.output.decode()}"
                    )
                output = result.output.decode()
            return output
        except self._docker_exception as e:
            raise DockerGatewayError(f"Docker SDK error: {e}") from e

    def get_state(self) -> WgState:
        output = self._exec(["wg", "show", self._interface])
        return parse_wg_show(output)

    def get_subnet(self) -> str:
        output = self._exec(["cat", f"/opt/amnezia/awg/{self._interface}.conf"])
        return parse_subnet(output)

    def add_peer(self, public_key: str, preshared_key: str, allowed_ip: str) -> None:
        # Команда строго фиксирована — аргументы передаются как список, не как строка
        self._exec(
            [
                "wg", "set", self._interface,
                "peer", public_key,
                "preshared-key", "/dev/stdin",
                "allowed-ips", f"{allowed_ip}/32",
            ],
            stdin=preshared_key,
        )
        # Персистим в конфиг чтобы peer выжил после рестарта контейнера
        self._persist_config()

    def remove_peer(self, public_key: str) -> None:
        self._exec(["wg", "set", self._interface, "peer", public_key, "remove"])
        self._persist_config()

    def _persist_config(self) -> None:
        """Сохраняет runtime-конфиг в wg0.conf — recovery после рестарта."""
        self._exec(["wg-quick", "save", self._interface])
