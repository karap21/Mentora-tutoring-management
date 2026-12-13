"""
Modul: config/settings.py
Deskripsi: Konfigurasi utama Django 5.2 untuk aplikasi Mentora-LMS.
Keterunutan:
- SKPL Bab 2.5 & 3.1.3: Python 3.12, Django 5.2, PostgreSQL 16, Mailpit SMTP, bcrypt.
- SKPL NFR-01 s.d. NFR-05: Keamanan kata sandi bcrypt, proteksi CSRF, sesi aman.
- DPPL Bab 4.1: Konstanta aturan bisnis (BR-03, BR-04, BR-07, BR-08, BR-09, BR-12).
"""

from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent.parent

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-mentora-lms-tubes-impal-2026-secret-key",
)
DEBUG = os.environ.get("DJANGO_DEBUG", "True").lower() in ("true", "1", "yes")
ALLOWED_HOSTS = ["127.0.0.1", "localhost", "testserver"]
INTERNAL_IPS = ["127.0.0.1", "::1", "localhost"]

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # 5 App Mentora-LMS (DPPL Bab 2.2)
    "akun.apps.AkunConfig",
    "langganan.apps.LanggananConfig",
    "pembelajaran.apps.PembelajaranConfig",
    "rekomendasi.apps.RekomendasiConfig",
    "notifikasi.apps.NotifikasiConfig",
]
if DEBUG:
    INSTALLED_APPS.append("django_browser_reload")

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
if DEBUG:
    MIDDLEWARE.append("django_browser_reload.middleware.BrowserReloadMiddleware")

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "django.template.context_processors.media",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

# Konfigurasi Database PostgreSQL 16 (mentora_tubes) dengan fallback SQLite opsional untuk isolasi CI/Test
if os.environ.get("USE_SQLITE_FOR_TEST") == "1":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "test_mentora.sqlite3",
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": os.environ.get("DB_NAME", "mentora_tubes"),
            "USER": os.environ.get("DB_USER", "postgres"),
            "PASSWORD": os.environ.get("DB_PASSWORD", "admin"),
            "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
            "PORT": os.environ.get("DB_PORT", "5432"),
        }
    }

# Custom User Model (Tabel 1: akun_pengguna)
AUTH_USER_MODEL = "akun.Pengguna"

# Hashing Kata Sandi dengan bcrypt sesuai NFR-01 & 02_insert_data.sql
PASSWORD_HASHERS = [
    "django.contrib.auth.hashers.BCryptSHA256PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
]

LANGUAGE_CODE = "id"
TIME_ZONE = "Asia/Jakarta"
USE_I18N = True
USE_TZ = True

STATIC_URL = "/static/"
STATICFILES_DIRS = [BASE_DIR / "static"]

MEDIA_URL = "/media/"
MEDIA_ROOT = BASE_DIR / "media"

LOGIN_URL = "/akun/masuk/"
LOGIN_REDIRECT_URL = "/siswa/"
LOGOUT_REDIRECT_URL = "/akun/masuk/"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Konfigurasi Keamanan HTTP & Sesi (Defensive Programming & NFR-03)
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_FAILURE_VIEW = "akun.views.csrf_failure_view"
SECURE_CONTENT_TYPE_NOSNIFF = True
X_FRAME_OPTIONS = "SAMEORIGIN"
if os.environ.get("USE_HTTPS", "False").lower() in ("true", "1", "yes"):
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_SSL_REDIRECT = True
    SECURE_HSTS_SECONDS = 31536000

# Konfigurasi Server SMTP Lokal Mailpit (SKPL Bab 2.5 & 3.1.4)
EMAIL_BACKEND = os.environ.get(
    "EMAIL_BACKEND",
    "django.core.mail.backends.smtp.EmailBackend",
)
EMAIL_HOST = os.environ.get("EMAIL_HOST", "127.0.0.1")
EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "1025"))
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = os.environ.get("EMAIL_USE_TLS", "False").lower() == "true"
EMAIL_TIMEOUT = 5
DEFAULT_FROM_EMAIL = os.environ.get("DEFAULT_FROM_EMAIL", "Mentora-LMS <noreply@mentora.id>")
SITE_BASE_URL = os.environ.get("SITE_BASE_URL", "http://127.0.0.1:8000")

# Konstanta Aturan Bisnis (DPPL Bab 4.1 — Tanpa Magic Numbers)
DURASI_MIN, DURASI_MAX = 1, 12          # BR-03
DURASI_DISKON, PERSEN_DISKON = 12, 20   # BR-04
MASA_BERLAKU_TOKEN_JAM = 72             # BR-07
AMBANG_PRETEST = 85                     # BR-08
AMBANG_KUIS_DASAR = 75                  # BR-09
INTERVAL_LAPORAN_HARI = 14              # BR-12
MAKS_UKURAN_UNGGAH_BYTES = 10 * 1024 * 1024  # UC-10 & UC-13 (10 MB)
JUMLAH_MAPEL_WAJIB = 7                  # AI-03 & UC-03
