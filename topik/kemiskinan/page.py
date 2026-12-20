"""
Topik Faktor Kemiskinan: bagian "Faktor penentu" dari dashboard kemiskinan buatan teman (regresi enam faktor, 2020-2025).
Kode ada di folder kawan/; datanya dibaca dari database (tabel kmd_faktor_long).
Tombol Beranda ada di pojok kiri atas untuk kembali ke halaman awal.
"""
import streamlit as st

from core.kawan import kembali_beranda, sumber_data
from topik.kemiskinan.kawan.core import data as d
from topik.kemiskinan.kawan.dashboard import jalankan


def render():
    kembali_beranda("#1b3a6b")
    try:
        d.muat_db()
    except d.DataBelumSiap as e:
        st.error(str(e))
        st.stop()
    jalankan()
    sumber_data("BPS Provinsi Jawa Timur, 2020–2025")
