"""Akses data topik Infrastruktur jalan (tabel jalan_* di MySQL)."""
import numpy as np
import pandas as pd
import streamlit as st

from core.db import query

TTL = 120

# ------------------------------------------------------------------ Infrastruktur jalan
JALAN_URUT = ["Jaringan Panjang", "Jaringan Sedang", "Jaringan Pendek"]
JALAN_WARNA = {"Jaringan Panjang": "#2F5F9F", "Jaringan Sedang": "#4FA3A5", "Jaringan Pendek": "#9BA8C9"}
JALAN_FITUR = {"jalan_negara": "Jalan negara (km)", "jalan_provinsi": "Jalan provinsi (km)",
               "jalan_kabupaten_kota": "Jalan kabupaten/kota (km)"}
JALAN_PANJANG = {"jumlah_jalan": "Jumlah jalan", "jalan_negara": "Jalan negara", "jalan_provinsi": "Jalan provinsi",
                 "jalan_kabupaten_kota": "Jalan kabupaten/kota"}
JALAN_URUT_INDIKATOR = list(JALAN_PANJANG.values())


TAHUN_TAMBAHAN = (2028,)     # tahun prakiraan yang dihitung Panorama sendiri (tabel jalan_forecast hanya sampai 2027)
LATIH_DARI, DUMMY_LEVEL = 2021, 2024


def tambah_prakiraan(pj: pd.DataFrame, fc: pd.DataFrame, tahun_baru=TAHUN_TAMBAHAN) -> pd.DataFrame:
    """Perpanjang prakiraan jalan provinsi dengan metode dashboard tim: regresi linear (OLS) pada tahun dan dummy
    perubahan level 2024, dilatih dari data 2021 dst. Dicek terhadap tabel jalan_forecast: hasilnya sama untuk 2026 dan 2027
    di semua wilayah, jadi 2028 memakai metode yang sama persis. Data di database tidak diubah."""
    h = pj[["kabupaten_kota", "tahun", "jalan_provinsi"]].copy()
    h["jalan_provinsi"] = pd.to_numeric(h["jalan_provinsi"], errors="coerce")
    baru = []
    for w in sorted(set(fc["kabupaten_kota"])):
        g = h[(h["kabupaten_kota"] == w) & (h["tahun"] >= LATIH_DARI)].dropna(subset=["jalan_provinsi"])
        if len(g) < 4:
            continue
        X = np.c_[np.ones(len(g)), g["tahun"], (g["tahun"] >= DUMMY_LEVEL).astype(float)]
        b = np.linalg.lstsq(X, g["jalan_provinsi"].values.astype(float), rcond=None)[0]
        for t in tahun_baru:
            if not ((fc["kabupaten_kota"] == w) & (fc["tahun"] == t)).any():
                baru.append({"kabupaten_kota": w, "tahun": t, "nilai": float(b @ [1.0, t, float(t >= DUMMY_LEVEL)]),
                             "indikator": "Jalan provinsi"})
    return pd.concat([fc, pd.DataFrame(baru)], ignore_index=True) if baru else fc


@st.cache_data(ttl=TTL, show_spinner=False)
def muat_jalan():
    pj = query("SELECT * FROM jalan_panjang")
    bagian = []
    for kol, nama in JALAN_PANJANG.items():
        t = pj[["kabupaten_kota", "tahun"]].copy()
        t["indikator"], t["nilai"], t["satuan"] = nama, pd.to_numeric(pj[kol], errors="coerce"), "km"
        bagian.append(t)
    df = pd.concat(bagian, ignore_index=True)
    df["kelompok"] = None
    kl = query("SELECT * FROM jalan_klaster")
    for c in list(JALAN_FITUR) + ["jumlah_jalan"]:
        kl[c] = pd.to_numeric(kl[c], errors="coerce")
    fc = query("SELECT kabupaten_kota, tahun, jalan_provinsi_forecast AS nilai FROM jalan_forecast")
    fc["nilai"] = pd.to_numeric(fc["nilai"], errors="coerce")
    fc["indikator"] = "Jalan provinsi"
    fc = tambah_prakiraan(pj, fc)
    return df, kl, fc


def daftar_jalan(df):
    return [i for i in JALAN_URUT_INDIKATOR if i in set(df["indikator"])]

