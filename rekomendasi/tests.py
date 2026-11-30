"""
Modul: rekomendasi/tests.py
Deskripsi: Pengujian black-box dan unit untuk Komponen AI Decision Tree & Fallback:
           konsistensi prediksi, format JSON API (`/siswa/rekomendasi/api/`), HTTP 400
           bila kuesioner kosong, serta ketahanan fallback BR-11 tanpa HTTP 500 saat
           berkas model hilang (SKPL Bab 3.6 & NFR-07).
Keterunutan: SKPL FR-04, FR-24, FR-25, FR-27, UC-03, UC-17, BR-11, AI-01 s.d. AI-09, NFR-07.
"""

from decimal import Decimal
from django.test import Client, TestCase
from django.urls import reverse

from akun.models import Pengguna, ProfilSiswa
from django.utils import timezone
from pembelajaran.models import Kuis, Mapel, PercobaanKuis
from rekomendasi.ml.fitur import MAPEL, URUTAN_KOLOM_FITUR, bentuk_fitur
from rekomendasi.models import KuesionerMinat, SumberRekomendasi
from rekomendasi.services.rekomendasi import RekomendasiService


class KomponenAiRekomendasiTest(TestCase):
    """Pengujian fitur AI Decision Tree, ketahanan fallback BR-11, dan endpoint JSON."""

    def setUp(self):
        self.client = Client()
        self.mapel_objs = {}
        self.kuis_objs = {}
        for kode in MAPEL:
            m = Mapel.objects.create(kode=kode, nama=f"Mapel {kode}")
            self.mapel_objs[kode] = m
            self.kuis_objs[kode] = Kuis.objects.create(mapel=m, judul=f"Diag {kode}", jenis="diagnostik")

        self.siswa = Pengguna.objects.create_user("ai.siswa@mentora.id", "Siswa AI", "Mentora123!", peran="siswa")
        ProfilSiswa.objects.create(
            pengguna=self.siswa,
            kelas="XII",
            email_orang_tua="ortu.ai@gmail.com",
            persetujuan_siswa_pada=timezone.now(),
        )

    def _isi_skor_diagnostik(self, skor_dict: dict[str, int]) -> None:
        """Mengisi skor diagnostik ke tabel `PercobaanKuis` untuk pengujian prediksi."""
        for kode, nilai in skor_dict.items():
            PercobaanKuis.objects.update_or_create(
                siswa=self.siswa,
                kuis=self.kuis_objs[kode],
                defaults={
                    "skor_otomatis": Decimal(str(nilai)),
                    "skor_akhir": Decimal(str(nilai)),
                    "status": "selesai",
                },
            )

    def test_bentuk_fitur_konsisten_dan_api_tolak_kuesioner_kosong_400(self):
        """SKPL Pengujian AI: Kuesioner kosong ditolak dengan HTTP 400; urutan kolom fitur konsisten."""
        skor = {m: 70 for m in MAPEL}
        skor["FIS"] = 40
        df = bentuk_fitur("MTK", "utbk", skor)
        self.assertEqual(list(df.columns), list(URUTAN_KOLOM_FITUR))
        self.assertEqual(int(df.iloc[0]["selisih"]), 30)

        self.client.login(username="ai.siswa@mentora.id", password="Mentora123!")
        resp_kosong = self.client.get(reverse("api_rekomendasi"))
        self.assertEqual(resp_kosong.status_code, 400)

    def test_prediksi_model_deterministik_dan_json_valid(self):
        """AI-08: Input yang sama selalu menghasilkan label yang sama dan respons JSON valid."""
        KuesionerMinat.objects.create(
            siswa=self.siswa,
            mapel_diminati=self.mapel_objs["MTK"],
            tujuan_belajar="utbk",
        )
        skor = {"BIN": 80, "BIG": 80, "MTK": 90, "FIS": 30, "KIM": 80, "BIO": 80, "PPK": 90}
        self._isi_skor_diagnostik(skor)

        RekomendasiService.reset_cache_model()
        svc = RekomendasiService()
        rek_1 = svc.rekomendasikan(self.siswa)
        rek_2 = svc.rekomendasikan(self.siswa)

        self.assertEqual(rek_1.sumber, SumberRekomendasi.MODEL)
        self.assertEqual(rek_1.mapel.kode, rek_2.mapel.kode)
        self.assertEqual(rek_1.mapel.kode, "FIS")

        self.client.login(username="ai.siswa@mentora.id", password="Mentora123!")
        resp_api = self.client.get(reverse("api_rekomendasi"))
        self.assertEqual(resp_api.status_code, 200)
        data = resp_api.json()
        self.assertEqual(data["status"], "sukses")
        self.assertEqual(data["kode_mapel"], "FIS")

    def test_fallback_br11_tanpa_http_500_bila_berkas_model_hilang(self):
        """AI-09, BR-11, NFR-07: Berkas model hilang memicu fallback skor terendah / seri diminati tanpa HTTP 500."""
        KuesionerMinat.objects.create(
            siswa=self.siswa,
            mapel_diminati=self.mapel_objs["KIM"],
            tujuan_belajar="rapor",
        )
        skor_seri = {"BIN": 70, "BIG": 50, "MTK": 80, "FIS": 50, "KIM": 50, "BIO": 90, "PPK": 80}
        self._isi_skor_diagnostik(skor_seri)

        svc_hilang = RekomendasiService(jalur_model="rekomendasi/ml/tidak_ada_model.joblib")
        rek_fb = svc_hilang.rekomendasikan(self.siswa)
        self.assertEqual(rek_fb.sumber, SumberRekomendasi.FALLBACK)
        self.assertEqual(rek_fb.mapel.kode, "KIM")

        self.client.login(username="ai.siswa@mentora.id", password="Mentora123!")
        resp_dasbor = self.client.get(reverse("dasbor_siswa"))
        self.assertEqual(resp_dasbor.status_code, 200)
