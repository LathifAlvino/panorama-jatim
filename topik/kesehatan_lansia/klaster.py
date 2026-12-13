"""Klaster K-Means yang dihitung otomatis dari data terbaru di database.

Dipakai dashboard Kesehatan - Lansia di Panorama, sehingga klaster ikut berubah saat data baru masuk
(misalnya lewat menu ETL) tanpa menjalankan skrip analisis manual. Isi dan metode sama dengan dashboard tim Lansia.
Metode sama dengan laporan: enam fitur, z-score, K-Means k = 3 (n_init 50, random_state 42), silhouette k = 2..6 (n_init 20).
"""
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.preprocessing import StandardScaler

FEAT = ["keluhan", "berobat_jalan", "mengobati_sendiri", "ke_puskesmas", "ke_rs", "ke_dokter_bidan"]
K = 3
MIN_WILAYAH = 20      # tahun dipakai hanya bila minimal sekian wilayah punya enam fitur lengkap


def tahun_klaster(r: pd.DataFrame):
    """Tahun terbaru yang datanya cukup lengkap untuk klastering (None bila tidak ada)."""
    kab = r[r.tipe != "Provinsi"]
    for y in sorted(kab.tahun.unique(), reverse=True):
        if len(kab[kab.tahun == y].dropna(subset=FEAT)) >= MIN_WILAYAH:
            return int(y)
    return None


def hitung(r: pd.DataFrame):
    """r = tabel ringkas (v_ringkas_total). Mengembalikan (hasil, silhouette, tahun); hasil kosong bila data belum cukup."""
    y = tahun_klaster(r)
    if y is None:
        return pd.DataFrame(), {}, None
    d = r[(r.tipe != "Provinsi") & (r.tahun == y)].dropna(subset=FEAT).sort_values("kode").reset_index(drop=True)
    X = StandardScaler().fit_transform(d[FEAT])
    sil = {k: round(float(silhouette_score(X, KMeans(k, n_init=20, random_state=42).fit_predict(X))), 3) for k in range(2, 7)}
    d["klaster"] = KMeans(K, n_init=50, random_state=42).fit_predict(X)
    return d[["kode", "nama", "tipe", "klaster"] + FEAT], sil, y
