"""Akses data topik Ekonomi (tabel eko_* di MySQL)."""
import pandas as pd
import streamlit as st

from core.db import query

TTL = 120

# ------------------------------------------------------------------ Ekonomi
EKO_INDIKATOR = ["PDRB per kapita", "Persentase penduduk miskin", "Tingkat pengangguran terbuka (TPT)",
                 "Tingkat partisipasi angkatan kerja (TPAK)"]
EKO_URUT = ["Kinerja Ekonomi Tinggi", "Kinerja Ekonomi Sedang", "Perlu Perhatian Ekonomi"]
EKO_WARNA = {"Kinerja Ekonomi Tinggi": "#4C8C5B", "Kinerja Ekonomi Sedang": "#3E6D9C", "Perlu Perhatian Ekonomi": "#C1432D"}
EKO_FITUR = {"pdrb_per_kapita": "PDRB per kapita (Rp)", "persen_kemiskinan": "Penduduk miskin (%)",
             "tpt_persen": "Pengangguran terbuka, TPT (%)", "tpak_persen": "Partisipasi angkatan kerja, TPAK (%)"}


@st.cache_data(ttl=TTL, show_spinner=False)
def muat_ekonomi():
    """Di database PDRB per kapita tersimpan dalam ribu Rupiah. Untuk tampilan dikalikan 1.000 dan satuannya \"Rp\",
    sehingga nominal tampil sebagai Rp 23.147.700 (bukan \"23.147,7 ribu Rp\"). Data di database tidak diubah."""
    df = query("SELECT kabupaten_kota, tahun, indikator, nilai, satuan, catatan FROM eko_data_long")
    df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    ribu = (df["indikator"] == "PDRB per kapita") & df["satuan"].astype(str).str.contains("ribu", case=False)
    df.loc[ribu, "nilai"] = df.loc[ribu, "nilai"] * 1000
    df.loc[ribu, "satuan"] = "Rp"
    kl = query("SELECT * FROM eko_klaster").rename(columns={"nama_klaster": "label"})
    for c in EKO_FITUR:
        kl[c] = pd.to_numeric(kl[c], errors="coerce")
    kl["pdrb_per_kapita"] = kl["pdrb_per_kapita"] * 1000
    return df, kl, None


def daftar_eko(df):
    return [i for i in EKO_INDIKATOR if i in set(df["indikator"])]
