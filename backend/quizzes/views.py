from django.db.models import QuerySet
from rest_framework import permissions, status, viewsets
from rest_framework.decorators import action
from rest_framework.request import Request
from rest_framework.response import Response

from courses.permissions import IsInstructorOrReadOnly

from .models import Attempt, Choice, Quiz
from .serializers import AttemptSerializer, QuizSerializer, SubmitSerializer


class QuizViewSet(viewsets.ModelViewSet):
    serializer_class = QuizSerializer
    permission_classes = [IsInstructorOrReadOnly]

    def get_queryset(self) -> QuerySet[Quiz]:
        qs = Quiz.objects.prefetch_related("questions__choices")
        lesson_id = self.request.query_params.get("lesson")
        if lesson_id:
            qs = qs.filter(lesson_id=lesson_id)
        return qs

    def get_permissions(self):
        # Прохождение теста доступно любому аутентифицированному студенту.
        if self.action == "submit":
            return [permissions.IsAuthenticated()]
        return super().get_permissions()

    @action(detail=True, methods=["post"])
    def submit(self, request: Request, pk: str | None = None) -> Response:
        """Принять ответы, посчитать результат и сохранить попытку."""
        quiz = self.get_object()
        serializer = SubmitSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        answers = serializer.validated_data["answers"]

        questions = list(quiz.questions.prefetch_related("choices"))
        total = len(questions)
        if total == 0:
            return Response(
                {"detail": "В тесте нет вопросов."},
                status=status.HTTP_400_BAD_REQUEST,
            )

        correct = 0
        for question in questions:
            chosen_id = answers.get(str(question.id)) or answers.get(question.id)
            if chosen_id is None:
                continue
            chosen = next(
                (c for c in question.choices.all() if c.id == chosen_id), None
            )
            if chosen and chosen.is_correct:
                correct += 1

        score = round(correct / total * 100)
        passed = score >= quiz.pass_score
        attempt = Attempt.objects.create(
            quiz=quiz, user=request.user, score=score, passed=passed
        )
        return Response(
            AttemptSerializer(attempt).data, status=status.HTTP_201_CREATED
        )
