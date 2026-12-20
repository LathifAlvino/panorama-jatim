"""
Perhitungan topik Kependudukan. Murni pandas/numpy (tanpa Streamlit) supaya bisa diuji sendiri.
Rumusnya sama dengan dashboard-jatim Topik 1: tools/export_topik1.py (forecast) dan js/topik1/*.js (KPI, laju, skenario, insight).

- Forecast: regresi linear per wilayah pada data 2020-2025 (basis SP2020), untuk 2027-2029; 2026 dipakai sebagai validasi.
  Seperti export_topik1.py, hasil forecast dan kemiringan dibulatkan 3 desimal. Nilai data sumber TIDAK diubah.
- Laju pertumbuhan tahunan = (nilai tahun ini / nilai tahun lalu - 1) x 100.
"""
import math
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

JATIM = "Jawa Timur"
INDIKATOR = "Jumlah penduduk"
SATUAN = "ribu jiwa"
INDIKATOR_LAJU = "Laju pertumbuhan penduduk"
SP = 2020                      # tahun awal data latih (basis SP2020)
LATIH = (2020, 2025)
FY = [2027, 2028, 2029]        # tahun forecast


# ------------------------------------------------------------------ format angka (gaya Indonesia, pembulatan setengah ke atas seperti toLocaleString/toFixed di dashboard asli)
def _fmt(x, d: int, ribuan: bool) -> str:
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    q = Decimal(float(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:,.{d}f}" if ribuan else f"{q:.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def rb(x):                     # ribu jiwa, 1 desimal
    return _fmt(x, 1, True)


def pc(x):                     # persen / angka 2 desimal
    return _fmt(x, 2, False)


def jt(x):                     # ribu jiwa -> juta jiwa
    return "–" if x is None else _fmt(x / 1000, 2, True) + " juta"


def tr(x):                     # selisih bertanda
    return ("+" if x >= 0 else "") + rb(x)


def nf(x, d):
    return _fmt(x, d, True)


# ------------------------------------------------------------------ struktur data
@dataclass
class Wil:
    n: str
    y: list                    # penduduk per tahun (ribu jiwa), selaras dengan Data.yrs
    f: list                    # forecast FY
    v: float                   # forecast untuk tahun terakhir data (validasi)
    s: float                   # kemiringan (ribu jiwa per tahun)
    r: float                   # R2
    @property
    def kota(self):
        return self.n.startswith("Kota")
    @property
    def jenis(self):
        return "Kota" if self.kota else "Kabupaten"


@dataclass
class Data:
    yrs: list
    p: Wil                     # total Jawa Timur
    w: list = field(default_factory=list)   # 38 kabupaten/kota

    @property
    def ly(self):
        return self.yrs[-1]

    @property
    def lf(self):
        return FY[-1]

    def val(self, w: Wil, y: int):
        return w.y[self.yrs.index(y)]

    def laju(self, w: Wil, y: int):
        return None if y <= self.yrs[0] else (self.val(w, y) / self.val(w, y - 1) - 1) * 100

    def cagr(self, w: Wil):    # laju rata-rata per tahun sejak SP2020 (%)
        return ((self.val(w, self.ly) / self.val(w, SP)) ** (1 / (self.ly - SP)) - 1) * 100

    def wil(self, nama: str) -> Wil:
        return self.p if nama == JATIM else next(x for x in self.w if x.n == nama)


def _blok(nama: str, s: pd.Series, yrs: list) -> Wil:
    g = s[(s.index >= LATIH[0]) & (s.index <= LATIH[1])]
    x, z = g.index.astype(float), g.values.astype(float)
    b, a = np.polyfit(x, z, 1)
    r2 = float(np.corrcoef(x, z)[0, 1] ** 2)
    return Wil(nama, [round(float(s[y]), 3) for y in yrs], [round(float(a + b * y), 3) for y in FY],
               round(float(a + b * yrs[-1]), 3), round(float(b), 3), round(r2, 3))


def siapkan(df: pd.DataFrame) -> Data:
    """df: kolom kabupaten_kota, tahun, nilai (indikator Jumlah penduduk; baris Jawa Timur = total provinsi)."""
    d = df.dropna(subset=["nilai"]).copy()
    d["tahun"] = d["tahun"].astype(int)
    d["nilai"] = d["nilai"].astype(float)
    yrs = sorted(d["tahun"].unique().tolist())
    lebar = d.pivot(index="tahun", columns="kabupaten_kota", values="nilai")
    if JATIM not in lebar.columns:
        raise ValueError("Baris Jawa Timur (total provinsi) tidak ada di data.")
    nama = sorted(c for c in lebar.columns if c != JATIM)
    if len(nama) != 38:
        raise ValueError(f"Jumlah wilayah {len(nama)} (harus 38).")
    if lebar.loc[yrs].isna().any().any():
        raise ValueError("Ada tahun tanpa nilai untuk sebagian wilayah; data tidak diisi otomatis.")
    return Data(yrs, _blok(JATIM, lebar[JATIM], yrs), [_blok(n, lebar[n], yrs) for n in nama])


# ------------------------------------------------------------------ skenario what-if
def skenario(w: Wil, ly_nilai: float, adj: float) -> list:
    """Laju tiap tahun forecast ditambah adj poin persen (sama dengan scen1 di whatif.js)."""
    b, v, out = ly_nilai, ly_nilai, []
    for f in w.f:
        g = f / b - 1
        b = f
        v = v * (1 + g + adj / 100)
        out.append(v)
    return out


def prioritas(D: Data) -> list:
    """Wilayah diurutkan dari laju proyeksi tahun pertama tertinggi."""
    return sorted(D.w, key=lambda w: -(w.f[0] / D.val(w, D.ly)))


# ------------------------------------------------------------------ KPI ringkasan
def kpi_ringkasan(D: Data, y: int) -> dict:
    P = D.p
    pv = D.val(P, y)
    dp = pv - D.val(P, y - 1) if y > D.yrs[0] else None
    A = sorted(D.w, key=lambda w: -D.val(w, y))
    G = sorted(D.w, key=lambda w: -D.laju(w, y)) if y > D.yrs[0] else None
    return dict(pv=pv, dp=dp, laju=None if dp is None else dp / (pv - dp) * 100, terbanyak=A[0], tersedikit=A[-1],
                g_hi=None if G is None else G[0], g_lo=None if G is None else G[-1],
                f_akhir=P.f[-1], f_selisih=P.f[-1] - D.val(P, D.ly), slope=P.s, r2=P.r)


# ------------------------------------------------------------------ insight (temuan dan rekomendasi, dihitung dari data)
def _ins(D: Data) -> dict:
    A = sorted(D.w, key=lambda w: -D.val(w, D.ly))
    C = sorted(D.w, key=lambda w: -D.cagr(w))
    kab = [w for w in D.w if not w.kota]
    kot = [w for w in D.w if w.kota]
    rata = lambda a: sum(a) / len(a)
    return dict(A=A, C=C, ck=rata([D.cagr(w) for w in kab]), co=rata([D.cagr(w) for w in kot]),
                turun=sum(1 for w in D.w if D.laju(w, SP) < 0), flat=[w for w in D.w if w.r < .5],
                top5=sum(D.val(x, D.ly) for x in A[:5]) / D.val(D.p, D.ly) * 100)


def _nl(a, f):
    return ", ".join(f"<b>{x.n}</b> ({f(x)})" for x in a)


def temuan(D: Data) -> list:
    I, P, ly = _ins(D), D.p, D.ly
    return [
        f"Penduduk Jawa Timur {ly} (angka proyeksi BPS) sekitar <b>{jt(D.val(P, ly))} jiwa</b>, tumbuh <b>{pc(D.laju(P, ly))}%</b> dari {ly - 1}.",
        f"Tiga wilayah terbanyak: {_nl(I['A'][:3], lambda x: rb(D.val(x, ly)) + ' ribu')}. Lima wilayah terbanyak menampung <b>{pc(I['top5'])}%</b> penduduk Jatim.",
        f"Tiga wilayah tersedikit: {_nl(I['A'][-3:], lambda x: rb(D.val(x, ly)) + ' ribu')}.",
        f"Laju rata-rata {SP}–{ly} tertinggi: {_nl(I['C'][:3], lambda x: pc(D.cagr(x)) + '% per tahun')}; terendah: {_nl(I['C'][-3:], lambda x: pc(D.cagr(x)) + '% per tahun')}.",
        f"Rata-rata laju kota <b>{pc(I['co'])}%</b> per tahun, kabupaten <b>{pc(I['ck'])}%</b> per tahun ({SP}–{ly}).",
        f"Patahan data 2019 → 2020: {I['turun']} dari 38 wilayah tercatat turun karena perubahan basis data setelah SP2020, bukan penurunan penduduk sebenarnya.",
        f"Forecast {D.lf}: Jawa Timur sekitar <b>{jt(P.f[-1])} jiwa</b> ({tr(P.f[-1] - D.val(P, ly))} ribu dari {ly}).",
        "Wilayah dengan tren hampir datar (R² &lt; 0,5; forecast kurang andal): "
        + (_nl(I["flat"], lambda x: "R² " + pc(x.r)) if I["flat"] else "tidak ada") + ".",
    ]


def rekomendasi(D: Data) -> list:
    I, ly = _ins(D), D.ly
    hi = prioritas(D)[:3]
    return [
        "<b>Perencanaan layanan publik:</b> prioritaskan antisipasi kebutuhan layanan (kesehatan, pendidikan, infrastruktur digital) di wilayah "
        f"dengan laju proyeksi tertinggi: {_nl(hi, lambda x: pc((x.f[0] / D.val(x, ly) - 1) * 100) + '% pada ' + str(FY[0]))}.",
        f"<b>Wilayah terpadat:</b> {_nl(I['A'][:3], lambda x: rb(D.val(x, ly)) + ' ribu')} memuat porsi besar penduduk Jatim; kapasitas layanan di sana perlu dipantau.",
        f"<b>Wilayah bertumbuh lambat:</b> {_nl(I['C'][-3:], lambda x: pc(D.cagr(x)) + '%')}; perlu kajian lanjutan (migrasi keluar, struktur usia) sebelum menyusun kebijakan.",
        f"<b>Kualitas data:</b> gunakan data {SP} ke atas untuk analisis tren agar tidak terpengaruh patahan SP2020, dan konfirmasi angka {ly} (proyeksi BPS) setelah rilis resmi.",
        "<b>Pemutakhiran forecast:</b> forecast dihitung ulang otomatis dari tabel pdd_penduduk setiap data diperbarui (lewat menu ETL atau skrip pemuat); "
        "regresi linear bersifat indikatif karena hanya memakai 6 titik data.",
    ]


def mape_validasi(D: Data) -> float:
    return sum(abs(w.v - D.val(w, D.ly)) / D.val(w, D.ly) * 100 for w in D.w) / len(D.w)


# ------------------------------------------------------------------ tabel wilayah
def tabel(D: Data) -> pd.DataFrame:
    ly, P = D.ly, D.p
    def baris(w, prov=False):
        return {"Wilayah": w.n if not prov else "Provinsi Jatim", f"Penduduk {ly} (ribu)": D.val(w, ly), f"Laju {ly} (%)": D.laju(w, ly),
                f"Laju rata-rata {SP}–{ly} (%/thn)": D.cagr(w), f"Pangsa {ly} (%)": D.val(w, ly) / D.val(P, ly) * 100,
                f"Forecast {D.lf} (ribu)": w.f[-1], f"Laju proyeksi {FY[0]} (%)": (w.f[0] / D.val(w, ly) - 1) * 100, "R² model": w.r}
    return pd.DataFrame([baris(P, True)] + [baris(w) for w in D.w])


# ------------------------------------------------------------------ klaster wilayah (untuk drill down dan what-if seperti topik lain)
KLASTER_URUT = ["Populasi Tinggi", "Populasi Sedang", "Populasi Rendah"]
KLASTER_WARNA = {"Populasi Tinggi": "#12312E", "Populasi Sedang": "#0F9D8A", "Populasi Rendah": "#9BD3C8"}


def klaster(D: Data, k: int = 3) -> pd.DataFrame:
    """Klaster 38 kabupaten/kota dengan K-Means (numpy, deterministik) pada dua fitur yang distandardisasi: penduduk tahun terakhir
    (ribu jiwa) dan laju rata-rata sejak SP2020 (% per tahun). Pusat awal diambil dari kuantil penduduk. Klaster diberi nama dari
    urutan rata-rata penduduknya. Dibuat Panorama dari data pdd_penduduk, bukan dari tabel klaster tim."""
    x = np.array([[D.val(w, D.ly), D.cagr(w)] for w in D.w], dtype=float)
    z = (x - x.mean(axis=0)) / x.std(axis=0, ddof=0)
    urut = np.argsort(x[:, 0])
    pusat = z[urut[[int(len(z) * (2 * i + 1) / (2 * k)) for i in range(k)]]].copy()
    for _ in range(100):
        lab = ((z[:, None, :] - pusat[None, :, :]) ** 2).sum(axis=2).argmin(axis=1)
        baru = np.array([z[lab == i].mean(axis=0) if (lab == i).any() else pusat[i] for i in range(k)])
        if np.allclose(baru, pusat):
            break
        pusat = baru
    rata = [x[lab == i, 0].mean() if (lab == i).any() else -1 for i in range(k)]
    nama = {i: KLASTER_URUT[r] for r, i in enumerate(sorted(range(k), key=lambda i: -rata[i]))}
    return pd.DataFrame({"kabupaten_kota": [w.n for w in D.w], "label": [nama[i] for i in lab],
                         "penduduk": x[:, 0], "laju": x[:, 1]})


def data_mesin(D: Data):
    """Bentuk data panjang untuk mesin dashboard bersama (core.engine): df, klaster, prakiraan.
    Indikator: Jumlah penduduk (ribu jiwa) dan Laju pertumbuhan penduduk (%). Baris Jawa Timur = acuan provinsi."""
    baris, prak = [], []
    for w in [D.p] + D.w:
        for y in D.yrs:
            baris.append((w.n, y, INDIKATOR, D.val(w, y), SATUAN))
            if y > D.yrs[0]:
                baris.append((w.n, y, INDIKATOR_LAJU, D.laju(w, y), "%"))
        for y, v in zip(FY, w.f):
            prak.append((w.n, y, INDIKATOR, v))
    kol = ["kabupaten_kota", "tahun", "indikator", "nilai", "satuan"]
    df = pd.DataFrame(baris, columns=kol)
    df["kelompok"] = None
    return df, klaster(D), pd.DataFrame(prak, columns=["kabupaten_kota", "tahun", "indikator", "nilai"])
