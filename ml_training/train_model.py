"""
Modul: ml_training/train_model.py
Deskripsi: Skrip pelatihan, validasi silang 5-fold, evaluasi akurasi, dan pembuatan
           artefak model `DecisionTreeClassifier` untuk rekomendasi mapel Mentora-LMS.
Keterunutan:
- SKPL Bab 3.6: AI-06 (Gini, 80/20 stratified, 5-fold CV max_depth 3..12), AI-07 (Evaluasi >= 85%).
- DPPL Bab 4.3: Menghasilkan `model_rekomendasi.joblib`, `laporan_evaluasi.txt`,
  `confusion_matrix.png`, dan `pohon.png`.
"""

from pathlib import Path
import sys
import joblib
import numpy as np
import pandas as pd
from PIL import Image, ImageDraw
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix
from sklearn.model_selection import GridSearchCV, train_test_split
from sklearn.tree import DecisionTreeClassifier, export_text

ROOT_PROYEK = Path(__file__).resolve().parent.parent
if str(ROOT_PROYEK) not in sys.path:
    sys.path.insert(0, str(ROOT_PROYEK))

from rekomendasi.ml.fitur import MAPEL, bentuk_fitur  # noqa: E402

SEED_ACA = 42
UKURAN_UJI = 0.20
RENTANG_DEPTH = range(3, 13)
JUMLAH_LIPATAN_CV = 5
VERSI_MODEL = "1.0"


def susun_matriks_fitur(df: pd.DataFrame) -> tuple[pd.DataFrame, pd.Series]:
    """Mengubah setiap baris CSV mentah menjadi matriks fitur 25 kolom dan seri label."""
    daftar_baris = [
        bentuk_fitur(
            baris["mapel_diminati"],
            baris["tujuan_belajar"],
            {kode: baris[f"skor_{kode}"] for kode in MAPEL},
        )
        for _, baris in df.iterrows()
    ]
    matriks_x = pd.concat(daftar_baris, ignore_index=True)
    seri_y = df["label"].astype(str)
    return matriks_x, seri_y


def gambar_confusion_matrix_png(matriks: np.ndarray, label_kelas: list[str], jalur_png: Path) -> None:
    """Menggambar visualisasi Confusion Matrix 7x7 beresolusi tinggi ke berkas PNG."""
    lebar, tinggi = 980, 920
    citra = Image.new("RGB", (lebar, tinggi), (246, 248, 252))
    kanvas = ImageDraw.Draw(citra)

    kanvas.rectangle([30, 25, lebar - 30, tinggi - 25], fill=(255, 255, 255), outline=(195, 204, 224), width=2)
    kanvas.text((60, 50), "Confusion Matrix 7x7 - Decision Tree Rekomendasi Mapel Mentora-LMS", fill=(14, 20, 43))
    kanvas.text((60, 74), "Sumbu Vertikal: Label Aktual | Sumbu Horizontal: Label Prediksi (Data Uji 20%)", fill=(74, 85, 120))

    awal_x, awal_y, ukuran_sel = 190, 155, 96
    maks_nilai = max(int(matriks.max()), 1)

    for idx, kode in enumerate(label_kelas):
        kanvas.text((awal_x + idx * ukuran_sel + 34, awal_y - 28), kode, fill=(33, 82, 223))
        kanvas.text((awal_x - 55, awal_y + idx * ukuran_sel + 40), kode, fill=(33, 82, 223))

    for baris_idx in range(len(label_kelas)):
        for kol_idx in range(len(label_kelas)):
            nilai = int(matriks[baris_idx, kol_idx])
            intensitas = nilai / maks_nilai
            r = int(238 - intensitas * 205)
            g = int(243 - intensitas * 161)
            b = int(255 - intensitas * 32)
            x1 = awal_x + kol_idx * ukuran_sel
            y1 = awal_y + baris_idx * ukuran_sel
            kanvas.rectangle([x1, y1, x1 + ukuran_sel, y1 + ukuran_sel], fill=(r, g, b), outline=(220, 226, 238), width=2)
            warna_teks = (255, 255, 255) if intensitas > 0.55 else (14, 20, 43)
            kanvas.text((x1 + 40, y1 + 42), str(nilai), fill=warna_teks)

    kanvas.text((60, tinggi - 58), "Target SKPL AI-07: Akurasi Uji >= 85% | Kriteria Split: Gini Impurity", fill=(74, 85, 120))
    citra.save(jalur_png, format="PNG")


def gambar_pohon_keputusan_png(model: DecisionTreeClassifier, nama_kolom: list[str], jalur_png: Path) -> None:
    """Menggambar diagram struktur cabang utama pohon keputusan (kedalaman 0 s.d. 3) ke berkas PNG."""
    lebar, tinggi = 1850, 980
    citra = Image.new("RGB", (lebar, tinggi), (246, 248, 252))
    kanvas = ImageDraw.Draw(citra)

    kanvas.rectangle([24, 20, lebar - 24, tinggi - 20], fill=(255, 255, 255), outline=(195, 204, 224), width=2)
    kanvas.text(
        (50, 42),
        f"Visualisasi Struktur Pohon Keputusan (max_depth terpilih = {model.get_depth()}, jumlah daun = {model.get_n_leaves()})",
        fill=(14, 20, 43),
    )
    kanvas.text(
        (50, 66),
        "Menampilkan 4 tingkat teratas (root s.d. kedalaman 3) dari pohon keputusan terlatih scikit-learn",
        fill=(74, 85, 120),
    )

    struktur = model.tree_
    kelas_model = list(model.classes_)

    def _gambar_simpul(id_simpul: int, kedalaman: int, x_tengah: int, y_atas: int, rentang_x: int) -> None:
        fitur_idx = int(struktur.feature[id_simpul])
        gini_val = float(struktur.impurity[id_simpul])
        sampel = int(struktur.n_node_samples[id_simpul])
        indeks_mayoritas = int(np.argmax(struktur.value[id_simpul][0]))
        label_pred = str(kelas_model[indeks_mayoritas])

        adalah_daun = fitur_idx < 0 or kedalaman >= 3
        if not adalah_daun:
            kiri_id = int(struktur.children_left[id_simpul])
            kanan_id = int(struktur.children_right[id_simpul])
            x_kiri = x_tengah - rentang_x
            x_kanan = x_tengah + rentang_x
            y_anak = y_atas + 190
            kanvas.line([x_tengah, y_atas + 76, x_kiri, y_anak], fill=(148, 163, 184), width=2)
            kanvas.line([x_tengah, y_atas + 76, x_kanan, y_anak], fill=(148, 163, 184), width=2)
            _gambar_simpul(kiri_id, kedalaman + 1, x_kiri, y_anak, max(rentang_x // 2, 105))
            _gambar_simpul(kanan_id, kedalaman + 1, x_kanan, y_anak, max(rentang_x // 2, 105))

        lebar_kotak, tinggi_kotak = 196, 76
        x1 = x_tengah - lebar_kotak // 2
        y1 = y_atas
        warna_isi = (236, 253, 245) if fitur_idx < 0 else (238, 243, 255)
        warna_garis = (5, 150, 105) if fitur_idx < 0 else (33, 82, 223)
        kanvas.rectangle([x1, y1, x1 + lebar_kotak, y1 + tinggi_kotak], fill=warna_isi, outline=warna_garis, width=2)

        if fitur_idx >= 0:
            nama_fitur = nama_kolom[fitur_idx]
            ambang = float(struktur.threshold[id_simpul])
            baris_1 = f"{nama_fitur} <= {ambang:.2f}"
        else:
            baris_1 = "Simpul Daun (Leaf)"
        baris_2 = f"gini={gini_val:.3f} | n={sampel}"
        baris_3 = f"kelas: {label_pred}"

        kanvas.text((x1 + 10, y1 + 10), baris_1[:26], fill=(14, 20, 43))
        kanvas.text((x1 + 10, y1 + 30), baris_2, fill=(74, 85, 120))
        kanvas.text((x1 + 10, y1 + 50), baris_3, fill=warna_garis)

    _gambar_simpul(0, 0, lebar // 2, 120, 430)
    citra.save(jalur_png, format="PNG")


def latih_dan_simpan_model() -> dict:
    """Menjalankan alur lengkap pelatihan model Decision Tree dan menyimpan seluruh 5 artefak DPPL."""
    dir_training = Path(__file__).resolve().parent
    jalur_csv = dir_training / "dataset_sintetis.csv"
    if not jalur_csv.exists():
        from ml_training.generate_dataset import bangkitkan_dataset

        bangkitkan_dataset(dir_training)

    df = pd.read_csv(jalur_csv)
    matriks_x, seri_y = susun_matriks_fitur(df)

    x_latih, x_uji, y_latih, y_uji = train_test_split(
        matriks_x,
        seri_y,
        test_size=UKURAN_UJI,
        stratify=seri_y,
        random_state=SEED_ACA,
    )

    pencarian = GridSearchCV(
        estimator=DecisionTreeClassifier(criterion="gini", random_state=SEED_ACA),
        param_grid={"max_depth": list(RENTANG_DEPTH)},
        cv=JUMLAH_LIPATAN_CV,
        scoring="accuracy",
    )
    pencarian.fit(x_latih, y_latih)

    model_terbaik: DecisionTreeClassifier = pencarian.best_estimator_
    depth_terpilih = int(pencarian.best_params_["max_depth"])
    skor_cv_terbaik = float(pencarian.best_score_)

    prediksi_uji = model_terbaik.predict(x_uji)
    akurasi_uji = float(accuracy_score(y_uji, prediksi_uji))
    laporan_teks = classification_report(y_uji, prediksi_uji, labels=MAPEL, digits=4)
    matriks_konfusi = confusion_matrix(y_uji, prediksi_uji, labels=MAPEL)
    aturan_pohon = export_text(model_terbaik, feature_names=list(matriks_x.columns), max_depth=5)

    jalur_joblib = ROOT_PROYEK / "rekomendasi" / "ml" / "model_rekomendasi.joblib"
    jalur_joblib.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(
        {
            "model": model_terbaik,
            "kolom": list(matriks_x.columns),
            "versi": VERSI_MODEL,
            "max_depth": depth_terpilih,
            "akurasi_uji": round(akurasi_uji, 4),
        },
        jalur_joblib,
    )

    jalur_cm = dir_training / "confusion_matrix.png"
    jalur_pohon = dir_training / "pohon.png"
    jalur_laporan = dir_training / "laporan_evaluasi.txt"

    gambar_confusion_matrix_png(matriks_konfusi, MAPEL, jalur_cm)
    gambar_pohon_keputusan_png(model_terbaik, list(matriks_x.columns), jalur_pohon)

    ringkasan_cv = "\n".join(
        f"  - max_depth={int(param['max_depth']):2d} : rata-rata akurasi 5-fold CV = {skor:.4f}"
        for param, skor in zip(pencarian.cv_results_["params"], pencarian.cv_results_["mean_test_score"])
    )
    df_cm = pd.DataFrame(matriks_konfusi, index=[f"Aktual_{m}" for m in MAPEL], columns=[f"Pred_{m}" for m in MAPEL])

    isi_laporan = (
        "=====================================================================\n"
        "LAPORAN EVALUASI MODEL DECISION TREE REKOMENDASI MAPEL MENTORA-LMS\n"
        "=====================================================================\n"
        f"Jumlah Baris Dataset  : {len(df)} baris (Latih: {len(x_latih)}, Uji: {len(x_uji)})\n"
        f"Jumlah Fitur Masukan  : {matriks_x.shape[1]} kolom\n"
        f"Kriteria Pemisahan    : Gini Impurity\n"
        f"max_depth Terpilih    : {depth_terpilih} (5-Fold Stratified Cross-Validation)\n"
        f"Skor Rata-rata CV     : {skor_cv_terbaik * 100:.2f}%\n"
        f"Akurasi Data Uji (20%): {akurasi_uji * 100:.2f}% (Target SKPL AI-07 >= 85%)\n\n"
        "1. Hasil 5-Fold Cross-Validation (max_depth 3 s.d. 12):\n"
        f"{ringkasan_cv}\n\n"
        "2. Classification Report per Mata Pelajaran (Data Uji):\n"
        f"{laporan_teks}\n"
        "3. Confusion Matrix 7x7 (Data Uji):\n"
        f"{df_cm.to_string()}\n\n"
        "4. Cuplikan Aturan Pohon Keputusan (Kedalaman <= 5):\n"
        f"{aturan_pohon}\n"
    )
    jalur_laporan.write_text(isi_laporan, encoding="utf-8")

    print(f"[OK] max_depth terpilih = {depth_terpilih} | Akurasi Data Uji = {akurasi_uji * 100:.2f}%")
    print(f"[OK] Artefak model tersimpan di: {jalur_joblib}")
    print(f"[OK] Laporan evaluasi, confusion_matrix.png, dan pohon.png berhasil dibuat.")
    return {
        "max_depth": depth_terpilih,
        "akurasi_uji": akurasi_uji,
        "jalur_joblib": jalur_joblib,
    }


if __name__ == "__main__":
    latih_dan_simpan_model()
