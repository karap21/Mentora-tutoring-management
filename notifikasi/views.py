"""
Modul: notifikasi/views.py
Deskripsi: View tipis (`<<boundary>>`) untuk menandai satu atau seluruh notifikasi
           in-app pengguna menjadi sudah dibaca.
Keterunutan: SKPL FR-29, UC-18.
"""

from django.shortcuts import get_object_or_404, redirect
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST
from akun.decorators import peran_wajib
from notifikasi.models import Notifikasi


def _rute_dasbor_peran(user) -> str:
    """Menentukan nama rute dasbor yang sesuai dengan peran pengguna aktif."""
    if user.adalah_admin():
        return "kelola_guru"
    if user.adalah_guru():
        return "dasbor_guru"
    return "dasbor_siswa"


@peran_wajib("siswa", "guru", "admin")
@require_POST
def baca_notifikasi_view(request, notifikasi_id: int):
    """Menandai satu notifikasi milik pengguna menjadi dibaca lalu mengarahkan ke tautannya."""
    notif = get_object_or_404(Notifikasi, pk=notifikasi_id, pengguna=request.user)
    notif.tandai_dibaca()
    if notif.tautan and url_has_allowed_host_and_scheme(
        notif.tautan,
        allowed_hosts={request.get_host()},
        require_https=request.is_secure(),
    ):
        return redirect(notif.tautan)
    return redirect(_rute_dasbor_peran(request.user))


@peran_wajib("siswa", "guru", "admin")
@require_POST
def baca_semua_notifikasi_view(request):
    """Menandai seluruh notifikasi belum dibaca milik pengguna menjadi sudah dibaca."""
    Notifikasi.objects.filter(pengguna=request.user, dibaca=False).update(dibaca=True)
    return redirect(_rute_dasbor_peran(request.user))
