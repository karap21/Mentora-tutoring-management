"""
Modul: langganan/apps.py
Deskripsi: Konfigurasi aplikasi Django untuk modul transaksi dan langganan (`langganan`).
Keterunutan: DPPL Bab 2.2 & Bab 2.4 (UC-05 s.d. UC-09).
"""

from django.apps import AppConfig


class LanggananConfig(AppConfig):
    """Konfigurasi metadata aplikasi langganan."""

    default_auto_field = "django.db.models.BigAutoField"
    name = "langganan"
    verbose_name = "Transaksi & Langganan Paket"
