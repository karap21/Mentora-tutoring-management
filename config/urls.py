"""
Modul: config/urls.py
Deskripsi: Konfigurasi rute URL induk Mentora-LMS yang mengunci seluruh 27+ halaman
           Publik, Orang Tua, Siswa, Guru, dan Admin sesuai spesifikasi DPPL Bab 5.
Keterunutan:
- DPPL Bab 5.1 (Publik & Orang Tua), Bab 5.2 (Siswa), dan Bab 5.3 (Guru & Admin).
"""

from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

from akun import views as akun_views
from langganan import views as langganan_views
from pembelajaran import views as pembelajaran_views

urlpatterns = [
    # Konsol Admin bawaan Django
    path("django-admin/", admin.site.urls),

    # 5.1 Halaman Publik dan Orang Tua (Tanpa Login)
    path("", akun_views.beranda_view, name="beranda"),
    path("syarat-ketentuan/", akun_views.syarat_ketentuan_view, name="syarat_ketentuan"),
    path("akun/", include("akun.urls")),
    path("bayar/<str:token>/", langganan_views.bayar_bertoken_view, name="bayar_tagihan"),
    path("bayar/<str:token>/selesai/", langganan_views.bayar_selesai_view, name="bayar_selesai"),
    path("bayar/<str:token>/invoice/", langganan_views.unduh_invoice_ortu_view, name="unduh_invoice_ortu"),

    # 5.2 Halaman Siswa (Kuesioner, Tes Diagnostik, Dasbor, Nilai, Achievement, Profil, Transaksi, Belajar)
    path("siswa/", akun_views.dasbor_siswa_view, name="dasbor_siswa"),
    path("siswa/", include("rekomendasi.urls")),
    path("siswa/tes-diagnostik/<str:kode_mapel>/", pembelajaran_views.tes_diagnostik_view, name="tes_diagnostik"),
    path("siswa/nilai/", pembelajaran_views.gradebook_siswa_view, name="gradebook_siswa"),
    path("siswa/achievement/", pembelajaran_views.achievement_siswa_view, name="achievement_siswa"),
    path("siswa/profil/", akun_views.profil_siswa_view, name="profil_siswa"),
    path("langganan/", include("langganan.urls")),
    path("belajar/", include("pembelajaran.urls")),
    path("notifikasi/", include("notifikasi.urls")),

    # 5.3 Halaman Guru
    path("guru/", pembelajaran_views.dasbor_guru_view, name="dasbor_guru"),
    path(
        "guru/siswa/<int:siswa_id>/<str:kode_mapel>/",
        pembelajaran_views.detail_progres_siswa_guru_view,
        name="detail_progres_siswa_guru",
    ),
    path("guru/penilaian/", pembelajaran_views.antrean_penilaian_view, name="antrean_penilaian"),
    path("guru/penilaian/<int:item_id>/", pembelajaran_views.form_penilaian_view, name="form_penilaian"),
    path(
        "guru/penilaian/<str:jenis_item>/<int:item_id>/",
        pembelajaran_views.form_penilaian_view,
        name="form_penilaian_jenis",
    ),

    # 5.3 Halaman Admin Panel
    path("admin-panel/guru/", akun_views.kelola_guru_view, name="kelola_guru"),
    path("admin-panel/paket/", langganan_views.kelola_paket_view, name="kelola_paket"),
    path("admin-panel/materi/", pembelajaran_views.kelola_materi_view, name="kelola_materi"),
    path(
        "admin-panel/materi/<int:modul_id>/kuis/",
        pembelajaran_views.kelola_kuis_view,
        name="kelola_kuis",
    ),
    path(
        "admin-panel/kuis/diagnostik/<str:kode_mapel>/",
        pembelajaran_views.kelola_kuis_view,
        name="kelola_kuis_diagnostik",
    ),
]

if "django_browser_reload" in settings.INSTALLED_APPS:
    urlpatterns += [
        path("__reload__/", include("django_browser_reload.urls")),
    ]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
