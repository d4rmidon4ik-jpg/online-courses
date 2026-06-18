"""Тест ограничения частоты на эндпоинте входа (анти-брутфорс)."""
from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.urls import reverse
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

User = get_user_model()


def test_login_endpoint_is_throttled(db, monkeypatch):
    # SimpleRateThrottle.THROTTLE_RATES биндится на импорте, поэтому
    # override_settings не действует — правим словарь напрямую.
    monkeypatch.setitem(ScopedRateThrottle.THROTTLE_RATES, "login", "1/min")
    cache.clear()
    User.objects.create_user(username="u", password="pass12345")
    api = APIClient()
    url = reverse("token_obtain_pair")
    creds = {"username": "u", "password": "pass12345"}

    first = api.post(url, creds)
    assert first.status_code == 200

    second = api.post(url, creds)
    assert second.status_code == 429
