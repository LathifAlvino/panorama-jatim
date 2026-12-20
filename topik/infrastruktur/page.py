"""Dashboard Infrastruktur Jalan. Data dari tabel jalan_panjang, jalan_kondisi_provinsi, dan jalan_forecast; rumus di hitung.py.
Isi mengikuti dashboard-jatim Topik 3 (Infrastruktur Jalan): ringkasan (KPI, peringkat, kondisi jalan), peta sebaran, tren & bandingkan,
tren & proyeksi, drill down (Jawa Timur > kab/kota > kondisi > ruas jalan), what-if perbaikan jalan, insight, tabel wilayah, dan metodologi.
Kunci widget memakai awalan in_ ; wilayah yang sedang dipilih disimpan di st.session_state['in_w'] dan dipakai semua bagian."""
import colorsys
import html as _h
import time

import pandas as pd
import plotly.graph_objects as go
from plotly.colors import sample_colorscale
import streamlit as st

from core.config import KARTU_BY_ID
from core.grafik import TEKS, margin_kanan, terang
from core.peta import ABU, TITIK, _bentuk
from core.theme import AKSEN
from core.topik_ui import jangkar, nav_topik, sampul_topik, tema_topik
from core.ui import html, kepala_kartu, kpi
from topik.infrastruktur import data as d
from topik.infrastruktur import hitung as h

K = KARTU_BY_ID["infrastruktur"]
MENU = [("Ringkasan", "ringkasan"), ("Peta", "peta"), ("Tren", "tren"), ("Proyeksi", "proyeksi"), ("Drill down", "drilldown"),
        ("What-if", "whatif"), ("Insight", "insight"), ("Data", "data")]
PAL = ["#0F9D8A", "#FB923C", "#7C5CD6", "#3E6D9C", "#C1432D"]
KOTA, PILIH = "#7C5CD6", "#12312E"
KC = ["#6FAE8B", "#E3C46A", "#E39A55", "#CF6F68"]          # baik, sedang, rusak ringan, rusak berat
CFG = {"displayModeBar": False}
JENIS = ["Semua", "Kabupaten", "Kota"]
SKALA = {0: [[0, "#EAF6F3"], [0.5, "#8FD3C4"], [1, AKSEN]],          # km
         1: [[0, "#EEF6EF"], [0.5, "#9CCBA9"], [1, "#2F7D4F"]],      # persen baik: hijau = tinggi
         2: [[0, "#FFF1EC"], [0.5, "#F0A98F"], [1, "#C1432D"]]}      # persen rusak: merah = tinggi


# ------------------------------------------------------------------ bantuan umum
def _klik(ev):
    try:
        pts = ev.selection.points
    except AttributeError:
        pts = (ev or {}).get("selection", {}).get("points", [])
    if not pts:
        return None
    v = pts[0].get("customdata")
    return v[0] if isinstance(v, (list, tuple)) and v else v


def _e(x):
    return _h.escape(str(x))


def _nama(x):
    return "Jawa Timur (total)" if x == h.JATIM else x


def _ul(items):
    return "<ul style='margin:6px 0 0 18px;line-height:1.7'>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


def _ol(items):
    return "<ol style='margin:6px 0 0 20px;line-height:1.7'>" + "".join(f"<li>{x}</li>" for x in items) + "</ol>"


def _wsel():
    return st.session_state.get("in_w", h.JATIM)


def _pilih(opsi, label, kunci, paksa=False):
    """Pilihan wilayah yang dipakai bersama semua bagian (st.session_state['in_w']). Kunci widget memuat wilayah aktif
    supaya pilihan baru dari grafik atau bagian lain langsung terbaca. paksa=True: wilayah aktif yang tidak ada di daftar
    ditampilkan sebagai Jawa Timur di bagian ini saja (pilihan bersama tidak diubah); paksa=False: tetap ditampilkan agar pesannya jelas."""
    cur = _wsel()
    if cur not in opsi:
        if paksa:
            cur = h.JATIM
        else:
            opsi = opsi + [cur]
    p = st.selectbox(label, opsi, index=opsi.index(cur), key=f"{kunci}_{cur}", format_func=_nama)
    if p != cur:
        st.session_state["in_w"] = p
        st.rerun()
    return p


def _gaya_khusus():
    """CSS kecil khusus topik Infrastruktur agar baris KPI dan breadcrumb sejajar rapi."""
    html(
        "<style>"
        ".kpi-top { min-height: 34px; align-items: center; }"
        ".kpi-sub { min-height: 17px; }"
        ".in-crumb-cur { font-weight: 600; color: #12312E; font-size: 14px; line-height: 38px; white-space: nowrap; }"
        "</style>"
    )


def _ke_drill(nama):
    return f'<a href="#drilldown" style="color:{AKSEN};font-weight:600;text-decoration:none">Buka Drill down {_e(nama)} ↓</a>'


def _daftar(judul, urut):
    baris = "".join(f'<tr><td>{i}</td><td>{_e(n)}</td><td class="angka">{v}</td></tr>' for i, (n, v) in enumerate(urut, start=1))
    return (f'<div class="tbl-wrap pendek" style="margin-bottom:12px"><table class="tbl"><thead><tr><th colspan="3">{judul} 5</th></tr></thead>'
            f"<tbody>{baris}</tbody></table></div>")


def _batang_kondisi_periode(D, nama, tinggi=300):
    """Komposisi kondisi jalan provinsi (%) per periode, batang bertumpuk."""
    fig = go.Figure()
    qs = [D.kond(nama, p) for p in D.per]
    for i, k in enumerate(h.KONDISI):
        y = [round(q["v"][i] / q["t"] * 100, 1) if q["t"] else 0 for q in qs]
        fig.add_trace(go.Bar(x=[h.per_lbl(p) for p in D.per], y=y, name=k, marker_color=KC[i],
                             text=[f"{v:.1f}".replace(".", ",") if v >= 5 else "" for v in y],
                             textposition="inside", insidetextanchor="middle", textangle=0, textfont=dict(size=11),
                             hovertemplate=k + "<br>%{x}: %{y:,.1f}%<extra></extra>"))
    terang(fig, tinggi)
    fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=58, b=4), bargap=0.38)
    fig.update_xaxes(type="category", tickangle=0, showgrid=False)
    fig.update_yaxes(range=[0, 100], title_text="%")
    return fig


def _donat(labels, vals, colors, tinggi=260, margin_top=24):
    """Diagram donat: semua angka persentase ditampilkan di dalam irisan (termasuk irisan kecil)."""
    tot = sum(vals)
    pcts = [(v / tot * 100) if tot else 0 for v in vals]
    fig = go.Figure(go.Pie(
        labels=[f"{lbl} ({h.f1(p)}%)" for lbl, p in zip(labels, pcts)],
        values=[round(v, 1) for v in vals],
        hole=0.42, sort=False, marker=dict(colors=colors),
        text=[f"{h.f1(p)}%" if p > 0 else "" for p in pcts],
        textinfo="text", textposition="inside", insidetextorientation="auto", textfont=dict(size=11),
        hovertemplate="%{label}<br>%{value:,.1f} km<extra></extra>",
    ))
    terang(fig, tinggi)
    fig.update_layout(uniformtext_minsize=9, uniformtext_mode="show", legend=dict(orientation="v", x=1.0, y=0.5), margin=dict(l=4, r=4, t=margin_top, b=4))
    return fig


def _garis_prov(D, w, tinggi=300):
    """Jalan provinsi: data aktual (garis tegas) dan forecast (putus-putus, disambung dari titik aktual terakhir)."""
    a = [r[1] for r in w.y]
    fig = go.Figure()
    fig.add_trace(go.Scatter(x=D.yrs, y=a, mode="lines+markers", name="Aktual", line=dict(color=PAL[0], width=2.5),
                             hovertemplate="%{x}: %{y:,.1f} km<extra>Aktual</extra>"))
    if w.f and all(v is not None for v in w.f):
        fig.add_trace(go.Scatter(x=[D.ly] + D.fy, y=[a[-1]] + list(w.f), mode="lines+markers", name="Forecast",
                                 line=dict(color=PAL[1], width=2.5, dash="dash"), marker=dict(symbol="diamond", size=7),
                                 hovertemplate="%{x}: %{y:,.1f} km<extra>Forecast</extra>"))
    terang(fig, tinggi)
    fig.update_layout(legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=44, b=4))
    fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
    fig.update_yaxes(title_text="km", rangemode="tozero")
    return fig


# ================================================================ 1. ringkasan
def _profil(D, nama, pre):
    """Profil satu wilayah: jalan provinsi, jumlah jalan, kondisi, forecast, tren, dan komposisi kondisi."""
    w = D.wil(nama)
    q = D.kond(nama, D.lp)
    P = w.y[D.yrs.index(D.ly)]
    with st.container(key=f"card-in-profil-{pre}"):
        kepala_kartu(f"Profil: {_e(nama)}", "klik batang peringkat atau pilih wilayah untuk mengganti")
        a, b, c, e = st.columns(4, gap="small")
        with a:
            kpi(f"Jalan provinsi {D.ly}", h.km1(P[1]) + " km", f"Forecast {D.lf}: {h.km1(w.f[-1])} km" if w.f and w.f[-1] is not None else "Forecast belum tersedia", putih=True)
        with b:
            kpi(f"Total jalan {D.ly}", "–" if P[3] is None else h.fmt(P[3]) + " km", "Negara, provinsi & kab/kota", jeda=0.08)
        with c:
            kpi(f"Kondisi baik ({h.per_lbl(D.lp)})", h.p2(q["baik"]) + "%" if q["t"] else "–", f"{h.km1(q['v'][0])} km jalan provinsi" if q["t"] else "Data kondisi belum tersedia", jeda=0.16)
        with e:
            kpi(f"Kondisi rusak ({h.per_lbl(D.lp)})", h.p2(q["prusak"]) + "%" if q["t"] else "–", f"{h.km1(q['rusak'])} km · ringan + berat" if q["t"] else "–", jeda=0.24)
        k1, k2 = st.columns(2, gap="medium")
        k1.plotly_chart(_garis_prov(D, w, 260), width="stretch", config=CFG, key=f"in_prof1_{pre}_{nama}")
        if q["t"]:
            k2.plotly_chart(_donat(h.KONDISI, q["v"], KC, tinggi=260, margin_top=30), width="stretch", config=CFG, key=f"in_prof2_{pre}_{nama}")
        else:
            k2.info("Wilayah ini tidak punya data kondisi jalan provinsi.")
        html(_ke_drill(nama))


def _ringkasan(D):
    jangkar("ringkasan")
    with st.container(key="card-filter"):
        c = st.columns([1, 1.6, 2.2], vertical_alignment="bottom")
        y = c[0].selectbox("Tahun", D.yrs[::-1], key="in_thn")
        ukuran = c[1].selectbox("Ukuran", [u[0] for u in h.UKURAN], key="in_ukuran")
        jenis = c[2].radio("Jenis wilayah", JENIS, horizontal=True, key="in_jenis")
    mi = dict(h.UKURAN)[ukuran]
    O = h.peringkat(D, y, mi, jenis)
    st.caption(f"Filter aktif: {y} · {ukuran} · {len(O)} wilayah memiliki data")
    T = h.tabel_kpi(D, y)
    P, dp, k, k24 = T["P"], T["dp"], T["k"], T["k24"]
    sub_pv = "Tahun dasar" if dp is None else ("▲ " if dp > 0 else "▼ " if dp < 0 else "■ ") + h.km1(abs(dp)) + f" km vs {y - 1}"
    a, b, c, e = st.columns(4, gap="small")
    with a:
        kpi("Jalan provinsi Jatim", h.km1(P[1]) + " km", sub_pv, putih=True)
    with b:
        kpi("Total jalan Jatim", "–" if P[3] is None else h.fmt(P[3]) + " km",
            f"Data tidak tersedia ({y})" if P[3] is None else "Negara, provinsi & kab/kota", jeda=0.08)
    with c:
        kpi("Porsi jalan provinsi", "–" if P[3] is None else h.p2(P[1] / P[3] * 100) + "%",
            "Total jalan belum tersedia" if P[3] is None else f"dari total jalan Jatim ({y})", jeda=0.16)
    with e:
        kpi("Cakupan wilayah", f"{T['n_prov']} / {len(D.w)}", f"memiliki jalan provinsi ({y})", jeda=0.24)
    dq = (lambda x, z: h.delta_poin(x, z)) if k24 else (lambda x, z: "")
    mt = D.mantap
    lbl_per = h.per_lbl(D.lp)
    a, b, c, e = st.columns(4, gap="small")
    with a:
        kpi(f"Kondisi baik ({lbl_per})", h.p2(k["baik"]) + "%",
            f"{h.km1(k['v'][0])} km · {dq(k['baik'], k24['baik'])}" if k24 else f"{h.km1(k['v'][0])} km jalan provinsi", jeda=0.0)
    with b:
        kpi(f"Jalan mantap ({lbl_per})", h.p2(mt(k)) + "%",
            f"Baik + sedang · {dq(mt(k), mt(k24))}" if k24 else "Kondisi baik + sedang", jeda=0.08)
    with c:
        kpi(f"Jalan rusak ({lbl_per})", h.p2(k["prusak"]) + "%",
            f"{h.km1(k['rusak'])} km · {dq(k['prusak'], k24['prusak'])}" if k24 else f"{h.km1(k['rusak'])} km · ringan + berat", jeda=0.16)
    with e:
        dF = T["dF"]
        sub_fc = "Forecast belum tersedia" if dF is None else ("▲ " if dF > 0 else "▼ " if dF < 0 else "■ ") + h.km1(abs(dF)) + f" km vs {D.ly}"
        kpi(f"Forecast jalan {D.lf}", "–" if dF is None else h.km1(D.p.f[-1]) + " km", sub_fc, jeda=0.24)
    st.caption(f"Ringkasan kondisi jalan provinsi ({lbl_per}): jalan mantap mencakup kondisi baik + sedang, sedangkan jalan rusak mencakup rusak ringan + berat; "
               "penurunan pada kondisi baik menandakan pergeseran kualitas jalan.")
    wsel = _wsel()
    kiri, kanan = st.columns([1.15, 1], gap="medium")
    with kiri:
        with st.container(key="card-peringkat"):
            kepala_kartu(f"Peringkat {ukuran.split(' (')[0].lower()}", f"{y} · teal = kabupaten, ungu = kota")
            if not O:
                st.warning("Tidak ada data untuk filter ini (jumlah jalan tidak tersedia pada 2016–2020 dan 2024).")
            else:
                teks = [h.km1(v) for _, v in O]
                fig = go.Figure(go.Bar(
                    x=[v for _, v in O], y=[w.n for w, _ in O], orientation="h", customdata=[[w.n] for w, _ in O], marker_cornerradius=4,
                    marker_color=[PILIH if w.n == wsel else (KOTA if w.kota else AKSEN) for w, _ in O],
                    text=teks, textposition="outside", cliponaxis=False, hovertemplate="%{customdata[0]}<br>%{x:,.1f} km<extra></extra>"))
                terang(fig, max(360, 24 * len(O) + 40))
                fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan(teks), t=10, b=4), bargap=0.25)
                fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=[w.n for w, _ in O])
                ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points",
                                     key=f"in_rank_{y}_{mi}_{jenis}_{wsel}")
                st.caption("Klik batang untuk melihat profil wilayah di bawah (klik lagi untuk membatalkan). Wilayah tanpa data pada tahun ini tidak ditampilkan. "
                           "Data jalan kab/kota dan jumlah jalan tersedia untuk 2021–2023 dan 2025.")
                pil = _klik(ev)
                if pil and pil in {w.n for w, _ in O}:
                    st.session_state["in_w"] = h.JATIM if pil == wsel else pil
                    st.rerun()
    with kanan:
        with st.container(key="card-kondisi-periode"):
            kepala_kartu("Kondisi jalan provinsi per periode", "% dari jalan provinsi Jawa Timur")
            st.plotly_chart(_batang_kondisi_periode(D, h.JATIM, 300), width="stretch", config=CFG, key="in_kondisi_jt")
            st.caption("Mencakup jalan provinsi (Dinas PU Bina Marga), sekitar ±3% dari total jalan. Data 2024 dihitung satu titik karena Q1–Q4 identik.")
        with st.container(key="card-aktual-forecast"):
            kepala_kartu("Jalan provinsi Jawa Timur", f"aktual {D.yrs[0]}–{D.ly} dan forecast {D.fy[0]}–{D.lf} (km)")
            st.plotly_chart(_garis_prov(D, D.p, 280), width="stretch", config=CFG, key="in_aktual_jt")
            st.caption(f"Forecast: regresi linear ({h.LATIH_DARI}–{D.ly}) dengan variabel perubahan level 2024; indikatif.")
    if wsel != h.JATIM:
        _profil(D, wsel, "rk")
    else:
        st.caption("Klik salah satu batang peringkat untuk menampilkan profil kabupaten/kota.")


# ================================================================ 2. peta
@st.cache_data(show_spinner=False)
def _pusat():
    """nama wilayah -> (x, y) titik tengah (rata-rata simpul cincin terbesar), untuk penanda peta yang bisa diklik."""
    out = {}
    for n, (xs, ys) in _bentuk().items():
        cincin, cur = [], []
        for x, y in zip(xs, ys):
            if x is None:
                if cur:
                    cincin.append(cur)
                cur = []
            else:
                cur.append((x, y))
        if cur:
            cincin.append(cur)
        r = max(cincin, key=len)
        out[n] = (sum(p[0] for p in r) / len(r), sum(p[1] for p in r) / len(r))
    out.update(TITIK)
    return out


def _fig_peta(D, ukur, y, wsel):
    """Peta batas kabupaten/kota: warna menurut nilai ukuran terpilih. Digambar sebagai poligon biasa (tanpa unduhan peta dunia)."""
    label, fn, jn = ukur
    fmt = h.p2 if jn else h.km1
    nilai = {w.n: fn(w, y) for w in D.w}
    ada = [v for v in nilai.values() if v is not None]
    lo, hi = (min(ada), max(ada)) if ada else (0, 0)

    def warna(v):
        t = 0.5 if hi == lo else (v - lo) / (hi - lo)
        return sample_colorscale(SKALA[jn], [min(max(t, 0), 1)])[0]

    def tip(n):
        v = nilai.get(n)
        w = D.wil(n)
        q = D.kond(n, D.lp)
        baik = h.p2(q["baik"]) + "%" if q["t"] else "tidak ada data"
        return (f"<b>{n}</b><br>{label}: {'tidak tersedia' if v is None else fmt(v)}<br>Jalan provinsi {y}: {h.km1(D.val(w, 1, y))} km"
                f"<br>Jalan baik: {baik}")

    fig = go.Figure()
    for n, (xs, ys) in _bentuk().items():
        v = nilai.get(n)
        pilih = n == wsel
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=ABU if v is None else warna(v), hoveron="fills",
                                 line=dict(color=PILIH if pilih else (KOTA if n.startswith("Kota") else "#FFFFFF"),
                                           width=2.6 if pilih else (1.4 if n.startswith("Kota") else 0.8)),
                                 text=tip(n), hoverinfo="text", showlegend=False))
    for n, (lon, lat) in TITIK.items():
        v = nilai.get(n)
        fig.add_trace(go.Scatter(x=[lon], y=[lat], mode="markers", showlegend=False, hoverinfo="text", text=tip(n),
                                 marker=dict(size=12, color=ABU if v is None else warna(v), line=dict(width=2 if n == wsel else 1.5, color=PILIH if n == wsel else "#FFFFFF"))))
    pusat = _pusat()
    nama = [n for n in pusat if n in nilai]
    fig.add_trace(go.Scatter(x=[pusat[n][0] for n in nama], y=[pusat[n][1] for n in nama], mode="markers", showlegend=False,
                             customdata=[[n] for n in nama], hoverinfo="text", text=[tip(n) for n in nama],
                             marker=dict(size=8, color="rgba(18,49,46,.45)", line=dict(width=1, color="#FFFFFF"))))
    if ada:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
                                 marker=dict(colorscale=SKALA[jn], cmin=lo, cmax=hi if hi > lo else lo + 1, color=[lo], showscale=True,
                                             colorbar=dict(title=dict(text="%" if jn else "km", side="right"), thickness=12, len=0.7,
                                                           outlinewidth=0, tickfont=dict(color=TEKS)))))
    fig.update_xaxes(visible=False, range=[110.85, 114.75], constrain="domain")
    fig.update_yaxes(visible=False, range=[-8.85, -6.7], scaleanchor="x", scaleratio=1.0085, constrain="domain")
    fig.update_layout(height=470, margin=dict(l=0, r=0, t=26, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                      font=dict(color=TEKS), hoverlabel=dict(font_size=12, align="left"),
                      title=dict(text=label + (f" · {y}" if jn == 0 else ""), x=0.01, y=0.985, font=dict(size=13)))
    return fig, nilai, lo, hi, fmt


def _peta(D):
    jangkar("peta")
    U = h.ukuran_peta(D)
    if "_in_peta_y" in st.session_state:                       # tahun akhir sesudah animasi (harus diset sebelum widget dibuat)
        st.session_state["in_peta_y"] = st.session_state.pop("_in_peta_y")
    st.session_state.setdefault("in_peta_y", D.ly)
    wsel = _wsel()
    with st.container(key="card-peta"):
        kepala_kartu("Peta sebaran", "visualisasi panjang jalan dan kondisi jalan provinsi per wilayah")
        c = st.columns([2, 2.4, 1.1], vertical_alignment="bottom")
        label = c[0].selectbox("Warnai menurut", [u[0] for u in U], key="in_peta_m")
        mi = [u[0] for u in U].index(label)
        kond = U[mi][2] != 0                                    # ukuran kondisi jalan: tidak menurut tahun
        y = c[1].select_slider("Tahun", options=D.yrs, key="in_peta_y", disabled=kond)
        anim = c[2].button("Putar animasi", key="in_peta_putar", disabled=kond, width="stretch")
        kiri, kanan = st.columns([1.7, 1], gap="medium")
        with kiri:
            if anim:
                ph = st.empty()
                for yy in D.yrs:
                    ph.plotly_chart(_fig_peta(D, U[mi], yy, wsel)[0], width="stretch", config=CFG, key=f"in_peta_anim_{yy}")
                    time.sleep(0.9)
                st.session_state["_in_peta_y"] = D.ly
                st.rerun()
            fig, nilai, lo, hi, fmt = _fig_peta(D, U[mi], y, wsel)
            ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points", key=f"in_peta_{mi}_{y}_{wsel}")
            st.caption("Klik titik gelap pada peta untuk melihat profil wilayah (atau pilih di panel kanan). Garis ungu = kota; garis gelap = wilayah terpilih; "
                       "abu-abu = data tidak tersedia. Kota Blitar ditampilkan sebagai titik karena belum masuk berkas batas wilayah.")
            pil = _klik(ev)
            if pil and pil in nilai and pil != wsel:
                st.session_state["in_w"] = pil
                st.rerun()
        with kanan:
            urut = sorted(((n, v) for n, v in nilai.items() if v is not None), key=lambda t: -t[1])
            if not urut:
                html('<div class="catatan">Tidak ada data untuk pilihan ini (jumlah jalan tidak tersedia pada 2016–2020 dan 2024).</div>')
            else:
                sat = "%" if U[mi][2] else " km"
                html(_daftar("Tertinggi", [(n, fmt(v) + sat) for n, v in urut[:5]]) + _daftar("Terendah", [(n, fmt(v) + sat) for n, v in urut[::-1][:5]]))
                html(f'<div class="catatan">{len(urut)} wilayah memiliki data. Skala: muda = {fmt(lo)} → tua = {fmt(hi)}.</div>')
            _pilih([h.JATIM] + [w.n for w in D.w], "Lihat profil wilayah", "in_pil_peta")
    if wsel != h.JATIM:
        _profil(D, wsel, "pt")


# ================================================================ 3. tren & bandingkan
def _tren(D):
    jangkar("tren")
    MT = h.UKURAN[:3]
    opsi = [h.JATIM] + [w.n for w in D.w]
    st.session_state.setdefault("in_tren_w", [h.JATIM])
    tambah = st.session_state.pop("_in_tren_tambah", None)        # wilayah dari klik batang perubahan (harus diset sebelum widget dibuat)
    if tambah:
        cur = list(st.session_state["in_tren_w"])
        if tambah not in cur and len(cur) < 5:
            cur.append(tambah)
        st.session_state["in_tren_w"] = cur
    with st.container(key="card-tren"):
        kepala_kartu("Tren & bandingkan", f"aktual {D.yrs[0]}–{D.ly}, forecast jalan provinsi {D.fy[0]}–{D.lf}")
        c = st.columns([1.3, 2.4, 1.2], vertical_alignment="bottom")
        ukuran = c[0].selectbox("Ukuran", [m[0] for m in MT], key="in_tren_u")
        pil = c[1].multiselect("Bandingkan wilayah (maks. 5)", opsi, max_selections=5, key="in_tren_w", format_func=_nama)
        fc = c[2].checkbox("Tampilkan forecast", value=True, key="in_tren_fc", help="Berlaku untuk indikator jalan provinsi")
        mi = dict(MT)[ukuran]
        if not pil:
            st.info("Pilih minimal satu wilayah.")
        else:
            fig = go.Figure()
            for i, n in enumerate(pil):
                w = D.wil(n)
                a = [r[mi] for r in w.y]
                col = PAL[i % len(PAL)]
                fig.add_trace(go.Scatter(x=D.yrs, y=a, mode="lines+markers", name=_nama(n), line=dict(color=col, width=2.5), connectgaps=False,
                                         hovertemplate=_nama(n) + "<br>%{x}: %{y:,.1f} km<extra></extra>"))
                if fc and mi == 1 and w.f and all(v is not None for v in w.f):
                    fig.add_trace(go.Scatter(x=[D.ly] + D.fy, y=[a[-1]] + list(w.f), mode="lines+markers", name=f"{_nama(n)} (forecast)",
                                             line=dict(color=col, width=2.5, dash="dash"), marker=dict(symbol="diamond", size=7),
                                             hovertemplate=_nama(n) + " (forecast)<br>%{x}: %{y:,.1f} km<extra></extra>"))
            terang(fig, 360)
            fig.update_layout(legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=48, b=4))
            fig.update_xaxes(dtick=1, tickangle=0, showgrid=False)
            fig.update_yaxes(title_text="km", rangemode="tozero")
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_tren_{mi}_{fc}_{'|'.join(pil)}")
            st.caption("Klik nama di legenda untuk menyembunyikan garis. Jalan kab/kota dan jumlah jalan kosong pada 2016–2020 dan 2024 (tidak tersedia di sumber)."
                       + (f" Forecast: regresi linear ({h.LATIH_DARI}–{D.ly}) dengan variabel perubahan level 2024; indikatif." if fc and mi == 1 else ""))
    o = h.perubahan_lonjakan(D)
    if o:
        a, b = h.THN_LONJAKAN
        with st.container(key="card-tren-selisih"):
            kepala_kartu(f"Perubahan jalan provinsi {a} → {b} per wilayah", "km · klik batang untuk menambahkannya ke grafik di atas")
            teks = [h.sg(v) for _, v in o]
            fig = go.Figure(go.Bar(x=[v for _, v in o], y=[n for n, _ in o], orientation="h", customdata=[[n] for n, _ in o], marker_cornerradius=4,
                                   marker_color=[KC[0] if v > 0 else KC[3] for _, v in o], text=teks, textposition="outside", cliponaxis=False,
                                   hovertemplate="%{customdata[0]}<br>%{x:+,.1f} km<extra></extra>"))
            terang(fig, max(300, 22 * len(o) + 40))
            fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan(teks, 50), t=10, b=4), bargap=0.25)
            fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=[n for n, _ in o])
            ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points", key=f"in_tren_sel_{'|'.join(pil)}")
            st.caption("Data BPS 2024 sama dengan 2023 (belum diperbarui); angka 2024 di sini dari Dinas PU Bina Marga, sehingga lonjakan terlihat di "
                       f"{a} → {b}, bukan di 2025.")
            n = _klik(ev)
            if n and n not in pil and len(pil) < 5:
                st.session_state["_in_tren_tambah"] = n
                st.rerun()


# ================================================================ 4. tren & proyeksi
def _proyeksi(D):
    jangkar("proyeksi")
    opsi = [h.JATIM] + [w.n for w in D.w]
    with st.container(key="card-proyeksi"):
        kepala_kartu("Tren historis & proyeksi", f"jalan provinsi, proyeksi {D.fy[0]}–{D.lf}")
        a, b = st.columns(2, gap="medium")
        with a:
            nm = _pilih(opsi, "Wilayah", "in_pil_proy")
        sk_lbl = b.selectbox("Skenario proyeksi", h.SKENARIO, key="in_proy_sk")
    w = D.wil(nm)
    if not w.f or any(v is None for v in w.f):
        st.info(f"Forecast untuk {nm} belum tersedia di tabel jalan_forecast.")
        return
    sk = h.SKENARIO.index(sk_lbl)
    P = h.proyeksi(D, w, sk)
    A, last, pilih, lain, gal = P["A"], P["last"], P["pilih"], P["lain"], P["gal"]
    thn = D.lf
    cols = st.columns(len(D.fy) + 1, gap="small")
    for i, yy in enumerate(D.fy):
        sel = pilih[i] - last
        with cols[i]:
            kpi(f"Proyeksi {yy}", h.km1(pilih[i]) + " km", f"selisih {'+' if sel >= 0 else ''}{h.km1(sel)} km vs {D.ly}", putih=(i == 0), jeda=0.08 * i)
    with cols[-1]:
        kpi(f"Pita galat {thn}", "± " + h.km1(gal[-1]) + " km", "Variasi tahunan historis", jeda=0.08 * len(D.fy))
    kiri, kanan = st.columns(2, gap="medium")
    xs = [D.ly] + D.fy
    with kiri:
        with st.container(key="card-proyeksi-garis"):
            kepala_kartu("Tren historis dan proyeksi", f"jalan provinsi {_e(nm)} (km)")
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=D.yrs, y=A, mode="lines+markers", name="Aktual", line=dict(color="#3E6D9C", width=2.5),
                                     hovertemplate="%{x}: %{y:,.1f} km<extra>Aktual</extra>"))
            fig.add_trace(go.Scatter(x=xs, y=[last] + [v + g for v, g in zip(pilih, gal)], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=xs, y=[last] + [v - g for v, g in zip(pilih, gal)], mode="lines", line=dict(width=0), fill="tonexty",
                                     fillcolor="rgba(124,92,214,.16)", name=f"Pita galat (±{h.km1(gal[-1])} km)", hoverinfo="skip"))
            fig.add_trace(go.Scatter(x=xs, y=[last] + pilih, mode="lines+markers", name="Proyeksi",
                                     line=dict(color="#7C5CD6", width=2.5, dash="dash"), marker=dict(symbol="diamond", size=7),
                                     hovertemplate="%{x}: %{y:,.1f} km<extra>Proyeksi</extra>"))
            fig.add_trace(go.Scatter(x=xs, y=[last] + lain, mode="lines+markers", name="Skenario lain",
                                     line=dict(color="#B5BFE6", width=2.5, dash="dot"), hovertemplate="%{x}: %{y:,.1f} km<extra>Skenario lain</extra>"))
            fig.add_vline(x=D.ly + 0.5, line_dash="dot", line_color="#9AA7B5", line_width=1.5)
            terang(fig, 360)
            fig.update_layout(legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=58, b=4))
            fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
            fig.update_yaxes(title_text="km")
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_proy_g_{nm}_{sk}")
    with kanan:
        with st.container(key="card-proyeksi-batang"):
            kepala_kartu("Jalan provinsi per tahun", "aktual dan proyeksi (km)")
            fig = go.Figure()
            fig.add_trace(go.Bar(x=D.yrs, y=A, name="Aktual", marker_color="#8FB4D9", marker_cornerradius=3, text=[h.fmt(v) for v in A],
                                 textposition="outside", textangle=0, textfont=dict(size=10), cliponaxis=False,
                                 hovertemplate="%{x}: %{y:,.1f} km<extra>Aktual</extra>"))
            fig.add_trace(go.Bar(x=D.fy, y=pilih, name="Proyeksi", marker_color="#C9BDF0", marker_cornerradius=3, text=[h.fmt(v) for v in pilih],
                                 textposition="outside", textangle=0, textfont=dict(size=10), cliponaxis=False,
                                 hovertemplate="%{x}: %{y:,.1f} km<extra>Proyeksi</extra>"))
            terang(fig, 360)
            y_atas = max(A + pilih) * 1.15 if (A or pilih) else 1
            fig.update_layout(barmode="overlay", legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=58, b=4), bargap=0.25)
            fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
            fig.update_yaxes(title_text="km", range=[0, y_atas])
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_proy_b_{nm}_{sk}")
    with st.container(key="card-proyeksi-catatan"):
        html(f'<div class="catatan" style="margin:0">Garis putus-putus = skenario terpilih ({_e(h.SKENARIO[sk])}); garis titik-titik = skenario lain '
             f'({_e(h.SKENARIO[1 - sk])}). Garis tegak titik-titik memisahkan data aktual (sampai {D.ly}) dan proyeksi ({D.fy[0]}–{thn}). '
             "Pita galat memperlihatkan seberapa jauh angka bisa bergeser bila perubahan tahunan seperti masa lalu terulang, termasuk lonjakan akibat "
             f"penetapan ruas baru, sehingga lebih lebar dari selisih antarskenario. Proyeksi memakai {sum(1 for y in D.yrs if y >= h.LATIH_DARI)} titik data "
             f"({h.LATIH_DARI}–{D.ly}); tafsirkan sebagai indikasi, bukan kepastian.</div>")


# ================================================================ 5. drill down (Jawa Timur > kab/kota > kondisi > ruas jalan)
def _drill(D):
    jangkar("drilldown")
    with st.container(key="card-drill-filter"):
        kepala_kartu("Drill down", "Jawa Timur → kabupaten/kota → kondisi jalan → ruas jalan · klik grafik untuk masuk lebih dalam")
        a, b = st.columns(2, gap="medium")
        per = b.selectbox("Periode", D.per, index=len(D.per) - 1, format_func=h.per_lbl, key="in_dd_per")
        with a:
            nm = _pilih([h.JATIM] + [w.n for w, _ in D.wilayah_kondisi(per)], "Wilayah", "in_pil_dd")
    if st.session_state.get("in_dd_for") != nm:                    # ganti wilayah: kembali ke tingkat kabupaten/kota
        st.session_state["in_dd_for"], st.session_state["in_dd_kd"] = nm, -1
    tot = nm == h.JATIM
    kd = -1 if tot else st.session_state.get("in_dd_kd", -1)
    lv = 1 if tot else (2 if kd < 0 else 3)
    q = D.kond(nm, per)

    # ---- jejak (breadcrumb): klik tautan untuk kembali
    jejak = [h.JATIM] + ([nm] if lv >= 2 else []) + ([h.KONDISI[kd]] if lv == 3 else [])
    with st.container(key="card-drill-jejak"):
        lebar = [max(len(lab) + 4, 11) for lab in jejak]
        cols = st.columns(lebar + [max(18, 48 - sum(lebar))], vertical_alignment="center")
        for i, lab in enumerate(jejak):
            with cols[i]:
                if i == len(jejak) - 1:
                    html(f'<div class="in-crumb-cur">{_e(lab)}</div>')
                elif st.button(lab + " ›", key=f"in_dd_cr{i}", type="tertiary"):
                    if i == 0:
                        st.session_state["in_w"] = h.JATIM
                    st.session_state["in_dd_kd"] = -1
                    st.rerun()
        cols[-1].caption(f"Level {lv} dari 3 · klik grafik untuk menelusuri lebih dalam, klik tautan di kiri untuk kembali")

    if not tot and not q["t"]:
        st.info("Wilayah ini tidak punya data kondisi jalan provinsi pada periode ini (tidak punya jalan provinsi, atau datanya belum tersedia).")
        return

    if lv == 1:
        R = sorted(D.wilayah_kondisi(per), key=lambda t: -t[1]["rusak"])
        a, b, c, e = st.columns(4, gap="small")
        with a:
            kpi("Jalan provinsi", h.km1(q["t"]) + " km", h.per_lbl(per), putih=True)
        with b:
            kpi("Jalan mantap", h.p2(D.mantap(q)) + "%", "Kondisi baik + sedang", jeda=0.08)
        with c:
            kpi("Jalan rusak", h.p2(q["prusak"]) + "%", f"{h.km1(q['rusak'])} km · ringan + berat", jeda=0.16)
        with e:
            kpi("Wilayah terdata", str(len(R)), "memiliki data kondisi", jeda=0.24)
        with st.container(key="card-drill-1"):
            kepala_kartu("Level 1 – Kondisi jalan provinsi per kabupaten/kota", "km · klik batang untuk membuka wilayah")
            fig = go.Figure()
            for i, k in enumerate(h.KONDISI):
                fig.add_trace(go.Bar(y=[w.n for w, _ in R], x=[round(qq["v"][i], 1) for _, qq in R], name=k, orientation="h", marker_color=KC[i],
                                     customdata=[[w.n] for w, _ in R], hovertemplate="%{customdata[0]}<br>" + k + ": %{x:,.1f} km<extra></extra>"))
            terang(fig, max(360, 24 * len(R) + 70))
            fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.02, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=54, b=4), bargap=0.25)
            fig.update_yaxes(showgrid=False, autorange="reversed")
            ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points", key=f"in_dd_c1_{per}")
            n = _klik(ev)
            if n:
                st.session_state["in_w"], st.session_state["in_dd_kd"] = n, -1
                st.rerun()
    elif lv == 2:
        a, b, c, e = st.columns(4, gap="small")
        with a:
            kpi("Jalan provinsi", h.km1(q["t"]) + " km", f"{_e(nm)} · {h.per_lbl(per)}", putih=True)
        with b:
            kpi("Kondisi baik", h.p2(q["baik"]) + "%", h.km1(q["v"][0]) + " km", jeda=0.08)
        with c:
            kpi("Jalan rusak", h.p2(q["prusak"]) + "%", h.km1(q["rusak"]) + " km", jeda=0.16)
        with e:
            kpi("Ruas jalan", str(len(D.rows(nm, per))), "terdata di wilayah ini", jeda=0.24)
        kiri, kanan = st.columns(2, gap="medium")
        with kiri:
            with st.container(key="card-drill-2a"):
                kepala_kartu("Level 2 – Komposisi kondisi", "km · klik batang untuk melihat ruasnya")
                teks = [f"{h.km1(v)} km ({h.p2(v / q['t'] * 100)}%)" for v in q["v"]]
                fig = go.Figure(go.Bar(y=h.KONDISI, x=[round(v, 1) for v in q["v"]], orientation="h", marker_color=KC, marker_cornerradius=4,
                                       customdata=[[i] for i in range(4)], text=teks, textposition="outside", cliponaxis=False,
                                       hovertemplate="%{y}: %{x:,.1f} km<extra></extra>"))
                terang(fig, 300)
                fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan(teks), t=10, b=4), bargap=0.3)
                fig.update_yaxes(showgrid=False, autorange="reversed")
                ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points", key=f"in_dd_c2_{nm}_{per}")
                tb = st.columns(4, gap="small")
                pilih_k = _klik(ev)
                for i, k in enumerate(h.KONDISI):
                    if tb[i].button(k, key=f"in_dd_k{i}", width="stretch"):
                        pilih_k = i
                st.caption("Klik batang atau tombol di bawah grafik untuk melihat ruas jalan pada kondisi itu.")
                if pilih_k is not None:
                    st.session_state["in_dd_kd"] = int(pilih_k)
                    st.rerun()
        with kanan:
            with st.container(key="card-drill-2b"):
                kepala_kartu("Kondisi per periode", "% dari jalan provinsi wilayah ini")
                st.plotly_chart(_batang_kondisi_periode(D, nm, 300), width="stretch", config=CFG, key=f"in_dd_c2b_{nm}")
    else:
        ruas = sorted(((r[0], r[kd + 1]) for r in D.rows(nm, per) if r[kd + 1] > 0), key=lambda t: -t[1])
        ruas_terpanjang = (ruas[0][0][:33] + "…" if len(ruas[0][0]) > 34 else ruas[0][0]) if ruas else ""
        a, b, c = st.columns(3, gap="small")
        with a:
            kpi(f"Kondisi {h.KONDISI[kd]}", h.km1(q["v"][kd]) + " km", f"{h.p2(q['v'][kd] / q['t'] * 100)}% dari jalan provinsi {_e(nm)}", putih=True)
        with b:
            kpi("Ruas terdampak", str(len(ruas)), f"ruas berkondisi {h.KONDISI[kd].lower()}", jeda=0.08)
        with c:
            kpi("Ruas terpanjang", h.km1(ruas[0][1]) + " km" if ruas else "–", _e(ruas_terpanjang), jeda=0.16)
        with st.container(key="card-drill-3"):
            kepala_kartu(f"Level 3 – Ruas jalan berkondisi {h.KONDISI[kd].lower()} di {_e(nm)}", "km · 15 ruas terpanjang")
            if not ruas:
                st.info("Tidak ada ruas pada kondisi ini.")
            else:
                top = ruas[:15]
                teks = [h.p2(v) for _, v in top]
                fig = go.Figure(go.Bar(y=[r for r, _ in top], x=[round(v, 2) for _, v in top], orientation="h", marker_color=KC[kd], marker_cornerradius=4,
                                       text=teks, textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>%{x:,.2f} km<extra></extra>"))
                terang(fig, max(260, 26 * len(top) + 40))
                fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan(teks), t=10, b=4), bargap=0.25)
                fig.update_yaxes(showgrid=False, autorange="reversed", automargin=True)
                st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_dd_c3_{nm}_{per}_{kd}")
                st.dataframe(pd.DataFrame(ruas, columns=["Ruas jalan", "Panjang (km)"]).style.format({"Panjang (km)": h.p2}),
                             hide_index=True, width="stretch", height=min(420, 36 * (len(ruas) + 1)))
            st.caption("Level paling dalam yang tersedia di data adalah ruas jalan.")


# ================================================================ 6. what-if perbaikan jalan
def _whatif(D):
    jangkar("whatif")
    R = D.wilayah_kondisi(D.lp)
    with st.container(key="card-whatif"):
        kepala_kartu("What-if: perbaikan jalan provinsi", f"asumsi: jalan rusak yang diperbaiki berubah menjadi baik · kondisi {h.per_lbl(D.lp)}")
        c = st.columns([1.6, 1.3, 1.3, 1.5], gap="medium", vertical_alignment="bottom")
        with c[0]:
            nm = _pilih([h.JATIM] + [w.n for w, _ in R], "Wilayah", "in_pil_wi", paksa=True)
        pr = c[1].slider("Perbaikan rusak ringan (%)", 0, 100, 50, 5, key="in_wi_pr")
        pb = c[2].slider("Perbaikan rusak berat (%)", 0, 100, 50, 5, key="in_wi_pb")
        biaya = c[3].number_input("Biaya per km (juta Rp)", min_value=0.0, value=0.0, step=100.0, key="in_wi_biaya",
                                  help="Isi perkiraan biaya per km dari Dinas PU Bina Marga untuk menghitung estimasi total biaya")
        st.caption("Hasil berubah langsung saat slider digeser. Skenario bersifat linear (bukan prediksi). Isi biaya per km agar estimasi anggaran tampil.")
    q = D.kond(nm, D.lp)
    s = h.skenario_perbaikan(q, pr / 100, pb / 100)
    a, b, c, e = st.columns(4, gap="small")
    with a:
        kpi("Kondisi baik saat ini", h.p2(q["baik"]) + "%", f"{_e(nm)} · {h.per_lbl(D.lp)}", putih=True)
    with b:
        kpi("Setelah skenario", h.p2(s["ps"][0] / q["t"] * 100) + "%", "+" + h.p2(s["diperbaiki"] / q["t"] * 100) + " poin", jeda=0.08)
    with c:
        kpi("Jalan diperbaiki", h.km1(s["diperbaiki"]) + " km", f"dari {h.km1(q['rusak'])} km jalan rusak", jeda=0.16)
    with e:
        kpi("Estimasi biaya", h.fmt(s["diperbaiki"] * biaya) + " juta" if biaya > 0 else "–",
            "Rp, sesuai biaya per km" if biaya > 0 else "Isi biaya per km di atas", jeda=0.24)
    with st.container(key="card-whatif-kini"):
        kepala_kartu("Kondisi jalan provinsi: kini vs skenario", "km")
        fig = go.Figure()
        for i, k in enumerate(h.KONDISI):
            fig.add_trace(go.Bar(x=["Kini", "Skenario"], y=[round(q["v"][i], 1), round(s["ps"][i], 1)], name=k, marker_color=KC[i],
                                 hovertemplate=k + "<br>%{x}: %{y:,.1f} km<extra></extra>"))
        terang(fig, 320)
        fig.update_layout(barmode="stack", legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=50, b=4), bargap=0.45)
        fig.update_yaxes(title_text="km")
        st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_wi_c1_{nm}_{pr}_{pb}")
    with st.container(key="card-whatif-prioritas"):
        n_max = len(R)
        kepala_kartu("Skenario prioritas", "perbaikan di wilayah dengan jalan rusak (ringan + berat) terpanjang")
        n = st.slider("Jumlah wilayah prioritas", 1, n_max, min(5, n_max), 1, key="in_wi_n")
        Pq = h.prioritas(D, n, pr / 100, pb / 100)
        J = Pq["J"]
        a, b, c, e = st.columns(4, gap="small")
        with a:
            kpi("Kondisi baik Jatim kini", h.p2(J["baik"]) + "%", h.per_lbl(D.lp))
        with b:
            kpi("Setelah skenario", h.p2(Pq["baik_baru"]) + "%", "+" + h.p2(Pq["tot"] / J["t"] * 100) + " poin", jeda=0.08)
        with c:
            kpi("Jalan diperbaiki", h.km1(Pq["tot"]) + " km", f"pada {n} wilayah prioritas", jeda=0.16)
        with e:
            kpi("Cakupan jalan rusak", h.p2(Pq["cakupan"]) + "%", "dari total jalan rusak Jatim", jeda=0.24)
        top = Pq["top"]
        x_kini = [round(qq["rusak"], 1) for _, qq in top]
        x_sesudah = [round(qq["rusak"] - Pq["rep"](qq), 1) for _, qq in top]
        t_kini = [h.km1(v) for v in x_kini]
        t_sesudah = [h.km1(v) for v in x_sesudah]
        fig = go.Figure()
        fig.add_trace(go.Bar(y=[w.n for w, _ in top], x=x_kini, name="Jalan rusak kini (km)", orientation="h", marker_color=KC[3],
                             marker_cornerradius=3, text=t_kini, textposition="outside", textangle=0, textfont=dict(size=10),
                             cliponaxis=False, hovertemplate="%{y}<br>kini: %{x:,.1f} km<extra></extra>"))
        fig.add_trace(go.Bar(y=[w.n for w, _ in top], x=x_sesudah, name="Setelah skenario (km)", orientation="h", marker_color=KC[0],
                             marker_cornerradius=3, text=t_sesudah, textposition="outside", textangle=0, textfont=dict(size=10),
                             cliponaxis=False, hovertemplate="%{y}<br>setelah skenario: %{x:,.1f} km<extra></extra>"))
        terang(fig, max(320, 44 * n + 96))
        fig.update_layout(barmode="group", legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0),
                          margin=dict(l=4, r=margin_kanan(t_kini + t_sesudah, 44), t=52, b=4), bargap=0.28, bargroupgap=0.12)
        fig.update_yaxes(showgrid=False, autorange="reversed")
        fig.update_xaxes(title_text="km", rangemode="tozero")
        st.plotly_chart(fig, width="stretch", config=CFG, key=f"in_wi_c2_{n}_{pr}_{pb}")
        st.caption("Wilayah diurutkan dari jalan rusak (ringan + berat) terpanjang. Memakai persentase perbaikan di atas. Skenario linear sederhana, bukan prediksi.")


# ================================================================ 7. insight
def _fig_insight(i, D, I):
    """Grafik pendamping temuan nomor i (0-3); temuan 5 dan 6 hanya teks."""
    if i == 0:
        fig = _donat(["Kabupaten/kota", "Negara", "Provinsi"], [I.P[2], I.P[0], I.P[1]], [AKSEN, "#9FB3C8", "#F59E4B"], tinggi=240, margin_top=14)
    elif i == 1:
        fig = go.Figure(go.Scatter(x=D.yrs, y=I.tJ, mode="lines+markers", line=dict(color=PAL[0], width=2.5), hovertemplate="%{x}: %{y:,.1f} km<extra></extra>"))
        terang(fig, 240)
        fig.update_layout(showlegend=False)
        fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
        fig.update_yaxes(title_text="km", rangemode="tozero")
    elif i == 2:
        fig = _batang_kondisi_periode(D, h.JATIM, 280)
    else:
        top = I.by_km[:8]
        fig = go.Figure(go.Bar(y=[w.n for w, _ in top], x=[round(q["rusak"], 1) for _, q in top], orientation="h", marker_cornerradius=4,
                               marker_color=[KC[3] if k < 5 else "#B8C7D6" for k in range(len(top))], hovertemplate="%{y}<br>%{x:,.1f} km<extra></extra>"))
        terang(fig, 280)
        fig.update_layout(showlegend=False, bargap=0.25)
        fig.update_yaxes(showgrid=False, autorange="reversed")
    return fig


def _insight(D):
    jangkar("insight")
    I = h.ins(D)
    T = h.temuan(D, I)
    with st.container(key="card-insight-kepala"):
        kepala_kartu("Insight utama – ringkasan temuan", "dihitung otomatis dari data")
        html(f'<div class="catatan" style="margin:0">Dihitung otomatis dari {len(D.w)} kabupaten/kota (jalan {D.yrs[0]}–{D.ly}; kondisi jalan provinsi '
             f"{h.per_lbl(D.per[0])} – {h.per_lbl(D.lp)}). Ini <b>gambaran pola</b>, bukan penjelasan sebab-akibat.</div>")
    for baris in range(0, len(T), 2):
        cols = st.columns(2, gap="medium")
        for j in range(2):
            i = baris + j
            if i >= len(T):
                break
            with cols[j]:
                with st.container(key=f"card-insight-{i + 1}"):
                    kepala_kartu(f"{i + 1}. {_e(T[i]['judul'])}")
                    html(f"<div style='line-height:1.65'>{T[i]['teks']}</div>")
                    if i < 4:
                        st.plotly_chart(_fig_insight(i, D, I), width="stretch", config=CFG, key=f"in_ins_{i}")
                    if T[i]["catatan"]:
                        st.caption(T[i]["catatan"])
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(key="card-insight-rekom"):
            kepala_kartu("Rekomendasi untuk Dinas PU Bina Marga Provinsi Jawa Timur", "dihitung otomatis dari data")
            html(_ol(h.rekomendasi(D, I)))
            st.caption("Saran ini disusun dari pola data, bukan analisis sebab-akibat; penetapan prioritas perlu data biaya, lalu lintas, dan survei lapangan.")
    with b:
        with st.container(key="card-insight-batas"):
            kepala_kartu("Batasan yang perlu disebut", "")
            html(_ul(h.batasan(D, I)))


# ================================================================ 8. data & metodologi
def _hex_hsl(hue, sat, lig):
    r, g, b = colorsys.hls_to_rgb(hue / 360, lig, sat)
    return "#{:02X}{:02X}{:02X}".format(round(r * 255), round(g * 255), round(b * 255))


def _warna_sel(v, mn, mx, jenis):
    n = (v - mn) / ((mx - mn) or 1)
    if jenis == 0:
        return _hex_hsl(168, 0.45, (94 - n * 38) / 100)
    return _hex_hsl((n if jenis == 1 else 1 - n) * 120, 0.38, 0.86)


def _gaya(df, semua, kol):
    """Tabel berwarna per kolom (muda-tua menurut nilai antarwilayah), nilai berformat Indonesia."""
    def warnai(s):
        mn, mx = semua[s.name].iloc[1:].min(), semua[s.name].iloc[1:].max()
        jenis = next(c[2] for c in kol if c[0] == s.name)
        return ["" if (i == 0 or pd.isna(v)) else f"background-color: {_warna_sel(v, mn, mx, jenis)}" for i, v in enumerate(s)]
    fm = {c[0]: (h.p2 if c[2] else h.km1) for c in kol}
    return df.style.apply(warnai, subset=[c[0] for c in kol]).format(fm, na_rep="–")


def _data(D):
    jangkar("data")
    wsel = _wsel()
    kol = h.kolom_tabel(D)
    semua = h.tabel(D)
    with st.container(key="card-data"):
        kepala_kartu("Tabel wilayah", f"{D.ly} · klik judul kolom untuk mengurutkan, klik baris untuk memilih wilayah")
        c = st.columns([2, 2], vertical_alignment="bottom")
        q = c[0].text_input("Cari wilayah", placeholder="ketik nama kab/kota", key="in_cari")
        jenis = c[1].radio("Jenis wilayah", JENIS, horizontal=True, key="in_tjenis")
        nama = semua["Wilayah"]
        ok = nama.eq("Provinsi Jatim") | (nama.str.lower().str.contains(q.strip().lower(), regex=False)
                                          & (True if jenis == "Semua" else nama.str.startswith("Kota") == (jenis == "Kota")))
        df = semua[ok].reset_index(drop=True)
        ev = st.dataframe(_gaya(df, semua, kol), hide_index=True, width="stretch", on_select="rerun", selection_mode="single-row",
                          key=f"in_tabel_{wsel}_{q}_{jenis}")
        st.caption(f"{int((df['Wilayah'] != 'Provinsi Jatim').sum())} wilayah ditampilkan. Kondisi jalan (%) hanya untuk jalan provinsi; "
                   "\"–\" = tidak punya jalan provinsi atau data belum tersedia. Klik baris untuk memilih wilayah (dipakai di profil, proyeksi, drill down, dan what-if).")
        try:
            baris = ev.selection.rows
        except AttributeError:
            baris = (ev or {}).get("selection", {}).get("rows", [])
        if baris:
            n = df.loc[baris[0], "Wilayah"]
            n = h.JATIM if n == "Provinsi Jatim" else n
            if n != wsel:
                st.session_state["in_w"] = n
                st.rerun()
        if wsel != h.JATIM:
            html(f'<div class="catatan">Wilayah terpilih: <b>{_e(wsel)}</b> · {_ke_drill(wsel)}</div>')
        st.download_button("Unduh tabel (CSV)", df.round(2).to_csv(index=False).encode("utf-8"), "tabel_wilayah_jalan.csv", "text/csv", key="in_unduh")
    with st.container(key="card-metodologi"):
        kepala_kartu("Metodologi & sumber", "")
        n_latih = sum(1 for y in D.yrs if y >= h.LATIH_DARI)
        html(_ul([
            "<b>Sumber:</b> BPS Provinsi Jawa Timur (panjang jalan menurut kabupaten/kota dan tingkat kewenangan, "
            f"{D.yrs[0]}–{D.ly}) dan Open Data Jawa Timur – Dinas PU Bina Marga (kondisi jalan provinsi per ruas, 2024 dan 2025). "
            "Data dibaca dari tabel <code>jalan_panjang</code>, <code>jalan_kondisi_provinsi</code>, dan <code>jalan_forecast</code> di database.",
            f"<b>Cakupan:</b> {len(D.w)} kabupaten/kota + total Provinsi Jawa Timur. Jalan negara, provinsi, dan kab/kota (km); kondisi baik, sedang, "
            "rusak ringan, rusak berat hanya untuk jalan provinsi.",
            "<b>Pembersihan (oleh tim dashboard):</b> \"–\" dibaca 0 km; \"...\" dibaca 0 km bila jumlah jalan pada baris itu tersedia (terverifikasi: "
            "negara + provinsi + kab/kota = jumlah, selisih ≤ 1 km), selain itu dibiarkan kosong. Pemisah ribuan dibuang; angka revisi (r) Lamongan dan "
            "Kota Batu 2021 dipakai dan jumlah jalannya dihitung ulang.",
            "<b>Koreksi 2024:</b> jalan provinsi BPS 2024 sama persis dengan 2023 (kemungkinan belum diperbarui), sedangkan Dinas PU Bina Marga mencatat "
            "1.671,5 km. Angka 2024 diganti data Dinas; angka 2025 keduanya cocok (1.667 km).",
            f"<b>Forecast:</b> regresi linear per wilayah pada jalan provinsi {h.LATIH_DARI}–{D.ly} dengan variabel perubahan level 2024, untuk "
            f"{D.fy[0]}–{D.lf}. Dengan hanya {n_latih} titik data, hasilnya indikatif. Skenario \"tetap di level terakhir\" pada bagian Proyeksi hanyalah pembanding.",
            "<b>Keterbatasan:</b> jumlah jalan 2024 tidak tersedia; jalan kab/kota dan jumlah jalan 2016–2020 kosong; total Jatim 2021–2022 tidak cocok "
            "dengan jumlah kab/kota; data kondisi Q1–Q4 2024 identik (dianggap satu titik); kondisi jalan negara dan kab/kota tidak ada.",
            "<b>Menambah data:</b> panjang jalan bisa ditambah lewat menu Unggah Data (ETL, khusus admin). Data kondisi jalan dan forecast dimuat dari berkas CSV "
            "lewat <code>python database/muat_data.py</code>.",
        ]))


def render():
    tema_topik(K)
    _gaya_khusus()
    nav_topik(MENU)
    try:
        pj, kd, fc = d.muat_jalan()
    except Exception:
        st.error("Database tidak bisa dibaca. Pastikan MySQL menyala, lalu jalankan `python database/muat_data.py` bila tabel jalan_* belum ada.")
        st.stop()
    if pj.empty:
        st.error("Tabel jalan_panjang masih kosong. Jalankan `python database/muat_data.py` atau unggah data lewat menu ETL.")
        st.stop()
    try:
        D = h.siapkan(pj, kd, fc)
    except ValueError as e:
        st.error(f"Data Infrastruktur belum bisa dipakai: {e}")
        st.stop()
    sampul_topik(K, [(str(len(D.w)), "Kabupaten/Kota"), (f"{D.yrs[0]}–{D.ly}", "Rentang data"), (f"{D.fy[0]}–{D.lf}", "Tahun forecast")])
    _ringkasan(D)
    _peta(D)
    _tren(D)
    _proyeksi(D)
    _drill(D)
    _whatif(D)
    _insight(D)
    _data(D)
