"""
Modul: rekomendasi/apps.py
Deskripsi: Konfigurasi aplikasi Django untuk modul kuesioner minat dan rekomendasi AI (`rekomendasi`).
Keterunutan: DPPL Bab 2.2 & Bab 2.4 (UC-03, UC-17, AI-01 s.d. AI-09).
"""

from django.apps import AppConfig


class RekomendasiConfig(AppConfig):
    """Konfigurasi metadata aplikasi rekomendasi."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "rekomendasi"
    verbose_name = "Kuesioner & Rekomendasi Mapel AI"
