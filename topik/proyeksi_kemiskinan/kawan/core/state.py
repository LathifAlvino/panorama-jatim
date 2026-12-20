"""Pilihan bagian, filter bersama, dan panel peta."""
import streamlit as st
from . import data as d, geo, charts


BAGIAN = ["Faktor penentu", "Proyeksi"]


def bagian_aktif(paksa=None):
    if paksa:
        st.session_state["pj_bagian"] = paksa
    return st.session_state.setdefault("pj_bagian", BAGIAN[0])


def pilih_bagian(deskripsi):
    """Dua tombol besar pemilih bagian (Ringkasan)."""
    aktif = st.session_state.get("pj_bagian", BAGIAN[0])
    with st.container(key="bagian"):
        cols = st.columns(2)
        for col, b in zip(cols, BAGIAN):
            if col.button(f"{b}: {deskripsi[b]}", key=f"bagian_{b}", type="primary" if aktif == b else "secondary"):
                st.session_state["pj_bagian"] = b
                st.rerun()


def filter_bar(kode, tahun_opsi, ylabel=str, skenario=False, default_tahun=2025, tahun_radio=False, tanpa_tahun=False):
    """Filter tahun, jenis wilayah, dan wilayah. Mengembalikan dict dengan daftar nama terpilih."""
    f = st.session_state.setdefault("pj_flt", {})
    th0 = f.get("tahun_" + kode, default_tahun)
    th0 = th0 if th0 in tahun_opsi else default_tahun
    jen_opsi, wil_opsi = ["Semua", "Kabupaten", "Kota"], ["Semua wilayah"] + d.nama_wilayah()
    if tanpa_tahun:
        tahun = th0
        cols = st.columns([2.2, 2.2] + ([2.4] if skenario else []))
        jenis = cols[0].radio("Tipe wilayah", jen_opsi, index=jen_opsi.index(f.get("jenis", "Semua")), horizontal=True, key=f"{kode}_fj")
        wil = cols[1].selectbox("Wilayah tertentu", wil_opsi, index=wil_opsi.index(f.get("wilayah", "Semua wilayah")), key=f"{kode}_fw")
        sk = None
        if skenario:
            skl = list(d.SKEN)
            sk = cols[2].radio("Skenario proyeksi", skl, index=skl.index(f.get("sk", skl[0])), key=f"{kode}_fs")
    else:
        cols = st.columns([3.4, 2.2, 2.2] + ([2.2] if skenario else []))
        if tahun_radio:
            tahun = cols[0].radio("Tahun", tahun_opsi, index=tahun_opsi.index(th0), format_func=ylabel, horizontal=True, key=f"{kode}_ft")
        else:
            tahun = cols[0].selectbox("Tahun", tahun_opsi, index=tahun_opsi.index(th0), format_func=ylabel, key=f"{kode}_ft")
        jenis = cols[1].radio("Tipe wilayah", jen_opsi, index=jen_opsi.index(f.get("jenis", "Semua")), horizontal=True, key=f"{kode}_fj")
        wil = cols[2].selectbox("Wilayah tertentu", wil_opsi, index=wil_opsi.index(f.get("wilayah", "Semua wilayah")), key=f"{kode}_fw")
        sk = None
        if skenario:
            skl = list(d.SKEN)
            sk = cols[3].radio("Skenario proyeksi", skl, index=skl.index(f.get("sk", skl[0])), key=f"{kode}_fs")
    f.update({"tahun_" + kode: tahun, "jenis": jenis, "wilayah": wil, **({"sk": sk} if sk else {})})
    names = d.pilih_nama(jenis, wil)
    label = wil if wil != "Semua wilayah" else (f"{jenis} ({len(names)} wilayah)" if jenis != "Semua" else "Jawa Timur (38 wilayah)")
    return dict(tahun=tahun, jenis=jenis, wilayah=wil, names=names, label=label, start=d.SKEN[sk] if sk else 2017, sk=sk)


def _geo(key):
    """GeoJSON yang sudah dicocokkan dengan nama wilayah, atau None bila belum ada."""
    try:
        raw = geo.muat(st.session_state.get("pj_geo_upload"))
        if raw is None:
            st.warning(f"File GeoJSON tidak ditemukan di {geo.DIR}. Peta ditampilkan sebagai titik.")
            return None
        g, cocok, tak, _ = geo.cocokkan(raw, d.nama_wilayah())
    except Exception as e:  # file rusak / tidak terbaca: tampilkan alasannya, jangan diam-diam
        st.warning(f"GeoJSON gagal dibaca ({type(e).__name__}: {e}). Peta ditampilkan sebagai titik.")
        return None
    if not cocok:
        st.warning("Nama wilayah di GeoJSON tidak ada yang cocok dengan data. Peta ditampilkan sebagai titik.")
        return None
    if tak:
        st.caption("Wilayah GeoJSON tanpa pasangan di data: " + ", ".join(tak))
    return g


def _muat_geo(key):
    with st.expander("Pakai peta batas wilayah (GeoJSON)"):
        st.caption("Peta saat ini berupa titik per wilayah karena batas wilayah belum termuat. Letakkan file GeoJSON batas kabupaten/kota Jawa Timur di data/jatim_kabkota.geojson, atau muat di sini.")
        up = st.file_uploader("Muat GeoJSON", type=["geojson", "json"], key=f"geo_{key}")
        if up is not None:
            st.session_state["pj_geo_upload"] = up.getvalue()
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
