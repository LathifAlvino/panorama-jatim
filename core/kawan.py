"""
Pendukung halaman topik buatan teman (kemiskinan, kesenjangan digital).
Dashboard mereka tampil apa adanya dengan gaya sendiri, jadi satu-satunya tambahan dari Panorama
adalah tombol Beranda yang melayang di pojok kiri bawah agar bisa kembali ke halaman awal.
"""
import streamlit as st

from core.nav import halaman

_CSS = """
<style>
.st-key-kembali-kawan { position: fixed !important; right: 18px; bottom: 18px; z-index: 100000; width: auto !important; }
.st-key-kembali-kawan [data-testid="stElementContainer"]:has(style) { display: none; }
.st-key-kembali-kawan a { display: inline-flex; align-items: center; gap: 6px; padding: 9px 18px 9px 12px; border-radius: 999px;
  background: rgba(255,255,255,.94); color: #14213D !important; font-weight: 600; font-size: 14px; text-decoration: none !important;
  border: 1px solid rgba(20,33,61,.14); box-shadow: 0 12px 24px -12px rgba(20,33,61,.55);
  transition: transform .3s cubic-bezier(.2,.9,.25,1.3), box-shadow .3s ease, background .3s ease; }
.st-key-kembali-kawan a:hover { transform: translateX(3px) translateY(-2px); background: #fff; box-shadow: 0 16px 28px -12px rgba(20,33,61,.65); }
.st-key-kembali-kawan a:active { transform: scale(.94); }
.st-key-kembali-kawan p { font-size: 14px; margin: 0; }
@media (max-width: 640px) { .st-key-kembali-kawan { right: 10px; bottom: 10px; } }
</style>
"""

# Warna widget bawaan Streamlit (radio, slider) mengikuti tema Panorama (teal), padahal tiap teman punya warna utama sendiri
# di .streamlit/config.toml-nya. Config itu berlaku global, jadi warnanya disamakan lewat CSS di halaman topik masing-masing.
_WARNA = """
<style>
[data-testid="stRadioOption"][data-selected="true"] > div > div:first-child { background-color: __U__ !important; border-color: __U__ !important; }
[data-testid="stSlider"] [role="slider"] { background-color: __U__ !important; }
[data-baseweb="tag"] { background-color: __U__ !important; }
[data-testid="stSlider"] [data-testid="stSliderThumbValue"] { color: __U__ !important; }
</style>
"""


def kembali_beranda(utama: str = "#0F9D8A"):
    """utama = warna primaryColor dari config.toml buatan teman, supaya radio dan slider sama seperti aslinya."""
    st.markdown(_WARNA.replace("__U__", utama), unsafe_allow_html=True)
    with st.container(key="kembali-kawan"):
        st.markdown(_CSS, unsafe_allow_html=True)
        st.page_link(halaman("beranda"), label="Beranda", icon=":material/arrow_back:")
