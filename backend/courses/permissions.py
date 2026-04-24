from rest_framework import permissions
from rest_framework.request import Request
from rest_framework.views import APIView


class IsInstructorOrReadOnly(permissions.BasePermission):
    """Чтение — всем аутентифицированным, запись — только преподавателям."""

    def has_permission(self, request: Request, view: APIView) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_instructor)


class IsOwnerInstructorOrReadOnly(permissions.BasePermission):
    """Изменять объект может только преподаватель-владелец курса."""

    def has_object_permission(self, request: Request, view: APIView, obj) -> bool:
        if request.method in permissions.SAFE_METHODS:
            return True
        course = getattr(obj, "course", obj)
        return course.instructor_id == request.user.id
