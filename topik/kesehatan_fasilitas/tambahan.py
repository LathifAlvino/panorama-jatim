"""
Bagian tambahan khusus card Kesehatan - Fasilitas (tidak mengubah mesin core/engine.py maupun card lain):
  proyeksi 2026-2030, pertemuan fasilitas dengan kondisi penduduk, what-if penambahan unit fasilitas, dan temuan berlabel
  DATA / TAFSIRAN / USULAN. Semua dipanggil dari hook Spek.proyeksi di page.py, jadi tampil sebelum Drill down.
"""
import html as _h

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.format import angka
from core.grafik import TEKS, terang
from core.theme import AKSEN
from core.ui import html, kepala_kartu
from topik.kesehatan_fasilitas import analisis as a
from topik.kesehatan_fasilitas import data as d

UNGU = "#7C5CD6"
WARNA_TIPE = {"Kota": "#EF6B50", "Kabupaten": "#3E6D9C"}
SINGKAT_SURVEI = a.SURVEI
THN_DASAR = a.TAHUN_AKHIR_FASILITAS
HORIZON_PENDUDUK = 2030

_GAYA = """
<style>
.kf-lab { display:inline-block; font-size:11px; font-weight:700; letter-spacing:.08em; padding:2px 9px; border-radius:999px; margin-right:8px; vertical-align:1px; }
.kf-lab.data { background:#0F9D8A22; color:#0B7A6B; } .kf-lab.tafsiran { background:#7C5CD622; color:#5B3FB0; } .kf-lab.usulan { background:#F59E0B2B; color:#9A5B00; }
.kf-blok { margin: 4px 0 14px; } .kf-blok ul { margin: 6px 0 0; padding-left: 18px; font-size: 14px; line-height: 1.7; }
.kf-blok li { margin-bottom: 6px; } .kf-ringkas { font-size: 14px; line-height: 1.65; margin: 4px 0 8px; }
.kf-stat { border-radius: 14px; padding: 12px 14px; background: rgba(15,157,138,.07); border: 1px solid rgba(15,157,138,.18); margin-bottom: 10px; font-size: 13.5px; line-height: 1.55; }
.kf-stat b.n { font-size: 17px; } .kf-chip { display:inline-block; font-size:11.5px; font-weight:600; padding:1px 8px; border-radius:999px; margin-left:6px; }
.kf-chip.ya { background:#4C8C5B22; color:#2F6B3E; } .kf-chip.tidak { background:#9AA0A633; color:#5F666D; }
.kf-kuadran { display:grid; grid-template-columns:1fr 1fr; gap:10px; } .kf-kuadran > div { border-radius:14px; padding:10px 12px; background:rgba(255,255,255,.7); border:1px solid #D3E8E2; font-size:12.5px; line-height:1.5; }
.kf-kuadran .t { font-weight:600; font-size:12.5px; margin-bottom:2px; } .kf-kuadran .j { font-size:20px; font-weight:700; }
</style>
"""


def _p(p):
    return "–" if p is None or pd.isna(p) else ("<0,001" if p < 0.001 else angka(p, 3))


def _rho(x):
    return "–" if pd.isna(x) else angka(x, 2)


def _ya_tidak(p, ambang=0.05):
    if p is None or pd.isna(p):
        return '<span class="kf-chip tidak">tidak dapat dihitung</span>'
    return '<span class="kf-chip ya">signifikan</span>' if p < ambang else '<span class="kf-chip tidak">tidak signifikan</span>'


def _tabel(kepala: list, baris: list, kolom_angka=()) -> str:
    th = "".join(f'<th class="{"angka" if i in kolom_angka else ""}">{c}</th>' for i, c in enumerate(kepala))
    tr = "".join("<tr>" + "".join(f'<td class="{"angka" if i in kolom_angka else ""}">{c}</td>' for i, c in enumerate(r)) + "</tr>" for r in baris)
    return f'<div class="tbl-wrap"><table class="tbl"><thead><tr>{th}</tr></thead><tbody>{tr}</tbody></table></div>'


def _tanpa_penduduk(judul: str):
    with st.container(key=f"card-kf-{judul}"):
        kepala_kartu({"proyeksi": "Proyeksi fasilitas", "pertemuan": "Fasilitas dan kondisi penduduk", "unit": "What-if penambahan unit",
                      "temuan": "Temuan"}.get(judul, judul), "butuh data penduduk")
        html('<div class="catatan">Bagian ini memakai jumlah penduduk dari tabel <b>pdd_penduduk</b> (topik Kependudukan), yang belum terisi di database '
             'ini. Impor datanya atau jalankan menu ETL, lalu muat ulang halaman.</div>')


def _urut_dasar():
    urut = {n: i for i, n in enumerate(d.URUT_INDIKATOR)}
    return sorted(a.NAMA_RASIO, key=lambda x: urut.get(x, 99))


# ======================================================================================================================
# 1. Proyeksi
# ======================================================================================================================
def _riwayat(P, ind, wil, bentuk):
    """(tahun, nilai) data aktual untuk indikator, wilayah, dan bentuk (jumlah/rasio)."""
    df = P["df"]
    if bentuk == "rasio":
        s = df[(df["indikator"] == a.NAMA_RASIO[ind]) & (df["kabupaten_kota"] == wil)].dropna(subset=["nilai"])
        return s.sort_values("tahun")[["tahun", "nilai"]]
    sub = df[(df["indikator"] == ind) & (df["kabupaten_kota"] != "Jawa Timur")]
    if wil == "Jawa Timur (total)":
        lebar = sub.pivot_table(index="tahun", columns="kabupaten_kota", values="nilai", aggfunc="first").dropna()
        return lebar.sum(axis=1).rename("nilai").reset_index()
    return sub[sub["kabupaten_kota"] == wil].dropna(subset=["nilai"]).sort_values("tahun")[["tahun", "nilai"]]


def render_proyeksi(S, D, tipe):
    P = d.paket()
    if P["mode"] != "fasilitas":
        return _tanpa_penduduk("proyeksi")
    proj, k = P["proj"], S.kunci
    html(_GAYA)
    wilayah = sorted(w for w in P["df"]["kabupaten_kota"].unique() if w != "Jawa Timur")
    with st.container(key="card-kf-proyeksi"):
        kepala_kartu("Proyeksi fasilitas", f"{THN_DASAR + 1}–{int(proj['long']['tahun'].max())} · Holt atau drift, dipilih lewat uji mundur 3 tahun")
        c1, c2, c3 = st.columns([2.2, 2, 1.4], gap="small")
        ind = c1.selectbox("Indikator", _urut_dasar(), key=f"{k}_pr_ind")
        wil = c2.selectbox("Wilayah", ["Jawa Timur (total)"] + wilayah, key=f"{k}_pr_wil")
        total = wil == "Jawa Timur (total)"
        bentuk = "rasio" if (not total and c3.radio("Tampilan", ["Jumlah", "Per 100 rb"], horizontal=True, key=f"{k}_pr_bentuk") == "Per 100 rb") else "jumlah"
        if total:
            c3.markdown("&nbsp;", unsafe_allow_html=True)

        hist = _riwayat(P, ind, wil, bentuk)
        sumber = proj["rasio_long"] if bentuk == "rasio" else proj["long"]
        nama_seri = a.NAMA_RASIO[ind] if bentuk == "rasio" else ind
        fc = sumber[(sumber["kabupaten_kota"] == wil) & (sumber["indikator"] == nama_seri)].sort_values("tahun")
        meta = proj["meta"][(proj["meta"]["kabupaten_kota"] == wil) & (proj["meta"]["indikator"] == ind)]
        sat = "per 100 rb" if bentuk == "rasio" else ("orang" if "Tenaga" in ind else "unit")
        desimal = 2 if bentuk == "rasio" else 0

        if fc.empty or hist.empty:
            html('<div class="catatan">Deret ini terlalu pendek atau bercelah, jadi tidak diproyeksikan.</div>')
        else:
            kiri, kanan = st.columns([2.1, 1], gap="medium")
            with kiri:
                fig = go.Figure()
                x_band = list(fc["tahun"]) + list(fc["tahun"])[::-1]
                fig.add_trace(go.Scatter(x=x_band, y=list(fc["atas"]) + list(fc["bawah"])[::-1], fill="toself", mode="lines", line=dict(width=0),
                                         fillcolor="rgba(124,92,214,.14)", hoverinfo="skip", name="Rentang ±1,96 galat"))
                fig.add_trace(go.Scatter(x=hist["tahun"], y=hist["nilai"], mode="lines+markers", name="Data", line=dict(color=AKSEN, width=3),
                                         marker=dict(size=6), hovertemplate="%{x}<br>%{y:,.2f} " + sat + "<extra></extra>"))
                tx = [int(hist["tahun"].iloc[-1])] + list(fc["tahun"])
                ty = [float(hist["nilai"].iloc[-1])] + list(fc["nilai"])
                fig.add_trace(go.Scatter(x=tx, y=ty, mode="lines+markers", name="Prakiraan", line=dict(color=UNGU, width=2.5, dash="dot"),
                                         marker=dict(size=7, symbol="diamond"), hovertemplate="%{x}<br>%{y:,.2f} " + sat + "<extra></extra>"))
                terang(fig, 330)
                fig.update_layout(legend=dict(orientation="h", y=1.12, x=0), hovermode="x unified")
                fig.update_xaxes(showgrid=False, dtick=2)
                st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
            with kanan:
                baris = [[str(int(r.tahun)), angka(r.nilai, desimal), f"{angka(r.bawah, desimal)} – {angka(r.atas, desimal)}"] for r in fc.itertuples()]
                html(_tabel(["TAHUN", "PRAKIRAAN", "RENTANG"], baris, kolom_angka=(1, 2)))
                v0, v1 = float(hist["nilai"].iloc[-1]), float(fc["nilai"].iloc[-1])
                if v0:
                    arah = "naik" if v1 > v0 else "turun" if v1 < v0 else "tetap"
                    html(f'<div class="kf-ringkas">{int(hist["tahun"].iloc[-1])}: <b>{angka(v0, desimal)}</b> → {int(fc["tahun"].iloc[-1])}: '
                         f'<b>{angka(v1, desimal)}</b> ({arah} {angka(abs(v1 - v0) / v0 * 100, 1)}%).</div>')
            if len(meta):
                m = meta.iloc[0]
                uji = (f" Uji mundur 3 tahun (rata-rata galat absolut): Holt {angka(m.mae_holt, 2)}, drift {angka(m.mae_drift, 2)}."
                       if not pd.isna(m.mae_holt) else "")
                html(f'<div class="catatan">Metode terpilih: <b>{m.metode}</b>, dilatih dari {int(m.n)} titik tahunan.{uji}'
                     f'{(" " + m.catatan.capitalize() + ".") if m.catatan else ""}</div>')
            if bentuk == "rasio":
                html('<div class="catatan">Rasio masa depan = prakiraan jumlah ÷ penduduk (nilai tercatat bila ada, selebihnya drift dari deret penduduk).</div>')
        html('<div class="catatan">Prakiraan mekanis dari pola tahun-tahun terakhir; tidak memuat rencana pembangunan fasilitas, perubahan definisi, atau '
             'kejadian khusus. Rentang memperlebar sebanding akar langkah dan bukan jaminan.</div>')

        with st.expander("Metode dan akurasi uji mundur semua wilayah"):
            mm = proj["meta"][(proj["meta"]["indikator"] == ind) & (proj["meta"]["kabupaten_kota"] != "Jawa Timur (total)")].copy()
            if tipe != "Semua":
                mm = mm[mm["kabupaten_kota"].str.startswith("Kota") == (tipe == "Kota")]
            if mm.empty:
                html('<div class="catatan">Tidak ada wilayah pada filter tipe ini.</div>')
            else:
                nh, nd, nt = int((mm["metode"] == "Holt").sum()), int((mm["metode"] == "Drift").sum()), int((~mm["diproyeksikan"]).sum())
                html(f'<div class="catatan">Holt dipilih di {nh} wilayah, drift di {nd}; {nt} wilayah tidak diproyeksikan. '
                     f'Holt = tren linear dengan pemulusan (alpha dan beta dicari lewat grid); drift = garis lurus dari titik pertama ke terakhir. '
                     f'Metode dipilih per wilayah dari galat pada 3 tahun terakhir yang disembunyikan saat melatih.</div>')
                mm = mm.sort_values("kabupaten_kota")
                baris = [[_h.escape(r.kabupaten_kota), r.metode, str(int(r.n)), angka(r.mae_holt, 2), angka(r.mae_drift, 2), _h.escape(r.catatan or "")]
                         for r in mm.itertuples()]
                html(_tabel(["WILAYAH", "METODE", "TITIK", "GALAT HOLT", "GALAT DRIFT", "CATATAN"], baris, kolom_angka=(2, 3, 4)))


# ======================================================================================================================
# 2. Fasilitas x kondisi penduduk
# ======================================================================================================================
def _tahun_bersama(df):
    r = set(df[df["indikator"].isin(d.NAMA_RASIO)]["tahun"].unique())
    s = set(df[df["indikator"].isin(a.SURVEI)]["tahun"].unique())
    return sorted(r & s, reverse=True)


def _seri_tahun(df, ind, tahun):
    return df[(df["indikator"] == ind) & (df["tahun"] == tahun)].set_index("kabupaten_kota")["nilai"]


def _ols(x, y):
    m = np.isfinite(x) & np.isfinite(y)
    if m.sum() < 3:
        return None
    b, c = np.polyfit(x[m], y[m], 1)
    return b, c


def render_pertemuan(S, D):
    P = d.paket()
    if P["mode"] != "fasilitas":
        return _tanpa_penduduk("pertemuan")
    df, k = P["df"], S.kunci
    tahun_opsi = _tahun_bersama(df)
    with st.container(key="card-kf-pertemuan"):
        kepala_kartu("Fasilitas dan kondisi penduduk", "apakah wilayah dengan fasilitas lebih banyak punya keluhan lebih rendah?")
        c1, c2, c3 = st.columns([0.8, 2.2, 2.2], gap="small")
        thn = c1.selectbox("Tahun", tahun_opsi, key=f"{k}_pt_thn")
        fas = c2.selectbox("Fasilitas (per 100 ribu penduduk)", d.NAMA_RASIO, key=f"{k}_pt_fas")
        kon = c3.selectbox("Kondisi penduduk (survei)", list(a.SURVEI), key=f"{k}_pt_kon")
        x, y = _seri_tahun(df, fas, thn), _seri_tahun(df, kon, thn)
        t = pd.concat([x.rename("x"), y.rename("y")], axis=1).dropna()
        t["tipe"] = np.where(t.index.str.startswith("Kota"), "Kota", "Kabupaten")
        if len(t) < 6:
            html('<div class="catatan">Data tahun ini terlalu sedikit untuk dihitung.</div>')
            return
        r_all = a.spearman(t["x"], t["y"], boot=1000)
        kab = t[t["tipe"] == "Kabupaten"]
        r_kab = a.spearman(kab["x"], kab["y"], boot=0)
        # perubahan dari tahun pertama yang sama-sama tersedia sampai tahun terpilih
        th_awal = max(2018, int(df[df["indikator"] == fas]["tahun"].min()))
        r_chg = dict(rho=np.nan, p=np.nan, n=0)
        if thn > th_awal:
            dx = (_seri_tahun(df, fas, thn) - _seri_tahun(df, fas, th_awal)).rename("dx")
            dy = (_seri_tahun(df, kon, thn) - _seri_tahun(df, kon, th_awal)).rename("dy")
            r_chg = a.spearman(dx, dy, boot=0) if len(pd.concat([dx, dy], axis=1).dropna()) >= 6 else r_chg

        kiri, kanan = st.columns([1.5, 1], gap="medium")
        with kiri:
            fig = go.Figure()
            for tp, g in t.groupby("tipe"):
                fig.add_trace(go.Scatter(x=g["x"], y=g["y"], mode="markers", name=tp, text=g.index, marker=dict(size=11, color=WARNA_TIPE[tp], opacity=.9,
                              line=dict(width=1.5, color="#FFFFFF")), hovertemplate="%{text}<br>fasilitas %{x:,.2f}<br>kondisi %{y:,.2f}<extra></extra>"))
            garis = _ols(t["x"].values, t["y"].values)
            if garis:
                xs = np.array([t["x"].min(), t["x"].max()])
                fig.add_trace(go.Scatter(x=xs, y=garis[0] * xs + garis[1], mode="lines", name="Garis tren (OLS)", line=dict(color="#12312E", width=2, dash="dash"),
                                         hoverinfo="skip"))
            terang(fig, 380)
            fig.update_layout(legend=dict(orientation="h", y=1.1, x=0), xaxis_title=fas, yaxis_title=a.SURVEI[kon])
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False})
        with kanan:
            html(f'<div class="kf-stat"><b>Seluruh wilayah, {thn}</b>{_ya_tidak(r_all["p"])}<br>Spearman ρ = <b class="n">{_rho(r_all["rho"])}</b> '
                 f'(selang 95% bootstrap {_rho(r_all["lo"])} sampai {_rho(r_all["hi"])}), p = {_p(r_all["p"])}, n = {r_all["n"]}.</div>')
            html(f'<div class="kf-stat"><b>Kabupaten saja</b>{_ya_tidak(r_kab["p"])}<br>ρ = <b class="n">{_rho(r_kab["rho"])}</b>, p = {_p(r_kab["p"])}, n = {r_kab["n"]}. '
                 f'Kota dikeluarkan karena kondisi perkotaan bisa menggeser kedua sisi sekaligus.</div>')
            if r_chg["n"]:
                html(f'<div class="kf-stat"><b>Perubahan {th_awal}→{thn}</b>{_ya_tidak(r_chg["p"])}<br>Korelasi antara perubahan fasilitas dan perubahan kondisi: '
                     f'ρ = <b class="n">{_rho(r_chg["rho"])}</b>, p = {_p(r_chg["p"])}, n = {r_chg["n"]}.</div>')
            html('<div class="catatan">Korelasi antarwilayah menunjukkan keterkaitan, bukan sebab-akibat. Uji tunggal ini memakai p apa adanya; '
                 'matriks di bawah memakai p dikoreksi Holm untuk banyak pasangan.</div>')

        # ---- matriks ρ dan kuadran
        kiri, kanan = st.columns([1.35, 1], gap="medium")
        mx = a.matriks_hubungan(df, thn)
        with kiri:
            html(f'<div class="lbl-filter" style="margin-top:8px"><b>Matriks hubungan, {thn}</b> · bintang = signifikan setelah koreksi Holm (p &lt; 0,05)</div>')
            fas_urut = [n for n in d.NAMA_RASIO if n in set(mx["fasilitas"])]
            z = [[mx[(mx.fasilitas == f) & (mx.kondisi == s)]["rho"].iloc[0] for s in a.SURVEI] for f in fas_urut]
            ph = [[mx[(mx.fasilitas == f) & (mx.kondisi == s)]["p_holm"].iloc[0] for s in a.SURVEI] for f in fas_urut]
            teks = [[("–" if pd.isna(v) else angka(v, 2) + ("*" if (not pd.isna(pp) and pp < .05) else "")) for v, pp in zip(rz, rp)] for rz, rp in zip(z, ph)]
            hm = go.Figure(go.Heatmap(z=z, x=[a.SURVEI[s] for s in a.SURVEI], y=[n.replace(" per 100 ribu penduduk", "") for n in fas_urut], text=teks,
                                      texttemplate="%{text}", zmin=-1, zmax=1, colorscale=[[0, "#C1432D"], [.5, "#FFFFFF"], [1, "#3E6D9C"]],
                                      colorbar=dict(title="ρ", thickness=10, len=.8), hovertemplate="%{y}<br>%{x}<br>ρ = %{z:.2f}<extra></extra>"))
            terang(hm, 330)
            hm.update_yaxes(autorange="reversed", title_text=None)
            hm.update_xaxes(title_text=None, side="top")
            st.plotly_chart(hm, width="stretch", config={"displayModeBar": False})
        with kanan:
            tp = a.tipologi(df, thn, kon)
            html(f'<div class="lbl-filter" style="margin-top:8px"><b>Pengelompokan menurut median</b> · fasilitas gabungan × {a.SURVEI[kon].lower()}</div>')
            if tp.empty:
                html('<div class="catatan">Data belum cukup.</div>')
            else:
                urut = ["Fasilitas di atas median, kondisi di bawah median", "Fasilitas di atas median, kondisi di atas median",
                        "Fasilitas di bawah median, kondisi di bawah median", "Fasilitas di bawah median, kondisi di atas median"]
                sel = ""
                for kel in urut:
                    nama = tp[tp["kelompok"] == kel]["kabupaten_kota"].tolist()
                    cuplik = ", ".join(_h.escape(n.replace("Kabupaten ", "Kab. ")) for n in nama[:9]) + (f" dan {len(nama) - 9} lainnya" if len(nama) > 9 else "")
                    sel += f'<div><div class="t">{kel.replace(", ", ",<br>")}</div><div class="j">{len(nama)}</div><div>{cuplik or "–"}</div></div>'
                html(f'<div class="kf-kuadran">{sel}</div>')
                html('<div class="catatan">Fasilitas gabungan = rata-rata z-score kelima rasio yang membentuk klaster. Median dihitung dari wilayah yang punya data.</div>')

        with st.expander("Uji signifikansi lengkap"):
            ub = a.uji_beda(P["model"]["kl"], df, thn)
            if len(ub):
                html(f'<div class="lbl-filter"><b>Perbedaan kondisi penduduk {thn}</b> (Kruskal-Wallis antar klaster fasilitas, Mann-Whitney kota vs kabupaten; p dikoreksi Holm)</div>')
                baris = [[r.uji, a.SURVEI[r.indikator], str(r.n), _p(r.p), _p(r.p_holm), "ya" if r.p_holm < .05 else "tidak"] for r in ub.itertuples()]
                html(_tabel(["UJI", "INDIKATOR", "N", "P", "P HOLM", "SIGNIFIKAN"], baris, kolom_angka=(2, 3, 4)))
            up = a.uji_perubahan_rasio(df, 2018, THN_DASAR)
            if len(up):
                html(f'<div class="lbl-filter" style="margin-top:12px"><b>Perubahan rasio fasilitas ke {THN_DASAR}</b> (Wilcoxon berpasangan antarwilayah; Holm)</div>')
                baris = [[r.indikator, str(r.tahun0), angka(r.median_t0, 2), angka(r.median_t1, 2), f"{r.wilayah_naik} naik / {r.wilayah_turun} turun", _p(r.p_holm)]
                         for r in up.itertuples()]
                html(_tabel(["RASIO", "DARI", "MEDIAN AWAL", f"MEDIAN {THN_DASAR}", "WILAYAH", "P HOLM"], baris, kolom_angka=(2, 3, 5)))
            sil = P["model"]["sil"]
            html('<div class="lbl-filter" style="margin-top:12px"><b>Klaster fasilitas</b></div>'
                 f'<div class="catatan">K-Means pada 5 rasio ({", ".join(d.KOLOM_FITUR_FAS[c].replace(" per 100 rb penduduk", "") for c in a.KOLOM_KLASTER)}) tahun {THN_DASAR}, '
                 f'distandardisasi, random_state tetap. Silhouette menurut jumlah klaster: '
                 + ", ".join(f"k={kk}: {angka(v, 3)}" for kk, v in sil.items()) + f". Dipakai k={P['model']['k']} (silhouette {angka(P['model']['sil_dipakai'], 3)}).</div>")


# ======================================================================================================================
# 3. What-if penambahan unit fasilitas
# ======================================================================================================================
def render_whatif_unit(S, D):
    P = d.paket()
    if P["mode"] != "fasilitas":
        return _tanpa_penduduk("unit")
    k, model, dasar, pw = S.kunci, P["model"], P["dasar_tahun"], P["pw"]
    pp = P["proj"]["penduduk"]
    wil_ok = sorted(set(model["kl"]["kabupaten_kota"]) & set(dasar.index) & set(pw.index))
    with st.container(key="card-kf-whatif-unit"):
        kepala_kartu("What-if penambahan fasilitas", f"tambah jumlah unit di satu wilayah · dasar {THN_DASAR}")
        c1, c2 = st.columns([2, 1.6], gap="small")
        wil = c1.selectbox("Wilayah", wil_ok, key=f"{k}_wu_wil")
        basis = c2.radio("Penduduk sebagai penyebut", [f"{THN_DASAR}", f"Proyeksi {HORIZON_PENDUDUK}"], horizontal=True, key=f"{k}_wu_basis")
        tahun_pend = THN_DASAR if basis == f"{THN_DASAR}" else HORIZON_PENDUDUK
        pend = pw[THN_DASAR] if tahun_pend == THN_DASAR else pp[HORIZON_PENDUDUK] if HORIZON_PENDUDUK in pp.columns else pw[THN_DASAR]
        satuan_u = {"puskesmas": "puskesmas", "posyandu": "posyandu", "rs_umum": "rumah sakit umum", "medis": "tenaga medis", "paramedis": "tenaga paramedis"}
        cols = st.columns(len(a.KOLOM_KLASTER), gap="small")
        tambah = {}
        for col, kode in zip(cols, a.KOLOM_KLASTER):
            tambah[kode] = col.number_input(f"Tambah {satuan_u[kode]}", min_value=0, max_value=5000, value=0, step=1, key=f"{k}_wu_{kode}")
        hasil = a.whatif_tambah(model, dasar, pend, wil, tambah)
        tb = hasil["tabel"]
        sudah = any(v > 0 for v in tambah.values())

        warna = d.WARNA_KLASTER_FAS
        k0, k1 = hasil["klaster_awal"], hasil["klaster_baru"]
        pindah = k0 != k1
        html(f'<div class="kf-ringkas"><b>{_h.escape(wil)}</b> · penduduk {angka(hasil["penduduk"], 1)} ribu ({tahun_pend}). Klaster fasilitas: '
             f'<span class="pill" style="background:{warna[k0]}2E;color:{warna[k0]}">{k0}</span>'
             + (f' → <span class="pill" style="background:{warna[k1]}2E;color:{warna[k1]}">{k1}</span>' if pindah else
                (" (tidak berpindah)" if sudah else "")) + "</div>")
        baris = []
        for r in tb.itertuples():
            baris.append([a.NAMA_PENDEK[r.kode], angka(r.jumlah_awal, 0), f"+{angka(r.tambah, 0)}" if r.tambah else "–",
                          angka(r.rasio_awal, 2), angka(r.rasio_baru, 2), angka(r.median_jatim, 2),
                          f"{r.peringkat_awal}" + (f" → {r.peringkat_baru}" if r.tambah else "") + f" dari {r.n}",
                          angka(r.butuh_median, 0) if r.butuh_median else "sudah di atas median"])
        html(_tabel(["FASILITAS", "JUMLAH", "TAMBAH", "RASIO AWAL", "RASIO BARU", "MEDIAN JATIM", "PERINGKAT (1 = TERTINGGI)", "TAMBAHAN KE MEDIAN"],
                    baris, kolom_angka=(1, 2, 3, 4, 5)))
        html('<div class="catatan">Rasio per 100 ribu penduduk. Peringkat dan klaster dibandingkan dengan wilayah lain yang tidak berubah; klaster baru ditentukan dari '
             'pusat klaster terdekat memakai standardisasi yang sama. Kolom terakhir = unit yang perlu ditambah supaya rasio wilayah ini mencapai median Jawa Timur.</div>')

        # keterkaitan dengan kondisi penduduk: hanya dikutip bila signifikan, tanpa angka perkiraan dampak
        mx = a.matriks_hubungan(P["df"], THN_DASAR)
        kutip = []
        for kode, n in tambah.items():
            if not n:
                continue
            dasar_nama = next(dn for dn, (kd, _) in a.RASIO.items() if kd == kode)
            fn = a.NAMA_RASIO[dasar_nama]
            for r in mx[(mx["fasilitas"] == fn) & (mx["p_holm"] < .05)].itertuples():
                arah = "lebih tinggi" if r.rho > 0 else "lebih rendah"
                kutip.append(f"Antarwilayah {THN_DASAR}, {a.NAMA_PENDEK[kode].lower()} per 100 ribu yang lebih tinggi berjalan dengan "
                             f"{a.SURVEI[r.kondisi].lower()} yang {arah} (ρ = {_rho(r.rho)}, p Holm {_p(r.p_holm)}).")
        if sudah:
            if kutip:
                html('<div class="kf-ringkas"><span class="kf-lab tafsiran">TAFSIRAN</span>' + " ".join(kutip) +
                     " Ini pola antarwilayah, bukan perkiraan dampak penambahan unit di satu wilayah, sehingga aplikasi tidak menghitung perubahan kondisinya.</div>")
            else:
                html('<div class="catatan">Tidak ada hubungan signifikan antara fasilitas yang ditambah dan indikator kondisi penduduk pada data antarwilayah, '
                     'jadi aplikasi tidak memperkirakan perubahan kondisi penduduk.</div>')


# ======================================================================================================================
# 4. Temuan berlabel DATA / TAFSIRAN / USULAN
# ======================================================================================================================
def _butir(label: str, teks_list: list) -> str:
    if not teks_list:
        return ""
    kls = label.lower()
    li = "".join(f"<li>{t}</li>" for t in teks_list)
    return f'<div class="kf-blok"><span class="kf-lab {kls}">{label}</span><ul>{li}</ul></div>'


def kumpulkan_temuan(P) -> dict:
    df, model, proj, pw = P["df"], P["model"], P["proj"], P["pw"]
    data_l, tafsir, usul = [], [], []
    thn = THN_DASAR

    # rasio 2025: sebaran
    r = df[(df["indikator"] == a.NAMA_RASIO["Jumlah Puskesmas"]) & (df["tahun"] == thn)].dropna(subset=["nilai"])
    if len(r) >= 3:
        hi, lo = r.loc[r["nilai"].idxmax()], r.loc[r["nilai"].idxmin()]
        data_l.append(f"Puskesmas per 100 ribu penduduk {thn}: median {angka(r['nilai'].median(), 2)}, dari {angka(lo['nilai'], 2)} "
                      f"({_h.escape(lo['kabupaten_kota'])}) sampai {angka(hi['nilai'], 2)} ({_h.escape(hi['kabupaten_kota'])}), selisih {angka(hi['nilai'] / lo['nilai'], 1)} kali.")

    # jumlah vs penduduk
    pus = df[(df["indikator"] == "Jumlah Puskesmas") & df["nilai"].notna() & (df["kabupaten_kota"] != "Jawa Timur")]
    th0 = int(pw.columns.min()) if not pw.empty else None
    if th0 and th0 < thn:
        a0 = pus[pus["tahun"] == th0].set_index("kabupaten_kota")["nilai"]
        a1 = pus[pus["tahun"] == thn].set_index("kabupaten_kota")["nilai"]
        ok = a0.index.intersection(a1.index).intersection(pw.index)
        if len(ok) >= 10 and thn in pw.columns:
            j0, j1, p0, p1 = a0[ok].sum(), a1[ok].sum(), pw.loc[ok, th0].sum(), pw.loc[ok, thn].sum()
            def _arah(v):
                return ("naik " if v > 0 else "turun " if v < 0 else "tetap ") + (angka(abs(v), 1) + "%" if v else "")
            data_l.append(f"{th0}→{thn}: jumlah puskesmas {_arah((j1 / j0 - 1) * 100)}, penduduk {_arah((p1 / p0 - 1) * 100)}; "
                          f"rasio per 100 ribu {angka(j0 / p0 * 100, 2)} → {angka(j1 / p1 * 100, 2)}.")
            if (j1 / j0) < (p1 / p0):
                tafsir.append("Rasio puskesmas turun karena penduduk tumbuh lebih cepat daripada jumlah unit." if j1 >= j0 else
                              "Rasio puskesmas turun karena jumlah unit berkurang sementara penduduk bertambah.")
    up = a.uji_perubahan_rasio(df, 2018, thn)
    if len(up):
        n_turun = up[(up["wilayah_turun"] > up["wilayah_naik"]) & (up["p_holm"] < .05)]["indikator"].tolist()
        if n_turun:
            data_l.append("Rasio yang turun signifikan antarwilayah (Wilcoxon, Holm): " + "; ".join(i.replace(" per 100 ribu penduduk", "").lower() for i in n_turun) + ".")

    # klaster
    kc = model["kl"]["label"].value_counts()
    sil = model["sil"]
    best = max(sil, key=sil.get)
    data_l.append("Klaster fasilitas: " + ", ".join(f"{n} {kc.get(n, 0)}" for n in d.URUT_KLASTER_FAS) + f" wilayah. Silhouette {angka(model['sil_dipakai'], 3)} untuk k={model['k']}"
                  + (f" (nilai tertinggi pada k={best}: {angka(sil[best], 3)})." if best != model["k"] else "."))
    if model["sil_dipakai"] < 0.5:
        tafsir.append("Silhouette di bawah 0,5 berarti batas antarklaster tidak tegas; baca klaster sebagai tingkatan relatif, bukan sekat tetap.")

    # hubungan fasilitas - kondisi
    mx = a.matriks_hubungan(df, thn)
    sig = mx[mx["p_holm"] < .05]
    data_l.append(f"Dari {len(mx)} pasangan rasio fasilitas × indikator survei {thn}, {len(sig)} signifikan setelah koreksi Holm"
                  + ("." if sig.empty else ": " + "; ".join(f"{a.NAMA_PENDEK[a.KODE[a.DASAR_DARI_RASIO[r.fasilitas]]].lower()} dengan {a.SURVEI[r.kondisi].lower()} (ρ = {_rho(r.rho)})"
                                                         for r in sig.sort_values("p_holm").head(3).itertuples()) + "."))
    kel = mx[mx["kondisi"] == "Persentase Penduduk dengan Keluhan Kesehatan"]
    kel_sig = kel[kel["p_holm"] < .05]
    if kel_sig.empty:
        tafsir.append("Untuk pertanyaan inti, belum ada bukti bahwa wilayah dengan fasilitas lebih banyak melaporkan keluhan kesehatan lebih rendah. "
                      "Tidak adanya hubungan di 38 wilayah belum berarti fasilitas tidak berpengaruh; survei keluhan juga mengukur apa yang dilaporkan penduduk.")
    else:
        for r in kel_sig.itertuples():
            arah = "lebih rendah" if r.rho < 0 else "lebih tinggi"
            tafsir.append(f"Wilayah dengan {a.NAMA_PENDEK[a.KODE[a.DASAR_DARI_RASIO[r.fasilitas]]].lower()} per 100 ribu lebih tinggi cenderung melaporkan keluhan {arah} "
                          f"(ρ = {_rho(r.rho)}). Ini keterkaitan antarwilayah, bukan bukti sebab-akibat.")

    # proyeksi total
    tot = proj["long"][(proj["long"]["kabupaten_kota"] == "Jawa Timur (total)") & (proj["long"]["indikator"] == "Jumlah Puskesmas")].sort_values("tahun")
    h = _riwayat(P, "Jumlah Puskesmas", "Jawa Timur (total)", "jumlah")
    if len(tot) and len(h):
        data_l.append(f"Prakiraan total puskesmas Jawa Timur {int(tot['tahun'].iloc[-1])}: {angka(tot['nilai'].iloc[-1], 0)} "
                      f"(rentang {angka(tot['bawah'].iloc[-1], 0)}–{angka(tot['atas'].iloc[-1], 0)}) dibanding {angka(h['nilai'].iloc[-1], 0)} pada {int(h['tahun'].iloc[-1])}.")

    # usulan: wilayah fasilitas rendah dan keluhan tinggi
    kon = "Persentase Penduduk dengan Keluhan Kesehatan"
    tp = a.tipologi(df, thn, kon)
    if len(tp):
        rendah = model["kl"][model["kl"]["label"] == "Fasilitas Rendah"]["kabupaten_kota"]
        prio = tp[tp["kabupaten_kota"].isin(rendah) & (tp["kelompok"] == "Fasilitas di bawah median, kondisi di atas median")].sort_values("kondisi", ascending=False)
        if len(prio):
            usul.append("Telaah lebih dulu wilayah yang berklaster Fasilitas Rendah dan keluhan kesehatannya di atas median: "
                        + ", ".join(f"{_h.escape(r.kabupaten_kota)} ({angka(r.kondisi, 1)}%)" for r in prio.head(5).itertuples())
                        + ". Daftar ini bahan prioritas untuk dicek ke Dinas Kesehatan, bukan kesimpulan.")
    usul.append("Bandingkan wilayah dengan rasio per 100 ribu penduduk, bukan jumlah unit; jumlah unit membuat wilayah besar otomatis tampak unggul.")
    usul.append("Perluas pengamatan: tenaga kesehatan 2017–2018 dan paramedis 2023 belum lengkap, rumah sakit pemerintah dan swasta per wilayah belum ada, "
                "dan posyandu lebih tepat dibagi jumlah balita daripada penduduk total.")
    usul.append("Perbarui proyeksi tiap ada data tahun baru dan pakai sebagai skenario dasar, bukan target.")
    if P.get("tanpa_penduduk"):
        usul.append("Periksa penulisan nama wilayah di pdd_penduduk: " + ", ".join(_h.escape(x) for x in P["tanpa_penduduk"][:6]) + " tidak punya padanan sehingga rasionya kosong.")
    return dict(data=data_l, tafsiran=tafsir, usulan=usul)


def render_temuan(S, D):
    P = d.paket()
    if P["mode"] != "fasilitas":
        return _tanpa_penduduk("temuan")
    html(_GAYA)
    t = kumpulkan_temuan(P)
    with st.container(key="card-kf-temuan"):
        kepala_kartu("Temuan card Fasilitas", f"dihitung ulang dari data · {THN_DASAR}")
        html(_butir("DATA", t["data"]) + _butir("TAFSIRAN", t["tafsiran"]) + _butir("USULAN", t["usulan"]))
        html('<div class="catatan">DATA = angka dari hasil hitung. TAFSIRAN = pembacaan atas angka itu dan belum tentu menjelaskan sebab. '
             'USULAN = saran tindak lanjut untuk dipertimbangkan.</div>')


def render_semua(S, D, tipe):
    """Hook Spek.proyeksi: urutan tampil sebelum Drill down."""
    render_proyeksi(S, D, tipe)
    st.write("")
    html('<div class="jangkar" id="pertemuan"></div>')
    render_pertemuan(S, D)
    st.write("")
    html('<div class="jangkar" id="whatif-unit"></div>')
    render_whatif_unit(S, D)
    st.write("")
    html('<div class="jangkar" id="temuan"></div>')
    render_temuan(S, D)
