"""
Perhitungan topik Infrastruktur Jalan. Murni pandas/numpy (tanpa Streamlit) supaya bisa diuji sendiri.
Rumusnya sama dengan dashboard-jatim Topik 3: js/topik3/*.js (KPI, kondisi jalan, proyeksi, what-if, insight)
dan tools/export_topik3.py (penyusunan data per wilayah).

Susunan data:
- panjang jalan per wilayah-tahun: [negara, provinsi, kab/kota, jumlah] dalam km (None = tidak tersedia di sumber, bukan 0);
- kondisi jalan hanya untuk jalan provinsi, per ruas dan per periode (2024, 2025-S1, 2025-S2): baik, sedang, rusak ringan, rusak berat;
- forecast jalan provinsi per wilayah (tabel jalan_forecast; tahun forecast dibaca dari tabelnya).
"""
import math
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

import numpy as np
import pandas as pd

JATIM = "Jawa Timur"
KONDISI = ["Baik", "Sedang", "Rusak ringan", "Rusak berat"]            # label tampilan
KONDISI_DB = ["Baik", "Sedang", "Rusak Ringan", "Rusak Berat"]         # isi kolom `kondisi` di database
KOLOM = ["jalan_negara", "jalan_provinsi", "jalan_kabupaten_kota", "jumlah_jalan"]   # urutan indeks 0..3
# ukuran peringkat: (label, indeks kolom)
UKURAN = [("Jalan provinsi (km)", 1), ("Jalan kab/kota (km)", 2), ("Jumlah jalan (km)", 3), ("Jalan negara (km)", 0)]
THN_LONJAKAN = (2023, 2024)    # pasangan tahun untuk "perubahan jalan provinsi" (data BPS 2024 diganti data Dinas PU Bina Marga)
PER_ACUAN = "2024"             # periode kondisi pembanding untuk KPI "vs 2024"
LATIH_DARI = 2021              # awal data latih forecast (info metodologi)
SKENARIO = [
    "Regresi linear + perubahan level (model utama)",
    "Tetap di level terakhir (naive)",
]


# ------------------------------------------------------------------ format angka (gaya Indonesia, pembulatan setengah ke atas seperti toFixed/toLocaleString di dashboard asli)
def _fmt(x, d: int, ribuan: bool) -> str:
    """ribuan=True meniru toLocaleString (membulatkan dari angka desimal terpendek, mis. 10,45 -> 10,5);
    ribuan=False meniru toFixed (membulatkan dari nilai biner persisnya, mis. 10,45 -> 10,4)."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    q = Decimal(repr(float(x)) if ribuan else float(x)).quantize(Decimal(1).scaleb(-d), rounding=ROUND_HALF_UP)
    s = f"{q:,.{d}f}" if ribuan else f"{q:.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def km1(x):                    # km, 1 desimal, pemisah ribuan
    return _fmt(x, 1, True)


def p2(x):                     # angka 2 desimal tanpa pemisah ribuan (persen, poin)
    return _fmt(x, 2, False)


def fmt(x):                    # bilangan bulat dengan pemisah ribuan
    return _fmt(x, 0, True)


def f1(x):                     # 1 desimal tanpa pemisah ribuan (dipakai kalimat insight)
    return _fmt(x, 1, False)


def sg(x, d: int = 1):         # selisih bertanda (hanya nilai positif diberi +)
    return ("+" if x > 0 else "") + _fmt(x, d, False)


def per_lbl(p: str) -> str:    # "2025-S1" -> "2025 S1"
    return str(p).replace("-", " ")


def daftar_dan(nama: list) -> str:     # "A, B dan C"
    s = ", ".join(nama)
    i = s.rfind(", ")
    return s if i < 0 else s[:i] + " dan " + s[i + 2:]


# ------------------------------------------------------------------ struktur data
@dataclass
class Wil:
    n: str
    y: list                    # [tahun][negara, provinsi, kab/kota, jumlah] (km; None = tidak tersedia)
    f: list                    # forecast jalan provinsi, selaras dengan Data.fy (None bila tidak ada)

    @property
    def kota(self):
        return self.n.startswith("Kota")

    @property
    def jenis(self):
        return "Kota" if self.kota else "Kabupaten"


@dataclass
class Data:
    yrs: list
    fy: list
    per: list
    p: Wil                                                  # total Provinsi Jawa Timur
    w: list = field(default_factory=list)                   # kabupaten/kota
    ruas: pd.DataFrame = None                               # kolom: wil, per, ruas, baik, sedang, rr, rb (km)
    _rows: dict = field(default_factory=dict)
    _idx: dict = field(default_factory=dict)

    @property
    def ly(self):
        return self.yrs[-1]

    @property
    def lp(self):
        return self.per[-1]

    @property
    def lf(self):
        return self.fy[-1]

    def wil(self, nama: str) -> Wil:
        return self.p if nama == JATIM else self._idx[nama]

    def val(self, w: Wil, m: int, y: int):
        return w.y[self.yrs.index(y)][m]

    def rows(self, n: str, per: str) -> list:
        """Ruas jalan provinsi satu wilayah (atau seluruh Jawa Timur) pada satu periode: [(ruas, baik, sedang, rr, rb)]."""
        if n == JATIM:
            return [r for (_, p), v in self._rows.items() if p == per for r in v]
        return self._rows.get((n, per), [])

    def kond(self, n: str, per: str) -> dict:
        v = [0.0, 0.0, 0.0, 0.0]
        for r in self.rows(n, per):
            for i in range(4):
                v[i] += r[i + 1]
        t = sum(v)
        rusak = v[2] + v[3]
        return {"v": v, "t": t, "rusak": rusak,
                "baik": v[0] / t * 100 if t else None, "prusak": rusak / t * 100 if t else None}

    def mantap(self, q: dict):
        """Jalan mantap = baik + sedang (%)."""
        return q["baik"] + q["v"][1] / q["t"] * 100

    def jenis_ok(self, w: Wil, jenis: str) -> bool:
        return jenis == "Semua" or w.jenis == jenis

    def wilayah_kondisi(self, per: str) -> list:
        """Wilayah yang punya data kondisi jalan provinsi pada periode itu, [(Wil, kond)]."""
        out = []
        for w in self.w:
            q = self.kond(w.n, per)
            if q["t"] > 0:
                out.append((w, q))
        return out


def _angka(x):
    return None if pd.isna(x) else round(float(x), 2)


def _urut_nama(n: str) -> str:
    """Urutan wilayah sama seperti berkas sumber (menurut nama tanpa awalan 'Kabupaten')."""
    return n[len("Kabupaten "):] if n.startswith("Kabupaten ") else n


def siapkan(pj: pd.DataFrame, kd: pd.DataFrame, fc: pd.DataFrame) -> Data:
    """pj = jalan_panjang, kd = jalan_kondisi_provinsi, fc = jalan_forecast (baris Jawa Timur = total provinsi)."""
    if pj.empty:
        raise ValueError("tabel jalan_panjang kosong")
    pj = pj.copy()
    pj["tahun"] = pj["tahun"].astype(int)
    for c in KOLOM:
        pj[c] = pd.to_numeric(pj[c], errors="coerce")
    if JATIM not in set(pj["kabupaten_kota"]):
        raise ValueError("baris 'Jawa Timur' (total provinsi) tidak ada di jalan_panjang")
    yrs = sorted(int(t) for t in pj["tahun"].unique())
    fc = fc.copy()
    fc["tahun"] = fc["tahun"].astype(int)
    fc["jalan_provinsi_forecast"] = pd.to_numeric(fc["jalan_provinsi_forecast"], errors="coerce")
    fy = sorted(int(t) for t in fc["tahun"].unique())
    if not fy:
        raise ValueError("tabel jalan_forecast kosong (jalankan python database/muat_data.py)")
    if kd is None or kd.empty:
        raise ValueError("tabel jalan_kondisi_provinsi kosong (jalankan python database/muat_data.py)")

    def blok(n: str) -> Wil:
        s = pj[pj["kabupaten_kota"] == n].set_index("tahun")
        f = fc[fc["kabupaten_kota"] == n].set_index("tahun")["jalan_provinsi_forecast"]
        return Wil(n,
                   [[_angka(s.loc[t, c]) if t in s.index else None for c in KOLOM] for t in yrs],
                   [_angka(f[t]) if t in f.index else None for t in fy])

    nama = sorted((n for n in pj["kabupaten_kota"].unique() if n != JATIM), key=_urut_nama)
    D = Data(yrs=yrs, fy=fy, per=[], p=blok(JATIM), w=[blok(n) for n in nama])
    D._idx = {w.n: w for w in D.w}

    # kondisi jalan provinsi per ruas: satu baris per (wilayah, periode, ruas) dengan empat kolom kondisi
    k = kd.copy()
    k["periode"] = k["periode"].astype(str)
    k["km"] = pd.to_numeric(k["km"], errors="coerce")
    wide = (k.pivot_table(index=["kabupaten_kota", "periode", "nama_ruas"], columns="kondisi", values="km", aggfunc="sum", fill_value=0.0)
             .reindex(columns=KONDISI_DB, fill_value=0.0).round(2).reset_index())
    wide.columns = ["wil", "per", "ruas", "baik", "sedang", "rr", "rb"]
    D.ruas = wide
    D.per = sorted(wide["per"].unique())
    for (n, p), g in wide.groupby(["wil", "per"], sort=False):
        D._rows[(n, p)] = [(r.ruas, r.baik, r.sedang, r.rr, r.rb) for r in g.itertuples(index=False)]
    return D


# ------------------------------------------------------------------ ringkasan: KPI, peringkat
def tabel_kpi(D: Data, y: int) -> dict:
    """Angka-angka kartu pada bagian Ringkasan untuk tahun y."""
    P = D.p.y[D.yrs.index(y)]
    Q = D.p.y[D.yrs.index(y - 1)] if y > D.yrs[0] else None
    dp = P[1] - Q[1] if Q else None
    k = D.kond(JATIM, D.lp)
    k24 = D.kond(JATIM, PER_ACUAN) if PER_ACUAN in D.per else None
    return {"P": P, "dp": dp, "k": k, "k24": k24,
            "n_prov": sum(1 for w in D.w if (D.val(w, 1, y) or 0) > 0),
            "dF": D.p.f[-1] - D.p.y[D.yrs.index(D.ly)][1] if D.p.f and D.p.f[-1] is not None else None}


def delta_poin(x, z) -> str:
    d = x - z
    return ("▲ " if d > 0 else "▼ " if d < 0 else "■ ") + p2(abs(d)) + " poin vs " + PER_ACUAN


def peringkat(D: Data, y: int, m: int, jenis: str) -> list:
    """Wilayah bernilai pada ukuran m (indeks kolom) dan tahun y, urut naik: [(Wil, nilai)]."""
    F = [(w, D.val(w, m, y)) for w in D.w if D.jenis_ok(w, jenis) and D.val(w, m, y) is not None]
    return sorted(F, key=lambda t: t[1])


# ------------------------------------------------------------------ peta
def ukuran_peta(D: Data) -> list:
    """(label, fungsi(w, y), jenis warna) -- 0 = km (biru/teal), 1 = persen baik (hijau tinggi), 2 = persen rusak (merah tinggi)."""
    pl = D.lp
    return [
        ("Jalan provinsi (km)", lambda w, y: D.val(w, 1, y), 0),
        ("Jalan kab/kota (km)", lambda w, y: D.val(w, 2, y), 0),
        ("Jumlah jalan (km)", lambda w, y: D.val(w, 3, y), 0),
        ("Jalan negara (km)", lambda w, y: D.val(w, 0, y), 0),
        (f"Jalan baik, {per_lbl(pl)} (%)", lambda w, y: D.kond(w.n, pl)["baik"], 1),
        (f"Jalan rusak, {per_lbl(pl)} (%)", lambda w, y: D.kond(w.n, pl)["prusak"], 2),
    ]


# ------------------------------------------------------------------ tren
def perubahan_lonjakan(D: Data) -> list:
    """Perubahan jalan provinsi 2023 -> 2024 per wilayah (km), hanya yang berubah >= 0,05; urut naik: [(nama, selisih)]."""
    a, b = THN_LONJAKAN
    if a not in D.yrs or b not in D.yrs:
        return []
    o = [(w.n, D.val(w, 1, b) - D.val(w, 1, a)) for w in D.w]
    return sorted([x for x in o if abs(x[1]) >= 0.05], key=lambda t: t[1])


# ------------------------------------------------------------------ proyeksi
def proyeksi(D: Data, w: Wil, skenario: int) -> dict:
    """Skenario 0 = regresi linear + perubahan level (model utama, hasil tabel jalan_forecast); 1 = tetap di level terakhir (naive).
    Pita galat = simpangan baku perubahan tahunan historis x akar jarak tahun (melebar ke depan); indikatif, bukan selang kepercayaan."""
    A = [r[1] if r[1] is not None else 0.0 for r in w.y]
    last = A[-1]
    naif = [last] * len(D.fy)
    pilih, lain = (list(w.f), naif) if skenario == 0 else (naif, list(w.f))
    dif = np.diff(A)
    sd = float(np.std(dif, ddof=1)) if len(dif) > 1 else 0.0
    gal = [sd * math.sqrt(i + 1) for i in range(len(D.fy))]
    return {"A": A, "last": last, "pilih": pilih, "lain": lain, "gal": gal, "sd": sd}


# ------------------------------------------------------------------ what-if
def skenario_perbaikan(q: dict, pr: float, pb: float) -> dict:
    """Jalan rusak ringan diperbaiki pr, rusak berat diperbaiki pb (0-1): yang diperbaiki berubah menjadi baik. Linear, bukan prediksi."""
    dr, db = q["v"][2] * pr, q["v"][3] * pb
    ps = [q["v"][0] + dr + db, q["v"][1], q["v"][2] - dr, q["v"][3] - db]
    return {"dr": dr, "db": db, "diperbaiki": dr + db, "ps": ps}


def prioritas(D: Data, n: int, pr: float, pb: float) -> dict:
    """Perbaikan di n wilayah dengan jalan rusak (ringan + berat) terpanjang."""
    R = sorted(D.wilayah_kondisi(D.lp), key=lambda t: -t[1]["rusak"])
    top = R[:n]
    J = D.kond(JATIM, D.lp)
    rep = lambda q: q["v"][2] * pr + q["v"][3] * pb
    tot = sum(rep(q) for _, q in top)
    return {"R": R, "top": top, "J": J, "rep": rep, "tot": tot,
            "baik_baru": (J["v"][0] + tot) / J["t"] * 100,
            "cakupan": sum(q["rusak"] for _, q in top) / J["rusak"] * 100}


# ------------------------------------------------------------------ insight (kalimat dihitung otomatis dari data)
class Ins:
    """Angka-angka yang dipakai kalimat insight."""


def ins(D: Data) -> Ins:
    I = Ins()
    Y, ly = D.yrs, D.ly
    idx = Y.index
    I.yj = next((y for y in reversed(Y) if D.p.y[idx(y)][3] is not None and D.p.y[idx(y)][2] is not None), ly)
    I.P, I.PL = D.p.y[idx(I.yj)], D.p.y[idx(ly)]
    I.tJ = [r[1] for r in D.p.y]
    I.sP, I.sK = I.P[1] / I.P[3] * 100, I.P[2] / I.P[3] * 100
    # lonjakan jalan provinsi
    yo = [(Y[i + 1], I.tJ[i + 1] - I.tJ[i]) for i in range(len(Y) - 1)]
    big = yo[0]
    for x in yo[1:]:
        if abs(x[1]) > abs(big[1]):
            big = x
    I.big_y, I.big_d = big
    I.after = next((d for y, d in yo if y == I.big_y + 1), None)
    I.dw = sorted(((w.n, D.val(w, 1, I.big_y) - D.val(w, 1, I.big_y - 1)) for w in D.w), key=lambda t: -t[1])
    I.naik = [x for x in I.dw if x[1] > 0.05]
    # kondisi jalan
    I.q = [D.kond(JATIM, p) for p in D.per]
    I.q0, I.qL = I.q[0], I.q[-1]
    I.m0, I.mL = D.mantap(I.q0), D.mantap(I.qL)
    # konsentrasi jalan rusak
    R = D.wilayah_kondisi(D.lp)
    I.by_km = sorted(R, key=lambda t: -t[1]["rusak"])
    I.top5 = I.by_km[:5]
    I.by_pct = sorted([x for x in R if x[1]["t"] >= 20], key=lambda t: -t[1]["prusak"])[:3]
    I.sh5 = sum(q["rusak"] for _, q in I.top5) / I.qL["rusak"] * 100
    # forecast
    base = lambda w: D.val(w, 1, ly)
    I.fc = [(w.n, [f - base(w) for f in w.f]) for w in D.w if all(f is not None for f in w.f)]
    mx = I.fc[0]
    for x in I.fc[1:]:
        if abs(x[1][-1]) > abs(mx[1][-1]):
            mx = x
    I.mx = mx
    I.dekat = sum(1 for _, dd in I.fc if all(abs(v) < 1 for v in dd))
    # wilayah tanpa jalan provinsi
    I.z = [w.n for w in D.w if D.val(w, 1, ly) == 0]
    a = THN_LONJAKAN[0]
    I.z0 = sum(1 for w in D.w if a in Y and D.val(w, 1, a) == 0)
    return I


def temuan(D: Data, I: Ins) -> list:
    """Enam temuan utama: [{judul, teks (HTML), catatan}]. Grafik tiap temuan dibuat di page.py."""
    b = lambda s: f"<b>{s}</b>"
    ly, fy = D.ly, D.fy
    ql, q0 = I.qL, I.q0
    out = []
    # 1
    out.append({
        "judul": "Jalan provinsi hanya sebagian kecil jaringan jalan Jawa Timur" if I.sP < 10
        else "Jalan provinsi adalah bagian signifikan jaringan jalan Jawa Timur",
        "teks": f"Dari {b(fmt(I.P[3]) + ' km')} jalan Jawa Timur ({I.yj}), jalan provinsi {b(km1(I.P[1]) + ' km (' + f1(I.sP) + '%)')}; "
                f"jalan kabupaten/kota {b(f1(I.sK) + '%')}. Kondisi jalan yang tersedia di dashboard ini hanya mencakup bagian kecil tersebut.",
        "catatan": f"Komposisi panjang jalan Jawa Timur {I.yj} (km)."})
    # 2
    tJ = I.tJ
    naik3 = ", ".join(f"{b(n)} ({sg(d)})" for n, d in I.dw[:3])
    out.append({
        "judul": f"Perubahan jalan provinsi terbesar terjadi pada {I.big_y - 1} → {I.big_y}",
        "teks": f"Jalan provinsi Jatim berubah {b(sg(I.big_d) + ' km')} ({km1(tJ[D.yrs.index(I.big_y - 1)])} → {km1(tJ[D.yrs.index(I.big_y)])} km); "
                f"{len(I.naik)} wilayah bertambah, terbesar: {naik3}. Setelahnya {I.big_y} → {I.big_y + 1} hanya "
                f"{(sg(I.after) + ' km') if I.after is not None else '–'}. Angka BPS 2024 sama dengan 2023 (belum diperbarui), jadi 2024 memakai data "
                f"Dinas PU Bina Marga; karena itu perubahan terlihat di {I.big_y - 1} → {I.big_y}, bukan di 2025.",
        "catatan": f"Jalan provinsi Jawa Timur (km), {D.yrs[0]}–{ly}. Dugaan: penambahan berasal dari penetapan ruas baru, belum diuji dengan SK penetapan ruas."})
    # 3
    if ql["baik"] < q0["baik"] - 0.05:
        j3 = "Jalan baik menurun, tetapi bergeser ke kondisi sedang" if abs(I.mL - I.m0) < 1.5 else "Jalan baik dan jalan mantap sama-sama berubah"
    elif ql["baik"] > q0["baik"] + 0.05:
        j3 = "Jalan baik meningkat"
    else:
        j3 = "Kondisi jalan relatif stabil"
    arah_baik = "turun" if ql["baik"] < q0["baik"] - 0.05 else ("naik" if ql["baik"] > q0["baik"] + 0.05 else "berubah")
    geser = ("Artinya, pergeseran kondisi terutama terjadi antara baik dan sedang, bukan ke rusak." if abs(I.mL - I.m0) < 1.5
             else "Jalan mantap ikut berubah, bukan sekadar pergeseran antarkondisi.")
    out.append({
        "judul": j3,
        "teks": f"Jalan baik {arah_baik} dari {b(f1(q0['baik']) + '%')} ({per_lbl(D.per[0])}) ke {b(f1(ql['baik']) + '%')} ({per_lbl(D.per[-1])}), "
                f"{sg(ql['baik'] - q0['baik'])} poin; jalan sedang {sg(ql['v'][1] / ql['t'] * 100 - q0['v'][1] / q0['t'] * 100)} poin. "
                f"Jalan mantap (baik + sedang) {f1(I.m0)}% → {f1(I.mL)}%, jalan rusak {f1(q0['prusak'])}% → {f1(ql['prusak'])}%. {geser}",
        "catatan": "Kondisi jalan provinsi Jawa Timur (%). Hanya tiga titik waktu; belum cukup untuk menyebut tren pasti."})
    # 4
    lima = ", ".join(f"{b(w.n)} ({km1(q['rusak'])} km)" for w, q in I.top5)
    tiga = ", ".join(f"{b(w.n)} ({f1(q['prusak'])}%)" for w, q in I.by_pct)
    out.append({
        "judul": "Jalan rusak terkonsentrasi di beberapa wilayah",
        "teks": f"Lima wilayah dengan jalan rusak terpanjang ({per_lbl(D.lp)}): {lima}, bersama-sama {b(f1(I.sh5) + '%')} dari "
                f"{km1(ql['rusak'])} km jalan rusak Jatim. Porsi rusak tertinggi (wilayah dengan ≥ 20 km jalan provinsi): {tiga}.",
        "catatan": "Jalan rusak (ringan + berat), km, 8 wilayah teratas. Wilayah dengan jalan terpanjang belum tentu yang porsi rusaknya terbesar."})
    # 5
    fcj = ", ".join(f"{b(km1(v) + ' km')} ({y})" for v, y in zip(D.p.f, fy))
    sel = ", ".join(sg(v - I.PL[1]) for v in D.p.f)
    out.append({
        "judul": f"Forecast {fy[0]}–{fy[-1]}: " + ("jalan provinsi nyaris datar" if I.dekat >= len(D.w) * 0.8
                                                    else "perubahan jalan provinsi bervariasi antarwilayah"),
        "teks": f"Forecast jalan provinsi Jatim {fcj}, selisih {sel} km dari {ly}. {I.dekat} dari {len(D.w)} wilayah berubah kurang dari 1 km di "
                f"semua tahun forecast; selisih terbesar {b(I.mx[0])} ({sg(I.mx[1][-1])} km pada {fy[-1]}).",
        "catatan": f"Regresi linear ({LATIH_DARI}–{ly}) dengan variabel perubahan level 2024; hanya {sum(1 for y in D.yrs if y >= LATIH_DARI)} titik data, "
                   f"jadi indikatif. Perubahan besar lebih mungkin datang dari penetapan ruas daripada tren."})
    # 6
    out.append({
        "judul": "Sebagian wilayah belum punya jalan provinsi" if I.z else "Semua wilayah sudah punya jalan provinsi",
        "teks": f"{len(I.z)} wilayah tanpa jalan provinsi pada {ly}: {b(daftar_dan(I.z))}, turun dari {I.z0} wilayah pada {THN_LONJAKAN[0]}. "
                "Wilayah ini tidak punya data kondisi jalan provinsi, sehingga tidak muncul di analisis kondisi.",
        "catatan": ""})
    return out


def batasan(D: Data, I: Ins) -> list:
    return [
        f"Kondisi jalan hanya untuk jalan provinsi (±{f1(I.sP)}% jalan Jatim); kondisi jalan negara dan kab/kota tidak ada.",
        "Data BPS jalan provinsi 2024 belum diperbarui (sama dengan 2023) dan diganti data Dinas PU Bina Marga; jumlah jalan 2024 tidak tersedia.",
        "Data kondisi Q1–Q4 2024 identik, dihitung satu titik (2024). Total Jatim 2021–2022 tidak cocok dengan jumlah kab/kota di sumbernya.",
        "Level ruas jalan hanya tersedia untuk jalan provinsi; data lain hanya sampai kabupaten/kota.",
    ]


def rekomendasi(D: Data, I: Ins) -> list:
    b = lambda s: f"<b>{s}</b>"
    q0, ql = I.q0, I.qL
    top5 = daftar_dan([w.n for w, _ in I.top5])
    pct = ", ".join(f"{b(w.n)} ({f1(q['prusak'])}%)" for w, q in I.by_pct)
    return [
        f"{b('Prioritaskan penanganan di wilayah dengan jalan rusak terpanjang:')} {top5} (bersama {f1(I.sh5)}% dari seluruh jalan rusak provinsi).",
        f"{b('Dahulukan wilayah dengan porsi rusak tertinggi:')} {pct}; porsi sebesar ini menandakan ruas yang banyak bermasalah sekaligus.",
        f"{b('Lakukan pemeliharaan rutin/berkala pada jalan kondisi sedang')} sebelum turun menjadi rusak: jalan baik berubah "
        f"{sg(ql['baik'] - q0['baik'])} poin, sedangkan jalan mantap {f1(I.m0)}% → {f1(I.mL)}%.",
        f"{b('Sinkronkan data jalan provinsi dengan BPS:')} angka BPS 2024 belum diperbarui sehingga perubahan {sg(I.big_d)} km baru terbaca di {I.big_y + 1}.",
        f"{b('Lengkapi data kondisi:')} baru mencakup jalan provinsi (±{f1(I.sP)}% jaringan), dan data triwulan 2024 identik. Tambahkan kondisi "
        "jalan kab/kota, biaya perbaikan per km, dan lalu lintas agar prioritas bisa dihitung lebih tepat.",
        f"{b('Siapkan anggaran untuk penetapan ruas baru:')} forecast datar, tetapi jaringan pernah bertambah {sg(I.big_d)} km dalam satu periode; "
        "ruas baru perlu masuk rencana pemeliharaan.",
    ]


# ------------------------------------------------------------------ tabel wilayah (Data)
def kolom_tabel(D: Data) -> list:
    """(label, fungsi(w), jenis warna): 0 = biru/teal, 1 = hijau tinggi, 2 = merah tinggi."""
    ly, pl = D.ly, D.lp
    return [
        (f"Jalan provinsi {ly} (km)", lambda w: D.val(w, 1, ly), 0),
        (f"Jalan kab/kota {ly} (km)", lambda w: D.val(w, 2, ly), 0),
        (f"Jumlah jalan {ly} (km)", lambda w: D.val(w, 3, ly), 0),
        ("Jalan baik (%)", lambda w: D.kond(w.n, pl)["baik"], 1),
        ("Jalan rusak (%)", lambda w: D.kond(w.n, pl)["prusak"], 2),
        (f"Forecast jalan provinsi {D.lf} (km)", lambda w: w.f[-1] if w.f else None, 0),
    ]


def tabel(D: Data) -> pd.DataFrame:
    """Satu baris 'Provinsi Jatim' di atas, lalu 38 kabupaten/kota. Kolom jenis dipakai untuk menyaring."""
    cols = kolom_tabel(D)
    ly, pl = D.ly, D.lp
    P, k = D.p.y[D.yrs.index(ly)], D.kond(JATIM, pl)
    jt = [P[1], P[2], P[3], k["baik"], k["prusak"], D.p.f[-1] if D.p.f else None]
    baris = [{"Wilayah": "Provinsi Jatim", **{c[0]: v for c, v in zip(cols, jt)}}]
    for w in D.w:
        baris.append({"Wilayah": w.n, **{c[0]: c[1](w) for c in cols}})
    return pd.DataFrame(baris).astype({c[0]: float for c in cols})
