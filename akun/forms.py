"""
Modul: akun/forms.py
Deskripsi: Formulir validasi defensif (`<<boundary>>`) untuk Login (UC-02),
           Registrasi Siswa (UC-01), dan Manajemen Akun Guru oleh Admin (UC-04).
Keterunutan:
- SKPL: FR-01 s.d. FR-03, FR-06, UC-01, UC-02, UC-04.
- Materi IMPAL #9 (Defensive Programming: Validasi Batas, Sanitasi XSS/SQLi, Whitelist).
"""

from django import forms
from django.core.exceptions import ValidationError as DjangoValidationError
from django.core.validators import validate_email

from akun.models import JenjangKelas, Pengguna
from pembelajaran.models import Mapel

POLA_TAG_BERBAHAYA = ("<script", "</script", "javascript:", "onerror=", "onload=", "<iframe", "<svg")
POLA_SQLI_BERBAHAYA = ("' OR ", "OR 1=1", "DROP TABLE", "UNION SELECT", "--", ";")


def periksa_teks_aman(teks: str, nama_kolom: str) -> str:
    """Memastikan teks masukan bebas dari muatan tag skrip berbahaya dan karakter null."""
    nilai = (teks or "").strip()
    rendah = nilai.lower()
    if "\x00" in nilai or any(pola in rendah for pola in POLA_TAG_BERBAHAYA):
        raise forms.ValidationError(f"{nama_kolom} mengandung karakter atau tag terlarang.")
    return nilai


class LoginForm(forms.Form):
    """Form Login untuk Siswa, Guru, dan Admin (UC-02)."""

    email = forms.EmailField(
        label="Alamat Email",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "contoh: andi.pratama@mentora.id",
                "autocomplete": "email",
                "required": True,
                "autofocus": True,
            }
        ),
    )
    password = forms.CharField(
        label="Kata Sandi",
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Masukkan kata sandi",
                "autocomplete": "current-password",
                "required": True,
            }
        ),
    )


class RegistrasiSiswaForm(forms.Form):
    """Form Registrasi Akun Siswa SMA Kelas X-XII beserta persetujuan ToS (UC-01)."""

    PANJANG_MAKS_NAMA = 255
    PANJANG_SANDI_MIN = 8

    nama = forms.CharField(
        label="Nama Lengkap",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Masukkan nama lengkap siswa",
                "autocomplete": "name",
            }
        ),
    )
    email = forms.CharField(
        label="Alamat Email Siswa",
        required=False,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "contoh: siswa@mentora.id",
                "autocomplete": "email",
            }
        ),
    )
    kelas = forms.CharField(
        label="Kelas SMA",
        required=False,
        widget=forms.Select(
            choices=[("X", "Kelas X"), ("XI", "Kelas XI"), ("XII", "Kelas XII")],
            attrs={"class": "form-select mentora-form-control"},
        ),
    )
    email_orang_tua = forms.CharField(
        label="Email Orang Tua / Wali",
        required=False,
        widget=forms.EmailInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "contoh: orangtua@gmail.com",
            }
        ),
    )
    password = forms.CharField(
        label="Kata Sandi",
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Minimal 8 karakter",
                "autocomplete": "new-password",
            }
        ),
    )
    konfirmasi_password = forms.CharField(
        label="Konfirmasi Kata Sandi",
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Ulangi kata sandi",
                "autocomplete": "new-password",
            }
        ),
    )
    setuju_tos = forms.BooleanField(
        label="Saya menyetujui Syarat dan Ketentuan serta Kebijakan Privasi Mentora-LMS",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input"}),
    )

    def clean_nama(self) -> str:
        """Memvalidasi nama lengkap siswa tidak kosong, bebas XSS, dan <= 255 karakter."""
        raw_nama = self.data.get("nama", "")
        if not raw_nama or not raw_nama.strip():
            raise forms.ValidationError("Nama lengkap wajib diisi.")
        nama = periksa_teks_aman(raw_nama, "Nama lengkap")
        if len(nama) > self.PANJANG_MAKS_NAMA:
            raise forms.ValidationError("Nama lengkap maksimal 255 karakter.")
        return nama

    def clean_email(self) -> str:
        """Memvalidasi format email siswa dan menolak email yang sudah terdaftar (UC-01)."""
        email = (self.cleaned_data.get("email") or "").strip()
        if not email:
            raise forms.ValidationError("Alamat email siswa wajib diisi.")
        if any(pola in email.upper() for pola in POLA_SQLI_BERBAHAYA):
            raise forms.ValidationError("Format alamat email tidak valid.")
        try:
            validate_email(email)
        except DjangoValidationError as exc:
            raise forms.ValidationError("Masukkan format alamat email yang benar.") from exc

        email_lower = email.lower()
        if Pengguna.objects.filter(email__iexact=email_lower).exists():
            raise forms.ValidationError("Email sudah digunakan")
        return email_lower

    def clean_kelas(self) -> str:
        """Memastikan jenjang kelas berada dalam himpunan resmi X, XI, atau XII."""
        kelas = (self.cleaned_data.get("kelas") or "").strip()
        if kelas not in JenjangKelas.values:
            raise forms.ValidationError("Pilihan kelas harus berupa X, XI, atau XII.")
        return kelas

    def clean_email_orang_tua(self) -> str:
        """Memvalidasi format alamat email orang tua/wali."""
        email_ortu = (self.cleaned_data.get("email_orang_tua") or "").strip()
        if not email_ortu:
            raise forms.ValidationError("Alamat email orang tua wajib diisi.")
        if any(pola in email_ortu.upper() for pola in POLA_SQLI_BERBAHAYA):
            raise forms.ValidationError("Format email orang tua tidak valid.")
        try:
            validate_email(email_ortu)
        except DjangoValidationError as exc:
            raise forms.ValidationError("Masukkan format email orang tua yang benar.") from exc
        return email_ortu.lower()

    def clean_password(self) -> str:
        """Memastikan kata sandi memiliki panjang minimal 8 karakter (UC-01)."""
        password = self.cleaned_data.get("password") or ""
        if not password:
            raise forms.ValidationError("Kata sandi wajib diisi.")
        if len(password) < self.PANJANG_SANDI_MIN:
            raise forms.ValidationError("Kata sandi minimal 8 karakter.")
        return password

    def clean_setuju_tos(self) -> bool:
        """Memastikan kotak persetujuan Syarat & Ketentuan telah dicentang (FR-02)."""
        setuju = bool(self.cleaned_data.get("setuju_tos"))
        if not setuju:
            raise forms.ValidationError("Anda wajib menyetujui Syarat dan Ketentuan serta Kebijakan Privasi.")
        return setuju

    def clean(self) -> dict:
        """Memeriksa ketidaksamaan email siswa dengan orang tua serta kecocokan konfirmasi sandi."""
        cleaned = super().clean()
        email_siswa = (cleaned.get("email") or "").strip().lower()
        email_ortu = (cleaned.get("email_orang_tua") or "").strip().lower()
        if email_siswa and email_ortu and email_siswa == email_ortu:
            self.add_error("email_orang_tua", "Email orang tua tidak boleh sama dengan email siswa.")

        pw1 = cleaned.get("password")
        pw2 = cleaned.get("konfirmasi_password") or ""
        if pw1 and pw1 != pw2:
            self.add_error("konfirmasi_password", "Konfirmasi kata sandi tidak cocok.")
        return cleaned


class KelolaGuruForm(forms.Form):
    """Form Admin untuk menambah atau memperbarui akun Guru beserta mapel diampu (UC-04)."""

    guru_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    nama = forms.CharField(
        label="Nama Lengkap Guru",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Budi Santoso, M.Pd.",
                "autocomplete": "name",
            }
        ),
    )
    email = forms.EmailField(
        label="Alamat Email Guru",
        widget=forms.EmailInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: budi.santoso@mentora.id",
                "autocomplete": "email",
            }
        ),
    )
    password = forms.CharField(
        label="Kata Sandi (Wajib saat tambah baru; kosongkan bila tidak diubah)",
        required=False,
        widget=forms.PasswordInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Minimal 8 karakter",
                "autocomplete": "new-password",
            }
        ),
    )
    mapel = forms.ModelMultipleChoiceField(
        label="Mata Pelajaran yang Diampu",
        queryset=Mapel.objects.none(),
        required=True,
        widget=forms.CheckboxSelectMultiple(),
    )

    def __init__(self, *args, **kwargs) -> None:
        """Memuat queryset mata pelajaran terbaru secara dinamis."""
        super().__init__(*args, **kwargs)
        self.fields["mapel"].queryset = Mapel.objects.all().order_by("id")

    def clean_nama(self) -> str:
        """Memvalidasi nama guru bebas dari skrip berbahaya."""
        return periksa_teks_aman(self.cleaned_data.get("nama", ""), "Nama guru")

    def clean(self) -> dict:
        """Memastikan kata sandi diisi saat membuat akun guru baru."""
        cleaned = super().clean()
        guru_id = cleaned.get("guru_id")
        password = cleaned.get("password") or ""
        if not guru_id and len(password) < 8:
            self.add_error("password", "Kata sandi awal wajib diisi minimal 8 karakter.")
        elif guru_id and password and len(password) < 8:
            self.add_error("password", "Kata sandi baru minimal 8 karakter.")
        return cleaned
