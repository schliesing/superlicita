from __future__ import annotations

import os
import secrets
import subprocess
from pathlib import Path


SCRIPT = Path(__file__).parents[1] / "scripts" / "rotate-superlicita-app-secret.py"
NAME = "SUPERLICITA_APP_SECRET"


def _vault_file() -> Path:
    path = Path("/dev/shm") / f"cofre.{secrets.token_hex(16)}"
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    os.close(descriptor)
    path.write_text(f"UNCHANGED=value\n{NAME}=old-non-secret-value\n", encoding="utf-8")
    return path


def test_rotates_only_target_without_printing_value() -> None:
    path = _vault_file()
    try:
        result = subprocess.run(
            [str(SCRIPT), str(path)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout == ""
        assert result.stderr == ""
        content = path.read_text(encoding="utf-8")
        assert "UNCHANGED=value" in content
        assert f"{NAME}=old-non-secret-value" not in content
        assert content.count(f"{NAME}=") == 1
    finally:
        path.unlink(missing_ok=True)


def test_provisions_dedicated_super_iago_token_once() -> None:
    path = _vault_file()
    environment = {
        **os.environ,
        "SUPERLICITA_ROTATION_NAME": "SUPER_IAGO_SERVICE_TOKEN",
        "SUPERLICITA_CREATE_MISSING": "true",
    }
    try:
        result = subprocess.run(
            [str(SCRIPT), str(path)],
            env=environment,
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0
        assert result.stdout == ""
        content = path.read_text(encoding="utf-8")
        assert content.count("SUPER_IAGO_SERVICE_TOKEN=") == 1
    finally:
        path.unlink(missing_ok=True)


def test_refuses_symlink() -> None:
    target = _vault_file()
    link = Path("/dev/shm") / f"cofre.{secrets.token_hex(16)}"
    link.symlink_to(target)
    try:
        result = subprocess.run(
            [str(SCRIPT), str(link)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "recusado" in result.stderr
    finally:
        link.unlink(missing_ok=True)
        target.unlink(missing_ok=True)


def test_refuses_every_mode_except_0600() -> None:
    for mode in (0o400, 0o640, 0o700):
        path = _vault_file()
        path.chmod(mode)
        try:
            result = subprocess.run(
                [str(SCRIPT), str(path)],
                check=False,
                capture_output=True,
                text=True,
            )
            assert result.returncode != 0
            assert "0600" in result.stderr
        finally:
            path.unlink(missing_ok=True)


def test_refuses_hardlink() -> None:
    target = _vault_file()
    link = Path("/dev/shm") / f"cofre.{secrets.token_hex(16)}"
    os.link(target, link)
    try:
        result = subprocess.run(
            [str(SCRIPT), str(link)],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode != 0
        assert "hardlink" in result.stderr
    finally:
        link.unlink(missing_ok=True)
        target.unlink(missing_ok=True)
