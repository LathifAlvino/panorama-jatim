"""Akses data topik Infrastruktur Jalan: tabel jalan_panjang, jalan_kondisi_provinsi, dan jalan_forecast di MySQL
(diisi lewat `python database/muat_data.py`; panjang jalan juga bisa ditambah lewat menu ETL)."""
import streamlit as st

from core.db import query

TTL = 120


@st.cache_data(ttl=TTL, show_spinner=False)
def muat_jalan():
    """-> (panjang jalan, kondisi jalan provinsi per ruas, forecast jalan provinsi), semuanya DataFrame apa adanya dari database."""
    pj = query("SELECT kabupaten_kota, tahun, jalan_negara, jalan_provinsi, jalan_kabupaten_kota, jumlah_jalan, catatan "
               "FROM jalan_panjang ORDER BY kabupaten_kota, tahun")
    kd = query("SELECT kabupaten_kota, tahun, periode, nama_ruas, kondisi, km FROM jalan_kondisi_provinsi")
    fc = query("SELECT kabupaten_kota, tahun, jalan_provinsi_forecast FROM jalan_forecast")
    return pj, kd, fc
