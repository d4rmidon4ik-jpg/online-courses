"""Создаёт демонстрационные данные. Идемпотентно — безопасно запускать повторно."""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from courses.models import Course, Enrollment, Lesson, Module
from quizzes.models import Choice, Question, Quiz

User = get_user_model()


class Command(BaseCommand):
    help = "Заполняет БД демо-данными (пользователи, курс, урок, тест)."

    def handle(self, *args, **options) -> None:
        admin, created = User.objects.get_or_create(
            username="admin",
            defaults={"email": "admin@example.com", "is_staff": True,
                      "is_superuser": True, "role": User.Role.INSTRUCTOR},
        )
        if created:
            admin.set_password("admin12345")
            admin.save()
            self.stdout.write("Создан суперпользователь admin / admin12345")

        instructor, created_t = User.objects.get_or_create(
            username="teacher",
            defaults={"email": "teacher@example.com",
                      "role": User.Role.INSTRUCTOR},
        )
        if created_t:
            instructor.set_password("teacher12345")
            instructor.save()

        student, created_s = User.objects.get_or_create(
            username="student",
            defaults={"email": "student@example.com",
                      "role": User.Role.STUDENT},
        )
        if created_s:
            student.set_password("student12345")
            student.save()

        course, _ = Course.objects.get_or_create(
            title="Введение в Go и видео-стриминг",
            defaults={
                "description": "Демонстрационный курс платформы (вариант 33).",
                "instructor": instructor,
                "is_published": True,
            },
        )
        module, _ = Module.objects.get_or_create(
            course=course, title="Модуль 1. Основы", defaults={"order": 1}
        )
        lesson, _ = Lesson.objects.get_or_create(
            module=module,
            title="Урок 1. Что такое HLS",
            defaults={
                "content": "Адаптивный битрейт и сегментация видео.",
                "order": 1,
            },
        )

        quiz, _ = Quiz.objects.get_or_create(
            lesson=lesson, title="Проверка по уроку 1",
            defaults={"pass_score": 50},
        )
        if not quiz.questions.exists():
            q = Question.objects.create(
                quiz=quiz, text="Что обозначает аббревиатура HLS?", order=1
            )
            Choice.objects.create(
                question=q, text="HTTP Live Streaming", is_correct=True
            )
            Choice.objects.create(question=q, text="High Level Syntax")
            Choice.objects.create(question=q, text="Hyper Link System")

        Enrollment.objects.get_or_create(user=student, course=course)
        self.stdout.write(self.style.SUCCESS("Демо-данные готовы."))
