"""
Modul: langganan/services/invoice.py
Deskripsi: Kelas layanan (`<<control>>`) pembuat dokumen Invoice PDF resmi untuk
           tagihan lunas menggunakan pustaka ReportLab.
Keterunutan:
- SKPL: FR-11, FR-13, UC-08, UC-09.
- DPPL Bab 2.4 & Bab 4.1 (`InvoiceGenerator`).
"""

from pathlib import Path
from django.conf import settings
from django.utils import timezone
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas
from langganan.models import Tagihan


class InvoiceGenerator:
    """Layanan pembuat dokumen Invoice PDF menggunakan ReportLab (FR-11)."""

    def __init__(self) -> None:
        """Menginisialisasi subdirektori penyimpanan invoice di dalam `MEDIA_ROOT`."""
        self.__direktori_output: str = "invoice"

    def buat_pdf(self, tagihan: Tagihan) -> str:
        """+ Public: Menghasilkan file PDF untuk tagihan lunas dan mengembalikan path relatifnya."""
        nama_aman = "".join(ch for ch in tagihan.nomor_invoice if ch.isalnum() or ch in ("-", "_"))
        rel_path = f"{self.__direktori_output}/{nama_aman}.pdf"
        full_path = Path(settings.MEDIA_ROOT) / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        kanvas = canvas.Canvas(str(full_path), pagesize=A4)
        self.__render_header(kanvas, tagihan)
        posisi_akhir_y = self.__render_tabel_item(kanvas, tagihan)
        self.__render_ringkasan_bayar(kanvas, tagihan, posisi_akhir_y)
        kanvas.showPage()
        kanvas.save()
        return rel_path

    def __render_header(self, kanvas: canvas.Canvas, tagihan: Tagihan) -> None:
        """- Private: Menggambar kop resmi Mentora-LMS dan identitas siswa/orang tua."""
        kanvas.setFillColor(colors.HexColor("#112A7A"))
        kanvas.rect(40, 765, 515, 48, fill=1, stroke=0)
        kanvas.setFillColor(colors.white)
        kanvas.setFont("Helvetica-Bold", 16)
        kanvas.drawString(56, 790, "MENTORA-LMS | INVOICE PEMBAYARAN RESMI")
        kanvas.setFont("Helvetica", 9)
        kanvas.drawString(56, 775, "Platform Belajar Mandiri Siswa SMA Kurikulum Merdeka")

        kanvas.setFillColor(colors.HexColor("#0E142B"))
        kanvas.setFont("Helvetica-Bold", 11)
        kanvas.drawString(42, 738, f"Nomor Invoice : {tagihan.nomor_invoice}")
        kanvas.drawRightString(552, 738, f"Status : {tagihan.status.upper()}")

        waktu_bayar = tagihan.dibayar_pada or timezone.now()
        profil = getattr(tagihan.siswa, "profil_siswa", None)
        email_ortu = profil.email_orang_tua if profil else "-"
        kelas_str = f"Kelas {profil.kelas} SMA" if profil else "SMA"

        kanvas.setFont("Helvetica", 10)
        kanvas.drawString(42, 718, f"Nama Siswa    : {tagihan.siswa.nama} ({kelas_str})")
        kanvas.drawString(42, 702, f"Email Siswa   : {tagihan.siswa.email}")
        kanvas.drawString(42, 686, f"Email Orang Tua: {email_ortu}")
        kanvas.drawString(42, 670, f"Tanggal Lunas : {timezone.localtime(waktu_bayar).strftime('%d-%m-%Y %H:%M WIB')}")
        kanvas.setStrokeColor(colors.HexColor("#C3CCE0"))
        kanvas.line(42, 656, 552, 656)

    def __render_tabel_item(self, kanvas: canvas.Canvas, tagihan: Tagihan) -> int:
        """- Private: Menggambar rincian tabel paket pada kanvas PDF."""
        y = 632
        kanvas.setFillColor(colors.HexColor("#EEF3FF"))
        kanvas.rect(42, y - 6, 510, 22, fill=1, stroke=0)
        kanvas.setFillColor(colors.HexColor("#0E142B"))
        kanvas.setFont("Helvetica-Bold", 9.5)
        kanvas.drawString(50, y, "Kode & Nama Paket")
        kanvas.drawString(265, y, "Durasi")
        kanvas.drawRightString(385, y, "Harga/Bulan")
        kanvas.drawRightString(465, y, "Diskon")
        kanvas.drawRightString(545, y, "Subtotal Akhir")

        y -= 24
        kanvas.setFont("Helvetica", 9.5)
        for item in tagihan.detail.select_related("paket").all():
            kanvas.drawString(50, y, f"{item.paket.kode} - {item.paket.nama}"[:36])
            kanvas.drawString(265, y, f"{item.durasi_bulan} bulan")
            kanvas.drawRightString(385, y, self.__format_rupiah(item.harga_per_bulan))
            kanvas.drawRightString(465, y, f"{item.diskon_persen}%")
            kanvas.drawRightString(545, y, self.__format_rupiah(item.total))
            y -= 20

        kanvas.line(42, y + 6, 552, y + 6)
        return y - 14

    def __render_ringkasan_bayar(self, kanvas: canvas.Canvas, tagihan: Tagihan, y_awal: int) -> None:
        """- Private: Menggambar ringkasan subtotal, diskon, total, nominal bayar, dan kembalian."""
        y = y_awal
        baris_ringkasan = [
            ("Subtotal Sebelum Diskon", self.__format_rupiah(tagihan.subtotal)),
            ("Potongan Diskon (20% Durasi 12 Bulan)", f"- {self.__format_rupiah(tagihan.diskon_nominal)}"),
            ("Total Tagihan", self.__format_rupiah(tagihan.total)),
            ("Nominal Dibayarkan Orang Tua", self.__format_rupiah(tagihan.nominal_bayar or tagihan.total)),
            ("Kembalian", self.__format_rupiah(tagihan.kembalian or 0)),
        ]
        for label, nilai in baris_ringkasan:
            adalah_total = label in ("Total Tagihan", "Kembalian")
            kanvas.setFont("Helvetica-Bold" if adalah_total else "Helvetica", 10)
            kanvas.drawString(270, y, label)
            kanvas.drawRightString(545, y, nilai)
            y -= 18

        kanvas.setFont("Helvetica-Oblique", 8.5)
        kanvas.setFillColor(colors.HexColor("#4A5578"))
        kanvas.drawString(42, y - 24, "Dokumen ini diterbitkan otomatis secara sah oleh Mentora-LMS setelah persetujuan ToS orang tua/wali.")

    @staticmethod
    def __format_rupiah(nominal: int) -> str:
        """- Private: Memformat bilangan bulat menjadi representasi mata uang Rupiah."""
        angka = f"{int(nominal):,}".replace(",", ".")
        return f"Rp{angka}"
