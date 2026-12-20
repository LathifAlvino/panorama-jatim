"""
Angka ringkasan di halaman awal, dihitung dari data (bukan ditulis tangan).
Sumber: database MySQL saja. Setelah admin memuat data baru lewat ETL, angkanya ikut berubah.
"""
import pandas as pd
import streamlit as st
from sqlalchemy import text

from core.config import KARTU, STATISTIK_KET

JATIM = "Jawa Timur"

# tabel panjang di database: (tabel, kolom wilayah, kolom indikator)
_TABEL = [("data_kesehatan_long", "indikator"), ("lansia_data_long", "indikator"),
          ("eko_data_long", "indikator")]
_JALAN_INDIKATOR = 4  # jumlah jalan, jalan negara, provinsi, kab/kota


def _dari_db() -> dict:
    from core.db import get_engine
    wilayah, indikator, tahun = set(), 0, []
    with get_engine().connect() as c:
        for tabel, kol in _TABEL:
            indikator += c.execute(text(f"SELECT COUNT(DISTINCT {kol}) FROM {tabel}")).scalar() or 0
            lo, hi = c.execute(text(f"SELECT MIN(tahun), MAX(tahun) FROM {tabel}")).one()
            tahun += [lo, hi]
            wilayah |= {r[0] for r in c.execute(text(f"SELECT DISTINCT kabupaten_kota FROM {tabel}"))}
        lo, hi = c.execute(text("SELECT MIN(tahun), MAX(tahun) FROM jalan_panjang")).one()
        tahun += [lo, hi]
        wilayah |= {r[0] for r in c.execute(text("SELECT DISTINCT kabupaten_kota FROM jalan_panjang"))}
        indikator += _JALAN_INDIKATOR
    return _susun(wilayah, indikator, tahun)


def _susun(wilayah: set, indikator: int, tahun: list) -> dict:
    n_wilayah = len({w for w in wilayah if w and w != JATIM and (str(w).startswith(("Kabupaten ", "Kota ")))})
    tahun = [int(t) for t in tahun if pd.notna(t)]
    return {"wilayah": n_wilayah or 38, "topik": len(KARTU), "indikator": int(indikator),
            "rentang": f"{min(tahun)}–{max(tahun)}"}


@st.cache_data(ttl=300, show_spinner=False)
def ringkasan() -> dict:
    return _dari_db()


def kartu_angka() -> list[tuple[str, str, str]]:
    """Empat kartu angka hero: (angka, label, keterangan)."""
    r = ringkasan()
    return [
        (str(r["wilayah"]), "Kabupaten/Kota", STATISTIK_KET["wilayah"]),
        (str(r["topik"]), "Topik Pembangunan", STATISTIK_KET["topik"]),
        (str(r["indikator"]), "Indikator", STATISTIK_KET["indikator"]),
        (r["rentang"], "Rentang Data", STATISTIK_KET["rentang"]),
    ]
