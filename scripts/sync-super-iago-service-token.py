#!/usr/bin/env python3
"""Projeta SUPER_IAGO_SERVICE_TOKEN no .env do Escriba sem imprimir o valor."""

from __future__ import annotations

import os
import re
import stat
import sys


NAME = "SUPER_IAGO_SERVICE_TOKEN"


def _read_all(fd: int) -> str:
    os.lseek(fd, 0, os.SEEK_SET)
    chunks: list[bytes] = []
    while True:
        chunk = os.read(fd, 64 * 1024)
        if not chunk:
            break
        chunks.append(chunk)
    return b"".join(chunks).decode("utf-8")


def _write_all(fd: int, content: str) -> None:
    payload = content.encode("utf-8")
    os.lseek(fd, 0, os.SEEK_SET)
    written = 0
    while written < len(payload):
        written += os.write(fd, payload[written:])
    os.ftruncate(fd, len(payload))
    os.fsync(fd)


def main() -> int:
    if len(sys.argv) != 2:
        raise SystemExit("uso: sync-super-iago-service-token.py ARQUIVO_ENV")
    raw_value = sys.stdin.read()
    if raw_value.endswith("\n"):
        raw_value = raw_value[:-1]
    if not raw_value or "\n" in raw_value or "\r" in raw_value:
        raise SystemExit("valor recusado: esperado exatamente uma linha nao vazia")

    path = os.path.abspath(sys.argv[1])
    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise SystemExit(f"arquivo recusado: {exc.strerror}") from None
    try:
        metadata = os.fstat(fd)
        descriptor_path = os.readlink(f"/proc/self/fd/{fd}")
        if not stat.S_ISREG(metadata.st_mode) or metadata.st_nlink != 1:
            raise SystemExit("arquivo recusado: esperado arquivo regular sem hardlink")
        if metadata.st_uid != os.getuid() or stat.S_IMODE(metadata.st_mode) != 0o600:
            raise SystemExit("arquivo recusado: esperado dono atual e modo 0600")
        if descriptor_path != path:
            raise SystemExit("arquivo recusado: descritor divergente")

        content = _read_all(fd)
        pattern = re.compile(rf"^(?:export\s+)?{NAME}=.*$", re.MULTILINE)
        matches = pattern.findall(content)
        replacement = f"{NAME}={raw_value}"
        if not matches:
            updated = content.rstrip("\n") + f"\n{replacement}\n"
        elif len(matches) == 1:
            updated = pattern.sub(replacement, content)
        else:
            raise SystemExit(f"entrada duplicada: {NAME}")
        _write_all(fd, updated)
    finally:
        os.close(fd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
