"""Подписанные токены доступа к видео (защита контента).

Токен — компактная самодостаточная строка вида ``<payload>.<sig>``:

* ``payload`` — base64url(JSON) с полями ``lid`` (id урока), ``uid`` (id
  пользователя), ``exp`` (unix-время истечения);
* ``sig`` — base64url(HMAC-SHA256(payload)) на общем секрете.

Go-стриминг повторяет ту же проверку перед отдачей сегментов HLS, поэтому
прямая ссылка без действительного токена (или с истёкшим) получит 403.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time


def _b64url(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def make_playback_token(
    lesson_id: int, user_id: int, signing_key: str, ttl_seconds: int
) -> str:
    payload = {
        "lid": lesson_id,
        "uid": user_id,
        "exp": int(time.time()) + ttl_seconds,
    }
    payload_b64 = _b64url(json.dumps(payload, separators=(",", ":")).encode())
    sig = hmac.new(
        signing_key.encode(), payload_b64.encode(), hashlib.sha256
    ).digest()
    return f"{payload_b64}.{_b64url(sig)}"
