"""
Modul: akun/services.py
Deskripsi: Kelas layanan (`<<control>>`) untuk registrasi siswa baru beserta pencatatan
           persetujuan ToS (UC-01) dan manajemen akun guru pengampu oleh Admin (UC-04).
Keterunutan:
- SKPL: FR-01, FR-02, FR-06, UC-01, UC-04, NFR-01, NFR-06.
- DPPL Bab 2.3 & Materi IMPAL #7 (Boundary-Control-Entity).
"""

from typing import Iterable
from django.core.exceptions import ValidationError
from django.db import transaction
from django.utils import timezone

from akun.models import GuruMapel, JenjangKelas, Pengguna, PeranPengguna, ProfilSiswa
from pembelajaran.models import Mapel


class AkunService:
    """Layanan terpusat manajemen akun siswa dan mitra guru pengampu."""

    PANJANG_SANDI_MINIMAL: int = 8

    @transaction.atomic
    def registrasi_siswa(
        self,
        nama: str,
        email: str,
        kelas: str,
        email_orang_tua: str,
        password: str,
        setuju_tos: bool,
    ) -> Pengguna:
        """Memvalidasi aturan bisnis UC-01, menyimpan hash bcrypt, dan mencatat persetujuan ToS."""
        email_bersih = (email or "").strip().lower()
        email_ortu_bersih = (email_orang_tua or "").strip().lower()
        nama_bersih = (nama or "").strip()

        if not setuju_tos:
            raise ValidationError("Persetujuan Syarat dan Ketentuan wajib dicentang.")
        if not nama_bersih:
            raise ValidationError("Nama lengkap wajib diisi.")
        if kelas not in JenjangKelas.values:
            raise ValidationError("Kelas harus berupa X, XI, atau XII.")
        if len(password or "") < self.PANJANG_SANDI_MINIMAL:
            raise ValidationError("Kata sandi minimal 8 karakter.")
        if email_bersih == email_ortu_bersih:
            raise ValidationError("Email orang tua tidak boleh sama dengan email siswa.")
        if Pengguna.objects.filter(email__iexact=email_bersih).exists():
            raise ValidationError("Email sudah digunakan")

        siswa = Pengguna.objects.create_user(
            email=email_bersih,
            nama=nama_bersih,
            password=password,
            peran=PeranPengguna.SISWA,
            is_active=True,
        )
        ProfilSiswa.objects.create(
            pengguna=siswa,
            kelas=kelas,
            email_orang_tua=email_ortu_bersih,
            persetujuan_siswa_pada=timezone.now(),
        )
        return siswa

    @transaction.atomic
    def tambah_guru(
        self,
        nama: str,
        email: str,
        password_awal: str,
        daftar_mapel: Iterable[Mapel],
    ) -> Pengguna:
        """Membuat akun guru baru beserta daftar mata pelajaran yang diampu (UC-04)."""
        email_bersih = (email or "").strip().lower()
        nama_bersih = (nama or "").strip()

        if not nama_bersih or not email_bersih:
            raise ValidationError("Nama dan email guru wajib diisi.")
        if len(password_awal or "") < self.PANJANG_SANDI_MINIMAL:
            raise ValidationError("Kata sandi awal minimal 8 karakter.")
        if Pengguna.objects.filter(email__iexact=email_bersih).exists():
            raise ValidationError("Email sudah digunakan oleh akun lain.")

        guru = Pengguna.objects.create_user(
            email=email_bersih,
            nama=nama_bersih,
            password=password_awal,
            peran=PeranPengguna.GURU,
            is_active=True,
        )
        self._sinkronkan_mapel_guru(guru, daftar_mapel)
        return guru

    @transaction.atomic
    def perbarui_guru(
        self,
        guru: Pengguna,
        nama: str,
        email: str,
        daftar_mapel: Iterable[Mapel],
        password_baru: str = "",
    ) -> Pengguna:
        """Memperbarui profil, kata sandi opsional, dan penugasan mapel seorang guru (UC-04)."""
        if not guru.adalah_guru():
            raise ValidationError("Akun yang dipilih bukan akun Guru.")

        email_bersih = (email or "").strip().lower()
        nama_bersih = (nama or "").strip()
        duplikat = Pengguna.objects.filter(email__iexact=email_bersih).exclude(pk=guru.pk).exists()
        if duplikat:
            raise ValidationError("Email sudah digunakan oleh akun lain.")

        guru.nama = nama_bersih
        guru.email = email_bersih
        if password_baru:
            if len(password_baru) < self.PANJANG_SANDI_MINIMAL:
                raise ValidationError("Kata sandi baru minimal 8 karakter.")
            guru.set_password(password_baru)
        guru.save()
        self._sinkronkan_mapel_guru(guru, daftar_mapel)
        return guru

    @transaction.atomic
    def ubah_status_aktif_guru(self, guru: Pengguna, aktif: bool) -> Pengguna:
        """Mengaktifkan atau menonaktifkan akun guru tanpa menghapus riwayat penilaian lama (UC-04)."""
        if not guru.adalah_guru():
            raise ValidationError("Akun yang dipilih bukan akun Guru.")
        guru.is_active = bool(aktif)
        guru.save(update_fields=["is_active"])
        return guru

    def _sinkronkan_mapel_guru(self, guru: Pengguna, daftar_mapel: Iterable[Mapel]) -> None:
        """Menyinkronkan relasi `GuruMapel` sesuai pilihan mata pelajaran terbaru."""
        mapel_list = list(daftar_mapel)
        id_mapel_baru = [m.id for m in mapel_list]
        GuruMapel.objects.filter(guru=guru).exclude(mapel_id__in=id_mapel_baru).delete()
        for mapel_obj in mapel_list:
            GuruMapel.objects.get_or_create(guru=guru, mapel=mapel_obj)
