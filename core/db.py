"""
Koneksi database bersama (MySQL).
Pengaturan dibaca dari file .env (lihat .env.example). Jangan commit .env ke GitHub.
Semua topik memakai fungsi query() di sini, jadi koneksinya satu dan seragam.
"""
import os

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

from core.dbconfig import url_database


def _connect_args() -> dict:
    """Waktu tunggu koneksi, dan TLS bila DB_SSL_CA diisi (wajib untuk TiDB Cloud)."""
    args = {"connect_timeout": int(os.getenv("DB_CONNECT_TIMEOUT", "15"))}
    ca = os.getenv("DB_SSL_CA", "").strip()
    if ca:
        args["ssl"] = {"ca": ca}      # contoh di Streamlit Cloud: /etc/ssl/certs/ca-certificates.crt
    return args


@st.cache_resource
def get_engine():
    # pool_recycle: database cloud menutup koneksi yang menganggur, jadi koneksi diperbarui berkala
    return create_engine(url_database(), pool_pre_ping=True, pool_recycle=300, connect_args=_connect_args())


@st.cache_data(ttl=600, show_spinner=False)
def query(sql: str, params: dict | None = None) -> pd.DataFrame:
    with get_engine().connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)


def tes_koneksi() -> tuple[bool, str]:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True, "Terhubung"
    except Exception as e:  # kode error MySQL ikut ditampilkan (tidak memuat password)
        return False, str(getattr(e, "orig", e))[:200]
