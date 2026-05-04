from django.conf import settings
from django.db import models

from courses.models import Lesson


class LessonProgress(models.Model):
    """Прогресс прохождения урока конкретным студентом."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="lesson_progress",
    )
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="progress"
    )
    watched_seconds = models.PositiveIntegerField(default=0)
    completed = models.BooleanField(default=False)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        unique_together = ("user", "lesson")
        verbose_name = "Прогресс урока"
        verbose_name_plural = "Прогресс уроков"

    def __str__(self) -> str:
        return f"{self.user} — {self.lesson} — {'✓' if self.completed else '…'}"
