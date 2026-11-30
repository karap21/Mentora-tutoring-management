"""
Modul: notifikasi/apps.py
Deskripsi: Konfigurasi aplikasi Django untuk modul notifikasi in-app dan email progres (`notifikasi`).
Keterunutan: DPPL Bab 2.2 & Bab 2.4 (UC-18, FR-28, FR-29, BR-12).
"""

from django.apps import AppConfig


class NotifikasiConfig(AppConfig):
    """Konfigurasi metadata aplikasi notifikasi."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "notifikasi"
    verbose_name = "Notifikasi & Laporan Progres"
