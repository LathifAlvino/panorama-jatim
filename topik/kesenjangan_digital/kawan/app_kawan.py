"""Isi app.py buatan teman, dibungkus menjadi fungsi jalankan() (set_page_config dipanggil sekali di app.py induk)."""
import streamlit as st
from topik.kesenjangan_digital.kawan.utils import data as d, style
from topik.kesenjangan_digital.kawan.views import data_tps, drilldown, insight, ringkasan, whatif
PAGES = {"Ringkasan": ringkasan, "Drilldown": drilldown, "What-If": whatif, "Insight": insight, "Data": data_tps}


def jalankan():
    style.inject()
    try:
        d.muat_db()
    except Exception as e:
        st.error(f"Data Kesenjangan Digital belum bisa dibaca dari database. {e}")
        return
    if "tab_kd" not in st.session_state:
        st.session_state.tab_kd = "Ringkasan"

    # Menu atas: dibuat 'fixed' lewat CSS (.st-key-nav), jadi tetap terlihat saat halaman di-scroll
    with st.container(key="nav"):
        cols = st.columns(len(PAGES))
        for col, nama in zip(cols, PAGES):
            if col.button(nama, key=f"nav_{nama}", type="primary" if st.session_state.tab_kd == nama else "secondary"):
                if st.session_state.tab_kd != nama:
                    st.session_state.tab_kd = nama
                    st.session_state["_scroll"] = True
                st.rerun()

    if st.session_state.pop("_scroll", False):
        style.scroll_top()

    with st.container(key="kd"):   # pembungkus: aturan CSS baru hanya berlaku di dalam dashboard ini
        style.hero()
        PAGES[st.session_state.tab_kd].render()
