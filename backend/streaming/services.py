"""Взаимодействие с Go-транскодером."""
from __future__ import annotations

import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)


class TranscodeError(RuntimeError):
    pass


def request_transcode(lesson_id: int, source_path: str) -> dict:
    """Синхронно попросить транскодер обработать видео.

    Возвращает словарь с результатом (``duration_seconds`` и т.п.).
    Бросает :class:`TranscodeError` при сбое.
    """
    url = f"{settings.TRANSCODER_URL.rstrip('/')}/transcode"
    payload = {"lesson_id": lesson_id, "source_path": source_path}
    try:
        resp = requests.post(url, json=payload, timeout=600)
        resp.raise_for_status()
    except requests.RequestException as exc:  # noqa: BLE001 — оборачиваем понятной ошибкой
        logger.error("Транскодер недоступен: %s", exc)
        raise TranscodeError(str(exc)) from exc
    return resp.json()
