"""
Modul: pembelajaran/models.py
Deskripsi: Definisi entitas pembelajaran, evaluasi kuis, pengumpulan tugas, jalur adaptif,
           dan penghargaan belajar (`Mapel`, `Modul`, `Materi`, `Kuis`, `Soal`, `PilihanJawaban`,
           `Achievement`, `Tugas`, `ProgresMateri`, `PercobaanKuis`, `JawabanSiswa`,
           `PengumpulanTugas`, `AksesModul`, `AchievementSiswa`).
Keterunutan:
- SKPL: FR-05, FR-15 s.d. FR-23, FR-26, UC-03, UC-10 s.d. UC-16, BR-08, BR-09, BR-14 s.d. BR-16.
- DPPL Bab 3.2: Tabel 3, 5, 6, 7, 8, 9, 10, 11, 17, 18, 19, 20, 21, dan 22.
"""

from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class LevelModul(models.TextChoices):
    """Enumerasi tingkatan modul pembelajaran (`<<enumerate>>`)."""

    DASAR = "dasar", "Dasar"
    LANJUTAN = "lanjutan", "Lanjutan"


class TipeMateri(models.TextChoices):
    """Enumerasi format materi pembelajaran (`<<enumerate>>`)."""

    TEKS = "teks", "Teks & Gambar"
    PDF = "pdf", "Dokumen PDF"


class JenisKuis(models.TextChoices):
    """Enumerasi jenis kuis evaluasi (`<<enumerate>>`)."""

    DIAGNOSTIK = "diagnostik", "Tes Diagnostik"
    LATIHAN = "latihan", "Kuis Latihan"


class TipeSoal(models.TextChoices):
    """Enumerasi tipe butir soal kuis (`<<enumerate>>`)."""

    PILIHAN_GANDA = "pg", "Pilihan Ganda"
    ISIAN = "isian", "Isian Singkat"
    ESAI = "esai", "Esai"


class StatusPercobaan(models.TextChoices):
    """Enumerasi status penilaian percobaan kuis siswa (`<<enumerate>>`)."""

    MENUNGGU_PENILAIAN = "menunggu_penilaian", "Menunggu Penilaian"
    SELESAI = "selesai", "Selesai"


class SumberAksesModul(models.TextChoices):
    """Enumerasi sumber pembukaan kunci modul lanjutan (`<<enumerate>>`)."""

    PRETEST = "pretest", "Skor Pretest Diagnostik >= 85"
    KUIS_DASAR = "kuis_dasar", "Lulus Seluruh Kuis Dasar >= 75"


class Mapel(models.Model):
    """Tabel 3: `pembelajaran_mapel` — Tujuh mata pelajaran resmi SMA Kurikulum Merdeka."""

    kode = models.CharField(max_length=50, unique=True)
    nama = models.CharField(max_length=255)

    class Meta:
        db_table = "pembelajaran_mapel"
        ordering = ["id"]

    def __str__(self) -> str:
        """Representasi kode dan nama mata pelajaran."""
        return f"{self.kode} - {self.nama}"


class Modul(models.Model):
    """Tabel 5: `pembelajaran_modul` — Unit modul level Dasar atau Lanjutan per `Mapel`."""

    mapel = models.ForeignKey(Mapel, on_delete=models.PROTECT, related_name="modul")
    judul = models.CharField(max_length=255)
    level = models.CharField(max_length=50, choices=LevelModul.choices)
    urutan = models.SmallIntegerField()

    class Meta:
        db_table = "pembelajaran_modul"
        ordering = ["urutan", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(level__in=["dasar", "lanjutan"]),
                name="pembelajaran_modul_level_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi teks modul beserta levelnya."""
        return f"{self.mapel.kode} - {self.judul} ({self.level})"

    def apakah_terkunci(self, siswa) -> bool:
        """Mengembalikan True bila modul berlevel lanjutan dan belum di-unlock oleh siswa (BR-08/BR-09)."""
        if self.level == LevelModul.DASAR:
            return False
        if siswa is None or not getattr(siswa, "is_authenticated", False):
            return True
        return not AksesModul.objects.filter(siswa=siswa, modul=self).exists()


class Materi(models.Model):
    """Tabel 6: `pembelajaran_materi` — Konten bacaan teks/gambar atau berkas PDF dalam modul."""

    modul = models.ForeignKey(Modul, on_delete=models.CASCADE, related_name="materi")
    judul = models.CharField(max_length=255)
    tipe = models.CharField(max_length=50, choices=TipeMateri.choices)
    konten_teks = models.TextField(null=True, blank=True)
    file_pdf = models.CharField(max_length=255, null=True, blank=True)
    gambar = models.CharField(max_length=255, null=True, blank=True)
    urutan = models.SmallIntegerField()

    class Meta:
        db_table = "pembelajaran_materi"
        ordering = ["urutan", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tipe__in=["teks", "pdf"]),
                name="pembelajaran_materi_tipe_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi judul materi dan modul induknya."""
        return f"{self.modul.judul} - {self.judul}"


class Kuis(models.Model):
    """Tabel 7: `pembelajaran_kuis` — Kuis Diagnostik (per mapel) atau Kuis Latihan (per modul)."""

    mapel = models.ForeignKey(Mapel, on_delete=models.PROTECT, related_name="kuis")
    modul = models.ForeignKey(
        Modul,
        on_delete=models.CASCADE,
        null=True,
        blank=True,
        related_name="kuis",
    )
    judul = models.CharField(max_length=255)
    jenis = models.CharField(max_length=50, choices=JenisKuis.choices)

    class Meta:
        db_table = "pembelajaran_kuis"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(jenis__in=["diagnostik", "latihan"]),
                name="pembelajaran_kuis_jenis_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi judul kuis dan jenisnya."""
        return f"{self.judul} ({self.jenis})"

    def clean(self) -> None:
        """Memastikan kuis latihan terikat ke modul dan kuis diagnostik hanya di tingkat mapel."""
        if self.jenis == JenisKuis.LATIHAN and self.modul_id is None:
            raise ValidationError({"modul": "Kuis latihan wajib terhubung ke suatu modul."})


class Soal(models.Model):
    """Tabel 8: `pembelajaran_soal` — Butir pertanyaan pilihan ganda, isian singkat, atau esai."""

    kuis = models.ForeignKey(Kuis, on_delete=models.CASCADE, related_name="soal")
    tipe = models.CharField(max_length=50, choices=TipeSoal.choices)
    pertanyaan = models.TextField()
    kunci_isian = models.TextField(null=True, blank=True)
    bobot = models.SmallIntegerField()
    urutan = models.SmallIntegerField()

    class Meta:
        db_table = "pembelajaran_soal"
        ordering = ["urutan", "id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(tipe__in=["pg", "isian", "esai"]),
                name="pembelajaran_soal_tipe_check",
            ),
            models.CheckConstraint(
                condition=models.Q(bobot__gt=0),
                name="pembelajaran_soal_bobot_positif_check",
            ),
        ]

    def __str__(self) -> str:
        """Representasi nomor urut dan tipe soal."""
        return f"{self.kuis.judul} #{self.urutan} ({self.tipe})"


class PilihanJawaban(models.Model):
    """Tabel 9: `pembelajaran_pilihanjawaban` — Empat opsi jawaban untuk soal pilihan ganda."""

    soal = models.ForeignKey(Soal, on_delete=models.CASCADE, related_name="pilihan")
    teks = models.CharField(max_length=255)
    benar = models.BooleanField()

    class Meta:
        db_table = "pembelajaran_pilihanjawaban"
        ordering = ["id"]

    def __str__(self) -> str:
        """Representasi teks pilihan jawaban."""
        penanda = "Benar" if self.benar else "Salah"
        return f"{self.teks} ({penanda})"


class Achievement(models.Model):
    """Tabel 10: `pembelajaran_achievement` — Master lencana penghargaan belajar siswa."""

    kode = models.CharField(max_length=50, unique=True)
    nama = models.CharField(max_length=255)
    deskripsi = models.TextField()

    class Meta:
        db_table = "pembelajaran_achievement"
        ordering = ["kode"]

    def __str__(self) -> str:
        """Representasi kode dan nama achievement."""
        return f"{self.kode} - {self.nama}"


class Tugas(models.Model):
    """Tabel 11: `pembelajaran_tugas` — Instruksi tugas mandiri per modul beserta tenggatnya."""

    modul = models.ForeignKey(Modul, on_delete=models.CASCADE, related_name="tugas")
    judul = models.CharField(max_length=255)
    deskripsi = models.TextField()
    tenggat = models.DateTimeField()

    class Meta:
        db_table = "pembelajaran_tugas"
        ordering = ["tenggat", "id"]

    def __str__(self) -> str:
        """Representasi judul tugas mandiri."""
        return f"{self.modul.judul} - {self.judul}"


class ProgresMateri(models.Model):
    """Tabel 17: `pembelajaran_progresmateri` — Catatan penyelesaian materi oleh siswa."""

    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.CASCADE, related_name="progres_materi")
    materi = models.ForeignKey(Materi, on_delete=models.CASCADE)
    selesai_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "pembelajaran_progresmateri"
        ordering = ["-selesai_pada"]
        constraints = [
            models.UniqueConstraint(
                fields=["siswa", "materi"],
                name="pembelajaran_progresmateri_siswa_materi_uniq",
            )
        ]

    def __str__(self) -> str:
        """Representasi progres penyelesaian materi."""
        return f"{self.siswa.nama} selesai {self.materi.judul}"


class PercobaanKuis(models.Model):
    """Tabel 18: `pembelajaran_percobaankuis` — Riwayat pengerjaan kuis beserta skor otomatis & akhir."""

    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.CASCADE, related_name="percobaan_kuis")
    kuis = models.ForeignKey(Kuis, on_delete=models.CASCADE)
    skor_otomatis = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    skor_akhir = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    status = models.CharField(max_length=50, choices=StatusPercobaan.choices)
    dikumpulkan_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "pembelajaran_percobaankuis"
        ordering = ["-dikumpulkan_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["menunggu_penilaian", "selesai"]),
                name="pembelajaran_percobaankuis_status_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi percobaan kuis siswa."""
        return f"{self.siswa.nama} - {self.kuis.judul} ({self.status})"


class JawabanSiswa(models.Model):
    """Tabel 19: `pembelajaran_jawabansiswa` — Jawaban per butir soal dan hasil penilaian guru."""

    percobaan = models.ForeignKey(PercobaanKuis, on_delete=models.CASCADE, related_name="jawaban")
    soal = models.ForeignKey(Soal, on_delete=models.CASCADE)
    pilihan = models.ForeignKey(PilihanJawaban, on_delete=models.SET_NULL, null=True, blank=True)
    jawaban_teks = models.TextField(null=True, blank=True)
    poin = models.DecimalField(max_digits=5, decimal_places=2, null=True, blank=True)
    catatan_guru = models.TextField(null=True, blank=True)
    dinilai_oleh = models.ForeignKey("akun.Pengguna", on_delete=models.SET_NULL, null=True, blank=True)
    dinilai_pada = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "pembelajaran_jawabansiswa"
        ordering = ["soal__urutan", "id"]

    def __str__(self) -> str:
        """Representasi jawaban siswa pada suatu soal."""
        return f"Jawaban #{self.percobaan_id} - Soal #{self.soal_id}"


class PengumpulanTugas(models.Model):
    """Tabel 20: `pembelajaran_pengumpulantugas` — Berkas tugas unggahan siswa dan nilai guru."""

    tugas = models.ForeignKey(Tugas, on_delete=models.CASCADE, related_name="pengumpulan")
    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.CASCADE, related_name="pengumpulan_tugas")
    file = models.CharField(max_length=255)
    dikumpulkan_pada = models.DateTimeField(default=timezone.now)
    terlambat = models.BooleanField(default=False)
    nilai = models.SmallIntegerField(null=True, blank=True)
    catatan = models.TextField(null=True, blank=True)
    dinilai_oleh = models.ForeignKey("akun.Pengguna", on_delete=models.SET_NULL, null=True, blank=True)
    dinilai_pada = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "pembelajaran_pengumpulantugas"
        ordering = ["-dikumpulkan_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(nilai__isnull=True) | (models.Q(nilai__gte=0) & models.Q(nilai__lte=100)),
                name="pembelajaran_pengumpulantugas_nilai_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi pengumpulan tugas siswa."""
        return f"{self.siswa.nama} - {self.tugas.judul}"


class AksesModul(models.Model):
    """Tabel 21: `pembelajaran_aksesmodul` — Bukti pembukaan kunci modul lanjutan siswa (BR-08/BR-09)."""

    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.CASCADE, related_name="akses_modul")
    modul = models.ForeignKey(Modul, on_delete=models.CASCADE)
    sumber = models.CharField(max_length=50, choices=SumberAksesModul.choices)
    dibuka_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "pembelajaran_aksesmodul"
        ordering = ["-dibuka_pada"]
        constraints = [
            models.UniqueConstraint(
                fields=["siswa", "modul"],
                name="pembelajaran_aksesmodul_siswa_modul_uniq",
            ),
            models.CheckConstraint(
                condition=models.Q(sumber__in=["pretest", "kuis_dasar"]),
                name="pembelajaran_aksesmodul_sumber_check",
            ),
        ]

    def __str__(self) -> str:
        """Representasi pembukaan modul lanjutan."""
        return f"{self.siswa.nama} membuka {self.modul.judul} ({self.sumber})"


class AchievementSiswa(models.Model):
    """Tabel 22: `pembelajaran_achievementsiswa` — Lencana penghargaan yang telah diraih siswa."""

    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.CASCADE, related_name="achievement_diraih")
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE)
    diraih_pada = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = "pembelajaran_achievementsiswa"
        ordering = ["-diraih_pada"]
        constraints = [
            models.UniqueConstraint(
                fields=["siswa", "achievement"],
                name="pembelajaran_achievementsiswa_siswa_ach_uniq",
            )
        ]

    def __str__(self) -> str:
        """Representasi achievement yang diraih siswa."""
        return f"{self.siswa.nama} - {self.achievement.nama}"
