from django.urls import path

from .views import LessonVideoUploadView, PlaybackView

urlpatterns = [
    path(
        "lessons/<int:lesson_id>/video/",
        LessonVideoUploadView.as_view(),
        name="lesson-video-upload",
    ),
    path(
        "lessons/<int:lesson_id>/playback/",
        PlaybackView.as_view(),
        name="lesson-playback",
    ),
]
