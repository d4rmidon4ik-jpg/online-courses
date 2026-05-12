"""Тесты подсчёта результата теста."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from courses.models import Course, Lesson, Module
from quizzes.models import Choice, Question, Quiz

User = get_user_model()


@pytest.fixture
def setup(db):
    instructor = User.objects.create_user(
        username="t", password="p", role=User.Role.INSTRUCTOR
    )
    student = User.objects.create_user(
        username="s", password="p", role=User.Role.STUDENT
    )
    course = Course.objects.create(title="C", instructor=instructor)
    module = Module.objects.create(course=course, title="M")
    lesson = Lesson.objects.create(module=module, title="L")
    quiz = Quiz.objects.create(lesson=lesson, title="Q", pass_score=50)
    q1 = Question.objects.create(quiz=quiz, text="q1")
    c1 = Choice.objects.create(question=q1, text="ok", is_correct=True)
    Choice.objects.create(question=q1, text="no")
    q2 = Question.objects.create(quiz=quiz, text="q2")
    c2 = Choice.objects.create(question=q2, text="ok2", is_correct=True)
    Choice.objects.create(question=q2, text="no2")
    return {"student": student, "quiz": quiz, "q1": q1, "q2": q2,
            "c1": c1, "c2": c2}


def test_full_correct_passes(setup):
    api = APIClient()
    api.force_authenticate(user=setup["student"])
    answers = {str(setup["q1"].id): setup["c1"].id,
               str(setup["q2"].id): setup["c2"].id}
    resp = api.post(
        f"/api/quizzes/{setup['quiz'].id}/submit/",
        {"answers": answers}, format="json",
    )
    assert resp.status_code == 201
    body = resp.json()
    assert body["score"] == 100
    assert body["passed"] is True


def test_half_correct_score(setup):
    api = APIClient()
    api.force_authenticate(user=setup["student"])
    answers = {str(setup["q1"].id): setup["c1"].id}  # только один верный
    resp = api.post(
        f"/api/quizzes/{setup['quiz'].id}/submit/",
        {"answers": answers}, format="json",
    )
    assert resp.json()["score"] == 50


def test_choice_correctness_hidden_from_student(setup):
    api = APIClient()
    api.force_authenticate(user=setup["student"])
    resp = api.get(f"/api/quizzes/{setup['quiz'].id}/")
    choice = resp.json()["questions"][0]["choices"][0]
    assert "is_correct" not in choice
