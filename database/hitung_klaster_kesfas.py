"""
Menghitung klaster Kesehatan - Fasilitas dan menulis database/data/hasil_klastering_baru.csv.
Jalankan dari folder utama proyek:   python database/hitung_klaster_kesfas.py

Data   : tiga indikator survei tahun 2025 dari database/data/data_kesehatan_jatim_long.csv
         (keluhan kesehatan, keluhan mengganggu aktivitas, lama rawat inap), 38 kabupaten/kota.
Metode : standardisasi z-score, K-Means 3 klaster, n_init=50, random_state=42.
Label  : Keluhan Tinggi = klaster dengan rata-rata keluhan kesehatan tertinggi.
         Dari dua klaster sisanya, Rawat Inap Lama = yang rata-rata lama rawat inapnya lebih panjang,
         Keluhan Rendah = yang lain.
Hasil tidak memakai angka yang diketik tangan, semuanya dihitung dari file data.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

DATA = Path(__file__).resolve().parent / "data"
TAHUN = 2025
FITUR = {
    "Persentase Penduduk dengan Keluhan Kesehatan": "keluhan_kesehatan",
    "Persentase Keluhan yang Mengganggu Aktivitas": "keluhan_terganggu_aktivitas",
    "Rata-rata Lama Rawat Inap": "rata2_lama_rawat_inap",
}
NOMOR = {"Keluhan Rendah": 0, "Keluhan Tinggi": 1, "Rawat Inap Lama": 2}

d = pd.read_csv(DATA / "data_kesehatan_jatim_long.csv")
x = (d[(d["tahun"] == TAHUN) & d["indikator"].isin(FITUR)]
     .pivot(index="kabupaten_kota", columns="indikator", values="nilai").rename(columns=FITUR)[list(FITUR.values())])
assert len(x) == 38 and not x.isna().any().any(), "Data survei 2025 harus lengkap untuk 38 wilayah"

z = StandardScaler().fit_transform(x)
km = KMeans(n_clusters=3, n_init=50, random_state=42).fit(z)
x["mentah"] = km.labels_
rata = x.groupby("mentah").mean()
tinggi = rata["keluhan_kesehatan"].idxmax()
sisa = rata.drop(index=tinggi)
nama = {tinggi: "Keluhan Tinggi", sisa["rata2_lama_rawat_inap"].idxmax(): "Rawat Inap Lama"}
nama[[i for i in rata.index if i not in nama][0]] = "Keluhan Rendah"

out = x.drop(columns="mentah").copy()
out["label"] = x["mentah"].map(nama)
out["klaster"] = out["label"].map(NOMOR)
out["tahun_data"] = TAHUN
out = out.reset_index()[["kabupaten_kota", *FITUR.values(), "klaster", "label", "tahun_data"]]
out.to_csv(DATA / "hasil_klastering_baru.csv", index=False, encoding="utf-8")

print(f"Silhouette k=3: {silhouette_score(z, km.labels_):.3f}")
print(out.groupby("label")[list(FITUR.values())].mean().round(2).assign(n=out.groupby("label").size()))
print("hasil_klastering_baru.csv ditulis:", len(out), "baris")
