"""
IP Allocator — выбирает первый свободный IP из подсети.

Чистая функция: принимает множество занятых IP и префикс подсети,
возвращает свободный IP или бросает исключение.

Source of truth: множество used_ips всегда получается из wg show,
а не из базы данных.
"""

from __future__ import annotations


class IPPoolExhausted(Exception):
    pass


def allocate_ip(used_ips: set[str], subnet: str, start: int = 2, end: int = 254) -> str:
    """
    Возвращает первый свободный IP в диапазоне subnet[start..end].

    Args:
        used_ips: множество занятых IP (из wg show)
        subnet:   префикс подсети, например "10.8.1."
        start:    первый проверяемый хост (по умолчанию 2, т.к. .1 занят сервером)
        end:      последний проверяемый хост включительно

    Raises:
        IPPoolExhausted: если в диапазоне нет свободных IP
    """
    for i in range(start, end + 1):
        candidate = f"{subnet}{i}"
        if candidate not in used_ips:
            return candidate

    raise IPPoolExhausted(f"no free IPs in {subnet}{start}–{subnet}{end}")
