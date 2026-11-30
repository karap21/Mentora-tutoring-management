"""
Modul: notifikasi/management/commands/kirim_laporan_progres.py
Deskripsi: Perintah manajemen terjadwal (`python manage.py kirim_laporan_progres`)
           untuk mengirim laporan progres dua mingguan ke email orang tua siswa aktif.
Keterunutan:
- SKPL Bab 2.6, FR-28, UC-18, BR-12.
- DPPL Bab 2.2 & Bab 6 (`kirim_laporan_progres`).
"""

from django.core.management.base import BaseCommand
from notifikasi.services.laporan import LaporanProgresService


class Command(BaseCommand):
    """Perintah CLI untuk memicu pengiriman email progres 14 hari ke orang tua."""

    help = "Mengirim email laporan progres dua mingguan ke orang tua seluruh siswa dengan langganan aktif."

    def handle(self, *args, **options) -> None:
        """Menjalankan `LaporanProgresService.kirim_laporan_dua_mingguan()` dan mencetak jumlah terkirim."""
        layanan = LaporanProgresService()
        terkirim = layanan.kirim_laporan_dua_mingguan()
        self.stdout.write(
            self.style.SUCCESS(f"[OK] Pengiriman laporan progres selesai. Total email terkirim: {terkirim}")
        )
