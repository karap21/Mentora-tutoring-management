"""
Modul: akun/views.py
Deskripsi: View tipis (`<<boundary>>`) untuk halaman Beranda, Syarat & Ketentuan,
           Registrasi Siswa (UC-01), Login/Logout (UC-02), Dasbor Siswa (UC-17, UC-18),
           Profil Siswa (FR-25), dan Panel Admin Kelola Guru (UC-04).
Keterunutan:
- SKPL: FR-01 s.d. FR-03, FR-06, FR-24, FR-25, UC-01, UC-02, UC-04, UC-17, UC-18.
- DPPL Bab 5.1, Bab 5.2, & Bab 5.3.
"""

from django.conf import settings
from urllib.parse import quote
from django.contrib import messages
from django.contrib.auth import authenticate, login, logout
from django.core.exceptions import ValidationError
from django.core.validators import validate_email
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.cache import never_cache
from django.views.decorators.http import require_GET, require_http_methods, require_POST

from akun.decorators import peran_wajib
from akun.forms import KelolaGuruForm, LoginForm, RegistrasiSiswaForm
from akun.models import JenjangKelas, Pengguna
from akun.services import AkunService
from langganan.models import Langganan, Paket
from pembelajaran.models import Achievement, AchievementSiswa, Kuis, Mapel, Materi, Modul, PengumpulanTugas, PercobaanKuis, ProgresMateri
from pembelajaran.services.konten import KontenPembelajaranService
from rekomendasi.models import KuesionerMinat
from rekomendasi.services.rekomendasi import RekomendasiService


@require_GET
def beranda_view(request):
    """Menampilkan halaman beranda publik (`/`) beserta ringkasan paket dan simulasi adaptif."""
    try:
        daftar_mapel = list(Mapel.objects.all().order_by("kode")[:12])
        daftar_paket = list(
            Paket.objects.filter(aktif=True)
            .prefetch_related("paket_mapel__mapel")
            .order_by("jenis", "-harga_per_bulan", "kode")[:12]
        )
        daftar_achievement = list(Achievement.objects.all().order_by("kode")[:4])
        total_mapel = Mapel.objects.count()
        total_modul = Modul.objects.count()
        total_kuis = Kuis.objects.count()
    except Exception:
        daftar_mapel, daftar_paket, daftar_achievement = [], [], []
        total_mapel = total_modul = total_kuis = 0

    langganan_aktif_siswa = []
    if request.user.is_authenticated and getattr(request.user, "peran", "") == "siswa":
        hari_ini = timezone.localdate()
        langganan_aktif_siswa = list(
            Langganan.objects.filter(
                siswa=request.user,
                mulai__lte=hari_ini,
                berakhir__gte=hari_ini,
            ).select_related("paket")
        )

    context = {
        "daftar_mapel": daftar_mapel,
        "daftar_paket": daftar_paket,
        "daftar_achievement": daftar_achievement,
        "langganan_aktif_siswa": langganan_aktif_siswa,
        "total_mapel": total_mapel,
        "total_modul": total_modul,
        "total_kuis": total_kuis,
        "ambang_pretest": getattr(settings, "AMBANG_PRETEST", 85),
        "ambang_kuis_dasar": getattr(settings, "AMBANG_KUIS_DASAR", 75),
        "durasi_min": getattr(settings, "DURASI_MIN", 1),
        "durasi_max": getattr(settings, "DURASI_MAX", 12),
        "durasi_diskon": getattr(settings, "DURASI_DISKON", 12),
        "persen_diskon": getattr(settings, "PERSEN_DISKON", 20),
        "masa_berlaku_token_jam": getattr(settings, "MASA_BERLAKU_TOKEN_JAM", 72),
        "interval_laporan_hari": getattr(settings, "INTERVAL_LAPORAN_HARI", 14),
    }
    return render(request, "beranda.html", context)


@require_GET
def syarat_ketentuan_view(request):
    """Menampilkan halaman Syarat dan Ketentuan serta Kebijakan Privasi (`/syarat-ketentuan/`)."""
    return render(request, "syarat_ketentuan.html")


def _simpan_handoff_paket(request) -> tuple[str, str]:
    """Menyimpan pilihan paket & durasi dari kalkulator beranda ke sesi siswa."""
    kode_paket = (request.POST.get("paket") or request.GET.get("paket") or "").strip().upper()
    durasi_raw = (request.POST.get("durasi") or request.GET.get("durasi") or "").strip()
    durasi_valid = durasi_raw if durasi_raw.isdigit() and 1 <= int(durasi_raw) <= 12 else ""
    if kode_paket:
        request.session["keranjang_kode_paket"] = kode_paket
        if durasi_valid:
            request.session["keranjang_durasi_bulan"] = durasi_valid
    return kode_paket, durasi_valid


@never_cache
@require_GET
def cek_email_daftar_view(request):
    """Memeriksa apakah email sudah terdaftar untuk peringatan dini saat registrasi siswa."""
    email = (request.GET.get("email") or "").strip().lower()
    if not email:
        return JsonResponse({"terdaftar": False})
    return JsonResponse({"terdaftar": Pengguna.objects.filter(email__iexact=email).exists()})


def csrf_failure_view(request, reason=""):
    """Menampilkan halaman peringatan ramah saat token CSRF formulir kedaluwarsa atau tidak cocok."""
    return render(
        request,
        "akun/csrf_gagal.html",
        {"tujuan_muat_ulang": request.path or "/"},
        status=403,
    )


@never_cache
@require_http_methods(["GET", "POST"])
def daftar_view(request):
    """Realisasi UC-01: Memvalidasi registrasi siswa, menyimpan ke DB, & mengarahkan ke kuesioner (UC-03)."""
    if request.user.is_authenticated:
        return _arahkan_sesuai_peran(request.user)

    paket_pilih = (request.POST.get("paket") or request.GET.get("paket") or "").strip().upper()
    durasi_pilih = (request.POST.get("durasi") or request.GET.get("durasi") or "").strip()
    form = RegistrasiSiswaForm(request.POST or None)
    pesan_galat = None

    if request.method == "POST":
        if form.is_valid():
            try:
                siswa_baru = AkunService().registrasi_siswa(
                    nama=form.cleaned_data["nama"],
                    email=form.cleaned_data["email"],
                    kelas=form.cleaned_data["kelas"],
                    email_orang_tua=form.cleaned_data["email_orang_tua"],
                    password=form.cleaned_data["password"],
                    setuju_tos=form.cleaned_data["setuju_tos"],
                )
                login(request, siswa_baru)
                _simpan_handoff_paket(request)
                messages.success(
                    request,
                    "Akun siswa berhasil dibuat! Silakan lengkapi kuesioner minat dan tes diagnostik awal.",
                )
                return redirect("kuesioner_minat")
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Terdapat kesalahan pada data pendaftaran. Periksa kembali kolom yang ditandai."

    return render(
        request,
        "akun/daftar.html",
        {
            "form": form,
            "pesan_galat": pesan_galat,
            "paket_pilih": paket_pilih,
            "durasi_pilih": durasi_pilih,
        },
    )


@never_cache
@require_http_methods(["GET", "POST"])
def masuk_view(request):
    """Realisasi UC-02: Login pengguna (Siswa, Guru, Admin) dengan pemeriksaan hash bcrypt & status aktif."""
    if request.user.is_authenticated:
        return _arahkan_sesuai_peran(request.user)

    paket_pilih = (request.POST.get("paket") or request.GET.get("paket") or "").strip().upper()
    durasi_pilih = (request.POST.get("durasi") or request.GET.get("durasi") or "").strip()
    form = LoginForm(request.POST or None)
    pesan_galat = None

    if request.method == "POST" and form.is_valid():
        email = form.cleaned_data["email"].strip().lower()
        password = form.cleaned_data["password"]

        user = authenticate(request, username=email, password=password)
        if user is not None:
            login(request, user)
            kode_handoff, durasi_handoff = _simpan_handoff_paket(request)
            if kode_handoff and user.adalah_siswa() and user.sudah_selesai_onboarding():
                q_durasi = f"&durasi={durasi_handoff}" if durasi_handoff else ""
                return redirect(f"/langganan/keranjang/?paket={quote(kode_handoff, safe='')}{q_durasi}")
            return _arahkan_sesuai_peran(user)

        pengguna_db = Pengguna.objects.filter(email__iexact=email).first()
        if pengguna_db and not pengguna_db.is_active and pengguna_db.check_password(password):
            pesan_galat = "Akun Anda telah dinonaktifkan oleh Admin."
        else:
            pesan_galat = "Email atau kata sandi salah"

    return render(
        request,
        "akun/masuk.html",
        {
            "form": form,
            "pesan_galat": pesan_galat,
            "paket_pilih": paket_pilih,
            "durasi_pilih": durasi_pilih,
        },
    )


@require_POST
def keluar_view(request):
    """Realisasi UC-02: Menghapus sesi pengguna aktif dan mengarahkan kembali ke halaman login."""
    logout(request)
    messages.info(request, "Anda telah berhasil keluar dari sesi.")
    return redirect("masuk")


def _arahkan_sesuai_peran(user: Pengguna):
    """Mengarahkan pengguna ke dasbor perannya, atau ke UC-03 bila siswa belum selesai onboarding."""
    if user.adalah_admin():
        return redirect("kelola_guru")
    if user.adalah_guru():
        return redirect("dasbor_guru")
    if hasattr(user, "profil_siswa") and Mapel.objects.exists():
        if not user.sudah_isi_kuesioner():
            return redirect("kuesioner_minat")
        belum_diag = user.kode_mapel_diagnostik_belum_selesai()
        if belum_diag:
            return redirect("tes_diagnostik", kode_mapel=belum_diag[0])
    return redirect("dasbor_siswa")


@peran_wajib("siswa")
@require_GET
def dasbor_siswa_view(request):
    """Menampilkan Dasbor Siswa (`/siswa/`) berisi rekomendasi AI, progres per mapel, langganan, & notifikasi."""
    siswa = request.user
    layanan_rek = RekomendasiService()

    rekomendasi_terbaru = siswa.rekomendasi.select_related("mapel").order_by("-dibuat_pada", "-id").first()
    if rekomendasi_terbaru is None and siswa.sudah_isi_kuesioner() and Mapel.objects.exists():
        try:
            rekomendasi_terbaru = layanan_rek.rekomendasikan(siswa)
        except ValidationError:
            rekomendasi_terbaru = None

    alasan_rekomendasi = layanan_rek.susun_alasan_rekomendasi(siswa, rekomendasi_terbaru)

    hari_ini = timezone.localdate()
    langganan_aktif = list(
        Langganan.objects.filter(siswa=siswa, mulai__lte=hari_ini, berakhir__gte=hari_ini)
        .select_related("paket")
        .order_by("-berakhir")
    )
    id_mapel_aktif = KontenPembelajaranService().ambil_id_mapel_aktif(siswa)
    progres_per_mapel = _hitung_progres_mapel_siswa(siswa, id_mapel_aktif)
    notifikasi_list = list(siswa.notifikasi.order_by("-dibuat_pada", "-id")[:8])
    belum_diag = siswa.kode_mapel_diagnostik_belum_selesai()
    rekomendasi_lanjutan_terbuka = False
    if rekomendasi_terbaru is not None:
        mod_rek_lanjut = Modul.objects.filter(mapel=rekomendasi_terbaru.mapel, level="lanjutan").first()
        rekomendasi_lanjutan_terbuka = (not mod_rek_lanjut.apakah_terkunci(siswa)) if mod_rek_lanjut else False
    punya_evaluasi = (
        PercobaanKuis.objects.filter(siswa=siswa, kuis__jenis="latihan").exists()
        or PengumpulanTugas.objects.filter(siswa=siswa).exists()
        or AchievementSiswa.objects.filter(siswa=siswa).exists()
    )

    return render(
        request,
        "pembelajaran/dasbor_siswa.html",
        {
            "rekomendasi": rekomendasi_terbaru,
            "alasan_rekomendasi": alasan_rekomendasi,
            "rekomendasi_lanjutan_terbuka": rekomendasi_lanjutan_terbuka,
            "punya_evaluasi": punya_evaluasi,
            "langganan_list": langganan_aktif,
            "progres_per_mapel": progres_per_mapel,
            "notifikasi_list": notifikasi_list,
            "jumlah_notif_baru": siswa.notifikasi.filter(dibaca=False).count(),
            "kode_diag_berikutnya": belum_diag[0] if belum_diag else None,
        },
    )


def _hitung_progres_mapel_siswa(siswa: Pengguna, id_mapel_aktif: set[int]) -> list[dict]:
    """Menghitung persentase materi selesai dan status modul lanjutan tiap mapel aktif siswa."""
    daftar_mapel = Mapel.objects.filter(id__in=id_mapel_aktif).order_by("id")
    progres_list: list[dict] = []
    for mapel_obj in daftar_mapel:
        total_materi = Materi.objects.filter(modul__mapel=mapel_obj).count()
        selesai = ProgresMateri.objects.filter(siswa=siswa, materi__modul__mapel=mapel_obj).count()
        persen = int(round((selesai / total_materi) * 100)) if total_materi > 0 else 0
        mod_lanjut = Modul.objects.filter(mapel=mapel_obj, level="lanjutan").first()
        lanjut_terbuka = (not mod_lanjut.apakah_terkunci(siswa)) if mod_lanjut else False
        progres_list.append(
            {
                "mapel": mapel_obj,
                "selesai": selesai,
                "total": total_materi,
                "persen": persen,
                "lanjutan_terbuka": lanjut_terbuka,
            }
        )
    return progres_list


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def profil_siswa_view(request):
    """Menampilkan dan memperbarui Profil Siswa (`/siswa/profil/`), kelas, & email orang tua."""
    siswa = request.user
    profil = getattr(siswa, "profil_siswa", None)
    galat_profil = None

    if request.method == "POST" and profil is not None:
        kelas_baru = (request.POST.get("kelas") or "").strip().upper()
        email_ortu_baru = (request.POST.get("email_orang_tua") or "").strip().lower()
        pilihan_kelas = {k for k, _ in JenjangKelas.choices}
        if kelas_baru not in pilihan_kelas:
            galat_profil = "Pilih jenjang kelas SMA yang valid (X, XI, atau XII)."
        elif not email_ortu_baru:
            galat_profil = "Alamat email orang tua/wali wajib diisi."
        elif len(email_ortu_baru) > 255:
            galat_profil = "Alamat email orang tua/wali maksimal 255 karakter."
        else:
            try:
                validate_email(email_ortu_baru)
                if email_ortu_baru == (siswa.email or "").strip().lower():
                    galat_profil = "Email orang tua/wali tidak boleh sama dengan email akun siswa."
                else:
                    profil.kelas = kelas_baru
                    profil.email_orang_tua = email_ortu_baru
                    profil.save(update_fields=["kelas", "email_orang_tua"])
                    messages.success(request, "Jenjang kelas dan email orang tua/wali berhasil diperbarui.")
                    return redirect("profil_siswa")
            except ValidationError:
                galat_profil = "Format alamat email orang tua/wali tidak valid."

    kuesioner = KuesionerMinat.objects.filter(siswa=siswa).select_related("mapel_diminati").first()
    skor_diag = RekomendasiService().ambil_skor_diagnostik_semua(siswa)
    rekomendasi = siswa.rekomendasi.select_related("mapel").first()
    daftar_skor = [
        {"mapel": m, "skor": skor_diag.get(m.kode)}
        for m in Mapel.objects.all().order_by("id")
    ]
    return render(
        request,
        "akun/profil.html",
        {
            "kuesioner": kuesioner,
            "rekomendasi": rekomendasi,
            "daftar_skor": daftar_skor,
            "pilihan_kelas": JenjangKelas.choices,
            "galat_profil": galat_profil,
        },
    )


@peran_wajib("siswa")
@require_GET
def profil_redirect_view(request):
    """Mengalihkan rute lama `/akun/profil/` ke rute resmi DPPL `/siswa/profil/`."""
    return redirect("profil_siswa")


@peran_wajib("admin")
@require_http_methods(["GET", "POST"])
def kelola_guru_view(request):
    """Realisasi UC-04: Menampilkan daftar guru serta memproses tambah, ubah, dan nonaktifkan akun guru."""
    layanan = AkunService()
    guru_edit = None
    edit_id = request.GET.get("edit")
    if edit_id and edit_id.isdigit():
        guru_edit = Pengguna.objects.filter(pk=int(edit_id), peran="guru").first()

    if request.method == "POST":
        aksi = request.POST.get("aksi", "simpan")
        if aksi == "toggle_status":
            target_id = (request.POST.get("guru_id") or "").strip()
            if not target_id.isdigit():
                messages.error(request, "ID akun guru tidak valid.")
                return redirect("kelola_guru")
            guru_target = get_object_or_404(Pengguna, pk=int(target_id), peran="guru")
            status_baru = not guru_target.is_active
            layanan.ubah_status_aktif_guru(guru_target, aktif=status_baru)
            label_status = "diaktifkan" if status_baru else "dinonaktifkan"
            messages.success(request, f"Akun guru {guru_target.nama} berhasil {label_status}.")
            return redirect("kelola_guru")

        form = KelolaGuruForm(request.POST)
        if form.is_valid():
            try:
                id_guru = form.cleaned_data.get("guru_id")
                if id_guru:
                    obj_guru = get_object_or_404(Pengguna, pk=id_guru, peran="guru")
                    layanan.perbarui_guru(
                        guru=obj_guru,
                        nama=form.cleaned_data["nama"],
                        email=form.cleaned_data["email"],
                        daftar_mapel=form.cleaned_data["mapel"],
                        password_baru=form.cleaned_data.get("password") or "",
                    )
                    messages.success(request, f"Data guru {obj_guru.nama} berhasil diperbarui.")
                else:
                    baru = layanan.tambah_guru(
                        nama=form.cleaned_data["nama"],
                        email=form.cleaned_data["email"],
                        password_awal=form.cleaned_data["password"],
                        daftar_mapel=form.cleaned_data["mapel"],
                    )
                    messages.success(request, f"Akun guru baru {baru.nama} berhasil ditambahkan.")
                return redirect("kelola_guru")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))
    else:
        initial = {}
        if guru_edit is not None:
            initial = {
                "guru_id": guru_edit.id,
                "nama": guru_edit.nama,
                "email": guru_edit.email,
                "mapel": list(Mapel.objects.filter(guru_pengampu__guru=guru_edit)),
            }
        form = KelolaGuruForm(initial=initial)

    daftar_guru = Pengguna.objects.filter(peran="guru").prefetch_related("mapel_diampu__mapel").order_by("id")
    return render(
        request,
        "admin_panel/kelola_guru.html",
        {
            "daftar_guru": daftar_guru,
            "form": form,
            "guru_edit": guru_edit,
        },
    )
