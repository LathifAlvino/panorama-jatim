"""
Topik Proyeksi Kemiskinan: bagian "Proyeksi" dari dashboard kemiskinan buatan teman (tren dan proyeksi Drift 2026-2028).
Kode ada di folder kawan/; datanya dibaca dari database (tabel kmd_proyeksi_long).
"""
import streamlit as st

from core.kawan import kembali_beranda, sumber_data
from topik.proyeksi_kemiskinan.kawan.core import data as d
from topik.proyeksi_kemiskinan.kawan.dashboard import jalankan


def render():
    kembali_beranda("#3d2b72")
    try:
        d.muat_db()
    except d.DataBelumSiap as e:
        st.error(str(e))
        st.stop()
    jalankan()
    sumber_data("BPS Provinsi Jawa Timur, 2017–2025")
