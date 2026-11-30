"""
Modul: rekomendasi/models.py
Deskripsi: Definisi entitas pemetaan kuesioner minat belajar (`KuesionerMinat`)
           dan hasil rekomendasi mata pelajaran prioritas (`Rekomendasi`).
Keterunutan:
- SKPL: FR-04, FR-24, FR-25, FR-27, UC-03, UC-17, BR-11, AI-01 s.d. AI-09.
- DPPL Bab 3.2: Tabel 23 (`rekomendasi_kuesionerminat`), Tabel 24 (`rekomendasi_rekomendasi`).
"""

from django.db import models
from django.utils import timezone


class TujuanBelajar(models.TextChoices):
    """Enumerasi fokus tujuan belajar siswa SMA (`<<enumerate>>`)."""

    UTBK = "utbk", "Persiapan UTBK-SNBT"
    RAPOR = "rapor", "Meningkatkan Nilai Rapor"
    OLIMPIADE = "olimpiade", "Olimpiade dan Lomba"


class SumberRekomendasi(models.TextChoices):
    """Enumerasi sumber penentuan rekomendasi mapel prioritas (`<<enumerate>>`)."""

    MODEL = "model", "Model Decision Tree"
    FALLBACK = "fallback", "Aturan Fallback (BR-11)"


class KuesionerMinat(models.Model):
    """Tabel 23: `rekomendasi_kuesionerminat` — Riwayat isian minat mapel dan tujuan belajar siswa."""

    siswa = models.ForeignKey(
        "akun.Pengguna",
        on_delete=models.CASCADE,
        related_name="kuesioner_minat",
    )
    mapel_diminati = models.ForeignKey("pembelajaran.Mapel", on_delete=models.PROTECT)
    tujuan_belajar = models.CharField(max_length=50, choices=TujuanBelajar.choices)
    diisi_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "rekomendasi_kuesionerminat"
        ordering = ["-diisi_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tujuan_belajar__in=["utbk", "rapor", "olimpiade"]),
                name="rekomendasi_kuesioner_tujuan_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi isian kuesioner minat siswa."""
        return f"{self.siswa.nama} - {self.mapel_diminati.kode} ({self.tujuan_belajar})"


class Rekomendasi(models.Model):
    """Tabel 24: `rekomendasi_rekomendasi` — Hasil prediksi mata pelajaran prioritas beserta sumbernya."""

    siswa = models.ForeignKey(
        "akun.Pengguna",
        on_delete=models.CASCADE,
        related_name="rekomendasi",
    )
    mapel = models.ForeignKey("pembelajaran.Mapel", on_delete=models.PROTECT)
    sumber = models.CharField(max_length=50, choices=SumberRekomendasi.choices)
    dibuat_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "rekomendasi_rekomendasi"
        ordering = ["-dibuat_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(sumber__in=["model", "fallback"]),
                name="rekomendasi_rekomendasi_sumber_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi rekomendasi mapel untuk siswa."""
        return f"{self.siswa.nama} -> {self.mapel.kode} ({self.sumber})"
