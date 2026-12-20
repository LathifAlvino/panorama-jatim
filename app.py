"""
Panorama - titik masuk aplikasi.
Jalankan dengan:  streamlit run app.py
"""
import streamlit as st

from core.config import APP_NAME, APP_TAGLINE
from core import nav
from core.db import tes_koneksi

st.set_page_config(
    page_title=f"{APP_NAME} · {APP_TAGLINE}",
    layout="wide",
    initial_sidebar_state="collapsed",
)

from beranda import home  # noqa: E402
from etl import page as etl_page  # noqa: E402
from topik.kesehatan_fasilitas import page as kes_fasilitas  # noqa: E402
from topik.kesehatan_lansia import page as kes_lansia  # noqa: E402
from topik.kependudukan import page as kependudukan  # noqa: E402
from topik.ekonomi import page as ekonomi  # noqa: E402
from topik.infrastruktur import page as infrastruktur  # noqa: E402
from topik.kemiskinan import page as faktor_kemiskinan  # noqa: E402
from topik.proyeksi_kemiskinan import page as proyeksi_kemiskinan  # noqa: E402
from topik.kesenjangan_digital import page as kesenjangan  # noqa: E402

halaman = {
    "beranda": st.Page(home.render, title="Beranda", url_path="beranda", default=True),
    "kesehatan-fasilitas": st.Page(kes_fasilitas.render, title="Kesehatan – Fasilitas", url_path="kesehatan-fasilitas"),
    "kesehatan-lansia": st.Page(kes_lansia.render, title="Kesehatan – Lansia", url_path="kesehatan-lansia"),
    "kependudukan": st.Page(kependudukan.render, title="Kependudukan", url_path="kependudukan"),
    "ekonomi": st.Page(ekonomi.render, title="Ekonomi", url_path="ekonomi"),
    "infrastruktur": st.Page(infrastruktur.render, title="Infrastruktur", url_path="infrastruktur"),
    "faktor-kemiskinan": st.Page(faktor_kemiskinan.render, title="Faktor Kemiskinan", url_path="faktor-kemiskinan"),
    "proyeksi-kemiskinan": st.Page(proyeksi_kemiskinan.render, title="Proyeksi Kemiskinan", url_path="proyeksi-kemiskinan"),
    "kesenjangan-digital": st.Page(kesenjangan.render, title="Kesenjangan Digital", url_path="kesenjangan-digital"),
    "etl": st.Page(etl_page.render, title="Unggah Data (ETL)", url_path="etl"),
}
nav.simpan(halaman)

# Semua angka berasal dari MySQL: kalau database mati, tidak ada halaman yang ditampilkan.
terhubung, pesan = tes_koneksi()
if not terhubung:
    st.cache_data.clear()   # buang hasil query lama supaya angka tersimpan tidak muncul lagi
    st.error("Database belum tersambung. Periksa pengaturan koneksi (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, DB_SSL_CA), lalu muat ulang halaman ini.")
    st.caption(pesan)
    if "1049" in pesan:
        st.warning("Database belum dibuat di MySQL. Impor panorama-jatim.sql versi terbaru (sudah memuat CREATE DATABASE), "
            "atau jalankan `python database/muat_data.py` (membuat database otomatis).")
    st.button("Coba lagi")
    st.stop()

st.navigation(list(halaman.values()), position="hidden").run()
