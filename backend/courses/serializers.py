from rest_framework import serializers

from .models import Course, Enrollment, Lesson, Module


class LessonSerializer(serializers.ModelSerializer):
    class Meta:
        model = Lesson
        fields = (
            "id",
            "module",
            "title",
            "content",
            "order",
            "video_status",
            "duration_seconds",
        )
        read_only_fields = ("video_status", "duration_seconds")


class ModuleSerializer(serializers.ModelSerializer):
    lessons = LessonSerializer(many=True, read_only=True)

    class Meta:
        model = Module
        fields = ("id", "course", "title", "order", "lessons")


class CourseSerializer(serializers.ModelSerializer):
    instructor = serializers.ReadOnlyField(source="instructor.username")
    modules = ModuleSerializer(many=True, read_only=True)

    class Meta:
        model = Course
        fields = (
            "id",
            "title",
            "description",
            "instructor",
            "is_published",
            "created_at",
            "modules",
        )
        read_only_fields = ("instructor", "created_at")


class EnrollmentSerializer(serializers.ModelSerializer):
    course_title = serializers.ReadOnlyField(source="course.title")

    class Meta:
        model = Enrollment
        fields = ("id", "course", "course_title", "enrolled_at")
        read_only_fields = ("enrolled_at",)
