"""
Modul: pembelajaran/services/adaptive.py
Deskripsi: Kelas layanan (`<<control>>`) untuk memeriksa syarat pembukaan kunci (unlock)
           modul level lanjutan secara adaptif berdasarkan skor pretest >= 85 (BR-08)
           atau kelulusan seluruh kuis latihan modul dasar >= 75 (BR-09).
Keterunutan:
- SKPL: FR-26, UC-08, UC-12, UC-13, BR-08, BR-09.
- DPPL Bab 4.1 (`AdaptivePathService`).
"""

from decimal import Decimal
from typing import Optional
from django.conf import settings
from django.db import transaction
from django.db.models import Max

from akun.models import Pengguna
from pembelajaran.models import (
    AksesModul,
    JenisKuis,
    Kuis,
    LevelModul,
    Mapel,
    Modul,
    PercobaanKuis,
    SumberAksesModul,
)
from pembelajaran.services.achievement import AchievementService


class AdaptivePathService:
    """Layanan pembuka kunci (unlock) modul lanjutan secara adaptif (BR-08, BR-09)."""

    def __init__(self) -> None:
        """Menginisialisasi ambang batas pretest dan kuis dasar dari konfigurasi aplikasi."""
        self.__ambang_pretest: Decimal = Decimal(str(getattr(settings, "AMBANG_PRETEST", 85)))
        self.__ambang_kuis_dasar: Decimal = Decimal(str(getattr(settings, "AMBANG_KUIS_DASAR", 75)))

    @transaction.atomic
    def cek_unlock(self, siswa: Pengguna, mapel: Mapel) -> bool:
        """+ Public: Memeriksa syarat BR-08 & BR-09 lalu membuka modul lanjutan bila terpenuhi."""
        modul_lanjutan = Modul.objects.filter(mapel=mapel, level=LevelModul.LANJUTAN)
        if not modul_lanjutan.exists():
            return False

        jumlah_terbuka = AksesModul.objects.filter(siswa=siswa, modul__in=modul_lanjutan).count()
        if jumlah_terbuka >= modul_lanjutan.count():
            return False

        skor_pretest = self.__ambil_skor_diagnostik(siswa, mapel)
        if skor_pretest is not None and skor_pretest >= self.__ambang_pretest:
            self._buka(siswa, modul_lanjutan, SumberAksesModul.PRETEST)
            return True

        kuis_dasar_qs = Kuis.objects.filter(
            modul__mapel=mapel,
            modul__level=LevelModul.DASAR,
            jenis=JenisKuis.LATIHAN,
        )
        if not kuis_dasar_qs.exists():
            return False

        for kuis_item in kuis_dasar_qs:
            skor_terbaik = (
                PercobaanKuis.objects.filter(siswa=siswa, kuis=kuis_item)
                .aggregate(maks=Max("skor_otomatis"))
                .get("maks")
            )
            if skor_terbaik is None or Decimal(str(skor_terbaik)) < self.__ambang_kuis_dasar:
                return False

        self._buka(siswa, modul_lanjutan, SumberAksesModul.KUIS_DASAR)
        return True

    def _buka(self, siswa: Pengguna, modul_qs, sumber: str) -> None:
        """# Protected: Mencatat akses modul lanjutan ke `pembelajaran_aksesmodul` & periksa achievement."""
        for mod in modul_qs:
            AksesModul.objects.get_or_create(
                siswa=siswa,
                modul=mod,
                defaults={"sumber": sumber},
            )
        AchievementService().periksa(siswa)

    def __ambil_skor_diagnostik(self, siswa: Pengguna, mapel: Mapel) -> Optional[Decimal]:
        """- Private: Mengambil skor tes diagnostik siswa pada mata pelajaran terkait."""
        percobaan = (
            PercobaanKuis.objects.filter(
                siswa=siswa,
                kuis__mapel=mapel,
                kuis__jenis=JenisKuis.DIAGNOSTIK,
            )
            .order_by("-dikumpulkan_pada", "-id")
            .first()
        )
        if percobaan is None or percobaan.skor_otomatis is None:
            return None
        return Decimal(str(percobaan.skor_otomatis))
