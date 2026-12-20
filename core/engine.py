"""
Mesin dashboard topik. Satu topik cukup mendefinisikan sebuah `Spek` (data, label klaster, warna, indikator klaster,
catatan metode); tampilannya sama di semua topik:
  filter -> ringkasan + tren -> klaster -> peringkat -> sebaran + insight -> drill down -> what-if -> daftar wilayah

Bentuk data yang diminta dari Spek.muat():  (df, kl, prakiraan)
  df  : kabupaten_kota, tahun, indikator, nilai, satuan, kelompok (boleh kosong)   (baris "Jawa Timur" = acuan provinsi)
  kl  : kabupaten_kota, label, + kolom-kolom indikator klaster (kunci Spek.fitur); boleh ada kolom label_prev
  prakiraan : None, atau DataFrame kabupaten_kota, tahun, indikator, nilai
"""
import html as _h
from dataclasses import dataclass
from types import SimpleNamespace
from typing import Callable, Optional

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

from core.db import tes_koneksi
from core.drill import render_drill
from core.peta import render_peta
from core.insight import buat_insight
from core.format import angka, hover_nilai, nilai_rata, nilai_satuan
from core.grafik import TEKS, margin_kanan, terang
from core.theme import AKSEN, KARTU, seksi
from core.topik_ui import jangkar, nav_topik, sampul_topik, tema_topik
from core.ui import campur_putih, ctile, html, kaki_sumber, kepala_kartu, kpi, pill
from core.whatif_umum import render_whatif

MENU = [("Ringkasan", "ringkasan"), ("Tren", "tren"), ("Klaster", "klaster"), ("Peta", "peta"), ("Drill down", "drilldown"),
        ("What-if", "whatif"), ("Data", "data")]
JATIM = "Jawa Timur"


def menu_topik(S):
    """Menu atas; topik yang punya bagian proyeksi mendapat tautan \"Proyeksi\" sebelum Drill down."""
    m = list(MENU)
    if not S.tampil_tile_klaster:
        m.remove(("Klaster", "klaster"))
    if S.proyeksi:
        m.insert(m.index(("Drill down", "drilldown")), ("Proyeksi", "proyeksi"))
    return m


@dataclass
class Spek:
    kartu: dict
    kunci: str                      # awalan kunci widget (unik per subtopik)
    muat: Callable                  # -> (df, kl, prakiraan)
    urut_label: list
    warna_label: dict
    fitur: dict                     # kolom klaster -> nama tampil, mis. {"keluhan": "Keluhan kesehatan (%)"}
    catatan_metode: str
    tahun_klaster: str = ""
    tahun_prev: str = ""
    daftar_indikator: Optional[Callable] = None
    catatan_tren: Optional[Callable] = None        # (indikator, satuan) -> teks atau None
    catatan_insight: Optional[Callable] = None
    catatan_whatif: str = ""
    rincian: Optional[Callable] = None             # (S, D, wilayah, tahun, kelompok, kunci) -> menggambar tambahan di tingkat 4
    nama_kelompok: str = "Jenis kelamin"
    ket_tanpa_data: str = "sumber tidak memuat nilai"
    judul_sebaran: str = "Sebaran klaster"
    ket_sebaran: str = ""
    kategori: Optional[dict] = None                # {"Nama kategori": [indikator, ...]}; None = dropdown tunggal
    tren_garis: bool = False                       # True: kartu "Tren per tahun" berupa line chart (bukan batang)
    proyeksi: Optional[Callable] = None            # (S, D, tipe) -> menggambar bagian "Proyeksi"; None = tidak ada bagian itu
    tampil_tile_klaster: bool = True               # deretan kartu "Klaster ..." + "Tanpa data" (dan menu Klaster)
    tampil_rata_klaster: bool = True               # kartu "Rata-rata per klaster"
    gaya_klaster: bool = False                     # True: peta memakai warna klaster + tebal tipis nilai; peringkat bisa diurut menurut klaster
    sumber_kartu: Optional[Callable] = None        # (D, indikator, tahun, jenis) -> teks sumber untuk kaki tiap kotak; None = tanpa baris sumber
    hover_semua: bool = False                      # True: kursor di peta menampilkan nilai SEMUA indikator wilayah itu (tahun terpilih)
    tampil_sebaran: bool = True                    # kartu sebaran klaster (scatter); bila False, Insight tampil selebar halaman


def _b(x):
    return f"<b>{_h.escape(str(x))}</b>"


def cek_db():
    ok, pesan = tes_koneksi()
    if not ok:
        st.error("Dashboard belum bisa terhubung ke database MySQL. Pastikan MySQL menyala, lalu cek file `.env` "
                 "(lihat README).")
        st.code(pesan)
        if "1049" in pesan:
            st.warning("Database belum dibuat di MySQL. Impor panorama-jatim.sql versi terbaru (sudah memuat CREATE DATABASE), "
                "atau jalankan `python database/muat_data.py` (membuat database otomatis).")
        st.stop()


def siapkan(S: Spek):
    """Muat data dan pisahkan baris provinsi (acuan) dari baris kabupaten/kota."""
    df, kl, prak = S.muat()
    df = df.copy()
    df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    df["tahun"] = df["tahun"].astype(int)
    if "kelompok" not in df:
        df["kelompok"] = None
    prov = df[df["kabupaten_kota"] == JATIM].copy()
    df = df[df["kabupaten_kota"] != JATIM].copy()
    df["tipe"] = df["kabupaten_kota"].str.startswith("Kota").map({True: "Kota", False: "Kabupaten"})
    daftar = S.daftar_indikator(df) if S.daftar_indikator else sorted(df["indikator"].unique())
    daftar = [i for i in daftar if i in set(df["indikator"])]
    return SimpleNamespace(
        df=df, prov=prov, kl=kl, prak=prak, daftar=daftar,
        satuan=df.drop_duplicates("indikator").set_index("indikator")["satuan"].to_dict(),
        ada_kelompok=df["kelompok"].notna().any())


def angka_sampul(D):
    return [(str(len(D.kl)), "Kabupaten/Kota"), (str(len(D.daftar)), "Indikator"),
            (f"{int(D.df['tahun'].min())}–{int(D.df['tahun'].max())}", "Rentang tahun")]


def halaman(S: Spek):
    """Halaman penuh untuk topik dengan satu dashboard."""
    tema_topik(S.kartu)
    nav_topik(menu_topik(S))
    cek_db()
    D = siapkan(S)
    sampul_topik(S.kartu, angka_sampul(D))
    isi(S, D)


def pilih_indikator(k: str, kat_map: dict, D) -> str:
    """Dropdown bertingkat: tombol menampilkan indikator terpilih; di dalamnya hanya kategori (sub menu) yang tampil awal,
    isi kategori terbuka saat diklik."""
    kunci = f"{k}_indsel"
    semua = [i for v in kat_map.values() for i in v]
    if st.session_state.get(kunci) not in semua:
        st.session_state[kunci] = semua[0]
    kini = st.session_state[kunci]
    html('<div class="lbl-filter">Indikator</div>')
    with st.container(key=f"{k}_indpop"):
        with st.popover(f"{kini} ({D.satuan[kini]})", use_container_width=True):
            for nama, isi in kat_map.items():
                with st.expander(nama, expanded=False):
                    for j, i in enumerate(isi):
                        if st.button(f"{i} ({D.satuan[i]})", key=f"{k}_indbtn_{nama}_{j}", use_container_width=True,
                                     type="primary" if i == kini else "secondary"):
                            st.session_state[kunci] = i
                            st.rerun()
    return st.session_state[kunci]


def kategori_tersedia(S: Spek, D) -> dict:
    """Kategori -> indikator yang benar-benar ada di data. Indikator yang belum didaftarkan masuk 'Lainnya'."""
    if not S.kategori:
        return {}
    ada = set(D.daftar)
    hasil = {n: [i for i in isi if i in ada] for n, isi in S.kategori.items()}
    sisa = [i for i in D.daftar if not any(i in v for v in hasil.values())]
    if sisa:
        hasil["Lainnya"] = sisa
    return {n: v for n, v in hasil.items() if v}


def isi(S: Spek, D):
    df, kl, k = D.df, D.kl, S.kunci
    warna = {**S.warna_label, "Belum diklaster": "#9AA0A6"}
    urut = S.urut_label

    # ================================================================ filter
    kat_map = kategori_tersedia(S, D)
    with st.container(key="card-filter"):
        cs = st.columns([1.8, 2.3, 0.9, 1.1] if D.ada_kelompok else [1.55, 2.4, 1])
        tipe = cs[0].radio("Tipe wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key=f"{k}_tipe")
        with cs[1]:
            if kat_map:
                ind = pilih_indikator(k, kat_map, D)
            else:
                ind = st.selectbox("Indikator", D.daftar, format_func=lambda i: f"{i} ({D.satuan[i]})", key=f"{k}_ind")
        ada_tahun = sorted(df[(df["indikator"] == ind) & df["nilai"].notna()]["tahun"].unique(), reverse=True)
        thn = cs[2].selectbox("Tahun", ada_tahun, key=f"{k}_thn")
        kel = None
        if D.ada_kelompok:
            opsi = df[(df["indikator"] == ind) & (df["tahun"] == thn) & df["nilai"].notna()]["kelompok"].dropna().unique()
            opsi = [x for x in ["Total", "Laki-laki", "Perempuan"] if x in opsi] or sorted(opsi)
            if opsi:
                kel = cs[3].selectbox(S.nama_kelompok, opsi, key=f"{k}_kel")
    sat = D.satuan[ind]

    sub = df[df["indikator"] == ind]
    if kel:
        sub = sub[sub["kelompok"] == kel]
    if tipe != "Semua":
        sub = sub[sub["tipe"] == tipe]
    cur = sub[sub["tahun"] == thn].merge(kl[["kabupaten_kota", "label"]], on="kabupaten_kota", how="left")
    cur["label"] = cur["label"].fillna("Belum diklaster")
    ada = cur.dropna(subset=["nilai"]).copy()
    if ada.empty:
        st.warning("Tidak ada data untuk pilihan filter ini.")
        st.stop()

    hi = ada.loc[ada["nilai"].idxmax()]
    lo = ada.loc[ada["nilai"].idxmin()]
    rata_tahun = sub.groupby("tahun")["nilai"].mean().dropna()
    rata_kini = ada["nilai"].mean()
    sebelum = rata_tahun[rata_tahun.index < thn]
    chip, sub_rata = None, "rata-rata wilayah"
    if len(sebelum):
        t0, v0 = int(sebelum.index[-1]), sebelum.iloc[-1]
        if v0:
            persen = (rata_kini - v0) / v0 * 100
            chip = (("▲ " if persen >= 0 else "▼ ") + angka(abs(persen), 1) + "%", "naik" if persen >= 0 else "turun")
            sub_rata = f"dibanding {t0}"

    st.write("")
    jangkar("ringkasan")
    # ================================================================ ringkasan + tren
    kiri, kanan = st.columns([1.4, 1], gap="medium")
    with kiri:
        a, b = st.columns(2, gap="small")
        with a:
            kpi("Rata-rata", nilai_rata(rata_kini, sat), sub_rata, chip, putih=True, jeda=0.0)
        with b:
            kpi("Tertinggi", nilai_satuan(hi["nilai"], sat), _h.escape(hi["kabupaten_kota"]), jeda=0.08)
        a, b = st.columns(2, gap="small")
        with a:
            kpi("Terendah", nilai_satuan(lo["nilai"], sat), _h.escape(lo["kabupaten_kota"]), jeda=0.16)
        with b:
            kpi("Wilayah dengan data", f"{len(ada)}", f"dari {len(cur)} wilayah pada filter ini", jeda=0.24)
        kaki_sumber(S, D, ind, thn)
    with kanan:
        jangkar("tren")
        with st.container(key="card-tren"):
            kepala_kartu("Tren per tahun", "rata-rata menurut filter")
            wil = st.selectbox("Bandingkan dengan satu wilayah", ["(tanpa wilayah)"] + sorted(sub["kabupaten_kota"].unique()),
                               label_visibility="collapsed", key=f"{k}_wil")
            nama_rata = "Rata-rata" if tipe == "Semua" else f"Rata-rata {tipe.lower()}"
            tahun_str = rata_tahun.index.astype(int).astype(str)
            ft = go.Figure()
            if S.tren_garis:
                # line chart: tahun terpilih diberi titik lebih besar dan lebih gelap
                ft.add_trace(go.Scatter(
                    x=tahun_str, y=rata_tahun.values, mode="lines+markers", name=nama_rata, line=dict(color=AKSEN, width=3),
                    marker=dict(size=[12 if int(t) == int(thn) else 7 for t in rata_tahun.index],
                                color=["#12312E" if int(t) == int(thn) else AKSEN for t in rata_tahun.index]),
                    hovertemplate="%{x}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
            else:
                warna_bar = [AKSEN if int(t) == int(thn) else "#A7D8CE" for t in rata_tahun.index]
                ft.add_trace(go.Bar(x=tahun_str, y=rata_tahun.values, marker_color=warna_bar,
                                    marker_cornerradius=7, name=nama_rata,
                                    hovertemplate="%{x}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
            if wil != "(tanpa wilayah)":
                w = sub[sub["kabupaten_kota"] == wil].sort_values("tahun")
                ft.add_trace(go.Scatter(x=w["tahun"].astype(int).astype(str), y=w["nilai"], mode="lines+markers", name=wil,
                                        line=dict(color="#FB923C", width=3), connectgaps=False,
                                        hovertemplate="%{x}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
            if D.prak is not None and ind in set(D.prak["indikator"]):
                pr = D.prak[(D.prak["indikator"] == ind) & (D.prak["kabupaten_kota"] != JATIM)]   # baris Jawa Timur bukan wilayah
                if tipe != "Semua":
                    pr = pr[pr["kabupaten_kota"].str.startswith("Kota") == (tipe == "Kota")]
                pr = (pr[pr["kabupaten_kota"] == wil] if wil != "(tanpa wilayah)" else pr).groupby("tahun")["nilai"].mean()
                if len(pr):
                    px_, py_ = list(pr.index.astype(int).astype(str)), list(pr.values)
                    if S.tren_garis:                      # sambungkan garis prakiraan dengan titik data terakhir
                        seri = (w if wil != "(tanpa wilayah)" else None)
                        if seri is not None and len(seri.dropna(subset=["nilai"])):
                            seri = seri.dropna(subset=["nilai"]).iloc[-1]
                            px_, py_ = [str(int(seri["tahun"]))] + px_, [seri["nilai"]] + py_
                        elif seri is None and len(rata_tahun):
                            px_, py_ = [str(int(rata_tahun.index[-1]))] + px_, [rata_tahun.iloc[-1]] + py_
                    ft.add_trace(go.Scatter(x=px_, y=py_, mode="lines+markers",
                                            name="Prakiraan", line=dict(color="#7C5CD6", width=2.5, dash="dot"),
                                            marker=dict(size=7, symbol="diamond")))
            terang(ft, 236)
            ft.update_layout(showlegend=True, legend=dict(orientation="h", y=1.14, x=0))
            ft.update_xaxes(type="category", showgrid=False)
            st.plotly_chart(ft, width="stretch", config={"displayModeBar": False})
            cat = S.catatan_tren(ind, sat) if S.catatan_tren else None
            if cat:
                html(f'<div class="catatan">{cat}</div>')
            kaki_sumber(S, D, ind, None)

    # ================================================================ ringkasan klaster
    per_k = ada.groupby("label")["nilai"].mean()
    if S.tampil_tile_klaster:
        st.write("")
        jangkar("klaster")
        st.write("")
        cols = st.columns(len(urut) + 1, gap="small")
        for i, lab in enumerate(urut):
            n = int((ada["label"] == lab).sum())
            with cols[i]:
                ctile(f"Klaster {lab}", str(n), f"rata-rata {nilai_rata(per_k.get(lab), sat)}" if n else "tidak ada wilayah",
                      campur_putih(warna[lab], 0.35), jeda=0.1 * i, satuan="wilayah")
        with cols[len(urut)]:
            ctile("Tanpa data", str(len(cur) - len(ada)), S.ket_tanpa_data, "#FBBF24", jeda=0.3, satuan="wilayah")

    # ================================================================ peta sebaran
    st.write("")
    jangkar("peta")
    info = None
    if S.hover_semua:                                 # nilai semua indikator per wilayah pada tahun terpilih, untuk tooltip peta
        sem = df[df["tahun"] == thn]
        if kel and "kelompok" in sem.columns:
            sem = sem[sem["kelompok"] == kel]
        info = {}
        for nama, g in sem.groupby("kabupaten_kota"):
            nil = g.dropna(subset=["nilai"]).drop_duplicates("indikator", keep="last").set_index("indikator")["nilai"]
            info[nama] = [(i, D.satuan[i], nil.get(i)) for i in D.daftar]
    sumber_peta = S.sumber_kartu(D, ind, thn, "gabungan") if S.sumber_kartu else None
    render_peta(k, cur, ind, thn, sat, warna, urut, kel, warna_klaster_nilai=S.gaya_klaster, info=info, sumber=sumber_peta)

    # ================================================================ peringkat + donut + per klaster
    tinggi_p = max(520, 24 * len(ada) + 70)           # tinggi grafik peringkat; dua kartu di kanan membagi tinggi yang sama
    tinggi_k = max(250, (tinggi_p - 78) // 2) if S.tampil_rata_klaster else tinggi_p - 4
    kiri, kanan = st.columns([1.4, 1], gap="medium")
    with kiri:
        with st.container(key="card-peringkat"):
            urut_klaster = False
            if S.gaya_klaster:
                urut_klaster = st.radio("Urutkan menurut", ["Nilai", "Klaster"], index=1, horizontal=True, key=f"{k}_urut_peringkat") == "Klaster"
            kepala_kartu("Wilayah per klaster" if urut_klaster else "Peringkat wilayah",
                         f"tahun {thn} · " + ("dikelompokkan menurut klaster, lalu urut nilai" if urut_klaster else "urut nilai, warna = klaster"))
            if urut_klaster:
                peringkat_klaster = {lab: i for i, lab in enumerate(urut + ["Belum diklaster"])}
                plot = ada.assign(_r=ada["label"].map(peringkat_klaster)).sort_values(["_r", "nilai"], ascending=[False, True])
            else:
                plot = ada.sort_values("nilai")
            fr = px.bar(plot, x="nilai", y="kabupaten_kota", orientation="h", color="label", color_discrete_map=warna,
                        custom_data=["label"], category_orders={"label": urut + ["Belum diklaster"]},
                        text=[nilai_satuan(v, sat) for v in plot["nilai"]])
            fr.update_traces(hovertemplate="%{y}<br>" + hover_nilai(sat, "x") + "<br>Klaster: %{customdata[0]}<extra></extra>",
                             textposition="outside", cliponaxis=False, textfont=dict(color=TEKS, size=11), marker_cornerradius=5)
            terang(fr, tinggi_p)
            fr.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.0, x=0, title_text=""),
                             margin=dict(l=4, r=margin_kanan([nilai_satuan(v, sat) for v in plot["nilai"]]), t=46, b=4), bargap=0.28)
            fr.update_yaxes(title_text=None, showgrid=False, categoryorder="array", categoryarray=plot["kabupaten_kota"].tolist())
            fr.update_xaxes(title_text=None, showgrid=True)
            st.plotly_chart(fr, width="stretch", config={"displayModeBar": False})
            kaki_sumber(S, D, ind, thn, "gabungan")
    with kanan:
        with st.container(key="card-donut"):
            kepala_kartu("Komposisi klaster", f"{len(kl)} kabupaten/kota")
            cnt = kl.groupby("label").size().reindex(urut).fillna(0)
            fd = go.Figure(go.Pie(labels=cnt.index, values=cnt.values, hole=0.68, sort=False,
                                  marker=dict(colors=[warna[x] for x in cnt.index], line=dict(color=KARTU, width=4)),
                                  textinfo="percent", textfont=dict(color="#FFFFFF", size=12),
                                  hovertemplate="%{label}<br>%{value} wilayah (%{percent})<extra></extra>"))
            terang(fd, tinggi_k)
            y0 = min(0.42, 96 / tinggi_k)                 # ruang bawah untuk legenda (bisa 2-3 baris); donat tidak lagi bersaing dengan legenda
            fd.update_layout(legend=dict(orientation="h", x=0.5, xanchor="center", y=0, yanchor="bottom", title_text=""),
                             annotations=[dict(text=f"<b>{int(cnt.sum())}</b><br>wilayah", x=0.5, y=(y0 + 1) / 2, showarrow=False,
                                               font=dict(size=20, color="#12312E"))])
            fd.update_traces(domain=dict(x=[0, 1], y=[y0, 1]))
            st.plotly_chart(fd, width="stretch", config={"displayModeBar": False})
            kaki_sumber(S, D, ind, thn, "klaster")
        if S.tampil_rata_klaster:
            with st.container(key="card-rata-klaster"):
                kepala_kartu("Rata-rata per klaster", f"tahun {thn}")
                pk = per_k.reindex(urut).dropna()
                fk = go.Figure(go.Bar(x=pk.index, y=pk.values, marker_color=[warna[x] for x in pk.index], marker_cornerradius=9,
                                      text=[nilai_rata(v, sat) for v in pk.values], textposition="outside",
                                      textfont=dict(color=TEKS), cliponaxis=False,
                                      hovertemplate="%{x}<br>" + hover_nilai(sat, "y") + "<extra></extra>"))
                terang(fk, tinggi_k)
                fk.update_layout(margin=dict(l=4, r=4, t=26, b=4))
                fk.update_xaxes(showgrid=False)
                fk.update_yaxes(showgrid=True, title_text=None)
                st.plotly_chart(fk, width="stretch", config={"displayModeBar": False})
                kaki_sumber(S, D, ind, thn, "gabungan")

    # ================================================================ sebaran klaster + insight
    def _kartu_insight():
        with st.container(key="card-insight"):
            sorot = wil if wil != "(tanpa wilayah)" else None
            kepala_kartu("Insight", f"tahun {thn}" + (f" · {kel}" if kel else "") + (f" · sorotan {sorot}" if sorot else ""))
            poin = buat_insight(ind, sat, thn, sub, ada, rata_tahun, per_k, urut, wil)
            cat = S.catatan_insight(ind, sat) if S.catatan_insight else None
            if cat:
                poin.append(cat)
            html('<ul class="insight-list">' + "".join(f"<li>{p}</li>" for p in poin) + "</ul>")
            if not sorot:
                html('<div class="catatan" style="margin-top:6px">Pilih satu wilayah di kartu Tren untuk menyorotnya di sini.</div>')
            kaki_sumber(S, D, ind, thn, "gabungan")
            with st.expander("Catatan data dan metode"):
                st.markdown(S.catatan_metode)
    if S.tampil_sebaran:
        kiri, kanan = st.columns([1.4, 1], gap="medium")
        fx, fy = list(S.fitur)[:2]
        with kiri:
            with st.container(key="card-sebaran"):
                kepala_kartu(S.judul_sebaran, S.ket_sebaran or f"klaster {S.tahun_klaster}")
                fs = px.scatter(kl, x=fx, y=fy, color="label", hover_name="kabupaten_kota", color_discrete_map=warna,
                                category_orders={"label": urut}, labels={fx: S.fitur[fx], fy: S.fitur[fy], "label": "Klaster"})
                fs.update_traces(marker=dict(size=11, opacity=0.9, line=dict(width=1.5, color=KARTU)))
                terang(fs, 380)
                fs.update_layout(legend=dict(orientation="h", y=1.1, x=0))
                st.plotly_chart(fs, width="stretch", config={"displayModeBar": False})
                kaki_sumber(S, D, ind, thn, "klaster")
        with kanan:
            _kartu_insight()
    else:
        _kartu_insight()

    # ================================================================ drill down + what-if
    st.write("")
    if S.proyeksi:
        jangkar("proyeksi")
        S.proyeksi(S, D, tipe)
        st.write("")
    jangkar("drilldown")
    render_drill(S, D, ind, thn, kel, sat)
    st.write("")
    jangkar("whatif")
    render_whatif(S, kl)

    # ================================================================ daftar wilayah
    st.write("")
    jangkar("data")
    with st.container(key="card-tabel"):
        kepala_kartu("Daftar wilayah", f"tahun {thn}" + (f" · {kel}" if kel else ""))
        f1, f2, f3 = st.columns([2.2, 1.2, 0.8], gap="small")
        pilih = f1.pills("Klaster", urut, selection_mode="multi", default=urut, label_visibility="collapsed", key=f"{k}_pills")
        cari = f2.text_input("Cari wilayah", placeholder="Cari wilayah…", label_visibility="collapsed", key=f"{k}_cari")
        tabel = cur.copy()
        tabel["peringkat"] = tabel["nilai"].rank(ascending=False, method="min")
        tabel = tabel[tabel["label"].isin(pilih or [])]
        if cari:
            tabel = tabel[tabel["kabupaten_kota"].str.contains(cari, case=False, na=False)]
        tabel = tabel.sort_values(["nilai", "kabupaten_kota"], ascending=[False, True], na_position="last")
        csv = tabel[["kabupaten_kota", "tipe", "tahun", "indikator", "nilai", "satuan", "label"]].rename(
            columns={"label": "klaster"}).to_csv(index=False).encode("utf-8")
        f3.download_button("Ekspor CSV", csv, file_name=f"{k}_wilayah.csv", mime="text/csv", width="stretch", key=f"{k}_csv")
        if tabel.empty:
            html('<div class="catatan">Tidak ada wilayah yang cocok dengan pilihan ini.</div>')
        else:
            baris = ""
            for i, r in enumerate(tabel.itertuples(index=False), start=1):
                per = "–" if pd.isna(r.peringkat) else str(int(r.peringkat))
                baris += (f"<tr><td>{i}</td><td>{_h.escape(r.kabupaten_kota)}</td><td>{r.tipe}</td>"
                          f'<td class="angka">{nilai_satuan(r.nilai, sat)}</td><td>{pill(r.label, warna.get(r.label, "#9AA0A6"))}</td>'
                          f'<td class="angka">{per}</td></tr>')
            html('<div class="tbl-wrap"><table class="tbl"><thead><tr><th>NO</th><th>WILAYAH</th><th>TIPE</th>'
                 f'<th class="angka">NILAI</th><th>KLASTER</th><th class="angka">PERINGKAT</th></tr></thead><tbody>{baris}</tbody></table></div>')
            html(f'<div class="catatan">{len(tabel)} wilayah ditampilkan.</div>')
        kaki_sumber(S, D, ind, thn, "gabungan")
