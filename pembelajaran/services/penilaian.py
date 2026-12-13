"""
Modul: pembelajaran/services/penilaian.py
Deskripsi: Kelas layanan (`<<control>>`) untuk pengumpulan kuis, penilaian otomatis
           pilihan ganda dan isian singkat (BR-15), perhitungan skor akhir (BR-16),
           serta penilaian manual esai dan tugas oleh Guru Pengampu (UC-14, FR-20, FR-29).
Keterunutan:
- SKPL: FR-05, FR-18, FR-20, FR-29, UC-03, UC-13, UC-14, BR-14 s.d. BR-16.
- DPPL Bab 4.1 & Bab 4.2 (`PenilaianService`, Sequence Diagram UC-13).
"""

from decimal import Decimal, ROUND_HALF_UP
from django.core.exceptions import PermissionDenied, ValidationError
from django.db import transaction
from django.utils import timezone

from akun.models import GuruMapel, Pengguna
from notifikasi.services.laporan import LaporanProgresService
from pembelajaran.models import (
    JenisKuis,
    JawabanSiswa,
    Kuis,
    PengumpulanTugas,
    PercobaanKuis,
    PilihanJawaban,
    StatusPercobaan,
    TipeSoal,
)


class PenilaianService:
    """Layanan penilaian otomatis pilihan ganda/isian serta penilaian esai/tugas oleh guru."""

    SKOR_TUGAS_MIN: int = 0
    SKOR_TUGAS_MAKS: int = 100

    @transaction.atomic
    def kumpulkan_kuis(self, siswa: Pengguna, kuis: Kuis, jawaban_input: dict) -> PercobaanKuis:
        """+ Public: Menyimpan PercobaanKuis & JawabanSiswa semua soal (termasuk kosong) lalu menilai otomatis."""
        if kuis.jenis == JenisKuis.DIAGNOSTIK:
            Pengguna.objects.select_for_update().get(pk=siswa.pk)
            sudah_pernah = PercobaanKuis.objects.filter(siswa=siswa, kuis=kuis).exists()
            if sudah_pernah:
                raise ValidationError("Tes diagnostik untuk mata pelajaran ini hanya dapat dikerjakan satu kali (BR-14).")

        daftar_soal = list(kuis.soal.prefetch_related("pilihan").order_by("urutan", "id"))
        if not daftar_soal:
            raise ValidationError("Kuis ini belum memiliki butir soal.")

        percobaan = PercobaanKuis.objects.create(
            siswa=siswa,
            kuis=kuis,
            status=StatusPercobaan.SELESAI,
        )
        for soal in daftar_soal:
            nilai_mentah = jawaban_input.get(str(soal.id), jawaban_input.get(soal.id))
            pilihan_obj = None
            teks_jawaban = None

            if soal.tipe == TipeSoal.PILIHAN_GANDA and nilai_mentah not in (None, ""):
                try:
                    id_pilihan = int(nilai_mentah)
                    pilihan_obj = PilihanJawaban.objects.filter(id=id_pilihan, soal=soal).first()
                except (TypeError, ValueError):
                    pilihan_obj = None
            elif soal.tipe in (TipeSoal.ISIAN, TipeSoal.ESAI) and nilai_mentah is not None:
                teks_jawaban = str(nilai_mentah).strip()

            JawabanSiswa.objects.create(
                percobaan=percobaan,
                soal=soal,
                pilihan=pilihan_obj,
                jawaban_teks=teks_jawaban,
                poin=None,
            )

        self.nilai_otomatis(percobaan)
        return percobaan

    @transaction.atomic
    def nilai_otomatis(self, percobaan: PercobaanKuis) -> None:
        """+ Public: Menghitung skor otomatis dari soal PG dan isian tanpa peka huruf besar/spasi (BR-15)."""
        total_poin = Decimal("0.00")
        total_bobot = Decimal("0.00")

        daftar_jawaban = percobaan.jawaban.select_related("soal", "pilihan").all()
        for jwb in daftar_jawaban:
            bobot_soal = Decimal(str(jwb.soal.bobot))
            if jwb.soal.tipe == TipeSoal.PILIHAN_GANDA:
                benar = bool(jwb.pilihan and jwb.pilihan.benar)
                jwb.poin = bobot_soal if benar else Decimal("0.00")
            elif jwb.soal.tipe == TipeSoal.ISIAN:
                isian_siswa = (jwb.jawaban_teks or "").strip().lower()
                kunci = (jwb.soal.kunci_isian or "").strip().lower()
                jwb.poin = bobot_soal if (kunci and isian_siswa == kunci) else Decimal("0.00")
            else:
                continue

            jwb.save(update_fields=["poin"])
            total_poin += jwb.poin
            total_bobot += bobot_soal

        if total_bobot > Decimal("0.00"):
            rasio = (total_poin / total_bobot) * Decimal("100.00")
            percobaan.skor_otomatis = rasio.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        else:
            percobaan.skor_otomatis = Decimal("0.00")

        self.perbarui_skor_akhir(percobaan)

    def perbarui_skor_akhir(self, percobaan: PercobaanKuis) -> None:
        """+ Public: Menghitung skor akhir kuis setelah seluruh soal esai selesai dinilai (BR-16)."""
        semua_jawaban = list(percobaan.jawaban.select_related("soal").all())
        if any(j.poin is None for j in semua_jawaban):
            percobaan.status = StatusPercobaan.MENUNGGU_PENILAIAN
            percobaan.skor_akhir = None
        else:
            total_bobot = sum((Decimal(str(j.soal.bobot)) for j in semua_jawaban), Decimal("0.00"))
            if total_bobot > Decimal("0.00"):
                total_poin = sum((Decimal(str(j.poin)) for j in semua_jawaban), Decimal("0.00"))
                skor = (total_poin / total_bobot) * Decimal("100.00")
                percobaan.skor_akhir = skor.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            else:
                percobaan.skor_akhir = Decimal("0.00")
            percobaan.status = StatusPercobaan.SELESAI
        percobaan.save(update_fields=["skor_otomatis", "skor_akhir", "status"])

    @transaction.atomic
    def simpan_nilai_esai(
        self,
        jawaban: JawabanSiswa,
        guru: Pengguna,
        poin: Decimal,
        catatan: str,
    ) -> None:
        """+ Public: Menyimpan nilai esai (0 s.d. bobot soal) oleh guru, hitung skor akhir, & kirim notifikasi."""
        mapel_soal = jawaban.percobaan.kuis.mapel
        self._pastikan_guru_mengampu_mapel(guru, mapel_soal.id)

        poin_dec = Decimal(str(poin))
        bobot_maks = Decimal(str(jawaban.soal.bobot))
        if poin_dec < Decimal("0.00") or poin_dec > bobot_maks:
            raise ValidationError(f"Nilai esai harus berada di rentang 0 sampai {jawaban.soal.bobot}.")

        jawaban.poin = poin_dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        jawaban.catatan_guru = (catatan or "").strip()
        jawaban.dinilai_oleh = guru
        jawaban.dinilai_pada = timezone.now()
        jawaban.save()

        percobaan = PercobaanKuis.objects.select_for_update().get(pk=jawaban.percobaan_id)
        self.perbarui_skor_akhir(percobaan)

        if percobaan.status == StatusPercobaan.SELESAI:
            LaporanProgresService().buat_notifikasi(
                pengguna=percobaan.siswa,
                judul=f"Nilai Kuis {percobaan.kuis.judul} Telah Keluar",
                pesan=f"Guru {guru.nama} telah menilai jawaban esai kamu. Skor akhir: {percobaan.skor_akhir}/100.",
                tautan=f"/belajar/kuis/hasil/{percobaan.id}/",
            )

    @transaction.atomic
    def simpan_nilai_tugas(
        self,
        pengumpulan: PengumpulanTugas,
        guru: Pengguna,
        nilai: int,
        catatan: str,
    ) -> None:
        """+ Public: Menyimpan nilai tugas (0-100) oleh guru pengampu & mengirim notifikasi in-app (UC-14)."""
        mapel_tugas = pengumpulan.tugas.modul.mapel
        self._pastikan_guru_mengampu_mapel(guru, mapel_tugas.id)

        if isinstance(nilai, bool) or not isinstance(nilai, int):
            raise ValidationError("Nilai tugas harus berupa bilangan bulat 0-100.")
        if nilai < self.SKOR_TUGAS_MIN or nilai > self.SKOR_TUGAS_MAKS:
            raise ValidationError("Nilai tugas harus berada di rentang 0 sampai 100.")

        pengumpulan.nilai = nilai
        pengumpulan.catatan = (catatan or "").strip()
        pengumpulan.dinilai_oleh = guru
        pengumpulan.dinilai_pada = timezone.now()
        pengumpulan.save()

        LaporanProgresService().buat_notifikasi(
            pengguna=pengumpulan.siswa,
            judul=f"Tugas {pengumpulan.tugas.judul} Telah Dinilai",
            pesan=f"Guru {guru.nama} memberikan nilai {nilai}/100 pada tugas mandiri kamu.",
            tautan="/siswa/nilai/",
        )

    def _pastikan_guru_mengampu_mapel(self, guru: Pengguna, mapel_id: int) -> None:
        """# Protected: Memastikan guru berwenang menilai jawaban pada mata pelajaran tersebut (UC-14)."""
        if not guru.adalah_guru():
            raise PermissionDenied("Hanya Guru yang berwenang melakukan penilaian.")
        mengampu = GuruMapel.objects.filter(guru=guru, mapel_id=mapel_id).exists()
        if not mengampu:
            raise PermissionDenied("Anda tidak mengampu mata pelajaran ini.")
