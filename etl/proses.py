"""
Logika ETL tanpa Streamlit dan tanpa database, supaya mudah diuji.

Alur:
  baca_file()      Extract : file -> tabel teks apa adanya
  profil()         Extract : jumlah baris/kolom, jenis tiap kolom, pratinjau
  tebak_peta()     Extract : menebak kolom mana yang berisi wilayah, tahun, indikator, nilai, dst.
  transform()      Transform: rangkaian langkah pembersihan; tiap langkah melaporkan berapa baris terdampak
Hasil transform berbentuk "panjang" (satu baris per wilayah-tahun-indikator) dan siap dimuat oleh etl/muat.py.
"""
from __future__ import annotations

import csv
import io
import re
from dataclasses import dataclass, field
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd

from etl.target import JALAN_KOLOM, Target

JATIM = "Jawa Timur"
_ROOT = Path(__file__).resolve().parent.parent
TAHUN_MIN, TAHUN_MAKS = 1990, date.today().year + 1
KOSONG = {"", "-", "–", "—", "na", "n/a", "nan", "null", "none", "...", "x", "tidak ada", "#n/a"}

JENIS = ["Tanggal", "Teks", "Bilangan bulat", "Desimal"]


def _baku_wilayah() -> list[str]:
    k = pd.read_csv(_ROOT / "database" / "data" / "hasil_klastering_baru.csv", usecols=["kabupaten_kota"])
    return sorted(k["kabupaten_kota"].str.strip())


WILAYAH_BAKU = _baku_wilayah()


# ============================================================================ bantuan teks dan angka
def _kunci(teks) -> str:
    """Bentuk perbandingan: huruf kecil, tanpa tanda baca, spasi tunggal."""
    return re.sub(r"[^a-z0-9]+", " ", str(teks).lower()).strip()


def _n(x) -> str:
    """Angka bulat dengan titik ribuan (gaya Indonesia)."""
    return f"{int(x):,}".replace(",", ".")


def _rapikan(teks):
    if teks is None or (isinstance(teks, float) and np.isnan(teks)):
        return teks
    return re.sub(r"\s+", " ", str(teks).replace("\u00a0", " ")).strip()


def ke_angka(s) -> tuple[float, bool]:
    """Teks -> (angka, berformat_khusus). Memahami 1.234,56 dan 1,234.56 dan 12,5 dan 45%. Tanda '-'/NA menjadi NaN."""
    if s is None:
        return np.nan, False
    if isinstance(s, (int, float, np.integer, np.floating)):
        return (float(s), False) if not pd.isna(s) else (np.nan, False)
    t = str(s).strip()
    if t.lower() in KOSONG:
        return np.nan, False
    khusus = False
    if "%" in t:
        t, khusus = t.replace("%", ""), True
    t = t.replace(" ", "").replace("\u00a0", "")
    if "," in t and "." in t:
        t = t.replace(".", "").replace(",", ".") if t.rfind(",") > t.rfind(".") else t.replace(",", "")
        khusus = True
    elif "," in t:
        t = t.replace(",", "") if re.fullmatch(r"-?\d{1,3}(,\d{3})+", t) else t.replace(",", ".")
        khusus = True
    elif t.count(".") > 1:
        t, khusus = t.replace(".", ""), True
    try:
        return float(t), khusus
    except ValueError:
        return np.nan, False


def _mirip_tanggal(s: str) -> bool:
    return bool(re.match(r"^\d{4}-\d{1,2}-\d{1,2}([ T]\d{1,2}:\d{2}(:\d{2})?)?$", s)
                or re.match(r"^\d{1,2}[/-]\d{1,2}[/-]\d{4}$", s))


def jenis_kolom(seri: pd.Series) -> str:
    v = seri.dropna().astype(str).str.strip()
    v = v[~v.str.lower().isin(KOSONG)]
    if v.empty:
        return "Teks"
    if v.map(_mirip_tanggal).mean() >= 0.9:
        return "Tanggal"
    angka = v.map(lambda x: ke_angka(x)[0])
    if angka.notna().mean() >= 0.9:
        return "Bilangan bulat" if (angka.dropna() % 1 == 0).all() else "Desimal"
    return "Teks"


# ============================================================================ Extract
def baca_file(nama: str, isi: bytes, lembar=None) -> pd.DataFrame:
    """Baca CSV atau Excel; semua sel dibaca sebagai teks supaya tidak ada yang berubah diam-diam."""
    ekstensi = nama.lower().rsplit(".", 1)[-1] if "." in nama else ""
    if ekstensi in ("xlsx", "xlsm"):
        df = pd.read_excel(io.BytesIO(isi), sheet_name=lembar or 0, dtype=str, keep_default_na=False)
    elif ekstensi in ("csv", "txt", "tsv"):
        try:
            teks = isi.decode("utf-8-sig")
        except UnicodeDecodeError:
            teks = isi.decode("latin-1")
        baris1 = teks.splitlines()[0] if teks else ""
        sep = max([",", ";", "\t", "|"], key=baris1.count)
        df = pd.read_csv(io.StringIO(teks), sep=sep, dtype=str, keep_default_na=False, quoting=csv.QUOTE_MINIMAL)
    else:
        raise ValueError("Format file belum didukung. Gunakan CSV atau Excel (.xlsx).")
    df.columns = [str(c).strip() for c in df.columns]
    df = df.loc[:, [c for c in df.columns if c and not c.startswith("Unnamed")]]
    return df.dropna(how="all").reset_index(drop=True)


def daftar_lembar(isi: bytes) -> list[str]:
    return pd.ExcelFile(io.BytesIO(isi)).sheet_names


@dataclass
class Profil:
    baris: int
    kolom: int
    jenis: dict                      # nama kolom -> jenis
    kolom_per_jenis: dict            # jenis -> [nama kolom]
    kosong: int                      # jumlah sel kosong
    periode: str = "–"


def profil(df: pd.DataFrame, kolom_tahun: str | None = None) -> Profil:
    jenis = {c: jenis_kolom(df[c]) for c in df.columns}
    per = {j: [c for c, x in jenis.items() if x == j] for j in JENIS}
    kosong = int(df.apply(lambda s: s.astype(str).str.strip().str.lower().isin(KOSONG)).to_numpy().sum())
    p = Profil(len(df), len(df.columns), jenis, per, kosong)
    p.periode = periode_data(df, kolom_tahun, jenis)
    return p


def periode_data(df: pd.DataFrame, kolom_tahun: str | None, jenis: dict | None = None) -> str:
    """Rentang tahun (atau tanggal) yang dicakup file."""
    kol = kolom_tahun
    if not kol:
        for c in df.columns:
            if _kunci(c) in ("tahun", "year", "periode", "tanggal", "date"):
                kol = c
                break
    if not kol or kol not in df:
        return "–"
    v = df[kol].astype(str).str.strip()
    if (jenis or {}).get(kol) == "Tanggal" or v.map(_mirip_tanggal).mean() > .9:
        d = pd.to_datetime(v, errors="coerce", dayfirst=True).dropna()
        return f"{d.min():%d/%m/%Y} – {d.max():%d/%m/%Y}" if len(d) else "–"
    y = v.map(lambda x: ke_angka(x)[0]).dropna()
    y = y[(y >= TAHUN_MIN) & (y <= TAHUN_MAKS + 50)]
    if y.empty:
        return "–"
    return str(int(y.min())) if y.min() == y.max() else f"{int(y.min())}–{int(y.max())}"


# ---------------------------------------------------------------------------- peta kolom
_ALIAS = {
    "wilayah": ["kabupaten_kota", "kabupaten kota", "kab kota", "wilayah", "daerah", "nama_wilayah", "nama wilayah",
                "kabupaten", "kota", "region", "lokasi", "nama"],
    "tahun": ["tahun", "year", "thn", "periode"],
    "indikator": ["indikator", "variabel", "indicator", "variable"],
    "nilai": ["nilai", "value", "angka", "persen", "jumlah"],
    "satuan": ["satuan", "unit"],
    "kelompok": ["jenis_kelamin", "jenis kelamin", "kelompok", "gender", "jk"],
    "catatan": ["catatan", "keterangan", "note", "notes"],
    "sumber": ["sumber", "source"],
}
ASING = {"kode", "id", "no", "nomor", "tipe", "klaster", "label"}


@dataclass
class Peta:
    bentuk: str = "panjang"          # "panjang" atau "lebar"
    wilayah: str | None = None
    tahun: str | None = None
    indikator: str | None = None     # kolom nama indikator (bentuk panjang)
    nilai: str | None = None         # kolom nilai (bentuk panjang)
    kolom_indikator: list = field(default_factory=list)   # kolom-kolom indikator (bentuk lebar)
    satuan: str | None = None
    kelompok: str | None = None
    catatan: str | None = None
    tipe: str | None = None          # kolom "Kabupaten/Kota" untuk menjernihkan nama ambigu

    def lengkap(self) -> list[str]:
        """Daftar kekurangan; kosong berarti siap diproses."""
        k = []
        if not self.wilayah:
            k.append("kolom wilayah (kabupaten/kota)")
        if not self.tahun:
            k.append("kolom tahun")
        if self.bentuk == "panjang":
            if not self.indikator:
                k.append("kolom indikator")
            if not self.nilai:
                k.append("kolom nilai")
        elif not self.kolom_indikator:
            k.append("minimal satu kolom indikator")
        return k


def tebak_peta(df: pd.DataFrame) -> Peta:
    kunci = {c: _kunci(c) for c in df.columns}
    peta = Peta()
    dipakai: set = set()

    def cari(peran):
        for alias in _ALIAS[peran]:
            for c, k in kunci.items():
                if c not in dipakai and k == _kunci(alias):
                    dipakai.add(c)
                    return c
        return None

    peta.wilayah, peta.tahun, peta.indikator = cari("wilayah"), cari("tahun"), cari("indikator")
    peta.satuan, peta.kelompok, peta.catatan = cari("satuan"), cari("kelompok"), cari("catatan")
    cari("sumber")
    if peta.indikator:
        peta.nilai = cari("nilai")
    for c, k in kunci.items():
        if k == "tipe" and c not in dipakai:
            peta.tipe = c
    if peta.indikator and peta.nilai:
        peta.bentuk = "panjang"
    else:
        peta.bentuk = "lebar"
        peta.indikator = peta.nilai = None
        peta.kolom_indikator = [
            c for c in df.columns
            if c not in dipakai and c != peta.tipe and kunci[c] not in ASING and jenis_kolom(df[c]) in ("Bilangan bulat", "Desimal")]
    return peta


# ============================================================================ Transform
@dataclass
class Langkah:
    kode: str
    judul: str
    ket: str
    jumlah: int = 0                 # baris/sel yang terdampak
    status: str = "ok"              # ok | info | peringatan
    satuan_jumlah: str = "baris"


@dataclass
class Hasil:
    df: pd.DataFrame
    langkah: list
    ditolak: pd.DataFrame
    sebelum: dict
    sesudah: dict
    baris_dibaca: int
    periode: str


def _statistik(df: pd.DataFrame, kolom_kunci: list, jumlah_kolom: int) -> dict:
    ada = [k for k in kolom_kunci if k in df]
    return {
        "Baris": len(df),
        "Kolom": jumlah_kolom,
        "Wilayah unik": df["kabupaten_kota"].nunique() if "kabupaten_kota" in df else 0,
        "Tahun unik": df["tahun"].nunique() if "tahun" in df else 0,
        "Nilai kosong": int(df["nilai"].isna().sum()) if "nilai" in df else 0,
        "Baris kembar": int(df.duplicated(ada, keep="first").sum()) if ada else 0,
    }


def _peta_wilayah() -> tuple[dict, dict]:
    """(nama unik -> baku, nama ambigu -> [baku Kabupaten, baku Kota])."""
    langsung, inti = {}, {}
    for w in WILAYAH_BAKU:
        tipe, nama = w.split(" ", 1)
        inti.setdefault(_kunci(nama), {})[tipe] = w
        langsung[_kunci(w)] = w
        langsung[_kunci(("kab " if tipe == "Kabupaten" else "kota ") + nama)] = w
    unik = {k: list(v.values())[0] for k, v in inti.items() if len(v) == 1}
    ambigu = {k: v for k, v in inti.items() if len(v) > 1}
    return {**unik, **langsung}, ambigu


def _bakukan_wilayah(nama, tipe_baris, langsung, ambigu, pilihan=None):
    """-> (nama baku atau None, alasan penolakan atau None)."""
    if nama is None or str(nama).strip() == "":
        return None, "wilayah kosong"
    k = _kunci(nama)
    if k in ("jawa timur", "provinsi jawa timur", "prov jawa timur", "jatim"):
        return JATIM, None
    if k in langsung:
        return langsung[k], None
    if k in ambigu:
        t = _kunci(tipe_baris) if tipe_baris else ""
        opsi = ambigu[k]
        if t.startswith("kab") and "Kabupaten" in opsi:
            return opsi["Kabupaten"], None
        if t.startswith("kota") and "Kota" in opsi:
            return opsi["Kota"], None
        if (pilihan or {}).get(k) in opsi:
            return opsi[pilihan[k]], None
        return None, "nama ambigu: tulis dengan awalan Kabupaten atau Kota"
    return None, "wilayah di luar 38 kabupaten/kota Jawa Timur"


def _satuan_dugaan(indikator: str) -> str:
    k = _kunci(indikator)
    if any(x in k for x in ("persen", "angka partisipasi", "aps", "apm", "amh", "tingkat", "rasio")):
        return "%"
    return "unit"


def _persen(satuan) -> bool:
    return str(satuan).strip().lower() in ("%", "persen")


def transform(df_mentah: pd.DataFrame, peta: Peta, target: Target, *, katalog: dict | None = None,
              satuan_ref: dict | None = None, satuan_bawaan: str = "", pilihan_ambigu: dict | None = None) -> Hasil:
    """
    katalog    : {nama indikator resmi: satuan}. Untuk target ketat berisi daftar yang diizinkan; untuk target longgar
                 berisi indikator yang sudah ada di database (dipakai merapikan penulisan, mis. huruf besar/kecil).
    satuan_ref : {nama indikator: satuan} dari database, dipakai bila file tidak memuat satuan.
    """
    katalog = {**(target.katalog or {}), **(katalog or {})}
    satuan_ref = {**katalog, **(satuan_ref or {})}
    langkah: list[Langkah] = []
    ditolak: list[pd.DataFrame] = []
    n_baca = len(df_mentah)

    def tolak(sub: pd.DataFrame, alasan):
        if len(sub):
            t = sub.copy()
            t["alasan_ditolak"] = alasan if isinstance(alasan, (str, type(None))) else alasan.loc[sub.index]
            ditolak.append(t)

    # ---- 1. format baku (panjang) --------------------------------------------------------------------------------
    d = df_mentah.copy()
    if peta.bentuk == "lebar":
        tetap = [c for c in (peta.wilayah, peta.tahun, peta.satuan, peta.kelompok, peta.catatan, peta.tipe) if c]
        d = d.melt(id_vars=tetap, value_vars=peta.kolom_indikator, var_name="__indikator", value_name="__nilai")
        ket = f"Bentuk lebar diubah ke bentuk panjang: {len(peta.kolom_indikator)} kolom indikator → {_n(len(d))} baris."
        langkah.append(Langkah("format", "Penyusunan format baku", ket, len(d), "info"))
        i_ind, i_nil = "__indikator", "__nilai"
    else:
        langkah.append(Langkah("format", "Penyusunan format baku", "File sudah berbentuk panjang (satu baris per indikator).",
                               len(d), "info"))
        i_ind, i_nil = peta.indikator, peta.nilai
    baku = pd.DataFrame({
        "kabupaten_kota": d[peta.wilayah],
        "tahun": d[peta.tahun],
        "indikator": d[i_ind],
        "nilai": d[i_nil],
        "satuan": d[peta.satuan] if peta.satuan else "",
        "kelompok": d[peta.kelompok] if peta.kelompok else "",
        "catatan": d[peta.catatan] if peta.catatan else "",
        "_tipe": d[peta.tipe] if peta.tipe else "",
    }).reset_index(drop=True)
    baku["_baris_asal"] = baku.index + 2   # nomor baris di file (baris 1 = judul kolom), untuk laporan penolakan
    sebelum = _statistik(
        baku.assign(nilai=baku["nilai"].map(lambda x: ke_angka(x)[0]), tahun=baku["tahun"].map(lambda x: ke_angka(x)[0])),
        [k for k in ["kabupaten_kota", "tahun", "kelompok" if target.kelompok else None, "indikator"] if k], len(df_mentah.columns))

    # ---- 2. pembersihan teks ------------------------------------------------------------------------------------
    diubah = 0
    for c in ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "kelompok", "catatan", "_tipe"):
        baru = baku[c].map(_rapikan)
        diubah += int((baru.fillna("") != baku[c].fillna("")).sum())
        baku[c] = baru
    langkah.append(Langkah("teks", "Pembersihan teks", "Spasi berlebih, spasi non-standar, dan spasi di tepi dihapus.",
                           diubah, "ok" if diubah else "info", "sel"))

    # ---- 3. konversi tipe data ----------------------------------------------------------------------------------
    hasil = baku["nilai"].map(ke_angka)
    nilai = hasil.map(lambda x: x[0])
    khusus = int(hasil.map(lambda x: x[1]).sum())
    teks_bukan_angka = int(((nilai.isna()) & (~baku["nilai"].fillna("").str.strip().str.lower().isin(KOSONG))).sum())
    tahun_asal = baku["tahun"].map(lambda x: ke_angka(x)[0])
    baku["nilai"] = nilai
    baku["tahun"] = tahun_asal
    ket = "Tahun menjadi bilangan bulat, nilai menjadi desimal (format 1.234,5 / 12,5 / 45% dikenali)."
    if teks_bukan_angka:
        ket += f" {_n(teks_bukan_angka)} nilai berupa teks non-angka dikosongkan."
    langkah.append(Langkah("tipe", "Konversi tipe data", ket, khusus + teks_bukan_angka,
                           "peringatan" if teks_bukan_angka else "ok", "nilai"))

    # ---- 4. missing values (wilayah, tahun, indikator wajib ada; nilai boleh kosong) -----------------------------
    kosong_kunci = baku["kabupaten_kota"].isna() | (baku["kabupaten_kota"] == "") | baku["tahun"].isna() \
        | baku["indikator"].isna() | (baku["indikator"] == "")
    tolak(baku[kosong_kunci], "wilayah, tahun, atau indikator kosong")
    baku = baku[~kosong_kunci]
    n_kosong_nilai = int(baku["nilai"].isna().sum())
    langkah.append(Langkah(
        "missing", "Missing values (kolom utama)",
        f"Baris tanpa wilayah, tahun, atau indikator dikeluarkan. {_n(n_kosong_nilai)} nilai kosong dipertahankan sebagai "
        "NULL (bukan 0).", int(kosong_kunci.sum()), "ok" if kosong_kunci.sum() == 0 else "peringatan"))

    # ---- 5. validasi tahun --------------------------------------------------------------------------------------
    salah = (baku["tahun"] % 1 != 0) | (baku["tahun"] < TAHUN_MIN) | (baku["tahun"] > TAHUN_MAKS)
    tolak(baku[salah], f"tahun di luar {TAHUN_MIN}–{TAHUN_MAKS} atau bukan bilangan bulat")
    baku = baku[~salah].copy()
    baku["tahun"] = baku["tahun"].astype(int)
    langkah.append(Langkah("tahun", "Validasi tahun", f"Tahun harus bilangan bulat antara {TAHUN_MIN} dan {TAHUN_MAKS}.",
                           int(salah.sum()), "ok" if salah.sum() == 0 else "peringatan"))

    # ---- 6. standarisasi wilayah --------------------------------------------------------------------------------
    langsung, ambigu = _peta_wilayah()
    hasil_w = [ _bakukan_wilayah(n, t, langsung, ambigu, pilihan_ambigu) for n, t in zip(baku["kabupaten_kota"], baku["_tipe"]) ]
    baru_w = pd.Series([h[0] for h in hasil_w], index=baku.index)
    alasan_w = pd.Series([h[1] for h in hasil_w], index=baku.index)
    ditandai = baru_w.isna()
    seragam = int(((baru_w != baku["kabupaten_kota"]) & ~ditandai).sum())
    tolak(baku[ditandai], alasan_w[ditandai])
    baku = baku[~ditandai].copy()
    baku["kabupaten_kota"] = baru_w[~ditandai]
    n_ambigu = int(alasan_w[ditandai].fillna("").str.startswith("nama ambigu").sum())
    ket = (f"Nama disamakan dengan bentuk baku (Kabupaten X, Kota X, Jawa Timur): {_n(seragam)} baris diseragamkan, "
           f"{_n(int(ditandai.sum()))} baris dikeluarkan karena wilayah tidak dikenali")
    if n_ambigu:
        ket += f" ({n_ambigu} di antaranya ambigu, tambahkan awalan Kabupaten/Kota atau kolom tipe)"
    langkah.append(Langkah("wilayah", "Standarisasi nama wilayah", ket + ".", seragam + int(ditandai.sum()),
                           "ok" if not ditandai.sum() else "peringatan"))

    # ---- 7. indikator dan satuan --------------------------------------------------------------------------------
    peta_kat = {_kunci(k): k for k in katalog}
    peta_kat.update({_kunci(k): v for k, v in (target.alias or {}).items()})
    if target.bentuk == "jalan":
        peta_kat.update({_kunci(k): k for k in JALAN_KOLOM})
        peta_kat.update({_kunci(v): k for k, v in JALAN_KOLOM.items()})
    resmi = baku["indikator"].map(lambda x: peta_kat.get(_kunci(x)))
    asing = resmi.isna()
    diseragamkan = int(((resmi != baku["indikator"]) & ~asing).sum())
    if target.ketat or target.bentuk == "jalan":
        tolak(baku[asing], "indikator tidak dikenal untuk topik ini")
        baku = baku[~asing].copy()
        baku["indikator"] = resmi[~asing]
        keluar = int(asing.sum())
        ket = (f"Indikator dicocokkan dengan daftar resmi topik {target.judul}. {_n(diseragamkan)} penulisan diseragamkan, "
               f"{_n(keluar)} baris dikeluarkan karena indikatornya tidak dikenal.")
    else:
        baku.loc[~asing, "indikator"] = resmi[~asing]
        keluar = 0
        baru = baku.loc[asing, "indikator"].nunique()
        ket = (f"Penulisan indikator disamakan dengan yang sudah ada di database ({_n(diseragamkan)} baris). "
               f"{baru} indikator baru akan ditambahkan.")
    s_ada = baku["satuan"].fillna("").astype(str).str.strip()
    s_isi = baku["indikator"].map(lambda x: satuan_ref.get(x) or satuan_bawaan or _satuan_dugaan(x))
    terisi = int((s_ada == "").sum())
    baku["satuan"] = s_ada.where(s_ada != "", s_isi)
    if terisi:
        ket += f" Satuan kosong diisi dari database/dugaan pada {_n(terisi)} baris."
    langkah.append(Langkah("indikator", "Standarisasi indikator & satuan", ket, diseragamkan + keluar,
                           "ok" if not keluar else "peringatan"))

    # ---- 8. kelompok (jenis kelamin) ----------------------------------------------------------------------------
    if target.kelompok:
        peta_k = {"l": "Laki-laki", "lk": "Laki-laki", "laki laki": "Laki-laki", "laki": "Laki-laki", "pria": "Laki-laki",
                  "male": "Laki-laki", "p": "Perempuan", "pr": "Perempuan", "perempuan": "Perempuan", "wanita": "Perempuan",
                  "female": "Perempuan", "total": "Total", "laki laki perempuan": "Total", "l p": "Total", "semua": "Total",
                  "laki laki dan perempuan": "Total", "": "Total"}
        k_asal = baku["kelompok"].fillna("").astype(str)
        k_baru = k_asal.map(lambda x: peta_k.get(_kunci(x)))
        asing_k = k_baru.isna()
        tolak(baku[asing_k], "kelompok tidak dikenal (gunakan Laki-laki, Perempuan, atau Total)")
        ubah = int(((k_baru != k_asal) & ~asing_k).sum())
        baku = baku[~asing_k].copy()
        baku["kelompok"] = k_baru[~asing_k]
        baku = baku.rename(columns={"kelompok": target.kelompok})
        langkah.append(Langkah("kelompok", "Penyeragaman jenis kelamin",
                               "Laki-laki, Perempuan, atau Total; sel kosong dianggap Total.", ubah + int(asing_k.sum()),
                               "ok" if not asing_k.sum() else "peringatan"))
    else:
        baku = baku.drop(columns=["kelompok"])

    # ---- 9. validasi nilai --------------------------------------------------------------------------------------
    pers = baku["satuan"].map(_persen)
    di_luar = baku["nilai"].notna() & ((((baku["nilai"] < 0) & ~baku["indikator"].isin(target.boleh_negatif)) | (pers & (baku["nilai"] > 100))))
    baku.loc[di_luar, "nilai"] = np.nan
    langkah.append(Langkah("nilai", "Validasi nilai", "Nilai negatif (kecuali indikator yang memang bisa negatif) dan persentase di atas 100 dikosongkan (NULL), bukan dihapus barisnya.",
                           int(di_luar.sum()), "ok" if not di_luar.sum() else "peringatan", "nilai"))

    # ---- 10. duplikasi ------------------------------------------------------------------------------------------
    kunci = [k for k in (["kabupaten_kota", "tahun", target.kelompok, "indikator"]) if k and k in baku]
    kembar = baku.duplicated(kunci, keep="last")
    tolak(baku[kembar], "duplikat: baris dengan kunci sama, yang dipakai baris terakhir")
    baku = baku[~kembar].copy()
    langkah.append(Langkah("duplikat", "Duplikasi", "Baris dengan wilayah + tahun" + (" + kelompok" if target.kelompok else "")
                           + " + indikator yang sama dihapus (disimpan satu, yang terakhir).",
                           int(kembar.sum()), "ok" if not kembar.sum() else "peringatan"))

    # ---- 11. pemisahan provinsi dan kab/kota (informasi) ---------------------------------------------------------
    n_prov = int((baku["kabupaten_kota"] == JATIM).sum())
    langkah.append(Langkah("pemisahan", "Pemisahan provinsi & kab/kota",
                           f"{_n(n_prov)} baris tingkat Jawa Timur · {_n(len(baku) - n_prov)} baris kabupaten/kota.",
                           len(baku), "info"))

    # ---- rapikan keluaran -----------------------------------------------------------------------------------------
    if target.panjang_catatan:
        baku["catatan"] = baku["catatan"].fillna("").astype(str).str.slice(0, target.panjang_catatan).replace("", None)
    else:
        baku = baku.drop(columns=["catatan"], errors="ignore")
    baku = baku.drop(columns=["_tipe", "_baris_asal"], errors="ignore")
    baku["tahun"] = baku["tahun"].astype(int)
    baku = baku.sort_values(["kabupaten_kota", "tahun", "indikator"]).reset_index(drop=True)

    if ditolak:
        dt = pd.concat(ditolak, ignore_index=True)
        dt = dt[["_baris_asal", "kabupaten_kota", "tahun", "indikator", "nilai", "alasan_ditolak"]].rename(
            columns={"_baris_asal": "baris_di_file"})
    else:
        dt = pd.DataFrame(columns=["baris_di_file", "kabupaten_kota", "tahun", "indikator", "nilai", "alasan_ditolak"])

    kolom_keluar = list(baku.columns)
    sesudah = _statistik(baku, kunci if kunci else [], len(kolom_keluar))
    periode = f"{int(baku['tahun'].min())}–{int(baku['tahun'].max())}" if len(baku) else "–"
    if len(baku) and baku["tahun"].min() == baku["tahun"].max():
        periode = str(int(baku["tahun"].min()))
    return Hasil(baku, langkah, dt, sebelum, sesudah, n_baca, periode)


def nama_ambigu(df: pd.DataFrame, peta: Peta) -> list[str]:
    """Nama wilayah di file yang bisa berarti Kabupaten atau Kota (mis. 'Kediri') dan tidak dijernihkan kolom tipe."""
    if not peta.wilayah:
        return []
    _, ambigu = _peta_wilayah()
    ada = set()
    for i, nama in df[peta.wilayah].items():
        k = _kunci(nama)
        tipe = _kunci(df.at[i, peta.tipe]) if peta.tipe else ""
        if k in ambigu and not tipe.startswith(("kab", "kota")):
            ada.add(k)
    return sorted(ada)
