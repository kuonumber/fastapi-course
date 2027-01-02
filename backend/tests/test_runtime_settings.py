import shutil
import subprocess
import sys
from pathlib import Path
from secrets import randbelow, token_hex

import pytest


@pytest.fixture
def isolated_backend(tmp_path):
    source = Path(__file__).resolve().parents[1]
    for package in ("apis", "core", "db", "schemas", "webapps"):
        shutil.copytree(
            source / package, tmp_path / package, ignore=shutil.ignore_patterns("__pycache__", ".env*")
        )
    shutil.copyfile(source / "main.py", tmp_path / "main.py")
    (tmp_path / "static").mkdir()
    return tmp_path


def run_backend(directory, env, code="import main"):
    return subprocess.run(
        [sys.executable, "-c", code],
        cwd=directory,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
        timeout=30,
    )


@pytest.mark.parametrize("key", [None, "", "a" * 64])
def test_startup_rejects_missing_or_weak_signing_key(isolated_backend, key):
    env = {} if key is None else {"SECRET_KEY": key}
    result = run_backend(isolated_backend, env)
    assert result.returncode != 0
    assert "SECRET_KEY must be" in result.stderr
    assert not key or key not in result.stderr
    assert not (isolated_backend / "sql_app.db").exists()


def test_sqlite_startup_accepts_local_file_and_prefers_environment(isolated_backend):
    env_file = isolated_backend / ".env"
    env_file.write_text(f"SECRET_KEY={token_hex(32)}\n", encoding="utf-8")
    assert run_backend(isolated_backend, {}).returncode == 0
    assert (isolated_backend / "sql_app.db").is_file()

    env_file.write_text("SECRET_KEY=\nDATABASE_BACKEND=postgresql\n", encoding="utf-8")
    env = {"SECRET_KEY": token_hex(32), "DATABASE_BACKEND": "sqlite"}
    assert run_backend(isolated_backend, env).returncode == 0

    env_file.write_text(f"SECRET_KEY={token_hex(32)}\n", encoding="utf-8")
    result = run_backend(isolated_backend, {"SECRET_KEY": ""})
    assert result.returncode != 0
    assert "SECRET_KEY must be" in result.stderr


@pytest.mark.parametrize("password", [None, "", f"replace-me-{randbelow(10**18):018d}", "a" * 16])
def test_postgres_startup_rejects_missing_or_weak_password(isolated_backend, password):
    env = {
        "SECRET_KEY": token_hex(32),
        "DATABASE_BACKEND": "postgresql",
        "POSTGRES_USER": "test_role",
        "POSTGRES_DB": "test_database",
    }
    if password is not None:
        env["POSTGRES_PASSWORD"] = password
    result = run_backend(isolated_backend, env)
    assert result.returncode != 0
    assert "POSTGRES_PASSWORD must be" in result.stderr
    assert not password or password not in result.stderr


def test_postgres_engine_uses_password_from_environment_verbatim(isolated_backend):
    password = token_hex(24) + "@:/#${literal}"
    env = {
        "SECRET_KEY": token_hex(32),
        "DATABASE_BACKEND": "postgresql",
        "POSTGRES_USER": "test_role",
        "POSTGRES_PASSWORD": password,
        "POSTGRES_DB": "test_database",
    }
    (isolated_backend / ".env").write_text("POSTGRES_PASSWORD=\n", encoding="utf-8")
    result = run_backend(
        isolated_backend,
        env,
        "import os; from db.session import engine; "
        "assert engine.url.get_backend_name() == 'postgresql'; "
        "assert engine.url.password == os.environ['POSTGRES_PASSWORD']; "
        "assert engine.url.host == 'localhost' and engine.url.port == 5432",
    )
    assert result.returncode == 0
