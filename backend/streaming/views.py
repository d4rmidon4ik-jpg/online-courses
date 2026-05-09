"""Загрузка видео урока и выдача защищённой ссылки на просмотр."""
from __future__ import annotations

from django.conf import settings
from django.shortcuts import get_object_or_404
from rest_framework import status
from rest_framework.parsers import FormParser, MultiPartParser
from rest_framework.request import Request
from rest_framework.response import Response
from rest_framework.views import APIView

from courses.models import Enrollment, Lesson

from .services import TranscodeError, request_transcode
from .tokens import make_playback_token


class LessonVideoUploadView(APIView):
    """Загрузка исходного видео урока и запуск транскодинга.

    Доступно только преподавателю — владельцу курса.
    """

    parser_classes = [MultiPartParser, FormParser]

    def post(self, request: Request, lesson_id: int) -> Response:
        lesson = get_object_or_404(Lesson, pk=lesson_id)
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

        settings.ORIGINALS_DIR.mkdir(parents=True, exist_ok=True)
        source_path = settings.ORIGINALS_DIR / f"lesson_{lesson.id}.mp4"
        with open(source_path, "wb") as fh:
            for chunk in upload.chunks():
                fh.write(chunk)

        lesson.video_status = Lesson.VideoStatus.PROCESSING
        lesson.save(update_fields=["video_status"])

        try:
            result = request_transcode(lesson.id, str(source_path))
        except TranscodeError as exc:
            lesson.video_status = Lesson.VideoStatus.FAILED
            lesson.save(update_fields=["video_status"])
            return Response(
                {"detail": f"Ошибка транскодинга: {exc}"},
                status=status.HTTP_502_BAD_GATEWAY,
            )

        lesson.video_status = Lesson.VideoStatus.READY
        lesson.duration_seconds = int(result.get("duration_seconds", 0))
        lesson.save(update_fields=["video_status", "duration_seconds"])
        return Response(
            {
                "lesson": lesson.id,
                "video_status": lesson.video_status,
                "duration_seconds": lesson.duration_seconds,
            },
            status=status.HTTP_201_CREATED,
        )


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
