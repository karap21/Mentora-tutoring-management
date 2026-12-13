"""
Modul: langganan/services/pembayaran.py
Deskripsi: Kelas layanan (`<<control>>`) untuk pembuatan tagihan, token sekali pakai 72 jam,
           verifikasi pembayaran orang tua, pembuatan invoice PDF, perpanjangan/aktivasi
           langganan (BR-13), pembukaan modul adaptif (BR-08), dan pengiriman email SMTP.
Keterunutan:
- SKPL: FR-09 s.d. FR-12, UC-06, UC-08, BR-06, BR-07, BR-10, BR-13, BR-17, NFR-04, NFR-06.
- DPPL Bab 4.1 & Bab 4.2 (`PembayaranService`, Sequence Diagram UC-08).
"""

from datetime import timedelta
from pathlib import Path
import logging
import secrets
from typing import Optional
from dateutil.relativedelta import relativedelta
from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.mail import EmailMessage
from django.db import transaction
from django.utils import timezone

from akun.models import Pengguna
from langganan.models import Langganan, Paket, StatusTagihan, Tagihan, TagihanDetail
from langganan.services.invoice import InvoiceGenerator
from langganan.services.pricing import PricingService
from pembelajaran.services.adaptive import AdaptivePathService

logger = logging.getLogger(__name__)


class LinkTidakBerlaku(Exception):
    """Pengecualian khusus saat token link pembayaran tidak ditemukan, sudah lunas, atau kedaluwarsa (BR-07)."""


class PembayaranService:
    """Layanan pembuatan tagihan, verifikasi pembayaran orang tua, dan aktivasi langganan."""

    def __init__(self) -> None:
        """Menginisialisasi masa berlaku token pembayaran dari pengaturan aplikasi."""
        self.__masa_berlaku_jam: int = int(getattr(settings, "MASA_BERLAKU_TOKEN_JAM", 72))
        self.__pricing = PricingService()
        self.__invoice = InvoiceGenerator()

    def cari_tagihan_menunggu(self, siswa: Pengguna, paket: Paket) -> Optional[Tagihan]:
        """+ Public: Memeriksa apakah siswa masih punya tagihan menunggu yang aktif untuk paket yang sama (UC-06)."""
        sekarang = timezone.now()
        kandidat = (
            Tagihan.objects.filter(
                siswa=siswa,
                status=StatusTagihan.MENUNGGU,
                detail__paket=paket,
            )
            .order_by("-dibuat_pada")
            .first()
        )
        if kandidat is None:
            return None
        batas = (
            timezone.make_aware(kandidat.token_berlaku_sampai)
            if timezone.is_naive(kandidat.token_berlaku_sampai)
            else kandidat.token_berlaku_sampai
        )
        if sekarang > batas:
            kandidat.status = StatusTagihan.KEDALUWARSA
            kandidat.save(update_fields=["status"])
            return None
        return kandidat

    @transaction.atomic
    def buat_tagihan(self, siswa: Pengguna, paket_atau_keranjang, durasi: Optional[int] = None) -> Tagihan:
        """+ Public: Menyimpan Tagihan & TagihanDetail beserta token acak 72 jam lalu mengirim email ke orang tua."""
        keranjang = self.__normalisasi_keranjang(paket_atau_keranjang, durasi)
        ringkasan = self.__pricing.hitung_tagihan(keranjang)
        sekarang = timezone.now()

        tagihan = Tagihan.objects.create(
            nomor_invoice=self.__buat_nomor_invoice(),
            siswa=siswa,
            subtotal=ringkasan["subtotal"],
            diskon_nominal=ringkasan["diskon_nominal"],
            total=ringkasan["total"],
            status=StatusTagihan.MENUNGGU,
            token=secrets.token_urlsafe(32),
            token_berlaku_sampai=sekarang + timedelta(hours=self.__masa_berlaku_jam),
            dibuat_pada=sekarang,
        )
        for item in ringkasan["items"]:
            TagihanDetail.objects.create(
                tagihan=tagihan,
                paket=item["paket"],
                durasi_bulan=item["durasi_bulan"],
                harga_per_bulan=item["paket"].harga_per_bulan,
                subtotal=item["subtotal"],
                diskon_persen=item["diskon_persen"],
                diskon_nominal=item["diskon_nominal"],
                total=item["total"],
            )

        self.__kirim_email_tagihan(tagihan)
        return tagihan

    def kirim_ulang_email_tagihan(self, tagihan: Tagihan) -> bool:
        """+ Public: Mengirim ulang tautan pembayaran tagihan aktif ke email orang tua (Alur Alternatif UC-06)."""
        if not tagihan.apakah_token_valid():
            raise LinkTidakBerlaku("Link pembayaran tidak berlaku")
        if tagihan.detail.filter(paket__aktif=False).exists():
            raise LinkTidakBerlaku("Paket pada tagihan ini sudah tidak aktif.")
        return self.__kirim_email_tagihan(tagihan)

    def ambil_tagihan_bertoken(self, token: str) -> Tagihan:
        """+ Public: Mengambil tagihan dari token dan memperbarui status bila melewati 72 jam (BR-07)."""
        token_bersih = (token or "").strip()
        tagihan = Tagihan.objects.filter(token=token_bersih).select_related("siswa").first()
        if tagihan is None:
            raise LinkTidakBerlaku("Link pembayaran tidak berlaku")
        batas = (
            timezone.make_aware(tagihan.token_berlaku_sampai)
            if timezone.is_naive(tagihan.token_berlaku_sampai)
            else tagihan.token_berlaku_sampai
        )
        if tagihan.status == StatusTagihan.MENUNGGU and timezone.now() > batas:
            tagihan.status = StatusTagihan.KEDALUWARSA
            tagihan.save(update_fields=["status"])
        return tagihan

    def proses_pembayaran(self, token: str, nominal_bayar: int, setuju: bool) -> Tagihan:
        """+ Public: Memvalidasi persetujuan & nominal orang tua, melunasi tagihan, cetak PDF, & aktifkan langganan."""
        token_bersih = (token or "").strip()
        with transaction.atomic():
            tagihan = (
                Tagihan.objects.select_for_update()
                .select_related("siswa")
                .filter(token=token_bersih)
                .first()
            )
            if tagihan is None:
                raise LinkTidakBerlaku("Link pembayaran tidak berlaku")
            batas = (
                timezone.make_aware(tagihan.token_berlaku_sampai)
                if timezone.is_naive(tagihan.token_berlaku_sampai)
                else tagihan.token_berlaku_sampai
            )
            if tagihan.status == StatusTagihan.MENUNGGU and timezone.now() > batas:
                tagihan.status = StatusTagihan.KEDALUWARSA
                tagihan.save(update_fields=["status"])
            if tagihan.status != StatusTagihan.MENUNGGU:
                raise LinkTidakBerlaku("Link pembayaran tidak berlaku")
            if not setuju:
                raise ValidationError("Persetujuan Syarat dan Ketentuan serta Kebijakan Privasi wajib dicentang.")
            if isinstance(nominal_bayar, bool) or not isinstance(nominal_bayar, int):
                raise ValidationError("Nominal pembayaran harus berupa bilangan bulat.")
            if nominal_bayar < tagihan.total:
                kekurangan = tagihan.total - nominal_bayar
                teks_kurang = f"{kekurangan:,}".replace(",", ".")
                raise ValidationError(f"Nominal kurang Rp{teks_kurang} dari total tagihan.")
            if tagihan.detail.filter(paket__aktif=False).exists():
                raise ValidationError("Paket pada tagihan ini sudah tidak aktif sehingga pembayaran tidak dapat diproses.")

            waktu_lunas = timezone.now()
            tagihan.nominal_bayar = nominal_bayar
            tagihan.kembalian = nominal_bayar - tagihan.total
            tagihan.status = StatusTagihan.LUNAS
            tagihan.persetujuan_ortu_pada = waktu_lunas
            tagihan.dibayar_pada = waktu_lunas
            tagihan.save()
            self._aktifkan_langganan(tagihan)

        tagihan.file_invoice = self.__invoice.buat_pdf(tagihan)
        tagihan.save(update_fields=["file_invoice"])
        self.__kirim_email_invoice(tagihan)
        return tagihan

    def _aktifkan_langganan(self, tagihan: Tagihan) -> None:
        """# Protected: Membuat baris Langganan aktif (memperpanjang bila aktif sesuai BR-13) & cek unlock BR-08."""
        hari_ini = timezone.localdate()
        layanan_adaptif = AdaptivePathService()

        for detail in tagihan.detail.select_related("paket").all():
            lama = (
                Langganan.objects.filter(
                    siswa=tagihan.siswa,
                    paket=detail.paket,
                    berakhir__gte=hari_ini,
                )
                .order_by("-berakhir")
                .first()
            )
            mulai = (lama.berakhir + timedelta(days=1)) if lama else hari_ini
            berakhir = mulai + relativedelta(months=int(detail.durasi_bulan)) - timedelta(days=1)
            Langganan.objects.create(
                siswa=tagihan.siswa,
                paket=detail.paket,
                tagihan_detail=detail,
                mulai=mulai,
                berakhir=berakhir,
            )
            for mapel_obj in detail.paket.daftar_mapel():
                layanan_adaptif.cek_unlock(tagihan.siswa, mapel_obj)

    def __normalisasi_keranjang(self, paket_atau_keranjang, durasi: Optional[int]) -> list[tuple[Paket, int]]:
        """- Private: Mendukung pemanggilan `(siswa, paket, durasi)` maupun `(siswa, [(paket, durasi)])`."""
        if isinstance(paket_atau_keranjang, Paket):
            if durasi is None:
                raise ValidationError("Durasi berlangganan wajib diisi.")
            return [(paket_atau_keranjang, durasi)]
        if isinstance(paket_atau_keranjang, list):
            return paket_atau_keranjang
        raise ValidationError("Format paket pemesanan tidak valid.")

    def __buat_nomor_invoice(self) -> str:
        """- Private: Menghasilkan nomor invoice berformat `INV-YYYYMMDD-NNNN` dengan urutan harian (BR-17)."""
        tanggal_str = timezone.localdate().strftime("%Y%m%d")
        awalan = f"INV-{tanggal_str}-"
        terakhir = (
            Tagihan.objects.filter(nomor_invoice__startswith=awalan)
            .order_by("-nomor_invoice")
            .values_list("nomor_invoice", flat=True)
            .first()
        )
        urutan = (int(terakhir.split("-")[-1]) + 1) if terakhir else 1
        return f"{awalan}{urutan:04d}"

    def __kirim_email_tagihan(self, tagihan: Tagihan) -> bool:
        """- Private: Mengirim link pembayaran bertoken ke email orang tua lewat SMTP/Mailpit."""
        profil = getattr(tagihan.siswa, "profil_siswa", None)
        tujuan = profil.email_orang_tua if profil else tagihan.siswa.email
        base_url = getattr(settings, "SITE_BASE_URL", "http://127.0.0.1:8000").rstrip("/")
        tautan = f"{base_url}/bayar/{tagihan.token}/"
        total_rp = f"Rp{tagihan.total:,}".replace(",", ".")

        batas = (
            timezone.make_aware(tagihan.token_berlaku_sampai)
            if timezone.is_naive(tagihan.token_berlaku_sampai)
            else tagihan.token_berlaku_sampai
        )
        isi = (
            f"Yth. Orang Tua / Wali dari {tagihan.siswa.nama},\n\n"
            f"Tagihan paket belajar Mentora-LMS dengan nomor {tagihan.nomor_invoice} telah dibuat.\n"
            f"Total Tagihan : {total_rp}\n"
            f"Batas Waktu   : {timezone.localtime(batas).strftime('%d-%m-%Y %H:%M WIB')} (72 jam)\n\n"
            f"Silakan buka tautan resmi sekali pakai berikut untuk menyetujui ketentuan dan melakukan pembayaran:\n"
            f"{tautan}\n\n"
            "Salam hangat,\nTim Mentora-LMS"
        )
        try:
            pesan = EmailMessage(
                subject=f"[Mentora-LMS] Tagihan Pembayaran {tagihan.nomor_invoice}",
                body=isi,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[tujuan],
            )
            pesan.send(fail_silently=False)
            return True
        except Exception:
            logger.warning("Pengiriman SMTP tagihan %s tertunda (Mailpit mungkin belum berjalan).", tagihan.nomor_invoice)
            return False

    def __kirim_email_invoice(self, tagihan: Tagihan) -> bool:
        """- Private: Mengirim bukti lunas beserta lampiran file invoice PDF ke email orang tua (FR-11)."""
        profil = getattr(tagihan.siswa, "profil_siswa", None)
        tujuan = profil.email_orang_tua if profil else tagihan.siswa.email
        kembalian_rp = f"Rp{(tagihan.kembalian or 0):,}".replace(",", ".")

        isi = (
            f"Yth. Orang Tua / Wali dari {tagihan.siswa.nama},\n\n"
            f"Terima kasih! Pembayaran tagihan {tagihan.nomor_invoice} telah LUNAS.\n"
            f"Kembalian : {kembalian_rp}\n"
            "Terlampir salinan resmi Invoice PDF. Paket belajar anak Anda kini sudah aktif.\n\n"
            "Salam hangat,\nTim Mentora-LMS"
        )
        try:
            pesan = EmailMessage(
                subject=f"[Mentora-LMS] Invoice Lunas {tagihan.nomor_invoice}",
                body=isi,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[tujuan],
            )
            if tagihan.file_invoice:
                jalur_pdf = Path(settings.MEDIA_ROOT) / tagihan.file_invoice
                if jalur_pdf.exists():
                    pesan.attach_file(str(jalur_pdf), mimetype="application/pdf")
            pesan.send(fail_silently=False)
            return True
        except Exception:
            logger.warning("Pengiriman SMTP invoice %s tertunda (Mailpit mungkin belum berjalan).", tagihan.nomor_invoice)
            return False
