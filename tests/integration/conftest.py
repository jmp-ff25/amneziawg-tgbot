"""
Конфигурация интеграционных тестов.

Требования для запуска:
  - Docker-контейнер amnezia-awg должен быть запущен
  - wg CLI должен быть доступен на хосте
  - Переменная окружения WG_HOST должна быть установлена (или передана через --wg-host)

Запуск:
  WG_HOST=45.155.55.97 pytest tests/integration/ -v -s
"""

import os
import pytest


def pytest_addoption(parser):
    parser.addoption(
        "--wg-host",
        action="store",
        default=None,
        help="Публичный IP сервера WireGuard (можно также задать через WG_HOST)",
    )


@pytest.fixture(scope="session")
def wg_host(request) -> str:
    host = request.config.getoption("--wg-host") or os.environ.get("WG_HOST")
    if not host:
        pytest.skip("WG_HOST не задан. Передайте --wg-host=<ip> или задайте переменную WG_HOST.")
    return host
