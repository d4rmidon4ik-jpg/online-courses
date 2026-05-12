"""Тесты подписанных токенов доступа к видео."""
import base64
import hashlib
import hmac
import json
import time

from streaming.tokens import make_playback_token

KEY = "unit-test-key"


def _decode(token: str) -> dict:
    payload_b64, _ = token.split(".")
    padded = payload_b64 + "=" * (-len(payload_b64) % 4)
    return json.loads(base64.urlsafe_b64decode(padded))


def test_token_has_two_parts_and_payload():
    token = make_playback_token(7, 42, KEY, 3600)
    parts = token.split(".")
    assert len(parts) == 2
    payload = _decode(token)
    assert payload["lid"] == 7
    assert payload["uid"] == 42
    assert payload["exp"] > time.time()


def test_signature_matches_shared_secret():
    token = make_playback_token(1, 1, KEY, 60)
    payload_b64, sig_b64 = token.split(".")
    expected = hmac.new(
        KEY.encode(), payload_b64.encode(), hashlib.sha256
    ).digest()
    got = base64.urlsafe_b64decode(sig_b64 + "=" * (-len(sig_b64) % 4))
    assert hmac.compare_digest(expected, got)


def test_wrong_key_produces_different_signature():
    a = make_playback_token(1, 1, "key-a", 60).split(".")[1]
    b = make_playback_token(1, 1, "key-b", 60).split(".")[1]
    assert a != b
