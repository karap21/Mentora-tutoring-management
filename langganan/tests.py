"""
Modul: langganan/tests.py
Deskripsi: Pengujian unit, BVA, dan integrasi modul Transaksi POS & Langganan:
           PricingService (BR-01..BR-05), PembayaranService & Token 72 Jam (BR-06, BR-07,
           BR-10, BR-13, BR-17, NFR-04), InvoiceGenerator PDF (FR-11, FR-13), serta
           Kelola Paket Admin (UC-07).
Keterunutan: SKPL FR-07 s.d. FR-14, UC-05 s.d. UC-09, BR-01 s.d. BR-07, BR-10, BR-13, BR-17.
"""

from datetime import timedelta
from pathlib import Path
from django.conf import settings
from django.core import mail
from django.core.exceptions import ValidationError
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from akun.models import Pengguna, ProfilSiswa
from langganan.models import Langganan, Paket, PaketMapel, StatusTagihan
from langganan.services.katalog_admin import ManajemenPaketService
from langganan.services.pembayaran import LinkTidakBerlaku, PembayaranService
from langganan.services.pricing import PricingService
from pembelajaran.models import Mapel


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class TransaksiDanLanggananTest(TestCase):
    """Pengujian menyeluruh aturan bisnis transaksi POS dan siklus hidup tagihan."""

    def setUp(self):
        self.client = Client()
        self.mtk = Mapel.objects.create(kode="MTK", nama="Matematika")
        self.fis = Mapel.objects.create(kode="FIS", nama="Fisika")
        self.kim = Mapel.objects.create(kode="KIM", nama="Kimia")
        self.bio = Mapel.objects.create(kode="BIO", nama="Biologi")

        self.paket_mtk = Paket.objects.create(
            kode="MAP-MTK", nama="Matematika", jenis="mapel", harga_per_bulan=50000, aktif=True
        )
        PaketMapel.objects.create(paket=self.paket_mtk, mapel=self.mtk)

        self.paket_sains = Paket.objects.create(
            kode="BDL-SAINS", nama="Bundel Sains", jenis="bundel", harga_per_bulan=150000, aktif=True
        )
        for m in (self.mtk, self.fis, self.kim, self.bio):
            PaketMapel.objects.create(paket=self.paket_sains, mapel=m)

        self.paket_nonaktif = Paket.objects.create(
            kode="MAP-LAMA", nama="Paket Lama", jenis="mapel", harga_per_bulan=50000, aktif=False
        )

        self.siswa = Pengguna.objects.create_user("andi@mentora.id", "Andi Siswa", "Mentora123!", peran="siswa")
        ProfilSiswa.objects.create(
            pengguna=self.siswa,
            kelas="XII",
            email_orang_tua="ortu.andi@gmail.com",
            persetujuan_siswa_pada=timezone.now(),
        )
        self.siswa_lain = Pengguna.objects.create_user("budi@mentora.id", "Budi Siswa", "Mentora123!", peran="siswa")
        self.admin = Pengguna.objects.create_superuser("admin@mentora.id", "Admin", "Mentora123!")

    def test_pricing_service_bva_durasi_dan_diskon_contoh_skpl(self):
        """BR-02 s.d. BR-05: Contoh hitung resmi SKPL BDL-SAINS 11 bln vs 12 bln & BVA durasi."""
        pricing = PricingService()
        ditemukan = pricing.cari_paket("  bdl-sains ")
        self.assertEqual(ditemukan.kode, "BDL-SAINS")

        with self.assertRaisesMessage(ValidationError, "Kode paket tidak ditemukan"):
            pricing.cari_paket("TIDAK-ADA")
        with self.assertRaisesMessage(ValidationError, "Kode paket tidak ditemukan"):
            pricing.cari_paket("MAP-LAMA")

        for durasi_invalid in (0, -1, 13, True, "12"):
            with self.assertRaises(ValidationError):
                pricing.hitung_total(self.paket_sains, durasi_invalid)  # type: ignore[arg-type]

        hasil_11 = pricing.hitung_total(self.paket_sains, 11)
        self.assertEqual(hasil_11["subtotal"], 1650000)
        self.assertEqual(hasil_11["diskon_nominal"], 0)
        self.assertEqual(hasil_11["total"], 1650000)

        hasil_12 = pricing.hitung_total(self.paket_sains, 12)
        self.assertEqual(hasil_12["subtotal"], 1800000)
        self.assertEqual(hasil_12["diskon_persen"], 20)
        self.assertEqual(hasil_12["diskon_nominal"], 360000)
        self.assertEqual(hasil_12["total"], 1440000)

    def test_alur_lengkap_tagihan_bayar_ortu_invoice_pdf_dan_perpanjangan(self):
        """UC-06, UC-08, BR-06, BR-07, BR-10, BR-13, BR-17, NFR-04: Alur penuh tagihan -> bayar -> PDF -> perpanjang."""
        layanan = PembayaranService()
        tagihan = layanan.buat_tagihan(self.siswa, self.paket_sains, 12)

        self.assertRegex(tagihan.nomor_invoice, r"^INV-\d{8}-0001$")
        self.assertGreaterEqual(len(tagihan.token), 32)
        self.assertEqual(len(mail.outbox), 1)

        with self.assertRaises(ValidationError):
            layanan.proses_pembayaran(tagihan.token, 1500000, setuju=False)
        with self.assertRaises(ValidationError):
            layanan.proses_pembayaran(tagihan.token, 1439999, setuju=True)

        lunas = layanan.proses_pembayaran(tagihan.token, 1500000, setuju=True)
        self.assertEqual(lunas.status, StatusTagihan.LUNAS)
        self.assertEqual(lunas.kembalian, 60000)
        self.assertIsNotNone(lunas.persetujuan_ortu_pada)
        self.assertTrue((Path(settings.MEDIA_ROOT) / lunas.file_invoice).exists())

        # Token sekali pakai (NFR-04 & BR-07)
        with self.assertRaises(LinkTidakBerlaku):
            layanan.proses_pembayaran(tagihan.token, 1500000, setuju=True)

        langganan_1 = Langganan.objects.get(siswa=self.siswa, paket=self.paket_sains)
        akhir_pertama = langganan_1.berakhir

        # Perpanjangan paket yang sama saat masih aktif (BR-13)
        tagihan_2 = layanan.buat_tagihan(self.siswa, self.paket_sains, 1)
        self.assertRegex(tagihan_2.nomor_invoice, r"^INV-\d{8}-0002$")
        layanan.proses_pembayaran(tagihan_2.token, 150000, setuju=True)
        langganan_terbaru = Langganan.objects.filter(siswa=self.siswa, paket=self.paket_sains).order_by("-berakhir").first()
        self.assertEqual(langganan_terbaru.mulai, akhir_pertama + timedelta(days=1))

    def test_token_kedaluwarsa_setelah_72_jam_dan_proteksi_unduh_invoice(self):
        """BR-07 & FR-13: Token > 72 jam otomatis berstatus Kedaluwarsa; siswa lain ditolak 403 saat unduh invoice."""
        layanan = PembayaranService()
        tagihan_exp = layanan.buat_tagihan(self.siswa, self.paket_mtk, 1)
        tagihan_exp.token_berlaku_sampai = timezone.now() - timedelta(minutes=1)
        tagihan_exp.save(update_fields=["token_berlaku_sampai"])

        resp_exp = self.client.get(reverse("bayar_tagihan", args=[tagihan_exp.token]))
        self.assertEqual(resp_exp.status_code, 400)
        self.assertContains(resp_exp, "Link pembayaran tidak berlaku", status_code=400)
        tagihan_exp.refresh_from_db()
        self.assertEqual(tagihan_exp.status, StatusTagihan.KEDALUWARSA)

        tagihan_ok = layanan.buat_tagihan(self.siswa, self.paket_mtk, 2)
        layanan.proses_pembayaran(tagihan_ok.token, 100000, setuju=True)

        self.client.login(username="budi@mentora.id", password="Mentora123!")
        resp_idor = self.client.get(reverse("unduh_invoice", args=[tagihan_ok.nomor_invoice]))
        self.assertEqual(resp_idor.status_code, 403)

        self.client.login(username="andi@mentora.id", password="Mentora123!")
        resp_pdf = self.client.get(reverse("unduh_invoice", args=[tagihan_ok.nomor_invoice]))
        self.assertEqual(resp_pdf.status_code, 200)
        self.assertEqual(resp_pdf["Content-Type"], "application/pdf")

    def test_manajemen_paket_admin_validasi_jenis_mapel_dan_bundel(self):
        """UC-07: Paket jenis mapel menolak >1 mapel; bundel menolak <2 mapel."""
        svc = ManajemenPaketService()
        with self.assertRaises(ValidationError):
            svc.simpan_paket("MAP-SALAH", "Salah", "mapel", 50000, [self.mtk, self.fis])
        with self.assertRaises(ValidationError):
            svc.simpan_paket("BDL-SALAH", "Salah Bundel", "bundel", 80000, [self.mtk])

        pkt_valid = svc.simpan_paket("BDL-DUA", "Bundel Dua", "bundel", 90000, [self.mtk, self.fis])
        self.assertEqual(pkt_valid.daftar_mapel().count(), 2)

    @override_settings(DEBUG=True)
    def test_riwayat_sinkron_kedaluwarsa_dan_link_bayar_lokal_debug(self):
        """BR-07 & UX Lokal: Riwayat otomatis menandai tagihan >72 jam kedaluwarsa & menampilkan Link Bayar saat DEBUG=True."""
        layanan = PembayaranService()
        tgh_exp = layanan.buat_tagihan(self.siswa, self.paket_mtk, 1)
        tgh_exp.token_berlaku_sampai = timezone.now() - timedelta(hours=1)
        tgh_exp.save(update_fields=["token_berlaku_sampai"])

        tgh_aktif = layanan.buat_tagihan(self.siswa, self.paket_sains, 12)

        self.client.login(username="andi@mentora.id", password="Mentora123!")
        resp_riwayat = self.client.get(reverse("riwayat_transaksi"))
        self.assertEqual(resp_riwayat.status_code, 200)
        tgh_exp.refresh_from_db()
        self.assertEqual(tgh_exp.status, StatusTagihan.KEDALUWARSA)
        self.assertContains(resp_riwayat, f"/bayar/{tgh_aktif.token}/")

    def test_bayar_selesai_dan_unduh_ortu_ditolak_jika_token_kedaluwarsa(self):
        """Keamanan: Token lunas yang melewati batas 72 jam tidak dapat diakses lagi lewat rute publik."""
        layanan = PembayaranService()
        tagihan = layanan.buat_tagihan(self.siswa, self.paket_mtk, 1)
        layanan.proses_pembayaran(tagihan.token, tagihan.total, True)
        tagihan.token_berlaku_sampai = timezone.now() - timedelta(minutes=5)
        tagihan.save(update_fields=["token_berlaku_sampai"])

        resp_selesai = self.client.get(reverse("bayar_selesai", args=[tagihan.token]))
        resp_invoice = self.client.get(reverse("unduh_invoice_ortu", args=[tagihan.token]))
        self.assertEqual(resp_selesai.status_code, 404)
        self.assertEqual(resp_invoice.status_code, 404)

    def test_proses_pembayaran_ditolak_jika_paket_dinonaktifkan(self):
        """Keamanan: Tagihan tidak dapat dibayar jika paketnya sudah dinonaktifkan oleh Admin."""
        layanan = PembayaranService()
        tagihan = layanan.buat_tagihan(self.siswa, self.paket_mtk, 1)
        self.paket_mtk.aktif = False
        self.paket_mtk.save(update_fields=["aktif"])

        with self.assertRaises(ValidationError):
            layanan.proses_pembayaran(tagihan.token, tagihan.total, True)
        tagihan.refresh_from_db()
        self.assertEqual(tagihan.status, StatusTagihan.MENUNGGU)
