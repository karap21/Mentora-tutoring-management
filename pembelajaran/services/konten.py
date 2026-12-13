"""
Modul: pembelajaran/services/konten.py
Deskripsi: Kelas layanan (`<<control>>`) untuk validasi akses materi berdasarkan
           langganan aktif (BR-13, FR-17), pencatatan penyelesaian materi, pengunggahan
           berkas tugas aman (<= 10 MB, anti-path-traversal), serta pengelolaan modul,
           materi, tugas, dan kuis oleh Admin (UC-10, UC-11).
Keterunutan:
- SKPL: FR-15 s.d. FR-19, UC-10 s.d. UC-13, BR-13.
- Materi IMPAL #9 (Defensive Programming: Validasi Ekstensi, Ukuran, & Header File).
"""

import os
from pathlib import Path
from typing import Optional
import uuid
from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from akun.models import Pengguna
from langganan.models import Langganan
from pembelajaran.models import (
    JenisKuis,
    Kuis,
    Mapel,
    Materi,
    Modul,
    PengumpulanTugas,
    PilihanJawaban,
    ProgresMateri,
    Soal,
    TipeMateri,
    TipeSoal,
    Tugas,
)
from pembelajaran.services.achievement import AchievementService


class KontenPembelajaranService:
    """Layanan terpusat akses belajar siswa, unggah tugas, dan manajemen konten Admin."""

    EKSTENSI_TUGAS_VALID = (".pdf", ".docx", ".jpg", ".jpeg", ".png")
    EKSTENSI_GAMBAR_VALID = (".jpg", ".jpeg", ".png")

    def __init__(self) -> None:
        """Menginisialisasi batas ukuran berkas maksimum (10 MB) dari pengaturan aplikasi."""
        self.__maks_ukuran_bytes: int = int(
            getattr(settings, "MAKS_UKURAN_UNGGAH_BYTES", 10 * 1024 * 1024)
        )

    def ambil_id_mapel_aktif(self, siswa: Pengguna) -> set[int]:
        """+ Public: Mengembalikan himpunan ID `Mapel` dari seluruh langganan aktif siswa saat ini (BR-13)."""
        hari_ini = timezone.localdate()
        id_paket_aktif = Langganan.objects.filter(
            siswa=siswa,
            mulai__lte=hari_ini,
            berakhir__gte=hari_ini,
        ).values_list("paket_id", flat=True)
        return set(
            Mapel.objects.filter(paketmapel__paket_id__in=id_paket_aktif).values_list("id", flat=True)
        )

    def siswa_punya_akses_mapel(self, siswa: Pengguna, mapel: Mapel) -> bool:
        """+ Public: Memeriksa apakah mata pelajaran termasuk dalam langganan aktif siswa (FR-17)."""
        return mapel.id in self.ambil_id_mapel_aktif(siswa)

    @transaction.atomic
    def tandai_materi_selesai(self, siswa: Pengguna, materi: Materi) -> ProgresMateri:
        """+ Public: Mencatat penyelesaian materi dan memeriksa syarat achievement siswa (UC-12)."""
        progres, _ = ProgresMateri.objects.get_or_create(siswa=siswa, materi=materi)
        AchievementService().periksa(siswa)
        return progres

    @transaction.atomic
    def unggah_file_tugas(self, siswa: Pengguna, tugas: Tugas, berkas_unggah) -> PengumpulanTugas:
        """+ Public: Memvalidasi berkas tugas (PDF/DOCX/JPG/PNG <= 10 MB), menyimpan aman, & cek tenggat (UC-13)."""
        rel_path = self._simpan_berkas_aman(
            berkas_unggah=berkas_unggah,
            subdirektori="tugas",
            ekstensi_diizinkan=self.EKSTENSI_TUGAS_VALID,
            label_jenis="File tugas",
        )
        sekarang = timezone.now()
        tenggat = (
            timezone.make_aware(tugas.tenggat)
            if timezone.is_naive(tugas.tenggat)
            else tugas.tenggat
        )
        terlambat = sekarang > tenggat
        return PengumpulanTugas.objects.create(
            tugas=tugas,
            siswa=siswa,
            file=rel_path,
            dikumpulkan_pada=sekarang,
            terlambat=terlambat,
        )

    @transaction.atomic
    def simpan_modul(self, mapel: Mapel, judul: str, level: str, urutan: int) -> Modul:
        """+ Public: Membuat modul pembelajaran baru pada mata pelajaran terpilih (UC-10)."""
        judul_bersih = (judul or "").strip()
        if not judul_bersih:
            raise ValidationError("Judul modul wajib diisi.")
        if level not in ("dasar", "lanjutan"):
            raise ValidationError("Level modul harus berupa dasar atau lanjutan.")
        if urutan < 1:
            raise ValidationError("Urutan modul minimal bernilai 1.")
        return Modul.objects.create(mapel=mapel, judul=judul_bersih, level=level, urutan=urutan)

    @transaction.atomic
    def simpan_materi(
        self,
        modul: Modul,
        judul: str,
        tipe: str,
        urutan: int,
        konten_teks: str = "",
        berkas_pdf=None,
        berkas_gambar=None,
    ) -> Materi:
        """+ Public: Menambahkan materi teks/gambar atau berkas PDF ke dalam modul (UC-10)."""
        judul_bersih = (judul or "").strip()
        if not judul_bersih:
            raise ValidationError("Judul materi wajib diisi.")
        if tipe not in TipeMateri.values:
            raise ValidationError("Tipe materi harus berupa teks atau pdf.")
        if urutan < 1:
            raise ValidationError("Urutan materi minimal bernilai 1.")

        jalur_pdf: Optional[str] = None
        jalur_gambar: Optional[str] = None

        if tipe == TipeMateri.PDF:
            if berkas_pdf is None:
                raise ValidationError("Berkas PDF wajib diunggah untuk materi bertipe PDF.")
            jalur_pdf = self._simpan_berkas_aman(berkas_pdf, "materi", (".pdf",), "Materi PDF")
        else:
            if not (konten_teks or "").strip():
                raise ValidationError("Isi bacaan teks wajib diisi untuk materi bertipe teks.")
            if berkas_gambar is not None:
                jalur_gambar = self._simpan_berkas_aman(
                    berkas_gambar,
                    "materi/gambar",
                    self.EKSTENSI_GAMBAR_VALID,
                    "Gambar materi",
                )

        return Materi.objects.create(
            modul=modul,
            judul=judul_bersih,
            tipe=tipe,
            konten_teks=(konten_teks or "").strip() or None,
            file_pdf=jalur_pdf,
            gambar=jalur_gambar,
            urutan=urutan,
        )

    @transaction.atomic
    def simpan_tugas(self, modul: Modul, judul: str, deskripsi: str, tenggat) -> Tugas:
        """+ Public: Menambahkan instruksi tugas mandiri baru pada suatu modul."""
        judul_bersih = (judul or "").strip()
        deskripsi_bersih = (deskripsi or "").strip()
        if not judul_bersih or not deskripsi_bersih:
            raise ValidationError("Judul dan deskripsi tugas wajib diisi.")
        if tenggat is not None and timezone.is_naive(tenggat):
            tenggat = timezone.make_aware(tenggat)
        return Tugas.objects.create(
            modul=modul,
            judul=judul_bersih,
            deskripsi=deskripsi_bersih,
            tenggat=tenggat,
        )

    @transaction.atomic
    def tambah_soal_kuis(
        self,
        kuis: Kuis,
        tipe: str,
        pertanyaan: str,
        bobot: int,
        urutan: int,
        opsi_pg: Optional[list[tuple[str, bool]]] = None,
        kunci_isian: str = "",
    ) -> Soal:
        """+ Public: Menambahkan butir soal ke dalam kuis sesuai aturan validasi UC-11."""
        tanya_bersih = (pertanyaan or "").strip()
        if not tanya_bersih:
            raise ValidationError("Pertanyaan soal wajib diisi.")
        if tipe not in TipeSoal.values:
            raise ValidationError("Tipe soal tidak valid.")
        if kuis.jenis == JenisKuis.DIAGNOSTIK and tipe != TipeSoal.PILIHAN_GANDA:
            raise ValidationError("Kuis Diagnostik hanya boleh berisi soal Pilihan Ganda (UC-11).")
        if bobot <= 0:
            raise ValidationError("Bobot poin soal harus lebih dari 0.")

        if tipe == TipeSoal.PILIHAN_GANDA:
            daftar_opsi = [(teks.strip(), bool(benar)) for teks, benar in (opsi_pg or []) if teks and teks.strip()]
            if len(daftar_opsi) != 4:
                raise ValidationError("Soal pilihan ganda wajib memiliki tepat 4 opsi jawaban.")
            jumlah_benar = sum(1 for _, benar in daftar_opsi if benar)
            if jumlah_benar != 1:
                raise ValidationError("Soal pilihan ganda wajib memiliki tepat 1 jawaban benar.")
        elif tipe == TipeSoal.ISIAN:
            if not (kunci_isian or "").strip():
                raise ValidationError("Kunci jawaban teks wajib diisi untuk soal isian singkat.")

        soal_baru = Soal.objects.create(
            kuis=kuis,
            tipe=tipe,
            pertanyaan=tanya_bersih,
            kunci_isian=(kunci_isian or "").strip() if tipe == TipeSoal.ISIAN else None,
            bobot=bobot,
            urutan=urutan,
        )
        if tipe == TipeSoal.PILIHAN_GANDA and opsi_pg:
            for teks_opsi, adalah_benar in opsi_pg:
                PilihanJawaban.objects.create(
                    soal=soal_baru,
                    teks=teks_opsi.strip(),
                    benar=bool(adalah_benar),
                )
        return soal_baru

    def _hapus_berkas_media_aman(self, rel_path: str) -> None:
        """Menghapus berkas fisik di bawah MEDIA_ROOT secara aman (anti-path-traversal)."""
        if not rel_path:
            return
        media_root = Path(settings.MEDIA_ROOT).resolve()
        target = (media_root / rel_path).resolve()
        if media_root in target.parents and target.is_file():
            target.unlink(missing_ok=True)

    @transaction.atomic
    def hapus_materi(self, materi: Materi) -> str:
        """+ Public: Menghapus materi pembelajaran dari modul terkait (UC-10) beserta berkas PDF-nya."""
        judul = materi.judul
        rel_pdf = materi.file_pdf
        materi.delete()
        if rel_pdf:
            transaction.on_commit(lambda p=rel_pdf: self._hapus_berkas_media_aman(p))
        return judul

    @transaction.atomic
    def hapus_tugas(self, tugas: Tugas) -> str:
        """+ Public: Menghapus instruksi tugas mandiri dari modul terkait (UC-10) beserta berkas pengumpulannya."""
        judul = tugas.judul
        daftar_berkas = list(tugas.pengumpulan.values_list("file", flat=True))
        tugas.delete()
        if daftar_berkas:
            transaction.on_commit(
                lambda berkas_list=daftar_berkas: [self._hapus_berkas_media_aman(p) for p in berkas_list]
            )
        return judul

    @transaction.atomic
    def hapus_soal(self, soal: Soal) -> int:
        """+ Public: Menghapus butir soal dari bank soal kuis terkait (UC-11)."""
        urutan = soal.urutan
        soal.delete()
        return urutan

    def _simpan_berkas_aman(
        self,
        berkas_unggah,
        subdirektori: str,
        ekstensi_diizinkan: tuple[str, ...],
        label_jenis: str,
    ) -> str:
        """# Protected: Memvalidasi ukuran, ekstensi, path traversal, dan magic bytes lalu menyimpan berkas."""
        if berkas_unggah is None:
            raise ValidationError(f"{label_jenis} wajib dipilih.")

        nama_asli = os.path.basename(getattr(berkas_unggah, "name", "") or "")
        _, ekstensi = os.path.splitext(nama_asli.lower())
        if ekstensi not in ekstensi_diizinkan:
            daftar_str = ", ".join(e.upper().lstrip(".") for e in ekstensi_diizinkan)
            raise ValidationError(f"{label_jenis} harus berformat {daftar_str}.")

        ukuran = int(getattr(berkas_unggah, "size", 0) or 0)
        if ukuran <= 0:
            raise ValidationError(f"{label_jenis} tidak boleh kosong.")
        if ukuran > self.__maks_ukuran_bytes:
            raise ValidationError(f"Ukuran {label_jenis.lower()} melebihi batas maksimum 10 MB.")

        kepala_bytes = berkas_unggah.read(8)
        berkas_unggah.seek(0)
        self.__validasi_signature_berkas(ekstensi, kepala_bytes, label_jenis)

        kode_unik = uuid.uuid4().hex[:12]
        dasar_aman = "".join(ch for ch in os.path.splitext(nama_asli)[0] if ch.isalnum() or ch in ("-", "_"))[:40] or "berkas"
        rel_path = f"{subdirektori}/{kode_unik}_{dasar_aman}{ekstensi}"
        full_path = Path(settings.MEDIA_ROOT) / rel_path
        full_path.parent.mkdir(parents=True, exist_ok=True)

        with open(full_path, "wb") as tujuan:
            if hasattr(berkas_unggah, "chunks"):
                for potongan in berkas_unggah.chunks():
                    tujuan.write(potongan)
            else:
                tujuan.write(berkas_unggah.read())
        return rel_path

    @staticmethod
    def __validasi_signature_berkas(ekstensi: str, kepala: bytes, label_jenis: str) -> None:
        """- Private: Memverifikasi header biner dasar (magic bytes) guna mencegah pemalsuan ekstensi."""
        if ekstensi == ".pdf" and not kepala.startswith(b"%PDF"):
            raise ValidationError(f"{label_jenis} bukan dokumen PDF yang valid.")
        if ekstensi == ".png" and not kepala.startswith(b"\x89PNG"):
            raise ValidationError(f"{label_jenis} bukan gambar PNG yang valid.")
        if ekstensi in (".jpg", ".jpeg") and not kepala.startswith(b"\xff\xd8\xff"):
            raise ValidationError(f"{label_jenis} bukan gambar JPG yang valid.")
        if ekstensi == ".docx" and not kepala.startswith(b"PK\x03\x04"):
            raise ValidationError(f"{label_jenis} bukan dokumen DOCX yang valid.")
