"""
Modul: rekomendasi/admin.py
Deskripsi: Registrasi model `KuesionerMinat` dan `Rekomendasi` di Django Admin.
Keterunutan: DPPL Bab 5.3 (`/django-admin/`).
"""

from django.contrib import admin
from .models import KuesionerMinat, Rekomendasi


@admin.register(KuesionerMinat)
class KuesionerMinatAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk kuesioner minat siswa."""

    list_display = ("siswa", "mapel_diminati", "tujuan_belajar", "diisi_pada")
    list_filter = ("tujuan_belajar", "mapel_diminati")


@admin.register(Rekomendasi)
class RekomendasiAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk rekomendasi mapel prioritas."""

    list_display = ("siswa", "mapel", "sumber", "dibuat_pada")
    list_filter = ("sumber", "mapel")
