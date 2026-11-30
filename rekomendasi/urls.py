"""
Modul: rekomendasi/urls.py
Deskripsi: Rute URL untuk kuesioner minat dan endpoint JSON prediksi rekomendasi AI.
Keterunutan: DPPL Bab 5.2 (`/siswa/kuesioner/`) & SKPL Bab 3.6.
"""

from django.urls import path
from . import views

urlpatterns = [
    path("kuesioner/", views.kuesioner_minat_view, name="kuesioner_minat"),
    path("rekomendasi/api/", views.api_rekomendasi_view, name="api_rekomendasi"),
]
