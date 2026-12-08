"""
Modul: akun/urls.py
Deskripsi: Konfigurasi rute URL untuk autentikasi (`/akun/masuk/`, `/akun/keluar/`,
           `/akun/daftar/`) dan pengalihan profil siswa.
Keterunutan: DPPL Bab 5.1 & Bab 5.2 (UC-01, UC-02, UC-03).
"""

from django.urls import path
from . import views

urlpatterns = [
    path("masuk/", views.masuk_view, name="masuk"),
    path("keluar/", views.keluar_view, name="keluar"),
    path("daftar/", views.daftar_view, name="daftar"),
    path("cek-email/", views.cek_email_daftar_view, name="cek_email_daftar"),
    path("profil/", views.profil_redirect_view, name="profil"),
]
