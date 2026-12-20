"""Tab Data: tabel data, sumber per kelompok, riwayat pemuatan data. Input data dilakukan di master dashboard, bukan di sini."""
import pandas as pd
import streamlit as st

from core.theme import seksi
from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import sumber_html

SUMBER = pd.DataFrame([
    ("Keluhan kesehatan lansia", "2021–2025", "Profil Penduduk Lanjut Usia Jawa Timur, BPS Provinsi Jawa Timur", "keluhan_kesehatan"),
    ("Berobat jalan", "2021–2025", "Profil Penduduk Lanjut Usia Jawa Timur, BPS Provinsi Jawa Timur", "berobat_jalan"),
    ("Alasan tidak berobat jalan", "2021–2025", "Profil Penduduk Lanjut Usia Jawa Timur, BPS Provinsi Jawa Timur", "alasan_tidak_berobat"),
    ("Tempat berobat jalan (RS, klinik, puskesmas, dokter/bidan)", "2021–2025", "Profil Penduduk Lanjut Usia Jawa Timur, BPS Provinsi Jawa Timur (2021–2023 jawaban ganda)", "tempat_berobat"),
    ("Klaster dan indeks what-if", "Tahun terbaru yang lengkap", "Dihitung otomatis dari database oleh dashboard (K-Means k = 3)", "(tidak disimpan)")], columns=["Kelompok data", "Periode", "Sumber", "Tabel"])


def render(c):
    seksi("Sumber, kualitas, metode, dan keterbatasan data", "Dari mana angka berasal, bagaimana diolah, dan apa batasannya.")
    log = D.riwayat_etl()
    cnt = D.jumlah_baris()
    a, b = st.columns(2)
    with a.container(key="card-ls-data-sumber"):
        ui.card_title("Sumber dan kualitas data")
        st.dataframe(pd.DataFrame({"Tabel": list(cnt), "Baris": list(cnt.values())}), hide_index=True, width="stretch")
        st.markdown(f"**Total baris:** {sum(cnt.values()):,}".replace(",", ".") + f" | **Periode:** {c.years[0]}–{c.LAST} | **Tingkat wilayah:** 29 kabupaten, 9 kota, 1 provinsi")
        k = st.columns(3)
        k[0].metric("Pemuatan lewat ETL", len(log)); k[1].metric("Berhasil", int((log.status == "Berhasil").sum())); k[2].metric("Gagal", int((log.status != "Berhasil").sum()))
    with b.container(key="card-ls-data-metode"):
        ui.card_title("Metode dan keterbatasan")
        st.markdown("""
- **Alur data:** data mentah BPS → dimasukkan lewat master dashboard ke database bersama → dashboard ini membaca database, sehingga tampilannya ikut berubah saat data baru masuk.
- **Survei sampel:** angka lansia berasal dari publikasi Profil Penduduk Lanjut Usia yang berbasis survei sampel, jadi wilayah kecil bisa berfluktuasi antar tahun.
- **Tanda "-":** di tabel BPS ditulis 0 (nol atau tidak ada sampel).
- **Tempat berobat 2021–2023:** jawaban ganda (jumlah > 100%), tidak sebanding dengan 2024–2025.
- **Sumber utama:** semua indikator klaster berasal dari publikasi Profil Penduduk Lanjut Usia Jawa Timur (BPS Provinsi Jawa Timur). Hanya pembanding klaster dan jumlah lansia yang berasal dari Dinkes Jatim. Keluhan berasal dari survei, bukan dari catatan puskesmas.
- **Arti "mengobati sendiri":** persen dari lansia berkeluhan yang tidak berobat jalan dan memilih mengobati sendiri. Lansia yang tidak berobat ke puskesmas belum tentu mengobati sendiri (bisa ke dokter praktik, klinik, atau rumah sakit); tempat berobat dihitung terpisah.
- **Jumlah lansia dan SPM (sumber tambahan):** jumlah lansia (sasaran 60+, 2021–2025) dan cakupan skrining kesehatan lansia (SPM) berasal dari Dinkes Provinsi Jawa Timur, Profil Kesehatan 2021–2025 (Tabel 49 untuk 2021, Tabel 54 untuk 2022–2024, Tabel 56 untuk 2025). Sasaran lansia adalah proyeksi Dinkes dan bisa berubah antartahun, jadi jumlahnya dibaca per tahun, bukan sebagai tren. Dipakai hanya sebagai pembanding klaster dan untuk menampilkan jumlah orang, bukan untuk membentuk klaster.
- **Indeks what-if, proyeksi, dan klaster:** eksploratif, bukan prediksi (silhouette klaster ≈ 0,20).
""")
    with ui.kartu("data-tabel"):
        ui.card_title("Tabel data", "Ringkasan per wilayah-tahun (total laki-laki + perempuan)")
        cari = st.text_input("Cari wilayah", placeholder="mis. Jember", key="ls_cari")
        tb = c.R.copy()
        if cari:
            tb = tb[tb.nama.str.contains(cari, case=False, na=False)]
        tb = tb.sort_values(["tahun", "nama"], ascending=[False, True])
        st.caption(f"{len(tb)} baris sesuai filter")
        st.dataframe(tb.round(2), hide_index=True, width="stretch")
        ui.export_df(tb, "tabel_ringkas")
        ui.src(sumber_html(["keluhan", "berobat_jalan", "tidak_berobat", "ke_rs"], c.years, "Total laki-laki + perempuan; satu baris per wilayah-tahun (view v_ringkas_total)."))
    with ui.kartu("data-sumber-kelompok"):
        ui.card_title("Sumber data per kelompok", "Dari mana tiap angka berasal dan periode yang tersedia")
        st.dataframe(SUMBER, hide_index=True, width="stretch")
    with ui.kartu("data-riwayat"):
        ui.card_title("Riwayat pemuatan data", "Pemuatan data topik ini lewat menu ETL Panorama")
        if log.empty:
            st.caption("Belum ada pemuatan lewat menu ETL; data awal dimuat dari berkas CSV oleh database/muat_data.py.")
        st.dataframe(log, hide_index=True, width="stretch")
