"""
Memuat data topik tim ke MySQL: Kesehatan - Lansia, Ekonomi, dan Infrastruktur jalan.
Biasanya tidak dijalankan sendiri: python database/muat_data.py memanggil file ini setelah data Fasilitas.
Kalau mau dijalankan sendiri:   python database/muat_data_tim.py

Aturan sama dengan Fasilitas:
- tabel data (..._data_long, dst.) hanya diisi bila masih kosong, jadi aman dijalankan berulang
  dan tidak menimpa data yang nanti ditambahkan lewat menu ETL;
- tabel klaster (..._klaster) dan tabel referensi Lansia (lansia_wilayah, lansia_penduduk, lansia_kemiskinan; tidak diisi lewat menu ETL)
  selalu dibuat ulang dari CSV.
Semua nama wilayah diseragamkan: "Kabupaten X", "Kota X", dan "Jawa Timur" untuk tingkat provinsi.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "database" / "data"
sys.path.insert(0, str(ROOT))

JK = {"laki_laki": "Laki-laki", "perempuan": "Perempuan", "laki_laki_perempuan": "Total"}


# ------------------------------------------------------------------ bantuan
def _baku(nama: str, tipe: str | None = None) -> str:
    """Nama wilayah baku. tipe dipakai bila nama tidak memuat 'Kota' (data Lansia dan Infrastruktur)."""
    nama = nama.strip()
    if nama in ("Jawa Timur", "Provinsi Jawa Timur"):
        return "Jawa Timur"
    if nama.startswith(("Kabupaten ", "Kota ")):
        return nama
    if nama.startswith("Kab. "):
        return "Kabupaten " + nama[5:]
    return ("Kota " + nama) if tipe == "Kota" else "Kabupaten " + nama


def _isi_jika_kosong(engine, tabel: str, df: pd.DataFrame):
    with engine.connect() as conn:
        n = conn.execute(text(f"SELECT COUNT(*) FROM {tabel}")).scalar()
    if n == 0:
        df.to_sql(tabel, engine, if_exists="append", index=False, chunksize=1000)
        print(f"{tabel}: {len(df)} baris dimuat.")
    else:
        print(f"{tabel}: sudah berisi {n} baris, dilewati.")


def _bangun_ulang(engine, tabel: str, df: pd.DataFrame):
    with engine.begin() as conn:
        conn.execute(text(f"DELETE FROM {tabel}"))
    df.to_sql(tabel, engine, if_exists="append", index=False)
    print(f"{tabel}: {len(df)} baris dimuat.")


def _cek_kunci(df: pd.DataFrame, kunci: list, nama: str):
    dup = df.duplicated(kunci, keep=False)
    if dup.any():
        raise ValueError(f"{nama}: ada {int(dup.sum())} baris kembar pada {kunci}, contoh: {df[dup].head(3).to_dict('records')}")


# ------------------------------------------------------------------ Kesehatan - Lansia
def _lansia():
    d = DATA / "lansia"
    w = pd.read_csv(d / "wilayah.csv", dtype=str)
    peta = {r.kode: _baku(r.nama, r.tipe) for r in w.itertuples()}

    def baca(nama):
        x = pd.read_csv(d / f"{nama}.csv", dtype={"kode": str})
        x["kabupaten_kota"] = x["kode"].map(peta)
        if x["kabupaten_kota"].isna().any():
            raise ValueError(f"lansia/{nama}.csv: kode wilayah tidak dikenal")
        return x

    bagian = []

    def tambah(x, kolom_ke_indikator):
        x = x.copy()
        if "jenis_kelamin" in x:
            x["jenis_kelamin"] = x["jenis_kelamin"].map(JK)
        for kol, ind in kolom_ke_indikator.items():
            t = x[["kabupaten_kota", "tahun", "jenis_kelamin"]].copy()
            t["indikator"], t["nilai"], t["satuan"] = ind, x[kol], "%"
            bagian.append(t)

    tambah(baca("keluhan_kesehatan"), {"persen": "Lansia dengan keluhan kesehatan"})
    tambah(baca("berobat_jalan"), {"persen": "Lansia berkeluhan yang berobat jalan"})
    tambah(baca("alasan_tidak_berobat"), {
        "persen_tidak_berobat_jalan": "Lansia berkeluhan yang tidak berobat jalan",
        "tidak_ada_biaya": "Alasan tidak berobat: tidak ada biaya",
        "mengobati_sendiri": "Alasan tidak berobat: mengobati sendiri",
        "merasa_tidak_perlu": "Alasan tidak berobat: merasa tidak perlu",
        "lainnya": "Alasan tidak berobat: lainnya"})
    tambah(baca("tempat_berobat"), {
        "rs_pemerintah": "Tempat berobat: RS pemerintah", "rs_swasta": "Tempat berobat: RS swasta",
        "praktik_dokter_bidan": "Tempat berobat: praktik dokter/bidan", "klinik": "Tempat berobat: klinik",
        "puskesmas_pustu": "Tempat berobat: puskesmas/pustu", "ukbm": "Tempat berobat: UKBM",
        "praktik_batra_tradisional": "Tempat berobat: praktik batra/tradisional", "lainnya": "Tempat berobat: lainnya"})
    long = pd.concat(bagian, ignore_index=True)
    _cek_kunci(long, ["kabupaten_kota", "tahun", "jenis_kelamin", "indikator"], "lansia_data_long")

    pend = baca("penduduk").drop(columns="kode")
    pend = pend[["kabupaten_kota"] + [c for c in pend.columns if c != "kabupaten_kota"]]
    mis = baca("kemiskinan")[["kabupaten_kota", "tahun", "persen_miskin"]]
    _cek_kunci(pend, ["kabupaten_kota", "tahun"], "lansia_penduduk")
    _cek_kunci(mis, ["kabupaten_kota", "tahun"], "lansia_kemiskinan")
    jml = baca("lansia_jumlah")[["kabupaten_kota", "tahun", "jumlah_ribu"]]
    spm = baca("spm_skrining_lansia")[["kabupaten_kota", "tahun", "puskesmas", "sasaran_lansia", "skrining_lansia", "persen_skrining"]]
    _cek_kunci(jml, ["kabupaten_kota", "tahun"], "lansia_jumlah")
    _cek_kunci(spm, ["kabupaten_kota", "tahun"], "lansia_spm")
    wil = pd.DataFrame({"kode": w["kode"], "kabupaten_kota": w["kode"].map(peta), "nama": w["nama"], "tipe": w["tipe"]})

    k = pd.read_csv(d / "hasil_klaster_2025.csv", dtype={"kode": str})
    k["kabupaten_kota"] = [_baku(n, t) for n, t in zip(k["nama"], k["tipe"])]
    # Label tingkat kerentanan: urutkan klaster menurut "sakit tapi tidak berobat jalan" (sama dengan dashboard tim Lansia)
    tak = (k["keluhan"] * (100 - k["berobat_jalan"]) / 100).groupby(k["klaster"]).mean().sort_values()
    nama_tingkat = dict(zip(tak.index, ["Kerentanan Rendah", "Kerentanan Sedang", "Kerentanan Tinggi"]))
    k["label"] = k["klaster"].map(nama_tingkat)
    k["tahun_data"] = 2025
    k = k[["kabupaten_kota", "klaster", "label", "keluhan", "berobat_jalan", "mengobati_sendiri",
           "ke_puskesmas", "ke_rs", "ke_dokter_bidan", "tahun_data"]]

    _isi_jika_kosong(_ENGINE, "lansia_data_long", long)
    # tabel referensi (tidak diisi lewat menu ETL): selalu dibuat ulang dari CSV, seperti tabel klaster
    _bangun_ulang(_ENGINE, "lansia_wilayah", wil)
    _bangun_ulang(_ENGINE, "lansia_penduduk", pend)
    _bangun_ulang(_ENGINE, "lansia_kemiskinan", mis)
    _bangun_ulang(_ENGINE, "lansia_jumlah", jml)
    _bangun_ulang(_ENGINE, "lansia_spm", spm)
    _bangun_ulang(_ENGINE, "lansia_klaster", k)


# ------------------------------------------------------------------ Ekonomi
EKO = {"pdrb_per_kapita": ("PDRB per kapita", "ribu Rp"), "persen_kemiskinan": ("Persentase penduduk miskin", "%"),
       "tpt_persen": ("Tingkat pengangguran terbuka (TPT)", "%"), "tpak_persen": ("Tingkat partisipasi angkatan kerja (TPAK)", "%")}


def _ekonomi():
    d = DATA / "ekonomi"
    kab = pd.read_csv(d / "data_indikator_tahunan.csv", sep=";")
    prov = pd.read_csv(d / "data_provinsi_tahunan.csv", sep=";")
    prov["kabupaten_kota"] = "Jawa Timur"
    x = pd.concat([kab, prov], ignore_index=True)
    x["kabupaten_kota"] = x["kabupaten_kota"].map(_baku)
    bagian = []
    for kol, (ind, sat) in EKO.items():
        t = x[["kabupaten_kota", "tahun"]].copy()
        t["indikator"], t["nilai"], t["satuan"] = ind, x[kol], sat
        t["catatan"] = x["catatan_tpt"] if kol == "tpt_persen" else None
        bagian.append(t)
    long = pd.concat(bagian, ignore_index=True)
    _cek_kunci(long, ["kabupaten_kota", "tahun", "indikator"], "eko_data_long")
    _isi_jika_kosong(_ENGINE, "eko_data_long", long)

    k = pd.read_csv(d / "master_hasil_clustering_ekonomi.csv", sep=";")
    k["kabupaten_kota"] = k["kabupaten_kota"].map(_baku)
    k = k[["kabupaten_kota", "klaster_id", "nama_klaster", "pdrb_per_kapita", "persen_kemiskinan", "tpt_persen", "tpak_persen"]]
    _bangun_ulang(_ENGINE, "eko_klaster", k)


# ------------------------------------------------------------------ Infrastruktur jalan
def _kmeans(X: np.ndarray, k: int = 3, seed: int = 42, n_init: int = 30) -> np.ndarray:
    """K-Means sederhana (inisialisasi k-means++, beberapa kali ulang, hasil tetap karena seed dikunci)."""
    rng = np.random.default_rng(seed)
    terbaik = None
    for _ in range(n_init):
        pusat = [X[rng.integers(len(X))]]
        for _ in range(k - 1):
            jarak = np.min([((X - c) ** 2).sum(1) for c in pusat], axis=0)
            pusat.append(X[rng.choice(len(X), p=jarak / jarak.sum())])
        pusat = np.array(pusat)
        for _ in range(100):
            lab = ((X[:, None, :] - pusat[None]) ** 2).sum(2).argmin(1)
            baru = np.array([X[lab == i].mean(0) if (lab == i).any() else pusat[i] for i in range(k)])
            if np.allclose(baru, pusat):
                break
            pusat = baru
        inersia = ((X - pusat[lab]) ** 2).sum()
        if terbaik is None or inersia < terbaik[0]:
            terbaik = (inersia, lab)
    return terbaik[1]


def _klaster_jalan(pj: pd.DataFrame) -> pd.DataFrame:
    """Dashboard tim Infrastruktur tidak memuat klaster, jadi dibuat di sini: K-Means (k=3) pada panjang jalan negara,
    provinsi, dan kabupaten/kota tahun 2025 (distandardisasi). Label menurut rata-rata jumlah jalan."""
    x = pj[(pj["tahun"] == 2025) & (pj["kabupaten_kota"] != "Jawa Timur")].copy()
    fitur = ["jalan_negara", "jalan_provinsi", "jalan_kabupaten_kota"]
    m = x[fitur].astype(float)
    m = m.fillna(m.median())
    z = ((m - m.mean()) / m.std(ddof=0)).values
    x["klaster"] = _kmeans(z)
    urut = x.groupby("klaster")["jumlah_jalan"].mean().sort_values(ascending=False).index
    nama = dict(zip(urut, ["Jaringan Panjang", "Jaringan Sedang", "Jaringan Pendek"]))
    x["label"] = x["klaster"].map(nama)
    x["tahun_data"] = 2025
    return x[["kabupaten_kota", "klaster", "label"] + fitur + ["jumlah_jalan", "tahun_data"]]


def _jalan():
    d = DATA / "infrastruktur"

    def baku(df):
        df = df.copy()
        df["kabupaten_kota"] = df["kabupaten_kota"].map(lambda n: _baku(n))  # nama tanpa awalan = kabupaten
        return df

    pj = baku(pd.read_csv(d / "master_infrastruktur_jalan_clean.csv"))
    _cek_kunci(pj, ["kabupaten_kota", "tahun"], "jalan_panjang")
    _isi_jika_kosong(_ENGINE, "jalan_panjang", pj)
    _bangun_ulang(_ENGINE, "jalan_klaster", _klaster_jalan(pj))
    _isi_jika_kosong(_ENGINE, "jalan_kondisi_provinsi", baku(pd.read_csv(d / "kondisi_jalan_provinsi_clean.csv")))
    fc = baku(pd.read_csv(d / "forecast_jalan_provinsi_2026_2027.csv"))
    _bangun_ulang(_ENGINE, "jalan_forecast", fc)      # selalu dibuat ulang dari CSV (tahun forecast bisa bertambah, mis. 2026-2028)


# ------------------------------------------------------------------ titik masuk
_ENGINE = None


def muat(engine):
    global _ENGINE
    _ENGINE = engine
    skema = (ROOT / "database" / "schema" / "topik_tim.sql").read_text(encoding="utf-8")
    with engine.begin() as conn:
        # lansia_penduduk: kolom jumlah_penduduk_ribu dilebarkan ke 3 desimal (data BPS 2023-2025 memuat 3 desimal; sebelumnya dibulatkan 1 desimal)
        conn.execute(text("DROP TABLE IF EXISTS lansia_penduduk"))
        for stmt in skema.split(";"):
            if stmt.strip():
                conn.execute(text(stmt))
    _lansia()
    _ekonomi()
    _jalan()


if __name__ == "__main__":
    from core.dbconfig import url_database
    muat(create_engine(url_database()))
