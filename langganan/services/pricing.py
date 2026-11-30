"""
Modul: langganan/services/pricing.py
Deskripsi: Kelas layanan (`<<control>>`) untuk pencarian kode paket dan perhitungan
           subtotal, diskon 20% khusus 12 bulan, serta total tagihan rupiah bulat.
Keterunutan:
- SKPL: FR-07, FR-08, UC-05, UC-06, BR-01 s.d. BR-05.
- DPPL Bab 4.1 (`PricingService`).
"""

from django.conf import settings
from django.core.exceptions import ValidationError
from langganan.models import Paket


class PricingService:
    """Layanan perhitungan harga, diskon, dan subtotal keranjang (BR-02 s.d. BR-05)."""

    def __init__(self) -> None:
        """Menginisialisasi batas durasi dan persentase diskon dari konfigurasi aplikasi."""
        self.__durasi_min: int = int(getattr(settings, "DURASI_MIN", 1))
        self.__durasi_max: int = int(getattr(settings, "DURASI_MAX", 12))
        self.__durasi_diskon: int = int(getattr(settings, "DURASI_DISKON", 12))
        self.__persen_diskon: int = int(getattr(settings, "PERSEN_DISKON", 20))

    def cari_paket(self, kode: str) -> Paket:
        """+ Public: Mencari paket aktif berdasarkan kode secara case-insensitive (BR-02)."""
        kode_bersih = (kode or "").strip()
        if not kode_bersih:
            raise ValidationError("Kode paket tidak ditemukan")
        try:
            return Paket.objects.get(kode__iexact=kode_bersih, aktif=True)
        except Paket.DoesNotExist as exc:
            raise ValidationError("Kode paket tidak ditemukan") from exc

    def hitung_total(self, paket: Paket, durasi: int) -> dict[str, int]:
        """+ Public: Menghitung subtotal, diskon, dan total dalam rupiah bulat (DPPL Bab 4.1)."""
        if isinstance(durasi, bool) or not isinstance(durasi, int):
            raise ValidationError("Durasi harus berupa bilangan bulat 1-12 bulan")
        if not (self.__durasi_min <= durasi <= self.__durasi_max):
            raise ValidationError("Durasi harus 1-12 bulan")
        if paket is None or not paket.aktif:
            raise ValidationError("Kode paket tidak ditemukan")

        subtotal = int(paket.harga_per_bulan) * durasi
        persen = self.__persen_diskon if durasi == self.__durasi_diskon else 0
        diskon = (subtotal * persen) // 100
        total = subtotal - diskon
        return {
            "subtotal": subtotal,
            "diskon_persen": persen,
            "diskon_nominal": diskon,
            "total": total,
        }

    def hitung_item(self, paket: Paket, durasi: int) -> dict[str, int]:
        """+ Public: Alias terstruktur untuk perhitungan satu baris detail tagihan."""
        return self.hitung_total(paket, durasi)

    def hitung_tagihan(self, keranjang: list[tuple[Paket, int]]) -> dict:
        """+ Public: Menghitung keseluruhan tagihan dari daftar tuple `(Paket, durasi)`."""
        if not keranjang:
            raise ValidationError("Keranjang paket masih kosong.")
        self.__validasi_duplikasi_keranjang(keranjang)

        rincian_item = []
        subtotal_gabungan = 0
        diskon_gabungan = 0
        total_gabungan = 0

        for paket_obj, durasi_bln in keranjang:
            hasil = self.hitung_total(paket_obj, durasi_bln)
            rincian_item.append({"paket": paket_obj, "durasi_bulan": durasi_bln, **hasil})
            subtotal_gabungan += hasil["subtotal"]
            diskon_gabungan += hasil["diskon_nominal"]
            total_gabungan += hasil["total"]

        return {
            "items": rincian_item,
            "subtotal": subtotal_gabungan,
            "diskon_nominal": diskon_gabungan,
            "total": total_gabungan,
        }

    def __validasi_duplikasi_keranjang(self, keranjang: list[tuple[Paket, int]]) -> None:
        """- Private: Memastikan tidak ada kode paket yang sama dua kali dalam satu tagihan."""
        kode_terlihat: set[str] = set()
        for paket_obj, _ in keranjang:
            kode_upper = paket_obj.kode.upper()
            if kode_upper in kode_terlihat:
                raise ValidationError("Paket yang sama tidak dapat dimasukkan dua kali dalam satu tagihan.")
            kode_terlihat.add(kode_upper)
