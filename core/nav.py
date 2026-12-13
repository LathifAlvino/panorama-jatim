"""
Navigasi antarhalaman. app.py mendaftarkan semua halaman sekali, lalu topik cukup
memanggil tautan_beranda() atau tautan(id) tanpa perlu tahu cara kerja navigasinya.
"""
import streamlit as st


def simpan(halaman: dict):
    st.session_state["_halaman"] = halaman


def halaman(id_: str):
    return st.session_state["_halaman"][id_]


def tautan(id_: str, label: str, icon: str | None = None):
    st.page_link(halaman(id_), label=label, icon=icon)


def tautan_beranda():
    with st.container(key="kembali"):
        st.page_link(halaman("beranda"), label="Beranda", icon=":material/arrow_back:")
