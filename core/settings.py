import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

import sys
from django.core.exceptions import ImproperlyConfigured
DEBUG = os.environ.get('DJANGO_DEBUG', 'False') == 'True'
SECRET_KEY = os.environ.get('DJANGO_SECRET_KEY')
if not SECRET_KEY:
    if DEBUG or 'pytest' in sys.modules:
        SECRET_KEY = 'django-insecure-local-dev-only-key'
    else:
        raise ImproperlyConfigured('DJANGO_SECRET_KEY must be set when DEBUG is False')

SERVER_IP = os.environ.get('DJANGO_SERVER_IP', '')
SITE_DOMAIN = os.environ.get("SITE_DOMAIN", "").strip()
ALLOWED_HOSTS = ['localhost', '127.0.0.1'] + ([SERVER_IP] if SERVER_IP else []) + ([SITE_DOMAIN] if SITE_DOMAIN else [])
CSRF_TRUSTED_ORIGINS = ['http://localhost:8000', 'http://127.0.0.1:8000'] + ([f'http://{SERVER_IP}'] if SERVER_IP else []) + ([f'https://{SITE_DOMAIN}', f'http://{SITE_DOMAIN}'] if SITE_DOMAIN else [])

INSTALLED_APPS = [
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'web',
    'teleport',
    'en_portal',
]

MIDDLEWARE = [
    'en_portal.middleware.HostRouterMiddleware',
    'django.middleware.security.SecurityMiddleware',
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'core.xss_middleware.SanitizePostMiddleware',
    'core.xss_middleware.SecurityHeadersMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'core.urls'

TEMPLATES = [
    {
        'BACKEND': 'django.template.backends.django.DjangoTemplates',
        'DIRS': [],
        'APP_DIRS': True,
        'OPTIONS': {
            'context_processors': [
                'django.template.context_processors.request',
                'django.contrib.auth.context_processors.auth',
                'django.contrib.messages.context_processors.messages',
                'core.context_processors.platform_info',
            ],
        },
    },
]

WSGI_APPLICATION = 'core.wsgi.application'

DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': BASE_DIR / 'db.sqlite3',
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': 'django.contrib.auth.password_validation.UserAttributeSimilarityValidator'},
    {'NAME': 'django.contrib.auth.password_validation.MinimumLengthValidator'},
    {'NAME': 'django.contrib.auth.password_validation.CommonPasswordValidator'},
    {'NAME': 'django.contrib.auth.password_validation.NumericPasswordValidator'},
]

LANGUAGE_CODE = 'ru-ru'
TIME_ZONE = 'Europe/Volgograd'
USE_I18N = True
USE_TZ = True

STATIC_URL = 'static/'
STATICFILES_DIRS = [
    BASE_DIR / 'web/static',
]
STATIC_ROOT = BASE_DIR / 'staticfiles'

MAILERS = {
    'default': {
        'BACKEND': 'django.core.mail.backends.console.EmailBackend',
    },
}

LOGIN_URL = '/login/'
LOGIN_REDIRECT_URL = '/cabinet/'


# --- Защита от XSS и перехвата сессий ---
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = 'Lax'
CSRF_COOKIE_SAMESITE = 'Lax'
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_BROWSER_XSS_FILTER = True
X_FRAME_OPTIONS = 'DENY'

if 'open.danisystems.top' not in ALLOWED_HOSTS:
    ALLOWED_HOSTS.append('open.danisystems.top')

if os.environ.get('PG_PASSWORD'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': 'dani_systems_ru',
            'USER': 'dani_db',
            'PASSWORD': os.environ['PG_PASSWORD'],
            'HOST': '127.0.0.1',
            'PORT': '5432',
        },
        'en_db': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': 'openbiz_en',
            'USER': 'dani_db',
            'PASSWORD': os.environ['PG_PASSWORD'],
            'HOST': '127.0.0.1',
            'PORT': '5432',
        },
    }
    DATABASE_ROUTERS = ['en_portal.db_router.HostDatabaseRouter']

if os.environ.get('PG_PASSWORD'):
    DATABASES = {
        'default': {
            'ENGINE': 'django.db.backends.postgresql',
            'NAME': 'dani_systems_ru',
            'USER': 'dani_db',
            'PASSWORD': os.environ['PG_PASSWORD'],
            'HOST': '127.0.0.1',
            'PORT': '5432',
        }
    }
