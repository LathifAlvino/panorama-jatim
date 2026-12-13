import pandas as pd
import streamlit as st
from . import data as d, style


def banner():
    if d.sumber_cluster() == "hitung":
        style.note("Cluster di dashboard ini dihitung ulang dari data (KMeans k=3, z-score per tahun, random_state=1). "
                   "Komposisi 2024 dan 2025 bisa berbeda dari laporan P2. Untuk memakai hasil resmi, isi tabel "
                   "<b>kmd_digital_klaster</b> (kolom: tahun, kabupaten_kota, cluster).")


def tabel(df: pd.DataFrame, dec=None, **kw):
    """Tabel dengan angka format Indonesia lewat d.fmt (koma desimal, minus \u2212). Urutan kolom tetap berdasarkan nilai angka aslinya.
    dec = {nama kolom: jumlah desimal}; kolom desimal yang tidak disebut memakai 2 desimal; kolom bulat dibiarkan."""
    dec = dec or {}
    fm = {}
    for c in df.columns:
        if c in dec:
            fm[c] = lambda v, n=dec[c]: "" if pd.isna(v) else d.fmt(v, n)
        elif pd.api.types.is_float_dtype(df[c]):
            fm[c] = lambda v: "" if pd.isna(v) else d.fmt(v, 2)
    st.dataframe(df.style.format(fm), hide_index=True, **kw)


def metrik(kolom, judul, nilai, delta=None, arah="auto", **kw):
    """st.metric dengan delta berangka Indonesia. arah='off' = tanpa panah (mis. 'tidak berubah'). Tanda minus \u2212 tidak dikenali
    Streamlit sebagai negatif, jadi arah panah untuk delta negatif diatur eksplisit ('down')."""
    if delta is not None and arah == "auto" and str(delta).startswith("\u2212"):
        arah = "down"
    if arah == "auto" or delta is None:
        return kolom.metric(judul, nilai, delta, **kw)
    try:
        return kolom.metric(judul, nilai, delta, delta_arrow=arah, **kw)
    except TypeError:   # Streamlit lama tanpa delta_arrow
        if arah == "down":
            return kolom.metric(judul, nilai, str(delta).replace("\u2212", "-", 1), **kw)
        return kolom.metric(judul, nilai, delta, **kw)
