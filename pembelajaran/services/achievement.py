"""
Modul: pembelajaran/services/achievement.py
Deskripsi: Kelas layanan (`<<control>>`) untuk memeriksa syarat pencapaian belajar
           dan memberikan 4 lencana achievement resmi SKPL UC-15 kepada siswa.
Keterunutan:
- SKPL: FR-23, UC-12, UC-13, UC-15.
- DPPL Bab 2.4 & Bab 6 (`AchievementService`).
"""

from decimal import Decimal
from typing import Optional
from django.db import transaction

from akun.models import Pengguna
from pembelajaran.models import (
    Achievement,
    AchievementSiswa,
    AksesModul,
    PercobaanKuis,
    ProgresMateri,
)


class AchievementService:
    """Layanan pemeriksa dan pemberi penghargaan belajar siswa (FR-23, UC-15)."""

    DEFINISI_AWAL = [
        ("ACH-01", "Langkah Pertama", "Menyelesaikan materi pertama."),
        ("ACH-02", "Naik Level", "Membuka modul lanjutan pertama."),
        ("ACH-03", "Nilai Sempurna", "Skor otomatis 100 di satu kuis."),
        ("ACH-04", "Rajin Belajar", "Menyelesaikan 10 materi."),
    ]
    TARGET_RAJIN_BELAJAR: int = 10
    SKOR_SEMPURNA: Decimal = Decimal("100.00")

    def pastikan_master_achievement(self) -> None:
        """Memastikan keempat baris master achievement awal tersedia di database."""
        for kode, nama, deskripsi in self.DEFINISI_AWAL:
            Achievement.objects.get_or_create(
                kode=kode,
                defaults={"nama": nama, "deskripsi": deskripsi},
            )

    @transaction.atomic
    def periksa(self, siswa: Pengguna) -> list[Achievement]:
        """+ Public: Memeriksa keempat syarat achievement dan memberikan yang belum diraih."""
        if siswa is None or not siswa.adalah_siswa():
            return []

        self.pastikan_master_achievement()
        baru_diraih: list[Achievement] = []

        jumlah_materi = ProgresMateri.objects.filter(siswa=siswa).count()
        punya_unlock = AksesModul.objects.filter(siswa=siswa).exists()
        punya_seratus = PercobaanKuis.objects.filter(
            siswa=siswa,
            skor_otomatis__gte=self.SKOR_SEMPURNA,
        ).exists()

        syarat_map = [
            ("ACH-01", jumlah_materi >= 1),
            ("ACH-02", punya_unlock),
            ("ACH-03", punya_seratus),
            ("ACH-04", jumlah_materi >= self.TARGET_RAJIN_BELAJAR),
        ]
        for kode_ach, terpenuhi in syarat_map:
            if terpenuhi:
                catatan = self._beri_achievement(siswa, kode_ach)
                if catatan is not None:
                    baru_diraih.append(catatan.achievement)

        return baru_diraih

    def _beri_achievement(self, siswa: Pengguna, kode: str) -> Optional[AchievementSiswa]:
        """# Protected: Menyimpan pencapaian baru ke `pembelajaran_achievementsiswa` bila belum ada."""
        ach_obj = Achievement.objects.filter(kode=kode).first()
        if ach_obj is None:
            return None
        catatan, dibuat = AchievementSiswa.objects.get_or_create(
            siswa=siswa,
            achievement=ach_obj,
        )
        return catatan if dibuat else None
