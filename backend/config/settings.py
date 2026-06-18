"""Настройки Django-проекта платформы онлайн-курсов (вариант 33)."""
import os
from datetime import timedelta
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent


def _env_bool(name: str, default: str = "0") -> bool:
    return os.environ.get(name, default).lower() in ("1", "true", "yes", "on")


_INSECURE_KEY = "insecure-dev-key-change-me"
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", _INSECURE_KEY)
DEBUG = _env_bool("DJANGO_DEBUG", "0")

# В проде (DEBUG=0) запрещаем дефолтный секрет.
if not DEBUG and SECRET_KEY == _INSECURE_KEY:
    from django.core.exceptions import ImproperlyConfigured

    raise ImproperlyConfigured(
        "DJANGO_SECRET_KEY не задан. Установите секрет перед запуском в проде."
    )
ALLOWED_HOSTS = os.environ.get(
    "DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1"
).split(",")

# Доверенные источники для CSRF (нужно для входа в /admin/ за Nginx на
# нестандартном порту; DRF использует JWT и CSRF не затрагивает).
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "DJANGO_CSRF_TRUSTED_ORIGINS",
        "http://localhost:8088,http://127.0.0.1:8088,"
        "http://localhost:8080,http://127.0.0.1:8080",
    ).split(",")
    if o.strip()
]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Сторонние
    "rest_framework",
    "drf_spectacular",
    # Приложения проекта
    "accounts",
    "courses",
    "quizzes",
    "progress",
    "streaming",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.environ.get("POSTGRES_DB", "courses"),
        "USER": os.environ.get("POSTGRES_USER", "courses"),
        "PASSWORD": os.environ.get("POSTGRES_PASSWORD", "courses"),
        "HOST": os.environ.get("POSTGRES_HOST", "localhost"),
        "PORT": os.environ.get("POSTGRES_PORT", "5432"),
    }
}

AUTH_USER_MODEL = "accounts.User"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "ru-ru"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
    },
}

# Общий том с Go-сервисами: оригиналы и сгенерированный HLS
MEDIA_ROOT = Path(os.environ.get("MEDIA_ROOT", "/media"))
ORIGINALS_DIR = MEDIA_ROOT / "originals"
HLS_DIR = MEDIA_ROOT / "hls"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ===== DRF + JWT =====
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": (
        "rest_framework.permissions.IsAuthenticated",
    ),
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 20,
    # Ограничение частоты запросов (анти-брутфорс и защита от перегрузки).
    "DEFAULT_THROTTLE_CLASSES": (
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ),
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/min",
        "user": "1000/min",
        "login": "10/min",
    },
}

SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(minutes=60),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
}

SPECTACULAR_SETTINGS = {
    "TITLE": "Платформа онлайн-курсов — API",
    "DESCRIPTION": "REST API управления курсами, пользователями, тестами и "
    "выдачи защищённых ссылок на видео (HLS).",
    "VERSION": "1.0.0",
    "SERVE_INCLUDE_SCHEMA": False,
}

# ===== Стриминг / защита контента =====
# Общий HMAC-секрет: Django подписывает токен, Go-стриминг его проверяет.
STREAM_SIGNING_KEY = os.environ.get("STREAM_SIGNING_KEY", "dev-shared-secret")
STREAM_TOKEN_TTL = int(os.environ.get("STREAM_TOKEN_TTL", "3600"))
STREAMING_PUBLIC_URL = os.environ.get(
    "STREAMING_PUBLIC_URL", "http://localhost:8080/stream"
)
TRANSCODER_URL = os.environ.get("TRANSCODER_URL", "http://localhost:8082")
# Базовый URL, по которому транскодер дёргает callback Django (внутри сети Docker).
BACKEND_CALLBACK_URL = os.environ.get("BACKEND_CALLBACK_URL", "http://backend:8000")
