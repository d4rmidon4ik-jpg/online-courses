"""Настройки для запуска тестов: SQLite в памяти, временный MEDIA_ROOT."""
import tempfile
from pathlib import Path

from .settings import *  # noqa: F401,F403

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
