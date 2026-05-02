from rest_framework import serializers

from .models import Attempt, Choice, Question, Quiz


class ChoiceSerializer(serializers.ModelSerializer):
    """Вариант ответа. Поле is_correct видно только преподавателю."""

    class Meta:
        model = Choice
        fields = ("id", "text", "is_correct")

    def to_representation(self, instance: Choice) -> dict:
        data = super().to_representation(instance)
        request = self.context.get("request")
        user = getattr(request, "user", None)
        if not (user and user.is_authenticated and user.is_instructor):
            data.pop("is_correct", None)
        return data


class QuestionSerializer(serializers.ModelSerializer):
    choices = ChoiceSerializer(many=True, read_only=True)

    class Meta:
        model = Question
        fields = ("id", "quiz", "text", "order", "choices")


class QuizSerializer(serializers.ModelSerializer):
    questions = QuestionSerializer(many=True, read_only=True)

    class Meta:
        model = Quiz
        fields = ("id", "lesson", "title", "pass_score", "questions")


class AttemptSerializer(serializers.ModelSerializer):
    class Meta:
        model = Attempt
        fields = ("id", "quiz", "score", "passed", "submitted_at")
        read_only_fields = fields


class SubmitSerializer(serializers.Serializer):
    """Ответы вида {question_id: choice_id}."""

    answers = serializers.DictField(
        child=serializers.IntegerField(), help_text="{id_вопроса: id_варианта}"
    )
