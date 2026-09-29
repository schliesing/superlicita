from __future__ import annotations

import os
import secrets
import subprocess
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "sync-super-iago-service-token.py"


def _env_file() -> Path:
    path = Path("/dev/shm") / f"escriba-env.{secrets.token_hex(16)}"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    path.write_text("UNCHANGED=value\n", encoding="utf-8")
    return path


def test_adds_and_updates_token_without_output() -> None:
    path = _env_file()
    try:
        first = subprocess.run(
            [str(SCRIPT), str(path)],
            input="first-value\n",
            check=False,
            capture_output=True,
            text=True,
        )
        second = subprocess.run(
            [str(SCRIPT), str(path)],
            input="second-value\n",
            check=False,
            capture_output=True,
            text=True,
        )
        assert first.returncode == second.returncode == 0
        assert first.stdout == second.stdout == ""
        content = path.read_text(encoding="utf-8")
        assert "UNCHANGED=value" in content
        assert "first-value" not in content
        assert content.count("SUPER_IAGO_SERVICE_TOKEN=second-value") == 1
    finally:
        path.unlink(missing_ok=True)


def test_refuses_symlink_and_broad_permissions() -> None:
    target = _env_file()
    link = Path("/dev/shm") / f"escriba-env.{secrets.token_hex(16)}"
    link.symlink_to(target)
    try:
        symlink_result = subprocess.run(
            [str(SCRIPT), str(link)],
            input="value\n",
            check=False,
            capture_output=True,
            text=True,
        )
        target.chmod(0o640)
        mode_result = subprocess.run(
            [str(SCRIPT), str(target)],
            input="value\n",
            check=False,
            capture_output=True,
            text=True,
        )
        assert symlink_result.returncode != 0
        assert mode_result.returncode != 0
    finally:
        link.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
