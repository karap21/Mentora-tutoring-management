"""
Modul: notifikasi/urls.py
Deskripsi: Rute URL untuk interaksi pembacaan notifikasi in-app.
Keterunutan: SKPL FR-29, UC-18.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("baca/<int:notifikasi_id>/", views.baca_notifikasi_view, name="baca_notifikasi"),
    path("baca-semua/", views.baca_semua_notifikasi_view, name="baca_semua_notifikasi"),
]
