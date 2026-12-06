"""
Modul: akun/management/commands/seed_data.py
Deskripsi: Perintah manajemen Django (`python manage.py seed_data`) untuk mengisi
           database Mentora-LMS dengan akun uji, 7 mapel, 14 modul, 28 materi (termasuk PDF),
           70 soal tes diagnostik, 14 kuis latihan, 7 tugas, 4 achievement resmi UC-15,
           10 paket resmi BR-01, serta data contoh transaksi & antrean penilaian guru.
Keterunutan:
- SKPL Bab 2.6, UC-01 s.d. UC-18, BR-01 s.d. BR-17, NFR-01.
"""

from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from django.conf import settings
from django.core.management.base import BaseCommand
from django.utils import timezone
from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from akun.management.seed_bank import (
    ACHIEVEMENT_RESMI_UC15,
    BANK_SOAL_DIAGNOSTIK,
    DAFTAR_MAPEL_RESMI,
    PAKET_RESMI_BR01,
    RINGKASAN_KURIKULUM_MAPEL,
)
from akun.models import GuruMapel, Pengguna, ProfilSiswa
from langganan.models import Langganan, Paket, PaketMapel, Tagihan, TagihanDetail
from notifikasi.models import LogEmailProgres, Notifikasi
from pembelajaran.models import (
    Achievement,
    AchievementSiswa,
    AksesModul,
    JawabanSiswa,
    Kuis,
    Mapel,
    Materi,
    Modul,
    PengumpulanTugas,
    PercobaanKuis,
    PilihanJawaban,
    ProgresMateri,
    Soal,
    Tugas,
)
from rekomendasi.models import KuesionerMinat, Rekomendasi


class Command(BaseCommand):
    """Perintah pengisian data awal resmi Mentora-LMS secara idempoten."""

    help = "Mengisi database dengan data master resmi SKPL/DPPL, 70 soal diagnostik, materi PDF, dan akun demo."

    SANDI_DEMO = "Mentora123!"

    def handle(self, *args, **options) -> None:
        """Menjalankan seluruh tahapan seeding data master dan transaksi contoh."""
        self.stdout.write(self.style.NOTICE("Memulai seeding data lengkap Mentora-LMS..."))
        pengguna_map = self._seed_pengguna()
        mapel_map, modul_map = self._seed_mapel_modul_dan_materi()
        self._seed_penugasan_guru(pengguna_map, mapel_map)
        kuis_diag_map = self._seed_kuis_diagnostik(mapel_map)
        kuis_latihan_map, tugas_map = self._seed_kuis_latihan_dan_tugas(mapel_map, modul_map)
        paket_map = self._seed_paket_br01(mapel_map)
        ach_map = self._seed_achievement_uc15()
        self._seed_data_demo_siswa(
            pengguna_map, mapel_map, modul_map, kuis_diag_map, kuis_latihan_map, tugas_map, paket_map, ach_map
        )
        self.stdout.write(self.style.SUCCESS("Seeding Mentora-LMS selesai 100%!"))

    def _seed_pengguna(self) -> dict[str, Pengguna]:
        """Membuat akun uji Siswa, Guru, dan Admin dengan kata sandi ter-hash bcrypt."""
        siswa_andi, _ = Pengguna.objects.update_or_create(
            email="andi.pratama@mentora.id",
            defaults={"nama": "Andi Pratama", "peran": "siswa", "is_active": True},
        )
        siswa_andi.set_password(self.SANDI_DEMO)
        siswa_andi.save()
        ProfilSiswa.objects.update_or_create(
            pengguna=siswa_andi,
            defaults={
                "kelas": "XII",
                "email_orang_tua": "orangtua.andi@gmail.com",
                "persetujuan_siswa_pada": timezone.now(),
            },
        )

        siswa_siti, _ = Pengguna.objects.update_or_create(
            email="siti.aisyah@mentora.id",
            defaults={"nama": "Siti Aisyah Putri", "peran": "siswa", "is_active": True},
        )
        siswa_siti.set_password(self.SANDI_DEMO)
        siswa_siti.save()
        ProfilSiswa.objects.update_or_create(
            pengguna=siswa_siti,
            defaults={
                "kelas": "XI",
                "email_orang_tua": "orangtua.siti@gmail.com",
                "persetujuan_siswa_pada": timezone.now(),
            },
        )

        guru_sains, _ = Pengguna.objects.update_or_create(
            email="fajar.nugroho@mentora.id",
            defaults={"nama": "Fajar Nugroho, S.Pd.", "peran": "guru", "is_active": True},
        )
        guru_sains.set_password(self.SANDI_DEMO)
        guru_sains.save()

        guru_bahasa, _ = Pengguna.objects.update_or_create(
            email="ratna.dewi@mentora.id",
            defaults={"nama": "Ratna Dewi, M.Pd.", "peran": "guru", "is_active": True},
        )
        guru_bahasa.set_password(self.SANDI_DEMO)
        guru_bahasa.save()

        admin_user, _ = Pengguna.objects.update_or_create(
            email="admin@mentora.id",
            defaults={
                "nama": "Administrator Mentora",
                "peran": "admin",
                "is_active": True,
                "is_staff": True,
                "is_superuser": True,
            },
        )
        admin_user.set_password(self.SANDI_DEMO)
        admin_user.save()
        return {
            "andi": siswa_andi,
            "siti": siswa_siti,
            "guru_sains": guru_sains,
            "guru_bahasa": guru_bahasa,
            "admin": admin_user,
        }

    def _seed_mapel_modul_dan_materi(self) -> tuple[dict[str, Mapel], dict[str, dict[str, Modul]]]:
        """Membuat 7 mapel resmi, 14 modul (dasar & lanjutan), serta 28 materi bacaan & PDF."""
        mapel_map: dict[str, Mapel] = {}
        modul_map: dict[str, dict[str, Modul]] = {}
        folder_materi = Path(settings.MEDIA_ROOT) / "materi"
        folder_materi.mkdir(parents=True, exist_ok=True)

        for kode, nama in DAFTAR_MAPEL_RESMI:
            mapel_obj, _ = Mapel.objects.update_or_create(kode=kode, defaults={"nama": nama})
            mapel_map[kode] = mapel_obj
            info = RINGKASAN_KURIKULUM_MAPEL[kode]

            mod_dasar, _ = Modul.objects.update_or_create(
                mapel=mapel_obj,
                level="dasar",
                defaults={"judul": f"Modul Dasar {nama}", "urutan": 1},
            )
            mod_lanjut, _ = Modul.objects.update_or_create(
                mapel=mapel_obj,
                level="lanjutan",
                defaults={"judul": f"Modul Lanjutan {nama}", "urutan": 2},
            )
            modul_map[kode] = {"dasar": mod_dasar, "lanjutan": mod_lanjut}

            rel_pdf_dasar = f"materi/ringkasan_{kode.lower()}_dasar.pdf"
            self._buat_pdf_materi(folder_materi / f"ringkasan_{kode.lower()}_dasar.pdf", f"Modul Dasar {nama}", info["dasar_teks"])
            Materi.objects.update_or_create(
                modul=mod_dasar,
                urutan=1,
                defaults={"judul": f"Konsep Inti {nama}", "tipe": "teks", "konten_teks": info["dasar_teks"]},
            )
            Materi.objects.update_or_create(
                modul=mod_dasar,
                urutan=2,
                defaults={"judul": f"Ringkasan & Contoh Soal {nama} (PDF)", "tipe": "pdf", "konten_teks": info["dasar_teks"], "file_pdf": rel_pdf_dasar},
            )

            rel_pdf_lanjut = f"materi/ringkasan_{kode.lower()}_lanjutan.pdf"
            self._buat_pdf_materi(folder_materi / f"ringkasan_{kode.lower()}_lanjutan.pdf", f"Modul Lanjutan {nama}", info["lanjutan_teks"])
            Materi.objects.update_or_create(
                modul=mod_lanjut,
                urutan=1,
                defaults={"judul": f"Penalaran Lanjutan & HOTS {nama}", "tipe": "teks", "konten_teks": info["lanjutan_teks"]},
            )
            Materi.objects.update_or_create(
                modul=mod_lanjut,
                urutan=2,
                defaults={"judul": f"Paket Soal Seleksi {nama} (PDF)", "tipe": "pdf", "konten_teks": info["lanjutan_teks"], "file_pdf": rel_pdf_lanjut},
            )
        return mapel_map, modul_map

    def _buat_pdf_materi(self, jalur_file: Path, judul: str, isi: str) -> None:
        """Menghasilkan dokumen PDF materi ringkas menggunakan ReportLab bila belum ada."""
        if jalur_file.exists():
            return
        kanvas = canvas.Canvas(str(jalur_file), pagesize=A4)
        kanvas.setFont("Helvetica-Bold", 16)
        kanvas.drawString(50, 780, f"Mentora-LMS - {judul}")
        kanvas.setFont("Helvetica", 11)
        kanvas.drawString(50, 758, "Kurikulum Merdeka SMA Kelas X-XII")
        kanvas.line(50, 748, 545, 748)
        teks_obj = kanvas.beginText(50, 720)
        teks_obj.setFont("Helvetica", 11)
        kata_list = isi.split()
        baris_saat_ini = ""
        for kata in kata_list:
            calon = f"{baris_saat_ini} {kata}".strip()
            if len(calon) > 78:
                teks_obj.textLine(baris_saat_ini)
                baris_saat_ini = kata
            else:
                baris_saat_ini = calon
        if baris_saat_ini:
            teks_obj.textLine(baris_saat_ini)
        kanvas.drawText(teks_obj)
        kanvas.showPage()
        kanvas.save()

    def _seed_penugasan_guru(self, pengguna_map: dict[str, Pengguna], mapel_map: dict[str, Mapel]) -> None:
        """Menautkan guru sains dan guru bahasa ke seluruh 7 mata pelajaran."""
        for kode in ("MTK", "FIS", "KIM", "BIO"):
            GuruMapel.objects.get_or_create(guru=pengguna_map["guru_sains"], mapel=mapel_map[kode])
        for kode in ("BIN", "BIG", "PPK"):
            GuruMapel.objects.get_or_create(guru=pengguna_map["guru_bahasa"], mapel=mapel_map[kode])

    def _seed_kuis_diagnostik(self, mapel_map: dict[str, Mapel]) -> dict[str, Kuis]:
        """Membuat 7 kuis tes diagnostik yang masing-masing berisi 10 soal pilihan ganda."""
        kuis_diag_map: dict[str, Kuis] = {}
        for kode, mapel_obj in mapel_map.items():
            kuis_diag, _ = Kuis.objects.update_or_create(
                mapel=mapel_obj,
                jenis="diagnostik",
                modul=None,
                defaults={"judul": f"Tes Diagnostik {mapel_obj.nama}"},
            )
            kuis_diag_map[kode] = kuis_diag
            for idx, (tanya, opsi_list, idx_benar) in enumerate(BANK_SOAL_DIAGNOSTIK[kode], start=1):
                soal_obj, _ = Soal.objects.update_or_create(
                    kuis=kuis_diag,
                    urutan=idx,
                    defaults={"tipe": "pg", "pertanyaan": tanya, "bobot": 10, "kunci_isian": None},
                )
                if soal_obj.pilihan.count() != 4:
                    soal_obj.pilihan.all().delete()
                    for idx_opsi, teks_opsi in enumerate(opsi_list):
                        PilihanJawaban.objects.create(
                            soal=soal_obj,
                            teks=teks_opsi,
                            benar=(idx_opsi == idx_benar),
                        )
        return kuis_diag_map

    def _seed_kuis_latihan_dan_tugas(
        self, mapel_map: dict[str, Mapel], modul_map: dict[str, dict[str, Modul]]
    ) -> tuple[dict[str, Kuis], dict[str, Tugas]]:
        """Membuat kuis latihan (PG, isian, esai) dan tugas mandiri pada setiap mata pelajaran."""
        kuis_latihan_map: dict[str, Kuis] = {}
        tugas_map: dict[str, Tugas] = {}
        for kode, mapel_obj in mapel_map.items():
            info = RINGKASAN_KURIKULUM_MAPEL[kode]
            mod_dasar = modul_map[kode]["dasar"]
            mod_lanjut = modul_map[kode]["lanjutan"]

            kuis_dasar, _ = Kuis.objects.update_or_create(
                mapel=mapel_obj,
                modul=mod_dasar,
                jenis="latihan",
                defaults={"judul": f"Kuis Evaluasi Dasar {mapel_obj.nama}"},
            )
            self._isi_soal_latihan(kuis_dasar, info)
            kuis_latihan_map[kode] = kuis_dasar

            kuis_lanjut, _ = Kuis.objects.update_or_create(
                mapel=mapel_obj,
                modul=mod_lanjut,
                jenis="latihan",
                defaults={"judul": f"Kuis Evaluasi Lanjutan {mapel_obj.nama}"},
            )
            self._isi_soal_latihan(kuis_lanjut, info)

            tugas_obj, _ = Tugas.objects.update_or_create(
                modul=mod_dasar,
                judul=f"Tugas Mandiri {mapel_obj.nama}",
                defaults={
                    "deskripsi": info["tugas"],
                    "tenggat": timezone.now() + timedelta(days=14),
                },
            )
            tugas_map[kode] = tugas_obj
        return kuis_latihan_map, tugas_map

    def _isi_soal_latihan(self, kuis_obj: Kuis, info: dict) -> None:
        """Mengisi satu kuis latihan dengan 1 soal PG, 1 soal isian singkat, dan 1 soal esai."""
        tanya_pg, opsi_pg, idx_benar = info["pg"]
        soal_pg, _ = Soal.objects.update_or_create(
            kuis=kuis_obj,
            urutan=1,
            defaults={"tipe": "pg", "pertanyaan": tanya_pg, "bobot": 40, "kunci_isian": None},
        )
        if soal_pg.pilihan.count() != 4:
            soal_pg.pilihan.all().delete()
            for idx_opsi, teks_opsi in enumerate(opsi_pg):
                PilihanJawaban.objects.create(soal=soal_pg, teks=teks_opsi, benar=(idx_opsi == idx_benar))

        tanya_isian, kunci = info["isian"]
        Soal.objects.update_or_create(
            kuis=kuis_obj,
            urutan=2,
            defaults={"tipe": "isian", "pertanyaan": tanya_isian, "bobot": 40, "kunci_isian": kunci},
        )
        Soal.objects.update_or_create(
            kuis=kuis_obj,
            urutan=3,
            defaults={"tipe": "esai", "pertanyaan": info["esai"], "bobot": 20, "kunci_isian": None},
        )

    def _seed_paket_br01(self, mapel_map: dict[str, Mapel]) -> dict[str, Paket]:
        """Membuat 10 paket langganan resmi sesuai tabel aturan bisnis BR-01."""
        paket_map: dict[str, Paket] = {}
        for kode, nama, jenis, kode_mapel_list, harga in PAKET_RESMI_BR01:
            paket_obj, _ = Paket.objects.update_or_create(
                kode=kode,
                defaults={"nama": nama, "jenis": jenis, "harga_per_bulan": harga, "aktif": True},
            )
            paket_map[kode] = paket_obj
            PaketMapel.objects.filter(paket=paket_obj).exclude(mapel__kode__in=kode_mapel_list).delete()
            for km in kode_mapel_list:
                PaketMapel.objects.get_or_create(paket=paket_obj, mapel=mapel_map[km])
        return paket_map

    def _seed_achievement_uc15(self) -> dict[str, Achievement]:
        """Membuat 4 lencana achievement resmi SKPL UC-15 & membersihkan kode duplikat lama."""
        ach_map: dict[str, Achievement] = {}
        for kode, nama, deskripsi in ACHIEVEMENT_RESMI_UC15:
            ach_obj, _ = Achievement.objects.update_or_create(
                kode=kode,
                defaults={"nama": nama, "deskripsi": deskripsi},
            )
            ach_map[kode] = ach_obj

        peta_kode_lama = {
            "LANGKAH_PERTAMA": "ACH-01",
            "NAIK_LEVEL": "ACH-02",
            "SI_PALING_PAHAM": "ACH-02",
            "NILAI_SEMPURNA": "ACH-03",
            "RAJIN_BELAJAR": "ACH-04",
        }
        for kode_lama, kode_resmi in peta_kode_lama.items():
            ach_lama = Achievement.objects.filter(kode=kode_lama).first()
            if not ach_lama:
                continue
            ach_baru = ach_map[kode_resmi]
            for rel in AchievementSiswa.objects.filter(achievement=ach_lama):
                AchievementSiswa.objects.get_or_create(
                    siswa=rel.siswa,
                    achievement=ach_baru,
                    defaults={"diraih_pada": rel.diraih_pada},
                )
            ach_lama.delete()
        return ach_map

    def _seed_data_demo_siswa(
        self,
        pengguna_map: dict[str, Pengguna],
        mapel_map: dict[str, Mapel],
        modul_map: dict[str, dict[str, Modul]],
        kuis_diag_map: dict[str, Kuis],
        kuis_latihan_map: dict[str, Kuis],
        tugas_map: dict[str, Tugas],
        paket_map: dict[str, Paket],
        ach_map: dict[str, Achievement],
    ) -> None:
        """Menyiapkan progres lengkap untuk Andi Pratama sehingga seluruh peran siap didemokan."""
        andi = pengguna_map["andi"]
        skor_awal = {"BIN": 80, "BIG": 80, "MTK": 90, "FIS": 60, "KIM": 70, "BIO": 80, "PPK": 90}

        if not KuesionerMinat.objects.filter(siswa=andi).exists():
            KuesionerMinat.objects.create(siswa=andi, mapel_diminati=mapel_map["MTK"], tujuan_belajar="utbk")

        for kode, skor_val in skor_awal.items():
            PercobaanKuis.objects.update_or_create(
                siswa=andi,
                kuis=kuis_diag_map[kode],
                defaults={"skor_otomatis": Decimal(str(skor_val)), "skor_akhir": Decimal(str(skor_val)), "status": "selesai"},
            )

        if not Rekomendasi.objects.filter(siswa=andi).exists():
            Rekomendasi.objects.create(siswa=andi, mapel=mapel_map["FIS"], sumber="model")

        paket_sains = paket_map["BDL-SAINS"]
        tagihan, _ = Tagihan.objects.update_or_create(
            nomor_invoice="INV-20261026-0001",
            defaults={
                "siswa": andi,
                "subtotal": 1800000,
                "diskon_nominal": 360000,
                "total": 1440000,
                "nominal_bayar": 1500000,
                "kembalian": 60000,
                "status": "lunas",
                "token": "tok_demo_andi_sains_9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c4d",
                "token_berlaku_sampai": timezone.now() + timedelta(hours=72),
                "persetujuan_ortu_pada": timezone.now(),
                "dibayar_pada": timezone.now(),
            },
        )
        detail, _ = TagihanDetail.objects.update_or_create(
            tagihan=tagihan,
            paket=paket_sains,
            defaults={
                "durasi_bulan": 12,
                "harga_per_bulan": 150000,
                "subtotal": 1800000,
                "diskon_persen": 20,
                "diskon_nominal": 360000,
                "total": 1440000,
            },
        )
        Langganan.objects.update_or_create(
            siswa=andi,
            paket=paket_sains,
            defaults={
                "tagihan_detail": detail,
                "mulai": timezone.localdate() - timedelta(days=5),
                "berakhir": timezone.localdate() + timedelta(days=360),
            },
        )
        AksesModul.objects.get_or_create(
            siswa=andi,
            modul=modul_map["MTK"]["lanjutan"],
            defaults={"sumber": "pretest"},
        )

        materi_mtk_pertama = modul_map["MTK"]["dasar"].materi.first()
        if materi_mtk_pertama:
            ProgresMateri.objects.get_or_create(siswa=andi, materi=materi_mtk_pertama)

        AchievementSiswa.objects.get_or_create(siswa=andi, achievement=ach_map["ACH-01"])
        AchievementSiswa.objects.get_or_create(siswa=andi, achievement=ach_map["ACH-02"])

        # Buat 1 contoh jawaban esai & 1 berkas tugas menunggu penilaian untuk antrean Guru Sains
        kuis_mtk = kuis_latihan_map["MTK"]
        if not PercobaanKuis.objects.filter(siswa=andi, kuis=kuis_mtk).exists():
            percobaan = PercobaanKuis.objects.create(
                siswa=andi,
                kuis=kuis_mtk,
                skor_otomatis=Decimal("100.00"),
                skor_akhir=None,
                status="menunggu_penilaian",
            )
            for soal_obj in kuis_mtk.soal.all():
                if soal_obj.tipe == "pg":
                    pil_benar = soal_obj.pilihan.filter(benar=True).first()
                    JawabanSiswa.objects.create(percobaan=percobaan, soal=soal_obj, pilihan=pil_benar, poin=Decimal(str(soal_obj.bobot)))
                elif soal_obj.tipe == "isian":
                    JawabanSiswa.objects.create(percobaan=percobaan, soal=soal_obj, jawaban_teks=soal_obj.kunci_isian, poin=Decimal(str(soal_obj.bobot)))
                else:
                    JawabanSiswa.objects.create(
                        percobaan=percobaan,
                        soal=soal_obj,
                        jawaban_teks="Titik puncak parabola ditentukan melalui sumbu simetri xp = -b/(2a) = 4/2 = 2, lalu disubstitusikan menjadi yp = 4 - 8 + 3 = -1, sehingga puncaknya di (2, -1).",
                        poin=None,
                    )
            AchievementSiswa.objects.get_or_create(siswa=andi, achievement=ach_map["ACH-03"])

        folder_tugas = Path(settings.MEDIA_ROOT) / "tugas"
        folder_tugas.mkdir(parents=True, exist_ok=True)
        jalur_tugas_demo = folder_tugas / "jawaban_andi_mtk.pdf"
        self._buat_pdf_materi(jalur_tugas_demo, "Jawaban Tugas Mandiri Matematika - Andi Pratama", "Penyelesaian optimasi fungsi kuadrat oleh Andi Pratama (Kelas XII).")
        PengumpulanTugas.objects.get_or_create(
            tugas=tugas_map["MTK"],
            siswa=andi,
            defaults={"file": "tugas/jawaban_andi_mtk.pdf", "terlambat": False},
        )

        if not Notifikasi.objects.filter(pengguna=andi).exists():
            Notifikasi.objects.create(
                pengguna=andi,
                judul="Selamat Datang di Ruang Belajar Mentora-LMS",
                pesan="Paket Bundel Sains (12 Bulan) telah aktif dan Modul Lanjutan Matematika terbuka otomatis dari hasil pretest.",
                tautan="/belajar/MTK/",
            )
        LogEmailProgres.objects.get_or_create(
            siswa=andi,
            periode_mulai=timezone.localdate() - timedelta(days=14),
            periode_akhir=timezone.localdate() - timedelta(days=1),
            defaults={"status": "terkirim"},
        )
