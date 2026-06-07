from django.db.models import Q, QuerySet
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.exceptions import PermissionDenied
from rest_framework.request import Request
from rest_framework.response import Response

from .models import Course, Enrollment, Lesson, Module
from .permissions import IsInstructorOrReadOnly, IsOwnerInstructorOrReadOnly
from .serializers import (
    CourseSerializer,
    EnrollmentSerializer,
    LessonSerializer,
    ModuleSerializer,
)


class CourseViewSet(viewsets.ModelViewSet):
    serializer_class = CourseSerializer
    permission_classes = [IsInstructorOrReadOnly, IsOwnerInstructorOrReadOnly]

    def get_queryset(self) -> QuerySet[Course]:
        qs = Course.objects.select_related("instructor").prefetch_related(
            "modules__lessons"
        )
        # Видны опубликованные курсы + собственные (для преподавателя-владельца).
        user = self.request.user
        return qs.filter(Q(is_published=True) | Q(instructor=user))

    def get_permissions(self):
        # Запись на курс доступна любому аутентифицированному пользователю.
        if self.action == "enroll":
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    def perform_create(self, serializer: CourseSerializer) -> None:
        serializer.save(instructor=self.request.user)

    @action(detail=True, methods=["post"])
    def enroll(self, request: Request, pk: str | None = None) -> Response:
        """Записать текущего пользователя на курс."""
        course = self.get_object()
        enrollment, created = Enrollment.objects.get_or_create(
            user=request.user, course=course
        )
        serializer = EnrollmentSerializer(enrollment)
        code = status.HTTP_201_CREATED if created else status.HTTP_200_OK
        return Response(serializer.data, status=code)


class ModuleViewSet(viewsets.ModelViewSet):
    serializer_class = ModuleSerializer
    permission_classes = [IsInstructorOrReadOnly, IsOwnerInstructorOrReadOnly]

    def get_queryset(self) -> QuerySet[Module]:
        user = self.request.user
        qs = Module.objects.select_related("course").prefetch_related(
            "lessons"
        ).filter(
            Q(course__is_published=True) | Q(course__instructor=user)
        )
        course_id = self.request.query_params.get("course")
        if course_id:
            qs = qs.filter(course_id=course_id)
        return qs

    def perform_create(self, serializer: ModuleSerializer) -> None:
        self._ensure_course_owner(serializer.validated_data["course"])
        serializer.save()

    def perform_update(self, serializer: ModuleSerializer) -> None:
        course = serializer.validated_data.get("course")
        if course is not None:
            self._ensure_course_owner(course)
        serializer.save()

    def _ensure_course_owner(self, course) -> None:
        if course.instructor_id != self.request.user.id:
            raise PermissionDenied("Можно изменять только собственные курсы.")


class LessonViewSet(viewsets.ModelViewSet):
    serializer_class = LessonSerializer
    permission_classes = [IsInstructorOrReadOnly, IsOwnerInstructorOrReadOnly]

    def get_queryset(self) -> QuerySet[Lesson]:
        user = self.request.user
        qs = Lesson.objects.select_related("module__course").filter(
            Q(module__course__is_published=True)
            | Q(module__course__instructor=user)
        )
        module_id = self.request.query_params.get("module")
        if module_id:
            qs = qs.filter(module_id=module_id)
        return qs

    def perform_create(self, serializer: LessonSerializer) -> None:
        self._ensure_module_owner(serializer.validated_data["module"])
        serializer.save()

    def perform_update(self, serializer: LessonSerializer) -> None:
        module = serializer.validated_data.get("module")
        if module is not None:
            self._ensure_module_owner(module)
        serializer.save()

    def _ensure_module_owner(self, module) -> None:
        if module.course.instructor_id != self.request.user.id:
            raise PermissionDenied("Можно изменять только собственные курсы.")


class EnrollmentViewSet(viewsets.ReadOnlyModelViewSet):
    """Список курсов, на которые записан текущий пользователь."""

    serializer_class = EnrollmentSerializer

    def get_queryset(self) -> QuerySet[Enrollment]:
        return Enrollment.objects.select_related("course").filter(
            user=self.request.user
        )
