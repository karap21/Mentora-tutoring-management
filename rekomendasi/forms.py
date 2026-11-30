"""
Modul: rekomendasi/forms.py
Deskripsi: Formulir validasi (`<<boundary>>`) untuk pengisian dan pengisian ulang
           Kuesioner Minat & Tujuan Belajar Siswa (UC-03, FR-04, FR-25).
Keterunutan:
- SKPL: FR-04, FR-25, UC-03, AI-02.
"""

from django import forms
from pembelajaran.models import Mapel
from rekomendasi.models import TujuanBelajar


class KuesionerMinatForm(forms.Form):
    """Form pemilihan 1 mata pelajaran diminati dan 1 tujuan belajar utama (UC-03)."""

    mapel_diminati = forms.ModelChoiceField(
        label="Mata Pelajaran yang Paling Diminati",
        queryset=Mapel.objects.none(),
        empty_label="-- Pilih 1 Mata Pelajaran --",
        required=True,
        error_messages={"required": "Silakan pilih satu mata pelajaran yang paling diminati."},
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )
    tujuan_belajar = forms.ChoiceField(
        label="Tujuan Utama Belajar",
        choices=[("", "-- Pilih Tujuan Belajar --"), *TujuanBelajar.choices],
        required=True,
        error_messages={"required": "Silakan pilih tujuan belajar Anda."},
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )

    def __init__(self, *args, **kwargs) -> None:
        """Memuat daftar 7 mata pelajaran resmi dari database."""
        super().__init__(*args, **kwargs)
        self.fields["mapel_diminati"].queryset = Mapel.objects.all().order_by("id")

    def clean_tujuan_belajar(self) -> str:
        """Memastikan nilai tujuan belajar termasuk dalam enumerasi resmi `TujuanBelajar`."""
        nilai = (self.cleaned_data.get("tujuan_belajar") or "").strip()
        if nilai not in TujuanBelajar.values:
            raise forms.ValidationError("Pilihan tujuan belajar tidak valid.")
        return nilai
