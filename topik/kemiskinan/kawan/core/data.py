"""Data kemiskinan 2020–2025 dan model faktor (OLS panel).
Tidak bergantung pada Streamlit, sehingga mudah dites."""
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy import stats

YEARS_X = list(range(2020, 2026))      # rentang data yang dipakai
KEYS = ["ls", "pe", "lnp", "tpt", "gk", "ahh"]
VARS = {"ls": "Lama sekolah", "pe": "Pertumbuhan ekonomi", "lnp": "PDRB per kapita (ln)", "tpt": "TPT",
        "gk": "Garis kemiskinan", "ahh": "Angka harapan hidup"}
UNIT = {"ls": "tahun", "pe": "%", "lnp": "ln (ribu Rp)", "tpt": "%", "gk": "Rp100 ribu", "ahh": "tahun"}

# ------------------------------------------------------------------ konstanta dan kategori (satu sumber untuk seluruh dashboard)
Z95 = 1.96                              # pengali interval 95%
KAT_MISKIN, KAT_SESUAI, KAT_BAIK = "Lebih miskin dari prediksi", "Sesuai prediksi", "Lebih baik dari prediksi"
KATEGORI = [KAT_MISKIN, KAT_SESUAI, KAT_BAIK]


def rmse():
    """RMSE model (poin), dibulatkan dua desimal seperti yang tertulis di dashboard (2,32). Dihitung dari model, bukan angka tetap."""
    return round(ols()["rmse"], 2)


def se_resid():
    """Galat baku residual (poin), dua desimal (2,38)."""
    return round(ols()["se_resid"], 2)


def rentang95():
    """Setengah lebar rentang 95% untuk simulasi = Z95 × galat baku residual (±4,66)."""
    return Z95 * se_resid()


def kategori_selisih(selisih):
    """Selisih aktual − prediksi (poin): di luar ±RMSE dianggap menyimpang; di dalamnya dianggap sesuai prediksi."""
    r = rmse()
    return KAT_MISKIN if selisih > r else KAT_BAIK if selisih < -r else KAT_SESUAI


def short(n):
    return n.replace("Kabupaten ", "Kab. ")


# ------------------------------------------------------------------ sumber data: database (tabel kmd_faktor_long)
TABEL = "kmd_faktor_long"
KOLOM = {"Persentase penduduk miskin": "persentase_miskin", "Tingkat pengangguran terbuka (TPT)": "tpt", "PDRB per kapita": "pdrb_per_kapita", "Pertumbuhan ekonomi": "pertumbuhan_ekonomi", "Rata-rata lama sekolah": "lama_sekolah", "Angka harapan hidup": "angka_harapan_hidup", "Garis kemiskinan": "garis_kemiskinan"}
_mentah = None


class DataBelumSiap(Exception):
    """Database belum menyala, tabel belum diimpor, atau isinya belum lengkap."""


def pasang(df):
    """df bentuk panjang (kabupaten_kota, tahun, indikator, nilai) -> bentuk lebar yang dipakai dashboard."""
    global _mentah
    d = df[df.indikator.isin(KOLOM) & df.tahun.isin(YEARS_X)].copy()
    d["nilai"] = pd.to_numeric(d.nilai, errors="coerce")
    w = d.pivot_table(index=["kabupaten_kota", "tahun"], columns="indikator", values="nilai").rename(columns=KOLOM)
    wil = w.index.get_level_values(0).unique()
    lengkap = (len(wil) == 38 and set(KOLOM.values()) <= set(w.columns) and len(w) == 38 * len(YEARS_X) and not w.isna().any().any())
    if not lengkap:
        raise DataBelumSiap(f"Isi tabel {TABEL} belum lengkap (perlu 38 kabupaten/kota, {YEARS_X[0]}–{YEARS_X[-1]}, semua indikator terisi).")
    w = w.reset_index()[["kabupaten_kota", "tahun"] + list(KOLOM.values())]
    w.columns.name = None
    if _mentah is None or not w.equals(_mentah):
        _mentah = w
        for fungsi in (load, ols, ols_per_tahun, panel_full):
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
    df = df.rename(columns={"kabupaten_kota": "wilayah", "persentase_miskin": "pm", "pdrb_per_kapita": "pdrb", "lama_sekolah": "ls",
                            "garis_kemiskinan": "gk_rp", "pertumbuhan_ekonomi": "pe", "angka_harapan_hidup": "ahh"})
    df = df[df.tahun.isin(YEARS_X)].copy()
    df["jenis"] = np.where(df.wilayah.str.startswith("Kota"), "Kota", "Kabupaten")
    df["lnp"] = np.log(df.pdrb)
    df["gk"] = df.gk_rp / 1e5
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


# ------------------------------------------------------------------ model faktor
@lru_cache(maxsize=1)
def ols():
    """OLS panel 2020-2025 dengan dummy tahun; galat baku cluster per wilayah (CR1, uji-t df = G-1)."""
    m = load().dropna(subset=["tpt", "pdrb", "ls", "gk", "pe", "ahh"]).copy()
    X = pd.concat([m[KEYS], pd.get_dummies(m.tahun, prefix="th", drop_first=True).astype(float)], axis=1)
    X.insert(0, "const", 1.0)
    Xv, y = X.values, m.pm.values
    n, k = Xv.shape
    XtXi = np.linalg.inv(Xv.T @ Xv)
    b = XtXi @ Xv.T @ y
    e = y - Xv @ b
    meat = np.zeros((k, k))
    grp = m.wilayah.values
    for g in np.unique(grp):
        s = Xv[grp == g].T @ e[grp == g]
        meat += np.outer(s, s)
    G = len(np.unique(grp))
    V = G / (G - 1) * (n - 1) / (n - k) * XtXi @ meat @ XtXi
    se = np.sqrt(np.diag(V))
    p = 2 * (1 - stats.t.cdf(np.abs(b / se), G - 1))
    coef = pd.DataFrame({"koef": b, "se": se, "p": p}, index=X.columns)
    m["fitted"], m["resid"] = Xv @ b, e
    sd = m[KEYS].std()
    return dict(coef=coef, r2=float(1 - e @ e / ((y - y.mean()) ** 2).sum()), rmse=float(np.sqrt(e @ e / n)),
                se_resid=float(np.sqrt(e @ e / (n - k))), n=n, G=G, data=m, sd=sd, efek_sd=coef.loc[KEYS, "koef"] * sd)


def bintang(p):
    return "***" if p < .001 else "**" if p < .01 else "*" if p < .05 else "ns"


@lru_cache(maxsize=1)
def ols_per_tahun():
    """Regresi terpisah tiap tahun (n = 38, galat baku klasik): koefisien dan p-value lama sekolah."""
    m = load().copy()
    rows = []
    for y, g in m.groupby("tahun"):
        X = np.column_stack([np.ones(len(g)), g[KEYS].values]);  yv = g.pm.values
        b = np.linalg.lstsq(X, yv, rcond=None)[0]
        e = yv - X @ b
        n, k = X.shape
        se = np.sqrt(np.diag(e @ e / (n - k) * np.linalg.inv(X.T @ X)))
        p = 2 * (1 - stats.t.cdf(np.abs(b / se), n - k))
        rows.append({"tahun": y, "koef_ls": b[1], "p_ls": p[1], "r2": 1 - e @ e / ((yv - yv.mean()) ** 2).sum(),
                     "signifikan": [VARS[kk] for kk, pp in zip(KEYS, p[1:]) if pp < .05]})
    return pd.DataFrame(rows)


def kontribusi(wil, tahun):
    """Kontribusi tiap faktor terhadap selisih persentase penduduk miskin wilayah vs rata-rata Jatim: koefisien × (X wilayah − X rata-rata)."""
    o = ols()
    m = o["data"][o["data"].tahun == tahun]
    b = o["coef"].koef
    r = m[m.wilayah == wil].iloc[0]
    return pd.Series({k: b[k] * (r[k] - m[k].mean()) for k in KEYS})


def simulasi_faktor(wil, tahun, delta: dict):
    """Skenario = Aktual + Σ koefisien × perubahan. delta: {kunci: perubahan}; untuk 'lnp' = persen kenaikan PDRB.
    rentang = setengah lebar rentang 95% (Z95 × galat baku residual)."""
    o = ols()
    b = o["coef"].koef
    r = o["data"][(o["data"].wilayah == wil) & (o["data"].tahun == tahun)].iloc[0]
    baris, total = [], 0.0
    for k in KEYS:
        dx = float(delta.get(k, 0.0))
        efek = b[k] * (float(np.log1p(dx / 100)) if k == "lnp" else dx)
        total += efek
        baris.append({"k": k, "delta": dx, "koef": float(b[k]), "efek": float(efek), "awal": float(r[k] if k != "lnp" else r.pdrb)})
    return dict(aktual=float(r.pm), skenario=float(r.pm + total), total=float(total), baris=baris, rentang=rentang95())


# ------------------------------------------------------------------ kelompok persentase penduduk miskin dan koordinat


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


@lru_cache(maxsize=1)
def panel_full():
    """Seluruh data 2020–2025 beserta prediksi dan selisih model."""
    m = ols()["data"][["wilayah", "tahun", "fitted", "resid"]]
    return load().merge(m, on=["wilayah", "tahun"], how="left")


def beta_std():
    """Beta standar: pengaruh faktor dalam simpangan baku persentase penduduk miskin bila faktor naik 1 simpangan baku (efek_sd ÷ SD persentase penduduk miskin)."""
    o = ols()
    return o["efek_sd"] / o["data"].pm.std()
