"""
Modul: pembelajaran/views.py
Deskripsi: View tipis (`<<boundary>>`) untuk alur belajar Siswa (Tes Diagnostik UC-03,
           Mapel Saya & Materi UC-12, Kuis & Tugas UC-13, Gradebook & Achievement UC-15),
           alur Guru (Dasbor Pemantauan & Detail Gradebook Siswa UC-16, Antrean & Form
           Penilaian UC-14), serta alur Admin (Kelola Modul/Materi UC-10 & Kuis/Soal UC-11).
Keterunutan:
- SKPL: FR-05, FR-15 s.d. FR-23, FR-26, FR-29, UC-03, UC-10 s.d. UC-16, BR-08, BR-09, BR-13 s.d. BR-16.
- DPPL Bab 5.2 & Bab 5.3.
"""

from decimal import Decimal
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.db.models import Max
from django.http import Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from akun.decorators import peran_wajib
from akun.models import GuruMapel, Pengguna
from langganan.models import Langganan
from pembelajaran.forms import (
    BuatKuisForm,
    PenilaianEsaiForm,
    PenilaianTugasForm,
    TambahMateriForm,
    TambahModulForm,
    TambahSoalForm,
    TambahTugasForm,
    UnggahTugasForm,
)
from pembelajaran.models import (
    Achievement,
    AchievementSiswa,
    JenisKuis,
    JawabanSiswa,
    Kuis,
    Mapel,
    Materi,
    Modul,
    PengumpulanTugas,
    PercobaanKuis,
    ProgresMateri,
    Soal,
    StatusPercobaan,
    Tugas,
)
from pembelajaran.services.achievement import AchievementService
from pembelajaran.services.adaptive import AdaptivePathService
from pembelajaran.services.konten import KontenPembelajaranService
from pembelajaran.services.penilaian import PenilaianService
from rekomendasi.services.rekomendasi import RekomendasiService


# ============================================================================
# 1. VIEW SISWA: TES DIAGNOSTIK, MATERI, KUIS, TUGAS, GRADEBOOK, ACHIEVEMENT
# ============================================================================

@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def tes_diagnostik_view(request, kode_mapel: str):
    """Realisasi UC-03 & FR-05: Pengerjaan tes diagnostik 10 soal PG sekali pakai per mapel."""
    siswa = request.user
    semua_mapel = list(Mapel.objects.all().order_by("id"))
    mapel_obj = get_object_or_404(Mapel, kode__iexact=kode_mapel)
    kuis_diag = get_object_or_404(Kuis, mapel=mapel_obj, jenis=JenisKuis.DIAGNOSTIK)

    percobaan_lama = PercobaanKuis.objects.filter(siswa=siswa, kuis=kuis_diag).first()
    if percobaan_lama is not None:
        belum = siswa.kode_mapel_diagnostik_belum_selesai()
        if belum:
            messages.info(request, f"Tes diagnostik {mapel_obj.nama} sudah selesai. Lanjut ke mapel berikutnya.")
            return redirect("tes_diagnostik", kode_mapel=belum[0])
        messages.info(request, "Seluruh tes diagnostik telah diselesaikan (BR-14).")
        return redirect("dasbor_siswa")

    soal_list = list(kuis_diag.soal.prefetch_related("pilihan").order_by("urutan", "id"))
    indeks_mapel = next((i for i, m in enumerate(semua_mapel, start=1) if m.id == mapel_obj.id), 1)
    pesan_galat = None
    jawaban_input: dict[str, str] = {}

    if request.method == "POST":
        if not soal_list:
            pesan_galat = "Soal tes diagnostik untuk mata pelajaran ini belum tersedia."
        else:
            jawaban_input = {str(s.id): (request.POST.get(f"soal_{s.id}") or "").strip() for s in soal_list}
            belum_dijawab = [s.urutan for s in soal_list if not jawaban_input.get(str(s.id))]
            if belum_dijawab:
                pesan_galat = "Seluruh soal tes diagnostik wajib dijawab sebelum dikumpulkan."
            else:
                try:
                    percobaan = PenilaianService().kumpulkan_kuis(siswa, kuis_diag, jawaban_input)
                    if KontenPembelajaranService().siswa_punya_akses_mapel(siswa, mapel_obj):
                        AdaptivePathService().cek_unlock(siswa, mapel_obj)
                    AchievementService().periksa(siswa)

                    sisa_mapel = siswa.kode_mapel_diagnostik_belum_selesai()
                    if sisa_mapel:
                        messages.success(
                            request,
                            f"Skor diagnostik {mapel_obj.nama}: {percobaan.skor_otomatis}/100. Lanjut ke mata pelajaran berikutnya.",
                        )
                        return redirect("tes_diagnostik", kode_mapel=sisa_mapel[0])

                    if siswa.sudah_isi_kuesioner():
                        rek = RekomendasiService().rekomendasikan(siswa)
                        messages.success(
                            request,
                            f"Seluruh 7 tes diagnostik selesai! Rekomendasi mapel prioritasmu: {rek.mapel.nama}.",
                        )
                    return redirect("dasbor_siswa")
                except ValidationError as exc:
                    pesan_galat = "; ".join(exc.messages)

    for s in soal_list:
        s.nilai_sebelumnya = jawaban_input.get(str(s.id), "")

    return render(
        request,
        "pembelajaran/tes_diagnostik.html",
        {
            "mapel": mapel_obj,
            "kuis": kuis_diag,
            "soal_list": soal_list,
            "nomor_mapel": indeks_mapel,
            "total_mapel": len(semua_mapel) or 7,
            "pesan_galat": pesan_galat,
        },
    )


@peran_wajib("siswa")
@require_GET
def mapel_saya_view(request):
    """Realisasi UC-12 & FR-17: Menampilkan daftar mata pelajaran dari seluruh langganan aktif siswa."""
    siswa = request.user
    id_aktif = KontenPembelajaranService().ambil_id_mapel_aktif(siswa)
    semua_mapel = list(Mapel.objects.all().order_by("id"))

    daftar_aktif = []
    daftar_terkunci = []
    for m in semua_mapel:
        if m.id in id_aktif:
            total_mat = Materi.objects.filter(modul__mapel=m).count()
            selesai_mat = ProgresMateri.objects.filter(siswa=siswa, materi__modul__mapel=m).count()
            persen = int(round((selesai_mat / total_mat) * 100)) if total_mat > 0 else 0
            daftar_aktif.append({"mapel": m, "selesai": selesai_mat, "total": total_mat, "persen": persen})
        else:
            daftar_terkunci.append(m)

    return render(
        request,
        "pembelajaran/mapel_saya.html",
        {
            "daftar_mapel": [item["mapel"] for item in daftar_aktif],
            "ringkasan_aktif": daftar_aktif,
            "daftar_belum_langganan": daftar_terkunci,
        },
    )


@peran_wajib("siswa")
@require_GET
def detail_mapel_view(request, kode_mapel: str):
    """Realisasi UC-12: Menampilkan modul dasar & lanjutan beserta status kunci dan syarat unlock."""
    siswa = request.user
    mapel_obj = get_object_or_404(Mapel, kode__iexact=kode_mapel)
    layanan_konten = KontenPembelajaranService()
    punya_akses = layanan_konten.siswa_punya_akses_mapel(siswa, mapel_obj)

    if not punya_akses:
        return render(
            request,
            "pembelajaran/detail_mapel.html",
            {
                "mapel": mapel_obj,
                "belum_berlangganan": True,
                "kode_paket_satuan": f"MAP-{mapel_obj.kode}",
            },
            status=403,
        )

    AdaptivePathService().cek_unlock(siswa, mapel_obj)
    id_selesai = set(
        ProgresMateri.objects.filter(siswa=siswa, materi__modul__mapel=mapel_obj).values_list("materi_id", flat=True)
    )

    modul_data = []
    for mod in Modul.objects.filter(mapel=mapel_obj).prefetch_related("materi", "kuis", "tugas").order_by("urutan", "id"):
        terkunci = mod.apakah_terkunci(siswa)
        materi_items = [{"obj": mat, "selesai": mat.id in id_selesai} for mat in mod.materi.all()]
        selesai_count = sum(1 for mi in materi_items if mi["selesai"])
        kuis_list_raw = list(mod.kuis.filter(jenis=JenisKuis.LATIHAN))
        kuis_items = []
        for k_obj in kuis_list_raw:
            p_qs = PercobaanKuis.objects.filter(siswa=siswa, kuis=k_obj)
            terbaik_oto = p_qs.aggregate(m=Max("skor_otomatis"))["m"]
            terbaru = p_qs.order_by("-dikumpulkan_pada", "-id").first()
            kuis_items.append(
                {
                    "obj": k_obj,
                    "skor_terbaik": terbaik_oto,
                    "lulus_unlock": (terbaik_oto is not None and terbaik_oto >= 75),
                    "menunggu_guru": bool(terbaru and terbaru.status == StatusPercobaan.MENUNGGU_PENILAIAN),
                    "percobaan_terakhir_id": terbaru.id if terbaru else None,
                }
            )
        tugas_list_raw = list(mod.tugas.all())
        tugas_items = []
        for t_obj in tugas_list_raw:
            kiriman = PengumpulanTugas.objects.filter(siswa=siswa, tugas=t_obj).order_by("-dikumpulkan_pada", "-id").first()
            tugas_items.append({"obj": t_obj, "kiriman": kiriman})
        modul_data.append(
            {
                "modul": mod,
                "terkunci": terkunci,
                "materi_items": materi_items,
                "selesai_count": selesai_count,
                "total_materi": len(materi_items),
                "kuis_list": kuis_list_raw,
                "kuis_items": kuis_items,
                "tugas_list": tugas_list_raw,
                "tugas_items": tugas_items,
            }
        )

    skor_pretest = RekomendasiService().ambil_skor_diagnostik_semua(siswa).get(mapel_obj.kode)
    return render(
        request,
        "pembelajaran/detail_mapel.html",
        {
            "mapel": mapel_obj,
            "belum_berlangganan": False,
            "modul_data": modul_data,
            "skor_pretest": skor_pretest,
        },
    )


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def detail_materi_view(request, materi_id: int):
    """Realisasi UC-12: Menampilkan isi teks/gambar/PDF materi & tombol Tandai Selesai."""
    siswa = request.user
    materi_obj = get_object_or_404(Materi.objects.select_related("modul__mapel"), pk=materi_id)
    mapel_obj = materi_obj.modul.mapel
    layanan_konten = KontenPembelajaranService()

    if not layanan_konten.siswa_punya_akses_mapel(siswa, mapel_obj):
        raise PermissionDenied("Mata pelajaran ini tidak termasuk dalam langganan aktif Anda (BR-13).")
    if materi_obj.modul.apakah_terkunci(siswa):
        raise PermissionDenied("Modul Lanjutan masih terkunci. Penuhi syarat Pretest >= 85 atau Kuis Dasar >= 75.")

    if request.method == "POST":
        layanan_konten.tandai_materi_selesai(siswa, materi_obj)
        messages.success(request, f"Materi '{materi_obj.judul}' berhasil ditandai selesai!")
        return redirect("detail_mapel", kode_mapel=mapel_obj.kode)

    sudah_selesai = ProgresMateri.objects.filter(siswa=siswa, materi=materi_obj).exists()
    materi_semodul = list(Materi.objects.filter(modul=materi_obj.modul).order_by("urutan", "id"))
    idx_skrg = next((i for i, m in enumerate(materi_semodul) if m.id == materi_obj.id), 0)
    materi_sebelumnya = materi_semodul[idx_skrg - 1] if idx_skrg > 0 else None
    materi_berikutnya = materi_semodul[idx_skrg + 1] if idx_skrg + 1 < len(materi_semodul) else None
    kuis_modul = Kuis.objects.filter(modul=materi_obj.modul, jenis=JenisKuis.LATIHAN).order_by("id").first()
    return render(
        request,
        "pembelajaran/materi.html",
        {
            "materi": materi_obj,
            "mapel": mapel_obj,
            "sudah_selesai": sudah_selesai,
            "materi_sebelumnya": materi_sebelumnya,
            "materi_berikutnya": materi_berikutnya,
            "kuis_modul": kuis_modul,
        },
    )


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def kerjakan_kuis_view(request, kuis_id: int):
    """Realisasi UC-13 & FR-18: Pengerjaan kuis latihan, konfirmasi soal kosong, & penilaian otomatis."""
    siswa = request.user
    kuis_obj = get_object_or_404(Kuis.objects.select_related("mapel", "modul"), pk=kuis_id)
    if kuis_obj.jenis == JenisKuis.DIAGNOSTIK:
        return redirect("tes_diagnostik", kode_mapel=kuis_obj.mapel.kode)

    layanan_konten = KontenPembelajaranService()
    if not layanan_konten.siswa_punya_akses_mapel(siswa, kuis_obj.mapel):
        raise PermissionDenied("Anda belum memiliki langganan aktif untuk mata pelajaran ini.")
    if kuis_obj.modul and kuis_obj.modul.apakah_terkunci(siswa):
        raise PermissionDenied("Modul Lanjutan ini masih terkunci.")

    soal_list = list(kuis_obj.soal.prefetch_related("pilihan").order_by("urutan", "id"))
    perlu_konfirmasi_kosong = False
    pesan_galat = None
    jawaban_sementara: dict[str, str] = {}

    if request.method == "POST":
        if not soal_list:
            pesan_galat = "Kuis ini belum memiliki butir soal. Silakan hubungi Admin atau Guru."
        else:
            for s in soal_list:
                jawaban_sementara[str(s.id)] = (request.POST.get(f"soal_{s.id}") or "").strip()

            ada_kosong = any(val == "" for val in jawaban_sementara.values())
            sudah_konfirmasi = request.POST.get("konfirmasi_kosong") == "1"

            if ada_kosong and not sudah_konfirmasi:
                perlu_konfirmasi_kosong = True
            else:
                try:
                    percobaan = PenilaianService().kumpulkan_kuis(siswa, kuis_obj, jawaban_sementara)
                    baru_terbuka = AdaptivePathService().cek_unlock(siswa, kuis_obj.mapel)
                    AchievementService().periksa(siswa)
                    if baru_terbuka:
                        request.session["baru_unlock_mapel"] = kuis_obj.mapel.nama
                    return redirect("hasil_kuis", percobaan_id=percobaan.id)
                except ValidationError as exc:
                    pesan_galat = "; ".join(exc.messages)

    for s in soal_list:
        s.nilai_sebelumnya = jawaban_sementara.get(str(s.id), "")

    return render(
        request,
        "pembelajaran/kuis.html",
        {
            "kuis": kuis_obj,
            "soal_list": soal_list,
            "perlu_konfirmasi_kosong": perlu_konfirmasi_kosong,
            "pesan_galat": pesan_galat,
        },
    )


@peran_wajib("siswa")
@require_GET
def hasil_kuis_view(request, percobaan_id: int):
    """Realisasi UC-13: Menampilkan skor otomatis, skor akhir, status penilaian, & info modul terbuka."""
    percobaan = get_object_or_404(
        PercobaanKuis.objects.select_related("kuis__mapel", "kuis__modul"),
        pk=percobaan_id,
    )
    if percobaan.siswa_id != request.user.id:
        raise PermissionDenied("Anda tidak berhak melihat hasil kuis siswa lain.")

    info_unlock = request.session.pop("baru_unlock_mapel", None)
    mod_lanjut = Modul.objects.filter(mapel=percobaan.kuis.mapel, level="lanjutan").first()
    lanjutan_terbuka = (not mod_lanjut.apakah_terkunci(request.user)) if mod_lanjut else False
    rincian_jawaban = list(percobaan.jawaban.select_related("soal", "pilihan").order_by("soal__urutan", "id"))

    return render(
        request,
        "pembelajaran/hasil_kuis.html",
        {
            "percobaan": percobaan,
            "rincian_jawaban": rincian_jawaban,
            "info_unlock": info_unlock,
            "lanjutan_terbuka": lanjutan_terbuka,
        },
    )


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def detail_tugas_view(request, tugas_id: int):
    """Realisasi UC-13 & FR-19: Menampilkan instruksi tugas, tenggat, unggah berkas, & status terlambat."""
    siswa = request.user
    tugas_obj = get_object_or_404(Tugas.objects.select_related("modul__mapel"), pk=tugas_id)
    layanan_konten = KontenPembelajaranService()

    if not layanan_konten.siswa_punya_akses_mapel(siswa, tugas_obj.modul.mapel):
        raise PermissionDenied("Anda belum memiliki langganan aktif untuk mata pelajaran ini.")
    if tugas_obj.modul.apakah_terkunci(siswa):
        raise PermissionDenied("Modul Lanjutan ini masih terkunci.")

    form = UnggahTugasForm(request.POST or None, request.FILES or None)
    pesan_galat = None

    if request.method == "POST":
        if form.is_valid():
            try:
                kiriman = layanan_konten.unggah_file_tugas(siswa, tugas_obj, form.cleaned_data["file"])
                ket_waktu = " (Ditandai Terlambat karena melewati tenggat)" if kiriman.terlambat else ""
                messages.success(request, f"Berkas tugas berhasil diunggah{ket_waktu} dan masuk antrean penilaian guru.")
                return redirect("detail_tugas", tugas_id=tugas_obj.id)
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Pilih berkas jawaban yang valid (PDF, DOCX, JPG, atau PNG maks. 10 MB)."

    riwayat_kiriman = list(
        PengumpulanTugas.objects.filter(tugas=tugas_obj, siswa=siswa).order_by("-dikumpulkan_pada")
    )
    tenggat_aware = (
        timezone.make_aware(tugas_obj.tenggat)
        if timezone.is_naive(tugas_obj.tenggat)
        else tugas_obj.tenggat
    )
    return render(
        request,
        "pembelajaran/tugas.html",
        {
            "tugas": tugas_obj,
            "form": form,
            "riwayat_kiriman": riwayat_kiriman,
            "pesan_galat": pesan_galat,
            "lewat_tenggat": timezone.now() > tenggat_aware,
        },
    )


@peran_wajib("siswa")
@require_GET
def gradebook_siswa_view(request):
    """Realisasi UC-15 & BR-14: Menampilkan rekap nilai kuis terbaik & tugas per mapel beserta rata-rata."""
    rekap_mapel = _susun_gradebook_siswa(request.user)
    return render(
        request,
        "pembelajaran/gradebook.html",
        {"rekap_mapel": rekap_mapel},
    )


def _susun_gradebook_siswa(siswa: Pengguna, filter_mapel: Mapel = None) -> list[dict]:
    """Menyusun struktur buku nilai (skor tertinggi kuis sesuai BR-14 + tugas + rata-rata per mapel)."""
    mapel_qs = [filter_mapel] if filter_mapel else list(Mapel.objects.all().order_by("id"))
    hasil: list[dict] = []

    for mapel_obj in mapel_qs:
        komponen_nilai: list[float] = []
        baris_kuis = []
        daftar_kuis = Kuis.objects.filter(mapel=mapel_obj).order_by("jenis", "id")

        for kuis_item in daftar_kuis:
            percobaan_qs = PercobaanKuis.objects.filter(siswa=siswa, kuis=kuis_item)
            if not percobaan_qs.exists():
                continue
            terbaik_akhir = percobaan_qs.aggregate(m=Max("skor_akhir"))["m"]
            terbaik_oto = percobaan_qs.aggregate(m=Max("skor_otomatis"))["m"]
            terbaru = percobaan_qs.order_by("-dikumpulkan_pada").first()
            nilai_pakai = terbaik_akhir if terbaik_akhir is not None else terbaik_oto
            if nilai_pakai is not None:
                komponen_nilai.append(float(nilai_pakai))
            baris_kuis.append(
                {
                    "kuis": kuis_item,
                    "skor_otomatis": terbaik_oto,
                    "skor_akhir": terbaik_akhir,
                    "status": terbaru.status if terbaru else "-",
                    "percobaan_id": terbaru.id if terbaru else None,
                    "jumlah_percobaan": percobaan_qs.count(),
                }
            )

        baris_tugas = list(
            PengumpulanTugas.objects.filter(siswa=siswa, tugas__modul__mapel=mapel_obj)
            .select_related("tugas", "dinilai_oleh")
            .order_by("-dikumpulkan_pada")
        )
        for pt in baris_tugas:
            if pt.nilai is not None:
                komponen_nilai.append(float(pt.nilai))

        rata_rata = round(sum(komponen_nilai) / len(komponen_nilai), 2) if komponen_nilai else None
        if baris_kuis or baris_tugas or filter_mapel is not None:
            hasil.append(
                {
                    "mapel": mapel_obj,
                    "kuis_list": baris_kuis,
                    "tugas_list": baris_tugas,
                    "rata_rata": rata_rata,
                }
            )
    return hasil


@peran_wajib("siswa")
@require_GET
def achievement_siswa_view(request):
    """Realisasi UC-15 & FR-23: Menampilkan achievement yang sudah diraih dan yang belum diraih."""
    siswa = request.user
    layanan_ach = AchievementService()
    layanan_ach.periksa(siswa)

    diraih_map = {
        item.achievement_id: item.diraih_pada
        for item in AchievementSiswa.objects.filter(siswa=siswa)
    }
    daftar_semua = []
    for ach in Achievement.objects.all().order_by("kode"):
        daftar_semua.append(
            {
                "achievement": ach,
                "sudah_diraih": ach.id in diraih_map,
                "diraih_pada": diraih_map.get(ach.id),
            }
        )

    return render(
        request,
        "pembelajaran/achievement.html",
        {
            "daftar_achievement": daftar_semua,
            "jumlah_diraih": len(diraih_map),
        },
    )


# ============================================================================
# 2. VIEW GURU: DASBOR PEMANTAUAN, DETAIL SISWA, ANTREAN & FORM PENILAIAN
# ============================================================================

@peran_wajib("guru")
@require_GET
def dasbor_guru_view(request):
    """Realisasi UC-16: Menampilkan progres siswa berlangganan pada mapel yang diampu guru."""
    guru = request.user
    relasi_mapel = list(GuruMapel.objects.filter(guru=guru).select_related("mapel").order_by("mapel_id"))
    id_mapel_guru = [gm.mapel_id for gm in relasi_mapel]
    hari_ini = timezone.localdate()

    id_siswa_langganan = (
        Langganan.objects.filter(
            mulai__lte=hari_ini,
            berakhir__gte=hari_ini,
            paket__paket_mapel__mapel_id__in=id_mapel_guru,
        )
        .values_list("siswa_id", flat=True)
        .distinct()
    )
    siswa_map = {s.id: s for s in Pengguna.objects.filter(id__in=id_siswa_langganan)}

    pantauan_per_mapel = []
    for gm in relasi_mapel:
        mapel_obj = gm.mapel
        id_siswa_mapel = set(
            Langganan.objects.filter(
                mulai__lte=hari_ini,
                berakhir__gte=hari_ini,
                paket__paket_mapel__mapel=mapel_obj,
            ).values_list("siswa_id", flat=True)
        )
        total_mat = Materi.objects.filter(modul__mapel=mapel_obj).count()
        mod_lanjut = Modul.objects.filter(mapel=mapel_obj, level="lanjutan").first()

        baris_siswa = []
        for sid in sorted(id_siswa_mapel):
            siswa_obj = siswa_map.get(sid)
            if siswa_obj is None:
                continue
            selesai_mat = ProgresMateri.objects.filter(siswa=siswa_obj, materi__modul__mapel=mapel_obj).count()
            persen = int(round((selesai_mat / total_mat) * 100)) if total_mat > 0 else 0
            gb = _susun_gradebook_siswa(siswa_obj, filter_mapel=mapel_obj)
            rata = gb[0]["rata_rata"] if gb else None
            lanjut_terbuka = (not mod_lanjut.apakah_terkunci(siswa_obj)) if mod_lanjut else False
            baris_siswa.append(
                {
                    "siswa": siswa_obj,
                    "persen_materi": persen,
                    "selesai_materi": selesai_mat,
                    "total_materi": total_mat,
                    "rata_rata_nilai": rata,
                    "lanjutan_terbuka": lanjut_terbuka,
                }
            )
        pantauan_per_mapel.append({"mapel": mapel_obj, "daftar_siswa": baris_siswa})

    jml_esai_menunggu = JawabanSiswa.objects.filter(
        soal__tipe="esai",
        poin__isnull=True,
        percobaan__kuis__mapel_id__in=id_mapel_guru,
    ).count()
    jml_tugas_menunggu = PengumpulanTugas.objects.filter(
        nilai__isnull=True,
        tugas__modul__mapel_id__in=id_mapel_guru,
    ).count()

    return render(
        request,
        "guru/dasbor_guru.html",
        {
            "mapel_diampu": relasi_mapel,
            "pantauan_per_mapel": pantauan_per_mapel,
            "total_antrean": jml_esai_menunggu + jml_tugas_menunggu,
        },
    )


@peran_wajib("guru")
@require_GET
def detail_progres_siswa_guru_view(request, siswa_id: int, kode_mapel: str):
    """Realisasi UC-16 Langkah 3: Guru melihat detail gradebook seorang siswa pada mapel diampu."""
    mapel_obj = get_object_or_404(Mapel, kode__iexact=kode_mapel)
    if not GuruMapel.objects.filter(guru=request.user, mapel=mapel_obj).exists():
        raise PermissionDenied("Anda tidak mengampu mata pelajaran ini.")

    siswa_obj = get_object_or_404(Pengguna, pk=siswa_id, peran="siswa")
    if not KontenPembelajaranService().siswa_punya_akses_mapel(siswa_obj, mapel_obj):
        raise PermissionDenied("Siswa tidak memiliki langganan aktif pada mata pelajaran ini.")
    rekap = _susun_gradebook_siswa(siswa_obj, filter_mapel=mapel_obj)
    return render(
        request,
        "pembelajaran/gradebook.html",
        {
            "rekap_mapel": rekap,
            "siswa_dipantau": siswa_obj,
            "mode_guru": True,
        },
    )


@peran_wajib("guru")
@require_GET
def antrean_penilaian_view(request):
    """Realisasi UC-14: Menampilkan daftar jawaban esai & berkas tugas yang belum dinilai di mapel diampu."""
    id_mapel_guru = list(
        GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True)
    )
    antrean_esai = list(
        JawabanSiswa.objects.filter(
            soal__tipe="esai",
            poin__isnull=True,
            percobaan__kuis__mapel_id__in=id_mapel_guru,
        )
        .select_related("percobaan__siswa", "percobaan__kuis__mapel", "soal")
        .order_by("percobaan__dikumpulkan_pada")
    )
    antrean_tugas = list(
        PengumpulanTugas.objects.filter(
            nilai__isnull=True,
            tugas__modul__mapel_id__in=id_mapel_guru,
        )
        .select_related("siswa", "tugas__modul__mapel")
        .order_by("dikumpulkan_pada")
    )
    return render(
        request,
        "guru/antrean_penilaian.html",
        {
            "antrean_esai": antrean_esai,
            "antrean_tugas": antrean_tugas,
        },
    )


@peran_wajib("guru")
@require_http_methods(["GET", "POST"])
def form_penilaian_view(request, item_id: int, jenis_item: str = None):
    """Realisasi UC-14 & FR-20: Formulir penilaian esai (0..bobot) atau tugas (0..100) oleh Guru."""
    tipe = (jenis_item or request.GET.get("jenis") or "").strip().lower()
    if tipe not in ("esai", "tugas"):
        id_mapel_guru = list(GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True))
        ada_esai = JawabanSiswa.objects.filter(
            pk=item_id, soal__tipe="esai", percobaan__kuis__mapel_id__in=id_mapel_guru
        ).exists()
        ada_tugas = PengumpulanTugas.objects.filter(
            pk=item_id, tugas__modul__mapel_id__in=id_mapel_guru
        ).exists()
        if ada_esai and not ada_tugas:
            tipe = "esai"
        elif ada_tugas and not ada_esai:
            tipe = "tugas"
        elif ada_esai and ada_tugas:
            raise Http404("Item penilaian ambigu; sertakan parameter jenis.")
        elif JawabanSiswa.objects.filter(pk=item_id, soal__tipe="esai").exists():
            tipe = "esai"
        else:
            tipe = "tugas"

    layanan_nilai = PenilaianService()
    pesan_galat = None

    if tipe == "esai":
        jawaban_obj = get_object_or_404(
            JawabanSiswa.objects.select_related("percobaan__siswa", "percobaan__kuis__mapel", "soal"),
            pk=item_id,
            soal__tipe="esai",
        )
        layanan_nilai._pastikan_guru_mengampu_mapel(request.user, jawaban_obj.percobaan.kuis.mapel_id)
        form = PenilaianEsaiForm(
            request.POST or None,
            bobot_maks=jawaban_obj.soal.bobot,
            initial={"poin": jawaban_obj.poin, "catatan": jawaban_obj.catatan_guru or ""},
        )
        if request.method == "POST":
            if form.is_valid():
                try:
                    layanan_nilai.simpan_nilai_esai(
                        jawaban=jawaban_obj,
                        guru=request.user,
                        poin=form.cleaned_data["poin"],
                        catatan=form.cleaned_data["catatan"],
                    )
                    messages.success(
                        request,
                        f"Nilai esai untuk {jawaban_obj.percobaan.siswa.nama} berhasil disimpan dan siswa telah diberi notifikasi.",
                    )
                    if request.POST.get("aksi") == "simpan_lanjut":
                        id_mapel_guru = list(GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True))
                        next_esai = (
                            JawabanSiswa.objects.filter(
                                soal__tipe="esai",
                                poin__isnull=True,
                                percobaan__kuis__mapel_id__in=id_mapel_guru,
                            )
                            .order_by("percobaan__dikumpulkan_pada")
                            .first()
                        )
                        if next_esai:
                            return redirect("form_penilaian_jenis", jenis_item="esai", item_id=next_esai.id)
                    return redirect("antrean_penilaian")
                except ValidationError as exc:
                    pesan_galat = "; ".join(exc.messages)
            else:
                pesan_galat = f"Masukkan skor valid antara 0 sampai {jawaban_obj.soal.bobot}."
        id_mapel_guru = list(GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True))
        sisa_antrean = JawabanSiswa.objects.filter(
            soal__tipe="esai", poin__isnull=True, percobaan__kuis__mapel_id__in=id_mapel_guru
        ).count()
        return render(
            request,
            "guru/form_penilaian.html",
            {
                "tipe_item": "esai",
                "jawaban": jawaban_obj,
                "mapel_item": jawaban_obj.percobaan.kuis.mapel,
                "sisa_antrean": sisa_antrean,
                "form": form,
                "pesan_galat": pesan_galat,
            },
        )

    tugas_kiriman = get_object_or_404(
        PengumpulanTugas.objects.select_related("siswa", "tugas__modul__mapel"),
        pk=item_id,
    )
    layanan_nilai._pastikan_guru_mengampu_mapel(request.user, tugas_kiriman.tugas.modul.mapel_id)
    form = PenilaianTugasForm(
        request.POST or None,
        initial={"nilai": tugas_kiriman.nilai, "catatan": tugas_kiriman.catatan or ""},
    )
    if request.method == "POST":
        if form.is_valid():
            try:
                layanan_nilai.simpan_nilai_tugas(
                    pengumpulan=tugas_kiriman,
                    guru=request.user,
                    nilai=form.cleaned_data["nilai"],
                    catatan=form.cleaned_data["catatan"],
                )
                messages.success(
                    request,
                    f"Nilai tugas untuk {tugas_kiriman.siswa.nama} berhasil disimpan dan notifikasi dikirim.",
                )
                if request.POST.get("aksi") == "simpan_lanjut":
                    id_mapel_guru = list(GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True))
                    next_tugas = (
                        PengumpulanTugas.objects.filter(
                            nilai__isnull=True,
                            tugas__modul__mapel_id__in=id_mapel_guru,
                        )
                        .order_by("dikumpulkan_pada")
                        .first()
                    )
                    if next_tugas:
                        return redirect("form_penilaian_jenis", jenis_item="tugas", item_id=next_tugas.id)
                return redirect("antrean_penilaian")
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Masukkan nilai tugas bulat antara 0 sampai 100."

    id_mapel_guru = list(GuruMapel.objects.filter(guru=request.user).values_list("mapel_id", flat=True))
    sisa_antrean = PengumpulanTugas.objects.filter(
        nilai__isnull=True, tugas__modul__mapel_id__in=id_mapel_guru
    ).count()
    return render(
        request,
        "guru/form_penilaian.html",
        {
            "tipe_item": "tugas",
            "pengumpulan": tugas_kiriman,
            "mapel_item": tugas_kiriman.tugas.modul.mapel,
            "sisa_antrean": sisa_antrean,
            "form": form,
            "pesan_galat": pesan_galat,
        },
    )


# ============================================================================
# 3. VIEW ADMIN: KELOLA MODUL/MATERI/TUGAS (UC-10) & KELOLA KUIS/SOAL (UC-11)
# ============================================================================

@peran_wajib("admin")
@require_http_methods(["GET", "POST"])
def kelola_materi_view(request):
    """Realisasi UC-10: Panel Admin (`/admin-panel/materi/`) pengelolaan modul, materi, dan tugas."""
    semua_mapel = list(Mapel.objects.all().order_by("id"))
    kode_pilih = (request.GET.get("mapel") or request.POST.get("kode_mapel") or "").strip().upper()
    mapel_aktif = (
        Mapel.objects.filter(kode__iexact=kode_pilih).first()
        if kode_pilih
        else (semua_mapel[0] if semua_mapel else None)
    )

    layanan = KontenPembelajaranService()
    form_modul = TambahModulForm()
    form_materi = TambahMateriForm()
    form_tugas = TambahTugasForm()
    tab_aktif = "modul"
    modul_terpilih_id = request.POST.get("modul_id", "")

    if request.method == "POST" and mapel_aktif is not None:
        jenis_form = request.POST.get("jenis_form", "")
        try:
            if jenis_form == "tambah_modul":
                tab_aktif = "modul"
                form_modul = TambahModulForm(request.POST)
                if form_modul.is_valid():
                    mod = layanan.simpan_modul(
                        mapel=mapel_aktif,
                        judul=form_modul.cleaned_data["judul"],
                        level=form_modul.cleaned_data["level"],
                        urutan=form_modul.cleaned_data["urutan"],
                    )
                    messages.success(request, f"Modul '{mod.judul}' berhasil dibuat.")
                    return redirect(f"/admin-panel/materi/?mapel={mapel_aktif.kode}")
                messages.error(request, "Gagal menyimpan modul. Periksa kembali kolom yang wajib diisi.")
            elif jenis_form == "tambah_materi":
                tab_aktif = "materi"
                form_materi = TambahMateriForm(request.POST, request.FILES)
                if form_materi.is_valid():
                    mod_target = get_object_or_404(Modul, pk=form_materi.cleaned_data["modul_id"], mapel=mapel_aktif)
                    mat = layanan.simpan_materi(
                        modul=mod_target,
                        judul=form_materi.cleaned_data["judul"],
                        tipe=form_materi.cleaned_data["tipe"],
                        urutan=form_materi.cleaned_data["urutan"],
                        konten_teks=form_materi.cleaned_data.get("konten_teks") or "",
                        berkas_pdf=form_materi.cleaned_data.get("file_pdf"),
                        berkas_gambar=form_materi.cleaned_data.get("gambar"),
                    )
                    messages.success(request, f"Materi '{mat.judul}' berhasil disimpan.")
                    return redirect(f"/admin-panel/materi/?mapel={mapel_aktif.kode}")
                messages.error(request, "Gagal menyimpan materi. Periksa kembali judul, format, dan isi materi.")
            elif jenis_form == "tambah_tugas":
                tab_aktif = "tugas"
                form_tugas = TambahTugasForm(request.POST)
                if form_tugas.is_valid():
                    mod_target = get_object_or_404(Modul, pk=form_tugas.cleaned_data["modul_id"], mapel=mapel_aktif)
                    tgs = layanan.simpan_tugas(
                        modul=mod_target,
                        judul=form_tugas.cleaned_data["judul"],
                        deskripsi=form_tugas.cleaned_data["deskripsi"],
                        tenggat=form_tugas.cleaned_data["tenggat"],
                    )
                    messages.success(request, f"Tugas '{tgs.judul}' berhasil ditambahkan.")
                    return redirect(f"/admin-panel/materi/?mapel={mapel_aktif.kode}")
                messages.error(request, "Gagal menyimpan tugas mandiri. Lengkapi judul, instruksi, dan tenggat.")
            elif jenis_form == "hapus_materi":
                mat_id = request.POST.get("materi_id", "")
                if not mat_id.isdigit():
                    raise Http404("Materi tidak ditemukan.")
                mat_hapus = get_object_or_404(Materi, pk=int(mat_id), modul__mapel=mapel_aktif)
                judul_hapus = layanan.hapus_materi(mat_hapus)
                messages.success(request, f"Materi '{judul_hapus}' berhasil dihapus.")
                return redirect(f"/admin-panel/materi/?mapel={mapel_aktif.kode}")
            elif jenis_form == "hapus_tugas":
                tgs_id = request.POST.get("tugas_id", "")
                if not tgs_id.isdigit():
                    raise Http404("Tugas tidak ditemukan.")
                tgs_hapus = get_object_or_404(Tugas, pk=int(tgs_id), modul__mapel=mapel_aktif)
                judul_hapus = layanan.hapus_tugas(tgs_hapus)
                messages.success(request, f"Tugas '{judul_hapus}' berhasil dihapus.")
                return redirect(f"/admin-panel/materi/?mapel={mapel_aktif.kode}")
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))

    daftar_modul = (
        list(Modul.objects.filter(mapel=mapel_aktif).prefetch_related("materi", "kuis", "tugas").order_by("urutan", "id"))
        if mapel_aktif
        else []
    )
    kuis_diagnostik = (
        Kuis.objects.filter(mapel=mapel_aktif, jenis=JenisKuis.DIAGNOSTIK).first()
        if mapel_aktif
        else None
    )

    return render(
        request,
        "admin_panel/kelola_materi.html",
        {
            "daftar_mapel": semua_mapel,
            "mapel_aktif": mapel_aktif,
            "daftar_modul": daftar_modul,
            "kuis_diagnostik": kuis_diagnostik,
            "form_modul": form_modul,
            "form_materi": form_materi,
            "form_tugas": form_tugas,
            "tab_aktif": tab_aktif,
            "modul_terpilih_id": modul_terpilih_id,
        },
    )


@peran_wajib("admin")
@require_http_methods(["GET", "POST"])
def kelola_kuis_view(request, modul_id: int = None, kode_mapel: str = None):
    """Realisasi UC-11: Panel Admin (`/admin-panel/materi/<modul>/kuis/`) pengelolaan kuis dan soal."""
    modul_obj = None
    if modul_id is not None:
        modul_obj = get_object_or_404(Modul.objects.select_related("mapel"), pk=modul_id)
        mapel_obj = modul_obj.mapel
        daftar_kuis_qs = Kuis.objects.filter(modul=modul_obj, jenis=JenisKuis.LATIHAN)
        jenis_default = JenisKuis.LATIHAN
    else:
        mapel_obj = get_object_or_404(Mapel, kode__iexact=kode_mapel)
        daftar_kuis_qs = Kuis.objects.filter(mapel=mapel_obj, jenis=JenisKuis.DIAGNOSTIK)
        jenis_default = JenisKuis.DIAGNOSTIK

    hanya_pg = jenis_default == JenisKuis.DIAGNOSTIK
    kuis_pertama = daftar_kuis_qs.order_by("id").first()
    urutan_berikut = (
        (Soal.objects.filter(kuis=kuis_pertama).aggregate(m=Max("urutan"))["m"] or 0) + 1
        if kuis_pertama
        else 1
    )

    layanan = KontenPembelajaranService()
    form_kuis = BuatKuisForm(initial={"jenis": jenis_default})
    form_soal = TambahSoalForm(hanya_pg=hanya_pg, initial={"urutan": urutan_berikut})
    kuis_terpilih_id = request.POST.get("kuis_id", "")

    if request.method == "POST":
        aksi = request.POST.get("aksi", "")
        try:
            if aksi == "buat_kuis":
                form_kuis = BuatKuisForm(request.POST)
                if form_kuis.is_valid():
                    kuis_baru = Kuis.objects.create(
                        mapel=mapel_obj,
                        modul=modul_obj if jenis_default == JenisKuis.LATIHAN else None,
                        judul=form_kuis.cleaned_data["judul"],
                        jenis=jenis_default,
                    )
                    messages.success(request, f"Kuis '{kuis_baru.judul}' berhasil dibuat.")
                    return redirect(request.path)
                messages.error(request, "Gagal membuat kuis. Pastikan judul kuis sudah diisi dengan benar.")
            elif aksi == "tambah_soal":
                form_soal = TambahSoalForm(request.POST, hanya_pg=hanya_pg)
                if form_soal.is_valid():
                    kuis_target = get_object_or_404(Kuis, pk=form_soal.cleaned_data["kuis_id"], mapel=mapel_obj)
                    indeks_benar = form_soal.cleaned_data.get("opsi_benar") or "1"
                    opsi_pg = [
                        (form_soal.cleaned_data.get("opsi_1") or "", indeks_benar == "1"),
                        (form_soal.cleaned_data.get("opsi_2") or "", indeks_benar == "2"),
                        (form_soal.cleaned_data.get("opsi_3") or "", indeks_benar == "3"),
                        (form_soal.cleaned_data.get("opsi_4") or "", indeks_benar == "4"),
                    ]
                    layanan.tambah_soal_kuis(
                        kuis=kuis_target,
                        tipe=form_soal.cleaned_data["tipe"],
                        pertanyaan=form_soal.cleaned_data["pertanyaan"],
                        bobot=form_soal.cleaned_data["bobot"],
                        urutan=form_soal.cleaned_data["urutan"],
                        opsi_pg=opsi_pg,
                        kunci_isian=form_soal.cleaned_data.get("kunci_isian") or "",
                    )
                    messages.success(request, "Butir soal baru berhasil ditambahkan ke dalam kuis.")
                    return redirect(request.path)
                messages.error(request, "Gagal menambahkan soal. Periksa kembali pertanyaan, bobot, dan pilihan jawaban.")
            elif aksi == "hapus_soal":
                soal_id = request.POST.get("soal_id", "")
                if not soal_id.isdigit():
                    raise Http404("Soal tidak ditemukan.")
                soal_hapus = get_object_or_404(Soal, pk=int(soal_id), kuis__mapel=mapel_obj)
                no_hapus = layanan.hapus_soal(soal_hapus)
                messages.success(request, f"Butir soal #{no_hapus} berhasil dihapus dari kuis.")
                return redirect(request.path)
        except ValidationError as exc:
            messages.error(request, "; ".join(exc.messages))

    daftar_kuis = list(daftar_kuis_qs.prefetch_related("soal__pilihan").order_by("id"))
    return render(
        request,
        "admin_panel/kelola_kuis.html",
        {
            "mapel": mapel_obj,
            "modul": modul_obj,
            "jenis_default": jenis_default,
            "daftar_kuis": daftar_kuis,
            "form_kuis": form_kuis,
            "form_soal": form_soal,
            "kuis_terpilih_id": kuis_terpilih_id,
        },
    )
