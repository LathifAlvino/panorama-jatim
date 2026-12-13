"""Data, klaster, dan simulasi P2 Kesenjangan Digital. Tanpa dependensi Streamlit agar mudah dites.

Alur: tabel kmd_digital_long (4 pilar) + kmd_digital_klaster (label resmi dari analisis.ipynb)
      -> z-score per tahun -> pusat cluster -> jarak ke batas, pilar terlemah, simulasi what-if.
"""
from decimal import Decimal, ROUND_HALF_UP
from functools import lru_cache
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

DIR = Path(__file__).resolve().parent.parent / "data"
PILAR = {"inf": "Infrastruktur & Ekosistem", "ket": "Keterampilan Digital", "pem": "Pemberdayaan", "pek": "Pekerjaan"}
KEYS, NAMES = list(PILAR), list(PILAR.values())
CL = ["Tinggi", "Sedang", "Rendah"]
CL_COLOR = {"Tinggi": "#27446f", "Sedang": "#8fc3ee", "Rendah": "#e8c98f"}
TAHUN = [2023, 2024, 2025]
BORDER = 0.5   # selisih jarak (z-score) di bawah ini = daerah dianggap dekat batas cluster


def short(n: str) -> str:
    return n.replace("Kabupaten ", "Kab. ")


def fmt(x, dec=2) -> str:
    """SATU-SATUNYA fungsi format angka dashboard ini: koma desimal, titik ribuan, tanda minus \u2212, pembulatan half-up
    (mis. 61,895 -> 61,90). Dipakai di semua tabel, grafik, dan teks."""
    q = Decimal(repr(round(float(x), 10))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    q = abs(q) if q == 0 else q
    return f"{q:,.{dec}f}".replace(",", "_").replace(".", ",").replace("_", ".").replace("-", "\u2212")


def tanda(x, dec=2) -> str:
    """Angka bertanda: +4,33 / \u22121,20 / 0,00 (nol tanpa tanda)."""
    q = Decimal(repr(round(float(x), 10))).quantize(Decimal(1).scaleb(-dec), rounding=ROUND_HALF_UP)
    return ("+" if q > 0 else "") + fmt(x, dec)


_mentah = None


def muat_db():
    """Ambil data terbaru dari database. Dipanggil setiap halaman dibuka."""
    global _mentah
    from core.db import query
    x = query("SELECT kabupaten_kota, tahun, indikator, nilai FROM kmd_digital_long")
    k = query("SELECT kabupaten_kota, tahun, klaster FROM kmd_digital_klaster")
    x["nilai"] = pd.to_numeric(x.nilai, errors="coerce")
    w = x[x.tahun.isin(TAHUN)].pivot_table(index=["tahun", "kabupaten_kota"], columns="indikator", values="nilai")
    w = w.reindex(columns=NAMES).rename(columns={v: a for a, v in PILAR.items()})
    if len(w) != 38 * len(TAHUN) or w.isna().any().any():
        raise ValueError("Isi tabel kmd_digital_long belum lengkap. Impor panorama-jatim.sql.")
    w = w.reset_index().rename(columns={"kabupaten_kota": "wilayah"})
    w.columns.name = None
    k = k.rename(columns={"kabupaten_kota": "wilayah", "klaster": "cluster"})
    if _mentah is None or not (w.equals(_mentah[0]) and k.equals(_mentah[1])):
        _mentah = (w, k)
        for fungsi in (load, _clusters):
            fungsi.cache_clear()


@lru_cache(maxsize=1)
def load() -> pd.DataFrame:
    if _mentah is None:
        muat_db()
    df = _mentah[0].copy()
    df["jenis"] = np.where(df.wilayah.str.startswith("Kota"), "Kota", "Kabupaten")
    df["total"] = df[KEYS].mean(axis=1)
    return df


def label_cluster(vals: pd.DataFrame) -> pd.Series:
    """Cadangan bila label klaster di database belum lengkap: KMeans k=3 pada z-score satu tahun."""
    z = (vals[KEYS] - vals[KEYS].mean()) / vals[KEYS].std(ddof=0)
    lab = pd.Series(KMeans(3, random_state=1, n_init=10).fit_predict(z), index=vals.index)
    order = z.mean(axis=1).groupby(lab).mean().sort_values(ascending=False).index
    return lab.map(dict(zip(order, CL)))


def _enrich(df: pd.DataFrame) -> pd.DataFrame:
    """Tambah peringkat, jarak ke pusat cluster, penanda borderline, dan pilar terlemah (z-score terendah)."""
    out = []
    for y, g in df.groupby("tahun"):
        g = g.copy()
        mu, sd = g[KEYS].mean(), g[KEYS].std(ddof=0)
        z = (g[KEYS] - mu) / sd
        cent = z.groupby(g.cluster).mean()
        dist = pd.DataFrame({c: np.linalg.norm(z.values - cent.loc[c].values, axis=1) for c in cent.index}, index=g.index)
        own, nxt, nxt_c = [], [], []
        for i, c in zip(g.index, g.cluster):
            others = dist.loc[i].drop(c)
            own.append(dist.at[i, c]); nxt.append(others.min()); nxt_c.append(others.idxmin())
        g["jarak_sendiri"], g["jarak_terdekat"], g["cluster_terdekat"] = own, nxt, nxt_c
        g["selisih_jarak"] = g.jarak_terdekat - g.jarak_sendiri
        g["borderline"] = g.selisih_jarak < BORDER
        weak = z.idxmin(axis=1)
        g["pilar_terlemah"] = weak.map(PILAR)
        g["z_terlemah"] = z.min(axis=1)
        g["gap_terlemah"] = [g.at[i, k] - mu[k] for i, k in weak.items()]
        out.append(g)
    res = pd.concat(out).sort_index()
    res["peringkat"] = res.groupby("tahun").total.rank(ascending=False, method="min").astype(int)
    return res


@lru_cache(maxsize=1)
def _clusters():
    df = load().copy()
    f = _mentah[1].copy()
    f["cluster"] = f["cluster"].astype(str).str.strip().str.capitalize()
    df = df.merge(f, on=["tahun", "wilayah"], how="left")
    if df.cluster.notna().all():
        return _enrich(df), "database"
    df["cluster"] = ""
    for y in TAHUN:
        m = df.tahun == y
        df.loc[m, "cluster"] = label_cluster(df[m].set_index("wilayah")[KEYS]).values
    return _enrich(df), "hitung"


def data() -> pd.DataFrame:
    return _clusters()[0].copy()


def sumber_cluster() -> str:
    return _clusters()[1]


def kemiskinan():
    return None


def tahun_df(t: int) -> pd.DataFrame:
    return data()[lambda x: x.tahun == t].sort_values("total", ascending=False)


def rata_cluster(t: int, c: str) -> pd.Series:
    d = tahun_df(t)
    return d[d.cluster == c][KEYS].mean()


def pilar_terlemah(t: int, wil: str) -> str:
    """Pilar dengan z-score terendah di tahun t (relatif terhadap 38 wilayah)."""
    return data()[lambda x: (x.tahun == t) & (x.wilayah == wil)].pilar_terlemah.iloc[0]


# ---------------------------------------------------------------- simulasi (What-if)
def pusat_z(t: int) -> pd.DataFrame:
    """Pusat cluster pada ruang z-score tahun t (rata-rata z tiap kelompok label resmi)."""
    g = tahun_df(t)
    z = (g[KEYS] - g[KEYS].mean()) / g[KEYS].std(ddof=0)
    return z.groupby(g.cluster).mean().reindex(CL)


def _nilai(t: int, wil: str) -> pd.Series:
    return load()[lambda x: (x.tahun == t) & (x.wilayah == wil)].iloc[0][KEYS].astype(float)


def simulasi(t: int, wil: str, baru: dict) -> dict:
    """Ubah pilar satu wilayah (0-100), daerah lain tetap.
    Rumus: z = (x - rata-rata tahun) / SD tahun (dihitung ulang); cluster = pusat cluster terdekat (jarak Euclid pada z);
    skor total = rata-rata 4 pilar; peringkat = 1 + jumlah wilayah lain dengan skor total lebih tinggi."""
    base = load()[lambda x: x.tahun == t].set_index("wilayah")[KEYS].astype(float)
    mod = base.copy()
    for k, v in baru.items():
        mod.loc[wil, k] = float(np.clip(v, 0, 100))
    cent = pusat_z(t)

    def hasil(v, resmi=None):
        z = (v - v.mean()) / v.std(ddof=0)
        dist = {c: float(np.linalg.norm(z.loc[wil].values - cent.loc[c].values)) for c in CL}
        tot = v.mean(axis=1)
        pred = min(dist, key=dist.get)
        return dict(cluster=resmi or pred, total=float(tot[wil]), rank=int((tot > tot[wil]).sum()) + 1, jarak=dist)

    resmi = tahun_df(t).set_index("wilayah").cluster[wil]
    return dict(faktual=hasil(base, resmi), skenario=hasil(mod), nilai_faktual=base.loc[wil], nilai_skenario=mod.loc[wil])


def kenaikan_minimum(t: int, wil: str, key: str, langkah: float = 0.5):
    """Tambahan poin terkecil pada SATU pilar agar wilayah pindah ke cluster yang lebih tinggi (None bila tidak mungkin)."""
    awal = _nilai(t, wil)
    resmi = tahun_df(t).set_index("wilayah").cluster[wil]
    if resmi == "Tinggi":
        return None
    tingkat = CL.index(resmi)
    for dlt in np.arange(langkah, 100 - awal[key] + 1e-9, langkah):
        s = simulasi(t, wil, {key: awal[key] + dlt})["skenario"]["cluster"]
        if CL.index(s) < tingkat:
            return float(dlt)
    return None


def skenario_satu_pilar(t: int, wil: str, key: str, tambah: float) -> dict:
    awal = _nilai(t, wil)
    return simulasi(t, wil, {key: awal[key] + tambah})


def skenario_menyusul_tinggi(t: int, wil: str, persen: float) -> dict:
    """Setiap pilar yang masih di bawah rata-rata cluster Tinggi dinaikkan `persen`% dari jaraknya. Pilar yang sudah di atas tidak diturunkan."""
    awal, target = _nilai(t, wil), rata_cluster(t, "Tinggi")
    baru = {k: max(awal[k], awal[k] + persen / 100 * (target[k] - awal[k])) for k in KEYS}
    res = simulasi(t, wil, baru)
    res["target"] = target
    return res
