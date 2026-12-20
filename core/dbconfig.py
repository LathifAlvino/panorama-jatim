"""Menyusun alamat koneksi database dari file .env (tanpa Streamlit, supaya skrip di database/ bisa memakainya)."""
import os
from urllib.parse import quote_plus

from dotenv import load_dotenv

load_dotenv()


def url_database() -> str:
    url = os.getenv("DATABASE_URL")  # opsional: menimpa pengaturan di bawah
    if url:
        return url
    user = os.getenv("DB_USER", "root")
    pw = quote_plus(os.getenv("DB_PASSWORD", ""))
    host = os.getenv("DB_HOST", "127.0.0.1")
    port = os.getenv("DB_PORT", "3306")
    name = os.getenv("DB_NAME", "database_panorama")
    return f"mysql+pymysql://{user}:{pw}@{host}:{port}/{name}?charset=utf8mb4"


def pastikan_database() -> str:
    """Buat database (kosong) bila belum ada, lalu kembalikan namanya.
    Mencegah error 1049 \"Unknown database\" saat database belum pernah dibuat di MySQL."""
    import re

    from sqlalchemy import create_engine, text
    from sqlalchemy.engine import URL, make_url

    u = make_url(url_database())
    nama = u.database
    if not nama or not re.fullmatch(r"[A-Za-z0-9_]+", nama):
        raise ValueError(f"Nama database tidak valid: {nama!r} (hanya huruf, angka, garis bawah).")
    tanpa_db = URL.create(u.drivername, u.username, u.password, u.host, u.port, None, dict(u.query))
    eng = create_engine(tanpa_db)
    try:
        with eng.begin() as conn:
            conn.execute(text(f"CREATE DATABASE IF NOT EXISTS `{nama}` DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_general_ci"))
    finally:
        eng.dispose()
    return nama
