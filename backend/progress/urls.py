from rest_framework.routers import DefaultRouter

from .views import LessonProgressViewSet

router = DefaultRouter()
router.register("progress", LessonProgressViewSet, basename="progress")

urlpatterns = router.urls
