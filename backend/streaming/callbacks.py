"""Подпись внутреннего callback транскодера (защита от подмены и replay).

Транскодер подписывает тело запроса вместе с временной меткой:

    signature = HMAC-SHA256(key, f"{timestamp}.{raw_body}")

Django проверяет подпись и допускает расхождение времени не более
``MAX_CLOCK_SKEW_SECONDS``. Это привязывает запрос к конкретному телу и к
узкому временному окну, поэтому перехваченный callback нельзя переиграть
(replay) позже — в отличие от статического общего секрета в заголовке.
"""
from __future__ import annotations

import hashlib
import hmac
import time

# Максимально допустимое расхождение часов между транскодером и Django.
MAX_CLOCK_SKEW_SECONDS = 300


def sign_callback(raw_body: bytes, timestamp: str, signing_key: str) -> str:
    """Вернуть hex-подпись тела с временной меткой."""
    message = timestamp.encode("ascii") + b"." + raw_body
    return hmac.new(signing_key.encode(), message, hashlib.sha256).hexdigest()


def verify_callback(
    raw_body: bytes,
    timestamp: str,
    signature: str,
    signing_key: str,
    max_skew: int = MAX_CLOCK_SKEW_SECONDS,
) -> bool:
    """Проверить подпись callback и свежесть временной метки."""
    if not timestamp or not signature:
        return False
    try:
        ts = int(timestamp)
    except (TypeError, ValueError):
        return False
    if abs(int(time.time()) - ts) > max_skew:
        return False
    expected = sign_callback(raw_body, timestamp, signing_key)
    return hmac.compare_digest(expected, signature)
