"""Dashboard Kependudukan. Data dari tabel pdd_penduduk; rumus di hitung.py.
Isi mengikuti dashboard-jatim Topik 1: KPI, peringkat, peta, tren & forecast, drill-down, what-if, insight, tabel, metodologi."""
import html as _h

import plotly.graph_objects as go
import streamlit as st

from core.config import KARTU_BY_ID
from core.drill import render_drill
from core.engine import Spek, siapkan
from core.grafik import TEKS, margin_kanan, terang
from core.peta import ABU, TITIK, _bentuk, _warna_nilai
from core.theme import AKSEN
from core.topik_ui import jangkar, nav_topik, sampul_topik, tema_topik
from core.ui import html, kepala_kartu, kpi
from core.whatif_umum import render_whatif
from topik.kependudukan import data as d
from topik.kependudukan import hitung as h

K = KARTU_BY_ID["kependudukan"]
MENU = [("Ringkasan", "ringkasan"), ("Peta", "peta"), ("Tren & proyeksi", "tren"), ("Drill down", "drilldown"),
        ("What-if", "whatif"), ("Insight", "insight"), ("Data", "data")]
PAL = ["#0F9D8A", "#FB923C", "#7C5CD6", "#3E6D9C", "#C1432D"]
KOTA, PILIH, EMAS, MERAH = "#7C5CD6", "#12312E", "#F59E0B", "#C1432D"
UKURAN = ["Jumlah penduduk (ribu jiwa)", "Laju pertumbuhan (% per tahun)"]
CFG = {"displayModeBar": False}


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


def _pilih(D, label, kunci):
    """Pilihan wilayah yang dipakai bersama semua bagian (st.session_state['kp_w']). Kunci widget memuat wilayah aktif
    supaya pilihan baru dari grafik langsung terbaca."""
    opsi = [h.JATIM] + [w.n for w in D.w]
    cur = st.session_state.get("kp_w", h.JATIM)
    if cur not in opsi:
        cur = h.JATIM
    p = st.selectbox(label, opsi, index=opsi.index(cur), key=f"{kunci}_{cur}", format_func=_nama)
    if p != cur:
        st.session_state["kp_w"] = p
        st.rerun()
    return p


def _garis(D, wil_list, indeks=False, forecast=True, tinggi=330, judul_y=None):
    fig = go.Figure()
    for i, w in enumerate(wil_list):
        b = 100 / D.val(w, h.SP) if indeks else 1
        a = [x * b for x in w.y]
        c = PAL[i % len(PAL)]
        fig.add_trace(go.Scatter(x=D.yrs, y=a, mode="lines+markers", name=_nama(w.n), line=dict(color=c, width=2.5),
                                 hovertemplate=_nama(w.n) + "<br>%{x}: %{y:,.1f}<extra></extra>"))
        if forecast:
            fig.add_trace(go.Scatter(x=[D.ly] + h.FY, y=[a[-1]] + [x * b for x in w.f], mode="lines+markers",
                                     name=f"{_nama(w.n)} (forecast)", line=dict(color=c, width=2.5, dash="dash"),
                                     hovertemplate=_nama(w.n) + " (forecast)<br>%{x}: %{y:,.1f}<extra></extra>"))
    terang(fig, tinggi)
    fig.update_layout(legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0), margin=dict(l=4, r=4, t=52, b=4))
    fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
    if judul_y:
        fig.update_yaxes(title_text=judul_y)
    return fig


def _laju_garis(D, w, tinggi=300):
    """Laju pertumbuhan per tahun sebagai line chart. Titik kuning = 2020 (patahan SP2020), titik merah = laju negatif."""
    ys = D.yrs[1:]
    g = [D.laju(w, y) for y in ys]
    warna = [EMAS if y == h.SP else (AKSEN if v >= 0 else MERAH) for y, v in zip(ys, g)]
    fig = go.Figure(go.Scatter(x=ys, y=g, mode="lines+markers+text", line=dict(color=AKSEN, width=2.5),
                               marker=dict(size=[12 if y == h.SP else 8 for y in ys], color=warna, line=dict(color="#FFFFFF", width=1.5)),
                               text=[h.pc(v) for v in g], textposition="top center", cliponaxis=False,
                               hovertemplate="%{x}: %{y:,.2f}%<extra></extra>"))
    terang(fig, tinggi)
    fig.update_layout(showlegend=False, margin=dict(l=4, r=4, t=26, b=4))
    fig.update_xaxes(dtick=2, tickangle=0, showgrid=False)
    fig.update_yaxes(title_text="% per tahun")
    return fig


def _daftar(judul, urut):
    baris = "".join(f'<tr><td>{i}</td><td>{_e(n)}</td><td class="angka">{v}</td></tr>' for i, (n, v) in enumerate(urut, start=1))
    return (f'<div class="tbl-wrap pendek" style="margin-bottom:12px"><table class="tbl"><thead><tr><th colspan="3">{judul} 5</th></tr></thead>'
            f"<tbody>{baris}</tbody></table></div>")


def _ul(items):
    return "<ul style='margin:6px 0 0 18px;line-height:1.7'>" + "".join(f"<li>{x}</li>" for x in items) + "</ul>"


# ================================================================ 1. ringkasan
def _profil(D, w):
    ly = D.ly
    with st.container(key="card-profil"):
        kepala_kartu(f"Profil: {_e(w.n)}", "klik batang peringkat atau pilih wilayah di bawah")
        a, b, c, e = st.columns(4, gap="small")
        with a:
            kpi(f"Penduduk {ly}", h.rb(D.val(w, ly)) + " ribu", f"forecast {D.lf}: {h.rb(w.f[-1])} ribu", putih=True)
        with b:
            kpi(f"Laju {ly}", h.pc(D.laju(w, ly)) + "%", f"rata-rata {h.SP}–{ly}: {h.pc(D.cagr(w))}%", jeda=0.08)
        with c:
            kpi("Tambahan per tahun", h.tr(w.s) + " ribu", f"tren linear {h.SP}–{ly - 1}", jeda=0.16)
        with e:
            kpi("R² model", h.pc(w.r), "tren hampir datar, forecast kurang andal" if w.r < .5 else "kecocokan garis tren", jeda=0.24)
        k1, k2 = st.columns(2, gap="medium")
        k1.plotly_chart(_garis(D, [w], tinggi=260), width="stretch", config=CFG, key=f"kp_prof1_{w.n}")
        k2.plotly_chart(_laju_garis(D, w, 260), width="stretch", config=CFG, key=f"kp_prof2_{w.n}")
        st.caption("Laju per tahun; titik kuning = 2020 (patahan basis SP2020).")


def _ringkasan(D):
    ly = D.ly
    jangkar("ringkasan")
    with st.container(key="card-filter"):
        c = st.columns([1, 2.2, 2])
        y = c[0].selectbox("Tahun", D.yrs[::-1], key="kp_thn")
        ukuran = c[1].radio("Ukuran", UKURAN, horizontal=True, key="kp_ukuran")
        tipe = c[2].radio("Jenis wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key="kp_tipe")
    m = UKURAN.index(ukuran)
    fn = (lambda w: D.val(w, y)) if m == 0 else (lambda w: D.laju(w, y))
    F = [w for w in D.w if (tipe == "Semua" or w.jenis == tipe) and fn(w) is not None]
    K_ = h.kpi_ringkasan(D, y)
    cat = f"Filter aktif: {y} · {ukuran} · {len(F)} wilayah"
    if m == 1 and y == h.SP:
        cat += " · catatan: laju 2020 memuat patahan basis data SP2020"
    if y == ly:
        cat += f" · {ly} = angka proyeksi BPS"
    st.caption(cat)
    dp = K_["dp"]
    sub_pv = "Tahun dasar" if dp is None else ("▲ " if dp >= 0 else "▼ ") + h.rb(abs(dp)) + f" ribu jiwa vs {y - 1}"
    st.write("")
    a, b, c, e = st.columns(4, gap="small")
    with a:
        kpi(f"Penduduk Jawa Timur {y}", h.jt(K_["pv"]) + " jiwa", sub_pv, putih=True)
    with b:
        kpi("Laju pertumbuhan Jatim", "–" if dp is None else h.pc(K_["laju"]) + "%", "tahun dasar" if dp is None else f"per tahun, {y}"
            + (" (patahan SP2020)" if y == h.SP else ""), jeda=0.08)
    with c:
        kpi("Penduduk terbanyak", _e(K_["terbanyak"].n), h.rb(D.val(K_["terbanyak"], y)) + " ribu jiwa", jeda=0.16)
    with e:
        kpi("Penduduk tersedikit", _e(K_["tersedikit"].n), h.rb(D.val(K_["tersedikit"], y)) + " ribu jiwa", jeda=0.24)
    a, b, c, e = st.columns(4, gap="small")
    gh, gl = K_["g_hi"], K_["g_lo"]
    with a:
        kpi(f"Pertumbuhan tertinggi {y}", "–" if gh is None else _e(gh.n), "tahun dasar" if gh is None else h.pc(D.laju(gh, y)) + "% per tahun")
    with b:
        kpi(f"Pertumbuhan terendah {y}", "–" if gl is None else _e(gl.n), "tahun dasar" if gl is None else h.pc(D.laju(gl, y)) + "% per tahun", jeda=0.08)
    with c:
        kpi(f"Forecast Jawa Timur {D.lf}", h.jt(K_["f_akhir"]) + " jiwa", f"selisih {h.tr(K_['f_selisih'])} ribu jiwa vs {ly}", jeda=0.16)
    with e:
        kpi("Tambahan rata-rata per tahun", h.tr(K_["slope"]) + " ribu", f"tren linear {h.SP}–{ly - 1}, R² {h.pc(K_['r2'])}", jeda=0.24)
    st.write("")
    wsel = st.session_state.get("kp_w", h.JATIM)
    kiri, kanan = st.columns([1.15, 1], gap="medium")
    with kiri:
        with st.container(key="card-peringkat"):
            kepala_kartu(f"Peringkat {ukuran.split(' (')[0].lower()}", f"{y} · teal = kabupaten, ungu = kota")
            if not F:
                st.warning("Tidak ada data untuk filter ini.")
            else:
                o = sorted(F, key=fn)
                fig = go.Figure(go.Bar(
                    x=[fn(w) for w in o], y=[w.n for w in o], orientation="h", customdata=[[w.n] for w in o], marker_cornerradius=4,
                    marker_color=[PILIH if w.n == wsel else (KOTA if w.kota else AKSEN) for w in o],
                    text=[h.rb(fn(w)) if m == 0 else h.pc(fn(w)) for w in o], textposition="outside", cliponaxis=False,
                    hovertemplate="%{customdata[0]}<br>%{x:,.2f}<extra></extra>"))
                terang(fig, max(360, 24 * len(o) + 40))
                fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan([h.rb(fn(w)) if m == 0 else h.pc(fn(w)) for w in o]), t=10, b=4), bargap=0.25)
                fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=[w.n for w in o])
                ev = st.plotly_chart(fig, width="stretch", config=CFG, on_select="rerun", selection_mode="points",
                                     key=f"kp_rank_{y}_{m}_{tipe}_{wsel}")
                st.caption("Klik batang untuk membuka profil wilayah di bawah.")
                pil = _klik(ev)
                if pil and pil in {w.n for w in o} and pil != wsel:
                    st.session_state["kp_w"] = pil
                    st.rerun()
    with kanan:
        with st.container(key="card-total"):
            kepala_kartu("Penduduk Jawa Timur", f"data BPS {D.yrs[0]}–{ly} dan forecast {h.FY[0]}–{D.lf} (ribu jiwa)")
            st.plotly_chart(_garis(D, [D.p], forecast=True, tinggi=300), width="stretch", config=CFG, key="kp_total")
            st.caption(f"Forecast: regresi linear pada data {h.SP}–{ly - 1} (basis SP2020); indikatif. Data 2018–2019 memakai basis proyeksi "
                       "sebelum SP2020 sehingga ada patahan pada 2020.")
    if wsel != h.JATIM:
        st.write("")
        _profil(D, D.wil(wsel))
    else:
        st.caption("Klik salah satu batang peringkat untuk menampilkan profil kabupaten/kota.")


# ================================================================ 2. peta
def _peta(D):
    jangkar("peta")
    with st.container(key="card-peta"):
        kepala_kartu("Peta sebaran", "jumlah penduduk atau laju pertumbuhan per kabupaten/kota")
        c = st.columns([1.6, 1.4])
        ukuran = c[0].radio("Warnai menurut", UKURAN, horizontal=True, key="kp_peta_m")
        y = c[1].select_slider("Tahun", options=D.yrs, value=D.ly, key="kp_peta_y")
        m = UKURAN.index(ukuran)
        fn = (lambda w: D.val(w, y)) if m == 0 else (lambda w: D.laju(w, y))
        nilai = {w.n: fn(w) for w in D.w}
        ada = [v for v in nilai.values() if v is not None]
        lo, hi = (min(ada), max(ada)) if ada else (0, 0)
        satuan = "ribu jiwa" if m == 0 else "% per tahun"
        fmt = (lambda v: h.rb(v)) if m == 0 else (lambda v: h.pc(v))
        bentuk = _bentuk()
        kiri, kanan = st.columns([1.7, 1], gap="medium")
        with kiri:
            fig = go.Figure()
            for n, (xs, ys) in bentuk.items():
                w = D.wil(n) if n in nilai else None
                v = nilai.get(n)
                if w is None or v is None:
                    isi, tip = ABU, f"<b>{n}</b><br>tidak tersedia"
                else:
                    isi = _warna_nilai(v, lo, hi, AKSEN)
                    lj = D.laju(w, y)
                    tip = (f"<b>{n}</b><br>{ukuran.split(' (')[0]}: {fmt(v)} {satuan}<br>Penduduk {y}: {h.rb(D.val(w, y))} ribu"
                           f"<br>Laju: {'–' if lj is None else h.pc(lj) + '%'}")
                fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=isi, hoveron="fills",
                                         line=dict(color="#FFFFFF", width=0.8), text=tip, hoverinfo="text", showlegend=False))
            for n, (lon, lat) in TITIK.items():
                v = nilai.get(n)
                fig.add_trace(go.Scatter(x=[lon], y=[lat], mode="markers", showlegend=False, hoverinfo="text",
                                         marker=dict(size=12, color=ABU if v is None else _warna_nilai(v, lo, hi, AKSEN),
                                                     line=dict(width=1.5, color="#FFFFFF")),
                                         text=f"<b>{n}</b><br>" + ("tidak tersedia" if v is None else f"{fmt(v)} {satuan}")))
            if ada:
                fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
                                         marker=dict(colorscale=[[0, "#EAF6F3"], [0.5, "#8FD3C4"], [1, AKSEN]], cmin=lo,
                                                     cmax=hi if hi > lo else lo + 1, color=[lo], showscale=True,
                                                     colorbar=dict(title=dict(text=satuan, side="right"), thickness=12, len=0.7,
                                                                   outlinewidth=0, tickfont=dict(color=TEKS)))))
            fig.update_xaxes(visible=False, range=[110.85, 114.75], constrain="domain")
            fig.update_yaxes(visible=False, range=[-8.85, -6.7], scaleanchor="x", scaleratio=1.0085, constrain="domain")
            fig.update_layout(height=470, margin=dict(l=0, r=0, t=4, b=0), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
                              font=dict(color=TEKS), hoverlabel=dict(font_size=12))
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"kp_peta_{m}_{y}")
            st.caption("Kota Blitar tidak ada pada berkas batas wilayah, jadi ditampilkan sebagai titik. Abu-abu = tidak tersedia "
                       "(laju tidak ada pada tahun dasar). Laju 2020 memuat patahan basis SP2020.")
        with kanan:
            if not ada:
                html('<div class="catatan">Tidak ada nilai untuk ditampilkan pada pilihan ini.</div>')
            else:
                urut = sorted(((n, v) for n, v in nilai.items() if v is not None), key=lambda t: -t[1])
                html(_daftar("Tertinggi", [(n, fmt(v)) for n, v in urut[:5]]) + _daftar("Terendah", [(n, fmt(v)) for n, v in urut[::-1][:5]]))
                html(f'<div class="catatan">{ukuran.split(" (")[0]} {y}: {len(ada)} wilayah bernilai. Satuan: {satuan}.</div>')


# ================================================================ 3. tren & proyeksi
def _tren(D):
    jangkar("tren")
    with st.container(key="card-tren"):
        kepala_kartu("Tren & proyeksi", "bandingkan sampai 5 wilayah")
        c = st.columns([1.3, 2.4, 1])
        tampil = c[0].radio("Tampilan", ["Jumlah penduduk (ribu jiwa)", f"Indeks ({h.SP} = 100)"], key="kp_tren_t")
        opsi = [h.JATIM] + [w.n for w in D.w]
        pil = c[1].multiselect("Bandingkan wilayah (maks. 5)", opsi, default=[h.JATIM], max_selections=5, key="kp_tren_w", format_func=_nama)
        fc = c[2].checkbox("Tampilkan forecast", value=True, key="kp_tren_fc")
        if not pil:
            st.info("Pilih minimal satu wilayah.")
        else:
            indeks = tampil.startswith("Indeks")
            fig = _garis(D, [D.wil(n) for n in pil], indeks=indeks, forecast=fc, tinggi=360)
            st.plotly_chart(fig, width="stretch", config=CFG, key=f"kp_tren_{indeks}_{fc}_{'|'.join(pil)}")
            st.caption("Klik nama di legenda untuk menyembunyikan garis. Gunakan indeks untuk membandingkan wilayah berukuran berbeda. "
                       f"Forecast: regresi linear {h.SP}–{D.ly - 1}; indikatif. Patahan 2019 → 2020 berasal dari perubahan basis data SP2020.")
    with st.container(key="card-tren-laju"):
        kepala_kartu(f"Laju pertumbuhan proyeksi {h.FY[0]} per wilayah", "% dibanding tahun data terakhir")
        o = sorted(((w.n, (w.f[0] / D.val(w, D.ly) - 1) * 100) for w in D.w), key=lambda t: t[1])
        fig = go.Figure(go.Bar(x=[v for _, v in o], y=[n for n, _ in o], orientation="h", marker_cornerradius=4,
                               marker_color=[AKSEN if v >= 0 else MERAH for _, v in o], text=[h.pc(v) for _, v in o],
                               textposition="outside", cliponaxis=False, hovertemplate="%{y}<br>%{x:,.2f}%<extra></extra>"))
        terang(fig, max(360, 22 * len(o) + 40))
        fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan([h.pc(v) for _, v in o], 50), t=10, b=4), bargap=0.25)
        fig.update_yaxes(showgrid=False, categoryorder="array", categoryarray=[n for n, _ in o])
        st.plotly_chart(fig, width="stretch", config=CFG, key="kp_tren_laju")


# ================================================================ 4. drill down (mesin bersama, sama seperti topik lain)
def _spek(D):
    """Spek untuk mesin bersama core.engine. Klaster dibuat dari data penduduk (lihat hitung.klaster)."""
    fitur = {"penduduk": "Jumlah penduduk (ribu jiwa)", "laju": "Laju pertumbuhan (% per tahun)"}
    return Spek(
        kartu=K, kunci="kp", muat=lambda: h.data_mesin(D), urut_label=h.KLASTER_URUT, warna_label=h.KLASTER_WARNA, fitur=fitur,
        catatan_metode="Klaster kabupaten/kota dibuat Panorama dengan K-Means pada penduduk tahun terakhir dan laju rata-rata sejak SP2020.",
        tahun_klaster=str(D.ly), tahun_prev=str(D.ly - 1),
        daftar_indikator=lambda df: [h.INDIKATOR, h.INDIKATOR_LAJU],
        catatan_whatif="Skenario mengubah penduduk dan laju pertumbuhan wilayah terpilih, lalu menempatkannya pada klaster terdekat.")


def _mesin(D):
    if (st.session_state.get("kp_mesin_ly") != D.ly or "kp_mesin" not in st.session_state
            or st.session_state["kp_mesin"][0].urut_label != h.KLASTER_URUT):
        S = _spek(D)
        st.session_state["kp_mesin"] = (S, siapkan(S))
        st.session_state["kp_mesin_ly"] = D.ly
    return st.session_state["kp_mesin"]


def _drill(D):
    S, M = _mesin(D)
    jangkar("drilldown")
    with st.container(key="card-drill-filter"):
        kepala_kartu("Drill down", "Jawa Timur → klaster → kabupaten/kota → indikator · klik batang untuk masuk lebih dalam")
        a, b = st.columns(2, gap="medium")
        ind = a.selectbox("Indikator", M.daftar, key="kp_dd_ind")
        tahun = sorted(M.df[M.df["indikator"] == ind]["tahun"].unique())
        thn = b.selectbox("Tahun", tahun[::-1], key=f"kp_dd_thn_{'laju' if ind == h.INDIKATOR_LAJU else 'pdd'}")
    render_drill(S, M, ind, int(thn), None, M.satuan[ind])


# ================================================================ 5. what-if (mesin bersama: skenario perubahan indikator klaster)
def _whatif(D):
    S, M = _mesin(D)
    jangkar("whatif")
    render_whatif(S, M.kl)


# ================================================================ 6. insight
def _insight(D):
    jangkar("insight")
    a, b = st.columns(2, gap="medium")
    with a:
        with st.container(key="card-insight-temuan"):
            kepala_kartu("Temuan utama", "dihitung otomatis dari data")
            html(_ul(h.temuan(D)))
    with b:
        with st.container(key="card-insight-rekom"):
            kepala_kartu("Rekomendasi bagi instansi", "dihitung otomatis dari data")
            html(_ul(h.rekomendasi(D)))


# ================================================================ 7. data & metodologi
def _data(D):
    ly = D.ly
    jangkar("data")
    with st.container(key="card-data"):
        kepala_kartu("Tabel wilayah", f"{ly} · klik judul kolom untuk mengurutkan")
        c = st.columns([2, 2])
        q = c[0].text_input("Cari wilayah", placeholder="ketik nama kab/kota", key="kp_cari")
        jenis = c[1].radio("Jenis wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key="kp_jenis")
        df = h.tabel(D)
        nama = df["Wilayah"]
        ok = nama.eq("Provinsi Jatim") | (nama.str.lower().str.contains(q.strip().lower(), regex=False)
                                          & (True if jenis == "Semua" else nama.str.startswith("Kota") == (jenis == "Kota")))
        df = df[ok].round(3)
        st.dataframe(df, hide_index=True, width="stretch")
        st.caption(f"{int((nama[ok] != 'Provinsi Jatim').sum())} wilayah ditampilkan. Satuan penduduk: ribu jiwa. {ly} = angka proyeksi BPS.")
        st.download_button("Unduh tabel (CSV)", df.to_csv(index=False).encode("utf-8"), "tabel_wilayah_penduduk.csv", "text/csv", key="kp_unduh")
    with st.container(key="card-metodologi"):
        kepala_kartu("Metodologi & sumber", "")
        html(_ul([
            f"<b>Sumber:</b> BPS Provinsi Jawa Timur, tabel Jumlah Penduduk menurut Kabupaten/Kota, tahun {D.yrs[0]}–{ly}. Satuan: ribu jiwa. "
            f"Data dibaca dari tabel `pdd_penduduk` di database.",
            "<b>Cakupan:</b> 38 kabupaten/kota (29 kabupaten dan 9 kota) ditambah total Provinsi Jawa Timur. Indikator tunggal yang diforecast "
            "adalah jumlah penduduk; laju pertumbuhan dihitung dari jumlah penduduk antartahun.",
            f"<b>Pembersihan (oleh tim dashboard):</b> pemisah ribuan diseragamkan; jumlah 38 kabupaten/kota dicocokkan dengan total BPS "
            f"(selisih ≤ 2 ribu jiwa pada {D.yrs[0]}–{ly - 1} dan sama pada {ly}). Angka Kota Malang {ly} pada tabel BPS tertulis 88,682 "
            f"(tidak wajar karena 2025 sebesar 879,873) sehingga dikoreksi tim menjadi 886,82; angka koreksi perlu dikonfirmasi ke sumber resmi.",
            f"<b>Patahan {h.SP}:</b> data 2018–2019 memakai basis proyeksi sebelum Sensus Penduduk 2020 sehingga ada lompatan pada 2020 "
            f"(laju median sekitar 3,7% dibandingkan 0,5%–0,9% pada tahun lain). Karena itu forecast hanya dilatih dengan data {h.SP}–{ly - 1}.",
            f"<b>Forecast:</b> regresi linear sederhana per kabupaten/kota (6 titik data, {h.SP}–{ly - 1}) untuk {h.FY[0]}–{D.lf}. Validasi: forecast "
            f"{ly} dibandingkan dengan angka proyeksi BPS {ly}, rata-rata selisih mutlak (MAPE) <b>{h.nf(h.mape_validasi(D), 3)}%</b>.",
            f"<b>Keterbatasan:</b> angka {ly} merupakan proyeksi BPS sehingga validasi hanya menunjukkan kesesuaian dengan pola proyeksi tersebut, "
            "bukan akurasi terhadap pencacahan; model tidak memuat migrasi, kelahiran, atau kebijakan; makin jauh tahun forecast, makin besar "
            "ketidakpastiannya; Kabupaten Pacitan memiliki tren hampir datar (R² rendah).",
        ]))


def render():
    tema_topik(K)
    nav_topik(MENU)
    try:
        df = d.muat_penduduk()
    except Exception:
        st.error("Database tidak bisa dibaca. Pastikan MySQL menyala dan panorama-jatim.sql sudah diimpor.")
        st.stop()
    if df.empty:
        st.error("Tabel pdd_penduduk masih kosong. Impor panorama-jatim.sql atau unggah data lewat menu ETL.")
        st.stop()
    try:
        D = h.siapkan(df)
    except ValueError as e:
        st.error(f"Data Kependudukan belum bisa dipakai: {e}")
        st.stop()
    sampul_topik(K, [("38", "Kabupaten/Kota"), (f"{D.yrs[0]}–{D.ly}", "Rentang data"), (f"{h.FY[0]}–{D.lf}", "Tahun forecast")])
    _ringkasan(D)
    _peta(D)
    _tren(D)
    _drill(D)
    _whatif(D)
    _insight(D)
    _data(D)
