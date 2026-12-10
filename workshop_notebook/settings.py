"""Settings for the private workshop maintenance notebook."""
import os
from pathlib import Path


BASE_DIR = Path(__file__).resolve().parent.parent

# Deployment secrets are supplied by the environment and are never committed.
SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "unsafe-development-only-change-me")
DEBUG = os.environ.get("DJANGO_DEBUG", "1") == "1"
ALLOWED_HOSTS = [host for host in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,testserver").split(",") if host]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "reports.apps.ReportsConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "reports.middleware.RequestIDMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "workshop_notebook.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    }
]
WSGI_APPLICATION = "workshop_notebook.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": Path(os.environ.get("DJANGO_DB_PATH", BASE_DIR / "db.sqlite3")),
    }
}

# Supporting configuration for the commented FIX 4 entry point in reports/views.py.
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "report-list"
LOGOUT_REDIRECT_URL = "login"

# Supporting configuration for commented FIX 2 and its forward migration.
REPORT_NOTE_ENCRYPTION_KEY = os.environ.get("REPORT_NOTE_ENCRYPTION_KEY", "")

# Supporting configuration for commented FIX 5 entry points. reports.apps does
# not register the signal receiver in the teaching baseline.
AUDIT_LOG_PATH = Path(os.environ.get("AUDIT_LOG_PATH", BASE_DIR / "var" / "audit.jsonl"))
AUDIT_PSEUDONYM_KEY = os.environ.get("AUDIT_PSEUDONYM_KEY", SECRET_KEY)
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "handlers": {
        "audit_file": {"class": "reports.audit.DynamicAuditFileHandler"},
        "audit_console": {
            "class": "logging.StreamHandler",
            "formatter": "audit_json",
        },
    },
    "formatters": {
        "audit_json": {"()": "reports.audit.JsonAuditFormatter"},
    },
    "loggers": {
        "security.audit": {
            "handlers": ["audit_file", "audit_console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}

# Safe defaults for local HTTP; production should also set DJANGO_DEBUG=0 and HTTPS.
SESSION_COOKIE_HTTPONLY = True
CSRF_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"
