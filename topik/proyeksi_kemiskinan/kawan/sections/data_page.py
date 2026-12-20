"""Halaman Data: hanya data yang dipakai dashboard, dengan pilihan tahun dan unduh CSV."""
import pandas as pd
import streamlit as st
from topik.proyeksi_kemiskinan.kawan.core import data as d, state as ss
from . import proyeksi

def render(bagian):
    _proyeksi()


def _tampil(df, nama_file, key):
    df = df.sort_values(["tahun", "wilayah"]).round(3)
    st.dataframe(df, hide_index=True, height=480)
    a, b = st.columns([1, 4])
    with a:
        st.download_button("Unduh CSV", df.to_csv(index=False).encode("utf-8-sig"), nama_file, "text/csv", key=key, type="primary", disabled=df.empty)
    b.caption(f"{len(df)} baris, tahun {', '.join(map(str, sorted(df.tahun.unique()))) or '-'}.")


def _proyeksi():
    flt = ss.filter_bar("dtp", ["Semua"] + proyeksi.ALL, skenario=True, default_tahun="Semua")
    t, names = flt["tahun"], flt["names"]
    pm, jm = d.seri_pm(flt["start"]), d.seri_jm(flt["start"])
    df = pd.DataFrame([{"wilayah": w, "jenis": d.jenis_map()[w], "tahun": y, "status": "Aktual" if y <= 2025 else "Proyeksi",
                        "persentase_miskin": pm.loc[w, y], "kategori": d.kategori(pm.loc[w, y]), "jumlah_penduduk_miskin_jiwa": int(round(jm.loc[w, y] * 1000))} for w in names for y in proyeksi.ALL])
    if t != "Semua":
        df = df[df.tahun == t]
    _tampil(df, "kemiskinan_proyeksi.csv", "dl_proyeksi")
