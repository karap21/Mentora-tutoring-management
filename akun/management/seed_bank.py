"""
Modul: akun/management/seed_bank.py
Deskripsi: Kumpulan konstanta data awal resmi Kurikulum Merdeka SMA untuk Mentora-LMS
           (7 mapel, 10 paket BR-01, 4 achievement UC-15, bank 70 soal tes diagnostik,
           serta materi dan kuis latihan dasar/lanjutan).
Keterunutan: SKPL Bab 2.6, UC-03, UC-15, BR-01, AI-03, AI-05.
"""

DAFTAR_MAPEL_RESMI = [
    ("BIN", "Bahasa Indonesia"),
    ("BIG", "Bahasa Inggris"),
    ("MTK", "Matematika"),
    ("FIS", "Fisika"),
    ("KIM", "Kimia"),
    ("BIO", "Biologi"),
    ("PPK", "Pendidikan Pancasila"),
]

PAKET_RESMI_BR01 = [
    ("MAP-BIN", "Bahasa Indonesia", "mapel", ["BIN"], 50000),
    ("MAP-BIG", "Bahasa Inggris", "mapel", ["BIG"], 50000),
    ("MAP-MTK", "Matematika", "mapel", ["MTK"], 50000),
    ("MAP-FIS", "Fisika", "mapel", ["FIS"], 50000),
    ("MAP-KIM", "Kimia", "mapel", ["KIM"], 50000),
    ("MAP-BIO", "Biologi", "mapel", ["BIO"], 50000),
    ("MAP-PPK", "Pendidikan Pancasila", "mapel", ["PPK"], 50000),
    ("BDL-BHS", "Bundel Bahasa", "bundel", ["BIN", "BIG"], 80000),
    ("BDL-SAINS", "Bundel Sains", "bundel", ["MTK", "FIS", "KIM", "BIO"], 150000),
    ("BDL-FULL", "Bundel Lengkap", "bundel", ["BIN", "BIG", "MTK", "FIS", "KIM", "BIO", "PPK"], 250000),
]

ACHIEVEMENT_RESMI_UC15 = [
    ("ACH-01", "Langkah Pertama", "Menyelesaikan materi pertama."),
    ("ACH-02", "Naik Level", "Membuka modul lanjutan pertama."),
    ("ACH-03", "Nilai Sempurna", "Skor otomatis 100 di satu kuis."),
    ("ACH-04", "Rajin Belajar", "Menyelesaikan 10 materi."),
]

# 10 Soal Pilihan Ganda per Mapel (Total 70 Soal Diagnostik Resmi Kurikulum Merdeka SMA)
# Format tiap butir: (pertanyaan, [opsi_0, opsi_1, opsi_2, opsi_3], indeks_jawaban_benar)
BANK_SOAL_DIAGNOSTIK = {
    "BIN": [
        ("Bagian teks laporan hasil observasi yang memuat klasifikasi umum objek disebut ...", ["Pernyataan umum", "Deskripsi bagian", "Deskripsi manfaat", "Simpulan akhir"], 0),
        ("Kalimat yang mengandung fakta objektif dalam teks eksposisi adalah ...", ["Menurut saya kebijakan itu kurang tepat.", "Indonesia memproklamasikan kemerdekaan pada 17 Agustus 1945.", "Sebaiknya siswa tidur lebih awal.", "Pemandangan pantai itu tampak paling indah."], 1),
        ("Majas yang membandingkan benda mati seolah-olah memiliki sifat manusia disebut ...", ["Metafora", "Hiperbola", "Personifikasi", "Litotes"], 2),
        ("Kata baku sesuai KBBI di bawah ini adalah ...", ["Apotik", "Kwalitas", "Praktik", "Ijin"], 2),
        ("Inti gagasan yang menjadi dasar pengembangan sebuah paragraf disebut ...", ["Kalimat penjelas", "Gagasan pokok", "Konjungsi antarkalimat", "Kata rujukan"], 1),
        ("Teks anekdot berbeda dari cerita lucu biasa karena memuat ...", ["Daftar pustaka ilmiah", "Kritik atau sindiran sosial", "Langkah kerja laboratorium", "Rumus matematika"], 1),
        ("Penulisan kata depan 'di' yang tepat terdapat pada kalimat ...", ["Buku itu disimpan didalam lemari.", "Adik sedang berada di sekolah.", "Surat itu sudah di kirim kemarin.", "Pintu gerbang sudah di kunci."], 1),
        ("Unsur intrinsik cerpen yang berkaitan dengan waktu, tempat, dan suasana adalah ...", ["Alur", "Amanat", "Latar", "Sudut pandang"], 2),
        ("Tujuan utama penulisan teks negosiasi adalah ...", ["Menghibur pembaca dengan imajinasi", "Mencapai kesepakatan bersama antar pihak", "Menceritakan biografi tokoh sejarah", "Menjelaskan prosedur penggunaan alat"], 1),
        ("Konjungsi kausalitas (sebab-akibat) ditunjukkan oleh kata ...", ["Tetapi", "Kemudian", "Oleh karena itu", "Atau"], 2),
    ],
    "BIG": [
        ("Choose the correct form: She ___ to school by bus every weekday.", ["go", "goes", "going", "gone"], 1),
        ("What is the communicative purpose of an Analytical Exposition text?", ["To amuse the readers with a story", "To persuade the reader that an idea is important", "To describe how to make something", "To retell past personal events"], 1),
        ("If I ___ harder last semester, I would have passed the scholarship test.", ["study", "studied", "had studied", "have studied"], 2),
        ("The passive form of 'The students write the research report' is ...", ["The research report was written by the students.", "The research report is written by the students.", "The research report has written by the students.", "The research report is writing by the students."], 1),
        ("Which word is closest in meaning to 'significant'?", ["Trivial", "Important", "Tiny", "Uncertain"], 1),
        ("Look at those dark clouds! It ___ rain very soon.", ["is going to", "was going to", "went to", "has been"], 0),
        ("A recount text mainly uses which tense?", ["Simple Present Tense", "Simple Past Tense", "Future Continuous Tense", "Present Perfect Continuous"], 1),
        ("The boy ___ won the national physics olympiad is my classmate.", ["which", "whom", "whose", "who"], 3),
        ("Neither the teacher nor the students ___ in the laboratory right now.", ["is", "was", "are", "has"], 2),
        ("In a formal application letter, 'Sincerely yours' is part of the ...", ["Salutation", "Complimentary close", "Inside address", "Subject line"], 1),
    ],
    "MTK": [
        ("Nilai x yang memenuhi persamaan linear 3x - 7 = 11 adalah ...", ["4", "5", "6", "8"], 2),
        ("Hasil sederhana dari (2^3 x 2^4) / 2^5 adalah ...", ["2", "4", "8", "16"], 1),
        ("Akar-akar persamaan kuadrat x^2 - 5x + 6 = 0 adalah ...", ["2 dan 3", "-2 dan -3", "1 dan 6", "-1 dan 6"], 0),
        ("Suku ke-10 dari barisan aritmetika 4, 7, 10, 13, ... adalah ...", ["28", "31", "34", "37"], 1),
        ("Jika f(x) = 2x + 3 dan g(x) = x^2, maka nilai (f o g)(2) adalah ...", ["11", "13", "25", "49"], 0),
        ("Nilai sin 30 derajat + cos 60 derajat adalah ...", ["0", "1/2", "1", "akar(3)"], 2),
        ("Determinan dari matriks [[3, 2], [1, 4]] adalah ...", ["8", "10", "12", "14"], 1),
        ("Nilai limit x mendekati 2 dari (x^2 - 4) / (x - 2) adalah ...", ["0", "2", "4", "8"], 2),
        ("Turunan pertama dari fungsi f(x) = 3x^2 - 4x + 5 adalah ...", ["6x - 4", "3x - 4", "6x + 5", "x^3 - 2x^2"], 0),
        ("Peluang muncul mata dadu genap pada satu kali pelemparan dadu bersisi enam adalah ...", ["1/6", "1/3", "1/2", "2/3"], 2),
    ],
    "FIS": [
        ("Satuan Sistem Internasional (SI) untuk besaran usaha dan energi adalah ...", ["Newton", "Watt", "Joule", "Pascal"], 2),
        ("Mobil bergerak lurus beraturan dengan kecepatan 20 m/s selama 15 sekon. Jarak tempuhnya adalah ...", ["150 m", "250 m", "300 m", "400 m"], 2),
        ("Benda bermassa 5 kg diberi gaya resultan 20 N. Percepatan benda tersebut adalah ...", ["2 m/s^2", "4 m/s^2", "15 m/s^2", "100 m/s^2"], 1),
        ("Energi kinetik benda bermassa 2 kg yang bergerak dengan kelajuan 6 m/s adalah ...", ["12 J", "24 J", "36 J", "72 J"], 2),
        ("Hukum I Newton dikenal juga sebagai hukum ...", ["Aksi-reaksi", "Kelembaman (Inersia)", "Kekekalan momentum", "Gravitasi universal"], 1),
        ("Frekuensi gelombang yang memiliki periode 0,02 sekon adalah ...", ["20 Hz", "25 Hz", "50 Hz", "100 Hz"], 2),
        ("Rangkaian listrik memiliki tegangan 12 V dan hambatan 4 Ohm. Kuat arus yang mengalir adalah ...", ["2 A", "3 A", "8 A", "48 A"], 1),
        ("Perpindahan kalor melalui zat padat tanpa disertai perpindahan partikel zat disebut ...", ["Konveksi", "Radiasi", "Konduksi", "Evaporasi"], 2),
        ("Benda jatuh bebas dari ketinggian h tanpa kecepatan awal mengalami gerak ...", ["GLB", "GLBB dipercepat", "GLBB diperlambat", "Melingkar beraturan"], 1),
        ("Alat ukur yang digunakan untuk mengukur ketebalan pelat tipis hingga ketelitian 0,01 mm adalah ...", ["Mistar baja", "Jangka sorong", "Mikrometer sekrup", "Neraca Ohaus"], 2),
    ],
    "KIM": [
        ("Partikel penyusun inti atom (nukleon) terdiri atas ...", ["Proton dan elektron", "Proton dan neutron", "Elektron dan neutron", "Positron dan foton"], 1),
        ("Nomor atom unsur menunjukkan jumlah ... dalam atom netral.", ["Neutron", "Proton", "Nukleon", "Isotop"], 1),
        ("Ikatan kimia yang terbentuk akibat serah terima elektron antara logam dan nonlogam disebut ...", ["Ikatan kovalen", "Ikatan ion", "Ikatan hidrogen", "Ikatan logam"], 1),
        ("Nilai pH larutan HCl 0,01 M pada suhu ruang adalah ...", ["1", "2", "12", "13"], 1),
        ("Massa molekul relatif (Mr) dari H2O (Ar H=1, O=16) adalah ...", ["17", "18", "20", "32"], 1),
        ("Reaksi kimia yang melepaskan kalor dari sistem ke lingkungan disebut reaksi ...", ["Endoterm", "Eksoterm", "Fotolisis", "Elektrolisis"], 1),
        ("Hidrokarbon jenuh yang hanya memiliki ikatan tunggal antaratom karbon termasuk golongan ...", ["Alkana", "Alkena", "Alkuna", "Benzena"], 0),
        ("Bilangan oksidasi unsur oksigen dalam senyawa H2O umumnya bernilai ...", ["-2", "-1", "+1", "+2"], 0),
        ("Faktor berikut yang dapat mempercepat laju reaksi adalah ...", ["Menurunkan suhu", "Memperkecil konsentrasi", "Menambahkan katalis", "Memperkecil luas permukaan"], 2),
        ("Lambang unsur kimia untuk Natrium adalah ...", ["N", "Na", "Ni", "Ne"], 1),
    ],
    "BIO": [
        ("Organel sel yang berfungsi sebagai tempat respirasi seluler penghasil energi ATP adalah ...", ["Ribosom", "Mitokondria", "Lisosom", "Badan Golgi"], 1),
        ("Organisme yang mampu menyusun makanan organik sendiri melalui fotosintesis disebut ...", ["Heterotrof", "Dekomposer", "Autotrof", "Parasit"], 2),
        ("Pembelahan sel yang menghasilkan empat sel anakan bersifat haploid (n) adalah ...", ["Mitosis", "Meiosis", "Amitosis", "Fragmentasi"], 1),
        ("Enzim amilase di rongga mulut berfungsi mengubah amilum menjadi ...", ["Asam amino", "Maltosa", "Asam lemak", "Gliserol"], 1),
        ("Hubungan timbal balik saling menguntungkan antara lebah dan bunga termasuk simbiosis ...", ["Parasitisme", "Komensalisme", "Mutualisme", "Amensalisme"], 2),
        ("Pembuluh darah yang membawa darah kaya oksigen keluar dari bilik kiri jantung ke seluruh tubuh adalah ...", ["Vena kava", "Arteri pulmonalis", "Aorta", "Vena pulmonalis"], 2),
        ("Substansi genetik pembawa sifat keturunan yang tersusun atas untai ganda heliks adalah ...", ["RNA duta", "DNA", "ATP", "Lipid"], 1),
        ("Jaringan pengangkut pada tumbuhan yang mengangkut air dan mineral dari akar ke daun adalah ...", ["Floem", "Xilem", "Epidermis", "Parenkim"], 1),
        ("Tingkatan takson tertinggi dalam klasifikasi makhluk hidup adalah ...", ["Spesies", "Genus", "Famili", "Kingdom / Regnum"], 3),
        ("Gas utama yang diserap tumbuhan hijau dari udara saat proses fotosintesis adalah ...", ["Oksigen (O2)", "Nitrogen (N2)", "Karbon dioksida (CO2)", "Argon (Ar)"], 2),
    ],
    "PPK": [
        ("Dasar negara Republik Indonesia yang disahkan pada 18 Agustus 1945 adalah ...", ["Sumpah Pemuda", "Pancasila", "Piagam PBB", "Dekrit Presiden"], 1),
        ("Hukum dasar tertulis tertinggi dalam tata urutan peraturan perundang-undangan RI adalah ...", ["Peraturan Pemerintah", "UUD Negara Republik Indonesia Tahun 1945", "Peraturan Presiden", "Peraturan Daerah"], 1),
        ("Semboyan Bhinneka Tunggal Ika memiliki makna ...", ["Bersatu kita teguh bercerai kita runtuh", "Berbeda-beda tetapi tetap satu jua", "Maju terus pantang mundur", "Keadilan bagi seluruh warga"], 1),
        ("Lembaga negara yang berwenang menguji undang-undang terhadap UUD 1945 adalah ...", ["Mahkamah Agung", "Komisi Yudisial", "Mahkamah Konstitusi", "BPK"], 2),
        ("Musyawarah untuk mencapai mufakat merupakan pengamalan Pancasila terutama sila ke- ...", ["Kedua", "Ketiga", "Keempat", "Kelima"], 2),
        ("Hak warga negara untuk memperoleh pendidikan diatur dalam UUD 1945 Pasal ...", ["27 ayat (2)", "28A", "31 ayat (1)", "33 ayat (1)"], 2),
        ("Sikap menghormati kebebasan beribadah pemeluk agama lain mencerminkan nilai sila ...", ["Ketuhanan Yang Maha Esa", "Persatuan Indonesia", "Kerakyatan", "Keadilan Sosial"], 0),
        ("Kekuasaan membentuk undang-undang bersama Presiden menurut UUD 1945 dipegang oleh ...", ["DPR", "MPR", "KPK", "KPU"], 0),
        ("Ancaman nonmiliter di bidang informasi digital yang dapat memecah persatuan bangsa adalah ...", ["Gotong royong warga", "Penyebaran berita bohong (hoaks) dan ujaran kebencian", "Pertukaran budaya daerah", "Literasi digital sekolah"], 1),
        ("Wawasan Nusantara memandang wilayah kepulauan Indonesia sebagai satu kesatuan ...", ["Terpisah antarpulau", "Politik, ekonomi, sosial budaya, dan pertahanan keamanan", "Ekonomi daerah semata", "Kawasan perdagangan bebas"], 1),
    ],
}

# Ringkasan materi dan soal latihan dasar per mapel untuk seeding awal
RINGKASAN_KURIKULUM_MAPEL = {
    "BIN": {
        "dasar_teks": (
            "Pada modul dasar Bahasa Indonesia Kurikulum Merdeka ini, kamu mempelajari struktur Teks Laporan "
            "Hasil Observasi (LHO), pembedaan kalimat fakta dan opini dalam Teks Eksposisi, serta kaidah kebahasaan "
            "baku sesuai EYD Edisi V. Bacalah setiap paragraf secara kritis untuk menemukan gagasan pokok di awal "
            "(deduktif) maupun di akhir paragraf (induktif)."
        ),
        "lanjutan_teks": (
            "Modul lanjutan membahas penalaran literasi membaca setara UTBK-SNBT: sintesis informasi multi-teks, "
            "evaluasi kekuatan argumen penulis, inferensi makna tersirat pada teks ilmiah populer, serta penulisan "
            "esai argumentatif berbasis bukti."
        ),
        "pg": ("Kalimat utama yang terletak di awal paragraf membentuk pola paragraf ...", ["Induktif", "Deduktif", "Naratif", "Deskriptif"], 1),
        "isian": ("Sebutkan istilah untuk kata penghubung dalam tata bahasa Indonesia (satu kata):", "konjungsi"),
        "esai": "Tuliskan satu paragraf argumentatif singkat (3-4 kalimat) mengenai pentingnya literasi digital bagi siswa SMA!",
        "tugas": "Susunlah kerangka teks eksposisi bertema lingkungan sekolah (tesis, argumen, penegasan ulang) dalam format PDF/DOCX.",
    },
    "BIG": {
        "dasar_teks": (
            "In this Foundation English Module, you will master Analytical Exposition structure (Thesis, Arguments, "
            "Reiteration), Simple Present & Passive Voice accuracy, and main-idea skimming strategies for academic passages."
        ),
        "lanjutan_teks": (
            "This Advanced English Literacy Module focuses on UTBK-SNBT Reading Comprehension: author's tone & attitude, "
            "implicit inference, conditional sentences type 3, and academic synthesis across paired texts."
        ),
        "pg": ("Which section of an Analytical Exposition restates the writer's position?", ["Orientation", "Complication", "Reiteration", "Resolution"], 2),
        "isian": ("Complete with one word: Water ___ at 100 degrees Celsius under standard pressure.", "boils"),
        "esai": "Write 3-4 sentences in English explaining how self-paced online learning helps high school students!",
        "tugas": "Write a 200-word Analytical Exposition essay about renewable energy and upload it as PDF or DOCX.",
    },
    "MTK": {
        "dasar_teks": (
            "Modul Dasar Matematika membahas konsep persamaan & fungsi kuadrat f(x) = ax^2 + bx + c, sifat eksponen, "
            "serta barisan dan deret aritmetika. Perhatikan nilai diskriminan D = b^2 - 4ac untuk menentukan sifat akar "
            "dan titik puncak parabola (-b/2a, -D/4a)."
        ),
        "lanjutan_teks": (
            "Modul Lanjutan Matematika membahas pemodelan kalkulus diferensial (limit dan turunan fungsi aljabar), "
            "masalah optimasi nilai maksimum/minimum HOTS UTBK, serta peluang kejadian majemuk."
        ),
        "pg": ("Nilai diskriminan dari persamaan kuadrat x^2 - 6x + 9 = 0 adalah ...", ["0", "9", "18", "36"], 0),
        "isian": ("Berapakah hasil dari 5^2 + 12^2 (tuliskan angka saja)?", "169"),
        "esai": "Jelaskan langkah sistematis menentukan titik puncak grafik fungsi kuadrat y = x^2 - 4x + 3!",
        "tugas": "Selesaikan 3 soal pemodelan optimasi fungsi kuadrat beserta sketsa grafiknya dan unggah berkas PDF/DOCX.",
    },
    "FIS": {
        "dasar_teks": (
            "Modul Dasar Fisika mempelajari besaran vektor, Kinematika Gerak Lurus (GLB dan GLBB), serta Hukum I, II, "
            "dan III Newton. Gunakan persamaan v_t = v_0 + a*t dan s = v_0*t + 1/2*a*t^2 secara konsisten dalam satuan SI."
        ),
        "lanjutan_teks": (
            "Modul Lanjutan Fisika mendalami Teorema Usaha-Energi, Hukum Kekekalan Momentum pada tumbukan, serta "
            "analisis rangkaian arus searah (Hukum Kirchhoff) setara soal seleksi sains."
        ),
        "pg": ("Benda bermassa 4 kg dipercepat sebesar 3 m/s^2. Gaya total yang bekerja adalah ...", ["7 N", "12 N", "16 N", "24 N"], 1),
        "isian": ("Tuliskan nama satuan SI untuk daya listrik (satu kata):", "watt"),
        "esai": "Jelaskan perbedaan fisis antara jarak tempuh dan perpindahan beserta contohnya dalam kehidupan sehari-hari!",
        "tugas": "Analisis grafik v-t pada percobaan gerak lurus berubah beraturan dan unggah laporan singkat dalam PDF/DOCX.",
    },
    "KIM": {
        "dasar_teks": (
            "Modul Dasar Kimia mengupas struktur atom, konfigurasi elektron, sistem periodik unsur, ikatan ion & kovalen, "
            "serta perhitungan dasar stoikiometri konsep mol (n = massa / Mr)."
        ),
        "lanjutan_teks": (
            "Modul Lanjutan Kimia mengkaji kesetimbangan asam-basa (larutan penyangga & hidrolisis garam), termokimia "
            "Hukum Hess, serta sel elektrokimia."
        ),
        "pg": ("Jumlah mol dari 36 gram air H2O (Mr = 18) adalah ...", ["0,5 mol", "1 mol", "2 mol", "4 mol"], 2),
        "isian": ("Larutan dengan nilai pH kurang dari 7 bersifat (satu kata):", "asam"),
        "esai": "Mengapa larutan garam dapur (NaCl) dapat menghantarkan arus listrik sedangkan larutan gula tidak?",
        "tugas": "Kerjakan lembar stoikiometri reaksi pembatas 4 soal dan unggah penyelesaian lengkap dalam PDF/DOCX.",
    },
    "BIO": {
        "dasar_teks": (
            "Modul Dasar Biologi membahas struktur dan fungsi organel sel eukariotik (inti sel, mitokondria, kloroplas, "
            "ribosom), transpor membran (difusi & osmosis), serta interaksi antarkomponen ekosistem."
        ),
        "lanjutan_teks": (
            "Modul Lanjutan Biologi mengupas metabolisme enzimatis (respirasi aerob & siklus Calvin fotosintesis), "
            "sintesis protein (transkripsi-translasi), serta pewarisan sifat Hukum Mendel."
        ),
        "pg": ("Perpindahan molekul pelarut air melalui membran semipermeabel dari hipotonik ke hipertonik disebut ...", ["Difusi bebas", "Osmosis", "Endositosis", "Eksositosis"], 1),
        "isian": ("Sebutkan pigmen hijau daun utama penangkap cahaya pada fotosintesis (satu kata):", "klorofil"),
        "esai": "Jelaskan tahapan singkat aliran informasi genetik dari DNA menjadi protein (dogma sentral biologi molekuler)!",
        "tugas": "Buat bagan perbandingan pembelahan mitosis dan meiosis beserta penjelasannya dalam berkas PDF/DOCX.",
    },
    "PPK": {
        "dasar_teks": (
            "Modul Dasar Pendidikan Pancasila mengkaji kedudukan Pancasila sebagai dasar negara dan pandangan hidup "
            "bangsa, hak serta kewajiban warga negara dalam UUD NRI Tahun 1945, dan harmoni dalam keberagaman."
        ),
        "lanjutan_teks": (
            "Modul Lanjutan Pendidikan Pancasila membahas analisis studi kasus konstitusional, sistem pembagian "
            "kekuasaan lembaga negara, serta ketahanan nasional menghadapi tantangan globalisasi."
        ),
        "pg": ("Pasal 1 ayat (3) UUD NRI Tahun 1945 menegaskan bahwa Negara Indonesia adalah ...", ["Negara serikat", "Negara hukum", "Negara monarki", "Negara kekuasaan"], 1),
        "isian": ("Sebutkan semboyan pemersatu bangsa yang tertulis pada pita lambang Garuda Pancasila (tiga kata):", "bhinneka tunggal ika"),
        "esai": "Berikan contoh nyata penerapan nilai keadilan sosial di lingkungan sekolah menengah atas!",
        "tugas": "Analisis satu studi kasus pelanggaran hak dan pengingkaran kewajiban warga negara beserta solusinya (PDF/DOCX).",
    },
}
