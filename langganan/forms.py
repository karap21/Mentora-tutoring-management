"""
Modul: langganan/forms.py
Deskripsi: Formulir validasi defensif (`<<boundary>>`) untuk Pencarian Kode Paket (UC-05),
           Keranjang & Durasi Tagihan (UC-06), Pembayaran Orang Tua Bertoken (UC-08),
           dan Kelola Paket Admin (UC-07).
Keterunutan:
- SKPL: FR-07 s.d. FR-10, FR-14, UC-05 s.d. UC-08, BR-01 s.d. BR-06, BR-10.
- Materi IMPAL #9 (Defensive Programming: Validasi Tipe, Batas Bawah/Atas, Sanitasi Input).
"""

from django import forms
from akun.forms import POLA_SQLI_BERBAHAYA, periksa_teks_aman
from langganan.models import JenisPaket
from pembelajaran.models import Mapel


class CariKodePaketForm(forms.Form):
    """Form pencarian kode paket oleh siswa di halaman katalog (UC-05, BR-02)."""

    kode_paket = forms.CharField(
        label="Kode Paket",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control font-mono-code",
                "placeholder": "Contoh: MAP-MTK, BDL-SAINS, atau BDL-FULL",
            }
        ),
    )

    def clean_kode_paket(self) -> str:
        """Menolak kode kosong atau muatan injeksi karakter berbahaya."""
        kode = (self.cleaned_data.get("kode_paket") or "").strip()
        if not kode:
            raise forms.ValidationError("Masukkan kode paket terlebih dahulu.")
        if any(pola in kode.upper() for pola in POLA_SQLI_BERBAHAYA):
            raise forms.ValidationError("Kode paket tidak ditemukan")
        return periksa_teks_aman(kode, "Kode paket")


class KeranjangTagihanForm(forms.Form):
    """Form pemilihan paket dan durasi 1-12 bulan untuk pembuatan tagihan (UC-06, BR-03)."""

    DURASI_MIN = 1
    DURASI_MAKS = 12

    kode_paket = forms.CharField(
        label="Kode Paket Terpilih",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control font-mono-code",
                "placeholder": "Contoh: BDL-SAINS atau MAP-MTK",
            }
        ),
    )
    durasi_bulan = forms.CharField(
        label="Durasi Berlangganan (1 - 12 Bulan)",
        required=False,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control mentora-form-control font-tabular",
                "min": "1",
                "max": "12",
                "step": "1",
                "placeholder": "1 - 12",
            }
        ),
    )

    def clean_kode_paket(self) -> str:
        """Memvalidasi format dasar kode paket sebelum diperiksa oleh `PricingService`."""
        kode = (self.cleaned_data.get("kode_paket") or "").strip()
        if not kode:
            raise forms.ValidationError("Kode paket wajib diisi.")
        if any(pola in kode.upper() for pola in POLA_SQLI_BERBAHAYA):
            raise forms.ValidationError("Kode paket tidak ditemukan")
        return periksa_teks_aman(kode, "Kode paket").upper()

    def clean_durasi_bulan(self) -> int:
        """Memvalidasi durasi bilangan bulat 1-12; menolak 0, 13, negatif, desimal, & kosong (BR-03)."""
        raw = (self.cleaned_data.get("durasi_bulan") or "").strip()
        if not raw:
            raise forms.ValidationError("Durasi berlangganan wajib diisi (1-12 bulan).")
        if "." in raw or "," in raw:
            raise forms.ValidationError("Durasi harus berupa bilangan bulat tanpa desimal (1-12 bulan).")
        try:
            durasi = int(raw)
        except ValueError as exc:
            raise forms.ValidationError("Durasi harus berupa bilangan bulat 1-12 bulan.") from exc

        if durasi < self.DURASI_MIN or durasi > self.DURASI_MAKS:
            raise forms.ValidationError("Durasi harus berada di rentang 1 sampai 12 bulan.")
        return durasi


class PembayaranOrangTuaForm(forms.Form):
    """Form pembayaran tagihan oleh orang tua melalui tautan bertoken tanpa login (UC-08, BR-06, BR-10)."""

    NOMINAL_MAKS = 100_000_000

    nominal_bayar = forms.CharField(
        label="Nominal Pembayaran (Rp)",
        required=False,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control font-tabular",
                "inputmode": "numeric",
                "autocomplete": "off",
                "aria-required": "true",
                "placeholder": "Contoh: 1.440.000",
            }
        ),
    )
    setuju = forms.BooleanField(
        label="Saya selaku Orang Tua / Wali menyetujui Syarat dan Ketentuan serta Kebijakan Privasi atas nama siswa",
        required=False,
        widget=forms.CheckboxInput(attrs={"class": "form-check-input", "aria-required": "true"}),
    )

    def clean_nominal_bayar(self) -> int:
        """Memvalidasi nominal pembayaran berupa bilangan bulat positif yang wajar."""
        raw = (self.cleaned_data.get("nominal_bayar") or "").strip().replace(".", "").replace(",", "")
        if not raw:
            raise forms.ValidationError("Nominal pembayaran wajib diisi.")
        try:
            nominal = int(raw)
        except ValueError as exc:
            raise forms.ValidationError("Nominal pembayaran harus berupa angka bulat Rupiah.") from exc

        if nominal <= 0:
            raise forms.ValidationError("Nominal pembayaran harus lebih dari Rp0.")
        if nominal > self.NOMINAL_MAKS:
            raise forms.ValidationError("Nominal pembayaran melebihi batas transaksi maksimum.")
        return nominal

    def clean_setuju(self) -> bool:
        """Memastikan kotak persetujuan orang tua wajib dicentang (BR-10)."""
        setuju = bool(self.cleaned_data.get("setuju"))
        if not setuju:
            raise forms.ValidationError(
                "Persetujuan Syarat dan Ketentuan serta Kebijakan Privasi wajib dicentang."
            )
        return setuju


class KelolaPaketForm(forms.Form):
    """Form Admin untuk menambah atau mengubah paket langganan beserta daftar mapel (UC-07)."""

    paket_id = forms.IntegerField(required=False, widget=forms.HiddenInput())
    kode = forms.CharField(
        label="Kode Paket",
        max_length=50,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control font-mono-code",
                "placeholder": "Contoh: MAP-MTK atau BDL-SAINS",
            }
        ),
    )
    nama = forms.CharField(
        label="Nama Paket",
        max_length=255,
        widget=forms.TextInput(
            attrs={
                "class": "form-control mentora-form-control",
                "placeholder": "Contoh: Bundel Sains SMA",
            }
        ),
    )
    jenis = forms.ChoiceField(
        label="Jenis Paket",
        choices=JenisPaket.choices,
        widget=forms.Select(attrs={"class": "form-select mentora-form-control"}),
    )
    harga_per_bulan = forms.IntegerField(
        label="Harga per Bulan (Rp)",
        min_value=1,
        max_value=50_000_000,
        widget=forms.NumberInput(
            attrs={
                "class": "form-control mentora-form-control font-tabular",
                "placeholder": "Contoh: 50000",
            }
        ),
    )
    mapel = forms.ModelMultipleChoiceField(
        label="Mata Pelajaran yang Tercakup",
        queryset=Mapel.objects.none(),
        required=True,
        widget=forms.CheckboxSelectMultiple(),
    )

    def __init__(self, *args, **kwargs) -> None:
        """Memuat daftar 7 mata pelajaran dari database secara dinamis."""
        super().__init__(*args, **kwargs)
        self.fields["mapel"].queryset = Mapel.objects.all().order_by("id")

    def clean_kode(self) -> str:
        """Menormalisasi kode paket menjadi huruf kapital dan bebas karakter berbahaya."""
        return periksa_teks_aman(self.cleaned_data.get("kode", ""), "Kode paket").upper()

    def clean_nama(self) -> str:
        """Memastikan nama paket bersih dari tag skrip berbahaya."""
        return periksa_teks_aman(self.cleaned_data.get("nama", ""), "Nama paket")
