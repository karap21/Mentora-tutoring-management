"""
Modul: pembelajaran/tests.py
Deskripsi: Pengujian menyeluruh modul Pembelajaran, Jalur Belajar Adaptif (BR-08, BR-09),
           Penilaian Otomatis & Manual Guru (BR-14 s.d. BR-16, UC-13, UC-14), Unggah Tugas
           Defensif (FR-19), Gradebook & Achievement (UC-15), serta Kelola Materi/Kuis Admin (UC-10, UC-11).
Keterunutan: SKPL FR-05, FR-15 s.d. FR-23, FR-26, FR-29, UC-03, UC-10 s.d. UC-16.
"""

from datetime import timedelta
from decimal import Decimal
from django.core.exceptions import PermissionDenied, ValidationError
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase
from django.urls import reverse
from django.utils import timezone

from akun.models import GuruMapel, Pengguna
from langganan.models import Langganan, Paket, PaketMapel, Tagihan, TagihanDetail
from notifikasi.models import Notifikasi
from pembelajaran.models import (
    AchievementSiswa,
    AksesModul,
    JawabanSiswa,
    Kuis,
    Mapel,
    Materi,
    Modul,
    PilihanJawaban,
    Soal,
    StatusPercobaan,
    Tugas,
)
from pembelajaran.services.adaptive import AdaptivePathService
from pembelajaran.services.konten import KontenPembelajaranService
from pembelajaran.services.penilaian import PenilaianService


class PembelajaranAdaptifDanPenilaianTest(TestCase):
    """Pengujian aturan unlock adaptif, penilaian kuis/tugas, unggah berkas, & achievement."""

    def setUp(self):
        self.client = Client()
        self.mtk = Mapel.objects.create(kode="MTK", nama="Matematika")
        self.bin = Mapel.objects.create(kode="BIN", nama="Bahasa Indonesia")

        self.mod_dasar = Modul.objects.create(mapel=self.mtk, judul="Modul Dasar MTK", level="dasar", urutan=1)
        self.mod_lanjut = Modul.objects.create(mapel=self.mtk, judul="Modul Lanjutan MTK", level="lanjutan", urutan=2)
        self.materi_1 = Materi.objects.create(
            modul=self.mod_dasar, judul="Materi 1", tipe="teks", konten_teks="Isi materi 1", urutan=1
        )

        self.kuis_diag = Kuis.objects.create(mapel=self.mtk, judul="Diagnostik MTK", jenis="diagnostik")
        self.soal_diag = Soal.objects.create(kuis=self.kuis_diag, tipe="pg", pertanyaan="2+2?", bobot=100, urutan=1)
        self.pil_diag_benar = PilihanJawaban.objects.create(soal=self.soal_diag, teks="4", benar=True)
        self.pil_diag_salah = PilihanJawaban.objects.create(soal=self.soal_diag, teks="3", benar=False)

        self.kuis_latihan = Kuis.objects.create(
            mapel=self.mtk, modul=self.mod_dasar, judul="Latihan Dasar MTK", jenis="latihan"
        )
        self.soal_pg = Soal.objects.create(kuis=self.kuis_latihan, tipe="pg", pertanyaan="3x3?", bobot=40, urutan=1)
        self.pil_lat_benar = PilihanJawaban.objects.create(soal=self.soal_pg, teks="9", benar=True)
        self.pil_lat_salah = PilihanJawaban.objects.create(soal=self.soal_pg, teks="6", benar=False)
        self.soal_isian = Soal.objects.create(
            kuis=self.kuis_latihan, tipe="isian", pertanyaan="Kata hubung?", kunci_isian="konjungsi", bobot=40, urutan=2
        )
        self.soal_esai = Soal.objects.create(
            kuis=self.kuis_latihan, tipe="esai", pertanyaan="Jelaskan!", bobot=20, urutan=3
        )

        self.tugas = Tugas.objects.create(
            modul=self.mod_dasar,
            judul="Tugas MTK",
            deskripsi="Unggah PDF",
            tenggat=timezone.now() - timedelta(hours=1),
        )

        self.siswa = Pengguna.objects.create_user("siswa@mentora.id", "Siswa Satu", "Mentora123!", peran="siswa")
        self.guru_mtk = Pengguna.objects.create_user("guru.mtk@mentora.id", "Guru MTK", "Mentora123!", peran="guru")
        self.guru_bin = Pengguna.objects.create_user("guru.bin@mentora.id", "Guru BIN", "Mentora123!", peran="guru")
        GuruMapel.objects.create(guru=self.guru_mtk, mapel=self.mtk)
        GuruMapel.objects.create(guru=self.guru_bin, mapel=self.bin)

        # Aktifkan langganan MTK untuk siswa
        pkt = Paket.objects.create(kode="MAP-MTK", nama="Matematika", jenis="mapel", harga_per_bulan=50000, aktif=True)
        PaketMapel.objects.create(paket=pkt, mapel=self.mtk)
        tgh = Tagihan.objects.create(
            nomor_invoice="INV-20261130-0099",
            siswa=self.siswa,
            subtotal=50000,
            total=50000,
            status="lunas",
            token="tok_test_pembelajaran_12345678901234567890",
            token_berlaku_sampai=timezone.now() + timedelta(hours=72),
        )
        dtl = TagihanDetail.objects.create(
            tagihan=tgh, paket=pkt, durasi_bulan=1, harga_per_bulan=50000, subtotal=50000, total=50000
        )
        Langganan.objects.create(
            siswa=self.siswa,
            paket=pkt,
            tagihan_detail=dtl,
            mulai=timezone.localdate() - timedelta(days=1),
            berakhir=timezone.localdate() + timedelta(days=29),
        )

    def test_diagnostik_hanya_sekali_dan_unlock_pretest_bva_85(self):
        """BR-08 & BR-14: Tes diagnostik hanya sekali; skor >= 85 langsung membuka modul lanjutan."""
        svc_nilai = PenilaianService()
        percobaan = svc_nilai.kumpulkan_kuis(self.siswa, self.kuis_diag, {str(self.soal_diag.id): self.pil_diag_benar.id})
        self.assertEqual(percobaan.skor_otomatis, Decimal("100.00"))

        with self.assertRaises(ValidationError):
            svc_nilai.kumpulkan_kuis(self.siswa, self.kuis_diag, {str(self.soal_diag.id): self.pil_diag_benar.id})

        terbuka = AdaptivePathService().cek_unlock(self.siswa, self.mtk)
        self.assertTrue(terbuka)
        self.assertFalse(self.mod_lanjut.apakah_terkunci(self.siswa))
        self.assertEqual(AksesModul.objects.get(siswa=self.siswa, modul=self.mod_lanjut).sumber, "pretest")

    def test_penilaian_otomatis_isian_esai_unlock_kuis_dasar_dan_notifikasi_guru(self):
        """BR-09, BR-15, BR-16, UC-13, UC-14, FR-29: Skor otomatis 100 buka modul lanjutan; esai dinilai guru."""
        svc_nilai = PenilaianService()
        self.assertTrue(self.mod_lanjut.apakah_terkunci(self.siswa))

        percobaan = svc_nilai.kumpulkan_kuis(
            self.siswa,
            self.kuis_latihan,
            {
                str(self.soal_pg.id): self.pil_lat_benar.id,
                str(self.soal_isian.id): "  KONJUNGSI  ",
                str(self.soal_esai.id): "Penjelasan lengkap konsep.",
            },
        )
        self.assertEqual(percobaan.skor_otomatis, Decimal("100.00"))
        self.assertEqual(percobaan.status, StatusPercobaan.MENUNGGU_PENILAIAN)
        self.assertIsNone(percobaan.skor_akhir)

        # BR-09: Modul lanjutan terbuka dari skor_otomatis >= 75 tanpa menunggu esai
        AdaptivePathService().cek_unlock(self.siswa, self.mtk)
        self.assertFalse(self.mod_lanjut.apakah_terkunci(self.siswa))

        jwb_esai = JawabanSiswa.objects.get(percobaan=percobaan, soal=self.soal_esai)

        # Guru mapel lain ditolak 403
        with self.assertRaises(PermissionDenied):
            svc_nilai.simpan_nilai_esai(jwb_esai, self.guru_bin, Decimal("15"), "Coba nilai")

        # BVA: Nilai di luar bobot soal (21 > 20) ditolak
        with self.assertRaises(ValidationError):
            svc_nilai.simpan_nilai_esai(jwb_esai, self.guru_mtk, Decimal("21"), "Melebihi bobot")

        svc_nilai.simpan_nilai_esai(jwb_esai, self.guru_mtk, Decimal("18"), "Uraian sudah sangat tepat.")
        percobaan.refresh_from_db()
        self.assertEqual(percobaan.status, StatusPercobaan.SELESAI)
        self.assertEqual(percobaan.skor_akhir, Decimal("98.00"))
        self.assertTrue(Notifikasi.objects.filter(pengguna=self.siswa).exists())

    def test_unggah_tugas_validasi_ekstensi_magic_bytes_terlambat_dan_achievement(self):
        """UC-12, UC-13, FR-19, FR-23: Tandai materi selesai memberi Langkah Pertama; unggah tugas cek PDF & terlambat."""
        svc_konten = KontenPembelajaranService()
        svc_konten.tandai_materi_selesai(self.siswa, self.materi_1)
        self.assertTrue(
            AchievementSiswa.objects.filter(siswa=self.siswa, achievement__kode="ACH-01").exists()
        )

        # Ekstensi terlarang (.exe) ditolak
        berkas_jahat = SimpleUploadedFile("script.exe", b"MZ\x90\x00", content_type="application/octet-stream")
        with self.assertRaises(ValidationError):
            svc_konten.unggah_file_tugas(self.siswa, self.tugas, berkas_jahat)

        # PDF palsu (magic bytes bukan %PDF) ditolak
        pdf_palsu = SimpleUploadedFile("palsu.pdf", b"BUKAN_PDF_ASLI", content_type="application/pdf")
        with self.assertRaises(ValidationError):
            svc_konten.unggah_file_tugas(self.siswa, self.tugas, pdf_palsu)

        # PDF valid setelah tenggat tetap diterima & ditandai terlambat=True
        pdf_asli = SimpleUploadedFile("tugas.pdf", b"%PDF-1.4\nisi tugas valid", content_type="application/pdf")
        kiriman = svc_konten.unggah_file_tugas(self.siswa, self.tugas, pdf_asli)
        self.assertTrue(kiriman.terlambat)

        # Akses mapel yang tidak dilanggan (BIN) menampilkan 403 ajakan langganan
        self.client.login(username="siswa@mentora.id", password="Mentora123!")
        resp_bin = self.client.get(reverse("detail_mapel", args=["BIN"]))
        self.assertEqual(resp_bin.status_code, 403)

    def test_validasi_admin_kuis_diagnostik_menolak_soal_esai(self):
        """UC-11 Alur Alternatif: Kuis Diagnostik hanya boleh berisi soal Pilihan Ganda."""
        svc_konten = KontenPembelajaranService()
        with self.assertRaises(ValidationError):
            svc_konten.tambah_soal_kuis(
                kuis=self.kuis_diag,
                tipe="esai",
                pertanyaan="Soal esai di diagnostik",
                bobot=10,
                urutan=2,
            )

    def test_admin_buat_header_kuis_hapus_soal_materi_dan_kuis_kosong_aman(self):
        """UC-10, UC-11, UC-13: Admin dapat membuat header kuis tanpa error, hapus soal/materi, & kuis kosong tidak HTTP 500."""
        admin = Pengguna.objects.create_superuser("admin.kuis@mentora.id", "Admin Kuis", "Mentora123!")
        self.client.login(username="admin.kuis@mentora.id", password="Mentora123!")

        # Buat header kuis baru sesuai field template (tanpa perlu memilih jenis manual)
        resp_buat = self.client.post(
            reverse("kelola_kuis", args=[self.mod_dasar.id]),
            {"aksi": "buat_kuis", "judul": "Kuis Latihan Tambahan"},
        )
        self.assertEqual(resp_buat.status_code, 302)
        kuis_kosong = Kuis.objects.get(judul="Kuis Latihan Tambahan", modul=self.mod_dasar)

        # Tambah lalu hapus soal
        resp_tambah_soal = self.client.post(
            reverse("kelola_kuis", args=[self.mod_dasar.id]),
            {
                "aksi": "tambah_soal",
                "kuis_id": kuis_kosong.id,
                "tipe": "isian",
                "pertanyaan": "Berapa 1+1?",
                "bobot": 10,
                "urutan": 1,
                "kunci_isian": "2",
            },
        )
        self.assertEqual(resp_tambah_soal.status_code, 302)
        soal_baru = Soal.objects.get(kuis=kuis_kosong, pertanyaan="Berapa 1+1?")

        resp_hapus_soal = self.client.post(
            reverse("kelola_kuis", args=[self.mod_dasar.id]),
            {"aksi": "hapus_soal", "soal_id": soal_baru.id},
        )
        self.assertEqual(resp_hapus_soal.status_code, 302)
        self.assertFalse(Soal.objects.filter(pk=soal_baru.id).exists())

        # Validasi error kelola_materi menampilkan pesan error (tidak gagal diam-diam)
        resp_err = self.client.post(
            reverse("kelola_materi") + "?mapel=MTK",
            {"jenis_form": "tambah_tugas", "kode_mapel": "MTK", "modul_id": self.mod_dasar.id, "judul": "", "deskripsi": "", "tenggat": ""},
        )
        self.assertEqual(resp_err.status_code, 200)
        self.assertContains(resp_err, "mentora-field-error")

        # Siswa membuka & submit kuis kosong (0 soal) tidak crash HTTP 500
        self.client.logout()
        self.client.login(username="siswa@mentora.id", password="Mentora123!")
        resp_kuis_get = self.client.get(reverse("kerjakan_kuis", args=[kuis_kosong.id]))
        self.assertEqual(resp_kuis_get.status_code, 200)
        self.assertContains(resp_kuis_get, "Butir Soal Belum Tersedia")
        resp_kuis_post = self.client.post(reverse("kerjakan_kuis", args=[kuis_kosong.id]), {"konfirmasi_kosong": "1"})
        self.assertEqual(resp_kuis_post.status_code, 200)
        self.assertContains(resp_kuis_post, "belum memiliki butir soal")



class IntegrasiPenuh27HalamanDanSeedTest(TestCase):
    """Pengujian integrasi penuh `seed_data` dan perenderan seluruh 27 rute antarmuka DPPL Bab 5."""

    def test_seed_data_dan_seluruh_27_halaman_dppl_bebas_galat(self):
        """Memastikan `seed_data` sukses dan ke-27 halaman Publik, Ortu, Siswa, Guru, & Admin merender HTTP 200."""
        from django.core.management import call_command

        call_command("seed_data")
        client = Client()

        # 1. Rute Publik & Pembayaran Orang Tua
        for url in ["/", "/syarat-ketentuan/", "/akun/daftar/", "/akun/masuk/", "/langganan/bayar/"]:
            resp = client.get(url)
            self.assertEqual(resp.status_code, 200, f"Gagal merender rute publik: {url}")
            self.assertNotIn("<style>", resp.content.decode("utf-8"))

        # Buat tagihan baru untuk Siti agar halaman /bayar/<token>/ & /bayar/<token>/selesai/ diuji penuh
        siti = Pengguna.objects.get(email="siti.aisyah@mentora.id")
        pkt_bhs = Paket.objects.get(kode="BDL-BHS")
        from langganan.services.pembayaran import PembayaranService

        tgh_siti = PembayaranService().buat_tagihan(siti, pkt_bhs, 12)
        resp_bayar = client.get(f"/bayar/{tgh_siti.token}/")
        self.assertEqual(resp_bayar.status_code, 200)
        resp_post_bayar = client.post(
            f"/bayar/{tgh_siti.token}/",
            {"nominal_bayar": str(tgh_siti.total + 10000), "setuju": "on"},
        )
        self.assertEqual(resp_post_bayar.status_code, 302)
        self.assertEqual(client.get(f"/bayar/{tgh_siti.token}/selesai/").status_code, 200)
        self.assertEqual(client.get(f"/bayar/{tgh_siti.token}/invoice/").status_code, 200)

        # 2. Rute Siswa (15 Halaman DPPL Bab 5.2)
        self.assertTrue(client.login(username="andi.pratama@mentora.id", password="Mentora123!"))
        materi_mtk = Materi.objects.filter(modul__mapel__kode="MTK", modul__level="dasar").first()
        kuis_mtk = Kuis.objects.filter(mapel__kode="MTK", jenis="latihan", modul__level="dasar").first()
        percobaan_mtk = kuis_mtk.percobaankuis_set.filter(siswa__email="andi.pratama@mentora.id").first()
        tugas_mtk = Tugas.objects.filter(modul__mapel__kode="MTK").first()

        rute_siswa = [
            "/siswa/",
            "/siswa/kuesioner/?ulang=1",
            "/langganan/katalog/",
            "/langganan/keranjang/?paket=BDL-SAINS&durasi=12",
            "/langganan/riwayat-transaksi/",
            "/belajar/",
            "/belajar/MTK/",
            f"/belajar/materi/{materi_mtk.id}/",
            f"/belajar/kuis/{kuis_mtk.id}/",
            f"/belajar/kuis/hasil/{percobaan_mtk.id}/",
            f"/belajar/tugas/{tugas_mtk.id}/",
            "/siswa/nilai/",
            "/siswa/achievement/",
            "/siswa/profil/",
        ]
        for url in rute_siswa:
            resp = client.get(url)
            self.assertEqual(resp.status_code, 200, f"Gagal merender rute siswa: {url}")
            self.assertNotIn("<style>", resp.content.decode("utf-8"))

        # Tes diagnostik untuk Siti yang belum mengerjakan diagnostik
        client.logout()
        self.assertTrue(client.login(username="siti.aisyah@mentora.id", password="Mentora123!"))
        self.assertEqual(client.get("/siswa/tes-diagnostik/BIN/").status_code, 200)
        client.logout()

        # 3. Rute Guru (Dasbor, Detail Nilai Siswa, Antrean, Form Penilaian Esai & Tugas)
        self.assertTrue(client.login(username="fajar.nugroho@mentora.id", password="Mentora123!"))
        andi = Pengguna.objects.get(email="andi.pratama@mentora.id")
        jwb_esai = JawabanSiswa.objects.filter(soal__tipe="esai", poin__isnull=True).first()
        kiriman_tgs = tugas_mtk.pengumpulan.first()

        rute_guru = [
            "/guru/",
            f"/guru/siswa/{andi.id}/MTK/",
            "/guru/penilaian/",
            f"/guru/penilaian/{jwb_esai.id}/",
            f"/guru/penilaian/tugas/{kiriman_tgs.id}/",
        ]
        for url in rute_guru:
            resp = client.get(url)
            self.assertEqual(resp.status_code, 200, f"Gagal merender rute guru: {url}")
            self.assertNotIn("<style>", resp.content.decode("utf-8"))
        client.logout()

        # 4. Rute Admin Panel (Kelola Guru, Paket, Materi, Kuis Modul, & Kuis Diagnostik)
        self.assertTrue(client.login(username="admin@mentora.id", password="Mentora123!"))
        mod_mtk = Modul.objects.filter(mapel__kode="MTK", level="dasar").first()
        rute_admin = [
            "/admin-panel/guru/",
            "/admin-panel/paket/",
            "/admin-panel/materi/?mapel=MTK",
            f"/admin-panel/materi/{mod_mtk.id}/kuis/",
            "/admin-panel/kuis/diagnostik/MTK/",
        ]
        for url in rute_admin:
            resp = client.get(url)
            self.assertEqual(resp.status_code, 200, f"Gagal merender rute admin: {url}")
            self.assertNotIn("<style>", resp.content.decode("utf-8"))

    def test_guru_ditolak_lihat_progres_siswa_tanpa_langganan_aktif(self):
        """Keamanan: Guru tidak boleh mengakses gradebook siswa yang tidak memiliki langganan aktif di mapelnya."""
        from akun.models import GuruMapel

        mapel_mtk = Mapel.objects.create(kode="MTK", nama="Matematika")
        guru = Pengguna.objects.create_user(
            email="guru.uji@mentora.id", nama="Guru Uji", peran="guru", password="Mentora123!"
        )
        GuruMapel.objects.create(guru=guru, mapel=mapel_mtk)
        siswa_tanpa_langganan = Pengguna.objects.create_user(
            email="siswa.nol@mentora.id", nama="Siswa Nol", peran="siswa", password="Mentora123!"
        )
        client = Client()
        self.assertTrue(client.login(username="guru.uji@mentora.id", password="Mentora123!"))
        resp = client.get(f"/guru/siswa/{siswa_tanpa_langganan.id}/MTK/")
        self.assertEqual(resp.status_code, 403)

    def test_hapus_materi_menghapus_berkas_fisik(self):
        """Keamanan: Menghapus materi juga membersihkan berkas PDF fisik di MEDIA_ROOT."""
        from pathlib import Path
        from django.conf import settings
        from pembelajaran.models import TipeMateri

        mapel_mtk = Mapel.objects.create(kode="MTK", nama="Matematika")
        mod_mtk = Modul.objects.create(mapel=mapel_mtk, judul="Dasar MTK", level="dasar", urutan=1)
        rel_path = "materi/test_hapus_aman.pdf"
        full_path = Path(settings.MEDIA_ROOT) / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)
        full_path.write_bytes(b"%PDF-1.4\n%test\n")

        materi = Materi.objects.create(
            modul=mod_mtk,
            judul="Materi Uji Hapus",
            tipe=TipeMateri.PDF,
            konten_teks="Konten",
            file_pdf=rel_path,
            urutan=99,
        )
        with self.captureOnCommitCallbacks(execute=True):
            KontenPembelajaranService().hapus_materi(materi)

        self.assertFalse(full_path.exists())
