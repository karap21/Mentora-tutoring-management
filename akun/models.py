"""
Modul: akun/models.py
Deskripsi: Definisi entitas pengguna kustom (`Pengguna`), profil siswa (`ProfilSiswa`),
           dan penugasan guru pengampu mata pelajaran (`GuruMapel`).
Keterunutan:
- SKPL: FR-01, FR-02, FR-03, FR-06, UC-01, UC-02, UC-04, NFR-01, NFR-06.
- DPPL Bab 3.2: Tabel 1 (`akun_pengguna`), Tabel 2 (`akun_profilsiswa`), Tabel 4 (`akun_gurumapel`).
"""

from django.contrib.auth.models import AbstractBaseUser, BaseUserManager
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class PeranPengguna(models.TextChoices):
    """Enumerasi peran resmi pengguna Mentora-LMS (`<<enumerate>>`)."""

    SISWA = "siswa", "Siswa"
    GURU = "guru", "Guru"
    ADMIN = "admin", "Admin"


class JenjangKelas(models.TextChoices):
    """Enumerasi jenjang kelas SMA Kurikulum Merdeka (`<<enumerate>>`)."""

    KELAS_X = "X", "X"
    KELAS_XI = "XI", "XI"
    KELAS_XII = "XII", "XII"


class PenggunaManager(BaseUserManager):
    """Manager untuk pembuatan akun `Pengguna` dan `superuser` dengan kata sandi ter-hash."""

    def create_user(self, email: str, nama: str, password: str = None, **extra_fields):
        """Membuat pengguna standar dengan normalisasi email dan hashing bcrypt."""
        if not email or not str(email).strip():
            raise ValueError("Email wajib diisi")
        if not nama or not str(nama).strip():
            raise ValueError("Nama lengkap wajib diisi")

        email_bersih = self.normalize_email(email).strip().lower()
        opsi = dict(extra_fields)
        opsi.setdefault("peran", PeranPengguna.SISWA)
        opsi.setdefault("is_active", True)

        user = self.model(email=email_bersih, nama=nama.strip(), **opsi)
        if password:
            user.set_password(password)
        else:
            user.set_unusable_password()
        user.save(using=self._db)
        return user

    def create_superuser(self, email: str, nama: str, password: str = None, **extra_fields):
        """Membuat akun administrator platform dengan hak penuh."""
        opsi = dict(extra_fields)
        opsi.setdefault("peran", PeranPengguna.ADMIN)
        opsi.setdefault("is_staff", True)
        opsi.setdefault("is_superuser", True)
        return self.create_user(email=email, nama=nama, password=password, **opsi)


class Pengguna(AbstractBaseUser):
    """Tabel 1: `akun_pengguna` — Entitas poros pengguna (Siswa, Guru, Admin)."""

    PERAN_CHOICES = PeranPengguna.choices

    email = models.EmailField(max_length=255, unique=True)
    nama = models.CharField(max_length=255)
    peran = models.CharField(max_length=50, choices=PeranPengguna.choices)
    is_active = models.BooleanField(default=True)
    is_staff = models.BooleanField(default=False)
    is_superuser = models.BooleanField(default=False)
    date_joined = models.DateTimeField(default=timezone.now)

    objects = PenggunaManager()

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nama"]

    class Meta:
        db_table = "akun_pengguna"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(peran__in=["siswa", "guru", "admin"]),
                name="akun_pengguna_peran_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi teks akun pengguna."""
        return f"{self.nama} ({self.email})"

    def has_perm(self, perm: str, obj=None) -> bool:
        """Memeriksa izin spesifik pada konsol Django Admin."""
        return bool(self.is_superuser or self.peran == PeranPengguna.ADMIN)

    def has_module_perms(self, app_label: str) -> bool:
        """Memeriksa izin akses modul pada konsol Django Admin."""
        return bool(self.is_superuser or self.peran == PeranPengguna.ADMIN)

    def adalah_siswa(self) -> bool:
        """Mengembalikan True apabila pengguna berperan sebagai Siswa."""
        return self.peran == PeranPengguna.SISWA

    def adalah_guru(self) -> bool:
        """Mengembalikan True apabila pengguna berperan sebagai Guru."""
        return self.peran == PeranPengguna.GURU

    def adalah_admin(self) -> bool:
        """Mengembalikan True apabila pengguna berperan sebagai Admin."""
        return self.peran == PeranPengguna.ADMIN

    def sudah_isi_kuesioner(self) -> bool:
        """Memeriksa apakah siswa telah menyimpan minimal satu isian kuesioner minat."""
        if not self.adalah_siswa():
            return True
        return self.kuesioner_minat.exists()

    def kode_mapel_diagnostik_belum_selesai(self) -> list[str]:
        """Mengembalikan daftar kode mapel yang kuis diagnostiknya belum dikerjakan siswa."""
        if not self.adalah_siswa():
            return []
        from pembelajaran.models import Kuis

        mapel_kuis_diag = list(
            Kuis.objects.filter(jenis="diagnostik")
            .select_related("mapel")
            .order_by("mapel__id")
            .values_list("mapel__kode", flat=True)
            .distinct()
        )
        if not mapel_kuis_diag:
            return []

        selesai = set(
            self.percobaan_kuis.filter(kuis__jenis="diagnostik")
            .values_list("kuis__mapel__kode", flat=True)
            .distinct()
        )
        return [kode for kode in mapel_kuis_diag if kode not in selesai]

    def sudah_selesai_onboarding(self) -> bool:
        """Mengecek apakah siswa sudah menyelesaikan kuesioner minat dan seluruh tes diagnostik (UC-03)."""
        if not self.adalah_siswa():
            return True
        if not self.sudah_isi_kuesioner():
            return False
        return len(self.kode_mapel_diagnostik_belum_selesai()) == 0


class ProfilSiswa(models.Model):
    """Tabel 2: `akun_profilsiswa` — Data jenjang SMA, email orang tua, dan waktu persetujuan ToS."""

    KELAS_CHOICES = JenjangKelas.choices

    pengguna = models.OneToOneField(
        Pengguna,
        on_delete=models.CASCADE,
        related_name="profil_siswa",
    )
    kelas = models.CharField(max_length=10, choices=JenjangKelas.choices)
    email_orang_tua = models.EmailField(max_length=255)
    persetujuan_siswa_pada = models.DateTimeField()

    class Meta:
        db_table = "akun_profilsiswa"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(kelas__in=["X", "XI", "XII"]),
                name="akun_profilsiswa_kelas_check",
            )
        ]

    def __str__(self) -> str:
        """Representasi teks profil siswa."""
        return f"Profil {self.pengguna.nama} - Kelas {self.kelas}"

    def clean(self) -> None:
        """Memvalidasi domain kelas dan memastikan email orang tua berbeda dari email siswa."""
        if self.kelas not in JenjangKelas.values:
            raise ValidationError({"kelas": "Kelas harus berupa X, XI, atau XII."})
        if (
            self.pengguna_id
            and self.email_orang_tua
            and self.pengguna.email.strip().lower() == self.email_orang_tua.strip().lower()
        ):
            raise ValidationError(
                {"email_orang_tua": "Email orang tua tidak boleh sama dengan email siswa."}
            )


class GuruMapel(models.Model):
    """Tabel 4: `akun_gurumapel` — Relasi penugasan guru ke mata pelajaran yang diampu."""

    guru = models.ForeignKey(
        Pengguna,
        on_delete=models.CASCADE,
        related_name="mapel_diampu",
    )
    mapel = models.ForeignKey(
        "pembelajaran.Mapel",
        on_delete=models.PROTECT,
        related_name="guru_pengampu",
    )

    class Meta:
        db_table = "akun_gurumapel"
        ordering = ["guru_id", "mapel_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["guru", "mapel"],
                name="akun_gurumapel_guru_mapel_uniq",
            )
        ]

    def __str__(self) -> str:
        """Representasi teks relasi guru dan mata pelajaran."""
        return f"{self.guru.nama} - {self.mapel.kode}"
