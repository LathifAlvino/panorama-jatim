"""
Koneksi database bersama (MySQL).
Pengaturan dibaca dari file .env (lihat .env.example). Jangan commit .env ke GitHub.
Semua topik memakai fungsi query() di sini, jadi koneksinya satu dan seragam.
"""
import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

from core.dbconfig import url_database


@st.cache_resource
def get_engine():
    return create_engine(url_database(), pool_pre_ping=True, connect_args={"connect_timeout": 3})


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
