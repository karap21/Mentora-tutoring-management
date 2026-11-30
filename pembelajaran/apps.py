"""
Modul: pembelajaran/apps.py
Deskripsi: Konfigurasi aplikasi Django untuk modul materi, kuis, tugas, dan achievement (`pembelajaran`).
Keterunutan: DPPL Bab 2.2 & Bab 2.4 (UC-10 s.d. UC-16).
"""

from django.apps import AppConfig


class PembelajaranConfig(AppConfig):
    """Konfigurasi metadata aplikasi pembelajaran."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "pembelajaran"
    verbose_name = "Pembelajaran & Evaluasi"
