from django.conf import settings
from django.db import models


class Course(models.Model):
    title = models.CharField(max_length=200, verbose_name="Название")
    description = models.TextField(blank=True, verbose_name="Описание")
    instructor = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="courses",
        verbose_name="Преподаватель",
    )
    is_published = models.BooleanField(default=False, verbose_name="Опубликован")
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-created_at",)
        verbose_name = "Курс"
        verbose_name_plural = "Курсы"

    def __str__(self) -> str:
        return self.title


class Module(models.Model):
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="modules"
    )
    title = models.CharField(max_length=200, verbose_name="Название модуля")
    order = models.PositiveIntegerField(default=0, verbose_name="Порядок")

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Модуль"
        verbose_name_plural = "Модули"

    def __str__(self) -> str:
        return f"{self.course.title} / {self.title}"


class Lesson(models.Model):
    """Урок. Может содержать текст и видео (раздаётся как HLS-поток)."""

    class VideoStatus(models.TextChoices):
        NONE = "none", "Нет видео"
        UPLOADED = "uploaded", "Загружено, ожидает обработки"
        PROCESSING = "processing", "Транскодируется"
        READY = "ready", "Готово к просмотру"
        FAILED = "failed", "Ошибка обработки"

    module = models.ForeignKey(
        Module, on_delete=models.CASCADE, related_name="lessons"
    )
    title = models.CharField(max_length=200, verbose_name="Название урока")
    content = models.TextField(blank=True, verbose_name="Текст урока")
    order = models.PositiveIntegerField(default=0, verbose_name="Порядок")
    video_status = models.CharField(
        max_length=16,
        choices=VideoStatus.choices,
        default=VideoStatus.NONE,
        verbose_name="Статус видео",
    )
    duration_seconds = models.PositiveIntegerField(
        default=0, verbose_name="Длительность, с"
    )

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Урок"
        verbose_name_plural = "Уроки"

    def __str__(self) -> str:
        return self.title

    @property
    def course(self) -> Course:
        return self.module.course


class Enrollment(models.Model):
    """Запись студента на курс."""

    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="enrollments",
    )
    course = models.ForeignKey(
        Course, on_delete=models.CASCADE, related_name="enrollments"
    )
    enrolled_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        unique_together = ("user", "course")
        verbose_name = "Запись на курс"
        verbose_name_plural = "Записи на курсы"

    def __str__(self) -> str:
        return f"{self.user} → {self.course}"
