"""Bagian "Proyeksi" dashboard Infrastruktur: prakiraan panjang jalan provinsi 2026-2027 dari dashboard tim
(Machine Learning, regresi linear + dummy perubahan level 2024). Data prakiraan: tabel jalan_forecast; data aktual: jalan_panjang.
Hanya menampilkan data yang ada: tidak ada angka yang diisi atau dibulatkan sendiri."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.format import angka, nilai_satuan
from core.grafik import terang
from core.ui import html, kepala_kartu, kpi

IND = "Jalan provinsi"
JATIM = "Jawa Timur"
PAL = ["#0F9D8A", "#FB923C", "#7C5CD6", "#3E6D9C", "#C1432D"]
CFG = {"displayModeBar": False}


def _aktual(D):
    """Panjang jalan provinsi aktual: semua wilayah + baris Jawa Timur."""
    a = D.df[D.df["indikator"] == IND][["kabupaten_kota", "tahun", "nilai"]]
    b = D.prov[D.prov["indikator"] == IND][["kabupaten_kota", "tahun", "nilai"]]
    return pd.concat([a, b], ignore_index=True).dropna(subset=["nilai"])


def render_proyeksi(S, D, tipe="Semua"):
    k = S.kunci
    fc = D.prak[D.prak["indikator"] == IND][["kabupaten_kota", "tahun", "nilai"]].dropna(subset=["nilai"]) if D.prak is not None else None
    with st.container(key="card-proyeksi"):
        if fc is None or fc.empty:
            kepala_kartu("Proyeksi jalan provinsi", "prakiraan dari dashboard tim")
            html('<div class="catatan">Tabel prakiraan (jalan_forecast) belum terisi, jadi grafik proyeksi belum bisa ditampilkan. '
                 "Muat dengan <code>python database/muat_data_tim.py</code>.</div>")
            return
        akt = _aktual(D)
        tahun_fc = sorted(int(t) for t in fc["tahun"].unique())
        ly = int(akt["tahun"].max())
        kepala_kartu("Proyeksi jalan provinsi", f"prakiraan {tahun_fc[0]}–{tahun_fc[-1]} (km)")

        punya = sorted(set(fc["kabupaten_kota"]) & set(akt["kabupaten_kota"]) - {JATIM})
        opsi = [JATIM] + punya
        pil = st.multiselect("Bandingkan wilayah (maks. 5)", opsi, default=[JATIM], max_selections=5, key=f"{k}_proy_w")
        if not pil:
            st.info("Pilih minimal satu wilayah.")
        else:
            # ---- ringkasan wilayah pertama
            w0 = pil[0]
            a0 = akt[(akt["kabupaten_kota"] == w0) & (akt["tahun"] == ly)]["nilai"]
            f0 = fc[fc["kabupaten_kota"] == w0].set_index("tahun")["nilai"]
            v0 = float(a0.iloc[0]) if len(a0) else None
            cols = st.columns(len(tahun_fc) + 2, gap="small")
            with cols[0]:
                kpi(f"{w0} · aktual {ly}", nilai_satuan(v0, "km"), "data hasil pengukuran", putih=True, jeda=0.0)
            for i, t in enumerate(tahun_fc):
                v = f0.get(t)
                sub = "prakiraan model" if v is None or v0 is None else f"{'+' if v - v0 >= 0 else '−'}{angka(abs(v - v0), 2)} km vs {ly}"
                with cols[i + 1]:
                    kpi(f"Prakiraan {t}", nilai_satuan(None if v is None else float(v), "km"), sub, jeda=0.08 * (i + 1))
            akhir = f0.get(tahun_fc[-1])
            with cols[-1]:
                if akhir is None or not v0:
                    kpi(f"Perubahan sampai {tahun_fc[-1]}", "–", "tidak ada acuan", jeda=0.3)
                else:
                    persen = (float(akhir) - v0) / v0 * 100
                    kpi(f"Perubahan sampai {tahun_fc[-1]}", ("+" if persen >= 0 else "−") + angka(abs(persen), 2) + "%",
                        f"dibanding aktual {ly}", jeda=0.3)

            # ---- line chart: aktual (garis tegas) + prakiraan (putus-putus, disambung dari titik aktual terakhir)
            fig = go.Figure()
            for i, w in enumerate(pil):
                c = PAL[i % len(PAL)]
                a = akt[akt["kabupaten_kota"] == w].sort_values("tahun")
                f = fc[fc["kabupaten_kota"] == w].sort_values("tahun")
                fig.add_trace(go.Scatter(x=a["tahun"].astype(int), y=a["nilai"], mode="lines+markers", name=w,
                                         line=dict(color=c, width=2.5), marker=dict(size=6), legendgroup=w,
                                         hovertemplate=w + "<br>%{x}: %{y:,.2f} km<extra></extra>"))
                if len(f):
                    xs = list(f["tahun"].astype(int))
                    ys = list(f["nilai"])
                    if len(a) and int(a["tahun"].iloc[-1]) == ly:
                        xs, ys = [ly] + xs, [float(a["nilai"].iloc[-1])] + ys
                    fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines+markers", name=f"{w} (prakiraan)", legendgroup=w,
                                             line=dict(color=c, width=2.5, dash="dash"), marker=dict(size=7, symbol="diamond"),
                                             hovertemplate=w + " (prakiraan)<br>%{x}: %{y:,.2f} km<extra></extra>"))
            fig.add_vrect(x0=ly, x1=tahun_fc[-1], fillcolor="#7C5CD6", opacity=0.07, line_width=0,
                          annotation_text="prakiraan", annotation_position="top left", annotation_font_size=11)
            terang(fig, 380)
            fig.update_layout(legend=dict(orientation="h", y=1.16, x=0), margin=dict(l=4, r=4, t=36, b=4))
            fig.update_xaxes(dtick=1, showgrid=False)
            fig.update_yaxes(title_text="km", rangemode="tozero")
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"{k}_proy_grafik_{'|'.join(pil)}")
            st.caption("Garis tegas = data aktual, garis putus-putus = prakiraan (bukan hasil pengukuran). Prakiraan 2026–2027 dari dashboard tim; "
                       "2028 dihitung Panorama dengan metode yang sama (regresi linear dilatih dari data 2021 + dummy perubahan level 2024). "
                       "Jalan provinsi 2024 memakai data Dinas PU Bina Marga dan model memasukkan dummy perubahan level 2024 "
                       "(lihat Catatan data dan metode).")
