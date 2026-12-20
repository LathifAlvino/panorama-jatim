"""Akses data topik Kependudukan: tabel pdd_penduduk di MySQL (diisi dengan mengimpor panorama-jatim.sql atau lewat menu ETL)."""
import pandas as pd
import streamlit as st

from core.db import query
from topik.kependudukan.hitung import INDIKATOR

TTL = 120


@st.cache_data(ttl=TTL, show_spinner=False)
def muat_penduduk():
    """-> DataFrame kabupaten_kota, tahun, nilai, catatan."""
    df = query("SELECT kabupaten_kota, tahun, nilai, catatan FROM pdd_penduduk WHERE indikator = :i", {"i": INDIKATOR})
    df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    return df
