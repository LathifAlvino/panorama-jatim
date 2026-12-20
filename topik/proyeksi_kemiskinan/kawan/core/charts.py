"""Grafik Plotly: legenda di atas grafik, margin otomatis agar tidak terpotong. Batang bisa diklik."""
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from .format import idn
from .data import COORD

NAVY, MID, BABY, PALE = "#3d2b72", "#7e5fc4", "#c3b1ee", "#ece5fa"
FONT = dict(family="Nunito Sans, sans-serif", color="#2d2745", size=13)
CFG = {"displayModeBar": False}
CFG_PETA = {"displayModeBar": False, "scrollZoom": False, "doubleClick": False}  # peta terkunci: tidak bisa zoom atau geser
GRID = "#eee8fa"
SEKUEN = [[0, "#f3effc"], [.5, "#b4a0e8"], [1, NAVY]]
DIVERG = [[0, "#c3b1ee"], [.5, "#ffffff"], [1, NAVY]]
LON, LAT = [110.95, 114.6], [-8.6, -6.75]


def _base(fig, h=400):
    fig.update_layout(height=h, autosize=True, margin=dict(l=10, r=14, t=54, b=14), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=FONT, separators=",.", hoverlabel=dict(font_family="Nunito Sans"),
                      legend=dict(orientation="h", yanchor="bottom", y=1.03, xanchor="left", x=0))
    fig.update_xaxes(automargin=True)
    fig.update_yaxes(automargin=True)
    return fig


def _legend_items(fig, items):
    for nama, warna in items:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=11, color=warna, symbol="square"), name=nama))


def bar(labels, values, key, colors, line=None, line_name="", clickable=True, bar_width=None, dec=1, unit="", signed=False,
        bar_name="Nilai", legend_items=None, line_unit="", line_dec=0, h=None):
    """Batang vertikal bergaya sama di semua level drilldown. Mengembalikan label yang diklik."""
    labels, values = list(labels), [float(v) for v in values]
    fig = go.Figure(go.Bar(x=labels, y=values, marker=dict(color=colors, line=dict(width=0)), width=bar_width, name=bar_name,
                           text=[f"{idn(v, dec)}{unit}" for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{x}: %{y:." + str(dec) + "f}" + unit + "<extra></extra>",
                           selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1))))
    _base(fig, h or (440 if len(labels) > 15 else 400))
    fig.update_layout(bargap=.35, showlegend=bool(line or legend_items), clickmode="event+select")
    lo, hi = (min(0, min(values)) * 1.45, max(0, max(values)) * 1.28) if signed else (0, max(values) * 1.22)
    fig.update_yaxes(range=[lo, hi], ticksuffix=unit, gridcolor=GRID, zeroline=signed, zerolinecolor="#b0a6cc")
    fig.update_xaxes(type="category", showgrid=False, tickangle=-35 if len(labels) > 6 else 0)
    if max(abs(v) for v in values) >= 10000:      # angka jiwa: tulis penuh, bukan 4M
        fig.update_yaxes(tickformat=",.0f")
        fig.update_traces(hovertemplate="%{x}: %{y:,.0f}<extra></extra>", textangle=-90 if len(labels) > 6 else 0)
    if legend_items:
        _legend_items(fig, legend_items)
    if line:
        ok = [v for v in line if v is not None and not (isinstance(v, float) and np.isnan(v))]
        fig.add_trace(go.Scatter(x=labels, y=line, mode="lines+markers", name=line_name, yaxis="y2", connectgaps=False,
                                 line=dict(color=MID, width=3), marker=dict(size=9, color="#fff", line=dict(color=MID, width=2.5)),
                                 hovertemplate="%{x}: %{y:." + str(line_dec) + "f}" + line_unit + "<extra></extra>"))
        fig.update_layout(margin=dict(l=8, r=56, t=52, b=12), yaxis2=dict(overlaying="y", side="right", range=[0, max(ok) * 1.45], showgrid=False,
                                      tickfont=dict(color=MID), ticksuffix=line_unit, automargin=True))
        if max(ok) >= 10000:
            fig.update_layout(yaxis2_tickformat=",.0f")
            fig.data[-1].hovertemplate = "%{x}: %{y:,.0f}<extra></extra>"
    if not clickable:
        st.plotly_chart(fig, key=f"ch_{key}", config=CFG)
        return None
    ev = st.plotly_chart(fig, key=f"ch_{key}", on_select="rerun", selection_mode="points", config=CFG)
    pts = ev.selection.points if ev and ev.selection else []
    if pts:
        i = pts[0].get("point_index", pts[0].get("point_number"))
        if i is not None and 0 <= i < len(labels):
            return labels[i]
    return None


def garis(series, key, unit="%", dec=2, band=None, h=400, vline=None, shade=None):
    """series: [dict(name, x, y, color, dash=None, width=3)]; band: dict(x, lo, hi, name)."""
    fig = go.Figure()
    if band:
        fig.add_trace(go.Scatter(x=list(band["x"]) + list(band["x"])[::-1], y=list(band["hi"]) + list(band["lo"])[::-1], fill="toself",
                                 fillcolor="rgba(169,207,238,.35)", line=dict(width=0), hoverinfo="skip", name=band.get("name", "Pita galat")))
    for s in series:
        fig.add_trace(go.Scatter(x=list(s["x"]), y=[float(v) for v in s["y"]], mode="lines+markers", name=s["name"],
                                 line=dict(color=s["color"], width=s.get("width", 3), dash=s.get("dash")), marker=dict(size=7),
                                 hovertemplate="%{x}: %{y:." + str(dec) + "f}" + unit + "<extra>" + s["name"] + "</extra>"))
    _base(fig, h)
    fig.update_layout(hovermode="x unified")
    fig.update_yaxes(gridcolor=GRID, zeroline=False, ticksuffix=unit)
    fig.update_xaxes(dtick=1, showgrid=False)
    if vline:
        fig.add_vline(x=vline, line=dict(color="#b0a6cc", dash="dot"))
    if shade:
        fig.add_vrect(x0=shade[0], x1=shade[1], fillcolor=PALE, opacity=.45, line_width=0, layer="below",
                      annotation_text=shade[2], annotation_position="top left", annotation_font=dict(size=11, color="#756f98"))
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def hbar(labels, values, key, colors, dec=2, unit="", legend_items=None, h=None, signed=True):
    labels, values = list(labels), [float(v) for v in values]
    fig = go.Figure(go.Bar(y=labels, x=values, orientation="h", marker=dict(color=colors), name="Nilai", showlegend=False,
                           text=[("+" if v > 0 and signed else "") + idn(v, dec) + unit for v in values], textposition="outside", cliponaxis=False,
                           hovertemplate="%{y}: %{x:." + str(dec) + "f}" + unit + "<extra></extra>"))
    _base(fig, h or max(260, 42 * len(labels) + 90))
    mx = max(abs(v) for v in values) or 1
    fig.update_layout(bargap=.4, showlegend=bool(legend_items))
    fig.update_xaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#b0a6cc", range=[min(0, min(values)) * 1.5 - mx * .05, max(0, max(values)) * 1.5 + mx * .05])
    fig.update_yaxes(autorange="reversed", showgrid=False)
    if legend_items:
        _legend_items(fig, legend_items)
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def stack(labels, series, key, dec=0, h=400):
    """Batang bertumpuk (positif/negatif). series: {nama: (nilai, warna)}"""
    fig = go.Figure()
    for nama, (vals, warna) in series.items():
        fig.add_bar(x=list(labels), y=[float(v) for v in vals], name=nama, marker_color=warna,
                    text=[idn(float(v), dec) for v in vals], textposition="inside",
                    hovertemplate="%{x}<br>" + nama + ": %{y:." + str(dec) + "f}<extra></extra>")
    _base(fig, h)
    fig.update_layout(barmode="relative", bargap=.45)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#b0a6cc")
    if any(abs(float(v)) >= 10000 for vals, _ in series.values() for v in vals):
        fig.update_yaxes(tickformat=",.0f")
        for tr in fig.data:
            tr.hovertemplate = "%{x}<br>" + tr.name + ": %{y:,.0f}<extra></extra>"
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def faktual_skenario(faktual, skenario, rentang, key, unit="%", dec=2):
    fig = go.Figure()
    fig.add_bar(x=["Faktual"], y=[faktual], marker_color=BABY, name="Faktual", text=[idn(faktual, dec) + unit], textposition="outside")
    fig.add_bar(x=["Skenario"], y=[skenario], marker_color=NAVY, name="Skenario", text=[idn(skenario, dec) + unit], textposition="outside",
                error_y=dict(type="constant", value=rentang, color=MID, thickness=2, width=8))
    _base(fig, 380)
    fig.update_layout(bargap=.55, showlegend=True)
    fig.update_yaxes(gridcolor=GRID, zeroline=False, ticksuffix=unit, range=[0, max(faktual, skenario) + rentang + 3])
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def _hex(h):
    h = h.lstrip("#")
    return [int(h[i:i + 2], 16) for i in (0, 2, 4)]


def _warna(skala, v):
    """Warna pada skala [[posisi, '#hex'], ...] untuk nilai 0..1."""
    v = min(1.0, max(0.0, float(v)))
    for (p0, c0), (p1, c1) in zip(skala, skala[1:]):
        if v <= p1:
            f = 0 if p1 == p0 else (v - p0) / (p1 - p0)
            return "rgb(%d,%d,%d)" % tuple(round(x + (y - x) * f) for x, y in zip(_hex(c0), _hex(c1)))
    return "rgb(%d,%d,%d)" % tuple(_hex(skala[-1][1]))


def poligon(geo):
    """[(luas, nama, xs, ys)] urut dari yang terbesar, agar wilayah kecil (mis. kota yang dikelilingi kabupaten) tergambar di atas."""
    out = []
    for f in geo["features"]:
        n = f["properties"].get("__wk")
        if not n:
            continue
        g = f["geometry"]
        polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        xs, ys, luas = [], [], 0.0
        for poly in polys:
            ring = poly[0]
            xs += [p[0] for p in ring] + [None]
            ys += [p[1] for p in ring] + [None]
            luas += abs(sum(ring[i][0] * ring[i + 1][1] - ring[i + 1][0] * ring[i][1] for i in range(len(ring) - 1))) / 2
        out.append((luas, n, xs, ys))
    return sorted(out, key=lambda a: -a[0])


def _gambar(geo, isi, hover, key, h, sel=None, bar=None):
    """Peta batas wilayah terkunci, digambar sebagai poligon berwarna (tanpa peta dasar Plotly, jadi tidak butuh unduhan tambahan).
    isi = {wilayah: warna}; hover = {wilayah: teks}; wilayah tanpa warna = abu-abu (di luar filter)."""
    fig = go.Figure()
    for _, n, xs, ys in poligon(geo):
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=isi.get(n, "#eceff5"), line=dict(color="#ffffff", width=.9),
                                 hoveron="fills", text=hover.get(n, ""), hoverinfo="text" if n in hover else "skip", showlegend=False))
    if sel:
        for _, n, xs, ys in poligon(geo):
            if n == sel:
                fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", line=dict(color=NAVY, width=3), hoverinfo="skip", showlegend=False))
    if bar:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", hoverinfo="skip", showlegend=False,
                                 marker=dict(size=0.1, color=[bar["lo"], bar["hi"]], cmin=bar["lo"], cmax=bar["hi"], colorscale=bar["skala"], showscale=True,
                                             colorbar=dict(title=dict(text=bar["judul"], side="top"), thickness=12, len=.8, ticksuffix=bar["unit"], outlinewidth=0))))
    _base(fig, h)
    fig.update_layout(margin=dict(l=0, r=0, t=8, b=0), dragmode=False)
    # bingkai tetap: Jawa Timur daratan, Madura, dan Kepulauan Kangean (pulau-pulau terjauh di utara tidak masuk bingkai agar peta tidak mengecil)
    fig.update_xaxes(visible=False, fixedrange=True, range=[110.85, 115.65], constrain="domain")
    fig.update_yaxes(visible=False, fixedrange=True, range=[-8.85, -6.25], scaleanchor="x", scaleratio=1, constrain="domain")
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG_PETA)


def peta(geo, values, key, judul, unit="%", dec=2, diverging=False, sel=None, h=400, rng=None):
    """Peta gradasi terkunci. values = Series per wilayah (NaN = di luar filter, abu-abu). rng = (min, max) tetap agar warna sebanding antartahun."""
    fin = [float(v) for v in values if v == v]
    if rng:
        lo, hi = rng
    elif diverging:
        hi = max(abs(v) for v in fin) if fin else 1.0
        lo = -hi
    else:
        lo, hi = (min(fin), max(fin)) if fin else (0.0, 1.0)
    skala = DIVERG if diverging else SEKUEN
    span = (hi - lo) or 1.0
    isi = {n: _warna(skala, (float(v) - lo) / span) for n, v in values.items() if v == v}
    hover = {n: f"{n}<br>{judul}: {idn(float(v), dec)}{unit}" for n, v in values.items() if v == v}
    _gambar(geo, isi, hover, key, h, sel, bar=dict(lo=lo, hi=hi, skala=skala, judul=judul, unit=unit))


def banding(labels, series, key, dec=1, h=380, unit=""):
    """Batang berkelompok. series: {nama: (nilai, warna)}"""
    fig = go.Figure()
    for nama, (vals, warna) in series.items():
        fig.add_bar(x=list(labels), y=[float(v) for v in vals], name=nama, marker_color=warna,
                    text=[idn(float(v), dec) + unit for v in vals], textposition="outside", cliponaxis=False,
                    hovertemplate="%{x}<br>" + nama + ": %{y:." + str(dec) + "f}" + unit + "<extra></extra>")
    _base(fig, h)
    allv = [abs(float(v)) for vals, _ in series.values() for v in vals]
    fig.update_layout(barmode="group", bargap=.3)
    fig.update_yaxes(gridcolor=GRID, zeroline=True, zerolinecolor="#b0a6cc", range=[min(0, min(float(v) for vals, _ in series.values() for v in vals)) * 1.4, max(allv) * 1.25])
    if any(abs(float(v)) >= 10000 for vals, _ in series.values() for v in vals):
        fig.update_yaxes(tickformat=",.0f")
        for tr in fig.data:
            tr.hovertemplate = "%{x}<br>" + tr.name + ": %{y:,.0f}<extra></extra>"
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def donut(labels, values, colors, pusat, key, h=380):
    """Donat komposisi; teks di tengah = pusat."""
    fig = go.Figure(go.Pie(labels=list(labels), values=[float(v) for v in values], hole=.62, sort=False, direction="clockwise",
                           marker=dict(colors=list(colors), line=dict(color="#fff", width=3)), textinfo="value", textfont=dict(size=15),
                           hovertemplate="%{label}: %{value} wilayah (%{percent})<extra></extra>"))
    _base(fig, h)
    fig.update_layout(margin=dict(l=8, r=8, t=48, b=8),
                      annotations=[dict(text=pusat, x=.5, y=.5, showarrow=False, font=dict(size=16, family="Poppins, sans-serif", color=NAVY))])
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG)


def peta_titik(values, key, judul, unit="%", dec=2, diverging=False, sel=None, h=400, rng=None):
    """Peta titik (tanpa GeoJSON): satu titik per wilayah menurut koordinat kira-kira. NaN = di luar filter."""
    names = [n for n in values.index if n in COORD]
    z = [float(values[n]) for n in names]
    fin = [v for v in z if v == v]
    zmax = max(abs(v) for v in fin) if diverging and fin else None
    ok = [i for i, v in enumerate(z) if v == v]
    out = [i for i, v in enumerate(z) if v != v]
    fig = go.Figure()
    if out:
        fig.add_trace(go.Scatter(x=[COORD[names[i]][1] for i in out], y=[COORD[names[i]][0] for i in out], mode="markers", hoverinfo="skip",
                                 marker=dict(size=9, color="#ebe5f7"), showlegend=False))
    fig.add_trace(go.Scatter(x=[COORD[names[i]][1] for i in ok], y=[COORD[names[i]][0] for i in ok], mode="markers", text=[names[i] for i in ok],
                             marker=dict(size=22, color=[z[i] for i in ok], colorscale=DIVERG if diverging else SEKUEN,
                                         cmin=rng[0] if rng else (-zmax if zmax else (min(fin) if fin else 0)), cmax=rng[1] if rng else (zmax if zmax else (max(fin) if fin else 1)),
                                         line=dict(color=[NAVY if names[i] == sel else "#fff" for i in ok], width=[3 if names[i] == sel else 1.5 for i in ok]),
                                         colorbar=dict(title=dict(text=judul, side="top"), thickness=12, len=.8, ticksuffix=unit, outlinewidth=0)),
                             hovertemplate="%{text}<br>" + judul + ": %{marker.color:." + str(dec) + "f}" + unit + "<extra></extra>", showlegend=False))
    _base(fig, h)
    fig.update_layout(margin=dict(l=0, r=0, t=8, b=0), dragmode=False)
    fig.update_xaxes(visible=False, range=LON, fixedrange=True)
    fig.update_yaxes(visible=False, range=LAT, scaleanchor="x", scaleratio=1, fixedrange=True)
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG_PETA)


def peta_kelas(geo, values, key, fn, warna, h=400):
    """Peta menurut kategori. fn = fungsi nilai -> nama kategori; warna = {kategori: warna} berurutan dari rendah ke tinggi. geo None = peta titik."""
    names = [n for n in values.index if values[n] == values[n]]
    kl = {n: fn(values[n]) for n in names}
    if geo is not None:
        _gambar(geo, {n: warna[kl[n]] for n in names}, {n: f"{n}<br>{idn(float(values[n]), 2)}% ({kl[n]})" for n in names}, key, h)
        return
    fig = go.Figure()
    for i, (k, w) in enumerate(warna.items()):
        ns = [n for n in names if kl[n] == k and n in COORD]
        fig.add_trace(go.Scatter(x=[COORD[n][1] for n in ns], y=[COORD[n][0] for n in ns], mode="markers", name=k, text=ns, customdata=[values[n] for n in ns],
                                 marker=dict(size=22, color=w, line=dict(color=MID if i == 0 else "#fff", width=1.5)),
                                 hovertemplate="%{text}<br>" + k + ": %{customdata:.2f}%<extra></extra>", showlegend=False))
    _base(fig, h)
    fig.update_layout(margin=dict(l=0, r=0, t=8, b=0), dragmode=False)
    fig.update_xaxes(visible=False, range=LON, fixedrange=True)
    fig.update_yaxes(visible=False, range=LAT, scaleanchor="x", scaleratio=1, fixedrange=True)
    st.plotly_chart(fig, key=f"ch_{key}", config=CFG_PETA)
