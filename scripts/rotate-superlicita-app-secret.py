#!/usr/bin/env python3
"""Editor nao interativo do `cofre --edit`; nunca imprime o segredo."""

from __future__ import annotations

import os
import re
import secrets
import shlex
import stat
import sys


DEFAULT_NAME = "SUPERLICITA_APP_SECRET"
ALLOWED_NAMES = {DEFAULT_NAME, "SUPER_IAGO_SERVICE_TOKEN"}
TMPFS_PATH = re.compile(r"^/dev/shm/cofre\.[A-Za-z0-9._-]+$")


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
        raise SystemExit("uso interno: rotate-superlicita-app-secret.py ARQUIVO_TMPFS")
    name = os.getenv("SUPERLICITA_ROTATION_NAME", DEFAULT_NAME)
    create_missing = os.getenv("SUPERLICITA_CREATE_MISSING", "false") == "true"
    if name not in ALLOWED_NAMES:
        raise SystemExit("nome de segredo recusado")
    path = os.path.abspath(sys.argv[1])
    if not TMPFS_PATH.fullmatch(path):
        raise SystemExit("arquivo recusado: esperado /dev/shm/cofre.*")

    flags = os.O_RDWR | getattr(os, "O_NOFOLLOW", 0)
    try:
        fd = os.open(path, flags)
    except OSError as exc:
        raise SystemExit(f"arquivo recusado: {exc.strerror}") from None

    try:
        metadata = os.fstat(fd)
        descriptor_path = os.readlink(f"/proc/self/fd/{fd}")
        if not stat.S_ISREG(metadata.st_mode):
            raise SystemExit("arquivo recusado: nao e arquivo regular")
        if metadata.st_nlink != 1:
            raise SystemExit("arquivo recusado: hardlink detectado")
        if metadata.st_uid != os.getuid():
            raise SystemExit("arquivo recusado: proprietario inesperado")
        if stat.S_IMODE(metadata.st_mode) != 0o600:
            raise SystemExit("arquivo recusado: permissoes devem ser 0600")
        if descriptor_path != path or not TMPFS_PATH.fullmatch(descriptor_path):
            raise SystemExit("arquivo recusado: descritor fora do tmpfs esperado")

        content = _read_all(fd)
        pattern = re.compile(rf"^(?:export\s+)?{name}=.*$", re.MULTILINE)
        matches = pattern.findall(content)
        replacement = f"{name}={shlex.quote(secrets.token_urlsafe(48))}"
        if not matches and create_missing:
            updated = content.rstrip("\n") + f"\n{replacement}\n"
        elif len(matches) == 1:
            updated = pattern.sub(replacement, content)
        else:
            raise SystemExit(
                f"esperada uma entrada {name}; encontradas {len(matches)}"
            )
        _write_all(fd, updated)
    finally:
        os.close(fd)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
