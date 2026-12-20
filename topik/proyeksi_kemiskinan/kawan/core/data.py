"""Data kemiskinan (hanya persentase_miskin dan jumlah_miskin_ribu, 2017–2025), proyeksi Drift, backtesting, dan dekomposisi.
Tidak bergantung pada Streamlit, sehingga mudah dites."""
from functools import lru_cache
import numpy as np
import pandas as pd

YEARS = list(range(2017, 2026))
PROJ = [2026, 2027, 2028]
SKEN = {"Utama (tren 2017–2025)": 2017, "Terkini (tren 2023–2025)": 2023}


def short(n):
    return n.replace("Kabupaten ", "Kab. ")


# ------------------------------------------------------------------ sumber data: database (tabel kmd_proyeksi_long)
TABEL = "kmd_proyeksi_long"
KOLOM = {"Persentase penduduk miskin": "persentase_miskin", "Jumlah penduduk miskin": "jumlah_miskin_ribu"}
_mentah = None


class DataBelumSiap(Exception):
    """Database belum menyala, tabel belum diimpor, atau isinya belum lengkap."""


def pasang(df):
    """df bentuk panjang (kabupaten_kota, tahun, indikator, nilai) -> bentuk lebar yang dipakai dashboard."""
    global _mentah
    d = df[df.indikator.isin(KOLOM) & df.tahun.isin(YEARS)].copy()
    d["nilai"] = pd.to_numeric(d.nilai, errors="coerce")
    w = d.pivot_table(index=["kabupaten_kota", "tahun"], columns="indikator", values="nilai").rename(columns=KOLOM)
    wil = w.index.get_level_values(0).unique()
    lengkap = (len(wil) == 38 and set(KOLOM.values()) <= set(w.columns) and len(w) == 38 * len(YEARS) and not w.isna().any().any())
    if not lengkap:
        raise DataBelumSiap(f"Isi tabel {TABEL} belum lengkap (perlu 38 kabupaten/kota, {YEARS[0]}–{YEARS[-1]}, semua indikator terisi).")
    w = w.reset_index()[["kabupaten_kota", "tahun"] + list(KOLOM.values())]
    w.columns.name = None
    if _mentah is None or not w.equals(_mentah):
        _mentah = w
        for fungsi in (load, backtest):
            fungsi.cache_clear()


def muat_db():
    """Ambil data terbaru dari database. Dipanggil setiap halaman dibuka."""
    from core.db import query
    try:
        df = query(f"SELECT kabupaten_kota, tahun, indikator, nilai FROM {TABEL}")
    except Exception as e:
        raise DataBelumSiap("Database tidak bisa dibaca. Pastikan MySQL menyala dan panorama-jatim.sql sudah diimpor.") from e
    pasang(df)


def _data():
    if _mentah is None:
        muat_db()
    return _mentah.copy()


@lru_cache(maxsize=1)
def load():
    df = _data()
    df.columns = ["wilayah", "tahun", "pm", "jm"]
    df = df[df.tahun.between(2017, 2025)].copy()
    df["jenis"] = np.where(df.wilayah.str.startswith("Kota"), "Kota", "Kabupaten")
    df["pop"] = df.jm / df.pm * 100            # aproksimasi penduduk (ribu jiwa)
    return df


def nama_wilayah():
    return sorted(load().wilayah.unique())


def jenis_map():
    return load().drop_duplicates("wilayah").set_index("wilayah").jenis


def pilih_nama(jenis="Semua", wilayah="Semua wilayah"):
    if wilayah and wilayah != "Semua wilayah":
        return [wilayah]
    jm = jenis_map()
    return [w for w in nama_wilayah() if jenis == "Semua" or jm[w] == jenis]


def wide(col):
    return load().pivot(index="wilayah", columns="tahun", values=col)


# ------------------------------------------------------------------ proyeksi
def laju(start=2017):
    """Laju tren (poin/tahun) per wilayah; negatif = turun."""
    a = wide("pm")
    return (a[2025] - a[start]) / (2025 - start)


def proyeksi(start=2017, laju_ganti=None):
    """Drift: nilai 2025 + laju × (tahun − 2025). laju_ganti: Series/angka pengganti laju (poin/tahun)."""
    a = wide("pm")
    s = laju(start) if laju_ganti is None else laju_ganti
    return pd.DataFrame({y: (a[2025] + s * (y - 2025)).clip(lower=0) for y in PROJ})


def seri_pm(start=2017):
    return pd.concat([wide("pm"), proyeksi(start)], axis=1)


def pop2025():
    return load()[lambda x: x.tahun == 2025].set_index("wilayah")["pop"]


def seri_pop():
    """Penduduk (ribu jiwa, aproksimasi): historis = jumlah miskin ÷ persentase; proyeksi = tetap di level 2025."""
    p = wide("pop")
    for y in PROJ:
        p[y] = p[2025]
    return p


def seri_jm(start=2017):
    jm = wide("jm")
    pr = proyeksi(start)
    for y in PROJ:
        jm[y] = pr[y] / 100 * pop2025()
    return jm


def dekomposisi(names, y0, y1, start=2017):
    """Δ jumlah miskin = efek persentase + efek penduduk + interaksi (per wilayah lalu dijumlah)."""
    pm, pop = seri_pm(start).loc[names], seri_pop().loc[names]
    p0, p1, n0, n1 = pm[y0], pm[y1], pop[y0], pop[y1]
    e_pct = (p1 - p0) / 100 * n0
    e_pop = (n1 - n0) * p0 / 100
    e_int = (p1 - p0) / 100 * (n1 - n0)
    out = pd.DataFrame({"efek_persentase": e_pct, "efek_penduduk": e_pop, "interaksi": e_int})
    out["total"] = out.sum(axis=1)
    out["jm_awal"] = p0 / 100 * n0
    out["jm_akhir"] = p1 / 100 * n1
    return out


def _holt(y, al, be):
    l, b = y[0], y[1] - y[0]
    sse = 0.0
    for v in y[1:]:
        f = l + b
        sse += (v - f) ** 2
        ln = al * v + (1 - al) * f
        b = be * (ln - l) + (1 - be) * b
        l = ln
    return sse, l, b


@lru_cache(maxsize=1)
def backtest(min_train=5, max_h=3):
    """Uji mundur rolling-origin pada seri persentase penduduk miskin 2017-2025 (semua wilayah, horizon 1-3 tahun)."""
    a = wide("pm")
    grid = [(al, be) for al in np.linspace(.1, .9, 9) for be in np.linspace(.1, .9, 9)]
    err = {"Drift": [], "Naive": [], "Tren 3 tahun": [], "Holt": []}
    for w in a.index:
        s = a.loc[w].values
        for k in range(min_train, len(s)):
            tr = s[:k]
            holt = min((_holt(tr, al, be) for al, be in grid), key=lambda r: r[0])
            for h in range(1, max_h + 1):
                if k - 1 + h >= len(s):
                    break
                act = s[k - 1 + h]
                err["Drift"].append(abs(tr[-1] + h * (tr[-1] - tr[0]) / (k - 1) - act))
                err["Naive"].append(abs(tr[-1] - act))
                err["Tren 3 tahun"].append(abs(tr[-1] + h * (tr[-1] - tr[-3]) / 2 - act))
                err["Holt"].append(abs(holt[1] + h * holt[2] - act))
    return pd.DataFrame({"MAE": {k: float(np.mean(v)) for k, v in err.items()}, "n": {k: len(v) for k, v in err.items()}})


def galat_3th():
    """Pita galat proyeksi 3 tahun = MAE Drift pada horizon 3 tahun (dari backtesting)."""
    a = wide("pm")
    e = []
    for w in a.index:
        s = a.loc[w].values
        for k in range(5, len(s)):
            if k - 1 + 3 < len(s):
                e.append(abs(s[k - 1] + 3 * (s[k - 1] - s[0]) / (k - 1) - s[k - 1 + 3]))
    return float(np.mean(e))


def kuadran(tahun=2025):
    x = load()[lambda d: d.tahun == tahun].set_index("wilayah")[["pm", "jm", "jenis"]].copy()
    tp, tj = x.pm.mean(), x.jm.mean()
    x["rasio"] = x.pm / tp
    x["kuadran"] = np.select([(x.pm >= tp) & (x.jm >= tj), (x.pm < tp) & (x.jm >= tj), (x.pm >= tp) & (x.jm < tj)],
                             ["Tinggi di keduanya", "Volume tinggi", "Intensitas tinggi"], "Relatif rendah")
    x.attrs["thr"] = (tp, tj)
    return x


def lebih_lambat():
    """Wilayah di atas rata-rata (2025) yang penurunan relatifnya 2017→2025 di bawah rata-rata."""
    a = wide("pm")
    rel = (a[2017] - a[2025]) / a[2017]
    atas = a[2025] > a[2025].mean()
    return rel[atas][rel[atas] < rel.mean()].sort_values(), int(atas.sum()), rel


# ------------------------------------------------------------------ kelompok persentase penduduk miskin dan koordinat
# Ambang kategori proyeksi: ditetapkan peneliti (bukan hasil metode statistik). Urutan dari rendah ke tinggi.
KATEGORI = [("Rendah", "< 10%"), ("Sedang", "10–15%"), ("Tinggi", "≥ 15%")]


def kategori(v):
    """Rendah < 10, Sedang 10 sampai < 15, Tinggi ≥ 15 (persentase penduduk miskin)."""
    return "Tinggi" if v >= 15 else "Sedang" if v >= 10 else "Rendah"


# Titik kira-kira (lat, lon) tiap wilayah; dipakai peta titik bila GeoJSON batas wilayah belum ada.
COORD = {
    "Kabupaten Pacitan": (-8.20, 111.10), "Kabupaten Ponorogo": (-7.87, 111.46), "Kabupaten Trenggalek": (-8.05, 111.71),
    "Kabupaten Tulungagung": (-8.07, 111.90), "Kabupaten Blitar": (-8.20, 112.30), "Kabupaten Kediri": (-7.80, 112.12),
    "Kabupaten Malang": (-8.17, 112.65), "Kabupaten Lumajang": (-8.13, 113.22), "Kabupaten Jember": (-8.17, 113.70),
    "Kabupaten Banyuwangi": (-8.22, 114.37), "Kabupaten Bondowoso": (-7.91, 113.82), "Kabupaten Situbondo": (-7.71, 114.01),
    "Kabupaten Probolinggo": (-7.88, 113.25), "Kabupaten Pasuruan": (-7.72, 112.90), "Kabupaten Sidoarjo": (-7.45, 112.70),
    "Kabupaten Mojokerto": (-7.55, 112.40), "Kabupaten Jombang": (-7.55, 112.23), "Kabupaten Nganjuk": (-7.60, 111.90),
    "Kabupaten Madiun": (-7.65, 111.65), "Kabupaten Magetan": (-7.65, 111.35), "Kabupaten Ngawi": (-7.40, 111.45),
    "Kabupaten Bojonegoro": (-7.15, 111.88), "Kabupaten Tuban": (-6.90, 112.05), "Kabupaten Lamongan": (-7.12, 112.42),
    "Kabupaten Gresik": (-7.16, 112.65), "Kabupaten Bangkalan": (-7.05, 112.90), "Kabupaten Sampang": (-7.05, 113.25),
    "Kabupaten Pamekasan": (-7.05, 113.48), "Kabupaten Sumenep": (-6.98, 113.90),
    "Kota Kediri": (-7.85, 111.99), "Kota Blitar": (-8.10, 112.17), "Kota Malang": (-7.98, 112.63), "Kota Batu": (-7.87, 112.52),
    "Kota Probolinggo": (-7.75, 113.22), "Kota Pasuruan": (-7.64, 112.91), "Kota Mojokerto": (-7.47, 112.43),
    "Kota Madiun": (-7.63, 111.52), "Kota Surabaya": (-7.26, 112.75),
}
