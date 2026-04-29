from django.conf import settings
from django.db import models

from courses.models import Lesson


class Quiz(models.Model):
    lesson = models.ForeignKey(
        Lesson, on_delete=models.CASCADE, related_name="quizzes"
    )
    title = models.CharField(max_length=200, verbose_name="Название теста")
    pass_score = models.PositiveIntegerField(
        default=60, verbose_name="Порог прохождения, %"
    )

    class Meta:
        verbose_name = "Тест"
        verbose_name_plural = "Тесты"

    def __str__(self) -> str:
        return self.title


class Question(models.Model):
    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="questions"
    )
    text = models.TextField(verbose_name="Текст вопроса")
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ("order", "id")
        verbose_name = "Вопрос"
        verbose_name_plural = "Вопросы"

    def __str__(self) -> str:
        return self.text[:60]


class Choice(models.Model):
    question = models.ForeignKey(
        Question, on_delete=models.CASCADE, related_name="choices"
    )
    text = models.CharField(max_length=300, verbose_name="Вариант ответа")
    is_correct = models.BooleanField(default=False, verbose_name="Верный")

    def __str__(self) -> str:
        return self.text


class Attempt(models.Model):
    """Попытка прохождения теста студентом."""

    quiz = models.ForeignKey(
        Quiz, on_delete=models.CASCADE, related_name="attempts"
    )
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="attempts",
    )
    score = models.PositiveIntegerField(default=0, verbose_name="Результат, %")
    passed = models.BooleanField(default=False)
    submitted_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ("-submitted_at",)
        verbose_name = "Попытка"
        verbose_name_plural = "Попытки"

    def __str__(self) -> str:
        return f"{self.user} — {self.quiz} — {self.score}%"
