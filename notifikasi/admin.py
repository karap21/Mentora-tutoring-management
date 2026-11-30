"""
Modul: notifikasi/admin.py
Deskripsi: Registrasi model `Notifikasi` dan `LogEmailProgres` di Django Admin.
Keterunutan: DPPL Bab 5.3 (`/django-admin/`).
"""

from django.contrib import admin
from .models import Notifikasi, LogEmailProgres


@admin.register(Notifikasi)
class NotifikasiAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk notifikasi in-app."""

    list_display = ("pengguna", "judul", "dibaca", "dibuat_pada")
    list_filter = ("dibaca",)


@admin.register(LogEmailProgres)
class LogEmailProgresAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk log pengiriman email progres."""

    list_display = ("siswa", "periode_mulai", "periode_akhir", "status", "dikirim_pada")
    list_filter = ("status",)
