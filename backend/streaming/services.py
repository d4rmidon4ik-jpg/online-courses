"""Взаимодействие с Go-транскодером."""
from __future__ import annotations

import logging

import requests
from django.conf import settings
from django.urls import reverse

logger = logging.getLogger(__name__)


class TranscodeError(RuntimeError):
    pass


def enqueue_transcode(lesson_id: int, source_path: str) -> None:
    """Поставить видео в очередь на транскодинг (асинхронно).

    Транскодер сразу отвечает 202 и обрабатывает видео в фоне, а по
    завершении вызывает callback на стороне Django (см. TranscodeCallbackView).
    Бросает :class:`TranscodeError`, если задачу не удалось поставить.
    """
    url = f"{settings.TRANSCODER_URL.rstrip('/')}/transcode"
    callback_url = (
        f"{settings.BACKEND_CALLBACK_URL.rstrip('/')}"
        f"{reverse('transcode-callback')}"
    )
    payload = {
        "lesson_id": lesson_id,
        "source_path": source_path,
        "callback_url": callback_url,
    }
    try:
        resp = requests.post(url, json=payload, timeout=10)
        resp.raise_for_status()
    except requests.RequestException as exc:
        logger.error("Не удалось поставить задачу транскодинга: %s", exc)
        raise TranscodeError(str(exc)) from exc
