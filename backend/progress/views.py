from django.db.models import QuerySet
from rest_framework import mixins, viewsets
from rest_framework.request import Request
from rest_framework.response import Response

from .models import LessonProgress
from .serializers import LessonProgressSerializer


class LessonProgressViewSet(
    mixins.ListModelMixin,
    mixins.CreateModelMixin,
    viewsets.GenericViewSet,
):
    """Просмотр и обновление прогресса текущего пользователя.

    POST идемпотентен: повторная отправка по тому же уроку обновляет запись.
    """

    serializer_class = LessonProgressSerializer

    def get_queryset(self) -> QuerySet[LessonProgress]:
        qs = LessonProgress.objects.filter(user=self.request.user)
        course_id = self.request.query_params.get("course")
        if course_id:
            qs = qs.filter(lesson__module__course_id=course_id)
        return qs

    def create(self, request: Request, *args, **kwargs) -> Response:
        serializer = self.get_serializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        data = serializer.validated_data
        obj, _ = LessonProgress.objects.update_or_create(
            user=request.user,
            lesson=data["lesson"],
            defaults={
                "watched_seconds": data.get("watched_seconds", 0),
                "completed": data.get("completed", False),
            },
        )
        return Response(self.get_serializer(obj).data)
