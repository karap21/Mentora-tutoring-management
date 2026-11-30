"""
Modul: ml_training/generate_dataset.py
Deskripsi: Skrip offline pembuat 1.000 baris dataset sintetis rekomendasi mata pelajaran
           SMA Kurikulum Merdeka sesuai aturan pelabelan SKPL AI-04 & AI-05, dilengkapi
           profil siswa realistis berbahasa Indonesia menggunakan pustaka Faker (`id_ID`)
           (dengan fallback deterministik bila Faker belum terpasang).
Keterunutan:
- SKPL Bab 3.6: AI-03, AI-04 (rumus prioritas + noise 5%), AI-05 (1.000 baris, kelipatan 10).
- DPPL Bab 4.3: Menghasilkan `dataset_sintetis.csv` dan `dataset_profil_siswa_faker.csv`.
"""

from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT_PROYEK = Path(__file__).resolve().parent.parent
if str(ROOT_PROYEK) not in sys.path:
    sys.path.insert(0, str(ROOT_PROYEK))

from rekomendasi.ml.fitur import MAPEL  # noqa: E402

BONUS_TUJUAN = {"olimpiade": 40, "utbk": 20, "rapor": 10}
JUMLAH_BARIS_DATASET = 1000
SEED_TETAP = 42
PROPORSI_NOISE = 0.05

NAMA_DEPAN_CADANGAN = [
    "Aditya", "Aisyah", "Bagas", "Citra", "Dimas", "Fadhil", "Intan",
    "Kirana", "Luthfi", "Nabila", "Pratama", "Putri", "Rafi", "Salma", "Zahra",
]
NAMA_BELAKANG_CADANGAN = [
    "Saputra", "Wijaya", "Prameswari", "Hidayat", "Nugraha", "Kusuma",
    "Ramadhan", "Permata", "Santoso", "Maharani", "Setiawan", "Wibowo",
]
KOTA_SMA_CADANGAN = [
    "Bandung", "Jakarta", "Surabaya", "Yogyakarta", "Semarang",
    "Malang", "Medan", "Makassar", "Denpasar", "Bogor",
]


def hitung_label_prioritas(diminati: str, tujuan: str, skor: dict[str, int]) -> str:
    """Menghitung label mapel prioritas sesuai rumus SKPL AI-04 (seri -> mapel diminati)."""
    bonus = BONUS_TUJUAN[tujuan]
    prioritas = {
        kode: (100 - skor[kode]) + (bonus if kode == diminati else 0)
        for kode in MAPEL
    }
    nilai_puncak = max(prioritas.values())
    kandidat = [kode for kode in MAPEL if prioritas[kode] == nilai_puncak]
    return diminati if diminati in kandidat else kandidat[0]


def buat_generator_profil_indonesia(seed: int):
    """Mengembalikan fungsi pembuat profil siswa SMA menggunakan Faker('id_ID') atau fallback lokal."""
    try:
        from faker import Faker  # type: ignore

        fake = Faker("id_ID")
        Faker.seed(seed)

        def _ambil_profil(indeks: int, rng: np.random.Generator) -> dict[str, str]:
            nama = fake.name()
            kota = fake.city()
            kelas = str(rng.choice(["X", "XI", "XII"]))
            nomor_sma = int(rng.integers(1, 15))
            email_lokal = "".join(ch.lower() for ch in nama if ch.isalnum())[:14]
            return {
                "id_siswa": f"SIS-{indeks:04d}",
                "nama_siswa": nama,
                "email_siswa": f"{email_lokal}{indeks}@siswa.mentora.id",
                "kelas": kelas,
                "asal_sekolah": f"SMA Negeri {nomor_sma} {kota}",
            }

        return _ambil_profil, "Faker (id_ID)"
    except ImportError:
        def _ambil_profil_cadangan(indeks: int, rng: np.random.Generator) -> dict[str, str]:
            depan = str(rng.choice(NAMA_DEPAN_CADANGAN))
            belakang = str(rng.choice(NAMA_BELAKANG_CADANGAN))
            kota = str(rng.choice(KOTA_SMA_CADANGAN))
            kelas = str(rng.choice(["X", "XI", "XII"]))
            nomor_sma = int(rng.integers(1, 15))
            nama = f"{depan} {belakang}"
            return {
                "id_siswa": f"SIS-{indeks:04d}",
                "nama_siswa": nama,
                "email_siswa": f"{depan.lower()}.{belakang.lower()}{indeks}@siswa.mentora.id",
                "kelas": kelas,
                "asal_sekolah": f"SMA Negeri {nomor_sma} {kota}",
            }

        return _ambil_profil_cadangan, "Generator Deterministik Lokal (Kompatibel Faker id_ID)"


def bangkitkan_dataset(direktori_output: Path = None) -> tuple[Path, Path]:
    """Membangkitkan 1.000 baris dataset sintetis dan menyimpannya ke berkas CSV."""
    target_dir = direktori_output or Path(__file__).resolve().parent
    target_dir.mkdir(parents=True, exist_ok=True)

    rng = np.random.default_rng(SEED_TETAP)
    pembuat_profil, sumber_profil = buat_generator_profil_indonesia(SEED_TETAP)
    daftar_tujuan = list(BONUS_TUJUAN.keys())

    baris_inti: list[dict] = []
    baris_profil: list[dict] = []

    for nomor in range(1, JUMLAH_BARIS_DATASET + 1):
        diminati = str(rng.choice(MAPEL))
        tujuan = str(rng.choice(daftar_tujuan))
        skor = {kode: int(rng.integers(0, 11)) * 10 for kode in MAPEL}

        label_target = hitung_label_prioritas(diminati, tujuan, skor)
        if float(rng.random()) < PROPORSI_NOISE:
            label_target = str(rng.choice(MAPEL))

        data_fitur = {
            "mapel_diminati": diminati,
            "tujuan_belajar": tujuan,
            **{f"skor_{kode}": skor[kode] for kode in MAPEL},
            "label": label_target,
        }
        baris_inti.append(data_fitur)

        info_siswa = pembuat_profil(nomor, rng)
        baris_profil.append({**info_siswa, **data_fitur})

    jalur_utama = target_dir / "dataset_sintetis.csv"
    jalur_faker = target_dir / "dataset_profil_siswa_faker.csv"

    pd.DataFrame(baris_inti).to_csv(jalur_utama, index=False)
    pd.DataFrame(baris_profil).to_csv(jalur_faker, index=False)

    print(f"[OK] Dataset utama ({JUMLAH_BARIS_DATASET} baris) tersimpan di: {jalur_utama}")
    print(f"[OK] Dataset profil siswa ({sumber_profil}) tersimpan di: {jalur_faker}")
    return jalur_utama, jalur_faker


if __name__ == "__main__":
    bangkitkan_dataset()
