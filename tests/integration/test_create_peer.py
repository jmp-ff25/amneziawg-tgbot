"""
Интеграционный тест: полный цикл создания WireGuard peer.

Воспроизводит алгоритм из full_script.py, но через модули src/:

    wg show        → parse state (server key, port, obfs, used IPs)
    wg0.conf       → parse subnet
    ip_allocator   → выбрать свободный IP
    wg genkey      → сгенерировать ключи
    wg set         → добавить peer в WireGuard
    link_builder   → собрать vpn:// ссылку
    repository     → сохранить (in-memory)

Результат содержит все поля, необходимые для записи в БД.

Запуск:
    WG_HOST=45.155.55.97 pytest tests/integration/ -v -s
    pytest tests/integration/ --wg-host=45.155.55.97 -v -s
"""

import pytest

from src.core.use_cases.create_peer import CreatePeerInput, CreatePeerUseCase
from src.infrastructure.repositories.in_memory_peer_repository import InMemoryPeerRepository
from src.wg.gateway import DockerWgGateway
from src.wg.keygen import SubprocessKeyGenerator


@pytest.fixture
def use_case() -> CreatePeerUseCase:
    return CreatePeerUseCase(
        wg_gateway=DockerWgGateway(),
        key_generator=SubprocessKeyGenerator(),
        peer_repository=InMemoryPeerRepository(),
    )


def test_create_peer_full_flow(use_case: CreatePeerUseCase, wg_host: str):
    """
    Полный цикл: от wg show до готового peer с vpn:// ссылкой.
    После успешного выполнения peer будет добавлен в WireGuard.
    """
    result = use_case.execute(CreatePeerInput(host=wg_host))
    peer = result.peer

    # --- Проверки ---
    assert peer.id,            "peer.id не должен быть пустым"
    assert peer.public_key,    "public_key не должен быть пустым"
    assert peer.private_key,   "private_key не должен быть пустым"
    assert peer.preshared_key, "preshared_key не должен быть пустым"
    assert peer.ip,            "ip не должен быть пустым"
    assert peer.created_at,    "created_at не должен быть пустым"
    assert peer.vpn_link.startswith("vpn://"), "ссылка должна начинаться с vpn://"

    # IP должен быть в ожидаемом формате
    parts = peer.ip.split(".")
    assert len(parts) == 4, f"некорректный формат IP: {peer.ip}"

    # Длина base64-encoded ссылки указывает на корректную сериализацию
    assert len(peer.vpn_link) > 100, "vpn_link подозрительно короткий"

    # --- Вывод данных, готовых для записи в БД ---
    print("\n" + "=" * 50)
    print("PEER CREATED — ready to persist")
    print("=" * 50)
    print(f"id:            {peer.id}")
    print(f"public_key:    {peer.public_key}")
    print(f"private_key:   {peer.private_key}")
    print(f"preshared_key: {peer.preshared_key}")
    print(f"ip:            {peer.ip}")
    print(f"created_at:    {peer.created_at.isoformat()}")
    print(f"vpn_link:      {peer.vpn_link[:72]}...")
    print("=" * 50)
