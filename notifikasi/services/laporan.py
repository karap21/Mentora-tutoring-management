"""
Modul: notifikasi/services/laporan.py
Deskripsi: Kelas layanan (`<<control>>`) untuk pembuatan notifikasi in-app siswa (FR-29)
           dan pengiriman email laporan progres dua mingguan ke orang tua (FR-28, BR-12).
Keterunutan:
- SKPL: FR-28, FR-29, UC-18, BR-12.
- DPPL Bab 2.4 & Bab 4.1 (`LaporanProgresService`).
"""

from datetime import date, datetime, time, timedelta
import logging
from typing import Optional
from django.conf import settings
from django.core.mail import EmailMessage
from django.utils import timezone

from akun.models import Pengguna, PeranPengguna
from langganan.models import Langganan
from notifikasi.models import LogEmailProgres, Notifikasi, StatusEmailProgres
from pembelajaran.models import PengumpulanTugas, PercobaanKuis, ProgresMateri
from rekomendasi.models import Rekomendasi

logger = logging.getLogger(__name__)


class LaporanProgresService:
    """Layanan pengiriman laporan progres 14 hari ke orang tua dan notifikasi in-app (BR-12)."""

    def __init__(self) -> None:
        """Menginisialisasi interval hari laporan berkala dari konfigurasi aplikasi."""
        self.__interval_hari: int = int(getattr(settings, "INTERVAL_LAPORAN_HARI", 14))

    def buat_notifikasi(
        self,
        pengguna: Pengguna,
        judul: str,
        pesan: str,
        tautan: Optional[str] = None,
    ) -> Notifikasi:
        """+ Public: Membuat notifikasi in-app baru untuk pengguna terkait (FR-29)."""
        return Notifikasi.objects.create(
            pengguna=pengguna,
            judul=(judul or "").strip(),
            pesan=(pesan or "").strip(),
            tautan=tautan,
            dibaca=False,
        )

    def kirim_laporan_dua_mingguan(self, tanggal_acuan: Optional[date] = None) -> int:
        """+ Public: Mengirim email progres 14 hari ke orang tua seluruh siswa berlangganan aktif (BR-12)."""
        akhir_periode = tanggal_acuan or timezone.localdate()
        mulai_periode = akhir_periode - timedelta(days=self.__interval_hari - 1)

        id_siswa_aktif = (
            Langganan.objects.filter(mulai__lte=akhir_periode, berakhir__gte=akhir_periode)
            .values_list("siswa_id", flat=True)
            .distinct()
        )
        daftar_siswa = Pengguna.objects.filter(
            id__in=id_siswa_aktif,
            peran=PeranPengguna.SISWA,
            is_active=True,
        ).select_related("profil_siswa")

        jumlah_terkirim = 0
        for siswa in daftar_siswa:
            sudah_terkirim = LogEmailProgres.objects.filter(
                siswa=siswa,
                periode_mulai=mulai_periode,
                periode_akhir=akhir_periode,
                status=StatusEmailProgres.TERKIRIM,
            ).exists()
            if sudah_terkirim:
                continue

            ringkasan = self._susun_ringkasan_siswa(siswa, mulai_periode, akhir_periode)
            berhasil = self.__kirim_email_ke_orang_tua(siswa, mulai_periode, akhir_periode, ringkasan)
            status_log = StatusEmailProgres.TERKIRIM if berhasil else StatusEmailProgres.GAGAL
            LogEmailProgres.objects.create(
                siswa=siswa,
                periode_mulai=mulai_periode,
                periode_akhir=akhir_periode,
                status=status_log,
            )
            if berhasil:
                jumlah_terkirim += 1

        return jumlah_terkirim

    def _susun_ringkasan_siswa(self, siswa: Pengguna, mulai: date, akhir: date) -> dict:
        """# Protected: Mengambil ringkasan materi selesai, nilai kuis/tugas, dan rekomendasi terbaru."""
        tz_aktif = timezone.get_current_timezone()
        batas_awal = timezone.make_aware(datetime.combine(mulai, time.min), tz_aktif)
        batas_akhir = timezone.make_aware(datetime.combine(akhir, time.max), tz_aktif)

        materi_qs = ProgresMateri.objects.filter(
            siswa=siswa,
            selesai_pada__range=(batas_awal, batas_akhir),
        ).select_related("materi__modul__mapel")

        kuis_qs = PercobaanKuis.objects.filter(
            siswa=siswa,
            kuis__jenis="latihan",
            dikumpulkan_pada__range=(batas_awal, batas_akhir),
        ).select_related("kuis")

        tugas_qs = PengumpulanTugas.objects.filter(
            siswa=siswa,
            dikumpulkan_pada__range=(batas_awal, batas_akhir),
        ).select_related("tugas")

        rekomendasi = Rekomendasi.objects.filter(siswa=siswa).select_related("mapel").first()

        daftar_materi = [f"{pm.materi.modul.mapel.nama}: {pm.materi.judul}" for pm in materi_qs]
        daftar_kuis = [
            f"{pk.kuis.judul} (Skor: {pk.skor_akhir if pk.skor_akhir is not None else pk.skor_otomatis})"
            for pk in kuis_qs
        ]
        daftar_tugas = [
            f"{pt.tugas.judul} (Nilai: {pt.nilai if pt.nilai is not None else 'Menunggu Guru'})"
            for pt in tugas_qs
        ]
        ada_aktivitas = bool(daftar_materi or daftar_kuis or daftar_tugas)

        return {
            "ada_aktivitas": ada_aktivitas,
            "materi_selesai": daftar_materi,
            "nilai_kuis": daftar_kuis,
            "nilai_tugas": daftar_tugas,
            "rekomendasi_mapel": rekomendasi.mapel.nama if rekomendasi else "Belum dipetakan",
        }

    def __kirim_email_ke_orang_tua(self, siswa: Pengguna, mulai: date, akhir: date, ringkasan: dict) -> bool:
        """- Private: Mengirim email laporan progres dua mingguan ke alamat email orang tua siswa."""
        profil = getattr(siswa, "profil_siswa", None)
        email_ortu = profil.email_orang_tua if profil else siswa.email

        if not ringkasan["ada_aktivitas"]:
            bagian_aktivitas = "Keterangan Periode Ini: Belum ada aktivitas pembelajaran yang tercatat.\n"
        else:
            teks_materi = ", ".join(ringkasan["materi_selesai"]) or "-"
            teks_kuis = ", ".join(ringkasan["nilai_kuis"]) or "-"
            teks_tugas = ", ".join(ringkasan["nilai_tugas"]) or "-"
            bagian_aktivitas = (
                f"- Materi Diselesaikan ({len(ringkasan['materi_selesai'])}): {teks_materi}\n"
                f"- Evaluasi Kuis       : {teks_kuis}\n"
                f"- Pengumpulan Tugas   : {teks_tugas}\n"
            )

        isi_email = (
            f"Yth. Orang Tua / Wali dari {siswa.nama},\n\n"
            f"Berikut ringkasan perkembangan belajar putra/putri Anda di Mentora-LMS\n"
            f"untuk periode {mulai.strftime('%d-%m-%Y')} s.d. {akhir.strftime('%d-%m-%Y')}:\n\n"
            f"{bagian_aktivitas}\n"
            f"Rekomendasi Mapel Prioritas Saat Ini: {ringkasan['rekomendasi_mapel']}\n\n"
            "Terima kasih atas pendampingan belajar yang Anda berikan.\n"
            "Salam hangat,\nTim Mentora-LMS"
        )
        try:
            pesan = EmailMessage(
                subject=f"[Mentora-LMS] Laporan Progres Belajar {siswa.nama} ({mulai} s.d. {akhir})",
                body=isi_email,
                from_email=settings.DEFAULT_FROM_EMAIL,
                to=[email_ortu],
            )
            pesan.send(fail_silently=False)
            return True
        except Exception as exc:
            logger.warning("Gagal mengirim email progres siswa %s: %s", siswa.email, exc)
            return False
