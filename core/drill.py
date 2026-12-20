"""
Drill down umum untuk semua topik, mengikuti contoh dari dosen:
  Tingkat 1  Jawa Timur : batang per klaster                      -> klik batang
  Tingkat 2  Klaster    : batang tiap wilayah dalam klaster itu   -> klik batang
  Tingkat 3  Wilayah    : kartu ringkas + perbandingan semua indikator dengan Jawa Timur -> klik batang
  Tingkat 4  Indikator  : tren tahunan wilayah vs Jawa Timur, rincian kelompok (mis. jenis kelamin), dan rincian khusus topik
Turun tingkat dengan klik batang grafik. Naik tingkat lewat jejak (breadcrumb) atau tombol "Kembali".
"""
import html as _h

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.format import angka, hover_nilai, nilai_rata, nilai_satuan
from core.grafik import margin_kanan, terang
from core.theme import AKSEN
from core.ui import kaki_sumber, html, kepala_kartu, kpi, pill

NAMA_TINGKAT = ["Jawa Timur", "Klaster", "Wilayah", "Indikator"]
JATIM = "Jawa Timur"


def _klik(event):
    try:
        pts = event.selection.points
    except AttributeError:
        pts = (event or {}).get("selection", {}).get("points", [])
    if not pts:
        return None
    v = pts[0].get("customdata")
    return v[0] if isinstance(v, (list, tuple)) and v else v


def _ref(D, ind, thn, kel, cur):
    """Nilai acuan Jawa Timur: baris provinsi bila ada, kalau tidak rata-rata wilayah."""
    p = D.prov[(D.prov["indikator"] == ind) & (D.prov["tahun"] == thn)]
    if kel:
        p = p[p["kelompok"] == kel]
    p = p["nilai"].dropna()
    return (float(p.iloc[0]), "Jawa Timur") if len(p) else (float(cur["nilai"].mean()), "rata-rata wilayah")


def _prov_serie(D, ind, kel):
    p = D.prov[D.prov["indikator"] == ind]
    if kel:
        p = p[p["kelompok"] == kel]
    p = p.dropna(subset=["nilai"]).sort_values("tahun")
    if len(p):
        return p["tahun"].astype(int), p["nilai"]
    w = D.df[D.df["indikator"] == ind]
    if kel:
        w = w[w["kelompok"] == kel]
    g = w.groupby("tahun")["nilai"].mean().dropna()
    return g.index.astype(int), g.values


def render_drill(S, D, ind: str, thn: int, kel, sat: str):
    ss = st.session_state
    k = S.kunci
    sig = (ind, kel)
    if ss.get(f"{k}_dd_sig") != sig:
        ss[f"{k}_dd_sig"] = sig
        ss[f"{k}_dd_jalur"] = []
        ss[f"{k}_dd_n"] = ss.get(f"{k}_dd_n", 0) + 1
    jalur = ss.setdefault(f"{k}_dd_jalur", [])
    n = ss.setdefault(f"{k}_dd_n", 0)

    def naik(j):
        ss[f"{k}_dd_jalur"] = j
        ss[f"{k}_dd_n"] = n + 1
        st.rerun()

    cur = D.df[(D.df["indikator"] == ind) & (D.df["tahun"] == thn)]
    if kel:
        cur = cur[cur["kelompok"] == kel]
    cur = cur.merge(D.kl[["kabupaten_kota", "label"]], on="kabupaten_kota", how="left").dropna(subset=["nilai"]).copy()
    cur["label"] = cur["label"].fillna("Belum diklaster")
    warna = {**S.warna_label, "Belum diklaster": "#9AA0A6"}
    urut = [x for x in S.urut_label + ["Belum diklaster"] if x in set(cur["label"])]

    with st.container(key="card-drill"):
        try:
            kepala_kartu("Drill down wilayah", f"{ind} · {thn}" + (f" · {kel}" if kel else ""))
            if cur.empty:
                html('<div class="catatan">Tidak ada data pada indikator dan tahun ini.</div>')
                return
            ref, ref_nama = _ref(D, ind, thn, kel, cur)

            # ---------------------------------------------------- jejak + tombol kembali
            nama = [JATIM] + [(j if i < 2 else j) for i, j in enumerate(jalur)]
            kolom = st.columns(len(nama) + 1, gap="small")
            for i, label in enumerate(nama):
                teks = label if len(label) <= 26 else label[:24] + "…"
                if kolom[i].button(teks, key=f"{k}_crumb_{n}_{i}", disabled=i == len(nama) - 1, width="stretch"):
                    naik(jalur[:i])
            if jalur and kolom[len(nama)].button("← Kembali", key=f"{k}_back_{n}", width="stretch"):
                naik(jalur[:-1])
            tingkat = len(jalur) + 1
            petunjuk = "klik batang grafik untuk masuk lebih dalam" if tingkat < 4 else "rincian akhir, pakai jejak di atas untuk kembali"
            nama_tingkat = NAMA_TINGKAT
            html(f'<div class="crumb">Tingkat <b>{tingkat}</b> dari 4 · {nama_tingkat[tingkat - 1]} · {petunjuk}</div>')

            # ---------------------------------------------------- tingkat 1: klaster
            if tingkat == 1:
                g = cur.groupby("label")["nilai"].agg(["mean", "count"]).reindex(urut)
                fig = go.Figure(go.Bar(
                    x=list(g.index), y=g["mean"].values, marker_color=[warna[x] for x in g.index], marker_cornerradius=9,
                    text=[f"{nilai_rata(v, sat)}  ({int(c)})" for v, c in zip(g["mean"], g["count"])],
                    textposition="outside", cliponaxis=False, customdata=[[x] for x in g.index],
                    hovertemplate="%{customdata[0]}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
                fig.add_hline(y=ref, line_dash="dash", line_color="#12312E", line_width=1.5,
                              annotation_text=f"{ref_nama}: {nilai_rata(ref, sat)}", annotation_position="top right",
                              annotation_font_size=11)
                terang(fig, 320)
                fig.update_layout(showlegend=False, margin=dict(l=4, r=4, t=26, b=4))
                fig.update_xaxes(showgrid=False, type="category", tickangle=0)
                ev = st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, on_select="rerun",
                                     selection_mode="points", key=f"{k}_dd_c1_{n}")
                html('<div class="catatan">Angka dalam kurung = jumlah wilayah. Garis putus-putus = acuan Jawa Timur.</div>')
                pil = _klik(ev)
                if pil in urut:
                    naik([pil])

            # ---------------------------------------------------- tingkat 2: wilayah dalam klaster
            elif tingkat == 2:
                sub = cur[cur["label"] == jalur[0]].sort_values("nilai")
                fig = go.Figure(go.Bar(
                    x=sub["nilai"], y=sub["kabupaten_kota"], orientation="h", marker_color=warna.get(jalur[0], AKSEN),
                    marker_cornerradius=5, text=[nilai_satuan(v, sat) for v in sub["nilai"]], textposition="outside",
                    cliponaxis=False, customdata=[[x] for x in sub["kabupaten_kota"]],
                    hovertemplate="%{customdata[0]}<br>" + hover_nilai(sat, "x") + "<extra></extra>"))
                fig.add_vline(x=ref, line_dash="dash", line_color="#12312E", line_width=1.5)
                terang(fig, max(240, 28 * len(sub) + 60))
                fig.update_layout(showlegend=False, margin=dict(l=4, r=margin_kanan([nilai_satuan(v, sat) for v in sub["nilai"]], 70), t=10, b=4), bargap=0.25)
                fig.update_yaxes(title_text=None, showgrid=False, categoryorder="array", categoryarray=sub["kabupaten_kota"].tolist())
                ev = st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, on_select="rerun",
                                     selection_mode="points", key=f"{k}_dd_c2_{n}")
                html(f'<div class="catatan">Klaster {_h.escape(jalur[0])}, {len(sub)} wilayah. '
                     f'Garis putus-putus = {ref_nama} ({nilai_rata(ref, sat)}).</div>')
                pil = _klik(ev)
                if pil in sub["kabupaten_kota"].tolist():
                    naik(jalur + [pil])

            # ---------------------------------------------------- tingkat 3: detail wilayah
            elif tingkat == 3:
                _detail_wilayah(S, D, cur, jalur, ind, thn, kel, sat, ref, ref_nama, k, n, naik)

            # ---------------------------------------------------- tingkat 4: detail indikator
            else:
                _detail_indikator(S, D, jalur, thn, kel, k)


        finally:
            kaki_sumber(S, D, ind, thn)
def _detail_wilayah(S, D, cur, jalur, ind, thn, kel, sat, ref, ref_nama, k, n, naik):
    wilayah = jalur[1]
    r = cur[cur["kabupaten_kota"] == wilayah]
    if r.empty:
        st.warning(f"{wilayah} tidak punya data pada indikator, tahun, dan kelompok ini.")
        return
    r = r.iloc[0]
    rank = int(cur["nilai"].rank(ascending=False, method="min")[r.name])
    selisih = r["nilai"] - ref
    chip = (("▲ " if selisih >= 0 else "▼ ") + angka(abs(selisih), 2), "naik" if selisih >= 0 else "turun")
    kl_row = D.kl[D.kl["kabupaten_kota"] == wilayah]
    sebelumnya = ""
    if len(kl_row) and "label_prev" in kl_row.columns and pd.notna(kl_row.iloc[0].get("label_prev")):
        sebelumnya = f"klaster {S.tahun_prev}: {kl_row.iloc[0]['label_prev']}"
    html(f'<div style="font-size:19px;font-weight:600;margin:4px 0 10px">{_h.escape(wilayah)}</div>')
    a, b, c = st.columns(3, gap="small")
    with a:
        kpi("Klaster", _h.escape(str(r["label"])), sebelumnya or f"{r['tipe']}", putih=True, jeda=0.0)
    with b:
        kpi(ind if len(ind) <= 32 else ind[:30] + "…", nilai_satuan(r["nilai"], sat), f"{ref_nama} {nilai_rata(ref, sat)}", chip, jeda=0.08)
    with c:
        kpi("Peringkat", f"{rank}", f"dari {len(cur)} wilayah", jeda=0.16)

    # semua indikator sesuai satuan yang sama: wilayah vs Jawa Timur
    w = D.df[(D.df["kabupaten_kota"] == wilayah) & (D.df["tahun"] == thn) & (D.df["satuan"] == sat)]
    p = D.prov[(D.prov["tahun"] == thn) & (D.prov["satuan"] == sat)]
    if kel:
        w, p = w[w["kelompok"] == kel], p[p["kelompok"] == kel]
    w = w.dropna(subset=["nilai"])
    if w.empty:
        return
    urut_ind = [i for i in D.daftar if i in set(w["indikator"])]
    w = w.set_index("indikator").reindex(urut_ind)
    sem = D.df[(D.df["tahun"] == thn) & (D.df["satuan"] == sat)]
    if kel:
        sem = sem[sem["kelompok"] == kel]
    pj = p.set_index("indikator")["nilai"].reindex(urut_ind)
    if pj.isna().all():
        pj = sem.groupby("indikator")["nilai"].mean().reindex(urut_ind)
        nama_pembanding = "Rata-rata wilayah"
    else:
        nama_pembanding = "Jawa Timur"
    fig = go.Figure()
    fig.add_trace(go.Bar(y=urut_ind, x=w["nilai"].values, name=wilayah, orientation="h", marker_color=AKSEN,
                         marker_cornerradius=4, customdata=[[x] for x in urut_ind],
                         hovertemplate="%{customdata[0]}<br>" + wilayah + ": " + hover_nilai(sat, "x") + "<extra></extra>"))
    fig.add_trace(go.Bar(y=urut_ind, x=pj.values, name=nama_pembanding, orientation="h", marker_color="#A9B7C6",
                         marker_cornerradius=4, customdata=[[x] for x in urut_ind],
                         hovertemplate="%{customdata[0]}<br>" + nama_pembanding + ": " + hover_nilai(sat, "x") + "<extra></extra>"))
    terang(fig, max(260, 46 * len(urut_ind) + 90))
    fig.update_layout(barmode="group", bargap=0.3, legend=dict(orientation="h", y=1.08, x=0), margin=dict(l=4, r=10, t=30, b=4))
    fig.update_yaxes(title_text=None, showgrid=False, autorange="reversed")
    st.write("")
    html(f'<div class="catatan" style="margin:0 0 4px"><b>Perbandingan semua indikator ({_h.escape(sat)})</b> · {thn}. '
         'Klik batang untuk melihat rincian indikator.</div>')
    ev = st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, on_select="rerun",
                         selection_mode="points", key=f"{k}_dd_c3_{n}")
    pil = _klik(ev)
    if pil in urut_ind:
        naik(jalur + [pil])


def _detail_indikator(S, D, jalur, thn, kel, k):
    wilayah, ind = jalur[1], jalur[2]
    sub = D.df[D.df["indikator"] == ind]
    sat = sub["satuan"].iloc[0] if len(sub) else ""
    html(f'<div style="font-size:19px;font-weight:600;margin:4px 0 2px">{_h.escape(ind)}</div>'
         f'<div class="catatan" style="margin:0 0 10px">{_h.escape(wilayah)} dibandingkan dengan Jawa Timur</div>')
    kiri, kanan = st.columns([1.15, 1], gap="medium")
    with kiri:
        w = sub[sub["kabupaten_kota"] == wilayah]
        if kel:
            w = w[w["kelompok"] == kel]
        w = w.dropna(subset=["nilai"]).sort_values("tahun")
        ty, tv = _prov_serie(D, ind, kel)
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[str(int(t)) for t in ty], y=list(tv), mode="lines+markers", name="Jawa Timur",
                                 line=dict(color="#9BB8B2", width=2, dash="dash"), marker=dict(size=6)))
        fig.add_trace(go.Scatter(x=w["tahun"].astype(int).astype(str), y=w["nilai"], mode="lines+markers", name=wilayah,
                                 line=dict(color=AKSEN, width=3), marker=dict(size=8), connectgaps=False,
                                 hovertemplate="%{x}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
        if D.prak is not None:
            pr = D.prak[(D.prak["indikator"] == ind) & (D.prak["kabupaten_kota"] == wilayah)].sort_values("tahun")
            if len(pr):
                fig.add_trace(go.Scatter(x=pr["tahun"].astype(int).astype(str), y=pr["nilai"], mode="lines+markers",
                                         name="Prakiraan", line=dict(color="#7C5CD6", width=2.5, dash="dot"),
                                         marker=dict(size=7, symbol="diamond")))
        terang(fig, 320)
        fig.update_layout(legend=dict(orientation="h", y=1.14, x=0), margin=dict(l=4, r=8, t=30, b=4))
        fig.update_xaxes(type="category", showgrid=False)
        st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"{k}_dd_tren_{wilayah}_{ind}")
        if D.prak is not None and ind in set(D.prak["indikator"]):
            html('<div class="catatan">Garis putus-putus ungu = prakiraan dari dashboard tim Infrastruktur, bukan data hasil pengukuran.</div>')
    with kanan:
        kel_ada = sorted(sub["kelompok"].dropna().unique()) if D.ada_kelompok else []
        kel_ada = [x for x in kel_ada if x]
        w2 = sub[(sub["kabupaten_kota"] == wilayah) & (sub["tahun"] == thn)].dropna(subset=["nilai"])
        if len(kel_ada) > 1 and len(w2):
            p2 = D.prov[(D.prov["indikator"] == ind) & (D.prov["tahun"] == thn)]
            urut_k = [x for x in ["Total", "Laki-laki", "Perempuan"] if x in kel_ada] or kel_ada
            vw = [w2[w2["kelompok"] == x]["nilai"].mean() for x in urut_k]
            vp = [p2[p2["kelompok"] == x]["nilai"].mean() for x in urut_k]
            fk = go.Figure()
            fk.add_trace(go.Bar(x=urut_k, y=vw, name=wilayah, marker_color=AKSEN, marker_cornerradius=7,
                                text=[nilai_rata(v, sat) for v in vw], textposition="outside"))
            if not pd.isna(vp).all():
                fk.add_trace(go.Bar(x=urut_k, y=vp, name="Jawa Timur", marker_color="#A9B7C6", marker_cornerradius=7,
                                    text=[nilai_rata(v, sat) for v in vp], textposition="outside"))
            terang(fk, 320)
            fk.update_layout(barmode="group", legend=dict(orientation="h", y=1.14, x=0), margin=dict(l=4, r=8, t=30, b=4))
            fk.update_xaxes(showgrid=False)
            st.markdown(f"**Menurut kelompok · {thn}**")
            st.plotly_chart(fk, width="stretch", config={"displayModeBar": False}, key=f"{k}_dd_kel_{wilayah}_{ind}")
        else:
            nilai = w2["nilai"].mean() if len(w2) else None
            html(f'<div class="catatan" style="margin-top:12px">Rincian per kelompok tidak tersedia untuk indikator ini. '
                 f'Nilai {thn}: <b>{nilai_satuan(nilai, sat)}</b>.</div>')
    if S.rincian:
        st.write("")
        S.rincian(S, D, wilayah, thn, kel, k)
