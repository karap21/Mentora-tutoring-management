"""
Modul: langganan/admin.py
Deskripsi: Registrasi model `Paket`, `PaketMapel`, `Tagihan`, `TagihanDetail`, dan `Langganan` di Django Admin.
Keterunutan: DPPL Bab 5.3 (`/django-admin/`).
"""

from django.contrib import admin
from .models import Paket, PaketMapel, Tagihan, TagihanDetail, Langganan


@admin.register(Paket)
class PaketAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk paket langganan."""

    list_display = ("kode", "nama", "jenis", "harga_per_bulan", "aktif")
    list_filter = ("jenis", "aktif")
    search_fields = ("kode", "nama")


@admin.register(PaketMapel)
class PaketMapelAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk relasi paket dan mapel."""

    list_display = ("paket", "mapel")
    list_filter = ("paket", "mapel")


@admin.register(Tagihan)
class TagihanAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk tagihan pembayaran."""

    list_display = ("nomor_invoice", "siswa", "total", "status", "dibuat_pada", "dibayar_pada")
    list_filter = ("status",)
    search_fields = ("nomor_invoice", "siswa__email", "siswa__nama")


@admin.register(TagihanDetail)
class TagihanDetailAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk rincian baris tagihan."""

    list_display = ("tagihan", "paket", "durasi_bulan", "harga_per_bulan", "diskon_persen", "total")


@admin.register(Langganan)
class LanggananAdmin(admin.ModelAdmin):
    """Tampilan administrasi untuk masa aktif langganan siswa."""

    list_display = ("siswa", "paket", "mulai", "berakhir")
    list_filter = ("paket",)
