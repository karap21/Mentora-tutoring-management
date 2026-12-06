"""
Modul: langganan/templatetags/mentora_format.py
Deskripsi: Filter format mata uang Rupiah yang konsisten (mis. Rp 1.440.000)
           untuk seluruh template katalog, keranjang, pembayaran, invoice, & panel admin.
"""

from decimal import Decimal, InvalidOperation
from django import template

register = template.Library()


@register.filter(name="rupiah")
def rupiah(nilai) -> str:
    """Memformat angka bulat/desimal menjadi string mata uang Rupiah bertitik ribuan."""
    if nilai is None or nilai == "":
        return "Rp 0"
    try:
        angka = int(round(Decimal(str(nilai))))
    except (InvalidOperation, ValueError, TypeError):
        return f"Rp {nilai}"
    tanda = "-" if angka < 0 else ""
    format_titik = f"{abs(angka):,}".replace(",", ".")
    return f"{tanda}Rp {format_titik}"
