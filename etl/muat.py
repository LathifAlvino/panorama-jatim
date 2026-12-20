"""
Load: menulis hasil transform ke MySQL dan mencatat riwayat ETL.
Hanya dipanggil dari halaman ETL yang sudah memeriksa login admin; fungsi tulis juga menolak bila `admin` tidak True.
Nama tabel dan kolom hanya berasal dari etl/target.py, tidak pernah dari isi file yang diunggah.
"""
from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime

import numpy as np
import pandas as pd
from sqlalchemy import text

from etl.target import JALAN_KOLOM, Target

DDL_RIWAYAT = """CREATE TABLE IF NOT EXISTS etl_riwayat (
  id INT AUTO_INCREMENT PRIMARY KEY,
  waktu DATETIME NOT NULL,
  admin VARCHAR(50) NOT NULL,
  topik VARCHAR(60) NOT NULL,
  tabel VARCHAR(60) NOT NULL,
  nama_file VARCHAR(200) NOT NULL,
  status VARCHAR(20) NOT NULL,
  baris_dibaca INT NOT NULL,
  baris_bersih INT NOT NULL,
  baris_baru INT NOT NULL,
  baris_diperbarui INT NOT NULL,
  periode VARCHAR(30) NULL,
  pesan VARCHAR(300) NULL
)"""

MODE_PERBARUI = "perbarui"   # tambah baris baru + perbarui nilai yang berbeda
MODE_LEWATI = "lewati"       # hanya tambah baris baru


@dataclass
class Rencana:
    baru: int
    beda: int
    sama: int


def siapkan(engine, target: Target):
    with engine.begin() as c:
        c.execute(text(DDL_RIWAYAT))
        if target.ddl:
            c.execute(text(target.ddl))


def _nn(x):
    return None if x is None or (isinstance(x, float) and np.isnan(x)) or x is pd.NA else x


def _jalan_lebar(df: pd.DataFrame) -> pd.DataFrame:
    """Bentuk panjang -> lebar tabel jalan_panjang (satu baris per wilayah-tahun)."""
    d = df.copy()
    d["kol"] = d["indikator"].map(JALAN_KOLOM)
    w = d.pivot_table(index=["kabupaten_kota", "tahun"], columns="kol", values="nilai", aggfunc="last", dropna=False)
    return w.reset_index()


def _ada(engine, target: Target, df: pd.DataFrame) -> pd.DataFrame:
    """Baris yang sudah ada di database pada rentang tahun dan wilayah file ini."""
    t0, t1 = int(df["tahun"].min()), int(df["tahun"].max())
    kolom = ", ".join(target.kolom)
    with engine.connect() as c:
        return pd.read_sql(text(f"SELECT {kolom} FROM {target.tabel} WHERE tahun BETWEEN :a AND :b"), c, params={"a": t0, "b": t1})


def rencana(engine, target: Target, df: pd.DataFrame, mode: str = MODE_PERBARUI) -> Rencana:
    """Hitung apa yang akan terjadi tanpa menulis apa pun."""
    siapkan(engine, target)
    if df.empty:
        return Rencana(0, 0, 0)
    _, baru, beda, sama = _bandingkan(engine, target, df)
    return Rencana(len(baru), len(beda), len(sama))


def _bandingkan(engine, target: Target, df: pd.DataFrame):
    kunci = list(target.kunci)
    isi = _jalan_lebar(df) if target.bentuk == "jalan" else df
    ada = _ada(engine, target, isi)
    nilai_kol = [c for c in ("jalan_negara", "jalan_provinsi", "jalan_kabupaten_kota", "jumlah_jalan")
                 if c in isi] if target.bentuk == "jalan" else ["nilai"]
    ada_k = ada[kunci + [c for c in nilai_kol if c in ada]].copy()
    for c in nilai_kol:
        if c in ada_k:
            ada_k[c] = pd.to_numeric(ada_k[c], errors="coerce")
    m = isi.merge(ada_k, on=kunci, how="left", suffixes=("", "_db"), indicator=True)
    baru = m[m["_merge"] == "left_only"]
    ada_m = m[m["_merge"] == "both"]
    berbeda = pd.Series(False, index=ada_m.index)
    for c in nilai_kol:
        a, b = ada_m[c], ada_m[c + "_db"]
        berbeda |= ~((a.isna() & b.isna()) | (np.isclose(a.fillna(-1e18), b.fillna(-1e18), atol=0.005)))
    return isi, baru.drop(columns=["_merge"] + [c + "_db" for c in nilai_kol if c + "_db" in baru]), \
        ada_m[berbeda].drop(columns=["_merge"]), ada_m[~berbeda]


def muat(engine, target: Target, df: pd.DataFrame, *, admin: bool, nama_admin: str, nama_file: str,
         baris_dibaca: int, periode: str, mode: str = MODE_PERBARUI) -> dict:
    """Tulis ke database dalam satu transaksi (gagal di tengah = tidak ada yang tersimpan) lalu catat riwayat."""
    if not admin:
        raise PermissionError("Hanya admin yang boleh memuat data ke database.")
    siapkan(engine, target)
    status, pesan, n_baru, n_beda = "Berhasil", None, 0, 0
    try:
        isi, baru, beda, _ = _bandingkan(engine, target, df)
        kunci = list(target.kunci)
        with engine.begin() as c:
            if len(baru):
                tulis = baru.copy()
                if target.id_otomatis:
                    mulai = c.execute(text(f"SELECT COALESCE(MAX(id), 0) FROM {target.tabel}")).scalar()
                    tulis["id"] = range(int(mulai) + 1, int(mulai) + 1 + len(tulis))
                    tulis["sumber"] = "Unggahan ETL Panorama"
                for k in target.kolom:
                    if k not in tulis:
                        tulis[k] = None
                tulis = tulis[list(target.kolom)].astype(object).where(tulis[list(target.kolom)].notna(), None)
                tulis.to_sql(target.tabel, c, if_exists="append", index=False, chunksize=1000)
                n_baru = len(tulis)
            if mode == MODE_PERBARUI and len(beda):
                set_kol = ([k for k in ("jalan_negara", "jalan_provinsi", "jalan_kabupaten_kota", "jumlah_jalan") if k in beda]
                           if target.bentuk == "jalan" else ["nilai"])
                sql = (f"UPDATE {target.tabel} SET " + ", ".join(f"{k} = :{k}" for k in set_kol)
                       + " WHERE " + " AND ".join(f"{k} = :k_{k}" for k in kunci))
                paket = [{**{k: _nn(r[k]) for k in set_kol}, **{f"k_{k}": r[k] for k in kunci}}
                         for r in beda.to_dict("records")]
                for p in paket:
                    p["k_tahun"] = int(p["k_tahun"])
                c.execute(text(sql), paket)
                n_beda = len(paket)
    except Exception as e:  # catat kegagalan, lalu teruskan ke pemanggil
        status, pesan = "Gagal", str(getattr(e, "orig", e))[:290]
        _catat(engine, target, nama_admin, nama_file, status, baris_dibaca, len(df), 0, 0, periode, pesan)
        raise
    _catat(engine, target, nama_admin, nama_file, status, baris_dibaca, len(df), n_baru, n_beda, periode, pesan)
    return {"baru": n_baru, "diperbarui": n_beda, "dilewati": len(df) - n_baru - (n_beda if mode == MODE_PERBARUI else 0)}


def _catat(engine, target, admin, nama_file, status, dibaca, bersih, baru, beda, periode, pesan):
    with engine.begin() as c:
        c.execute(text(
            "INSERT INTO etl_riwayat (waktu, admin, topik, tabel, nama_file, status, baris_dibaca, baris_bersih, baris_baru, "
            "baris_diperbarui, periode, pesan) VALUES (:w, :a, :t, :tb, :f, :s, :d, :b, :n, :u, :p, :m)"),
            dict(w=datetime.now(), a=admin, t=target.judul, tb=target.tabel, f=nama_file[:200], s=status, d=int(dibaca),
                 b=int(bersih), n=int(baru), u=int(beda), p=periode, m=pesan))


def riwayat(engine, batas: int = 15) -> pd.DataFrame:
    with engine.begin() as c:
        c.execute(text(DDL_RIWAYAT))
    with engine.connect() as c:
        return pd.read_sql(text("SELECT waktu, topik, nama_file, status, baris_dibaca, baris_baru, baris_diperbarui, periode "
                                "FROM etl_riwayat ORDER BY id DESC LIMIT :n"), c, params={"n": batas})
