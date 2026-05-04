from rest_framework import serializers

from .models import LessonProgress


class LessonProgressSerializer(serializers.ModelSerializer):
    class Meta:
        model = LessonProgress
        fields = ("id", "lesson", "watched_seconds", "completed", "updated_at")
        read_only_fields = ("updated_at",)
