import os
import re
from functools import cached_property
from pathlib import Path

from dotenv import dotenv_values
from sqlalchemy.engine import URL


class Settings:
    PROJECT_TITLE = "Jobboard"
    PROJECT_VERSION = "0.1.1"
    ALGORITHM = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES = 30
    TEST_USER_EMAIL = "test@example.com"

    def __init__(self):
        secret_key = self._get("SECRET_KEY")
        if (
            not secret_key
            or not re.fullmatch(r"[0-9a-fA-F]{64}", secret_key)
            or len(set(secret_key.lower())) < 8
            or re.fullmatch(r"(.+)\1+", secret_key.lower())
        ):
            raise RuntimeError("SECRET_KEY must be a random 32-byte key encoded as 64 hexadecimal characters.")
        self.SECRET_KEY = secret_key
        self.DATABASE_URL = self._database_url()

    @cached_property
    def _local_env(self):
        env_path = Path(__file__).resolve().parents[1] / ".env"
        try:
            return dotenv_values(env_path, interpolate=False)
        except (OSError, UnicodeError):
            raise RuntimeError("Unable to read backend/.env. Check its permissions and UTF-8 encoding.") from None

    def _get(self, name, default=None):
        if name in os.environ:
            return os.environ[name]
        return self._local_env.get(name, default)

    def _database_url(self):
        backend = self._get("DATABASE_BACKEND", "sqlite")
        if backend == "sqlite":
            return URL.create("sqlite", database="./sql_app.db")
        if backend != "postgresql":
            raise RuntimeError("DATABASE_BACKEND must be sqlite or postgresql.")

        password = self._get("POSTGRES_PASSWORD") or ""
        if (
            len(password.strip()) < 16
            or "\0" in password
            or re.fullmatch(r"(.+)\1+", password.strip().lower())
            or re.fullmatch(
                r"(?:change[\W_]*me|replace[\W_]*me|password|postgres|example)[\W_\d]*",
                password.strip(),
                re.IGNORECASE,
            )
        ):
            raise RuntimeError("POSTGRES_PASSWORD must be a unique generated password of at least 16 characters.")

        username = self._required("POSTGRES_USER")
        database = self._required("POSTGRES_DB")
        host = self._required("POSTGRES_SERVER", "localhost")
        port = self._get("POSTGRES_PORT", "5432")
        if not port or not re.fullmatch(r"[0-9]{1,5}", port) or not 1 <= int(port) <= 65535:
            raise RuntimeError("POSTGRES_PORT must be an integer between 1 and 65535.")

        return URL.create(
            "postgresql", username=username, password=password, host=host, port=int(port), database=database
        )

    def _required(self, name, default=None):
        value = self._get(name, default)
        if not value or not value.strip():
            raise RuntimeError(f"{name} must be set for PostgreSQL.")
        return value


settings = Settings()
