"""
Modul: langganan/views.py
Deskripsi: View tipis (`<<boundary>>`) untuk Katalog Paket (UC-05), Keranjang & Buat Tagihan
           (UC-06), Pembayaran Orang Tua Bertoken & Hasil Lunas (UC-08), Riwayat Transaksi &
           Unduh Invoice PDF (UC-09), serta Kelola Paket Admin (UC-07).
Keterunutan:
- SKPL: FR-07 s.d. FR-14, UC-05 s.d. UC-09, BR-01 s.d. BR-07, BR-10, BR-13, BR-17.
- DPPL Bab 5.1, Bab 5.2, & Bab 5.3.
"""

from pathlib import Path
from django.conf import settings
from django.contrib import messages
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_GET, require_http_methods

from akun.decorators import peran_wajib
from langganan.forms import (
    CariKodePaketForm,
    KelolaPaketForm,
    KeranjangTagihanForm,
    PembayaranOrangTuaForm,
)
from langganan.models import Langganan, Paket, StatusTagihan, Tagihan
from langganan.services.invoice import InvoiceGenerator
from langganan.services.katalog_admin import ManajemenPaketService
from langganan.services.pembayaran import LinkTidakBerlaku, PembayaranService
from langganan.services.pricing import PricingService
from pembelajaran.models import Mapel


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def katalog_paket_view(request):
    """Realisasi UC-05: Menampilkan katalog paket, mencari kode paket (BR-02), & tambah ke keranjang."""
    layanan_harga = PricingService()
    form = CariKodePaketForm(request.GET if "kode_paket" in request.GET else (request.POST or None))
    paket_ditemukan = None
    pesan_galat = None

    if request.method == "POST":
        aksi = request.POST.get("aksi", "cari")
        if aksi == "tambah_keranjang":
            kode_pilih = (request.POST.get("kode_paket") or "").strip()
            try:
                paket_valid = layanan_harga.cari_paket(kode_pilih)
                request.session["keranjang_kode_paket"] = paket_valid.kode
                messages.success(request, f"Paket {paket_valid.nama} ({paket_valid.kode}) dimasukkan ke keranjang.")
                return redirect("keranjang")
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        elif form.is_valid():
            try:
                paket_ditemukan = layanan_harga.cari_paket(form.cleaned_data["kode_paket"])
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Masukkan kode paket yang valid."
    elif "kode_paket" in request.GET and form.is_valid():
        try:
            paket_ditemukan = layanan_harga.cari_paket(form.cleaned_data["kode_paket"])
        except ValidationError as exc:
            pesan_galat = "; ".join(exc.messages)

    daftar_paket = list(
        Paket.objects.filter(aktif=True)
        .prefetch_related("paket_mapel__mapel")
        .order_by("jenis", "harga_per_bulan", "kode")
    )
    hari_ini = timezone.localdate()
    kode_paket_aktif = set(
        Langganan.objects.filter(
            siswa=request.user,
            mulai__lte=hari_ini,
            berakhir__gte=hari_ini,
        ).values_list("paket__kode", flat=True)
    )
    rekomendasi_terbaru = request.user.rekomendasi.select_related("mapel").order_by("-dibuat_pada", "-id").first()
    rekomendasi_mapel_kode = rekomendasi_terbaru.mapel.kode if rekomendasi_terbaru else ""
    return render(
        request,
        "langganan/katalog.html",
        {
            "form": form,
            "daftar_paket": daftar_paket,
            "paket_ditemukan": paket_ditemukan,
            "pesan_galat": pesan_galat,
            "kode_paket_aktif": kode_paket_aktif,
            "rekomendasi_mapel_kode": rekomendasi_mapel_kode,
        },
    )


@peran_wajib("siswa")
@require_http_methods(["GET", "POST"])
def keranjang_view(request):
    """Realisasi UC-06: Menghitung durasi/diskon (BR-03..BR-05) & membuat tagihan email orang tua."""
    layanan_harga = PricingService()
    layanan_bayar = PembayaranService()

    kode_awal = (request.GET.get("paket") or request.session.get("keranjang_kode_paket") or "").strip().upper()
    durasi_awal = (request.GET.get("durasi") or request.session.get("keranjang_durasi_bulan") or "12").strip()
    if request.GET.get("paket"):
        request.session["keranjang_kode_paket"] = kode_awal
    if request.GET.get("durasi") and durasi_awal.isdigit() and 1 <= int(durasi_awal) <= 12:
        request.session["keranjang_durasi_bulan"] = durasi_awal

    rincian_pratinjau = None
    paket_terpilih = None
    tagihan_menunggu_lama = None
    tagihan_baru = None
    pesan_galat = None

    if request.method == "POST":
        aksi = request.POST.get("aksi", "buat_tagihan")
        if aksi == "kirim_ulang":
            id_lama = request.POST.get("tagihan_id", "")
            if not id_lama.isdigit():
                raise Http404("Tagihan tidak ditemukan.")
            tagihan_lama = get_object_or_404(Tagihan, pk=int(id_lama), siswa=request.user)
            try:
                layanan_bayar.kirim_ulang_email_tagihan(tagihan_lama)
                messages.success(
                    request,
                    f"Tautan pembayaran tagihan {tagihan_lama.nomor_invoice} berhasil dikirim ulang ke email orang tua.",
                )
            except LinkTidakBerlaku as exc:
                messages.error(request, str(exc))
            return redirect("riwayat_transaksi")

        form = KeranjangTagihanForm(request.POST)
        if form.is_valid():
            try:
                paket_terpilih = layanan_harga.cari_paket(form.cleaned_data["kode_paket"])
                durasi = form.cleaned_data["durasi_bulan"]
                rincian_pratinjau = layanan_harga.hitung_total(paket_terpilih, durasi)

                if aksi == "hitung":
                    request.session["keranjang_kode_paket"] = paket_terpilih.kode
                    request.session["keranjang_durasi_bulan"] = str(durasi)
                else:
                    cek_lama = layanan_bayar.cari_tagihan_menunggu(request.user, paket_terpilih)
                    if cek_lama is not None and request.POST.get("paksa_baru") != "1":
                        tagihan_menunggu_lama = cek_lama
                    else:
                        tagihan_baru = layanan_bayar.buat_tagihan(request.user, paket_terpilih, durasi)
                        request.session.pop("keranjang_kode_paket", None)
                        request.session.pop("keranjang_durasi_bulan", None)
                        messages.success(
                            request,
                            f"Tagihan {tagihan_baru.nomor_invoice} sudah dikirim ke email orang tua.",
                        )
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Periksa kembali kode paket dan durasi berlangganan (1-12 bulan)."
    else:
        form = KeranjangTagihanForm(initial={"kode_paket": kode_awal, "durasi_bulan": durasi_awal})
        if kode_awal:
            try:
                paket_terpilih = layanan_harga.cari_paket(kode_awal)
                durasi_int = int(durasi_awal) if durasi_awal.isdigit() else 12
                if 1 <= durasi_int <= 12:
                    rincian_pratinjau = layanan_harga.hitung_total(paket_terpilih, durasi_int)
            except ValidationError:
                paket_terpilih = None

    daftar_paket = list(Paket.objects.filter(aktif=True).order_by("jenis", "harga_per_bulan", "kode"))
    return render(
        request,
        "langganan/keranjang.html",
        {
            "form": form,
            "paket_terpilih": paket_terpilih,
            "rincian": rincian_pratinjau,
            "tagihan_menunggu_lama": tagihan_menunggu_lama,
            "tagihan_baru": tagihan_baru,
            "pesan_galat": pesan_galat,
            "daftar_paket": daftar_paket,
            "tampilkan_link_bayar_lokal": bool(settings.DEBUG)
            and request.META.get("REMOTE_ADDR") in settings.INTERNAL_IPS,
        },
    )


@require_http_methods(["GET", "POST"])
def cari_token_bayar_view(request):
    """Halaman bantu `/langganan/bayar/` untuk mengarahkan token dari email ke `/bayar/<token>/`."""
    token_q = (request.GET.get("token") or request.POST.get("token") or "").strip()
    if token_q and "/" not in token_q and "\\" not in token_q:
        return redirect("bayar_tagihan", token=token_q)
    return render(request, "langganan/bayar.html", {"mode_input_token": True})


@require_http_methods(["GET", "POST"])
def bayar_bertoken_view(request, token: str):
    """Realisasi UC-08: Halaman pembayaran orang tua tanpa login melalui tautan bertoken (`/bayar/<token>/`)."""
    layanan_bayar = PembayaranService()
    try:
        tagihan = layanan_bayar.ambil_tagihan_bertoken(token)
    except LinkTidakBerlaku:
        return render(
            request,
            "langganan/bayar.html",
            {"link_tidak_berlaku": True, "pesan_galat": "Link pembayaran tidak berlaku"},
            status=400,
        )

    if tagihan.status != StatusTagihan.MENUNGGU:
        return render(
            request,
            "langganan/bayar.html",
            {
                "tagihan": tagihan,
                "link_tidak_berlaku": True,
                "pesan_galat": "Link pembayaran tidak berlaku",
            },
            status=400,
        )

    form = PembayaranOrangTuaForm(request.POST or None, initial={"nominal_bayar": tagihan.total})
    pesan_galat = None

    if request.method == "POST":
        if form.is_valid():
            try:
                layanan_bayar.proses_pembayaran(
                    token=token,
                    nominal_bayar=form.cleaned_data["nominal_bayar"],
                    setuju=form.cleaned_data["setuju"],
                )
                return redirect("bayar_selesai", token=token)
            except LinkTidakBerlaku:
                return render(
                    request,
                    "langganan/bayar.html",
                    {"link_tidak_berlaku": True, "pesan_galat": "Link pembayaran tidak berlaku"},
                    status=400,
                )
            except ValidationError as exc:
                pesan_galat = "; ".join(exc.messages)
        else:
            pesan_galat = "Pembayaran belum dapat diproses. Periksa persetujuan dan nominal pembayaran."

    detail_item = tagihan.detail_utama
    daftar_mapel_paket = list(detail_item.paket.daftar_mapel()) if detail_item and detail_item.paket else []
    return render(
        request,
        "langganan/bayar.html",
        {
            "tagihan": tagihan,
            "detail_item": detail_item,
            "daftar_mapel_paket": daftar_mapel_paket,
            "form": form,
            "pesan_galat": pesan_galat,
        },
    )


def _apakah_token_lewat_batas(tagihan: Tagihan) -> bool:
    """Memeriksa apakah masa berlaku 72 jam token tagihan sudah terlewati."""
    batas = (
        timezone.make_aware(tagihan.token_berlaku_sampai)
        if timezone.is_naive(tagihan.token_berlaku_sampai)
        else tagihan.token_berlaku_sampai
    )
    return timezone.now() > batas


@require_GET
def bayar_selesai_view(request, token: str):
    """Realisasi UC-08: Menampilkan status Lunas, total, nominal bayar, kembalian, & tombol unduh invoice."""
    tagihan = get_object_or_404(Tagihan.objects.select_related("siswa"), token=token)
    if _apakah_token_lewat_batas(tagihan):
        raise Http404("Tautan pembayaran telah kedaluwarsa.")
    if tagihan.status != StatusTagihan.LUNAS:
        return redirect("bayar_tagihan", token=token)
    detail_item = tagihan.detail_utama
    langganan_aktif = None
    if detail_item and detail_item.paket:
        langganan_aktif = (
            Langganan.objects.filter(siswa=tagihan.siswa, paket=detail_item.paket)
            .order_by("-berakhir", "-id")
            .first()
        )
    return render(
        request,
        "langganan/bayar_selesai.html",
        {
            "tagihan": tagihan,
            "detail_item": detail_item,
            "langganan_aktif": langganan_aktif,
        },
    )


@require_GET
def unduh_invoice_ortu_view(request, token: str):
    """Mengizinkan orang tua mengunduh Invoice PDF dari halaman selesai pembayaran menggunakan token lunas."""
    tagihan = get_object_or_404(Tagihan, token=token, status=StatusTagihan.LUNAS)
    if _apakah_token_lewat_batas(tagihan):
        raise Http404("Tautan unduh invoice telah kedaluwarsa.")
    return _kirim_respon_pdf_invoice(tagihan)


@peran_wajib("siswa")
@require_GET
def riwayat_transaksi_view(request):
    """Realisasi UC-09: Menampilkan daftar seluruh tagihan milik siswa beserta unduhan invoice lunas."""
    Tagihan.objects.filter(
        siswa=request.user,
        status=StatusTagihan.MENUNGGU,
        token_berlaku_sampai__lt=timezone.now(),
    ).update(status=StatusTagihan.KEDALUWARSA)

    tagihan_list = list(
        Tagihan.objects.filter(siswa=request.user)
        .prefetch_related("detail__paket")
        .order_by("-dibuat_pada", "-id")
    )
    return render(
        request,
        "langganan/riwayat_transaksi.html",
        {
            "tagihan_list": tagihan_list,
            "tampilkan_link_bayar_lokal": bool(settings.DEBUG)
            and request.META.get("REMOTE_ADDR") in settings.INTERNAL_IPS,
        },
    )


@peran_wajib("siswa")
@require_GET
def unduh_invoice_siswa_view(request, nomor_invoice: str):
    """Realisasi FR-13: Mengunduh ulang berkas Invoice PDF milik siswa sendiri yang berstatus Lunas."""
    tagihan = get_object_or_404(Tagihan, nomor_invoice=nomor_invoice)
    if tagihan.siswa_id != request.user.id:
        raise PermissionDenied("Anda tidak berhak mengakses invoice milik siswa lain.")
    if tagihan.status != StatusTagihan.LUNAS:
        raise Http404("Invoice hanya tersedia untuk tagihan berstatus Lunas.")
    return _kirim_respon_pdf_invoice(tagihan)


def _kirim_respon_pdf_invoice(tagihan: Tagihan) -> FileResponse:
    """Memastikan berkas PDF invoice tersedia di disk lalu mengirimkannya sebagai unduhan aman."""
    if not tagihan.file_invoice:
        tagihan.file_invoice = InvoiceGenerator().buat_pdf(tagihan)
        tagihan.save(update_fields=["file_invoice"])
    jalur_pdf = Path(settings.MEDIA_ROOT) / tagihan.file_invoice
    if not jalur_pdf.exists():
        tagihan.file_invoice = InvoiceGenerator().buat_pdf(tagihan)
        tagihan.save(update_fields=["file_invoice"])
        jalur_pdf = Path(settings.MEDIA_ROOT) / tagihan.file_invoice

    return FileResponse(
        open(jalur_pdf, "rb"),
        as_attachment=True,
        filename=f"{tagihan.nomor_invoice}.pdf",
        content_type="application/pdf",
    )


@peran_wajib("admin")
@require_http_methods(["GET", "POST"])
def kelola_paket_view(request):
    """Realisasi UC-07: Panel Admin (`/admin-panel/paket/`) untuk menambah, mengubah, & nonaktifkan paket."""
    layanan = ManajemenPaketService()
    paket_edit = None
    edit_id = request.GET.get("edit")
    if edit_id and edit_id.isdigit():
        paket_edit = Paket.objects.filter(pk=int(edit_id)).first()

    if request.method == "POST":
        aksi = request.POST.get("aksi", "simpan")
        if aksi == "toggle_status":
            pkt_id = request.POST.get("paket_id", "")
            if not pkt_id.isdigit():
                raise Http404("Paket tidak ditemukan.")
            target = get_object_or_404(Paket, pk=int(pkt_id))
            status_baru = not target.aktif
            layanan.ubah_status_aktif(target, aktif=status_baru)
            label = "diaktifkan" if status_baru else "dinonaktifkan"
            messages.success(request, f"Paket {target.kode} berhasil {label}.")
            return redirect("kelola_paket")

        form = KelolaPaketForm(request.POST)
        if form.is_valid():
            try:
                id_pkt = form.cleaned_data.get("paket_id")
                obj_lama = get_object_or_404(Paket, pk=id_pkt) if id_pkt else None
                disimpan = layanan.simpan_paket(
                    kode=form.cleaned_data["kode"],
                    nama=form.cleaned_data["nama"],
                    jenis=form.cleaned_data["jenis"],
                    harga_per_bulan=form.cleaned_data["harga_per_bulan"],
                    daftar_mapel=form.cleaned_data["mapel"],
                    paket_lama=obj_lama,
                )
                messages.success(request, f"Data paket {disimpan.kode} ({disimpan.nama}) berhasil disimpan.")
                return redirect("kelola_paket")
            except ValidationError as exc:
                messages.error(request, "; ".join(exc.messages))
    else:
        initial = {}
        if paket_edit is not None:
            initial = {
                "paket_id": paket_edit.id,
                "kode": paket_edit.kode,
                "nama": paket_edit.nama,
                "jenis": paket_edit.jenis,
                "harga_per_bulan": paket_edit.harga_per_bulan,
                "mapel": list(paket_edit.daftar_mapel()),
            }
        form = KelolaPaketForm(initial=initial)

    daftar_paket = list(
        Paket.objects.all()
        .prefetch_related("paket_mapel__mapel")
        .order_by("jenis", "kode")
    )
    return render(
        request,
        "admin_panel/kelola_paket.html",
        {
            "daftar_paket": daftar_paket,
            "form": form,
            "paket_edit": paket_edit,
            "daftar_mapel": Mapel.objects.all().order_by("id"),
        },
    )
