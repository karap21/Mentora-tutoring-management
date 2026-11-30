-- ============================================================================
-- Berkas   : sql/01_create_tabel.sql
-- Deskripsi: Skrip DDL PostgreSQL 16 untuk 26 tabel Mentora-LMS sesuai urutan
--            topologis 3-Tier (Master -> Transaction Header -> Transaction Detail).
-- Acuan    : SKPL & DPPL Mentora-LMS Bab 3.2 serta Materi IMPAL #5 (Basis Data).
-- ============================================================================

-- Penghapusan tabel secara terbalik (Tier 3 -> Tier 2 -> Tier 1) bila sudah ada
DROP TABLE IF EXISTS notifikasi_logemailprogres CASCADE;
DROP TABLE IF EXISTS notifikasi_notifikasi CASCADE;
DROP TABLE IF EXISTS rekomendasi_rekomendasi CASCADE;
DROP TABLE IF EXISTS rekomendasi_kuesionerminat CASCADE;
DROP TABLE IF EXISTS pembelajaran_achievementsiswa CASCADE;
DROP TABLE IF EXISTS pembelajaran_aksesmodul CASCADE;
DROP TABLE IF EXISTS pembelajaran_pengumpulantugas CASCADE;
DROP TABLE IF EXISTS pembelajaran_jawabansiswa CASCADE;
DROP TABLE IF EXISTS pembelajaran_percobaankuis CASCADE;
DROP TABLE IF EXISTS pembelajaran_progresmateri CASCADE;
DROP TABLE IF EXISTS langganan_langganan CASCADE;
DROP TABLE IF EXISTS langganan_tagihandetail CASCADE;
DROP TABLE IF EXISTS langganan_tagihan CASCADE;
DROP TABLE IF EXISTS langganan_paketmapel CASCADE;
DROP TABLE IF EXISTS langganan_paket CASCADE;
DROP TABLE IF EXISTS pembelajaran_tugas CASCADE;
DROP TABLE IF EXISTS pembelajaran_achievement CASCADE;
DROP TABLE IF EXISTS pembelajaran_pilihanjawaban CASCADE;
DROP TABLE IF EXISTS pembelajaran_soal CASCADE;
DROP TABLE IF EXISTS pembelajaran_kuis CASCADE;
DROP TABLE IF EXISTS pembelajaran_materi CASCADE;
DROP TABLE IF EXISTS pembelajaran_modul CASCADE;
DROP TABLE IF EXISTS akun_gurumapel CASCADE;
DROP TABLE IF EXISTS pembelajaran_mapel CASCADE;
DROP TABLE IF EXISTS akun_profilsiswa CASCADE;
DROP TABLE IF EXISTS akun_pengguna CASCADE;

-- ============================================================================
-- TIER 1 & 2: TABEL MASTER INDEPENDEN DAN MASTER TURUNAN (TABEL 1 s.d. 13)
-- ============================================================================

-- Tabel 1: akun_pengguna (Master Pengguna: Siswa, Guru, Admin)
CREATE TABLE akun_pengguna (
    id BIGSERIAL PRIMARY KEY,
    password VARCHAR(128) NOT NULL,
    last_login TIMESTAMPTZ NULL,
    email VARCHAR(255) NOT NULL UNIQUE,
    nama VARCHAR(255) NOT NULL,
    peran VARCHAR(50) NOT NULL,
    is_active BOOLEAN NOT NULL DEFAULT TRUE,
    is_staff BOOLEAN NOT NULL DEFAULT FALSE,
    is_superuser BOOLEAN NOT NULL DEFAULT FALSE,
    date_joined TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT akun_pengguna_peran_check CHECK (peran IN ('siswa', 'guru', 'admin'))
);

-- Tabel 2: akun_profilsiswa (Master Profil Siswa SMA)
CREATE TABLE akun_profilsiswa (
    id BIGSERIAL PRIMARY KEY,
    pengguna_id BIGINT NOT NULL UNIQUE REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    kelas VARCHAR(10) NOT NULL,
    email_orang_tua VARCHAR(255) NOT NULL,
    persetujuan_siswa_pada TIMESTAMPTZ NOT NULL,
    CONSTRAINT akun_profilsiswa_kelas_check CHECK (kelas IN ('X', 'XI', 'XII'))
);

-- Tabel 3: pembelajaran_mapel (Master 7 Mata Pelajaran Kurikulum Merdeka)
CREATE TABLE pembelajaran_mapel (
    id BIGSERIAL PRIMARY KEY,
    kode VARCHAR(50) NOT NULL UNIQUE,
    nama VARCHAR(255) NOT NULL
);

-- Tabel 4: akun_gurumapel (Relasi Guru Pengampu ke Mapel)
CREATE TABLE akun_gurumapel (
    id BIGSERIAL PRIMARY KEY,
    guru_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    mapel_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    CONSTRAINT akun_gurumapel_guru_mapel_uniq UNIQUE (guru_id, mapel_id)
);

-- Tabel 5: pembelajaran_modul (Master Modul Dasar & Lanjutan)
CREATE TABLE pembelajaran_modul (
    id BIGSERIAL PRIMARY KEY,
    mapel_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    judul VARCHAR(255) NOT NULL,
    level VARCHAR(50) NOT NULL,
    urutan SMALLINT NOT NULL,
    CONSTRAINT pembelajaran_modul_level_check CHECK (level IN ('dasar', 'lanjutan'))
);

-- Tabel 6: pembelajaran_materi (Master Konten Materi Teks/PDF)
CREATE TABLE pembelajaran_materi (
    id BIGSERIAL PRIMARY KEY,
    modul_id BIGINT NOT NULL REFERENCES pembelajaran_modul(id) ON DELETE CASCADE,
    judul VARCHAR(255) NOT NULL,
    tipe VARCHAR(50) NOT NULL,
    konten_teks TEXT NULL,
    file_pdf VARCHAR(255) NULL,
    gambar VARCHAR(255) NULL,
    urutan SMALLINT NOT NULL,
    CONSTRAINT pembelajaran_materi_tipe_check CHECK (tipe IN ('teks', 'pdf'))
);

-- Tabel 7: pembelajaran_kuis (Master Kuis Diagnostik & Latihan)
CREATE TABLE pembelajaran_kuis (
    id BIGSERIAL PRIMARY KEY,
    mapel_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    modul_id BIGINT NULL REFERENCES pembelajaran_modul(id) ON DELETE CASCADE,
    judul VARCHAR(255) NOT NULL,
    jenis VARCHAR(50) NOT NULL,
    CONSTRAINT pembelajaran_kuis_jenis_check CHECK (jenis IN ('diagnostik', 'latihan'))
);

-- Tabel 8: pembelajaran_soal (Master Soal PG, Isian, Esai)
CREATE TABLE pembelajaran_soal (
    id BIGSERIAL PRIMARY KEY,
    kuis_id BIGINT NOT NULL REFERENCES pembelajaran_kuis(id) ON DELETE CASCADE,
    tipe VARCHAR(50) NOT NULL,
    pertanyaan TEXT NOT NULL,
    kunci_isian TEXT NULL,
    bobot SMALLINT NOT NULL,
    urutan SMALLINT NOT NULL,
    CONSTRAINT pembelajaran_soal_tipe_check CHECK (tipe IN ('pg', 'isian', 'esai')),
    CONSTRAINT pembelajaran_soal_bobot_positif_check CHECK (bobot > 0)
);

-- Tabel 9: pembelajaran_pilihanjawaban (Master Opsi Pilihan Ganda)
CREATE TABLE pembelajaran_pilihanjawaban (
    id BIGSERIAL PRIMARY KEY,
    soal_id BIGINT NOT NULL REFERENCES pembelajaran_soal(id) ON DELETE CASCADE,
    teks VARCHAR(255) NOT NULL,
    benar BOOLEAN NOT NULL DEFAULT FALSE
);

-- Tabel 10: pembelajaran_achievement (Master Lencana Pencapaian)
CREATE TABLE pembelajaran_achievement (
    id BIGSERIAL PRIMARY KEY,
    kode VARCHAR(50) NOT NULL UNIQUE,
    nama VARCHAR(255) NOT NULL,
    deskripsi TEXT NOT NULL
);

-- Tabel 11: pembelajaran_tugas (Master Instruksi Tugas Mandiri)
CREATE TABLE pembelajaran_tugas (
    id BIGSERIAL PRIMARY KEY,
    modul_id BIGINT NOT NULL REFERENCES pembelajaran_modul(id) ON DELETE CASCADE,
    judul VARCHAR(255) NOT NULL,
    deskripsi TEXT NOT NULL,
    tenggat TIMESTAMPTZ NOT NULL
);

-- Tabel 12: langganan_paket (Master PRODUK Paket Langganan BR-01)
CREATE TABLE langganan_paket (
    id BIGSERIAL PRIMARY KEY,
    kode VARCHAR(50) NOT NULL UNIQUE,
    nama VARCHAR(255) NOT NULL,
    jenis VARCHAR(50) NOT NULL,
    harga_per_bulan INTEGER NOT NULL,
    aktif BOOLEAN NOT NULL DEFAULT TRUE,
    CONSTRAINT langganan_paket_jenis_check CHECK (jenis IN ('mapel', 'bundel')),
    CONSTRAINT langganan_paket_harga_positif_check CHECK (harga_per_bulan > 0)
);

-- Tabel 13: langganan_paketmapel (Relasi Paket ke Mapel)
CREATE TABLE langganan_paketmapel (
    id BIGSERIAL PRIMARY KEY,
    paket_id BIGINT NOT NULL REFERENCES langganan_paket(id) ON DELETE CASCADE,
    mapel_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    CONSTRAINT langganan_paketmapel_paket_mapel_uniq UNIQUE (paket_id, mapel_id)
);

-- ============================================================================
-- TIER 2 & 3: TABEL HEADER TRANSAKSI & DETAIL AKTIVITAS (TABEL 14 s.d. 26)
-- ============================================================================

-- Tabel 14: langganan_tagihan (Header Transaksi PENJUALAN)
CREATE TABLE langganan_tagihan (
    id BIGSERIAL PRIMARY KEY,
    nomor_invoice VARCHAR(100) NOT NULL UNIQUE,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE RESTRICT,
    subtotal INTEGER NOT NULL,
    diskon_nominal INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    nominal_bayar INTEGER NULL,
    kembalian INTEGER NULL,
    status VARCHAR(50) NOT NULL DEFAULT 'menunggu',
    token VARCHAR(64) NOT NULL UNIQUE,
    token_berlaku_sampai TIMESTAMPTZ NOT NULL,
    persetujuan_ortu_pada TIMESTAMPTZ NULL,
    file_invoice VARCHAR(255) NULL,
    dibuat_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    dibayar_pada TIMESTAMPTZ NULL,
    CONSTRAINT langganan_tagihan_status_check CHECK (status IN ('menunggu', 'lunas', 'kedaluwarsa')),
    CONSTRAINT langganan_tagihan_nilai_nonnegatif_check CHECK (total >= 0 AND subtotal >= 0)
);

-- Tabel 15: langganan_tagihandetail (Detail Transaksi PENJUALANDetail)
CREATE TABLE langganan_tagihandetail (
    id BIGSERIAL PRIMARY KEY,
    tagihan_id BIGINT NOT NULL REFERENCES langganan_tagihan(id) ON DELETE CASCADE,
    paket_id BIGINT NOT NULL REFERENCES langganan_paket(id) ON DELETE RESTRICT,
    durasi_bulan SMALLINT NOT NULL,
    harga_per_bulan INTEGER NOT NULL,
    subtotal INTEGER NOT NULL,
    diskon_persen INTEGER NOT NULL DEFAULT 0,
    diskon_nominal INTEGER NOT NULL DEFAULT 0,
    total INTEGER NOT NULL,
    CONSTRAINT langganan_tagihandetail_durasi_check CHECK (durasi_bulan BETWEEN 1 AND 12)
);

-- Tabel 16: langganan_langganan (Masa Aktif Langganan Siswa)
CREATE TABLE langganan_langganan (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE RESTRICT,
    paket_id BIGINT NOT NULL REFERENCES langganan_paket(id) ON DELETE RESTRICT,
    tagihan_detail_id BIGINT NOT NULL UNIQUE REFERENCES langganan_tagihandetail(id) ON DELETE RESTRICT,
    mulai DATE NOT NULL,
    berakhir DATE NOT NULL
);

-- Tabel 17: pembelajaran_progresmateri (Catatan Penyelesaian Materi)
CREATE TABLE pembelajaran_progresmateri (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    materi_id BIGINT NOT NULL REFERENCES pembelajaran_materi(id) ON DELETE CASCADE,
    selesai_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pembelajaran_progresmateri_siswa_materi_uniq UNIQUE (siswa_id, materi_id)
);

-- Tabel 18: pembelajaran_percobaankuis (Header Percobaan Kuis Siswa)
CREATE TABLE pembelajaran_percobaankuis (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    kuis_id BIGINT NOT NULL REFERENCES pembelajaran_kuis(id) ON DELETE CASCADE,
    skor_otomatis NUMERIC(5, 2) NULL,
    skor_akhir NUMERIC(5, 2) NULL,
    status VARCHAR(50) NOT NULL,
    dikumpulkan_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pembelajaran_percobaankuis_status_check CHECK (status IN ('menunggu_penilaian', 'selesai'))
);

-- Tabel 19: pembelajaran_jawabansiswa (Detail Jawaban Kuis per Soal)
CREATE TABLE pembelajaran_jawabansiswa (
    id BIGSERIAL PRIMARY KEY,
    percobaan_id BIGINT NOT NULL REFERENCES pembelajaran_percobaankuis(id) ON DELETE CASCADE,
    soal_id BIGINT NOT NULL REFERENCES pembelajaran_soal(id) ON DELETE CASCADE,
    pilihan_id BIGINT NULL REFERENCES pembelajaran_pilihanjawaban(id) ON DELETE SET NULL,
    jawaban_teks TEXT NULL,
    poin NUMERIC(5, 2) NULL,
    catatan_guru TEXT NULL,
    dinilai_oleh_id BIGINT NULL REFERENCES akun_pengguna(id) ON DELETE SET NULL,
    dinilai_pada TIMESTAMPTZ NULL
);

-- Tabel 20: pembelajaran_pengumpulantugas (Transaksi Pengumpulan Tugas Mandiri)
CREATE TABLE pembelajaran_pengumpulantugas (
    id BIGSERIAL PRIMARY KEY,
    tugas_id BIGINT NOT NULL REFERENCES pembelajaran_tugas(id) ON DELETE CASCADE,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    file VARCHAR(255) NOT NULL,
    dikumpulkan_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    terlambat BOOLEAN NOT NULL DEFAULT FALSE,
    nilai SMALLINT NULL,
    catatan TEXT NULL,
    dinilai_oleh_id BIGINT NULL REFERENCES akun_pengguna(id) ON DELETE SET NULL,
    dinilai_pada TIMESTAMPTZ NULL,
    CONSTRAINT pembelajaran_pengumpulantugas_nilai_check CHECK (nilai IS NULL OR (nilai >= 0 AND nilai <= 100))
);

-- Tabel 21: pembelajaran_aksesmodul (Bukti Pembukaan Kunci Modul Lanjutan)
CREATE TABLE pembelajaran_aksesmodul (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    modul_id BIGINT NOT NULL REFERENCES pembelajaran_modul(id) ON DELETE CASCADE,
    sumber VARCHAR(50) NOT NULL,
    dibuka_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pembelajaran_aksesmodul_siswa_modul_uniq UNIQUE (siswa_id, modul_id),
    CONSTRAINT pembelajaran_aksesmodul_sumber_check CHECK (sumber IN ('pretest', 'kuis_dasar'))
);

-- Tabel 22: pembelajaran_achievementsiswa (Pencapaian Lencana oleh Siswa)
CREATE TABLE pembelajaran_achievementsiswa (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    achievement_id BIGINT NOT NULL REFERENCES pembelajaran_achievement(id) ON DELETE CASCADE,
    diraih_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT pembelajaran_achievementsiswa_siswa_ach_uniq UNIQUE (siswa_id, achievement_id)
);

-- Tabel 23: rekomendasi_kuesionerminat (Riwayat Kuesioner Minat & Tujuan Belajar)
CREATE TABLE rekomendasi_kuesionerminat (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    mapel_diminati_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    tujuan_belajar VARCHAR(50) NOT NULL,
    diisi_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT rekomendasi_kuesioner_tujuan_check CHECK (tujuan_belajar IN ('utbk', 'rapor', 'olimpiade'))
);

-- Tabel 24: rekomendasi_rekomendasi (Hasil Prediksi Mapel Prioritas AI / Fallback)
CREATE TABLE rekomendasi_rekomendasi (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    mapel_id BIGINT NOT NULL REFERENCES pembelajaran_mapel(id) ON DELETE RESTRICT,
    sumber VARCHAR(50) NOT NULL,
    dibuat_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT rekomendasi_rekomendasi_sumber_check CHECK (sumber IN ('model', 'fallback'))
);

-- Tabel 25: notifikasi_notifikasi (Notifikasi In-App Pengguna)
CREATE TABLE notifikasi_notifikasi (
    id BIGSERIAL PRIMARY KEY,
    pengguna_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    judul VARCHAR(255) NOT NULL,
    pesan TEXT NOT NULL,
    tautan VARCHAR(255) NULL,
    dibaca BOOLEAN NOT NULL DEFAULT FALSE,
    dibuat_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Tabel 26: notifikasi_logemailprogres (Log Email Progres 14 Hari ke Orang Tua)
CREATE TABLE notifikasi_logemailprogres (
    id BIGSERIAL PRIMARY KEY,
    siswa_id BIGINT NOT NULL REFERENCES akun_pengguna(id) ON DELETE CASCADE,
    periode_mulai DATE NOT NULL,
    periode_akhir DATE NOT NULL,
    status VARCHAR(50) NOT NULL,
    dikirim_pada TIMESTAMPTZ NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT notifikasi_logemailprogres_status_check CHECK (status IN ('terkirim', 'gagal'))
);

-- Indeks Foreign Key untuk optimasi kueri relasional
CREATE INDEX idx_gurumapel_guru ON akun_gurumapel(guru_id);
CREATE INDEX idx_gurumapel_mapel ON akun_gurumapel(mapel_id);
CREATE INDEX idx_modul_mapel ON pembelajaran_modul(mapel_id);
CREATE INDEX idx_materi_modul ON pembelajaran_materi(modul_id);
CREATE INDEX idx_kuis_mapel ON pembelajaran_kuis(mapel_id);
CREATE INDEX idx_kuis_modul ON pembelajaran_kuis(modul_id);
CREATE INDEX idx_soal_kuis ON pembelajaran_soal(kuis_id);
CREATE INDEX idx_pilihan_soal ON pembelajaran_pilihanjawaban(soal_id);
CREATE INDEX idx_tugas_modul ON pembelajaran_tugas(modul_id);
CREATE INDEX idx_paketmapel_paket ON langganan_paketmapel(paket_id);
CREATE INDEX idx_paketmapel_mapel ON langganan_paketmapel(mapel_id);
CREATE INDEX idx_tagihan_siswa ON langganan_tagihan(siswa_id);
CREATE INDEX idx_tagihandetail_tagihan ON langganan_tagihandetail(tagihan_id);
CREATE INDEX idx_langganan_siswa ON langganan_langganan(siswa_id);
CREATE INDEX idx_progres_siswa ON pembelajaran_progresmateri(siswa_id);
CREATE INDEX idx_percobaan_siswa ON pembelajaran_percobaankuis(siswa_id);
CREATE INDEX idx_percobaan_kuis ON pembelajaran_percobaankuis(kuis_id);
CREATE INDEX idx_jawaban_percobaan ON pembelajaran_jawabansiswa(percobaan_id);
CREATE INDEX idx_pengumpulan_tugas ON pembelajaran_pengumpulantugas(tugas_id);
CREATE INDEX idx_pengumpulan_siswa ON pembelajaran_pengumpulantugas(siswa_id);
CREATE INDEX idx_rekomendasi_siswa ON rekomendasi_rekomendasi(siswa_id);
CREATE INDEX idx_notifikasi_pengguna ON notifikasi_notifikasi(pengguna_id);
CREATE INDEX idx_logemail_siswa ON notifikasi_logemailprogres(siswa_id);
