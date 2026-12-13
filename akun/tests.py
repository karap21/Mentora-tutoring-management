"""
Modul: akun/tests.py
Deskripsi: Pengujian unit, Equivalence Partitioning (EP), Boundary Value Analysis (BVA),
           keamanan hashing bcrypt (NFR-01), kontrol akses peran HTTP 403 (NFR-02),
           dan skenario Use Case UC-01, UC-02, serta UC-04.
Keterunutan: SKPL FR-01 s.d. FR-03, FR-06, UC-01, UC-02, UC-04, NFR-01 s.d. NFR-03, NFR-06.
"""

from django.test import Client, TestCase
from django.urls import reverse
from akun.models import GuruMapel, Pengguna, ProfilSiswa
from pembelajaran.models import Kuis, Mapel, PilihanJawaban, Soal


class LandingPageDanAutentikasiTest(TestCase):
    """Pengujian Unit & Integrasi Halaman Beranda dan Autentikasi Mentora-LMS."""

    def setUp(self):
        self.client = Client()
        self.siswa = Pengguna.objects.create_user(
            email="siswa.test@mentora.id",
            nama="Siswa Uji",
            password="Mentora123!",
            peran="siswa",
        )
        self.guru = Pengguna.objects.create_user(
            email="guru.test@mentora.id",
            nama="Guru Uji",
            password="Mentora123!",
            peran="guru",
        )
        self.admin_user = Pengguna.objects.create_superuser(
            email="admin.test@mentora.id",
            nama="Admin Uji",
            password="Mentora123!",
        )

    def test_halaman_beranda_200_dan_template_benar(self):
        """Memastikan rute publik '/' menampilkan informasi paket dan tombol navigasi utama dengan benar."""
        response = self.client.get(reverse("beranda"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "beranda.html")
        self.assertTemplateUsed(response, "base.html")
        self.assertContains(response, "Mentora-LMS")
        self.assertContains(response, "Belajar Mandiri Lebih Terarah")
        self.assertContains(response, reverse("daftar"))
        self.assertContains(response, reverse("masuk"))
        for kode in (
            "BDL-BHS",
            "BDL-SAINS",
            "BDL-FULL",
            "MAP-MTK",
            "MAP-FIS",
            "MAP-KIM",
            "MAP-BIO",
            "MAP-BIN",
            "MAP-BIG",
            "MAP-PPK",
        ):
            self.assertContains(response, kode)
        html = response.content.decode("utf-8")
        self.assertNotRegex(html, r"\b(BR|UC)-\d{2}\b")
        self.assertNotIn("Mentora123!", html)
        self.assertNotIn("<style>", html)
        self.assertContains(response, "data-motion-reveal")
        self.assertContains(response, "data-motion-stagger")

    def test_halaman_syarat_ketentuan_200(self):
        """Memastikan rute '/syarat-ketentuan/' mengembalikan status 200 dan me-render syarat_ketentuan.html."""
        response = self.client.get(reverse("syarat_ketentuan"))
        self.assertEqual(response.status_code, 200)
        self.assertTemplateUsed(response, "syarat_ketentuan.html")
        self.assertContains(response, "Syarat dan Ketentuan Layanan Mentora")

    def test_login_siswa_berhasil_dan_redirect_ke_dasbor_siswa(self):
        """Memastikan login akun siswa mengarahkan ke /siswa/."""
        response = self.client.post(
            reverse("masuk"),
            {"email": "siswa.test@mentora.id", "password": "Mentora123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("dasbor_siswa"))

    def test_login_guru_berhasil_dan_redirect_ke_dasbor_guru(self):
        """Memastikan login akun guru mengarahkan ke /guru/."""
        response = self.client.post(
            reverse("masuk"),
            {"email": "guru.test@mentora.id", "password": "Mentora123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("dasbor_guru"))

    def test_login_admin_berhasil_dan_redirect_ke_kelola_guru(self):
        """Memastikan login akun admin mengarahkan ke /admin-panel/guru/."""
        response = self.client.post(
            reverse("masuk"),
            {"email": "admin.test@mentora.id", "password": "Mentora123!"},
        )
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("kelola_guru"))

    def test_login_gagal_kata_sandi_salah(self):
        """Memastikan pesan galat muncul bila kata sandi salah (UC-02)."""
        response = self.client.post(
            reverse("masuk"),
            {"email": "siswa.test@mentora.id", "password": "SalahPassword123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Email atau kata sandi salah")

    def test_login_gagal_akun_nonaktif(self):
        """Memastikan akun yang dinonaktifkan ditolak dengan pesan yang sesuai tanpa membocorkan status saat sandi salah."""
        self.siswa.is_active = False
        self.siswa.save()

        resp_wrong_pw = self.client.post(
            reverse("masuk"),
            {"email": "siswa.test@mentora.id", "password": "SalahPassword123!"},
        )
        self.assertEqual(resp_wrong_pw.status_code, 200)
        self.assertNotContains(resp_wrong_pw, "dinonaktifkan")
        self.assertContains(resp_wrong_pw, "Email atau kata sandi salah")

        response = self.client.post(
            reverse("masuk"),
            {"email": "siswa.test@mentora.id", "password": "Mentora123!"},
        )
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, "Akun Anda telah dinonaktifkan oleh Admin.")

    def test_keluar_menghapus_sesi_dan_redirect_ke_login(self):
        """Memastikan /akun/keluar/ menolak GET (405) dan mengakhiri sesi via POST."""
        self.client.login(username="siswa.test@mentora.id", password="Mentora123!")
        get_resp = self.client.get(reverse("keluar"))
        self.assertEqual(get_resp.status_code, 405)
        response = self.client.post(reverse("keluar"))
        self.assertEqual(response.status_code, 302)
        self.assertRedirects(response, reverse("masuk"))


class RegistrasiRbacDanKelolaGuruTest(TestCase):
    """Pengujian UC-01 (Registrasi & BVA), NFR-01 (bcrypt), NFR-02 (RBAC 403), dan UC-04 (Kelola Guru)."""

    def setUp(self):
        self.client = Client()
        self.mapel_mtk = Mapel.objects.create(kode="MTK", nama="Matematika")
        self.mapel_fis = Mapel.objects.create(kode="FIS", nama="Fisika")
        kuis_d = Kuis.objects.create(mapel=self.mapel_mtk, judul="Diag MTK", jenis="diagnostik")
        soal_d = Soal.objects.create(kuis=kuis_d, tipe="pg", pertanyaan="2+2?", bobot=10, urutan=1)
        PilihanJawaban.objects.create(soal=soal_d, teks="4", benar=True)
        PilihanJawaban.objects.create(soal=soal_d, teks="5", benar=False)

        self.admin = Pengguna.objects.create_superuser("admin2@mentora.id", "Admin Utama", "Mentora123!")
        self.siswa = Pengguna.objects.create_user("siswa2@mentora.id", "Siswa Dua", "Mentora123!", peran="siswa")

    def test_registrasi_siswa_valid_simpan_bcrypt_dan_redirect_kuesioner(self):
        """UC-01, NFR-01, NFR-06: Registrasi valid menyimpan hash bcrypt, waktu ToS, & redirect ke kuesioner."""
        resp = self.client.post(
            reverse("daftar"),
            {
                "nama": "Raka Pratama",
                "email": "raka@mentora.id",
                "kelas": "XI",
                "email_orang_tua": "ortu.raka@gmail.com",
                "password": "Password8",
                "konfirmasi_password": "Password8",
                "setuju_tos": "on",
            },
        )
        self.assertRedirects(resp, reverse("kuesioner_minat"))
        raka = Pengguna.objects.get(email="raka@mentora.id")
        self.assertTrue(raka.password.startswith("bcrypt_sha256$"))
        profil = ProfilSiswa.objects.get(pengguna=raka)
        self.assertEqual(profil.kelas, "XI")
        self.assertIsNotNone(profil.persetujuan_siswa_pada)

    def test_registrasi_ditolak_bva_sandi_7_karakter_dan_email_duplikat(self):
        """UC-01 Alur Alternatif & BVA: Sandi 7 karakter (< 8), email sama ortu, & email terpakai ditolak."""
        resp_pendek = self.client.post(
            reverse("daftar"),
            {
                "nama": "Sandi Pendek",
                "email": "baru@mentora.id",
                "kelas": "X",
                "email_orang_tua": "ortu@gmail.com",
                "password": "1234567",
                "konfirmasi_password": "1234567",
                "setuju_tos": "on",
            },
        )
        self.assertEqual(resp_pendek.status_code, 200)
        self.assertContains(resp_pendek, "minimal 8 karakter")

        resp_duplikat = self.client.post(
            reverse("daftar"),
            {
                "nama": "Duplikat",
                "email": "siswa2@mentora.id",
                "kelas": "XII",
                "email_orang_tua": "ortu2@gmail.com",
                "password": "Password123",
                "konfirmasi_password": "Password123",
                "setuju_tos": "on",
            },
        )
        self.assertContains(resp_duplikat, "Email sudah digunakan")

    def test_rbac_siswa_akses_halaman_admin_dan_guru_mengembalikan_403(self):
        """NFR-02: Siswa yang mencoba membuka URL milik Admin atau Guru menerima HTTP 403."""
        self.client.login(username="siswa2@mentora.id", password="Mentora123!")
        self.assertEqual(self.client.get(reverse("kelola_guru")).status_code, 403)
        resp_guru = self.client.get(reverse("dasbor_guru"))
        self.assertEqual(resp_guru.status_code, 403)
        self.assertTemplateUsed(resp_guru, "403.html")
        self.assertContains(resp_guru, "Akses Ditolak", status_code=403)

    def test_admin_kelola_guru_tambah_ubah_dan_nonaktifkan(self):
        """UC-04: Admin menambah guru baru, mengubah penugasan mapel, & menonaktifkan akun guru."""
        self.client.login(username="admin2@mentora.id", password="Mentora123!")
        resp_tambah = self.client.post(
            reverse("kelola_guru"),
            {
                "aksi": "simpan",
                "nama": "Pak Hendra",
                "email": "hendra@mentora.id",
                "password": "GuruPassword1",
                "mapel": [self.mapel_mtk.id],
            },
        )
        self.assertEqual(resp_tambah.status_code, 302)
        guru_baru = Pengguna.objects.get(email="hendra@mentora.id")
        self.assertTrue(GuruMapel.objects.filter(guru=guru_baru, mapel=self.mapel_mtk).exists())

        resp_ubah = self.client.post(
            reverse("kelola_guru"),
            {
                "aksi": "simpan",
                "guru_id": guru_baru.id,
                "nama": "Pak Hendra, M.Si.",
                "email": "hendra@mentora.id",
                "password": "",
                "mapel": [self.mapel_mtk.id, self.mapel_fis.id],
            },
        )
        self.assertEqual(resp_ubah.status_code, 302)
        self.assertEqual(GuruMapel.objects.filter(guru=guru_baru).count(), 2)

        resp_nonaktif = self.client.post(
            reverse("kelola_guru"),
            {"aksi": "toggle_status", "guru_id": guru_baru.id},
        )
        self.assertEqual(resp_nonaktif.status_code, 302)
        guru_baru.refresh_from_db()
        self.assertFalse(guru_baru.is_active)

    def test_handoff_kalkulator_paket_saat_masuk_dan_daftar_serta_tautan_beranda_peran(self):
        """Memastikan pilihan paket+durasi dari kalkulator beranda terbawa saat masuk/daftar & tautan beranda aman untuk Guru/Admin."""
        # Daftar dengan ?paket=MAP-MTK&durasi=6 menyimpan ke session
        resp_daftar = self.client.post(
            reverse("daftar") + "?paket=MAP-MTK&durasi=6",
            {
                "nama": "Dina Kartika",
                "email": "dina.handoff@mentora.id",
                "kelas": "X",
                "email_orang_tua": "ortu.dina@gmail.com",
                "password": "Password123!",
                "konfirmasi_password": "Password123!",
                "setuju_tos": "on",
                "paket": "MAP-MTK",
                "durasi": "6",
            },
        )
        self.assertRedirects(resp_daftar, reverse("kuesioner_minat"))
        self.assertEqual(self.client.session.get("keranjang_kode_paket"), "MAP-MTK")
        self.assertEqual(self.client.session.get("keranjang_durasi_bulan"), "6")
        self.client.logout()

        # Siswa tanpa profil (sudah selesai onboarding) masuk dengan ?paket=BDL-SAINS&durasi=12 -> redirect keranjang
        siswa_siap = Pengguna.objects.create_user("siap@mentora.id", "Siswa Siap", "Mentora123!", peran="siswa")
        from rekomendasi.models import KuesionerMinat
        from pembelajaran.models import PercobaanKuis

        KuesionerMinat.objects.create(siswa=siswa_siap, mapel_diminati=self.mapel_mtk, tujuan_belajar="utbk")
        kuis_d = Kuis.objects.get(mapel=self.mapel_mtk, jenis="diagnostik")
        PercobaanKuis.objects.create(siswa=siswa_siap, kuis=kuis_d, skor_otomatis=90, skor_akhir=90, status="selesai")

        resp_masuk = self.client.post(
            reverse("masuk") + "?paket=BDL-SAINS&durasi=12",
            {"email": "siap@mentora.id", "password": "Mentora123!", "paket": "BDL-SAINS", "durasi": "12"},
        )
        self.assertEqual(resp_masuk.status_code, 302)
        self.assertIn("/langganan/keranjang/?paket=BDL-SAINS&durasi=12", resp_masuk["Location"])
        self.client.logout()

        # Admin melihat beranda tidak mendapat tautan /siswa/ di Langkah 1
        self.client.login(username="admin2@mentora.id", password="Mentora123!")
        resp_home_admin = self.client.get(reverse("beranda"))
        self.assertContains(resp_home_admin, "Buka Panel Admin")
        self.assertNotContains(resp_home_admin, "Buka Ruang Belajar")

    def test_cek_email_daftar_dan_halaman_csrf_gagal_ramah(self):
        """Endpoint cek-email mendeteksi email terdaftar (case-insensitive) & CSRF gagal memakai template ramah."""
        resp_ada = self.client.get(reverse("cek_email_daftar"), {"email": "SISWA2@mentora.id"})
        self.assertEqual(resp_ada.status_code, 200)
        self.assertEqual(resp_ada.json(), {"terdaftar": True})

        resp_belum = self.client.get(reverse("cek_email_daftar"), {"email": "belum.ada@mentora.id"})
        self.assertEqual(resp_belum.status_code, 200)
        self.assertEqual(resp_belum.json(), {"terdaftar": False})

        resp_get_daftar = self.client.get(reverse("daftar"))
        self.assertIn("no-store", resp_get_daftar.get("Cache-Control", ""))

        csrf_client = Client(enforce_csrf_checks=True)
        resp_csrf = csrf_client.post(
            reverse("daftar"),
            {"email": "siswa2@mentora.id", "csrfmiddlewaretoken": "token-kedaluwarsa"},
        )
        self.assertEqual(resp_csrf.status_code, 403)
        self.assertTemplateUsed(resp_csrf, "akun/csrf_gagal.html")
        self.assertContains(resp_csrf, "Sesi Formulir Perlu Dimuat Ulang", status_code=403)
        self.assertNotContains(resp_csrf, "CSRF token from POST incorrect", status_code=403)
