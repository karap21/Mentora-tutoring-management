"""
Modul: akun/apps.py
Deskripsi: Konfigurasi aplikasi Django untuk modul autentikasi dan pengguna (`akun`).
Keterunutan: DPPL Bab 2.2 & Bab 2.4 (UC-01, UC-02, UC-04).
"""

from django.apps import AppConfig


class AkunConfig(AppConfig):
    """Konfigurasi metadata aplikasi akun."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "akun"
    verbose_name = "Manajemen Akun & Peran"
