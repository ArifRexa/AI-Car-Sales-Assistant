"""Base Setting file, stored all common settings"""

import os
from datetime import timedelta
from pathlib import Path

import stripe
from django.utils.translation import gettext_lazy as _
from dotenv import load_dotenv

load_dotenv()

# Build paths inside the project like this: BASE_DIR / 'subdir'.
BASE_DIR = Path(__file__).resolve().parent.parent.parent


# SECURITY WARNING: keep the secret key used in production secret!
SECRET_KEY = "django-insecure-%$ucq4ithh6@#57ene##cz4b^aed=$anh8b2*#q^4!o))!_=!)"

# SECURITY WARNING: don't run with debug turned on in production!
DEBUG = True

ALLOWED_HOSTS = ["*"]


# Application definition

INSTALLED_APPS = [
    "corsheaders",
    "channels",
    "daphne",
    "unfold",  # before django.contrib.admin
    "unfold.contrib.filters",  # optional, if special filters are needed
    "unfold.contrib.forms",  # optional, if special form elements are needed
    "unfold.contrib.inlines",  # optional, if special inlines are needed
    "unfold.contrib.import_export",  # optional, if django-import-export package is used
    "unfold.contrib.guardian",  # optional, if django-guardian package is used
    "unfold.contrib.simple_history",  # optional, if django-simple-history package is used
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "drf_yasg",
    # allauth apps
    "allauth",
    "allauth.account",
    "allauth.socialaccount",
    "allauth.socialaccount.providers.google",
    "inventory",
    "authentication",
    "chat_history",
    "notification",
    "orders",
    "payments",
    "bookings",
    "voice_assistant",
    "multi_agent",
    "technical_assistance",
    "talk_to_human",
    "vehicle_trade_in",
    "faq",
    "djstripe",
    "admin_dashboard",
    "dealer_dashboard.apps.DealerDashboardConfig",
    "django_filters",
    "django_celery_beat",
    "storages",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "allauth.account.middleware.AccountMiddleware",
    "authentication.middleware.VisitorTrackingMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [os.path.join(BASE_DIR, "templates")],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

# WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"


AUTH_PASSWORD_VALIDATORS = [
    {
        "NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.CommonPasswordValidator",
    },
    {
        "NAME": "django.contrib.auth.password_validation.NumericPasswordValidator",
    },
]


# Internationalization
# https://docs.djangoproject.com/en/5.1/topics/i18n/

LANGUAGE_CODE = "en-us"

TIME_ZONE = "America/Toronto"
# TIME_ZONE = "Asia/Kolkata"

USE_I18N = True

USE_TZ = True


# Static files (CSS, JavaScript, Images)
# https://docs.djangoproject.com/en/5.1/howto/static-files/


# Static Files settings
STATIC_URL = "/static/"
STATICFILES_DIRS = [
    os.path.join(BASE_DIR, "static"),
]
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")

# Media Files settings.
MEDIA_URL = "/media/"
MEDIA_ROOT = os.path.join(BASE_DIR, "media")

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# User Model setting
AUTH_USER_MODEL = "authentication.User"

CORS_ALLOW_CREDENTIALS = True


CORS_ALLOWED_ORIGINS = [
    "http://localhost:3000",
    "http://localhost:3001",
    "http://localhost:8000",
    "http://127.0.0.1:5500",
    "http://localhost:5500",
    "https://d2b0-45-120-99-227.ngrok-free.app",
    "https://backend.teezai.com",
    "https://teezai.com",
    "http://backend.teezai.com",
    "http://teezai.com",
    "http://10.0.0.195:3000",
    "http://10.0.0.191:8000",
    "https://staging.teezai.com",
]
CSRF_TRUSTED_ORIGINS = [
    "http://127.0.0.1:5500",
    "https://d2b0-45-120-99-227.ngrok-free.app",
    "https://backend.teezai.com",
    "https://teezai.com",
    "http://backend.teezai.com",
    "http://teezai.com",
    "http://localhost:8000",
    "http://10.0.0.195:3000",
    "http://10.0.0.191:8000/docs",
    "https://staging.teezai.com",
]
# Swagger settings
SWAGGER_SETTINGS = {
    "DEFAULT_INFO": "your_project.urls.api_info",
    "SECURITY_DEFINITIONS": {
        "Bearer": {
            "type": "apiKey",
            "name": "Authorization",
            "in": "header",
            "description": 'Example: "Authorization: Bearer <your_token>"',
        }
    },
    "USE_SESSION_AUTH": False,
    "LOGIN_URL": "/api/v1/access-token/",
    "LOGOUT_URL": "/logout/",
    "JSON_EDITOR": True,
    "PERSIST_AUTH": True,
}

# JWT Settings
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "rest_framework_simplejwt.authentication.JWTAuthentication",
        "rest_framework.authentication.TokenAuthentication",  # For token-based auth
        # "rest_framework.authentication.SessionAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.AllowAny",
    ],
    "DEFAULT_FILTER_BACKENDS": [
        "django_filters.rest_framework.DjangoFilterBackend",
        "rest_framework.filters.SearchFilter",
    ],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.LimitOffsetPagination",
    "PAGE_SIZE": 10,
    'DEFAULT_THROTTLE_CLASSES': [
        'rest_framework.throttling.ScopedRateThrottle',
        'rest_framework.throttling.AnonRateThrottle',
        'rest_framework.throttling.UserRateThrottle',
    ],
    'DEFAULT_THROTTLE_RATES': {
        'anon': '5/second',
        'user': '50/second',
        "chat": "3/second",
        "call": "3/minute",
    }
}


UNFOLD = {
    "SITE_TITLE": _("TeezAI Admin Panel"),
    "SITE_HEADER": _("TeezAI Administration"),
    "SITE_SUBHEADER": _("Welcome to the TeezAI Admin Management Portal"),
    "SITE_INDEX_TITLE": _("TeezAI Admin Portal"),
}

AUTHENTICATION_BACKENDS = [
    # Needed to login by username in Django admin, regardless of `allauth`
    "django.contrib.auth.backends.ModelBackend",
    # `allauth` specific authentication methods, such as login by email
    "allauth.account.auth_backends.AuthenticationBackend",
]


SIMPLE_JWT = {
    "ACCESS_TOKEN_LIFETIME": timedelta(days=1),
    "REFRESH_TOKEN_LIFETIME": timedelta(days=7),
    "ROTATE_REFRESH_TOKENS": True,
    "BLACKLIST_AFTER_ROTATION": True,
}


# Twilio configuration
TWILIO_ACCOUNT_SID = os.environ.get("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.environ.get("TWILIO_AUTH_TOKEN")
TWILIO_PHONE_NUMBER = os.environ.get("TWILIO_PHONE_NUMBER")
TWILIO_SMS_SERVICE_SID = os.environ.get("TWILIO_SMS_SERVICE_SID")


# Email Setting
EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
EMAIL_HOST = "smtp.mailgun.org"
EMAIL_PORT = 587
EMAIL_USE_TLS = True

EMAIL_HOST_USER = os.getenv("EMAIL_HOST_USER")
EMAIL_HOST_PASSWORD = os.getenv("EMAIL_HOST_PASSWORD", "")
DEFAULT_FROM_EMAIL = EMAIL_HOST_USER


# Stripe settings
STRIPE_SECRET_KEY = os.environ.get(
    "STRIPE_SECRET_KEY",
)

DJSTRIPE_FOREIGN_KEY_TO_FIELD = "id"
STRIPE_LIVE_MODE = os.environ.get("STRIPE_LIVE_MODE", False)

OPENAI_API_KEY = os.environ.get("OPENAI_API_KEY")
SYSTEM_MESSAGE = """ You are Clara from Teez AI, an intelligent AI car-dealership assistant, specifically designed for vehicle inventory management, bookings, and customer support."""


stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

# google login
SOCIALACCOUNT_PROVIDERS = {
    "google": {
        "SCOPE": ["profile", "email"],
        "APP": {
            "client_id": os.environ["OAUTH_CLIENT_ID"],
            "secret": os.environ["OAUTH_CLIENT_SECRET"],
        },
        "AUTH_PARAMS": {
            "access_type": "online",
        },
    }
}
GOOGLE_REDIRECT_URI = "http://127.0.0.1:8000/accounts/google/login/callback/"

PASSWORD_RESET_TIMEOUT = 86400


# Django allauth config
SITE_ID = 1
LOGIN_REDIRECT_URL = "/"
LOGOUT_REDIRECT_URL = "/"
GOOGLE_CLIENT_ID = os.environ["OAUTH_CLIENT_ID"]
GOOGLE_CALLBACK_URL = os.environ["GOOGLE_REDIRECT_URI"]
GOOGLE_CLIENT_SECRET = os.environ["OAUTH_CLIENT_SECRET"]
ACCOUNT_USER_MODEL_USERNAME_FIELD = None
# ACCOUNT_USERNAME_REQUIRED = False
# ACCOUNT_EMAIL_REQUIRED = True
ACCOUNT_SIGNUP_FIELDS = ["email*", "password1*", "password2*"]
ACCOUNT_USER_MODEL_USERNAME_FIELD = "email"
ACCOUNT_LOGIN_METHODS = {"email"}


# Fronted url
FRONTED_URL_PROTOCOL = os.environ.get("FRONTED_URL_PROTOCOL", "http://")
FRONTED_URL = os.environ.get("FRONTED_URL", "localhost:3000")


# Asgi settings for Dphane
DAPHNE_OPTIONS = {
    # 2 minutes (in seconds)
    "http_timeout": 300,
}
DAPHNE_SERVER_OPTIONS = {
    "timeout": 300,
}


# celery settings
CELERY_BROKER_URL = os.environ.get("CELERY_BROKER_URL", "redis://localhost:6379/0")
CELERY_RESULT_BACKEND = os.environ.get(
    "CELERY_RESULT_BACKEND", "redis://localhost:6379/0"
)


# logger settings
LOG_DIR = BASE_DIR / "logs"
LOG_DIR.mkdir(exist_ok=True)

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "verbose": {
            "format": "[{levelname} {asctime}] {module} {message}",
            "style": "{",
        },
        "simple": {
            "format": "{levelname} {message}",
            "style": "{",
        },
    },
    "filters": {
        "warning_filter": {
            "()": "config.log_filters.WarningFilter",
        },
        "error_filter": {
            "()": "config.log_filters.ErrorFilter",
        },
        "critical_filter": {
            "()": "config.log_filters.CriticalFilter",
        },
    },
    "handlers": {
        "info_file": {
            "level": "INFO",
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "info.log",
            "formatter": "verbose",
        },
        "error_file": {
            "level": "ERROR",
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "error.log",
            "formatter": "verbose",
            "filters": ["error_filter"],
        },
        "warning_file": {
            "level": "WARNING",
            "class": "logging.FileHandler",
            "filename": LOG_DIR / "warning.log",
            "formatter": "verbose",
            "filters": ["warning_filter"],
        },
        "console": {  # Optional: for debugging
            "level": "INFO",
            "class": "logging.StreamHandler",
            "formatter": "simple",
        },
    },
    "loggers": {
        "django": {
            "handlers": ["info_file", "error_file", "warning_file", "console"],
            "level": "INFO",
            "propagate": True,
        },
        "": {  # Root logger to catch logs from custom modules
            "handlers": ["info_file", "error_file", "warning_file", "console"],
            "level": "INFO",
            "propagate": False,
        },
    },
}


# pricing plan minutes limit
PRICING_PLAN_MINUTES_LIMIT = {
    "business": os.environ.get("PRICING_PLAN_BUSINESS_MINUTES", 1200),
    "enterprise": os.environ.get("PRICING_PLAN_ENTERPRISE_MINUTES", 5000),
    "quick_boost": os.environ.get("PRICING_PLAN_QUICK_BOOST_MINUTES", 150),
    "dealer_max": os.environ.get("PRICING_PLAN_DEALER_MAX_MINUTES", 600),
    "power_pack": os.environ.get("PRICING_PLAN_POWER_PACK_MINUTES", 2000),
}
SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
