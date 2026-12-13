"""Pilihan bagian, filter bersama, dan panel peta."""
import streamlit as st
from . import data as d, geo, charts


def filter_bar(kode, tahun_opsi, ylabel=str, default_tahun=2025, tahun_radio=False):
    """Filter tahun, jenis wilayah, dan wilayah. Mengembalikan dict dengan daftar nama terpilih."""
    f = st.session_state.setdefault("fk_flt", {})
    th0 = f.get("tahun_" + kode, default_tahun)
    th0 = th0 if th0 in tahun_opsi else default_tahun
    jen_opsi, wil_opsi = ["Semua", "Kabupaten", "Kota"], ["Semua wilayah"] + d.nama_wilayah()
    cols = st.columns([3.4, 2.2, 2.2])
    if tahun_radio:
        tahun = cols[0].radio("Tahun", tahun_opsi, index=tahun_opsi.index(th0), format_func=ylabel, horizontal=True, key=f"{kode}_ft")
    else:
        tahun = cols[0].selectbox("Tahun", tahun_opsi, index=tahun_opsi.index(th0), format_func=ylabel, key=f"{kode}_ft")
    jenis = cols[1].radio("Tipe wilayah", jen_opsi, index=jen_opsi.index(f.get("jenis", "Semua")), horizontal=True, key=f"{kode}_fj")
    wil = cols[2].selectbox("Wilayah tertentu", wil_opsi, index=wil_opsi.index(f.get("wilayah", "Semua wilayah")), key=f"{kode}_fw")
    f.update({"tahun_" + kode: tahun, "jenis": jenis, "wilayah": wil})
    names = d.pilih_nama(jenis, wil)
    label = wil if wil != "Semua wilayah" else (f"{jenis} ({len(names)} wilayah)" if jenis != "Semua" else "Jawa Timur (38 wilayah)")
    return dict(tahun=tahun, jenis=jenis, wilayah=wil, names=names, label=label)


def _geo(key):
    """GeoJSON yang sudah dicocokkan dengan nama wilayah, atau None bila belum ada."""
    raw = geo.muat(st.session_state.get("fk_geo_upload"))
    if raw is None:
        return None
    g, cocok, _, _ = geo.cocokkan(raw, d.nama_wilayah())
    return g if cocok else None


def _muat_geo(key):
    st.warning("File batas wilayah (GeoJSON) tidak ditemukan, jadi peta sementara berupa titik per wilayah. "
               f"Dicari di: {geo.lokasi_dicari()}. Letakkan `jatim_kabkota.geojson` di folder `data/` atau muat lewat kotak di bawah.")
    up = st.file_uploader("Muat GeoJSON batas kabupaten/kota", type=["geojson", "json"], key=f"geo_{key}")
    if up is not None:
        st.session_state["fk_geo_upload"] = up.getvalue()
        st.rerun()


def peta_panel(values, key, judul, unit="%", dec=2, diverging=False, sel=None, fn=None, warna=None, rng=None):
    """Peta wilayah terkunci (tidak bisa zoom/geser). Dengan GeoJSON berupa koroplet, tanpa GeoJSON berupa peta titik.
    warna + fn = peta menurut kategori; selain itu peta gradasi (rng = rentang warna tetap)."""
    g = _geo(key)
    if warna:
        charts.peta_kelas(g, values, key, fn, warna)
    elif g is None:
        charts.peta_titik(values, key, judul, unit, dec, diverging, sel, rng=rng)
    else:
        charts.peta(g, values, key, judul, unit, dec, diverging, sel, rng=rng)
    if g is None:
        _muat_geo(key)
