"""Perhitungan dashboard: label indikator, sumber data, proyeksi (forecast), peringkat. Murni Python (tanpa Streamlit)."""
import math

import numpy as np

IND = {"keluhan": "% lansia berkeluhan kesehatan", "berobat_jalan": "% berkeluhan yang berobat jalan", "tidak_berobat": "% berkeluhan tidak berobat jalan",
       "mengobati_sendiri": "% tidak berobat: mengobati sendiri", "merasa_tidak_perlu": "% tidak berobat: merasa tidak perlu",
       "ke_puskesmas": "% berobat ke puskesmas/pustu", "ke_rs": "% berobat ke rumah sakit", "ke_klinik": "% berobat ke klinik",
       "ke_dokter_bidan": "% berobat ke dokter/bidan", "kemiskinan": "% penduduk miskin", "tak100": "Sakit tak berobat per 100 lansia (estimasi)"}
IND_GROUPS = [("Umum", ["keluhan", "berobat_jalan", "tidak_berobat"]), ("Alasan tidak berobat jalan", ["mengobati_sendiri", "merasa_tidak_perlu"]),
              ("Tempat berobat jalan", ["ke_puskesmas", "ke_rs", "ke_klinik", "ke_dokter_bidan"])]
TI = ["keluhan", "berobat_jalan", "tidak_berobat", "tak100", "mengobati_sendiri", "ke_puskesmas", "ke_rs", "ke_klinik"]
TEMPAT_KEYS = ["ke_puskesmas", "ke_rs", "ke_klinik", "ke_dokter_bidan"]
ARAH = {"keluhan": 1, "tidak_berobat": 1, "mengobati_sendiri": 1, "merasa_tidak_perlu": 1, "berobat_jalan": -1, "ke_puskesmas": 0, "ke_rs": 0,
        "ke_klinik": 0, "ke_dokter_bidan": 0, "kemiskinan": 1, "tak100": 1}
SRC_TABEL = {"keluhan": "keluhan_kesehatan", "berobat_jalan": "berobat_jalan", "tidak_berobat": "alasan_tidak_berobat", "mengobati_sendiri": "alasan_tidak_berobat",
             "merasa_tidak_perlu": "alasan_tidak_berobat", "ke_puskesmas": "tempat_berobat", "ke_rs": "tempat_berobat", "ke_klinik": "tempat_berobat",
             "ke_dokter_bidan": "tempat_berobat", "kemiskinan": "kemiskinan", "penduduk_ribu": "penduduk"}
METODE = {"linear": "Tren linear (garis lurus dari data tahunan)", "rata": "Rata-rata 3 tahun terakhir"}
MULTI_YEARS = [2021, 2022, 2023]
WARN_MULTI = "Tempat berobat 2021-2023 boleh memilih lebih dari satu tempat (jumlah bisa > 100%), tidak sebanding dengan 2024-2025."
WARN_KAB = ("Angka kab/kota 2021-2022 jauh lebih bergejolak daripada 2023-2025 (sampel survei kecil; di 2022 beberapa kota tercatat 100% berobat jalan). "
            "Untuk peringkat dan tren antarwilayah, 2023-2025 lebih andal; tingkat Jawa Timur stabil.")
WARN_SOSEK = "Kepadatan penduduk 2021 memakai luas wilayah yang berbeda dari 2022-2025 untuk sebagian kab/kota, jadi tidak sebanding langsung."
SEXL = {"laki_laki": "Laki-laki", "perempuan": "Perempuan"}
TEMPAT = {"rs_pemerintah": "RS pemerintah", "rs_swasta": "RS swasta", "praktik_dokter_bidan": "Praktik dokter/bidan", "klinik": "Klinik", "puskesmas_pustu": "Puskesmas/pustu",
          "ukbm": "UKBM", "praktik_batra_tradisional": "Batra/tradisional", "lainnya": "Lainnya"}
ALASAN = {"tidak_ada_biaya": "Tidak ada biaya", "mengobati_sendiri": "Mengobati sendiri", "merasa_tidak_perlu": "Merasa tidak perlu", "lainnya": "Lainnya"}
# indikator drill-down level 3: [indikator di v_indikator_long, [kategori dijumlahkan]]
IND3 = {"keluhan": ("Keluhan kesehatan", ["persen"]), "berobat_jalan": ("Berobat jalan", ["persen"]), "tidak_berobat": ("Alasan tidak berobat", ["persen_tidak_berobat_jalan"]),
        "mengobati_sendiri": ("Alasan tidak berobat", ["mengobati_sendiri"]), "merasa_tidak_perlu": ("Alasan tidak berobat", ["merasa_tidak_perlu"]),
        "ke_puskesmas": ("Tempat berobat", ["puskesmas_pustu"]), "ke_rs": ("Tempat berobat", ["rs_pemerintah", "rs_swasta"]),
        "ke_klinik": ("Tempat berobat", ["klinik"]), "ke_dokter_bidan": ("Tempat berobat", ["praktik_dokter_bidan"])}


def has(v):
    return v is not None and not (isinstance(v, float) and math.isnan(v)) and v == v


def ind_label(k):
    """'% lansia berkeluhan' -> 'Lansia berkeluhan (%)'."""
    t = IND.get(k, k)
    if t.startswith("%"):
        t = t[1:].strip()
        return t[:1].upper() + t[1:] + " (%)"
    return t


def clamp01(v):
    return min(100.0, max(0.0, v))


def sumber_html(inds, years, extra=""):
    ys = [y for y in (years if isinstance(years, (list, tuple, set)) else [years]) if y]
    rng = "" if not ys else (str(min(ys)) if min(ys) == max(ys) else f"{min(ys)}–{max(ys)}")
    inds = list(inds) if isinstance(inds, (list, tuple, set)) else [inds]
    tb = list(dict.fromkeys(SRC_TABEL[i] for i in inds if i in SRC_TABEL))
    sos = any(i in ("kemiskinan", "penduduk_ribu") for i in inds)
    who = "BPS Provinsi Jawa Timur (publikasi kemiskinan dan penduduk)" if sos else "Susenas Maret, BPS Provinsi Jawa Timur"
    return f"<b>Sumber:</b> {who}{', ' + rng if rng else ''}; diolah dari database dashboard{' (tabel ' + ', '.join(tb) + ')' if tb else ''}.{' ' + extra if extra else ''}"


def warn_text(ind, years, wilayah=True):
    ys = list(years if isinstance(years, (list, tuple, set)) else [years]); m = []
    if ind in TEMPAT_KEYS and any(y in MULTI_YEARS for y in ys):
        m.append(WARN_MULTI)
    if wilayah and any(y <= 2022 for y in ys):
        m.append(WARN_KAB)
    if ind == "penduduk_ribu" and any(y == 2021 for y in ys):
        m.append(WARN_SOSEK)
    return m


def forecast_series(pts, method, targets):
    """pts = [(tahun, nilai)] terurut; hasil [{x, y}] atau None bila titik < 3.
    linear = garis lurus dari data tahunan diteruskan ke tahun target; rata = rata-rata (maks.) 3 tahun terakhir."""
    pts = [(x, y) for x, y in pts if has(y)]
    n = len(pts)
    if n < 3:
        return None
    xs = np.array([p[0] for p in pts], float); ys = np.array([p[1] for p in pts], float)
    if method == "rata":
        mu = ys[-min(3, n):].mean()
        return [{"x": x, "y": clamp01(mu)} for x in targets]
    a, b = np.polyfit(xs, ys, 1)
    return [{"x": x, "y": clamp01(a * x + b), "slope": float(a)} for x in targets]


def dir_worse(ind):
    a = ARAH.get(ind, 0)
    return True if a == 1 else False if a == -1 else None


def tone(d, ik):
    a = ARAH.get(ik, 0)
    if not a or abs(d) < 0.05:
        return "info"
    return "warn" if (d > 0) == (a == 1) else "good"


def arah_kata(d):
    return "naik" if d > 0.004 else "turun" if d < -0.004 else "tetap"


def sgn(v, d=2):
    from topik.kesehatan_lansia.gaya import num
    return ("+" if v > 0 else "−" if v < 0 else "") + num(abs(v), d)
