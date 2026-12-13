"""Akses data topik Kesehatan - Fasilitas (membaca dari MySQL lewat core.db)."""
import pandas as pd
import streamlit as st

from core.db import query
from topik.kesehatan_fasilitas import analisis as a

TABEL_DATA = "data_kesehatan_long"
TABEL_KLASTER = "kesfas_klaster"

LABEL_KLASTER = {0: "Keluhan Rendah", 1: "Keluhan Tinggi", 2: "Sedang"}
URUT_KLASTER = ["Keluhan Tinggi", "Sedang", "Keluhan Rendah"]
WARNA_KLASTER = {
    "Keluhan Tinggi": "#C1432D",
    "Sedang": "#3E6D9C",
    "Keluhan Rendah": "#4C8C5B",
    "Belum diklaster": "#9AA0A6",
}

# Urutan tampil indikator (fasilitas dulu, lalu tenaga, lalu kondisi penduduk). Indikator baru dari ETL ditaruh di akhir.
URUT_INDIKATOR = [
    "Jumlah Rumah Sakit Umum", "Jumlah Rumah Sakit Khusus",
    "Jumlah Puskesmas", "Jumlah Posyandu",
    "Jumlah Tenaga Medis di Puskesmas", "Jumlah Tenaga Paramedis di Puskesmas",
    "Persentase Penduduk dengan Keluhan Kesehatan", "Persentase Keluhan yang Mengganggu Aktivitas",
    "Persentase Penduduk yang Mengobati Sendiri", "Rata-rata Lama Rawat Inap",
]

KOLOM_INDIKATOR_SURVEI = URUT_INDIKATOR[6:]   # empat indikator kondisi penduduk (Susenas)

KOLOM_KONDISI = {
    "keluhan_kesehatan": "Keluhan kesehatan (%)",
    "keluhan_terganggu_aktivitas": "Mengganggu aktivitas (%)",
    "mengobati_sendiri": "Mengobati sendiri (%)",
    "rata2_lama_rawat_inap": "Lama rawat inap (hari)",
}


def muat_data() -> pd.DataFrame:
    df = query(f"SELECT id, kabupaten_kota, tahun, indikator, nilai, satuan, catatan FROM {TABEL_DATA}")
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


# ----------------------------------------------------------------------------------------------------------------------
# Penduduk, rasio per 100 ribu penduduk, klaster fasilitas, dan proyeksi
# ----------------------------------------------------------------------------------------------------------------------
INDIKATOR_PENDUDUK = "Jumlah penduduk"       # indikator di tabel pdd_penduduk (ribu jiwa), diisi topik Kependudukan
URUT_KLASTER_FAS = ["Fasilitas Rendah", "Sedang", "Fasilitas Tinggi"]
WARNA_KLASTER_FAS = {"Fasilitas Rendah": "#C1432D", "Sedang": "#3E6D9C", "Fasilitas Tinggi": "#4C8C5B", "Belum diklaster": "#9AA0A6"}
KOLOM_FITUR_FAS = {k: f"{a.NAMA_PENDEK[k]} per 100 rb penduduk" for k in a.KOLOM_KLASTER}
NAMA_RASIO = list(a.NAMA_RASIO.values())


def muat_penduduk() -> pd.DataFrame:
    """Penduduk per kabupaten/kota (ribu jiwa) dari pdd_penduduk. Kosong bila tabelnya belum ada atau belum terisi."""
    try:
        p = query("SELECT kabupaten_kota, tahun, nilai FROM pdd_penduduk WHERE indikator = :i", {"i": INDIKATOR_PENDUDUK})
    except Exception:
        return pd.DataFrame(columns=["kabupaten_kota", "tahun", "nilai"])
    p["nilai"] = pd.to_numeric(p["nilai"], errors="coerce")
    return p


@st.cache_data(ttl=600, show_spinner="Menghitung rasio, klaster, dan proyeksi…")
def paket() -> dict:
    """Satu paket hasil hitung yang dipakai mesin dashboard dan bagian tambahan card ini.
    mode = "fasilitas": rasio per 100 ribu penduduk tersedia, klaster dari fasilitas.
    mode = "survei"   : pdd_penduduk kosong, kembali ke tampilan lama (klaster dari 4 indikator survei)."""
    df = muat_data()
    kl_survei = muat_klaster()
    pend = muat_penduduk()
    pw = a.penduduk_lebar(pend)
    rasio = a.baris_rasio(df, pw)
    if rasio.empty:
        return dict(mode="survei", df=df, kl=kl_survei, prak=None, pw=pw, proj=None, model=None, rasio=rasio,
                    tanpa_penduduk=sorted(set(df["kabupaten_kota"])))

    dfx = pd.concat([df, rasio], ignore_index=True)
    model = a.klaster_fasilitas(a.lebar_tahun(rasio, a.TAHUN_AKHIR_FASILITAS))
    dasar_tahun = a.lebar_tahun(df, a.TAHUN_AKHIR_FASILITAS, {d: a.KODE[d] for d in a.NAMA_RASIO})
    proj = a.proyeksi_semua(df, pw)

    # kl untuk mesin dashboard: semua wilayah, label klaster fasilitas; kolom kondisi dan klaster survei ikut sebagai pembanding
    semua = pd.DataFrame({"kabupaten_kota": sorted(set(df["kabupaten_kota"]))})
    kl = semua.merge(model["kl"], on="kabupaten_kota", how="left")
    ks = kl_survei.rename(columns={"label": "label_kondisi"})[["kabupaten_kota", "label_kondisi"] + list(KOLOM_KONDISI)]
    kl = kl.merge(ks, on="kabupaten_kota", how="left")

    prak = pd.concat([
        proj["long"][proj["long"]["kabupaten_kota"] != "Jawa Timur (total)"][["kabupaten_kota", "tahun", "indikator", "nilai"]],
        proj["rasio_long"][["kabupaten_kota", "tahun", "indikator", "nilai"]] if len(proj["rasio_long"]) else None,
    ], ignore_index=True)
    return dict(mode="fasilitas", df=dfx, kl=kl, prak=prak, pw=pw, proj=proj, model=model, rasio=rasio, dasar_tahun=dasar_tahun,
                tanpa_penduduk=a.wilayah_tanpa_penduduk(df, pw))
