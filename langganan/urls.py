"""
Modul: langganan/urls.py
Deskripsi: Konfigurasi rute URL di bawah `/langganan/` untuk katalog paket, keranjang,
           riwayat transaksi, dan pengunduhan ulang invoice PDF siswa.
Keterunutan: DPPL Bab 5.2 (UC-05, UC-06, UC-09).
"""

from django.urls import path
from . import views

urlpatterns = [
    path("katalog/", views.katalog_paket_view, name="katalog_paket"),
    path("keranjang/", views.keranjang_view, name="keranjang"),
    path("riwayat-transaksi/", views.riwayat_transaksi_view, name="riwayat_transaksi"),
    path("invoice/<str:nomor_invoice>/", views.unduh_invoice_siswa_view, name="unduh_invoice"),
    path("bayar/", views.cari_token_bayar_view, name="bayar"),
]
