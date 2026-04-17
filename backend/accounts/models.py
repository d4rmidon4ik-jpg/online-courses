from django.contrib.auth.models import AbstractUser
from django.db import models


class User(AbstractUser):
    """Пользователь платформы. Роль определяет права на управление курсами."""

    class Role(models.TextChoices):
        STUDENT = "student", "Студент"
        INSTRUCTOR = "instructor", "Преподаватель"

    role = models.CharField(
        max_length=16,
        choices=Role.choices,
        default=Role.STUDENT,
        verbose_name="Роль",
    )

    @property
    def is_instructor(self) -> bool:
        return self.role == self.Role.INSTRUCTOR or self.is_staff

    def __str__(self) -> str:
        return f"{self.username} ({self.get_role_display()})"
