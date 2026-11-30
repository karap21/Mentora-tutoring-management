"""
Modul: akun/decorators.py
Deskripsi: Dekorator kontrol akses berbasis peran (`@peran_wajib`) untuk melindungi
           rute halaman Siswa, Guru, dan Admin sesuai prinsip least privilege.
Keterunutan:
- SKPL: NFR-02 (URL milik peran lain mengembalikan HTTP 403).
- DPPL Bab 2.4 (`@peran_wajib('siswa')`, `'guru'`, `'admin'`).
"""

from functools import wraps
from django.core.exceptions import PermissionDenied
from django.shortcuts import redirect


def peran_wajib(*daftar_peran: str):
    """Memastikan pengguna sudah login dan memiliki salah satu peran yang diizinkan (NFR-02)."""

    def decorator(view_func):
        @wraps(view_func)
        def _wrapped_view(request, *args, **kwargs):
            if not request.user.is_authenticated:
                return redirect("masuk")
            if not request.user.is_active:
                raise PermissionDenied("Akun Anda tidak aktif (HTTP 403).")
            if request.user.peran not in daftar_peran:
                raise PermissionDenied("Anda tidak memiliki hak akses ke halaman ini (HTTP 403).")
            return view_func(request, *args, **kwargs)

        return _wrapped_view

    return decorator
