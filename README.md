# Mentora-LMS — Platform Belajar Mandiri Siswa SMA Terintegrasi AI

Mentora-LMS adalah aplikasi web *Learning Management System* (LMS) berbasis model berlangganan untuk siswa SMA Kelas X–XII Kurikulum Merdeka. Proyek ini dikembangkan untuk memenuhi Tugas Besar **Implementasi dan Pengujian Perangkat Lunak (IMPAL)** dengan mengacu penuh pada dokumen **SKPL**, **DPPL**, dan prinsip konstruksi perangkat lunak IMPAL (arsitektur tiga lapis BCE/MVT, basis data relasional 3-Tier, *defensive programming*, keamanan hashing `bcrypt`, serta kualitas *OO Metrics*).

---

## 1. Deskripsi Fungsional Perangkat Lunak

Mentora-LMS melayani empat kelompok pengguna utama:

1. **Siswa SMA (Kelas X, XI, XII)**:
   - Mendaftar akun mandiri dengan persetujuan Syarat & Ketentuan (`UC-01`), masuk/keluar sesi (`UC-02`), mengisi kuesioner minat serta mengerjakan 7 tes diagnostik pilihan ganda (`UC-03`), dan dapat mengisi ulang kuesioner dari halaman profil (`FR-25`).
   - Memilih paket dari katalog atau mencari kode paket (`UC-05`), memilih durasi 1–12 bulan dengan diskon otomatis 20% khusus durasi 12 bulan (`UC-06`), memantau riwayat transaksi, dan mengunduh ulang Invoice PDF (`UC-09`).
   - Menerima rekomendasi mata pelajaran prioritas dari model **Decision Tree** (beserta *fallback* otomatis bila model gagal, `UC-17`), mempelajari materi teks/gambar/PDF sesuai langganan aktif, membuka **Modul Lanjutan** secara adaptif bila skor Pretest >= 85 (`BR-08`) atau seluruh Kuis Dasar >= 75 (`BR-09`) (`UC-12`), mengerjakan kuis latihan & mengunggah tugas mandiri (`UC-13`), serta melihat *Gradebook* dan lencana *Achievement* (`UC-15`).
2. **Orang Tua / Wali (Tanpa Akun Login)**:
   - Menerima email tagihan berisi tautan pembayaran bertoken acak sekali pakai (berlaku 72 jam), menyetujui Syarat & Ketentuan atas nama siswa, melakukan pembayaran simulasi, melihat kembalian, serta menerima & mengunduh Invoice PDF resmi (`UC-08`).
   - Menerima laporan perkembangan belajar siswa secara berkala setiap **14 hari** melalui email (`UC-18`).
3. **Guru / Tutor Pengampu**:
   - Memantau progres penyelesaian materi, rata-rata nilai, dan status pembukaan Modul Lanjutan siswa berlangganan pada mata pelajaran yang diampu (`UC-16`).
   - Menilai jawaban esai kuis (0 s.d. bobot soal) dan berkas tugas mandiri (0–100) beserta catatan umpan balik yang langsung memicu notifikasi *in-app* ke siswa (`UC-14`).
4. **Administrator**:
   - Mengelola akun guru dan penugasan mata pelajaran (`UC-04`), paket langganan & tarif bulanan (`UC-07`), modul & materi pembelajaran (`UC-10`), serta kuis diagnostik/latihan & bank soal (`UC-11`).

---

## 2. Panduan Instalasi & Konfigurasi Lokal (`NFR-12`)

### Prasyarat Lingkungan
- **Python 3.12+**
- **PostgreSQL 16** (berjalan di `127.0.0.1:5432`)
- **Mailpit** (opsional saat demo email lokal; SMTP di `127.0.0.1:1025` dan Web UI di `http://127.0.0.1:8025`)

### Langkah Instalasi
1. Masuk ke direktori aplikasi dan aktifkan *virtual environment*:
   ```powershell
   cd "Mentora-tutoring-management"
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
2. Buat database PostgreSQL bernama `mentora_tubes` (sesuaikan variabel lingkungan `DB_NAME`, `DB_USER`, `DB_PASSWORD`, `DB_HOST`, `DB_PORT` bila kredensial PostgreSQL lokal Anda berbeda dari default `postgres` / `admin`):
   ```sql
   CREATE DATABASE mentora_tubes;
   ```
3. Jalankan migrasi skema Django ORM dan pengisian data awal resmi (`seed_data`):
   ```powershell
   python manage.py migrate
   python manage.py seed_data
   ```
   *(Alternatif basis data murni SQL sesuai tugas IMPAL Basis Data tersedia pada berkas `sql/01_create_tabel.sql` dan `sql/02_insert_data.sql`.)*
4. Jalankan server lokal Django:
   ```powershell
   python manage.py runserver
   ```
5. Buka peramban Chrome atau Firefox di `http://127.0.0.1:8000/`.

---

## 3. Panduan Pengenalan Cepat (Akun Uji Demo)

Perintah `python manage.py seed_data` menyiapkan seluruh 7 mata pelajaran, 10 paket resmi `BR-01`, 70 soal tes diagnostik, 14 kuis latihan, materi PDF, serta akun demo berikut (seluruh kata sandi disimpan dalam hash `bcrypt_sha256` dengan sandi asli **`Mentora123!`**):

| Peran | Email Login | Kata Sandi | Keterangan |
| :--- | :--- | :--- | :--- |
| **Siswa** | `andi.pratama@mentora.id` | `Mentora123!` | Kelas XII, langganan aktif `BDL-SAINS` (12 bulan) |
| **Siswa** | `siti.aisyah@mentora.id` | `Mentora123!` | Kelas XI, siap dicoba untuk alur onboarding/pemesanan baru |
| **Guru Sains** | `fajar.nugroho@mentora.id` | `Mentora123!` | Mengampu `MTK`, `FIS`, `KIM`, `BIO` (ada antrean siap dinilai) |
| **Guru Bahasa/PPK** | `ratna.dewi@mentora.id` | `Mentora123!` | Mengampu `BIN`, `BIG`, `PPK` |
| **Admin** | `admin@mentora.id` | `Mentora123!` | Akses penuh `/admin-panel/guru/`, `/paket/`, `/materi/` |

---

## 4. Manual Referensi Antarmuka (27 Rute Halaman DPPL)

- **Publik & Orang Tua**: `/` (Beranda & Simulasi), `/syarat-ketentuan/`, `/akun/daftar/`, `/akun/masuk/`, `/bayar/<token>/`, `/bayar/<token>/selesai/`.
- **Siswa**: `/siswa/` (Dasbor), `/siswa/kuesioner/`, `/siswa/tes-diagnostik/<mapel>/`, `/langganan/katalog/`, `/langganan/keranjang/`, `/langganan/riwayat-transaksi/`, `/belajar/`, `/belajar/<mapel>/`, `/belajar/materi/<id>/`, `/belajar/kuis/<id>/`, `/belajar/kuis/hasil/<id>/`, `/belajar/tugas/<id>/`, `/siswa/nilai/`, `/siswa/achievement/`, `/siswa/profil/`.
- **Guru**: `/guru/` (Dasbor Pemantauan), `/guru/siswa/<id>/<mapel>/`, `/guru/penilaian/`, `/guru/penilaian/<id>/`.
- **Admin**: `/admin-panel/guru/`, `/admin-panel/paket/`, `/admin-panel/materi/`, `/admin-panel/materi/<modul>/kuis/`.

---

## 5. Panduan Administrator Sistem, Pelatihan AI (Faker + Decision Tree), & Pengujian

### A. Pembuatan Dataset Sintetis (Faker `id_ID`) & Pelatihan Model Decision Tree
Dataset publik di Kaggle tidak memuat kombinasi spesifik 7 mata pelajaran Kurikulum Merdeka SMA + tujuan UTBK/Rapor/Olimpiade + aturan prioritas `AI-04`. Oleh karena itu, skrip `ml_training/generate_dataset.py` menggabungkan `numpy`, `pandas`, dan `Faker('id_ID')` untuk menghasilkan 1.000 baris data sintetis (`dataset_sintetis.csv` dan `dataset_profil_siswa_faker.csv`):
```powershell
python ml_training/generate_dataset.py
python ml_training/train_model.py
```
Artefak yang dihasilkan otomatis:
- `rekomendasi/ml/model_rekomendasi.joblib` (model runtime aplikasi)
- `ml_training/laporan_evaluasi.txt` (*classification report* & hasil 5-fold CV)
- `ml_training/confusion_matrix.png` (*confusion matrix* 7x7)
- `ml_training/pohon.png` (visualisasi pohon keputusan)

### B. Pengiriman Email Laporan Progres Dua Mingguan (`UC-18`)
Saat demo atau penjadwalan *cron/Task Scheduler* 14 harian, jalankan perintah berikut (pastikan Mailpit aktif di port `1025` bila ingin melihat tampilan email masuk di `http://127.0.0.1:8025`):
```powershell
python manage.py kirim_laporan_progres
```

### C. Menjalankan Pengujian Otomatis (`pytest`) & Analisis OO Metrics
```powershell
pytest -v
python ml_training/hitung_oo_metrics.py
```
