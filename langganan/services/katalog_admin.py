"""
Modul: langganan/services/katalog_admin.py
Deskripsi: Kelas layanan (`<<control>>`) untuk pengelolaan master paket dan harga
           oleh Administrator tanpa menghapus riwayat transaksi lama.
Keterunutan:
- SKPL: FR-14, UC-07, BR-01, BR-02.
- DPPL Bab 2.4 & Bab 5.3 (`/admin-panel/paket/`).
"""

from typing import Iterable, Optional
from django.core.exceptions import ValidationError
from django.db import transaction
from langganan.models import JenisPaket, Paket, PaketMapel
from pembelajaran.models import Mapel


class ManajemenPaketService:
    """Layanan CRUD dan aktivasi/nonaktivasi paket langganan oleh Admin (UC-07)."""

    @transaction.atomic
    def simpan_paket(
        self,
        kode: str,
        nama: str,
        jenis: str,
        harga_per_bulan: int,
        daftar_mapel: Iterable[Mapel],
        paket_lama: Optional[Paket] = None,
    ) -> Paket:
        """Menambah atau memperbarui paket beserta validasi jenis mapel satuan vs bundel (UC-07)."""
        kode_bersih = (kode or "").strip().upper()
        nama_bersih = (nama or "").strip()
        mapel_list = list(daftar_mapel)

        if not kode_bersih or not nama_bersih:
            raise ValidationError("Kode dan nama paket wajib diisi.")
        if jenis not in JenisPaket.values:
            raise ValidationError("Jenis paket harus berupa mapel atau bundel.")
        if isinstance(harga_per_bulan, bool) or not isinstance(harga_per_bulan, int) or harga_per_bulan <= 0:
            raise ValidationError("Harga per bulan harus berupa bilangan bulat lebih dari Rp0.")
        if not mapel_list:
            raise ValidationError("Pilih minimal satu mata pelajaran untuk paket ini.")
        if jenis == JenisPaket.MAPEL and len(mapel_list) > 1:
            raise ValidationError("Paket jenis mapel satuan hanya boleh berisi tepat 1 mata pelajaran.")
        if jenis == JenisPaket.BUNDEL and len(mapel_list) < 2:
            raise ValidationError("Paket jenis bundel wajib mencakup minimal 2 mata pelajaran.")

        qs_duplikat = Paket.objects.filter(kode__iexact=kode_bersih)
        if paket_lama is not None:
            qs_duplikat = qs_duplikat.exclude(pk=paket_lama.pk)
        if qs_duplikat.exists():
            raise ValidationError("Kode paket sudah digunakan.")

        if paket_lama is None:
            paket_obj = Paket.objects.create(
                kode=kode_bersih,
                nama=nama_bersih,
                jenis=jenis,
                harga_per_bulan=harga_per_bulan,
                aktif=True,
            )
        else:
            paket_obj = paket_lama
            paket_obj.kode = kode_bersih
            paket_obj.nama = nama_bersih
            paket_obj.jenis = jenis
            paket_obj.harga_per_bulan = harga_per_bulan
            paket_obj.save()

        id_baru = [m.id for m in mapel_list]
        PaketMapel.objects.filter(paket=paket_obj).exclude(mapel_id__in=id_baru).delete()
        for mapel_obj in mapel_list:
            PaketMapel.objects.get_or_create(paket=paket_obj, mapel=mapel_obj)
        return paket_obj

    @transaction.atomic
    def ubah_status_aktif(self, paket: Paket, aktif: bool) -> Paket:
        """Mengaktifkan atau menonaktifkan paket tanpa menghapus riwayat transaksinya (UC-07)."""
        paket.aktif = bool(aktif)
        paket.save(update_fields=["aktif"])
        return paket
