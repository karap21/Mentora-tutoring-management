"""
Modul: notifikasi/tests.py
Deskripsi: Pengujian unit dan integrasi untuk `LaporanProgresService`, perintah terjadwal
           `kirim_laporan_progres` (BR-12, FR-28, UC-18), serta pembacaan notifikasi in-app (FR-29).
Keterunutan: SKPL FR-28, FR-29, UC-18, BR-12.
"""

from datetime import timedelta
from django.core import mail
from django.core.management import call_command
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone

from akun.models import Pengguna, ProfilSiswa
from langganan.models import Langganan, Paket, Tagihan, TagihanDetail
from notifikasi.models import LogEmailProgres, Notifikasi
from notifikasi.services.laporan import LaporanProgresService


@override_settings(EMAIL_BACKEND="django.core.mail.backends.locmem.EmailBackend")
class NotifikasiDanLaporanProgresTest(TestCase):
    """Pengujian pengiriman laporan progres dua mingguan dan notifikasi in-app."""

    def setUp(self):
        self.client = Client()
        self.siswa_aktif = Pengguna.objects.create_user(
            "aktif@mentora.id", "Siswa Aktif", "Mentora123!", peran="siswa"
        )
        ProfilSiswa.objects.create(
            pengguna=self.siswa_aktif,
            kelas="X",
            email_orang_tua="ortu.aktif@gmail.com",
            persetujuan_siswa_pada=timezone.now(),
        )
        self.siswa_habis = Pengguna.objects.create_user(
            "habis@mentora.id", "Siswa Habis", "Mentora123!", peran="siswa"
        )
        ProfilSiswa.objects.create(
            pengguna=self.siswa_habis,
            kelas="XI",
            email_orang_tua="ortu.habis@gmail.com",
            persetujuan_siswa_pada=timezone.now(),
        )

        pkt = Paket.objects.create(kode="MAP-BIN", nama="Bahasa Indonesia", jenis="mapel", harga_per_bulan=50000)
        t1 = Tagihan.objects.create(
            nomor_invoice="INV-20261130-0101",
            siswa=self.siswa_aktif,
            subtotal=50000,
            total=50000,
            status="lunas",
            token="tok_notif_aktif_12345678901234567890",
            token_berlaku_sampai=timezone.now() + timedelta(hours=72),
        )
        d1 = TagihanDetail.objects.create(
            tagihan=t1, paket=pkt, durasi_bulan=1, harga_per_bulan=50000, subtotal=50000, total=50000
        )
        Langganan.objects.create(
            siswa=self.siswa_aktif,
            paket=pkt,
            tagihan_detail=d1,
            mulai=timezone.localdate() - timedelta(days=3),
            berakhir=timezone.localdate() + timedelta(days=27),
        )

        t2 = Tagihan.objects.create(
            nomor_invoice="INV-20261001-0102",
            siswa=self.siswa_habis,
            subtotal=50000,
            total=50000,
            status="lunas",
            token="tok_notif_habis_12345678901234567890",
            token_berlaku_sampai=timezone.now() + timedelta(hours=72),
        )
        d2 = TagihanDetail.objects.create(
            tagihan=t2, paket=pkt, durasi_bulan=1, harga_per_bulan=50000, subtotal=50000, total=50000
        )
        Langganan.objects.create(
            siswa=self.siswa_habis,
            paket=pkt,
            tagihan_detail=d2,
            mulai=timezone.localdate() - timedelta(days=60),
            berakhir=timezone.localdate() - timedelta(days=30),
        )

    def test_kirim_laporan_progres_hanya_langganan_aktif_dan_anti_duplikat(self):
        """BR-12 & UC-18: Hanya siswa berlangganan aktif menerima email; periode sama tidak dikirim ganda."""
        call_command("kirim_laporan_progres")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("ortu.aktif@gmail.com", mail.outbox[0].to)
        self.assertIn("Belum ada aktivitas", mail.outbox[0].body)
        self.assertEqual(LogEmailProgres.objects.filter(siswa=self.siswa_aktif, status="terkirim").count(), 1)

        # Pemanggilan ulang di periode yang sama tidak mengirim email ganda
        terkirim_ulang = LaporanProgresService().kirim_laporan_dua_mingguan()
        self.assertEqual(terkirim_ulang, 0)
        self.assertEqual(len(mail.outbox), 1)

    def test_tandai_notifikasi_dibaca(self):
        """FR-29: Siswa dapat menandai notifikasi in-app menjadi sudah dibaca."""
        notif = LaporanProgresService().buat_notifikasi(
            self.siswa_aktif, "Nilai Baru", "Skor kuis keluar.", "/siswa/nilai/"
        )
        self.assertFalse(notif.dibaca)

        self.client.login(username="aktif@mentora.id", password="Mentora123!")
        resp = self.client.post(reverse("baca_notifikasi", args=[notif.id]))
        self.assertRedirects(resp, "/siswa/nilai/", fetch_redirect_response=False)
        notif.refresh_from_db()
        self.assertTrue(notif.dibaca)

    def test_notifikasi_guru_redirect_ke_dasbor_guru_tanpa_403(self):
        """Memastikan Guru yang menandai notifikasi tanpa tautan diarahkan ke Dasbor Guru (bukan 403)."""
        guru = Pengguna.objects.create_user("guru.notif@mentora.id", "Guru Notif", "Mentora123!", peran="guru")
        notif = LaporanProgresService().buat_notifikasi(guru, "Info Kelas", "Ada tugas baru.", "")
        self.client.login(username="guru.notif@mentora.id", password="Mentora123!")
        resp = self.client.post(reverse("baca_notifikasi", args=[notif.id]))
        self.assertRedirects(resp, reverse("dasbor_guru"), fetch_redirect_response=False)
        resp_all = self.client.post(reverse("baca_semua_notifikasi"))
        self.assertRedirects(resp_all, reverse("dasbor_guru"), fetch_redirect_response=False)
