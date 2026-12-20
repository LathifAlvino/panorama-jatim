"""
Memuat data ke MySQL: topik Kesehatan - Fasilitas (file ini) lalu topik tim (muat_data_tim.py).
Jalankan dari folder utama proyek:   python database/muat_data.py

Tabel Kesehatan - Fasilitas (revisi 14 Des 2026, alasan ada di topik/kesehatan_fasilitas/CATATAN_REVISI.md):
- data_kesehatan_long  : dari database/data/data_kesehatan_jatim_long.csv (7 indikator). Diisi hanya jika tabelnya kosong.
                         Dibuat ulang otomatis bila masih berisi data versi lama (tenaga kesehatan atau mengobati sendiri)
                         atau berstruktur lama. Tambahkan --ulang-kesfas untuk memaksa isi ulang.
- kesfas_klaster       : selalu dibuat ulang dari database/data/hasil_klastering_baru.csv
                         (hasil database/hitung_klaster_kesfas.py)
- kesfas_sumber_dokumen: selalu dibuat ulang dari database/data/kesfas_sumber_dokumen.csv
- kesfas_rs_kepemilikan, kesfas_bukti_file, kesfas_validasi : sudah tidak dipakai, dibuang bila ada.
- tabel topik tim (lansia_, eko_, jalan_): lihat database/muat_data_tim.py
"""
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import bindparam, create_engine, text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.dbconfig import pastikan_database, url_database  # noqa: E402

ULANG = "--ulang-kesfas" in sys.argv
CSV = ROOT / "database" / "data"
HAPUS_INDIKATOR = ("Jumlah Tenaga Medis di Puskesmas", "Jumlah Tenaga Paramedis di Puskesmas",
                   "Persentase Penduduk yang Mengobati Sendiri")        # indikator versi lama yang sudah dibuang
TABEL_DIBUANG = ("kesfas_bukti_file", "kesfas_validasi", "kesfas_rs_kepemilikan")   # tabel anak (bukti) dibuang lebih dulu

print(f"Database '{pastikan_database()}' siap.")   # dibuat otomatis bila belum ada
engine = create_engine(url_database())

# 1. buang tabel yang sudah tidak dipakai, ganti kesfas_klaster berstruktur lama, lalu buat tabel yang belum ada
def _kolom(conn, tabel):
    return {r[0] for r in conn.execute(text(
        "SELECT COLUMN_NAME FROM information_schema.COLUMNS WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = :t"),
        {"t": tabel})}


skema = (ROOT / "database" / "schema" / "kesehatan_fasilitas.sql").read_text(encoding="utf-8")
with engine.begin() as conn:
    for t in TABEL_DIBUANG:
        conn.execute(text(f"DROP TABLE IF EXISTS {t}"))
    if "mengobati_sendiri" in _kolom(conn, "kesfas_klaster"):        # struktur lama punya 4 kolom survei
        conn.execute(text("DROP TABLE kesfas_klaster"))
        print("kesfas_klaster: struktur lama dibuang, dibuat ulang.")
    for stmt in skema.split(";"):
        if stmt.strip():
            conn.execute(text(stmt))

# 2. data utama (hanya jika kosong, atau masih berisi data versi lama)
with engine.begin() as conn:
    if "dokumen_sumber" not in _kolom(conn, "data_kesehatan_long"):      # struktur sangat lama
        conn.execute(text("DROP TABLE IF EXISTS data_kesehatan_long"))
        print("data_kesehatan_long: struktur lama dibuang, dibuat ulang.")
        conn.execute(text(skema.split(";")[0]))
    lama = conn.execute(text("SELECT COUNT(*) FROM data_kesehatan_long WHERE indikator IN :ind").bindparams(
        bindparam("ind", expanding=True)), {"ind": list(HAPUS_INDIKATOR)}).scalar()
    if ULANG or lama:
        conn.execute(text("DELETE FROM data_kesehatan_long"))
        print("data_kesehatan_long: isi versi lama dihapus, dimuat ulang.")
with engine.connect() as conn:
    n = conn.execute(text("SELECT COUNT(*) FROM data_kesehatan_long")).scalar()
if n == 0:
    d = pd.read_csv(CSV / "data_kesehatan_jatim_long.csv", keep_default_na=False, na_values=[""])
    d.to_sql("data_kesehatan_long", engine, if_exists="append", index=False, chunksize=1000)
    print(f"data_kesehatan_long: {len(d)} baris dimuat.")
else:
    print(f"data_kesehatan_long: sudah berisi {n} baris, dilewati.")

# 3. klaster (dibuat ulang; label dan angka sudah ada di CSV hasil hitung_klaster_kesfas.py)
out = pd.read_csv(CSV / "hasil_klastering_baru.csv")
with engine.begin() as conn:
    conn.execute(text("DELETE FROM kesfas_klaster"))
out.to_sql("kesfas_klaster", engine, if_exists="append", index=False)
print(f"kesfas_klaster: {len(out)} baris dimuat.")

# 3b. dokumen sumber (dibuat ulang)
with engine.begin() as conn:
    conn.execute(text("DELETE FROM kesfas_sumber_dokumen"))
sd = pd.read_csv(CSV / "kesfas_sumber_dokumen.csv", keep_default_na=False, na_values=[""])
sd.to_sql("kesfas_sumber_dokumen", engine, if_exists="append", index=False, chunksize=500)
print(f"kesfas_sumber_dokumen: {len(sd)} baris dimuat.")

# 4. topik tim (Lansia, Ekonomi, Infrastruktur)
from database import muat_data_tim  # noqa: E402

muat_data_tim.muat(engine)
