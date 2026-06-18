"""Настройки для запуска тестов: SQLite в памяти, временный MEDIA_ROOT."""
import os
import tempfile
from pathlib import Path

# Задаём секрет до импорта базовых настроек, чтобы пройти проверку прод-секрета.
os.environ.setdefault("DJANGO_SECRET_KEY", "test-secret-key")

from .settings import *  # noqa: E402,F401,F403

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": ":memory:",
    }
}

_tmp = Path(tempfile.mkdtemp(prefix="media_test_"))
MEDIA_ROOT = _tmp
ORIGINALS_DIR = _tmp / "originals"
HLS_DIR = _tmp / "hls"

STREAM_SIGNING_KEY = "test-signing-key"
STREAM_TOKEN_TTL = 3600
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

# В тестах не ограничиваем частоту (конкретный лимит проверяется отдельным
# тестом через override_settings).
REST_FRAMEWORK = {
    **REST_FRAMEWORK,  # noqa: F405
    "DEFAULT_THROTTLE_RATES": {
        "anon": "100000/min",
        "user": "100000/min",
        "login": "100000/min",
    },
}
