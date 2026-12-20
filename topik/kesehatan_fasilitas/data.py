"""Akses data topik Kesehatan - Fasilitas (membaca dari MySQL lewat core.db)."""
import html as _h
import re

import pandas as pd

from core.db import query

TABEL_DATA = "data_kesehatan_long"
TABEL_KLASTER = "kesfas_klaster"

# Urutan tampil di semua grafik dan legenda: biru (Rawat Inap Lama), kuning (Keluhan Rendah), merah (Keluhan Tinggi).
URUT_KLASTER = ["Rawat Inap Lama", "Keluhan Rendah", "Keluhan Tinggi"]
WARNA_KLASTER = {
    "Keluhan Tinggi": "#C1432D",     # merah bata
    "Rawat Inap Lama": "#3E6D9C",    # biru
    "Keluhan Rendah": "#E0A21B",     # kuning kecokelatan (bukan hijau: bentrok dengan gradasi peta dan sulit dibedakan dari merah bagi buta warna)
    "Belum diklaster": "#9AA0A6",
}

# Urutan tampil indikator (fasilitas dulu, lalu kondisi penduduk). Indikator baru dari ETL ditaruh di akhir.
URUT_INDIKATOR = [
    "Jumlah Rumah Sakit Umum", "Jumlah Rumah Sakit Khusus",
    "Jumlah Puskesmas", "Jumlah Posyandu",
    "Persentase Penduduk dengan Keluhan Kesehatan", "Persentase Keluhan yang Mengganggu Aktivitas",
    "Rata-rata Lama Rawat Inap",
]

KOLOM_INDIKATOR_SURVEI = URUT_INDIKATOR[4:]   # tiga indikator kondisi penduduk (Susenas)

KOLOM_KONDISI = {
    "keluhan_kesehatan": "Keluhan kesehatan (%)",
    "keluhan_terganggu_aktivitas": "Mengganggu aktivitas (%)",
    "rata2_lama_rawat_inap": "Lama rawat inap (hari)",
}


def muat_data() -> pd.DataFrame:
    df = query(f"SELECT id, kabupaten_kota, tahun, indikator, nilai, satuan, sumber, dokumen_sumber, verifikasi_sumber, catatan FROM {TABEL_DATA}")
    df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    df["tahun"] = df["tahun"].astype(int)
    df["tipe"] = df["kabupaten_kota"].str.startswith("Kota").map({True: "Kota", False: "Kabupaten"})
    return df


def muat_klaster() -> pd.DataFrame:
    kl = query(f"SELECT * FROM {TABEL_KLASTER}")
    for c in KOLOM_KONDISI:
        kl[c] = pd.to_numeric(kl[c], errors="coerce")
    return kl


def daftar_indikator(df: pd.DataFrame) -> list[str]:
    """Urutan tetap menurut URUT_INDIKATOR; indikator lain menyusul menurut kemunculan di data."""
    ada = df.groupby("indikator")["id"].min().sort_values().index.tolist()
    return [i for i in URUT_INDIKATOR if i in ada] + [i for i in ada if i not in URUT_INDIKATOR]


def satuan_indikator(df: pd.DataFrame) -> dict:
    return df.drop_duplicates("indikator").set_index("indikator")["satuan"].to_dict()


# ---------------------------------------------------------------- sumber data per kotak
def muat_dokumen() -> dict:
    """kode dokumen (S21, S07, ...) -> (judul, penerbit), dari tabel kesfas_sumber_dokumen."""
    try:
        d = query("SELECT kode, judul, penerbit FROM kesfas_sumber_dokumen")
        return {r.kode: (r.judul, r.penerbit) for r in d.itertuples()}
    except Exception:
        return {}


def _pendekkan(t: str, n: int = 105) -> str:
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def _rentang(tahun: list) -> str:
    return str(tahun[0]) if tahun[0] == tahun[-1] else f"{tahun[0]}–{tahun[-1]}"


def sumber_indikator(df: pd.DataFrame, ind: str, thn=None, dok: dict | None = None, rinci: bool = True) -> str | None:
    """Sumber satu indikator, dibaca dari kolom sumber dan dokumen_sumber pada data itu sendiri.
    thn diisi: sumber tahun itu beserta judul dokumennya. thn kosong: sumber per rentang tahun (untuk grafik tren)."""
    if "sumber" not in df.columns:
        return None
    x = df[df["indikator"] == ind]
    if thn is not None:
        x = x[x["tahun"] == thn]
    x = x.dropna(subset=["sumber"])
    if x.empty:
        return None
    per = x.groupby("tahun")["sumber"].agg(lambda v: " / ".join(sorted(set(v)))).sort_index()
    if thn is not None:
        teks = per.iloc[0]
        kode = []
        for v in x["dokumen_sumber"].dropna().unique():
            kode += [k for k in re.findall(r"S\d+", v) if k not in kode]
        judul = [f"{_pendekkan(dok[k][0])} [{k}]" for k in kode if dok and k in dok][:2]
        if judul and rinci:
            teks += ". Dokumen: " + "; ".join(judul)
    else:
        blok, awal, sebelum, lalu = [], None, None, None
        for t, sm in per.items():
            if sm != sebelum:
                if sebelum is not None:
                    blok.append((sebelum, awal, lalu))
                sebelum, awal = sm, t
            lalu = t
        blok.append((sebelum, awal, lalu))
        teks = "; ".join(f"{sm} ({_rentang([a, b])})" for sm, a, b in blok)
    if rinci and "verifikasi_sumber" in x.columns and (x["verifikasi_sumber"] == "Terverifikasi").all():
        teks += ". Angka sudah dicocokkan dengan dokumen sumber"
    return teks


def sumber_klaster(df: pd.DataFrame, tahun: int, dok: dict | None = None) -> str:
    dasar = sumber_indikator(df, KOLOM_INDIKATOR_SURVEI[0], tahun, dok, rinci=False)
    return (f"K-Means 3 kelompok dari keluhan kesehatan, keluhan mengganggu aktivitas, dan lama rawat inap {tahun}"
            + (f" ({dasar})" if dasar else "") + ", diolah Diskominfo Jatim")


def sumber_kartu(D, ind: str, thn, jenis: str = "indikator") -> str | None:
    """Teks sumber untuk kaki sebuah kotak. jenis: indikator | klaster | gabungan (nilai indikator dibagi per klaster)."""
    dok = muat_dokumen()
    if jenis == "klaster":
        return "Klaster: " + sumber_klaster(D.df, 2025, dok) + "."
    t = sumber_indikator(D.df, ind, thn, dok, rinci=(jenis == "indikator"))
    if jenis == "gabungan":
        return (f"Nilai: {t}. " if t else "") + "Klaster: " + sumber_klaster(D.df, 2025, dok) + "."
    return (t + ".") if t else None
