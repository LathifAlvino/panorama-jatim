"""Grafik Plotly bertema baby blue - cream - navy. Legenda selalu di atas, margin otomatis agar tidak terpotong."""
import plotly.graph_objects as go
import streamlit as st
from . import geo
from .data import CL, CL_COLOR, NAMES, fmt

FONT = dict(family="Inter, sans-serif", color="#1f3556", size=12)
LINE = ["#1f3556", "#6fb0e6", "#d9a84f", "#9fb3cc"]
CFG = {"displayModeBar": False}
CFG_STATIS = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False, "showAxisDragHandles": False,
              "showAxisRangeEntryBoxes": False, "doubleClickDelay": 0}   # tanpa zoom/geser; hover tetap jalan
TINGGI_PETA = 580   # ukuran peta cluster tetap
LEGEND = dict(orientation="h", yanchor="bottom", y=1.02, xanchor="center", x=.5, font=dict(size=12))


def _base(fig, h=420, top=60):
    fig.update_layout(height=h, margin=dict(l=10, r=10, t=top, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=FONT, legend=LEGEND, autosize=True,
                      separators=",.")   # desimal koma, ribuan titik (sumbu dan hover); label teks memakai fmt()
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _show(fig, key):
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def vbar(labels, values, key, colors, line=None, line_name="", clickable=True, bar_width=None, dec=2, unit="", bar_name="Jumlah wilayah"):
    """Batang vertikal dengan gaya sama di semua level drilldown. Mengembalikan label yang diklik."""
    labels, values = list(labels), [float(v) for v in values]
    fig = go.Figure(go.Bar(x=labels, y=values, marker=dict(color=colors, line=dict(width=0)), width=bar_width,
                           text=[fmt(v, dec) + unit for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:." + str(dec) + "f}" + unit + "<extra></extra>", name=bar_name,
                           selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    _base(fig, 440)
    fig.update_layout(bargap=.35, showlegend=bool(line), clickmode="event+select")
    fig.update_yaxes(range=[0, max(values + [1]) * 1.25], ticksuffix=unit, gridcolor="#e6eff9", zeroline=False)
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=labels, tickmode="array", tickvals=labels, ticktext=labels,
                     showgrid=False, tickangle=-35 if len(labels) > 5 else 0)   # hanya label yang ada (2023, 2024, 2025), tanpa 2023,5
    if line:
        fig.add_trace(go.Scatter(x=labels, y=line, mode="lines+markers", name=line_name, yaxis="y2",
                                 line=dict(color="#d9a84f", width=3), marker=dict(size=10, color="#d9a84f")))
        fig.update_layout(margin=dict(l=10, r=48, t=60, b=10),   # ruang kanan untuk judul sumbu supaya tidak terpotong
                          yaxis2=dict(overlaying="y", side="right", range=[0, max(line) * 1.4], showgrid=False, ticksuffix="",
                                      title=dict(text=line_name, standoff=14, font=dict(size=12, color="#b98a2f")),
                                      tickfont=dict(color="#b98a2f"), automargin=True))
    if not clickable:
        _show(fig, key)
        return None
    ev = st.plotly_chart(fig, key=f"ch_{key}", on_select="rerun", selection_mode="points", config=CFG)
    pts = ev.selection.points if ev and ev.selection else []
    if pts:
        i = pts[0].get("point_index", pts[0].get("point_number"))
        if i is not None and 0 <= i < len(labels):
            return labels[i]
    return None


def _posisi_label(nilai: dict, yrange):
    """Atur posisi label angka tiap titik agar tidak saling menimpa. nilai = {nama: [v per tahun]}.
    Per tahun, label ditempatkan di atas/bawah titik pada ruang yang masih kosong; kalau penuh, di samping titik."""
    u = (yrange[1] - yrange[0]) / 75 * 3.4          # tinggi satu label dalam satuan sumbu y
    nama = list(nilai)
    hasil = {n: [] for n in nama}
    for i in range(len(next(iter(nilai.values())))):
        terisi = [(nilai[n][i] - .25 * u, nilai[n][i] + .25 * u) for n in nama]      # titik/marker
        pos = {}
        for n in sorted(nama, key=lambda k: -nilai[k][i]):
            v = nilai[n][i]
            atas, bawah = (v + .3 * u, v + 1.4 * u), (v - 1.4 * u, v - .3 * u)
            bebas = lambda r: all(r[1] <= t[0] or r[0] >= t[1] for t in terisi)
            if bebas(atas): pos[n] = "top center"; terisi.append(atas)
            elif bebas(bawah): pos[n] = "bottom center"; terisi.append(bawah)
            else: pos[n] = "middle right" if len([p for p in pos.values() if p.startswith("middle")]) % 2 == 0 else "middle left"
        for n in nama:
            hasil[n].append(pos[n])
    return hasil


def tren_pilar(tahun, series: dict, key, yrange=(20, 75)):
    """Garis tren: {nama: [nilai per tahun]}. Posisi label angka diatur otomatis supaya tidak bertabrakan."""
    fig = go.Figure()
    posisi = _posisi_label(series, yrange)
    for n, (name, vals) in enumerate(series.items()):
        fig.add_trace(go.Scatter(x=[str(t) for t in tahun], y=vals, mode="lines+markers+text", name=name,
                                 text=[fmt(v) for v in vals], textposition=posisi[name], cliponaxis=False,
                                 textfont=dict(size=12, color=LINE[n % 4] if n % 4 != 3 else "#6b7f9c"),
                                 line=dict(color=LINE[n % 4], width=3, dash="dot" if name.startswith("Skor") else "solid"),
                                 marker=dict(size=9)))
    _base(fig, 430, top=80)
    fig.update_yaxes(gridcolor="#e6eff9", zeroline=False, range=list(yrange))
    fig.update_xaxes(type="category", categoryorder="array", categoryarray=[str(t) for t in tahun])
    _show(fig, key)


def komposisi(tahun, counts: dict, key):
    fig = go.Figure()
    for c in CL:
        fig.add_bar(x=[str(t) for t in tahun], y=counts[c], name=c, marker_color=CL_COLOR[c], text=counts[c],
                    textposition="inside", textfont=dict(color="#fff" if c == "Tinggi" else "#1f3556"))
    _base(fig, 430, top=80)
    fig.update_layout(barmode="stack", bargap=.4)
    fig.update_yaxes(gridcolor="#e6eff9", zeroline=False)
    fig.update_xaxes(type="category")
    _show(fig, key)


def donut(counts: dict, key, pusat=""):
    """Donut komposisi cluster; angka total di tengah lubang."""
    fig = go.Figure(go.Pie(labels=CL, values=[counts.get(c, 0) for c in CL], hole=.62, sort=False, direction="clockwise",
                           marker=dict(colors=[CL_COLOR[c] for c in CL], line=dict(color="#fff", width=3)),
                           textinfo="value", textposition="inside", insidetextfont=dict(size=15, color=["#ffffff" if c == "Tinggi" else "#1f3556" for c in CL]),
                           domain=dict(x=[0.05, 0.95], y=[0.0, 0.86]),
                           hovertemplate="%{label}: %{value} wilayah (%{percent})<extra></extra>"))
    _base(fig, 430, top=60)
    fig.update_layout(annotations=[dict(text=pusat, x=.5, y=.43, xref="paper", yref="paper", showarrow=False,
                                        font=dict(size=15, color="#1f3556", family="Poppins, sans-serif"))])
    _show(fig, key)


def radar(series: dict, key):
    """series: {nama: (nilai4, warna)}"""
    fig = go.Figure()
    for name, (vals, color) in series.items():
        v = list(vals) + [vals[0]]
        fig.add_trace(go.Scatterpolar(r=v, theta=NAMES + [NAMES[0]], name=name, fill="toself", opacity=.55,
                                      line=dict(color=color, width=2.5)))
    _base(fig, 470, top=50)
    # legenda di bawah radar: di atas, legenda menimpa label sumbu "Keterampilan Digital" yang berada di puncak radar
    fig.update_layout(polar=dict(bgcolor="rgba(255,255,255,0)", radialaxis=dict(range=[0, 90], gridcolor="#dce8f5")),
                      legend=dict(orientation="h", yanchor="top", y=-0.06, xanchor="center", x=.5, font=dict(size=12)),
                      margin=dict(l=110, r=110, t=50, b=70))
    _show(fig, key)


def aktual_skenario(before, after, key):
    fig = go.Figure()
    fig.add_bar(x=NAMES, y=list(before), name="Aktual", marker_color="#a9d3f5", text=[fmt(v) for v in before], textposition="outside", cliponaxis=False)
    fig.add_bar(x=NAMES, y=list(after), name="Skenario", marker_color="#1f3556", text=[fmt(v) for v in after], textposition="outside", cliponaxis=False)
    _base(fig, 430, top=70)
    fig.update_layout(barmode="group", bargap=.3)
    fig.update_yaxes(range=[0, 108], gridcolor="#e6eff9", zeroline=False)
    _show(fig, key)


def banding(series: dict, key):
    """Batang berkelompok per pilar. series: {nama: (nilai4, warna)}"""
    fig = go.Figure()
    for name, (vals, color) in series.items():
        fig.add_bar(x=NAMES, y=[float(v) for v in vals], name=name, marker_color=color,
                    text=[fmt(v) for v in vals], textposition="outside", cliponaxis=False)
    _base(fig, 430, top=70)
    fig.update_layout(barmode="group", bargap=.3)
    fig.update_yaxes(range=[0, 108], gridcolor="#e6eff9", zeroline=False)
    _show(fig, key)


# ------------------------------------------------------------------ peta
def _hover(r):
    return (f"<b>{r.wilayah}</b><br>Cluster: <b>{r.cluster}</b><br>Skor total: <b>{fmt(r.total)}</b><br>"
            f"Peringkat: {int(r.peringkat)} dari 38<br>Pilar terlemah: {r.pilar_terlemah}")


def _cincin(fc):
    """{nama wilayah: [cincin luar [(x, y), ...], ...]} dari GeoJSON. Bujur dikali cos(lintang tengah) agar bentuk tidak melebar.
    Pulau-pulau jauh di Laut Jawa (Bawean, Kangean, Masalembu) dilewati supaya daratan utama dan Madura tampil besar."""
    import math
    k = math.cos(math.radians(7.3))
    hasil = {}
    for f in fc["features"]:
        g = f["geometry"]
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poli in polis:
            r = poli[0]
            cx, cy = sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r)
            if cx > 114.95 or cy > -6.72 or cy < -8.9 or cx < 110.8:
                continue
            hasil.setdefault(f["id"], []).append([(x * k, y) for x, y in r])
    return hasil


def peta(rows, key, fc=None):
    """Peta Jawa Timur berwarna menurut cluster, berukuran tetap dan tidak bisa di-zoom atau digeser.
    Digambar sebagai poligon biasa (bukan subplot geo Plotly) supaya tidak perlu mengunduh peta dunia dan tidak ada zoom bawaan.
    `fc` = GeoJSON (id = nama wilayah); bila None dipakai peta kotak cadangan. Arahkan kursor: nama, cluster, skor total, peringkat."""
    fig = go.Figure()
    if fc is not None:
        cincin = _cincin(fc)
        urut = sorted(rows.itertuples(), key=lambda r: r.wilayah.startswith("Kota"))     # kota digambar terakhir (di atas kabupaten sekitarnya)
        for r in urut:
            for ring in cincin.get(r.wilayah, []):
                xs, ys = [p[0] for p in ring], [p[1] for p in ring]
                fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=CL_COLOR[r.cluster], hoveron="fills",
                                         line=dict(color="#ffffff", width=1), text=_hover(r), hoverinfo="text", name=r.cluster, showlegend=False,
                                         hoverlabel=dict(bgcolor=CL_COLOR[r.cluster], font=dict(color="#fff" if r.cluster == "Tinggi" else "#1f3556"))))
        _base(fig, TINGGI_PETA, top=0)
        fig.update_layout(showlegend=False, dragmode=False, hovermode="closest", margin=dict(l=0, r=0, t=0, b=0))
        fig.update_xaxes(visible=False, fixedrange=True, constrain="domain")
        fig.update_yaxes(visible=False, fixedrange=True, scaleanchor="x", scaleratio=1, constrain="domain")
    else:
        for c in CL:
            sub = rows[rows.cluster == c]
            if sub.empty:
                continue
            fig.add_trace(go.Scatter(x=[geo.TILE[w][0] for w in sub.wilayah], y=[geo.TILE[w][1] for w in sub.wilayah], mode="markers+text",
                                     marker=dict(symbol="square", size=64, color=CL_COLOR[c], line=dict(color="#fff", width=2)),
                                     text=[w.replace("Kabupaten ", "").replace("Kota ", "K. ")[:9] for w in sub.wilayah],
                                     textfont=dict(size=10, color="#fff" if c == "Tinggi" else "#1f3556"), name=c,
                                     hovertext=[_hover(r) for r in sub.itertuples()], hoverinfo="text",
                                     hoverlabel=dict(bgcolor=CL_COLOR[c], font=dict(color="#fff" if c == "Tinggi" else "#1f3556"))))
        _base(fig, TINGGI_PETA, top=10)
        fig.update_layout(showlegend=False, margin=dict(l=0, r=0, t=10, b=0), dragmode=False)
        fig.update_xaxes(visible=False, range=[-.7, 11.7], fixedrange=True)
        fig.update_yaxes(visible=False, range=[3.7, -.7], scaleanchor="x", fixedrange=True)
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG_STATIS)
