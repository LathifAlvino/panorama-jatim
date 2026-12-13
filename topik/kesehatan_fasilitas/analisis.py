"""
Perhitungan topik Kesehatan - Fasilitas (murni pandas/numpy/scipy/sklearn, tanpa Streamlit supaya mudah diuji).

Isi:
  1. rasio per 100 ribu penduduk (fasilitas dibagi penduduk pertengahan tahun, tabel pdd_penduduk)
  2. klaster K-Means dari rasio fasilitas
  3. proyeksi deret fasilitas: Holt (tren linear) dan drift, dipilih lewat uji mundur 3 tahun
  4. hubungan fasilitas dengan kondisi penduduk (Spearman, bootstrap, uji Kruskal-Wallis dan Mann-Whitney)
  5. what-if penambahan fasilitas dalam jumlah unit
"""
import math

import numpy as np
import pandas as pd
from scipy import stats
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score

SEED = 42
SATUAN_RASIO = "per 100 rb"

# indikator dasar -> (kode pendek, nama rasio)
RASIO = {
    "Jumlah Puskesmas": ("puskesmas", "Puskesmas per 100 ribu penduduk"),
    "Jumlah Posyandu": ("posyandu", "Posyandu per 100 ribu penduduk"),
    "Jumlah Rumah Sakit Umum": ("rs_umum", "Rumah sakit umum per 100 ribu penduduk"),
    "Jumlah Rumah Sakit Khusus": ("rs_khusus", "Rumah sakit khusus per 100 ribu penduduk"),
    "Jumlah Tenaga Medis di Puskesmas": ("medis", "Tenaga medis puskesmas per 100 ribu penduduk"),
    "Jumlah Tenaga Paramedis di Puskesmas": ("paramedis", "Tenaga paramedis puskesmas per 100 ribu penduduk"),
}
KODE = {k: v[0] for k, v in RASIO.items()}
NAMA_RASIO = {k: v[1] for k, v in RASIO.items()}
DASAR_DARI_RASIO = {v[1]: k for k, v in RASIO.items()}
NAMA_PENDEK = {"puskesmas": "Puskesmas", "posyandu": "Posyandu", "rs_umum": "Rumah sakit umum", "rs_khusus": "Rumah sakit khusus",
               "medis": "Tenaga medis", "paramedis": "Tenaga paramedis"}
# rasio yang membentuk klaster (rumah sakit khusus tidak ikut: mayoritas wilayah bernilai 0)
KOLOM_KLASTER = ["puskesmas", "posyandu", "rs_umum", "medis", "paramedis"]
LABEL_FAS = ["Fasilitas Rendah", "Sedang", "Fasilitas Tinggi"]
SURVEI = {
    "Persentase Penduduk dengan Keluhan Kesehatan": "Keluhan kesehatan",
    "Persentase Keluhan yang Mengganggu Aktivitas": "Keluhan mengganggu aktivitas",
    "Persentase Penduduk yang Mengobati Sendiri": "Mengobati sendiri",
    "Rata-rata Lama Rawat Inap": "Lama rawat inap",
}
TAHUN_AKHIR_FASILITAS = 2025
ID_RASIO = 9_000_000


# ------------------------------------------------------------------ penduduk dan rasio
def penduduk_lebar(pend: pd.DataFrame) -> pd.DataFrame:
    """pdd_penduduk (kabupaten_kota, tahun, nilai dalam ribu jiwa) -> baris wilayah, kolom tahun."""
    if pend is None or pend.empty:
        return pd.DataFrame()
    p = pend.dropna(subset=["nilai"]).copy()
    p["tahun"] = p["tahun"].astype(int)
    p = p[p["kabupaten_kota"] != "Jawa Timur"]
    return p.pivot_table(index="kabupaten_kota", columns="tahun", values="nilai", aggfunc="first")


def baris_rasio(df: pd.DataFrame, pw: pd.DataFrame) -> pd.DataFrame:
    """Baris panjang rasio per 100 ribu penduduk, selaras dengan kolom df. Hanya tahun yang punya data fasilitas dan penduduk."""
    if pw.empty:
        return df.iloc[0:0].copy()
    keluar = []
    for dasar, nama in NAMA_RASIO.items():
        b = df[(df["indikator"] == dasar) & df["nilai"].notna() & (df["tahun"] <= TAHUN_AKHIR_FASILITAS)].copy()
        b["penduduk"] = [pw.at[w, t] if (w in pw.index and t in pw.columns) else np.nan for w, t in zip(b["kabupaten_kota"], b["tahun"])]
        b = b.dropna(subset=["penduduk"])
        b = b[b["penduduk"] > 0]
        b["nilai"] = b["nilai"] / b["penduduk"] * 100
        b["indikator"], b["satuan"], b["catatan"] = nama, SATUAN_RASIO, None
        keluar.append(b.drop(columns=["penduduk"]))
    out = pd.concat(keluar, ignore_index=True) if keluar else df.iloc[0:0].copy()
    out["id"] = ID_RASIO + np.arange(len(out))
    return out


def wilayah_tanpa_penduduk(df: pd.DataFrame, pw: pd.DataFrame) -> list:
    ada = set(pw.index) if not pw.empty else set()
    return sorted(set(df["kabupaten_kota"]) - ada)


def lebar_tahun(df: pd.DataFrame, tahun: int, kolom_dasar=None) -> pd.DataFrame:
    """Satu tahun: baris wilayah, kolom kode pendek. Memakai indikator dasar bila kolom_dasar diberikan (nama indikator -> kode)."""
    kolom_dasar = kolom_dasar or {n: KODE[d] for d, n in NAMA_RASIO.items()}
    s = df[(df["tahun"] == tahun) & df["indikator"].isin(kolom_dasar)]
    w = s.pivot_table(index="kabupaten_kota", columns="indikator", values="nilai", aggfunc="first")
    return w.rename(columns=kolom_dasar)


# ------------------------------------------------------------------ klaster fasilitas
def klaster_fasilitas(rasio_2025: pd.DataFrame, k: int = 3) -> dict:
    """K-Means pada rasio fasilitas (distandardisasi). Label diurutkan menurut rata-rata skor pusat klaster."""
    X = rasio_2025[KOLOM_KLASTER].dropna()
    rata, sd = X.mean(), X.std(ddof=0).replace(0, 1)
    Z = ((X - rata) / sd).values
    sil = {}
    for kk in range(2, 6):
        lab = KMeans(n_clusters=kk, n_init=20, random_state=SEED).fit_predict(Z)
        sil[kk] = float(silhouette_score(Z, lab))
    km = KMeans(n_clusters=k, n_init=20, random_state=SEED).fit(Z)
    urut = np.argsort(km.cluster_centers_.mean(axis=1))
    nama = {int(c): LABEL_FAS[i] for i, c in enumerate(urut)}
    kl = X.copy()
    kl["label"] = [nama[int(c)] for c in km.labels_]
    kl.insert(0, "kabupaten_kota", kl.index)
    kl = kl.reset_index(drop=True)
    pusat_z = pd.DataFrame(km.cluster_centers_, index=[nama[i] for i in range(k)], columns=KOLOM_KLASTER).loc[LABEL_FAS]
    return dict(kl=kl, rata=rata, sd=sd, pusat_z=pusat_z, sil=sil, sil_dipakai=sil[k] if k in sil else float(silhouette_score(Z, km.labels_)),
                k=k, tabel_pusat=(pusat_z * sd + rata))


def tetapkan_klaster(model: dict, nilai: pd.DataFrame) -> pd.Series:
    """Tempatkan wilayah (baris nilai rasio) ke pusat klaster terdekat memakai standardisasi model."""
    z = ((nilai[KOLOM_KLASTER] - model["rata"]) / model["sd"]).values
    pusat = model["pusat_z"].values
    jarak = ((z[:, None, :] - pusat[None, :, :]) ** 2).sum(axis=2)
    return pd.Series(model["pusat_z"].index.values[jarak.argmin(axis=1)], index=nilai.index)


# ------------------------------------------------------------------ proyeksi
def _rapikan(s: pd.Series, maks_celah: int = 2, jendela: int = 15):
    """Deret tahunan teratur untuk pemodelan: celah internal sampai `maks_celah` tahun diisi interpolasi linear.
    -> (deret, banyak_titik_diinterpolasi) atau (None, 0) bila terlalu pendek."""
    s = s.dropna().sort_index()
    if len(s) < 5:
        return None, 0
    penuh = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))
    celah = penuh.isna()
    # celah terpanjang berturut-turut
    run = best = 0
    for g in celah.values:
        run = run + 1 if g else 0
        best = max(best, run)
    if best > maks_celah:
        # pakai segmen terakhir tanpa celah panjang
        idx = celah.values
        mulai = 0
        run = 0
        for i, g in enumerate(idx):
            run = run + 1 if g else 0
            if run > maks_celah:
                mulai = i + 1
        penuh = penuh.iloc[mulai:]
        celah = penuh.isna()
    n_interp = int(celah.sum())
    penuh = penuh.interpolate(limit_area="inside")
    if penuh.index.max() != s.index.max():
        return None, 0
    penuh = penuh.iloc[-jendela:]
    return (penuh if len(penuh) >= 5 else None), n_interp


def _holt_fit(y: np.ndarray):
    """Holt tren linear: cari alpha, beta (grid) yang meminimalkan SSE satu langkah. -> (level, tren, sigma)."""
    n = len(y)
    b0 = float(np.mean(np.diff(y[:min(4, n)])))
    terbaik = (np.inf, None)
    for a in np.arange(0.1, 1.0, 0.1):
        for b in np.arange(0.1, 1.0, 0.1):
            lv, tr, sse = float(y[0]), b0, 0.0
            for t in range(1, n):
                pred = lv + tr
                e = y[t] - pred
                sse += e * e
                lv_baru = a * y[t] + (1 - a) * (lv + tr)
                tr = b * (lv_baru - lv) + (1 - b) * tr
                lv = lv_baru
            if sse < terbaik[0]:
                terbaik = (sse, (lv, tr))
    sse, (lv, tr) = terbaik
    sigma = math.sqrt(sse / max(n - 1, 1))
    return lv, tr, sigma


def _prakiraan_metode(y: np.ndarray, h: int, metode: str):
    if metode == "Holt":
        lv, tr, sigma = _holt_fit(y)
        fc = np.array([lv + (i + 1) * tr for i in range(h)])
    else:
        tr = (y[-1] - y[0]) / (len(y) - 1)
        fc = np.array([y[-1] + (i + 1) * tr for i in range(h)])
        sigma = float(np.std(np.diff(y) - tr, ddof=1)) if len(y) > 2 else 0.0
    return fc, sigma


def prakirakan(s: pd.Series, h: int = 5, uji_mundur: int = 3) -> dict | None:
    """Prakiraan satu deret. Deret >= 10 titik: Holt dan drift dibandingkan lewat uji mundur (latih sampai T-3, tebak 3 tahun terakhir),
    metode dengan MAE lebih kecil dipakai. Deret 5-9 titik: hanya drift (deret terlalu pendek untuk Holt)."""
    y_s, n_interp = _rapikan(s)
    if y_s is None:
        return None
    y = y_s.values.astype(float)
    mae = {}
    if len(y) >= 10:
        latih, uji = y[:-uji_mundur], y[-uji_mundur:]
        for m in ("Holt", "Drift"):
            fc, _ = _prakiraan_metode(latih, uji_mundur, m)
            mae[m] = float(np.mean(np.abs(fc - uji)))
        metode = min(mae, key=mae.get)
        pendek = False
    else:
        metode, pendek = "Drift", True
    fc, sigma = _prakiraan_metode(y, h, metode)
    langkah = np.arange(1, h + 1)
    lebar = 1.96 * sigma * np.sqrt(langkah)
    tahun0 = int(y_s.index.max())
    return dict(metode=metode, pendek=pendek, n=len(y), n_interp=n_interp, mae=mae,
                tahun=[tahun0 + i for i in langkah], nilai=np.maximum(fc, 0), bawah=np.maximum(fc - lebar, 0), atas=np.maximum(fc + lebar, 0),
                tahun_awal=int(y_s.index.min()), terakhir=float(y[-1]))


def proyeksi_penduduk(pw: pd.DataFrame, tahun_akhir: int) -> pd.DataFrame:
    """Penduduk (ribu jiwa) per wilayah sampai tahun_akhir: nilai tercatat dipakai apa adanya, sisanya drift dari deret yang ada."""
    if pw.empty:
        return pw
    keluar = pw.copy()
    kolom = sorted(pw.columns)
    for w in pw.index:
        s = pw.loc[w].dropna()
        if len(s) < 3:
            continue
        laju = (s.iloc[-1] - s.iloc[0]) / (s.index[-1] - s.index[0])
        for t in range(int(s.index[-1]) + 1, tahun_akhir + 1):
            keluar.loc[w, t] = s.iloc[-1] + laju * (t - s.index[-1])
    return keluar[sorted(keluar.columns)]


def proyeksi_semua(df: pd.DataFrame, pw: pd.DataFrame, h: int = 5) -> dict:
    """Prakiraan semua indikator jumlah x wilayah (+ total Jawa Timur). -> dict(meta, long, rasio_long, penduduk)."""
    meta, panjang = [], []
    for dasar in NAMA_RASIO:
        sub = df[(df["indikator"] == dasar) & (df["kabupaten_kota"] != "Jawa Timur")]
        lebar = sub.pivot_table(index="tahun", columns="kabupaten_kota", values="nilai", aggfunc="first").sort_index()
        deret = {w: lebar[w] for w in lebar.columns}
        lengkap = lebar.dropna()
        if len(lengkap) >= 5:
            deret["Jawa Timur (total)"] = lebar.loc[lengkap.index].sum(axis=1)
        for w, s in deret.items():
            r = prakirakan(s, h)
            if r is None:
                meta.append(dict(kabupaten_kota=w, indikator=dasar, metode="–", n=int(s.notna().sum()), mae_holt=np.nan, mae_drift=np.nan,
                                 diproyeksikan=False, catatan="deret terlalu pendek atau bercelah"))
                continue
            cat = "deret pendek, hanya drift" if r["pendek"] else ""
            if r["n_interp"]:
                cat = (cat + "; " if cat else "") + f"{r['n_interp']} tahun diisi interpolasi"
            meta.append(dict(kabupaten_kota=w, indikator=dasar, metode=r["metode"], n=r["n"], mae_holt=r["mae"].get("Holt", np.nan),
                             mae_drift=r["mae"].get("Drift", np.nan), diproyeksikan=True, catatan=cat))
            for t, v, lo, hi in zip(r["tahun"], r["nilai"], r["bawah"], r["atas"]):
                panjang.append(dict(kabupaten_kota=w, indikator=dasar, tahun=t, nilai=float(v), bawah=float(lo), atas=float(hi), metode=r["metode"]))
    meta = pd.DataFrame(meta)
    panjang = pd.DataFrame(panjang)
    tahun_maks = int(panjang["tahun"].max()) if len(panjang) else TAHUN_AKHIR_FASILITAS
    pp = proyeksi_penduduk(pw, tahun_maks)
    rasio = pd.DataFrame()
    if len(panjang) and not pp.empty:
        r = panjang[panjang["kabupaten_kota"] != "Jawa Timur (total)"].copy()
        r["penduduk"] = [pp.at[w, t] if (w in pp.index and t in pp.columns) else np.nan for w, t in zip(r["kabupaten_kota"], r["tahun"])]
        r = r.dropna(subset=["penduduk"])
        for c in ("nilai", "bawah", "atas"):
            r[c] = r[c] / r["penduduk"] * 100
        r["indikator"] = r["indikator"].map(NAMA_RASIO)
        rasio = r.drop(columns=["penduduk"])
    return dict(meta=meta, long=panjang, rasio_long=rasio, penduduk=pp)


# ------------------------------------------------------------------ hubungan fasilitas - kondisi penduduk
def holm(p: list) -> list:
    p = np.asarray(p, dtype=float)
    m = len(p)
    urut = np.argsort(p)
    adj = np.empty(m)
    maks = 0.0
    for i, idx in enumerate(urut):
        maks = max(maks, (m - i) * p[idx])
        adj[idx] = min(maks, 1.0)
    return adj.tolist()


def spearman(x, y, boot: int = 2000) -> dict:
    d = pd.DataFrame({"x": x, "y": y}).dropna()
    n = len(d)
    if n < 6 or d["x"].nunique() < 3 or d["y"].nunique() < 3:
        return dict(n=n, rho=np.nan, p=np.nan, lo=np.nan, hi=np.nan)
    rho, p = stats.spearmanr(d["x"], d["y"])
    rng = np.random.default_rng(SEED)
    xs, ys = d["x"].values, d["y"].values
    dist = []
    for _ in range(boot):
        i = rng.integers(0, n, n)
        if len(np.unique(xs[i])) < 3 or len(np.unique(ys[i])) < 3:
            continue
        dist.append(stats.spearmanr(xs[i], ys[i])[0])
    lo, hi = np.percentile(dist, [2.5, 97.5]) if dist else (np.nan, np.nan)
    return dict(n=n, rho=float(rho), p=float(p), lo=float(lo), hi=float(hi))


def matriks_hubungan(df: pd.DataFrame, tahun: int) -> pd.DataFrame:
    """Spearman tiap rasio fasilitas x tiap indikator survei pada satu tahun, dengan p dikoreksi Holm di seluruh sel."""
    f = df[(df["tahun"] == tahun) & df["indikator"].isin(NAMA_RASIO.values())].pivot_table(
        index="kabupaten_kota", columns="indikator", values="nilai", aggfunc="first")
    s = df[(df["tahun"] == tahun) & df["indikator"].isin(SURVEI)].pivot_table(
        index="kabupaten_kota", columns="indikator", values="nilai", aggfunc="first")
    baris = []
    for fi in f.columns:
        for si in s.columns:
            r = spearman(f[fi], s[si], boot=0)
            baris.append(dict(fasilitas=fi, kondisi=si, n=r["n"], rho=r["rho"], p=r["p"]))
    out = pd.DataFrame(baris)
    ok = out["p"].notna()
    out["p_holm"] = np.nan
    if ok.any():
        out.loc[ok, "p_holm"] = holm(out.loc[ok, "p"].tolist())
    return out


def uji_beda(model_kl: pd.DataFrame, df: pd.DataFrame, tahun: int) -> pd.DataFrame:
    """Kruskal-Wallis: apakah indikator survei berbeda antar klaster fasilitas (dikoreksi Holm). Mann-Whitney: kota vs kabupaten."""
    s = df[(df["tahun"] == tahun) & df["indikator"].isin(SURVEI)].pivot_table(
        index="kabupaten_kota", columns="indikator", values="nilai", aggfunc="first")
    s = s.join(model_kl.set_index("kabupaten_kota")["label"], how="inner")
    baris = []
    for ind in SURVEI:
        kel = [g[ind].dropna().values for _, g in s.groupby("label") if g[ind].notna().sum() >= 2]
        if len(kel) >= 2:
            h, p = stats.kruskal(*kel)
            baris.append(dict(uji="Beda antar klaster fasilitas", indikator=ind, statistik=float(h), p=float(p), n=int(s[ind].notna().sum())))
        kota = s[s.index.str.startswith("Kota")][ind].dropna()
        kab = s[~s.index.str.startswith("Kota")][ind].dropna()
        if len(kota) >= 3 and len(kab) >= 3:
            u, p = stats.mannwhitneyu(kota, kab, alternative="two-sided")
            baris.append(dict(uji="Kota vs kabupaten", indikator=ind, statistik=float(u), p=float(p), n=len(kota) + len(kab)))
    out = pd.DataFrame(baris)
    if len(out):
        out["p_holm"] = holm(out["p"].tolist())
    return out


def uji_perubahan_rasio(df: pd.DataFrame, t0: int, t1: int) -> pd.DataFrame:
    """Wilcoxon berpasangan: apakah rasio fasilitas tiap wilayah berubah dari t0 ke t1 (Holm)."""
    baris = []
    for nama in NAMA_RASIO.values():
        ada = df[(df["indikator"] == nama) & df["nilai"].notna()]["tahun"]
        if ada.empty:
            continue
        a0 = max(t0, int(ada.min()))                      # indikator yang mulai belakangan dibandingkan dari tahun pertamanya
        w = df[(df["indikator"] == nama) & df["tahun"].isin([a0, t1])].pivot_table(index="kabupaten_kota", columns="tahun", values="nilai")
        if a0 not in w.columns or t1 not in w.columns or a0 == t1:
            continue
        w = w.dropna()
        if len(w) >= 6 and (w[a0] != w[t1]).any():
            _, p = stats.wilcoxon(w[a0], w[t1])
            baris.append(dict(indikator=nama, n=len(w), tahun0=a0, median_t0=float(w[a0].median()), median_t1=float(w[t1].median()),
                              wilayah_naik=int((w[t1] > w[a0]).sum()), wilayah_turun=int((w[t1] < w[a0]).sum()), p=float(p)))
    out = pd.DataFrame(baris)
    if len(out):
        out["p_holm"] = holm(out["p"].tolist())
    return out


def tipologi(df: pd.DataFrame, tahun: int, ind_kondisi: str) -> pd.DataFrame:
    """Median split: skor fasilitas gabungan (rata-rata z-score rasio klaster) x indikator kondisi. -> kabupaten_kota, skor, kondisi, kelompok."""
    f = df[(df["tahun"] == tahun) & df["indikator"].isin([NAMA_RASIO[d] for d in NAMA_RASIO if KODE[d] in KOLOM_KLASTER])].pivot_table(
        index="kabupaten_kota", columns="indikator", values="nilai", aggfunc="first").dropna()
    z = (f - f.mean()) / f.std(ddof=0).replace(0, 1)
    skor = z.mean(axis=1).rename("skor")
    k = df[(df["tahun"] == tahun) & (df["indikator"] == ind_kondisi)].set_index("kabupaten_kota")["nilai"].rename("kondisi")
    t = pd.concat([skor, k], axis=1).dropna()
    if t.empty:
        return t
    fas_tinggi = t["skor"] >= t["skor"].median()
    kon_tinggi = t["kondisi"] >= t["kondisi"].median()
    t["kelompok"] = np.select(
        [fas_tinggi & ~kon_tinggi, fas_tinggi & kon_tinggi, ~fas_tinggi & ~kon_tinggi, ~fas_tinggi & kon_tinggi],
        ["Fasilitas di atas median, kondisi di bawah median", "Fasilitas di atas median, kondisi di atas median",
         "Fasilitas di bawah median, kondisi di bawah median", "Fasilitas di bawah median, kondisi di atas median"], default="")
    return t.reset_index()


# ------------------------------------------------------------------ what-if penambahan fasilitas
def whatif_tambah(model: dict, dasar_2025: pd.DataFrame, penduduk: pd.Series, wilayah: str, tambah: dict) -> dict:
    """dasar_2025: baris wilayah, kolom kode pendek berisi JUMLAH fasilitas (bukan rasio) tahun dasar.
    penduduk: ribu jiwa per wilayah pada tahun yang dipakai sebagai penyebut. tambah: kode pendek -> unit tambahan.
    Peringkat dan klaster dibandingkan dengan wilayah lain yang tidak berubah."""
    jumlah = dasar_2025[KOLOM_KLASTER + ["rs_khusus"]].copy() if "rs_khusus" in dasar_2025 else dasar_2025[KOLOM_KLASTER].copy()
    pend = penduduk.reindex(jumlah.index)
    awal = jumlah.div(pend, axis=0) * 100
    baru_jumlah = jumlah.copy()
    for kode, n in tambah.items():
        if kode in baru_jumlah.columns:
            baru_jumlah.loc[wilayah, kode] = baru_jumlah.loc[wilayah, kode] + n
    baru = baru_jumlah.div(pend, axis=0) * 100
    hasil = []
    for kode in KOLOM_KLASTER:
        sebelum, sesudah = awal.at[wilayah, kode], baru.at[wilayah, kode]
        median = awal[kode].median()
        urut0 = int((awal[kode] > sebelum).sum()) + 1
        urut1 = int((awal[kode].drop(wilayah) > sesudah).sum()) + 1
        hasil.append(dict(kode=kode, jumlah_awal=float(jumlah.at[wilayah, kode]), tambah=float(tambah.get(kode, 0)),
                          rasio_awal=float(sebelum), rasio_baru=float(sesudah), median_jatim=float(median),
                          peringkat_awal=urut0, peringkat_baru=urut1, n=int(awal[kode].notna().sum()),
                          butuh_median=int(max(0, math.ceil(median * pend[wilayah] / 100 - jumlah.at[wilayah, kode])))))
    kl0 = tetapkan_klaster(model, awal.loc[[wilayah]]).iloc[0]
    kl1 = tetapkan_klaster(model, baru.loc[[wilayah]]).iloc[0]
    return dict(tabel=pd.DataFrame(hasil), klaster_awal=kl0, klaster_baru=kl1, penduduk=float(pend[wilayah]))
