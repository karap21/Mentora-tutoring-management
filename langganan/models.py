"""
Modul: langganan/models.py
Deskripsi: Definisi entitas transaksi POS dan langganan (`Paket`, `PaketMapel`,
           `Tagihan`, `TagihanDetail`, dan `Langganan`).
Keterunutan:
- SKPL: FR-07 s.d. FR-14, UC-05 s.d. UC-09, BR-01 s.d. BR-07, BR-10, BR-13, BR-17.
- DPPL Bab 3.2 & Materi IMPAL #5 (3-Tier Master-Header-Detail):
  Tabel 12 (`langganan_paket`), Tabel 13 (`langganan_paketmapel`),
  Tabel 14 (`langganan_tagihan`), Tabel 15 (`langganan_tagihandetail`),
  Tabel 16 (`langganan_langganan`).
"""

from typing import Optional
from django.core.exceptions import ValidationError
from django.db import models
from django.utils import timezone


class JenisPaket(models.TextChoices):
    """Enumerasi jenis produk paket belajar (`<<enumerate>>`)."""

    MAPEL = "mapel", "Mapel Satuan"
    BUNDEL = "bundel", "Bundel"


class StatusTagihan(models.TextChoices):
    """Enumerasi state siklus hidup tagihan pembayaran (`<<enumerate>>`)."""

    MENUNGGU = "menunggu", "Menunggu Pembayaran"
    LUNAS = "lunas", "Lunas"
    KEDALUWARSA = "kedaluwarsa", "Kedaluwarsa"


class Paket(models.Model):
    """Tabel 12: `langganan_paket` (Master PRODUK) — Katalog paket belajar per mapel atau bundel."""

    kode = models.CharField(max_length=50, unique=True)
    nama = models.CharField(max_length=255)
    jenis = models.CharField(max_length=50, choices=JenisPaket.choices)
    harga_per_bulan = models.IntegerField()
    aktif = models.BooleanField(default=True)

    class Meta:
        db_table = "langganan_paket"
        ordering = ["jenis", "kode"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(jenis__in=["mapel", "bundel"]),
                name="langganan_paket_jenis_check",
            ),
            models.CheckConstraint(
                condition=models.Q(harga_per_bulan__gt=0),
                name="langganan_paket_harga_positif_check",
            ),
        ]

    def __str__(self) -> str:
        """Representasi teks kode dan nama paket."""
        return f"{self.kode} - {self.nama}"

    def daftar_mapel(self):
        """Mengembalikan daftar objek `Mapel` yang tercakup dalam paket ini secara terurut."""
        from pembelajaran.models import Mapel

        return Mapel.objects.filter(paketmapel__paket=self).order_by("id")

    def clean(self) -> None:
        """Memvalidasi harga positif dan jenis paket sesuai domain aturan bisnis UC-07."""
        if self.harga_per_bulan is not None and self.harga_per_bulan <= 0:
            raise ValidationError({"harga_per_bulan": "Harga per bulan harus lebih dari Rp0."})
        if self.jenis not in JenisPaket.values:
            raise ValidationError({"jenis": "Jenis paket harus berupa mapel atau bundel."})


class PaketMapel(models.Model):
    """Tabel 13: `langganan_paketmapel` — Tabel relasi banyak-ke-banyak antara `Paket` dan `Mapel`."""

    paket = models.ForeignKey(Paket, on_delete=models.CASCADE, related_name="paket_mapel")
    mapel = models.ForeignKey("pembelajaran.Mapel", on_delete=models.PROTECT)

    class Meta:
        db_table = "langganan_paketmapel"
        ordering = ["paket_id", "mapel_id"]
        constraints = [
            models.UniqueConstraint(
                fields=["paket", "mapel"],
                name="langganan_paketmapel_paket_mapel_uniq",
            )
        ]

    def __str__(self) -> str:
        """Representasi relasi paket ke mata pelajaran."""
        return f"{self.paket.kode} -> {self.mapel.kode}"


class Tagihan(models.Model):
    """Tabel 14: `langganan_tagihan` (Header PENJUALAN) — Tagihan dan token pembayaran orang tua."""

    nomor_invoice = models.CharField(max_length=100, unique=True)
    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.PROTECT, related_name="tagihan")
    subtotal = models.IntegerField()
    diskon_nominal = models.IntegerField(default=0)
    total = models.IntegerField()
    nominal_bayar = models.IntegerField(null=True, blank=True)
    kembalian = models.IntegerField(null=True, blank=True)
    status = models.CharField(
        max_length=50,
        choices=StatusTagihan.choices,
        default=StatusTagihan.MENUNGGU,
    )
    token = models.CharField(max_length=64, unique=True)
    token_berlaku_sampai = models.DateTimeField()
    persetujuan_ortu_pada = models.DateTimeField(null=True, blank=True)
    file_invoice = models.CharField(max_length=255, null=True, blank=True)
    dibuat_pada = models.DateTimeField(default=timezone.now)
    dibayar_pada = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = "langganan_tagihan"
        ordering = ["-dibuat_pada", "-id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(status__in=["menunggu", "lunas", "kedaluwarsa"]),
                name="langganan_tagihan_status_check",
            ),
            models.CheckConstraint(
                condition=models.Q(total__gte=0) & models.Q(subtotal__gte=0),
                name="langganan_tagihan_nilai_nonnegatif_check",
            ),
        ]

    def __str__(self) -> str:
        """Representasi nomor invoice beserta status tagihan."""
        return f"{self.nomor_invoice} ({self.status})"

    def apakah_token_valid(self) -> bool:
        """Memeriksa apakah tagihan masih berstatus menunggu dan belum melewati batas 72 jam (BR-07)."""
        batas = (
            timezone.make_aware(self.token_berlaku_sampai)
            if timezone.is_naive(self.token_berlaku_sampai)
            else self.token_berlaku_sampai
        )
        return self.status == StatusTagihan.MENUNGGU and timezone.now() <= batas

    @property
    def detail_utama(self) -> Optional["TagihanDetail"]:
        """Atribut turunan (`/detail_utama`) untuk mengambil baris item utama tagihan."""
        return self.detail.select_related("paket").order_by("id").first()

    @property
    def paket(self) -> Optional[Paket]:
        """Atribut turunan (`/paket`) selaras dengan kolom DPPL Bab 3.2."""
        item = self.detail_utama
        return item.paket if item else None

    @property
    def durasi_bulan(self) -> int:
        """Atribut turunan (`/durasi_bulan`) selaras dengan kolom DPPL Bab 3.2."""
        item = self.detail_utama
        return int(item.durasi_bulan) if item else 0

    @property
    def harga_per_bulan(self) -> int:
        """Atribut turunan (`/harga_per_bulan`) selaras dengan kolom DPPL Bab 3.2."""
        item = self.detail_utama
        return int(item.harga_per_bulan) if item else 0

    @property
    def diskon_persen(self) -> int:
        """Atribut turunan (`/diskon_persen`) selaras dengan kolom DPPL Bab 3.2."""
        item = self.detail_utama
        return int(item.diskon_persen) if item else 0


class TagihanDetail(models.Model):
    """Tabel 15: `langganan_tagihandetail` (Detail PENJUALANDetail) — Snapshot harga & durasi paket."""

    tagihan = models.ForeignKey(Tagihan, on_delete=models.CASCADE, related_name="detail")
    paket = models.ForeignKey(Paket, on_delete=models.PROTECT)
    durasi_bulan = models.SmallIntegerField()
    harga_per_bulan = models.IntegerField()
    subtotal = models.IntegerField()
    diskon_persen = models.IntegerField(default=0)
    diskon_nominal = models.IntegerField(default=0)
    total = models.IntegerField()

    class Meta:
        db_table = "langganan_tagihandetail"
        ordering = ["id"]
        constraints = [
            models.CheckConstraint(
                condition=models.Q(durasi_bulan__gte=1) & models.Q(durasi_bulan__lte=12),
                name="langganan_tagihandetail_durasi_check",
            ),
        ]

    def __str__(self) -> str:
        """Representasi item detail tagihan."""
        return f"{self.tagihan.nomor_invoice} - {self.paket.kode} ({self.durasi_bulan} bln)"


class Langganan(models.Model):
    """Tabel 16: `langganan_langganan` — Masa aktif akses paket belajar siswa (BR-13)."""

    siswa = models.ForeignKey("akun.Pengguna", on_delete=models.PROTECT, related_name="langganan")
    paket = models.ForeignKey(Paket, on_delete=models.PROTECT)
    tagihan_detail = models.OneToOneField(TagihanDetail, on_delete=models.PROTECT)
    mulai = models.DateField()
    berakhir = models.DateField()

    class Meta:
        db_table = "langganan_langganan"
        ordering = ["-berakhir", "-id"]

    def __str__(self) -> str:
        """Representasi langganan siswa beserta periode aktif."""
        return f"{self.siswa.nama} - {self.paket.kode} ({self.mulai} s.d. {self.berakhir})"

    def masih_aktif(self) -> bool:
        """Mengembalikan True bila tanggal lokal hari ini berada di rentang `mulai` s.d. `berakhir` (BR-13)."""
        hari_ini = timezone.localdate()
        return self.mulai <= hari_ini <= self.berakhir

    @property
    def tagihan(self) -> Tagihan:
        """Atribut turunan (`/tagihan`) yang menghubungkan langganan ke header `Tagihan`."""
        return self.tagihan_detail.tagihan
