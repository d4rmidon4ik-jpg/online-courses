"""Тесты подписи внутреннего callback транскодера и анти-replay."""
import json
import time

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse
from rest_framework.test import APIClient

from courses.models import Course, Lesson, Module
from streaming.callbacks import sign_callback, verify_callback

# Совпадает с STREAM_SIGNING_KEY в config/settings_test.py
KEY = "test-signing-key"

User = get_user_model()


@pytest.fixture
def api() -> APIClient:
    return APIClient()


@pytest.fixture
def lesson(db) -> Lesson:
    teacher = User.objects.create_user(
        username="t", password="x", role=User.Role.INSTRUCTOR
    )
    course = Course.objects.create(title="C", instructor=teacher)
    module = Module.objects.create(course=course, title="M")
    return Lesson.objects.create(
        module=module, title="L", video_status=Lesson.VideoStatus.PROCESSING
    )


def _post(api: APIClient, raw: bytes, ts: str, sig: str):
    return api.post(
        reverse("transcode-callback"),
        data=raw,
        content_type="application/json",
        HTTP_X_CALLBACK_TIMESTAMP=ts,
        HTTP_X_CALLBACK_SIGNATURE=sig,
    )


def test_callback_accepts_valid_signature(api, lesson):
    raw = json.dumps(
        {"lesson_id": lesson.id, "status": "ready", "duration_seconds": 42}
    ).encode()
    ts = str(int(time.time()))
    resp = _post(api, raw, ts, sign_callback(raw, ts, KEY))
    assert resp.status_code == 200
    lesson.refresh_from_db()
    assert lesson.video_status == Lesson.VideoStatus.READY
    assert lesson.duration_seconds == 42


def test_callback_rejects_wrong_signature(api, lesson):
    raw = json.dumps({"lesson_id": lesson.id, "status": "ready"}).encode()
    ts = str(int(time.time()))
    resp = _post(api, raw, ts, "deadbeef")
    assert resp.status_code == 403
    lesson.refresh_from_db()
    assert lesson.video_status == Lesson.VideoStatus.PROCESSING


def test_callback_rejects_stale_timestamp_replay(api, lesson):
    """Корректно подписанный, но устаревший запрос (replay) отвергается."""
    raw = json.dumps({"lesson_id": lesson.id, "status": "ready"}).encode()
    ts = str(int(time.time()) - 1000)  # вне окна 300 c
    resp = _post(api, raw, ts, sign_callback(raw, ts, KEY))
    assert resp.status_code == 403
    lesson.refresh_from_db()
    assert lesson.video_status == Lesson.VideoStatus.PROCESSING


def test_callback_rejects_tampered_body(api, lesson):
    """Подпись для одного тела не подходит к подменённому телу."""
    signed = json.dumps({"lesson_id": lesson.id, "status": "failed"}).encode()
    ts = str(int(time.time()))
    sig = sign_callback(signed, ts, KEY)
    tampered = json.dumps({"lesson_id": lesson.id, "status": "ready"}).encode()
    resp = _post(api, tampered, ts, sig)
    assert resp.status_code == 403


def test_verify_callback_unit_roundtrip():
    raw = b'{"lesson_id":1,"status":"ready"}'
    ts = str(int(time.time()))
    sig = sign_callback(raw, ts, KEY)
    assert verify_callback(raw, ts, sig, KEY) is True
    assert verify_callback(raw + b"x", ts, sig, KEY) is False
    assert verify_callback(raw, ts, "", KEY) is False
