"""Django settings for Resto Flow."""
import os
from pathlib import Path

import dj_database_url
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / '.env')

SECRET_KEY = os.environ['SECRET_KEY']  # lives in .env, never in code
DEBUG = os.getenv('DEBUG', 'False') == 'True'
ALLOWED_HOSTS = ['localhost', '127.0.0.1']

# Render sets this to your site's address, for example resto-flow.onrender.com
RENDER_HOST = os.getenv('RENDER_EXTERNAL_HOSTNAME', '')
if RENDER_HOST:
    ALLOWED_HOSTS.append(RENDER_HOST)
    CSRF_TRUSTED_ORIGINS = [f'https://{RENDER_HOST}']
    SECURE_PROXY_SSL_HEADER = ('HTTP_X_FORWARDED_PROTO', 'https')  # Render handles HTTPS
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    ACCOUNT_DEFAULT_HTTP_PROTOCOL = 'https'  # for the Google redirect address

INSTALLED_APPS = [
    'unfold',
    'django.contrib.admin',
    'django.contrib.auth',
    'django.contrib.contenttypes',
    'django.contrib.sessions',
    'django.contrib.messages',
    'django.contrib.staticfiles',
    'myapp',
]

MIDDLEWARE = [
    'django.middleware.security.SecurityMiddleware',
    'whitenoise.middleware.WhiteNoiseMiddleware',  # serves CSS, JS and video online
    'django.contrib.sessions.middleware.SessionMiddleware',
    'django.middleware.common.CommonMiddleware',
    'django.middleware.csrf.CsrfViewMiddleware',
    'django.contrib.auth.middleware.AuthenticationMiddleware',
    'django.contrib.messages.middleware.MessageMiddleware',
    'django.middleware.clickjacking.XFrameOptionsMiddleware',
]

ROOT_URLCONF = 'myproject.urls'
WSGI_APPLICATION = 'myproject.wsgi.application'

TEMPLATES = [{
    'BACKEND': 'django.template.backends.django.DjangoTemplates',
    'DIRS': [BASE_DIR / 'templates'],
    'APP_DIRS': True,
    'OPTIONS': {'context_processors': [
        'django.template.context_processors.request',
        'django.contrib.auth.context_processors.auth',
        'django.contrib.messages.context_processors.messages',
    ]},
}]

# Online: PostgreSQL from DATABASE_URL. On your computer: db.sqlite3 as before.
DATABASES = {'default': dj_database_url.config(
    default=f'sqlite:///{BASE_DIR / "db.sqlite3"}', conn_max_age=60, conn_health_checks=True)}

AUTH_PASSWORD_VALIDATORS = [
    {'NAME': f'django.contrib.auth.password_validation.{name}'}
    for name in ('UserAttributeSimilarityValidator', 'MinimumLengthValidator',
                 'CommonPasswordValidator', 'NumericPasswordValidator')
]

LANGUAGE_CODE = 'en-us'
TIME_ZONE = 'Asia/Kolkata'
USE_I18N = True
USE_TZ = True

STATIC_URL = '/static/'
STATICFILES_DIRS = [BASE_DIR / 'static']
STATIC_ROOT = BASE_DIR / 'staticfiles'
MEDIA_URL = '/media/'
MEDIA_ROOT = BASE_DIR / 'media'

MAILERS = {'default': {'BACKEND': 'django.core.mail.backends.console.EmailBackend'}}

UNFOLD = {
    'SITE_TITLE': 'Resto Flow Admin',
    'SITE_HEADER': 'Resto Flow',
    'SITE_URL': '/',
    'THEME': 'light',
    'SITE_SUBHEADER': 'Administration Panel',
    'SHOW_HISTORY': True,
    'SHOW_VIEW_ON_SITE': True,
    'BORDER_RADIUS': '6px',
    'SIDEBAR': {'show_search': True, 'show_all_applications': True},
}

LOGIN_URL = 'login'
LOGIN_REDIRECT_URL = 'go'
LOGOUT_REDIRECT_URL = 'home'

# ---- Login with Google (Part 4) ----
INSTALLED_APPS += ['allauth', 'allauth.account', 'allauth.socialaccount',
                   'allauth.socialaccount.providers.google']
MIDDLEWARE += ['allauth.account.middleware.AccountMiddleware']
AUTHENTICATION_BACKENDS = [
    'django.contrib.auth.backends.ModelBackend',
    'allauth.account.auth_backends.AuthenticationBackend',
]
GOOGLE_CLIENT_ID = os.getenv('GOOGLE_CLIENT_ID', '')
SOCIALACCOUNT_PROVIDERS = {'google': {
    'APPS': [{'client_id': GOOGLE_CLIENT_ID,
              'secret': os.getenv('GOOGLE_CLIENT_SECRET', '')}],
    'SCOPE': ['profile', 'email'],
    'AUTH_PARAMS': {'prompt': 'select_account'},
}}
ACCOUNT_ADAPTER = 'myapp.adapters.AccountAdapter'
SOCIALACCOUNT_ADAPTER = 'myapp.adapters.GoogleAdapter'
ACCOUNT_SIGNUP_FIELDS = ['email*', 'username*', 'password1*']
ACCOUNT_EMAIL_VERIFICATION = 'none'
# Needed for Google One Tap on localhost
SECURE_REFERRER_POLICY = 'no-referrer-when-downgrade'
SECURE_CROSS_ORIGIN_OPENER_POLICY = 'same-origin-allow-popups'
ACCOUNT_LOGIN_METHODS = {'username', 'email'}