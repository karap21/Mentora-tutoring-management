-- ============================================================================
-- Berkas   : sql/02_insert_data.sql
-- Deskripsi: Skrip DML pengisian data awal (minimal 2+ baris realistis per tabel)
--            untuk seluruh 26 tabel Mentora-LMS sesuai urutan topologis FK.
-- Keamanan : Seluruh kata sandi disimpan dalam format hash bcrypt_sha256 (NFR-01).
--            Kata sandi akun demo: Mentora123!
-- ============================================================================

-- Tabel 1: akun_pengguna (Siswa, Guru, Admin)
INSERT INTO akun_pengguna (id, password, last_login, email, nama, peran, is_active, is_staff, is_superuser, date_joined) VALUES
(1, 'bcrypt_sha256$$2b$12$Qd5iwpkw0Pv.J.o2mkUrKuB9VkaODQwqxt2AEzfFbpBb3/8khzNOG', NULL, 'andi.pratama@mentora.id', 'Andi Pratama', 'siswa', TRUE, FALSE, FALSE, '2026-10-20 08:00:00+07'),
(2, 'bcrypt_sha256$$2b$12$Qd5iwpkw0Pv.J.o2mkUrKuB9VkaODQwqxt2AEzfFbpBb3/8khzNOG', NULL, 'siti.aisyah@mentora.id', 'Siti Aisyah Putri', 'siswa', TRUE, FALSE, FALSE, '2026-10-21 09:00:00+07'),
(3, 'bcrypt_sha256$$2b$12$Qd5iwpkw0Pv.J.o2mkUrKuB9VkaODQwqxt2AEzfFbpBb3/8khzNOG', NULL, 'fajar.nugroho@mentora.id', 'Fajar Nugroho, S.Pd.', 'guru', TRUE, FALSE, FALSE, '2026-10-15 08:00:00+07'),
(4, 'bcrypt_sha256$$2b$12$Qd5iwpkw0Pv.J.o2mkUrKuB9VkaODQwqxt2AEzfFbpBb3/8khzNOG', NULL, 'ratna.dewi@mentora.id', 'Ratna Dewi, M.Pd.', 'guru', TRUE, FALSE, FALSE, '2026-10-15 08:30:00+07'),
(5, 'bcrypt_sha256$$2b$12$Qd5iwpkw0Pv.J.o2mkUrKuB9VkaODQwqxt2AEzfFbpBb3/8khzNOG', NULL, 'admin@mentora.id', 'Administrator Mentora', 'admin', TRUE, TRUE, TRUE, '2026-10-10 08:00:00+07');

-- Tabel 2: akun_profilsiswa
INSERT INTO akun_profilsiswa (id, pengguna_id, kelas, email_orang_tua, persetujuan_siswa_pada) VALUES
(1, 1, 'XII', 'orangtua.andi@gmail.com', '2026-10-20 08:01:00+07'),
(2, 2, 'XI', 'orangtua.siti@gmail.com', '2026-10-21 09:02:00+07');

-- Tabel 3: pembelajaran_mapel (7 Mata Pelajaran Resmi AI-03 & BR-01)
INSERT INTO pembelajaran_mapel (id, kode, nama) VALUES
(1, 'BIN', 'Bahasa Indonesia'),
(2, 'BIG', 'Bahasa Inggris'),
(3, 'MTK', 'Matematika'),
(4, 'FIS', 'Fisika'),
(5, 'KIM', 'Kimia'),
(6, 'BIO', 'Biologi'),
(7, 'PPK', 'Pendidikan Pancasila');

-- Tabel 4: akun_gurumapel
INSERT INTO akun_gurumapel (id, guru_id, mapel_id) VALUES
(1, 3, 3),
(2, 3, 4),
(3, 3, 5),
(4, 3, 6),
(5, 4, 1),
(6, 4, 2),
(7, 4, 7);

-- Tabel 5: pembelajaran_modul (Modul Dasar & Lanjutan)
INSERT INTO pembelajaran_modul (id, mapel_id, judul, level, urutan) VALUES
(1, 3, 'Modul Level Dasar Matematika', 'dasar', 1),
(2, 3, 'Modul Level Lanjutan Matematika', 'lanjutan', 2),
(3, 4, 'Modul Level Dasar Fisika', 'dasar', 1),
(4, 4, 'Modul Level Lanjutan Fisika', 'lanjutan', 2),
(5, 1, 'Modul Level Dasar Bahasa Indonesia', 'dasar', 1),
(6, 1, 'Modul Level Lanjutan Bahasa Indonesia', 'lanjutan', 2);

-- Tabel 6: pembelajaran_materi
INSERT INTO pembelajaran_materi (id, modul_id, judul, tipe, konten_teks, file_pdf, gambar, urutan) VALUES
(1, 1, 'Konsep Fungsi Kuadrat dan Eksponen', 'teks', 'Fungsi kuadrat berbentuk f(x) = ax^2 + bx + c dengan a != 0.', NULL, NULL, 1),
(2, 1, 'Rangkuman Rumus Aljabar SMA (PDF)', 'pdf', 'Unduh rangkuman rumus aljabar Kurikulum Merdeka.', 'materi/modul_mtk_dasar.pdf', NULL, 2),
(3, 2, 'Kalkulus Limit dan Turunan HOTS UTBK', 'teks', 'Penerapan turunan pertama untuk menentukan nilai stasioner dan optimasi.', NULL, NULL, 1),
(4, 3, 'Besaran, Satuan, dan Kinematika Gerak Lurus', 'teks', 'Gerak lurus berubah beraturan memiliki percepatan konstan.', NULL, NULL, 1);

-- Tabel 7: pembelajaran_kuis
INSERT INTO pembelajaran_kuis (id, mapel_id, modul_id, judul, jenis) VALUES
(1, 3, NULL, 'Tes Diagnostik Matematika', 'diagnostik'),
(2, 4, NULL, 'Tes Diagnostik Fisika', 'diagnostik'),
(3, 3, 1, 'Kuis Latihan Dasar Matematika', 'latihan'),
(4, 4, 3, 'Kuis Latihan Dasar Fisika', 'latihan');

-- Tabel 8: pembelajaran_soal
INSERT INTO pembelajaran_soal (id, kuis_id, tipe, pertanyaan, kunci_isian, bobot, urutan) VALUES
(1, 1, 'pg', 'Nilai x yang memenuhi persamaan 2x + 6 = 14 adalah ...', NULL, 10, 1),
(2, 2, 'pg', 'Satuan SI untuk besaran gaya adalah ...', NULL, 10, 1),
(3, 3, 'pg', 'Hasil dari 3^3 adalah ...', NULL, 40, 1),
(4, 3, 'isian', 'Tuliskan nilai diskriminan dari x^2 - 4x + 4 = 0 (angka saja):', '0', 40, 2),
(5, 3, 'esai', 'Jelaskan langkah menentukan titik puncak parabola y = x^2 - 6x + 8!', NULL, 20, 3);

-- Tabel 9: pembelajaran_pilihanjawaban
INSERT INTO pembelajaran_pilihanjawaban (id, soal_id, teks, benar) VALUES
(1, 1, '2', FALSE),
(2, 1, '4', TRUE),
(3, 1, '6', FALSE),
(4, 1, '8', FALSE),
(5, 2, 'Joule', FALSE),
(6, 2, 'Newton', TRUE),
(7, 2, 'Watt', FALSE),
(8, 2, 'Pascal', FALSE),
(9, 3, '9', FALSE),
(10, 3, '27', TRUE),
(11, 3, '81', FALSE),
(12, 3, '6', FALSE);

-- Tabel 10: pembelajaran_achievement (4 Achievement Awal SKPL UC-15)
INSERT INTO pembelajaran_achievement (id, kode, nama, deskripsi) VALUES
(1, 'ACH-01', 'Langkah Pertama', 'Menyelesaikan materi pertama.'),
(2, 'ACH-02', 'Naik Level', 'Membuka modul lanjutan pertama.'),
(3, 'ACH-03', 'Nilai Sempurna', 'Meraih skor otomatis 100 di satu kuis.'),
(4, 'ACH-04', 'Rajin Belajar', 'Menyelesaikan 10 materi.');

-- Tabel 11: pembelajaran_tugas
INSERT INTO pembelajaran_tugas (id, modul_id, judul, deskripsi, tenggat) VALUES
(1, 1, 'Tugas Mandiri Pemodelan Fungsi Kuadrat', 'Kerjakan 3 soal cerita optimasi fungsi kuadrat dan unggah dalam PDF/DOCX.', '2026-12-20 23:59:00+07'),
(2, 3, 'Tugas Mandiri Analisis Grafik GLBB', 'Analisis grafik kecepatan terhadap waktu pada benda jatuh bebas.', '2026-12-22 23:59:00+07');

-- Tabel 12: langganan_paket (10 Paket Resmi BR-01)
INSERT INTO langganan_paket (id, kode, nama, jenis, harga_per_bulan, aktif) VALUES
(1, 'MAP-BIN', 'Bahasa Indonesia', 'mapel', 50000, TRUE),
(2, 'MAP-BIG', 'Bahasa Inggris', 'mapel', 50000, TRUE),
(3, 'MAP-MTK', 'Matematika', 'mapel', 50000, TRUE),
(4, 'MAP-FIS', 'Fisika', 'mapel', 50000, TRUE),
(5, 'MAP-KIM', 'Kimia', 'mapel', 50000, TRUE),
(6, 'MAP-BIO', 'Biologi', 'mapel', 50000, TRUE),
(7, 'MAP-PPK', 'Pendidikan Pancasila', 'mapel', 50000, TRUE),
(8, 'BDL-BHS', 'Bundel Bahasa', 'bundel', 80000, TRUE),
(9, 'BDL-SAINS', 'Bundel Sains', 'bundel', 150000, TRUE),
(10, 'BDL-FULL', 'Bundel Lengkap', 'bundel', 250000, TRUE);

-- Tabel 13: langganan_paketmapel
INSERT INTO langganan_paketmapel (id, paket_id, mapel_id) VALUES
(1, 1, 1),
(2, 2, 2),
(3, 3, 3),
(4, 4, 4),
(5, 5, 5),
(6, 6, 6),
(7, 7, 7),
(8, 8, 1),
(9, 8, 2),
(10, 9, 3),
(11, 9, 4),
(12, 9, 5),
(13, 9, 6),
(14, 10, 1),
(15, 10, 2),
(16, 10, 3),
(17, 10, 4),
(18, 10, 5),
(19, 10, 6),
(20, 10, 7);

-- Tabel 14: langganan_tagihan
INSERT INTO langganan_tagihan (id, nomor_invoice, siswa_id, subtotal, diskon_nominal, total, nominal_bayar, kembalian, status, token, token_berlaku_sampai, persetujuan_ortu_pada, file_invoice, dibuat_pada, dibayar_pada) VALUES
(1, 'INV-20261101-0001', 1, 1800000, 360000, 1440000, 1500000, 60000, 'lunas', 'tok_andi_sains_lunas_9f8a7b6c5d4e3f2a1b0c9d8e7f6a5b4c', '2026-11-04 10:00:00+07', '2026-11-01 11:00:00+07', 'invoice/INV-20261101-0001.pdf', '2026-11-01 10:00:00+07', '2026-11-01 11:00:00+07'),
(2, 'INV-20261129-0001', 2, 160000, 0, 160000, NULL, NULL, 'menunggu', 'tok_siti_bahasa_aktif_1a2b3c4d5e6f7g8h9i0j1k2l3m4n5o6p', '2026-12-05 10:00:00+07', NULL, NULL, '2026-11-29 10:00:00+07', NULL);

-- Tabel 15: langganan_tagihandetail
INSERT INTO langganan_tagihandetail (id, tagihan_id, paket_id, durasi_bulan, harga_per_bulan, subtotal, diskon_persen, diskon_nominal, total) VALUES
(1, 1, 9, 12, 150000, 1800000, 20, 360000, 1440000),
(2, 2, 8, 2, 80000, 160000, 0, 0, 160000);

-- Tabel 16: langganan_langganan
INSERT INTO langganan_langganan (id, siswa_id, paket_id, tagihan_detail_id, mulai, berakhir) VALUES
(1, 1, 9, 1, '2026-11-01', '2027-10-31'),
(2, 2, 1, 2, '2026-11-15', '2027-01-14');

-- Tabel 17: pembelajaran_progresmateri
INSERT INTO pembelajaran_progresmateri (id, siswa_id, materi_id, selesai_pada) VALUES
(1, 1, 1, '2026-11-02 14:00:00+07'),
(2, 1, 2, '2026-11-03 15:30:00+07');

-- Tabel 18: pembelajaran_percobaankuis
INSERT INTO pembelajaran_percobaankuis (id, siswa_id, kuis_id, skor_otomatis, skor_akhir, status, dikumpulkan_pada) VALUES
(1, 1, 1, 90.00, 90.00, 'selesai', '2026-10-20 08:15:00+07'),
(2, 1, 3, 100.00, NULL, 'menunggu_penilaian', '2026-11-04 16:00:00+07');

-- Tabel 19: pembelajaran_jawabansiswa
INSERT INTO pembelajaran_jawabansiswa (id, percobaan_id, soal_id, pilihan_id, jawaban_teks, poin, catatan_guru, dinilai_oleh_id, dinilai_pada) VALUES
(1, 1, 1, 2, NULL, 10.00, NULL, NULL, NULL),
(2, 2, 3, 10, NULL, 40.00, NULL, NULL, NULL),
(3, 2, 4, NULL, '0', 40.00, NULL, NULL, NULL),
(4, 2, 5, NULL, 'Titik puncak ditentukan dengan rumus xp = -b/(2a) = 3 dan yp = 3^2 - 18 + 8 = -1.', NULL, NULL, NULL, NULL);

-- Tabel 20: pembelajaran_pengumpulantugas
INSERT INTO pembelajaran_pengumpulantugas (id, tugas_id, siswa_id, file, dikumpulkan_pada, terlambat, nilai, catatan, dinilai_oleh_id, dinilai_pada) VALUES
(1, 1, 1, 'tugas/tugas_mtk_andi.pdf', '2026-11-05 19:00:00+07', FALSE, 92, 'Langkah pemodelan fungsi kuadrat sangat sistematis.', 3, '2026-11-06 10:00:00+07'),
(2, 2, 1, 'tugas/tugas_fis_andi.pdf', '2026-11-07 20:00:00+07', FALSE, NULL, NULL, NULL, NULL);

-- Tabel 21: pembelajaran_aksesmodul
INSERT INTO pembelajaran_aksesmodul (id, siswa_id, modul_id, sumber, dibuka_pada) VALUES
(1, 1, 2, 'pretest', '2026-11-01 11:00:05+07'),
(2, 1, 4, 'kuis_dasar', '2026-11-04 16:05:00+07');

-- Tabel 22: pembelajaran_achievementsiswa
INSERT INTO pembelajaran_achievementsiswa (id, siswa_id, achievement_id, diraih_pada) VALUES
(1, 1, 1, '2026-11-02 14:00:05+07'),
(2, 1, 2, '2026-11-01 11:00:10+07'),
(3, 1, 3, '2026-11-04 16:00:05+07');

-- Tabel 23: rekomendasi_kuesionerminat
INSERT INTO rekomendasi_kuesionerminat (id, siswa_id, mapel_diminati_id, tujuan_belajar, diisi_pada) VALUES
(1, 1, 3, 'utbk', '2026-10-20 08:10:00+07'),
(2, 2, 1, 'rapor', '2026-10-21 09:10:00+07');

-- Tabel 24: rekomendasi_rekomendasi
INSERT INTO rekomendasi_rekomendasi (id, siswa_id, mapel_id, sumber, dibuat_pada) VALUES
(1, 1, 4, 'model', '2026-10-20 08:20:00+07'),
(2, 2, 1, 'fallback', '2026-10-21 09:20:00+07');

-- Tabel 25: notifikasi_notifikasi
INSERT INTO notifikasi_notifikasi (id, pengguna_id, judul, pesan, tautan, dibaca, dibuat_pada) VALUES
(1, 1, 'Tugas Matematika Dinilai', 'Guru Fajar Nugroho telah menilai Tugas Mandiri Pemodelan Fungsi Kuadrat dengan skor 92/100.', '/siswa/nilai/', FALSE, '2026-11-06 10:00:05+07'),
(2, 1, 'Modul Lanjutan Matematika Terbuka', 'Selamat! Skor pretest Matematika kamu mencapai 90 sehingga Modul Level Lanjutan terbuka otomatis.', '/belajar/MTK/', TRUE, '2026-11-01 11:00:10+07');

-- Tabel 26: notifikasi_logemailprogres
INSERT INTO notifikasi_logemailprogres (id, siswa_id, periode_mulai, periode_akhir, status, dikirim_pada) VALUES
(1, 1, '2026-11-01', '2026-11-14', 'terkirim', '2026-11-15 07:00:00+07'),
(2, 2, '2026-11-15', '2026-11-28', 'terkirim', '2026-11-29 07:00:00+07');

-- Sinkronisasi sequence BIGSERIAL PostgreSQL setelah INSERT eksplisit kolom id
SELECT setval(pg_get_serial_sequence('akun_pengguna', 'id'), COALESCE(MAX(id), 1)) FROM akun_pengguna;
SELECT setval(pg_get_serial_sequence('akun_profilsiswa', 'id'), COALESCE(MAX(id), 1)) FROM akun_profilsiswa;
SELECT setval(pg_get_serial_sequence('pembelajaran_mapel', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_mapel;
SELECT setval(pg_get_serial_sequence('akun_gurumapel', 'id'), COALESCE(MAX(id), 1)) FROM akun_gurumapel;
SELECT setval(pg_get_serial_sequence('pembelajaran_modul', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_modul;
SELECT setval(pg_get_serial_sequence('pembelajaran_materi', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_materi;
SELECT setval(pg_get_serial_sequence('pembelajaran_kuis', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_kuis;
SELECT setval(pg_get_serial_sequence('pembelajaran_soal', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_soal;
SELECT setval(pg_get_serial_sequence('pembelajaran_pilihanjawaban', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_pilihanjawaban;
SELECT setval(pg_get_serial_sequence('pembelajaran_achievement', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_achievement;
SELECT setval(pg_get_serial_sequence('pembelajaran_tugas', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_tugas;
SELECT setval(pg_get_serial_sequence('langganan_paket', 'id'), COALESCE(MAX(id), 1)) FROM langganan_paket;
SELECT setval(pg_get_serial_sequence('langganan_paketmapel', 'id'), COALESCE(MAX(id), 1)) FROM langganan_paketmapel;
SELECT setval(pg_get_serial_sequence('langganan_tagihan', 'id'), COALESCE(MAX(id), 1)) FROM langganan_tagihan;
SELECT setval(pg_get_serial_sequence('langganan_tagihandetail', 'id'), COALESCE(MAX(id), 1)) FROM langganan_tagihandetail;
SELECT setval(pg_get_serial_sequence('langganan_langganan', 'id'), COALESCE(MAX(id), 1)) FROM langganan_langganan;
SELECT setval(pg_get_serial_sequence('pembelajaran_progresmateri', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_progresmateri;
SELECT setval(pg_get_serial_sequence('pembelajaran_percobaankuis', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_percobaankuis;
SELECT setval(pg_get_serial_sequence('pembelajaran_jawabansiswa', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_jawabansiswa;
SELECT setval(pg_get_serial_sequence('pembelajaran_pengumpulantugas', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_pengumpulantugas;
SELECT setval(pg_get_serial_sequence('pembelajaran_aksesmodul', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_aksesmodul;
SELECT setval(pg_get_serial_sequence('pembelajaran_achievementsiswa', 'id'), COALESCE(MAX(id), 1)) FROM pembelajaran_achievementsiswa;
SELECT setval(pg_get_serial_sequence('rekomendasi_kuesionerminat', 'id'), COALESCE(MAX(id), 1)) FROM rekomendasi_kuesionerminat;
SELECT setval(pg_get_serial_sequence('rekomendasi_rekomendasi', 'id'), COALESCE(MAX(id), 1)) FROM rekomendasi_rekomendasi;
SELECT setval(pg_get_serial_sequence('notifikasi_notifikasi', 'id'), COALESCE(MAX(id), 1)) FROM notifikasi_notifikasi;
SELECT setval(pg_get_serial_sequence('notifikasi_logemailprogres', 'id'), COALESCE(MAX(id), 1)) FROM notifikasi_logemailprogres;

-- Kueri Verifikasi Relasi PK-FK (DQL Sesuai Materi IMPAL #5)
SELECT p.nama AS nama_siswa, pk.kode AS kode_paket, t.nomor_invoice, t.total, t.status
FROM langganan_tagihan t
JOIN akun_pengguna p ON p.id = t.siswa_id
JOIN langganan_tagihandetail td ON td.tagihan_id = t.id
JOIN langganan_paket pk ON pk.id = td.paket_id
ORDER BY t.id;
