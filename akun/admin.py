"""
Modul: akun/admin.py
Deskripsi: Registrasi model `Pengguna`, `ProfilSiswa`, dan `GuruMapel` pada konsol Django Admin.
Keterunutan: DPPL Bab 5.3 (`/django-admin/`).
"""

from django.contrib import admin
from .models import Pengguna, ProfilSiswa, GuruMapel


@admin.register(Pengguna)
class PenggunaAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk akun pengguna."""

    list_display = ("id", "email", "nama", "peran", "is_active", "date_joined")
    list_filter = ("peran", "is_active")
    search_fields = ("email", "nama")


@admin.register(ProfilSiswa)
class ProfilSiswaAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk profil siswa."""

    list_display = ("id", "pengguna", "kelas", "email_orang_tua", "persetujuan_siswa_pada")
    list_filter = ("kelas",)
    search_fields = ("pengguna__nama", "pengguna__email", "email_orang_tua")


@admin.register(GuruMapel)
class GuruMapelAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk penugasan mata pelajaran guru."""

    list_display = ("id", "guru", "mapel")
    list_filter = ("mapel",)
