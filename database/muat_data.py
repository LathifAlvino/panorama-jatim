"""
Memuat data ke MySQL: topik Kesehatan - Fasilitas (file ini) lalu topik tim (muat_data_tim.py).
Jalankan dari folder utama proyek:   python database/muat_data.py

Tabel Kesehatan - Fasilitas (master v8, 9 Des 2026):
- data_kesehatan_long    : dari database/data/data_kesehatan_jatim_long.csv (10 indikator). Diisi hanya jika tabelnya masih
                           kosong. Jika tabel lama (tanpa kolom dokumen_sumber) terdeteksi, tabel dibuat ulang dengan
                           struktur baru lalu diisi. Tambahkan --ulang-kesfas untuk memaksa isi ulang.
- kesfas_klaster         : selalu dibuat ulang dari database/data/hasil_klastering_baru.csv
- kesfas_rs_kepemilikan, kesfas_sumber_dokumen, kesfas_bukti_file, kesfas_validasi : selalu dibuat ulang dari CSV di
                           database/data/ dengan nama yang sama.
- tabel topik tim (lansia_, eko_, jalan_): lihat database/muat_data_tim.py
"""
import sys
from pathlib import Path

import pandas as pd
from sqlalchemy import create_engine, text

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from core.dbconfig import pastikan_database, url_database  # noqa: E402

ULANG = "--ulang-kesfas" in sys.argv
CSV = ROOT / "database" / "data"
LABEL = {0: "Keluhan Rendah", 1: "Keluhan Tinggi", 2: "Sedang"}
KOLOM = {
    "Persentase Penduduk dengan Keluhan Kesehatan": "keluhan_kesehatan",
    "Persentase Keluhan yang Mengganggu Aktivitas": "keluhan_terganggu_aktivitas",
    "Persentase Penduduk yang Mengobati Sendiri": "mengobati_sendiri",
    "Rata-rata Lama Rawat Inap": "rata2_lama_rawat_inap",
}

print(f"Database '{pastikan_database()}' siap.")   # dibuat otomatis bila belum ada
engine = create_engine(url_database())

# 1. buat tabel kalau belum ada
skema = (ROOT / "database" / "schema" / "kesehatan_fasilitas.sql").read_text(encoding="utf-8")
with engine.begin() as conn:
    for stmt in skema.split(";"):
        if stmt.strip():
            conn.execute(text(stmt))

# 2. data utama (hanya jika kosong, atau tabel lama dibuat ulang)
with engine.begin() as conn:
    kolom = {r[0] for r in conn.execute(text(
        "SELECT COLUMN_NAME FROM information_schema.COLUMNS "
        "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'data_kesehatan_long'"))}
    if "dokumen_sumber" not in kolom:           # struktur lama -> ganti dengan struktur baru
        conn.execute(text("DROP TABLE IF EXISTS data_kesehatan_long"))
        print("data_kesehatan_long: struktur lama dibuang, dibuat ulang.")
        conn.execute(text(skema.split(";")[0]))
    elif ULANG:
        conn.execute(text("DELETE FROM data_kesehatan_long"))
with engine.connect() as conn:
    n = conn.execute(text("SELECT COUNT(*) FROM data_kesehatan_long")).scalar()
if n == 0:
    d = pd.read_csv(CSV / "data_kesehatan_jatim_long.csv", keep_default_na=False, na_values=[""])
    d.to_sql("data_kesehatan_long", engine, if_exists="append", index=False, chunksize=1000)
    print(f"data_kesehatan_long: {len(d)} baris dimuat.")
else:
    print(f"data_kesehatan_long: sudah berisi {n} baris, dilewati.")

# 3. klaster (dibuat ulang)
k = pd.read_csv(ROOT / "database" / "data" / "hasil_klastering_baru.csv")
out = k[["kabupaten_kota", "klaster"]].copy()
out["label"] = out["klaster"].map(LABEL)
for panjang, pendek in KOLOM.items():
    out[pendek] = k[panjang]
out["tahun_data"] = 2025
with engine.begin() as conn:
    conn.execute(text("DELETE FROM kesfas_klaster"))
out.to_sql("kesfas_klaster", engine, if_exists="append", index=False)
print(f"kesfas_klaster: {len(out)} baris dimuat.")

# 3b. tabel tambahan kesfas_ (dibuat ulang; urutan hapus: tabel anak dulu)
TAMBAHAN = ["kesfas_rs_kepemilikan", "kesfas_sumber_dokumen", "kesfas_bukti_file", "kesfas_validasi"]
with engine.begin() as conn:
    for t in ("kesfas_bukti_file", "kesfas_sumber_dokumen", "kesfas_rs_kepemilikan", "kesfas_validasi"):
        conn.execute(text(f"DELETE FROM {t}"))
for t in TAMBAHAN:
    x = pd.read_csv(CSV / f"{t}.csv", keep_default_na=False, na_values=[""])
    x.to_sql(t, engine, if_exists="append", index=False, chunksize=500)
    print(f"{t}: {len(x)} baris dimuat.")

# 4. topik tim (Lansia, Ekonomi, Infrastruktur)
from database import muat_data_tim  # noqa: E402

muat_data_tim.muat(engine)
