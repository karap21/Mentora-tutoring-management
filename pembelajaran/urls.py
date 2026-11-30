"""
Modul: pembelajaran/urls.py
Deskripsi: Rute URL di bawah `/belajar/` untuk Mapel Saya, Detail Mapel, Materi,
           Pengerjaan Kuis, Hasil Kuis, dan Pengumpulan Tugas Mandiri.
Keterunutan: DPPL Bab 5.2 (UC-12 & UC-13).
"""

from django.urls import path
from . import views

urlpatterns = [
    path("", views.mapel_saya_view, name="mapel_saya"),
    path("materi/<int:materi_id>/", views.detail_materi_view, name="detail_materi"),
    path("kuis/<int:kuis_id>/", views.kerjakan_kuis_view, name="kerjakan_kuis"),
    path("kuis/hasil/<int:percobaan_id>/", views.hasil_kuis_view, name="hasil_kuis"),
    path("tugas/<int:tugas_id>/", views.detail_tugas_view, name="detail_tugas"),
    path("<str:kode_mapel>/", views.detail_mapel_view, name="detail_mapel"),
]
