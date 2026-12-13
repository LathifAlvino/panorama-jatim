"""
Peta sebaran kabupaten/kota Jawa Timur (choropleth), dipakai semua dashboard topik lewat core/engine.py.

Batas wilayah: assets/geo_jatim_kabkota.geojson (diturunkan dari GADM, disederhanakan). Nama wilayah di berkas itu
sudah memakai bentuk baku database ("Kabupaten X", "Kota X"). Catatan data peta:
  - Berkas sumber tidak memuat Kota Blitar, jadi wilayah itu digambar sebagai titik penanda di koordinatnya.
  - Entri "Blitar" di sumber salah label (bertipe kota tapi berukuran kabupaten); sudah dikoreksi menjadi Kabupaten Blitar.
"""
import html as _h
import json
from pathlib import Path

import plotly.graph_objects as go
from plotly.colors import sample_colorscale
import streamlit as st

from core.format import nilai_rata, nilai_satuan, teks_nilai
from core.grafik import TEKS
from core.theme import AKSEN
from core.ui import html, kepala_kartu

GEO = Path(__file__).resolve().parent.parent / "assets" / "geo_jatim_kabkota.geojson"
TITIK = {"Kota Blitar": (112.1609, -8.0954)}          # wilayah yang tidak ada di berkas batas
ABU = "#D5DDE0"


@st.cache_data(show_spinner=False)
def _bentuk() -> dict:
    """nama wilayah -> (x, y): garis tepi satu wilayah (boleh banyak pulau, dipisah None) dalam bujur dan lintang."""
    out = {}
    for f in json.loads(GEO.read_text(encoding="utf-8"))["features"]:
        g = f["geometry"]
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        xs, ys = [], []
        for poli in polis:
            for cincin in poli:
                xs += [p[0] for p in cincin] + [None]
                ys += [p[1] for p in cincin] + [None]
        out[f["properties"]["nama"]] = (xs, ys)
    return out


def _warna_nilai(v: float, lo: float, hi: float, dasar: str) -> str:
    t = 0.5 if hi == lo else (v - lo) / (hi - lo)
    return sample_colorscale([[0, "#EAF6F3"], [0.5, "#8FD3C4"], [1, dasar]], [min(max(t, 0), 1)])[0]


def render_peta(k: str, cur, ind: str, thn, sat: str, warna: dict, urut: list, kel=None):
    """
    cur : baris semua wilayah pada filter (kolom kabupaten_kota, nilai, label); nilai bisa kosong.
    Pilihan warna: berdasarkan nilai indikator, atau berdasarkan klaster.
    Digambar sebagai poligon biasa (bukan subplot geo Plotly), karena subplot geo mengunduh peta dunia dari internet
    (cdn.plot.ly) dan peta jadi kosong bila jaringan membatasinya.
    """
    bentuk = _bentuk()
    d = cur[cur["kabupaten_kota"] != "Jawa Timur"].drop_duplicates("kabupaten_kota").set_index("kabupaten_kota")
    nilai = d["nilai"].dropna()
    lo, hi = (nilai.min(), nilai.max()) if len(nilai) else (0, 0)

    with st.container(key="card-peta"):
        kepala_kartu("Peta sebaran", f"{ind} · {thn}" + (f" · {kel}" if kel else ""))
        mode = st.radio("Warna peta berdasarkan", ["Nilai indikator", "Klaster"], horizontal=True, key=f"{k}_peta_mode",
                        label_visibility="collapsed")
        kiri, kanan = st.columns([1.7, 1], gap="medium")
        with kiri:
            fig = go.Figure()
            sudah_legenda = set()
            for nama, (xs, ys) in bentuk.items():
                v = nilai.get(nama)
                ada = v is not None and v == v
                lab = d["label"].get(nama, "Belum diklaster") if nama in d.index else None
                lab = lab if isinstance(lab, str) else "Belum diklaster"
                if not ada:
                    warna_isi, grup, tip = ABU, "Tanpa data / di luar filter", f"<b>{nama}</b><br>tidak ada nilai pada filter ini"
                elif mode == "Klaster":
                    warna_isi, grup = warna.get(lab, "#9AA0A6"), (f"Klaster {lab}" if lab != "Belum diklaster" else lab)
                    tip = f"<b>{nama}</b><br>{teks_nilai(v, sat)}<br>Klaster: {lab}"
                else:
                    warna_isi, grup = _warna_nilai(v, lo, hi, AKSEN), "nilai"
                    tip = f"<b>{nama}</b><br>{teks_nilai(v, sat)}<br>Klaster: {lab}"
                legenda = mode == "Klaster" and grup not in sudah_legenda
                sudah_legenda.add(grup)
                fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=warna_isi, hoveron="fills",
                                         line=dict(color="#FFFFFF", width=0.8), text=tip, hoverinfo="text", name=grup,
                                         legendgroup=grup, showlegend=legenda))
            for nama, (lon, lat) in TITIK.items():       # wilayah tanpa poligon: titik penanda
                if nama in d.index:
                    v = d.at[nama, "nilai"]
                    ada = v == v
                    lab = d.at[nama, "label"] if isinstance(d.at[nama, "label"], str) else "Belum diklaster"
                    c = ABU if not ada else (warna.get(lab, "#9AA0A6") if mode == "Klaster" else _warna_nilai(v, lo, hi, AKSEN))
                    fig.add_trace(go.Scatter(x=[lon], y=[lat], mode="markers", showlegend=False, hoverinfo="text",
                                             marker=dict(size=12, color=c, line=dict(width=1.5, color="#FFFFFF")),
                                             text=f"<b>{nama}</b><br>" + (teks_nilai(v, sat) if ada else "tidak ada nilai")))
            if mode == "Nilai indikator" and len(nilai):     # batang warna
                fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
                                         marker=dict(colorscale=[[0, "#EAF6F3"], [0.5, "#8FD3C4"], [1, AKSEN]], cmin=lo, cmax=hi if hi > lo else lo + 1,
                                                     color=[lo], showscale=True,
                                                     colorbar=dict(title=dict(text=sat, side="right"), thickness=12, len=0.7,
                                                                   outlinewidth=0, tickfont=dict(color=TEKS)))))
            fig.update_xaxes(visible=False, range=[110.85, 114.75], constrain="domain")
            fig.update_yaxes(visible=False, range=[-8.85, -6.7], scaleanchor="x", scaleratio=1.0085, constrain="domain")
            fig.update_layout(height=470, margin=dict(l=0, r=0, t=4, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              legend=dict(orientation="h", y=0, x=0, font=dict(color=TEKS, size=12)), font=dict(color=TEKS),
                              hoverlabel=dict(font_size=12))
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            st.caption("Kota Blitar tidak ada pada berkas batas wilayah, jadi ditampilkan sebagai titik. Pulau-pulau terjauh di timur Madura berada di luar bingkai.")
        with kanan:
            if nilai.empty:
                html('<div class="catatan">Tidak ada nilai untuk ditampilkan.</div>')
                return
            html(_daftar("Tertinggi", nilai.nlargest(5), sat) + _daftar("Terendah", nilai.nsmallest(5), sat))
            html(f'<div class="catatan">Rata-rata {nilai_rata(nilai.mean(), sat)} dari {len(nilai)} wilayah. '
                 f'{len(bentuk) + len(TITIK) - len(nilai)} wilayah tanpa nilai pada filter ini.</div>')


def _daftar(judul: str, s, sat: str) -> str:
    baris = "".join(f"<tr><td>{i}</td><td>{_h.escape(n)}</td><td class=\"angka\">{nilai_satuan(v, sat)}</td></tr>"
                    for i, (n, v) in enumerate(s.items(), start=1))
    return (f'<div class="tbl-wrap pendek" style="margin-bottom:12px"><table class="tbl"><thead><tr><th colspan="3">{judul} 5</th></tr></thead>'
            f"<tbody>{baris}</tbody></table></div>")
