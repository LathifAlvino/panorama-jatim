"""Pemuat data topik Kesehatan - Lansia: tabel ringkas, klaster, rincian, dan geometri peta.

Sumber di database bersama (lihat database/README.md): lansia_data_long (keluhan, berobat jalan, alasan dan tempat berobat,
per jenis kelamin, 2021-2025), lansia_wilayah (kode BPS), lansia_jumlah (jumlah lansia, Dinkes Jatim), dan lansia_spm (cakupan skrining lansia, Dinkes Jatim).

Dashboard tim Lansia membaca tabel terpisah (keluhan_kesehatan, berobat_jalan, alasan_tidak_berobat, tempat_berobat) serta view
v_ringkas_total dan v_indikator_long. Di sini bentuk yang sama disusun ulang dari tabel Panorama, dengan nama kolom, urutan kolom,
dan aturan gabung (JOIN) yang sama, sehingga semua angka di dashboard identik dengan versi tim.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import streamlit as st

from core.config import KARTU_BY_ID
from core.db import query
from topik.kesehatan_lansia import klaster as KL

ROOT = Path(__file__).resolve().parent
LV = ["Rendah", "Sedang", "Tinggi"]
KF = ["keluhan", "berobat_jalan", "mengobati_sendiri", "ke_puskesmas", "ke_rs", "ke_dokter_bidan"]

JK = {"Laki-laki": "laki_laki", "Perempuan": "perempuan", "Total": "laki_laki_perempuan"}
# tabel tim -> {kolom tabel tim: nama indikator di lansia_data_long}; urutan kolom sama dengan skema tim
_SKEMA = {
    "keluhan_kesehatan": {"persen": "Lansia dengan keluhan kesehatan"},
    "berobat_jalan": {"persen": "Lansia berkeluhan yang berobat jalan"},
    "alasan_tidak_berobat": {
        "tidak_ada_biaya": "Alasan tidak berobat: tidak ada biaya",
        "mengobati_sendiri": "Alasan tidak berobat: mengobati sendiri",
        "merasa_tidak_perlu": "Alasan tidak berobat: merasa tidak perlu",
        "lainnya": "Alasan tidak berobat: lainnya",
        "persen_tidak_berobat_jalan": "Lansia berkeluhan yang tidak berobat jalan"},
    "tempat_berobat": {
        "rs_pemerintah": "Tempat berobat: RS pemerintah", "rs_swasta": "Tempat berobat: RS swasta",
        "praktik_dokter_bidan": "Tempat berobat: praktik dokter/bidan", "klinik": "Tempat berobat: klinik",
        "puskesmas_pustu": "Tempat berobat: puskesmas/pustu", "ukbm": "Tempat berobat: UKBM",
        "praktik_batra_tradisional": "Tempat berobat: praktik batra/tradisional", "lainnya": "Tempat berobat: lainnya"},
}
# nama kelompok indikator di view v_indikator_long (dipakai drill down)
_GRUP = {"keluhan_kesehatan": "Keluhan kesehatan", "berobat_jalan": "Berobat jalan",
         "alasan_tidak_berobat": "Alasan tidak berobat", "tempat_berobat": "Tempat berobat"}
_URUT_KOLOM = ["kode", "tahun", "jenis_kelamin"]


@st.cache_data(ttl=600, show_spinner=False)
def _sumber():
    """(wilayah, {tabel tim: tabel lebar}), semuanya memakai kode BPS."""
    w = query("SELECT kode, kabupaten_kota, nama, tipe FROM lansia_wilayah ORDER BY kode")
    w["kode"] = w["kode"].astype(str)
    kode = w[["kode", "kabupaten_kota"]]
    L = query("SELECT kabupaten_kota, tahun, jenis_kelamin, indikator, nilai FROM lansia_data_long")
    L["tahun"] = L["tahun"].astype(int)
    L["nilai"] = pd.to_numeric(L["nilai"], errors="coerce")
    L["jenis_kelamin"] = L["jenis_kelamin"].map(JK)
    L = L.dropna(subset=["jenis_kelamin"]).merge(kode, on="kabupaten_kota", how="inner")

    T = {}
    for tabel, kolom in _SKEMA.items():
        balik = {ind: kol for kol, ind in kolom.items()}
        x = L[L["indikator"].isin(balik)].copy()
        x["kolom"] = x["indikator"].map(balik)
        lebar = x.pivot(index=_URUT_KOLOM, columns="kolom", values="nilai").reindex(columns=list(kolom)).reset_index()
        lebar.columns.name = None
        T[tabel] = lebar.sort_values(_URUT_KOLOM).reset_index(drop=True)
    return w[["kode", "nama", "tipe"]], T


@st.cache_data(ttl=600, show_spinner=False)
def ringkas() -> pd.DataFrame:
    """Setara view v_ringkas_total (+ kolom tempat berobat tambahan dan tak100): satu baris per wilayah-tahun, total laki-laki + perempuan."""
    w, T = _sumber()
    total = lambda t: T[t][T[t]["jenis_kelamin"] == "laki_laki_perempuan"].drop(columns="jenis_kelamin")
    k = total("keluhan_kesehatan").rename(columns={"persen": "keluhan"})
    b = total("berobat_jalan").rename(columns={"persen": "berobat_jalan"})
    a = total("alasan_tidak_berobat").rename(columns={"persen_tidak_berobat_jalan": "tidak_berobat"})
    t = total("tempat_berobat")
    r = (w.merge(k, on="kode").merge(b, on=["kode", "tahun"]).merge(a[["kode", "tahun", "tidak_berobat", "mengobati_sendiri", "merasa_tidak_perlu"]], on=["kode", "tahun"])
         .merge(t, on=["kode", "tahun"]))
    r["ke_puskesmas"] = r["puskesmas_pustu"]
    r["ke_rs"] = r["rs_pemerintah"] + r["rs_swasta"]
    r["ke_dokter_bidan"] = r["praktik_dokter_bidan"]
    r["ke_klinik"], r["ke_rs_pemerintah"], r["ke_rs_swasta"], r["ke_ukbm"] = r["klinik"], r["rs_pemerintah"], r["rs_swasta"], r["ukbm"]
    r = r[["kode", "nama", "tipe", "tahun", "keluhan", "berobat_jalan", "tidak_berobat", "mengobati_sendiri", "merasa_tidak_perlu", "ke_puskesmas",
           "ke_rs", "ke_dokter_bidan", "ke_klinik", "ke_rs_pemerintah", "ke_rs_swasta", "ke_ukbm"]]
    r = r.sort_values(["tahun", "kode"]).reset_index(drop=True)
    r["tak100"] = r.keluhan * r.tidak_berobat / 100
    return r


@st.cache_data(ttl=600, show_spinner=False)
def lansia_jumlah() -> pd.DataFrame:
    """Jumlah lansia (ribu orang) per kab/kota-tahun (kode, tahun, jumlah_ribu), sasaran lansia 60+ Dinkes Jatim. Kosong bila belum dimuat."""
    try:
        d = query("SELECT w.kode AS kode, j.tahun AS tahun, j.jumlah_ribu AS jumlah_ribu FROM lansia_jumlah j JOIN lansia_wilayah w ON w.kabupaten_kota = j.kabupaten_kota")
        d["kode"] = d["kode"].astype(str).str.zfill(2); d["tahun"] = d["tahun"].astype(int); d["jumlah_ribu"] = pd.to_numeric(d["jumlah_ribu"], errors="coerce")
        return d.dropna(subset=["jumlah_ribu"]).sort_values(["tahun", "kode"]).reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=["kode", "tahun", "jumlah_ribu"])


@st.cache_data(ttl=600, show_spinner=False)
def spm_skrining() -> pd.DataFrame:
    """Cakupan skrining kesehatan usia lanjut (SPM) per kab/kota, Dinkes Jatim, Profil Kesehatan. Kolom: kode, tahun, puskesmas, sasaran_lansia, skrining_lansia, persen_skrining."""
    kol = ["kode", "tahun", "puskesmas", "sasaran_lansia", "skrining_lansia", "persen_skrining"]
    try:
        d = query("SELECT w.kode AS kode, s.tahun AS tahun, s.puskesmas AS puskesmas, s.sasaran_lansia AS sasaran_lansia, s.skrining_lansia AS skrining_lansia, "
                  "s.persen_skrining AS persen_skrining FROM lansia_spm s JOIN lansia_wilayah w ON w.kabupaten_kota = s.kabupaten_kota")
        d["kode"] = d["kode"].astype(str).str.zfill(2); d["tahun"] = d["tahun"].astype(int)
        for c in kol[2:]:
            d[c] = pd.to_numeric(d[c], errors="coerce")
        return d[kol].sort_values(["tahun", "kode"]).reset_index(drop=True)
    except Exception:
        return pd.DataFrame(columns=kol)


@st.cache_data(ttl=600, show_spinner=False)
def klaster_auto():
    """Klaster K-Means dihitung otomatis dari data terbaru di database (klaster.py): (hasil, silhouette, tahun)."""
    try:
        return KL.hitung(ringkas())
    except Exception:
        return pd.DataFrame(), {}, None


def klaster() -> pd.DataFrame:
    return klaster_auto()[0]


@st.cache_data(ttl=600, show_spinner=False)
def long_df(tahun: int, sex: str) -> pd.DataFrame:
    """Setara view v_indikator_long untuk satu tahun dan jenis kelamin: kode, nama, tipe, indikator, kategori, nilai."""
    w, T = _sumber()
    bagian = []
    for tabel, kolom in _SKEMA.items():
        t = T[tabel][(T[tabel]["tahun"] == tahun) & (T[tabel]["jenis_kelamin"] == sex)]
        for kol in kolom:
            bagian.append(pd.DataFrame({"kode": t["kode"].to_numpy(), "indikator": _GRUP[tabel], "kategori": kol, "nilai": t[kol].to_numpy()}))
    x = pd.concat(bagian, ignore_index=True).merge(w, on="kode")
    return x[["kode", "nama", "tipe", "indikator", "kategori", "nilai"]]


@st.cache_data(ttl=600, show_spinner=False)
def rincian(tahun: int, sex: str, kode: str):
    """(tempat berobat, alasan tidak berobat) untuk wilayah terpilih dan Jawa Timur ('00'), tahun dan jenis kelamin tertentu."""
    _, T = _sumber()
    ambil = lambda t: T[t][(T[t]["tahun"] == tahun) & (T[t]["jenis_kelamin"] == sex) & T[t]["kode"].isin([kode, "00"])].reset_index(drop=True)
    return ambil("tempat_berobat"), ambil("alasan_tidak_berobat")


@st.cache_data(ttl=600, show_spinner=False)
def temuan():
    """Bahan insight tingkat Jawa Timur: keluhan dan berobat jalan per jenis kelamin, serta alasan tidak berobat (total)."""
    _, T = _sumber()
    pilih = lambda t, nama: T[t][T[t]["kode"] == "00"].assign(indikator=nama)[["indikator", "tahun", "jenis_kelamin", "persen"]]
    sex = pd.concat([pilih("keluhan_kesehatan", "keluhan"), pilih("berobat_jalan", "berobat_jalan")], ignore_index=True)
    a = T["alasan_tidak_berobat"]
    alasan = (a[(a["kode"] == "00") & (a["jenis_kelamin"] == "laki_laki_perempuan")].sort_values("tahun")
              [["tahun", "tidak_ada_biaya", "mengobati_sendiri", "merasa_tidak_perlu", "lainnya"]].reset_index(drop=True))
    return sex, alasan


@st.cache_data(ttl=600, show_spinner=False)
def jumlah_baris() -> dict:
    """Jumlah baris tiap tabel sumber dashboard tim (untuk kartu Sumber dan kualitas data)."""
    w, T = _sumber()
    return {"wilayah": len(w), **{t: len(T[t]) for t in _SKEMA}}


def riwayat_etl() -> pd.DataFrame:
    """Riwayat pemuatan data topik ini lewat menu ETL Panorama (tabel etl_riwayat); kosong bila belum pernah memuat atau tabelnya belum ada."""
    kolom = ["waktu", "topik", "nama_file", "status", "baris_dibaca", "baris_baru", "baris_diperbarui", "periode"]
    try:
        return query("SELECT waktu, topik, nama_file, status, baris_dibaca, baris_baru, baris_diperbarui, periode FROM etl_riwayat WHERE topik = :t ORDER BY id",
                     {"t": KARTU_BY_ID["kesehatan-lansia"]["judul"]})
    except Exception:
        return pd.DataFrame(columns=kolom)


def _titik_dalam(mp):
    """Titik di dalam poligon TERBESAR wilayah (bukan pulau kecil yang kebetulan urutan pertama): sentroid luas, atau titik terdalam bila sentroid jatuh di luar."""
    def luas(r):
        return abs(sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1))) / 2
    def di_dalam(x, y, r):
        ins = False
        for i in range(len(r) - 1):
            (x1, y1), (x2, y2) = r[i], r[i + 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                ins = not ins
        return ins
    r = max((poly[0] for poly in mp), key=luas)
    a = sum(r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1] for i in range(len(r) - 1)) / 2 or 1e-12
    cx = sum((r[i][0] + r[i + 1][0]) * (r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]) for i in range(len(r) - 1)) / (6 * a)
    cy = sum((r[i][1] + r[i + 1][1]) * (r[i][0] * r[i + 1][1] - r[i + 1][0] * r[i][1]) for i in range(len(r) - 1)) / (6 * a)
    if di_dalam(cx, cy, r):
        return (cx, cy)
    xs = [p[0] for p in r]; ys = [p[1] for p in r]; best, bd = (cx, cy), -1
    for i in range(25):
        for j in range(25):
            x = min(xs) + (max(xs) - min(xs)) * (i + .5) / 25; y = min(ys) + (max(ys) - min(ys)) * (j + .5) / 25
            if di_dalam(x, y, r):
                d = -((x - cx) ** 2 + (y - cy) ** 2)
                if bd == -1 or d > bd: best, bd = (x, y), d
    return best


@st.cache_data
def geo():
    """Batas kab/kota -> GeoJSON (properti kode) + titik tengah tiap wilayah untuk penanda kota/fokus."""
    data = json.loads((ROOT / "geo" / "jatim.json").read_text(encoding="utf-8"))
    feats, cen = [], {}
    for f in data:
        feats.append({"type": "Feature", "properties": {"kode": f["kode"]}, "geometry": {"type": "MultiPolygon", "coordinates": f["p"]}})
        cen[f["kode"]] = _titik_dalam(f["p"])
    return {"type": "FeatureCollection", "features": feats}, cen


@st.cache_data
def klik_grid(step=0.03):
    """Titik klik tak terlihat yang menutupi seluruh daratan tiap wilayah (grid di dalam poligon) + titik tengah tiap pulau/bagian, supaya klik di mana pun dalam wilayah terbaca."""
    data = json.loads((ROOT / "geo" / "jatim.json").read_text(encoding="utf-8"))
    def di_dalam(x, y, r):
        ins = False
        for i in range(len(r) - 1):
            (x1, y1), (x2, y2) = r[i], r[i + 1]
            if (y1 > y) != (y2 > y) and x < (x2 - x1) * (y - y1) / (y2 - y1) + x1:
                ins = not ins
        return ins
    X, Y, K = [], [], []
    for f in data:
        for poly in f["p"]:
            r = poly[0]; xs = [p[0] for p in r]; ys = [p[1] for p in r]
            n0 = len(K)
            nx = int((max(xs) - min(xs)) / step) + 1; ny = int((max(ys) - min(ys)) / step) + 1
            for i in range(nx):
                for j in range(ny):
                    x = min(xs) + (i + .5) * step; y = min(ys) + (j + .5) * step
                    if x <= max(xs) and y <= max(ys) and di_dalam(x, y, r):
                        X.append(x); Y.append(y); K.append(f["kode"])
            if len(K) == n0:                       # pulau terlalu kecil untuk grid: pakai titik tengah bounding box ring
                X.append(sum(xs) / len(xs)); Y.append(sum(ys) / len(ys)); K.append(f["kode"])
    return X, Y, K


class Ctx:
    """Konteks bersama semua tab: data, filter aktif, klaster."""
    pass


def build(y: int, ik: str, fokus: str) -> Ctx:
    c = Ctx()
    c.R = ringkas(); c.kab = c.R[c.R.tipe != "Provinsi"]; c.years = sorted(int(t) for t in c.R.tahun.unique()); c.LAST = c.years[-1]
    c.y, c.ik, c.fokus = y, ik, fokus
    c.K = klaster(); c.sil = silhouette(); c.KT = klaster_auto()[2]
    c.KLV, c.kLv, c.kUrut = {}, {}, []
    if len(c.K):
        tak = lambda k: float((c.K[c.K.klaster == k].keluhan * (100 - c.K[c.K.klaster == k].berobat_jalan) / 100).mean())
        c.kUrut = sorted(c.K.klaster.unique(), key=tak)
        c.kLv = {k: LV[min(i, 2)] for i, k in enumerate(c.kUrut)}
        c.KLV = {r.kode: c.kLv[r.klaster] for r in c.K.itertuples()}
    return c


def silhouette() -> float | None:
    return klaster_auto()[1].get(3)


def jatim(c, y):
    d = c.R[(c.R.kode == "00") & (c.R.tahun == y)]
    return d.iloc[0] if len(d) else None


def row_of(c, kode, y):
    d = c.R[(c.R.kode == kode) & (c.R.tahun == y)]
    return d.iloc[0] if len(d) else None


def nm(r):
    return "" if r is None else ("" if r.tipe == "Kota" else "Kab. ") + r.nama


def prof(c, lv):
    g = c.K[c.K.kode.map(c.KLV) == lv]
    o = {"n": len(g)}
    o.update({f: float(g[f].mean()) for f in KF})
    return o


def nilai_long(L, kode, ik):
    from topik.kesehatan_lansia.calc import IND3
    ind, kats = IND3[ik]
    vals = []
    for k in kats:
        d = L[(L.kode == kode) & (L.indikator == ind) & (L.kategori == k)]
        vals.append(None if d.empty or pd.isna(d.nilai.iloc[0]) else float(d.nilai.iloc[0]))
    return None if any(v is None for v in vals) else sum(vals)
