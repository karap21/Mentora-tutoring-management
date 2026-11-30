"""
Modul: rekomendasi/services/rekomendasi.py
Deskripsi: Kelas layanan (`<<control>>`) untuk memprediksi satu mata pelajaran prioritas
           menggunakan model Decision Tree (`model_rekomendasi.joblib`) yang dimuat satu kali
           ke memori (AI-08), dilengkapi ketahanan aturan fallback BR-11 tanpa HTTP 500 (AI-09, NFR-07).
Keterunutan:
- SKPL: FR-24, FR-25, FR-27, UC-03, UC-17, BR-11, AI-02, AI-08, AI-09, NFR-07, NFR-08.
- DPPL Bab 4.1 & Bab 4.3 (`RekomendasiService`).
"""

from pathlib import Path
import logging
from typing import Optional
import joblib
from django.conf import settings
from django.core.exceptions import ValidationError

from akun.models import Pengguna
from pembelajaran.models import Mapel, PercobaanKuis
from rekomendasi.ml.fitur import MAPEL, URUTAN_KOLOM_FITUR, bentuk_fitur
from rekomendasi.models import KuesionerMinat, Rekomendasi, SumberRekomendasi, TujuanBelajar

logger = logging.getLogger(__name__)


class RekomendasiService:
    """Layanan prediksi mapel prioritas dengan Decision Tree dan fallback (AI-08, BR-11)."""

    _CACHE_MODEL_GLOBAL: Optional[dict] = None
    _JALUR_TERMUAT: Optional[Path] = None

    def __init__(self, jalur_model: Optional[str] = None) -> None:
        """Menginisialisasi lokasi artefak model joblib relatif terhadap `BASE_DIR`."""
        rel_default = jalur_model or "rekomendasi/ml/model_rekomendasi.joblib"
        jalur_kandidat = Path(rel_default)
        if not jalur_kandidat.is_absolute():
            jalur_kandidat = Path(settings.BASE_DIR) / jalur_kandidat
        self.__jalur_model: Path = jalur_kandidat

    @classmethod
    def reset_cache_model(cls) -> None:
        """Membersihkan cache model di memori (berguna saat pengujian ketahanan fallback NFR-07)."""
        cls._CACHE_MODEL_GLOBAL = None
        cls._JALUR_TERMUAT = None

    def ambil_skor_diagnostik_semua(self, siswa: Pengguna) -> dict[str, float]:
        """+ Public: Mengambil kamus skor tes diagnostik terbaru per kode mapel untuk seorang siswa."""
        percobaan_qs = (
            PercobaanKuis.objects.filter(siswa=siswa, kuis__jenis="diagnostik")
            .select_related("kuis__mapel")
            .order_by("dikumpulkan_pada", "id")
        )
        skor: dict[str, float] = {}
        for item in percobaan_qs:
            if item.skor_otomatis is not None:
                skor[item.kuis.mapel.kode] = float(item.skor_otomatis)
        return skor

    def rekomendasikan(self, siswa: Pengguna) -> Rekomendasi:
        """+ Public: Menyusun vektor fitur, memanggil model Decision Tree, atau memakai fallback BR-11."""
        kuesioner = (
            KuesionerMinat.objects.filter(siswa=siswa)
            .select_related("mapel_diminati")
            .order_by("-diisi_pada", "-id")
            .first()
        )
        if kuesioner is None:
            raise ValidationError("Silakan lengkapi kuesioner minat terlebih dahulu.")

        skor_map = self.ambil_skor_diagnostik_semua(siswa)
        try:
            fitur_df = bentuk_fitur(
                kuesioner.mapel_diminati.kode,
                kuesioner.tujuan_belajar,
                skor_map,
            )
            paket_model = self.__muat_model()
            model_dt = paket_model["model"]
            kode_prediksi = str(model_dt.predict(fitur_df)[0]).strip().upper()
            if kode_prediksi not in MAPEL:
                raise ValueError(f"Label keluaran model tidak dikenal: {kode_prediksi}")
            sumber = SumberRekomendasi.MODEL
        except Exception as exc:
            logger.warning("Prediksi model AI gagal (%s), menjalankan aturan fallback BR-11.", exc)
            kode_prediksi = self._fallback(kuesioner, skor_map)
            sumber = SumberRekomendasi.FALLBACK

        mapel_prioritas = Mapel.objects.get(kode=kode_prediksi)
        return Rekomendasi.objects.create(
            siswa=siswa,
            mapel=mapel_prioritas,
            sumber=sumber,
        )

    def susun_alasan_rekomendasi(self, siswa: Pengguna, rekomendasi: Optional[Rekomendasi]) -> str:
        """+ Public: Menyusun penjelasan singkat alasan pemilihan mapel prioritas untuk dasbor siswa (UC-17)."""
        if rekomendasi is None:
            return "Lengkapi kuesioner minat dan tes diagnostik untuk melihat alasan rekomendasi."

        kuesioner = KuesionerMinat.objects.filter(siswa=siswa).select_related("mapel_diminati").first()
        skor_map = self.ambil_skor_diagnostik_semua(siswa)
        kode_rek = rekomendasi.mapel.kode
        skor_rek = skor_map.get(kode_rek)
        label_tujuan = (
            TujuanBelajar(kuesioner.tujuan_belajar).label
            if kuesioner and kuesioner.tujuan_belajar in TujuanBelajar.values
            else "target belajarmu"
        )

        if kuesioner and kuesioner.mapel_diminati_id == rekomendasi.mapel_id:
            if skor_rek is not None:
                return (
                    f"{rekomendasi.mapel.nama} adalah mata pelajaran pilihan minatmu untuk {label_tujuan} "
                    f"(skor diagnostik awal {skor_rek:.0f}/100)."
                )
            return f"Dipilih sesuai minat utamamu pada {rekomendasi.mapel.nama} untuk {label_tujuan}."

        if skor_rek is not None:
            return (
                f"Skor diagnostik awal {rekomendasi.mapel.nama} ({skor_rek:.0f}/100) memerlukan penguatan "
                f"terlebih dahulu guna mendukung target {label_tujuan}."
            )
        return f"Disarankan sebagai prioritas awal menuju target {label_tujuan}."

    def _fallback(self, kuesioner: KuesionerMinat, skor: dict[str, float]) -> str:
        """# Protected: Menjalankan aturan fallback BR-11 (skor terendah; seri/kosong -> mapel diminati)."""
        kode_diminati = kuesioner.mapel_diminati.kode
        if not skor or len(skor) < len(MAPEL):
            return kode_diminati

        nilai_terendah = min(skor.values())
        kandidat_terendah = [kode for kode in MAPEL if kode in skor and skor[kode] == nilai_terendah]
        if kode_diminati in kandidat_terendah:
            return kode_diminati
        return kandidat_terendah[0]

    def __muat_model(self) -> dict:
        """- Private: Memuat artefak joblib sekali ke dalam memori dan memverifikasi kesesuaian 25 kolom."""
        cls = self.__class__
        if cls._CACHE_MODEL_GLOBAL is not None and cls._JALUR_TERMUAT == self.__jalur_model:
            if not self.__jalur_model.exists():
                cls.reset_cache_model()
                raise FileNotFoundError(f"Artefak model tidak ditemukan: {self.__jalur_model}")
            return cls._CACHE_MODEL_GLOBAL

        if not self.__jalur_model.exists():
            raise FileNotFoundError(f"Artefak model tidak ditemukan: {self.__jalur_model}")

        muatan = joblib.load(self.__jalur_model)
        if not isinstance(muatan, dict) or "model" not in muatan or "kolom" not in muatan:
            raise ValueError("Struktur berkas joblib tidak sesuai spesifikasi DPPL.")
        if list(muatan["kolom"]) != list(URUTAN_KOLOM_FITUR):
            raise ValueError("Urutan kolom fitur model berbeda dari definisi runtime.")

        cls._CACHE_MODEL_GLOBAL = muatan
        cls._JALUR_TERMUAT = self.__jalur_model
        return muatan
