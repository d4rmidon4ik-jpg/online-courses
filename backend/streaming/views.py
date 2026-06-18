"""Загрузка видео урока, callback транскодера и защищённая ссылка на просмотр."""
from __future__ import annotations

import json

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.permissions import AllowAny
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from courses.models import Enrollment, Lesson

from .callbacks import verify_callback
from .services import TranscodeError, enqueue_transcode
from .tokens import make_playback_token

# Допустимые форматы исходного видео.
ALLOWED_VIDEO_TYPES = {
    "video/mp4",
    "video/quicktime",
    "video/x-matroska",
    "video/webm",
    "video/x-msvideo",
}
ALLOWED_VIDEO_EXTENSIONS = (".mp4", ".mov", ".mkv", ".webm", ".avi")
MAX_UPLOAD_BYTES = 1024 * 1024 * 1024  # 1 ГБ


class LessonVideoUploadView(APIView):
    """Загрузка исходного видео урока и постановка в очередь на транскодинг.

    Доступно только преподавателю — владельцу курса.
    """

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request: Request, lesson_id: int) -> Response:
        lesson = get_object_or_404(
            Lesson.objects.select_related("module__course"), pk=lesson_id
        )
        if lesson.course.instructor_id != request.user.id:
            return Response(
                {"detail": "Только преподаватель курса может загружать видео."},
                status=status.HTTP_403_FORBIDDEN,
            )

        upload = request.FILES.get("video")
        if upload is None:
            return Response(
                {"detail": "Не передан файл video."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        error = _validate_upload(upload)
        if error:
            return Response(
                {"detail": error}, status=status.HTTP_400_BAD_REQUEST
            )

        settings.ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        source_path = settings.ORIGINALS_DIR / f"lesson_{lesson.id}.mp4"
        with open(source_path, "wb") as fh:
            for chunk in upload.chunks():
                fh.write(chunk)

        lesson.video_status = Lesson.VideoStatus.PROCESSING
        lesson.save(update_fields=["video_status"])

        try:
            enqueue_transcode(lesson.id, str(source_path))
        except TranscodeError as exc:
            lesson.video_status = Lesson.VideoStatus.FAILED
            lesson.save(update_fields=["video_status"])
            return Response(
                {"detail": f"Не удалось запустить транскодинг: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        return Response(
            {"lesson": lesson.id, "video_status": lesson.video_status},
            status=status.HTTP_202_ACCEPTED,
        )


class TranscodeCallbackView(APIView):
    """Внутренний callback от транскодера об итоге обработки.

    Аутентификация — подпись тела с временной меткой (HMAC-SHA256) в
    заголовках X-Callback-Timestamp / X-Callback-Signature. Подпись привязана
    к телу и узкому окну времени, поэтому перехваченный запрос нельзя
    переиграть позже (защита от replay). Эндпоинт открыт для классов прав, но
    защищён проверкой подписи.
    """

    authentication_classes: list = []
    permission_classes = [AllowAny]
    throttle_classes: list = []  # внутренний вызов, не ограничиваем

    def post(self, request: Request) -> Response:
        raw = request.body
        timestamp = request.headers.get("X-Callback-Timestamp", "")
        signature = request.headers.get("X-Callback-Signature", "")
        if not verify_callback(
            raw, timestamp, signature, settings.STREAM_SIGNING_KEY
        ):
            return Response(status=status.HTTP_403_FORBIDDEN)

        try:
            data = json.loads(raw or b"{}")
        except json.JSONDecodeError:
            return Response(status=status.HTTP_400_BAD_REQUEST)

        lesson_id = data.get("lesson_id")
        result = data.get("status")
        lesson = get_object_or_404(Lesson, pk=lesson_id)

        if result == "ready":
            lesson.video_status = Lesson.VideoStatus.READY
            lesson.duration_seconds = int(data.get("duration_seconds", 0))
            lesson.save(update_fields=["video_status", "duration_seconds"])
        else:
            lesson.video_status = Lesson.VideoStatus.FAILED
            lesson.save(update_fields=["video_status"])

        return Response({"ok": True})


class PlaybackView(APIView):
    """Выдать подписанную ссылку на HLS-плейлист урока.

    Доступ только записанным на курс студентам (или преподавателю курса).
    """

    def get(self, request: Request, lesson_id: int) -> Response:
        lesson = get_object_or_404(
            Lesson.objects.select_related("module__course"), pk=lesson_id
        )

        is_owner = lesson.course.instructor_id == request.user.id
        is_enrolled = Enrollment.objects.filter(
            user=request.user, course=lesson.course
        ).exists()
        if not (is_owner or is_enrolled):
            return Response(
                {"detail": "Вы не записаны на этот курс."},
                status=status.HTTP_403_FORBIDDEN,
            )

        if lesson.video_status != Lesson.VideoStatus.READY:
            return Response(
                {"detail": "Видео ещё не готово.", "status": lesson.video_status},
                status=status.HTTP_409_CONFLICT,
            )

        token = make_playback_token(
            lesson.id,
            request.user.id,
            settings.STREAM_SIGNING_KEY,
            settings.STREAM_TOKEN_TTL,
        )
        playlist_url = (
            f"{settings.STREAMING_PUBLIC_URL.rstrip('/')}"
            f"/hls/{lesson.id}/master.m3u8"
        )
        return Response(
            {
                "lesson": lesson.id,
                "playlist_url": playlist_url,
                "token": token,
                "ttl_seconds": settings.STREAM_TOKEN_TTL,
            }
        )


def _validate_upload(upload) -> str | None:
    """Вернуть текст ошибки, если файл не похож на допустимое видео, иначе None."""
    if upload.size > MAX_UPLOAD_BYTES:
        return "Файл слишком большой (максимум 1 ГБ)."
    name = (upload.name or "").lower()
    content_type = getattr(upload, "content_type", "") or ""
    if content_type in ALLOWED_VIDEO_TYPES:
        return None
    if name.endswith(ALLOWED_VIDEO_EXTENSIONS):
        return None
    return "Недопустимый формат: ожидается видео (mp4, mov, mkv, webm, avi)."
