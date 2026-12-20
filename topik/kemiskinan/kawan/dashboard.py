"""Kerangka dashboard: Faktor Penentu Kemiskinan Jatim."""
import streamlit as st
from topik.kemiskinan.kawan.core import style
from topik.kemiskinan.kawan.sections import data_page, faktor

MENU = ["Ringkasan", "Drilldown", "What-If", "Insight", "Data"]
HERO = ('Faktor yang Berkaitan dengan Kemiskinan Jawa Timur',
        'Apa yang membedakan persentase penduduk miskin antarwilayah? Dashboard ini membandingkan 38 kabupaten/kota dengan model regresi enam faktor: lama sekolah, pertumbuhan ekonomi, PDRB per kapita, pengangguran, garis kemiskinan, dan angka harapan hidup.',
        [('38', 'Kabupaten/kota (29 kab, 9 kota)'), ('6', 'Faktor dalam model'), ('6', 'Tahun data, 2020–2025')])
SUB = {"Drilldown": "Telusuri dari provinsi sampai satu wilayah dan satu faktor. Klik batang pada grafik untuk masuk ke level berikutnya.",
       "What-If": "Ubah faktor dan lihat perkiraan persentase miskinnya.",
       "Insight": "Bagian wilayah dan rekomendasi mengikuti tahun dan kelompok wilayah yang dipilih.",
       "Data": "Seluruh data yang dipakai di dashboard ini, bisa diunduh per tahun."}


def jalankan():
    style.inject()
    if "fk_menu" not in st.session_state:
        st.session_state["fk_menu"] = MENU[0]
    with st.container(key="nav"):
        cols = st.columns(len(MENU))
        for col, nama in zip(cols, MENU):
            if col.button(nama, key=f"nav_{nama}", type="primary" if st.session_state["fk_menu"] == nama else "secondary"):
                st.session_state["fk_menu"] = nama
                st.session_state.pop("dd_fk_y", None)   # tahun Drilldown kembali ke tahun terbaru
                st.session_state["fk_ke_atas"] = True
                st.rerun()
    if st.session_state.pop("fk_ke_atas", False):
        style.ke_atas()
    menu = st.session_state["fk_menu"]
    if menu == "Ringkasan":
        style.hero(*HERO)
        faktor.ringkasan()
        return
    style.page_head(menu, SUB[menu])
    if menu == "Drilldown":
        faktor.drilldown()
    elif menu == "What-If":
        faktor.whatif()
    elif menu == "Insight":
        faktor.insight()
    else:
        data_page.render()
