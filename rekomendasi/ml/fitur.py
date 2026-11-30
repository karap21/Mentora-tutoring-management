"""
Modul: rekomendasi/ml/fitur.py
Deskripsi: Fungsi pembentuk vektor fitur untuk pelatihan dan inferensi model
           `DecisionTreeClassifier` rekomendasi mata pelajaran prioritas.
Keterunutan:
- SKPL: AI-02 (Mapel diminati 7 kategori, tujuan belajar 3 kategori, 7 skor diagnostik,
        serta fitur turunan mapel skor terendah dan selisih skor), AI-03, AI-07 (Akurasi >= 85%).
- DPPL Bab 4.3: Fungsi `bentuk_fitur` tunggal dipakai identik saat pelatihan dan prediksi runtime.
"""

import pandas as pd

MAPEL = ["BIN", "BIG", "MTK", "FIS", "KIM", "BIO", "PPK"]
TUJUAN = ["utbk", "rapor", "olimpiade"]
BOBOT_TUJUAN = {"rapor": 10, "utbk": 20, "olimpiade": 40}

URUTAN_KOLOM_FITUR = (
    [f"minat_{m}" for m in MAPEL]
    + [f"tujuan_{t}" for t in TUJUAN]
    + [f"skor_{m}" for m in MAPEL]
    + [f"terendah_{m}" for m in MAPEL]
    + ["idx_minat", "idx_terendah", "bobot_tujuan", "selisih", "margin_prioritas"]
)


def validasi_masukan_fitur(diminati: str, tujuan: str, skor: dict) -> tuple[str, str, dict[str, float]]:
    """Memvalidasi domain mapel diminati, tujuan belajar, dan kelengkapan 7 skor diagnostik (0-100)."""
    kode_minat = (diminati or "").strip().upper()
    kode_tujuan = (tujuan or "").strip().lower()

    if kode_minat not in MAPEL:
        raise ValueError(f"Kode mapel diminati tidak valid: {diminati}")
    if kode_tujuan not in TUJUAN:
        raise ValueError(f"Tujuan belajar tidak valid: {tujuan}")
    if not isinstance(skor, dict):
        raise ValueError("Data skor diagnostik harus berupa dictionary.")

    skor_bersih: dict[str, float] = {}
    for kode in MAPEL:
        if kode not in skor or skor[kode] is None:
            raise ValueError(f"Skor diagnostik untuk mapel {kode} belum lengkap.")
        nilai = float(skor[kode])
        if nilai < 0.0 or nilai > 100.0:
            raise ValueError(f"Skor diagnostik {kode} di luar rentang 0-100: {nilai}")
        skor_bersih[kode] = nilai

    return kode_minat, kode_tujuan, skor_bersih


def bentuk_fitur(diminati: str, tujuan: str, skor: dict) -> pd.DataFrame:
    """Menyusun DataFrame 1 baris fitur terstandar (one-hot + indeks kategori + selisih) untuk Decision Tree."""
    kode_minat, kode_tujuan, skor_bersih = validasi_masukan_fitur(diminati, tujuan, skor)
    terendah = min(MAPEL, key=lambda m: skor_bersih[m])

    baris: dict[str, float | int] = {}
    baris.update({f"minat_{m}": int(m == kode_minat) for m in MAPEL})
    baris.update({f"tujuan_{t}": int(t == kode_tujuan) for t in TUJUAN})
    baris.update({f"skor_{m}": skor_bersih[m] for m in MAPEL})
    baris.update({f"terendah_{m}": int(m == terendah) for m in MAPEL})
    baris["idx_minat"] = MAPEL.index(kode_minat)
    baris["idx_terendah"] = MAPEL.index(terendah)
    baris["bobot_tujuan"] = BOBOT_TUJUAN[kode_tujuan]
    baris["selisih"] = skor_bersih[kode_minat] - skor_bersih[terendah]
    baris["margin_prioritas"] = baris["selisih"] - BOBOT_TUJUAN[kode_tujuan]

    return pd.DataFrame([baris], columns=URUTAN_KOLOM_FITUR)
