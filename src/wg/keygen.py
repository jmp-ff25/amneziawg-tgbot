"""
Генерация WireGuard ключей через wg CLI.

SubprocessKeyGenerator реализует AbstractKeyGenerator (structural typing —
явное наследование не нужно, достаточно совпадения сигнатур).
"""

from __future__ import annotations

import subprocess

from src.core.ports.key_generator import AbstractKeyGenerator
from src.core.value_objects import WireGuardKeyPair


class KeyGenerationError(Exception):
    pass


def _run_wg(args: list[str], stdin: str | None = None) -> str:
    """Выполняет wg-команду без shell=True. stdin передаётся через pipe."""
    result = subprocess.run(
        args,
        input=stdin,
        capture_output=True,
        text=True,
    )
    if result.returncode != 0:
        raise KeyGenerationError(
            f"command {args[0]!r} failed (exit {result.returncode}): {result.stderr.strip()}"
        )
    return result.stdout.strip()


class SubprocessKeyGenerator(AbstractKeyGenerator):
    """
    Генерирует ключи через системный wg CLI.

    Реализует AbstractKeyGenerator (src/core/ports.py) через structural subtyping.
    """

    def generate_keypair(self) -> WireGuardKeyPair:
        """
        Порядок:
        1. wg genkey            → private_key
        2. wg pubkey < private  → public_key  (через stdin, не через echo-pipe)
        3. wg genpsk            → preshared_key
        """
        private_key = _run_wg(["wg", "genkey"])
        public_key = _run_wg(["wg", "pubkey"], stdin=private_key)
        preshared_key = _run_wg(["wg", "genpsk"])

        return WireGuardKeyPair(
            private_key=private_key,
            public_key=public_key,
            preshared_key=preshared_key,
        )
