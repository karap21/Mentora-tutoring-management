"""
Modul: notifikasi/models.py
Deskripsi: Definisi entitas pemberitahuan dalam aplikasi (`Notifikasi`) dan catatan
           pengiriman laporan email dua mingguan ke orang tua (`LogEmailProgres`).
Keterunutan:
- SKPL: FR-28, FR-29, UC-18, BR-12.
- DPPL Bab 3.2: Tabel 25 (`notifikasi_notifikasi`), Tabel 26 (`notifikasi_logemailprogres`).
"""

from django.db import models
from django.utils import timezone


class StatusEmailProgres(models.TextChoices):
    """Enumerasi hasil pengiriman email laporan berkala (`<<enumerate>>`)."""

    TERKIRIM = "terkirim", "Terkirim"
    GAGAL = "gagal", "Gagal"


class Notifikasi(models.Model):
    """Tabel 25: `notifikasi_notifikasi` — Pemberitahuan in-app saat nilai keluar atau tugas dinilai."""

    pengguna = models.ForeignKey(
        "akun.Pengguna",
        on_delete=models.CASCADE,
        related_name="notifikasi",
    )
    judul = models.CharField(max_length=255)
    pesan = models.TextField()
    tautan = models.CharField(max_length=255, null=True, blank=True)
    dibaca = models.BooleanField(default=False)
    dibuat_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "notifikasi_notifikasi"
        ordering = ["-dibuat_pada", "-id"]

    def __str__(self) -> str:
        """Representasi judul notifikasi pengguna."""
        return f"{self.pengguna.nama}: {self.judul}"

    def tandai_dibaca(self) -> None:
        """Mengubah status notifikasi menjadi sudah dibaca dan menyimpannya ke database."""
        if not self.dibaca:
            self.dibaca = True
            self.save(update_fields=["dibaca"])


class LogEmailProgres(models.Model):
    """Tabel 26: `notifikasi_logemailprogres` — Catatan periode pengiriman email progres 14 hari."""

    siswa = models.ForeignKey(
        "akun.Pengguna",
        on_delete=models.CASCADE,
        related_name="log_email_progres",
    )
    periode_mulai = models.DateField()
    periode_akhir = models.DateField()
    status = models.CharField(max_length=50, choices=StatusEmailProgres.choices)
    dikirim_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "notifikasi_logemailprogres"
        ordering = ["-dikirim_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["terkirim", "gagal"]),
                name="notifikasi_logemailprogres_status_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi log email progres siswa."""
        return f"{self.siswa.nama} ({self.periode_mulai} s.d. {self.periode_akhir}) - {self.status}"
