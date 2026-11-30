"""
Modul: pembelajaran/admin.py
Deskripsi: Registrasi model modul pembelajaran, kuis, tugas, dan achievement di Django Admin.
Keterunutan: DPPL Bab 5.3 (`/django-admin/`).
"""

from django.contrib import admin
from .models import (
    Mapel,
    Modul,
    Materi,
    Kuis,
    Soal,
    PilihanJawaban,
    Achievement,
    Tugas,
    ProgresMateri,
    PercobaanKuis,
    JawabanSiswa,
    PengumpulanTugas,
    AksesModul,
    AchievementSiswa,
)

admin.site.register(Mapel)
admin.site.register(Modul)
admin.site.register(Materi)
admin.site.register(Kuis)
admin.site.register(Soal)
admin.site.register(PilihanJawaban)
admin.site.register(Achievement)
admin.site.register(Tugas)
admin.site.register(ProgresMateri)
admin.site.register(PercobaanKuis)
admin.site.register(JawabanSiswa)
admin.site.register(PengumpulanTugas)
admin.site.register(AksesModul)
admin.site.register(AchievementSiswa)
