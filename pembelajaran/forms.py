"""
Modul: pembelajaran/forms.py
Deskripsi: Formulir validasi defensif (`<<boundary>>`) untuk Pengumpulan Tugas Siswa (UC-13),
           Penilaian Esai & Tugas oleh Guru (UC-14), serta Kelola Modul, Materi, Tugas, Kuis,
           dan Soal oleh Admin (UC-10, UC-11).
Keterunutan:
- SKPL: FR-15, FR-16, FR-19, FR-20, UC-10, UC-11, UC-13, UC-14.
- Materi IMPAL #9 (Defensive Programming: Validasi Rentang Nilai, Whitelist, & Sanitasi).
"""

from decimal import Decimal
from django import forms
from akun.forms import periksa_teks_aman
from pembelajaran.models import JenisKuis, LevelModul, TipeMateri, TipeSoal


class UnggahTugasForm(forms.Form):
    """Form pengunggahan berkas tugas mandiri oleh siswa (PDF/DOCX/JPG/PNG <= 10 MB)."""

    file = forms.FileField(
        label="Pilih Berkas Jawaban Tugas (PDF, DOCX, JPG, atau PNG - Maks. 10 MB)",
        required=True,
        widget=forms.ClearableFileInput(
            attrs={
                "class": "form-control mentora-form-control",
                "accept": ".pdf,.docx,.jpg,.jpeg,.png",
            }
        ),
    )


class PenilaianEsaiForm(forms.Form):
    """Form penilaian jawaban esai oleh Guru dengan batas atas sesuai bobot soal (UC-14)."""

    poin = forms.DecimalField(
        label="Skor Esai",
        min_value=Decimal("0"),
        decimal_places=2,
        max_digits=5,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control mentora-form-control font-tabular",
                "step": "0.5",
                "min": "0",
            }
        ),
    )
    catatan = forms.CharField(
        label="Catatan Umpan Balik Guru",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control mentora-form-control",
                "rows": 4,
                "placeholder": "Tuliskan apresiasi dan saran perbaikan konsep untuk siswa...",
            }
        ),
    )

    def __init__(self, *args, bobot_maks: int = 100, **kwargs) -> None:
        """Menyesuaikan batas nilai maksimum esai sesuai bobot soal terkait."""
        super().__init__(*args, **kwargs)
        self.bobot_maks = Decimal(str(bobot_maks))
        self.fields["poin"].max_value = self.bobot_maks
        self.fields["poin"].label = f"Skor Esai (0 - {bobot_maks} Poin)"
        self.fields["poin"].widget.attrs["max"] = str(bobot_maks)

    def clean_catatan(self) -> str:
        """Menyanitasi teks catatan umpan balik guru."""
        return periksa_teks_aman(self.cleaned_data.get("catatan", ""), "Catatan guru")


class PenilaianTugasForm(forms.Form):
    """Form penilaian berkas tugas mandiri oleh Guru dalam rentang 0-100 (UC-14)."""

    nilai = forms.IntegerField(
        label="Nilai Tugas (0 - 100)",
        min_value=0,
        max_value=100,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control mentora-form-control font-tabular",
                "min": "0",
                "max": "100",
                "step": "1",
            }
        ),
    )
    catatan = forms.CharField(
        label="Catatan Umpan Balik Guru",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control mentora-form-control",
                "rows": 4,
                "placeholder": "Tuliskan umpan balik terhadap tugas mandiri siswa...",
            }
        ),
    )

    def clean_catatan(self) -> str:
        """Menyanitasi teks catatan tugas dari guru."""
        return periksa_teks_aman(self.cleaned_data.get("catatan", ""), "Catatan tugas")


class TambahModulForm(forms.Form):
    """Form Admin untuk membuat modul baru (Dasar / Lanjutan) pada suatu mapel (UC-10)."""

    judul = forms.CharField(
        label="Judul Modul",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Modul Dasar Trigonometri",
            }
        ),
    )
    level = forms.ChoiceField(
        label="Level Modul",
        choices=LevelModul.choices,
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )
    urutan = forms.IntegerField(
        label="Urutan Modul",
        min_value=1,
        max_value=50,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control mentora-form-control font-tabular"}),
    )

    def clean_judul(self) -> str:
        """Menyanitasi judul modul."""
        return periksa_teks_aman(self.cleaned_data.get("judul", ""), "Judul modul")


class TambahMateriForm(forms.Form):
    """Form Admin untuk menambah materi bacaan teks/gambar atau dokumen PDF ke modul (UC-10)."""

    modul_id = forms.IntegerField(widget=forms.HiddenInput())
    judul = forms.CharField(
        label="Judul Materi",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Konsep Perbandingan Trigonometri",
            }
        ),
    )
    tipe = forms.ChoiceField(
        label="Format Materi",
        choices=TipeMateri.choices,
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )
    urutan = forms.IntegerField(
        label="Urutan Tampil",
        min_value=1,
        max_value=99,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control mentora-form-control font-tabular"}),
    )
    konten_teks = forms.CharField(
        label="Isi Materi Teks",
        required=False,
        widget=forms.Textarea(
            attrs={
                "class": "form-control mentora-form-control",
                "rows": 4,
                "placeholder": "Tuliskan uraian konsep untuk materi teks...",
            }
        ),
    )
    file_pdf = forms.FileField(
        label="Unggah Dokumen PDF (Maks. 10 MB)",
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control mentora-form-control", "accept": ".pdf"}
        ),
    )
    gambar = forms.FileField(
        label="Gambar Ilustrasi Opsional (JPG/PNG)",
        required=False,
        widget=forms.ClearableFileInput(
            attrs={"class": "form-control mentora-form-control", "accept": ".jpg,.jpeg,.png"}
        ),
    )

    def clean_judul(self) -> str:
        """Menyanitasi judul materi."""
        return periksa_teks_aman(self.cleaned_data.get("judul", ""), "Judul materi")

    def clean_konten_teks(self) -> str:
        """Menyanitasi isi teks materi."""
        teks = self.cleaned_data.get("konten_teks") or ""
        return periksa_teks_aman(teks, "Isi materi") if teks.strip() else ""


class TambahTugasForm(forms.Form):
    """Form Admin untuk menambahkan instruksi tugas mandiri pada suatu modul."""

    modul_id = forms.IntegerField(widget=forms.HiddenInput())
    judul = forms.CharField(
        label="Judul Tugas Mandiri",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Tugas Analisis Studi Kasus",
            }
        ),
    )
    deskripsi = forms.CharField(
        label="Instruksi Tugas",
        widget=forms.Textarea(
            attrs={
                "class": "form-control mentora-form-control",
                "rows": 3,
                "placeholder": "Jelaskan petunjuk pengerjaan tugas...",
            }
        ),
    )
    tenggat = forms.DateTimeField(
        label="Tenggat Pengumpulan",
        input_formats=["%Y-%m-%dT%H:%M", "%Y-%m-%d %H:%M", "%Y-%m-%d"],
        widget=forms.DateTimeInput(
            attrs={
                "type": "datetime-local",
                "class": "form-control mentora-form-control font-tabular",
            }
        ),
    )

    def clean_judul(self) -> str:
        """Menyanitasi judul tugas."""
        return periksa_teks_aman(self.cleaned_data.get("judul", ""), "Judul tugas")

    def clean_deskripsi(self) -> str:
        """Menyanitasi deskripsi tugas."""
        return periksa_teks_aman(self.cleaned_data.get("deskripsi", ""), "Instruksi tugas")


class BuatKuisForm(forms.Form):
    """Form Admin untuk membuat header Kuis Latihan atau Kuis Diagnostik (UC-11)."""

    judul = forms.CharField(
        label="Judul Kuis",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Kuis Latihan Modul Dasar",
            }
        ),
    )
    jenis = forms.ChoiceField(
        label="Jenis Kuis",
        required=False,
        choices=JenisKuis.choices,
        initial=JenisKuis.LATIHAN,
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )

    def clean_judul(self) -> str:
        """Menyanitasi judul kuis."""
        return periksa_teks_aman(self.cleaned_data.get("judul", ""), "Judul kuis")


class TambahSoalForm(forms.Form):
    """Form Admin untuk menambah soal Pilihan Ganda (4 opsi, 1 benar), Isian, atau Esai (UC-11)."""

    kuis_id = forms.IntegerField(widget=forms.HiddenInput())
    tipe = forms.ChoiceField(
        label="Tipe Soal",
        choices=TipeSoal.choices,
        widget=forms.Select(attrs={"class": "form-select mentora-form-control", "id": "id_tipe_soal"}),
    )
    pertanyaan = forms.CharField(
        label="Teks Pertanyaan",
        widget=forms.Textarea(
            attrs={
                "class": "form-control mentora-form-control",
                "rows": 3,
                "placeholder": "Tuliskan butir soal secara jelas...",
            }
        ),
    )
    bobot = forms.IntegerField(
        label="Bobot Poin",
        min_value=1,
        max_value=100,
        initial=10,
        widget=forms.NumberInput(attrs={"class": "form-control mentora-form-control font-tabular"}),
    )
    urutan = forms.IntegerField(
        label="Nomor Urut Soal",
        min_value=1,
        max_value=100,
        initial=1,
        widget=forms.NumberInput(attrs={"class": "form-control mentora-form-control font-tabular"}),
    )
    opsi_1 = forms.CharField(
        label="Opsi A",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control mentora-form-control", "placeholder": "Tuliskan teks pilihan A..."}
        ),
    )
    opsi_2 = forms.CharField(
        label="Opsi B",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control mentora-form-control", "placeholder": "Tuliskan teks pilihan B..."}
        ),
    )
    opsi_3 = forms.CharField(
        label="Opsi C",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control mentora-form-control", "placeholder": "Tuliskan teks pilihan C..."}
        ),
    )
    opsi_4 = forms.CharField(
        label="Opsi D",
        required=False,
        widget=forms.TextInput(
            attrs={"class": "form-control mentora-form-control", "placeholder": "Tuliskan teks pilihan D..."}
        ),
    )
    opsi_benar = forms.ChoiceField(
        label="Jawaban Benar (Khusus Pilihan Ganda)",
        required=False,
        choices=[("1", "Opsi A"), ("2", "Opsi B"), ("3", "Opsi C"), ("4", "Opsi D")],
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )
    kunci_isian = forms.CharField(
        label="Kunci Jawaban Teks (Khusus Soal Isian Singkat)",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Satu frasa/kata kunci jawaban tepat",
            }
        ),
    )

    def __init__(self, *args, hanya_pg: bool = False, **kwargs) -> None:
        """Menyesuaikan pilihan tipe soal (khusus PG untuk Kuis Diagnostik sesuai UC-11)."""
        super().__init__(*args, **kwargs)
        if hanya_pg:
            self.fields["tipe"].choices = [(TipeSoal.PILIHAN_GANDA, TipeSoal.PILIHAN_GANDA.label)]
            self.fields["tipe"].initial = TipeSoal.PILIHAN_GANDA

    def clean_pertanyaan(self) -> str:
        """Menyanitasi teks pertanyaan soal."""
        return periksa_teks_aman(self.cleaned_data.get("pertanyaan", ""), "Teks pertanyaan")
