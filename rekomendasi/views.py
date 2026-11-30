"""
Modul: rekomendasi/views.py
Deskripsi: View tipis (`<<boundary>>`) untuk pengisian Kuesioner Minat awal maupun
           pengisian ulang dari Profil (UC-03, FR-04, FR-25), serta endpoint JSON
           prediksi rekomendasi (SKPL Bab 3.6 Pengujian Komponen AI).
Keterunutan:
- SKPL: FR-04, FR-24, FR-25, FR-27, UC-03, UC-17, AI-08, AI-09, NFR-07.
- DPPL Bab 5.2 (`/siswa/kuesioner/`).
"""

from django.contrib import messages
from django.core.exceptions import ValidationError
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_GET, require_http_methods

from akun.decorators import peran_wajib
from rekomendasi.forms import KuesionerMinatForm
from rekomendasi.models import KuesionerMinat
from rekomendasi.services.rekomendasi import RekomendasiService


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def kuesioner_minat_view(request):
    """Realisasi UC-03 & FR-25: Menyimpan kuesioner minat; lanjut ke pretest atau prediksi ulang."""
    siswa = request.user
    mode_ulang = request.GET.get("ulang") == "1" or siswa.sudah_isi_kuesioner()
    isian_terakhir = KuesionerMinat.objects.filter(siswa=siswa).select_related("mapel_diminati").first()

    if request.method == "POST":
        form = KuesionerMinatForm(request.POST)
        if form.is_valid():
            KuesionerMinat.objects.create(
                siswa=siswa,
                mapel_diminati=form.cleaned_data["mapel_diminati"],
                tujuan_belajar=form.cleaned_data["tujuan_belajar"],
            )
            belum_diag = siswa.kode_mapel_diagnostik_belum_selesai()
            if belum_diag and request.POST.get("mode_ulang") != "1":
                messages.success(
                    request,
                    "Kuesioner minat tersimpan! Selanjutnya kerjakan tes diagnostik singkat per mata pelajaran.",
                )
                return redirect("tes_diagnostik", kode_mapel=belum_diag[0])

            rek_baru = RekomendasiService().rekomendasikan(siswa)
            messages.success(
                request,
                f"Kuesioner diperbarui! Rekomendasi mapel prioritas terbarumu adalah {rek_baru.mapel.nama}.",
            )
            return redirect("dasbor_siswa")
    else:
        initial = {}
        if isian_terakhir is not None:
            initial = {
                "mapel_diminati": isian_terakhir.mapel_diminati_id,
                "tujuan_belajar": isian_terakhir.tujuan_belajar,
            }
        form = KuesionerMinatForm(initial=initial)

    return render(
        request,
        "rekomendasi/kuesioner.html",
        {
            "form": form,
            "mode_ulang": mode_ulang,
            "isian_terakhir": isian_terakhir,
        },
    )


@peran_wajib("siswa")
@require_GET
def api_rekomendasi_view(request):
    """Endpoint JSON prediksi rekomendasi untuk verifikasi black-box AI (HTTP 400 bila kuesioner kosong)."""
    siswa = request.user
    if not siswa.sudah_isi_kuesioner():
        return JsonResponse(
            {"status": "galat", "pesan": "Kuesioner minat belum dilengkapi."},
            status=400,
        )
    try:
        layanan = RekomendasiService()
        rek = layanan.rekomendasikan(siswa)
        alasan = layanan.susun_alasan_rekomendasi(siswa, rek)
        return JsonResponse(
            {
                "status": "sukses",
                "kode_mapel": rek.mapel.kode,
                "nama_mapel": rek.mapel.nama,
                "sumber": rek.sumber,
                "alasan": alasan,
            },
            status=200,
        )
    except ValidationError as exc:
        return JsonResponse({"status": "galat", "pesan": "; ".join(exc.messages)}, status=400)
