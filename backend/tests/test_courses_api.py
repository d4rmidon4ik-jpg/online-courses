"""Тесты REST API курсов: права доступа, запись на курс."""
import pytest
from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from courses.models import Course, Module

User = get_user_model()


@pytest.fixture
def api() -> APIClient:
    return APIClient()


@pytest.fixture
def instructor(db):
    return User.objects.create_user(
        username="teacher", password="pass12345", role=User.Role.INSTRUCTOR
    )


@pytest.fixture
def student(db):
    return User.objects.create_user(
        username="stud", password="pass12345", role=User.Role.STUDENT
    )


def _auth(api: APIClient, user) -> None:
    api.force_authenticate(user=user)


def test_instructor_can_create_course(api, instructor):
    _auth(api, instructor)
    resp = api.post("/api/courses/", {"title": "Go", "description": "x"})
    assert resp.status_code == 201
    assert Course.objects.filter(title="Go", instructor=instructor).exists()


def test_student_cannot_create_course(api, student):
    _auth(api, student)
    resp = api.post("/api/courses/", {"title": "Hack"})
    assert resp.status_code == 403


def test_student_sees_only_published_courses(api, instructor, student):
    Course.objects.create(title="Pub", instructor=instructor, is_published=True)
    Course.objects.create(title="Draft", instructor=instructor, is_published=False)
    _auth(api, student)
    resp = api.get("/api/courses/")
    titles = {c["title"] for c in resp.json()["results"]}
    assert "Pub" in titles and "Draft" not in titles


def test_instructor_cannot_add_module_to_others_course(api, instructor):
    other = User.objects.create_user(
        username="other", password="pass12345", role=User.Role.INSTRUCTOR
    )
    course = Course.objects.create(title="Чужой", instructor=instructor)
    _auth(api, other)
    resp = api.post("/api/modules/", {"course": course.id, "title": "M"})
    assert resp.status_code == 403


def test_instructor_cannot_add_lesson_to_others_module(api, instructor):
    other = User.objects.create_user(
        username="other", password="pass12345", role=User.Role.INSTRUCTOR
    )
    course = Course.objects.create(title="Чужой", instructor=instructor)
    module = Module.objects.create(course=course, title="M")
    _auth(api, other)
    resp = api.post("/api/lessons/", {"module": module.id, "title": "L"})
    assert resp.status_code == 403


def test_student_can_enroll(api, instructor, student):
    course = Course.objects.create(
        title="Pub", instructor=instructor, is_published=True
    )
    _auth(api, student)
    resp = api.post(f"/api/courses/{course.id}/enroll/")
    assert resp.status_code == 201
    resp2 = api.get("/api/enrollments/")
    assert resp2.json()["count"] == 1
