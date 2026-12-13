"""Kerangka dashboard: Proyeksi Kemiskinan Jatim."""
import streamlit as st
from topik.proyeksi_kemiskinan.kawan.core import state as ss, style
from topik.proyeksi_kemiskinan.kawan.sections import data_page, proyeksi

MENU = ["Ringkasan", "Drilldown", "What-If", "Insight", "Data"]
MODUL = {"Proyeksi": proyeksi}
HERO = ('Proyeksi Kemiskinan Jawa Timur',
        'Ke mana arah kemiskinan di 38 kab/kota Jatim sampai 2028? Proyeksi tren linear (Drift) dari data 2017–2025.',
        ['38 kab/kota · 2 skenario · 2026–2028'])
SUB = {"Drilldown": "Telusuri dari provinsi sampai satu wilayah, lengkap dengan riwayat dan proyeksinya.",
       "What-If": "Ubah laju penurunan dan pertumbuhan penduduk, lalu lihat dampaknya pada proyeksi.",
       "Insight": "Metode proyeksi, uji mundur, dan arah tindak lanjut.",
       "Data": "Seluruh data yang dipakai di dashboard ini, bisa diunduh per tahun."}


def jalankan():
    style.inject()
    bagian = ss.bagian_aktif("Proyeksi")
    if "pj_menu" not in st.session_state:
        st.session_state["pj_menu"] = MENU[0]
    with st.container(key="nav"):
        cols = st.columns(len(MENU))
        for col, nama in zip(cols, MENU):
            if col.button(nama, key=f"nav_{nama}", type="primary" if st.session_state["pj_menu"] == nama else "secondary"):
                st.session_state["pj_menu"] = nama
                st.session_state["pj_ke_atas"] = True
                st.rerun()
    if st.session_state.pop("pj_ke_atas", False):
        style.ke_atas()
    menu, mod = st.session_state["pj_menu"], MODUL[bagian]
    if menu == "Ringkasan":
        style.hero(*HERO)
        mod.ringkasan()
        return
    style.page_head(menu, SUB[menu])
    if menu == "Drilldown":
        mod.drilldown()
    elif menu == "What-If":
        mod.whatif()
    elif menu == "Insight":
        mod.insight()
    else:
        data_page.render(bagian)
