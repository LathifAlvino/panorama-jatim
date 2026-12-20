"""Komponen tampilan bersama (HTML kecil) untuk dashboard: kartu angka, label, tabel, gambar."""
import base64
import html as _hh
import re
from pathlib import Path

import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
_MIME = {"svg": "image/svg+xml", "png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp"}


def html(s: str):
    st.markdown(s, unsafe_allow_html=True)


@st.cache_data(show_spinner=False)
def data_uri(path_relatif: str) -> str:
    """Ubah file gambar (di folder assets/) menjadi data URI supaya bisa ditanam di HTML."""
    p = ROOT / path_relatif
    if not p.exists():
        return ""
    mime = _MIME.get(p.suffix.lower().lstrip("."), "image/png")
    return f"data:{mime};base64," + base64.b64encode(p.read_bytes()).decode()


def campur_putih(hex_warna: str, bagian: float = 0.18) -> str:
    """Warna sedikit lebih terang (untuk gradasi kartu)."""
    h = hex_warna.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    r, g, b = (round(c + (255 - c) * bagian) for c in (r, g, b))
    return f"#{r:02X}{g:02X}{b:02X}"


def skala_kpi(nilai: str) -> tuple[float, str]:
    """(n, kelas) untuk angka kartu: n = perkiraan lebar teks dalam 'huruf' dipakai CSS untuk mengecilkan huruf agar muat.
    Teks berisi angka tidak dipatah (nowrap); nama wilayah boleh turun baris dan n mengikuti kata terpanjang."""
    plain = _hh.unescape(re.sub(r"<[^>]+>", "", nilai)).strip()
    if any(ch.isdigit() for ch in plain) or " " not in plain:
        return max(len(plain), 6) + 1, "nw"
    return max(max(len(w) for w in plain.split()), 7) + 1, ""


def kpi(label: str, nilai: str, sub: str = "", chip: tuple | None = None, putih: bool = False, jeda: float = 0):
    """Kartu angka ala referensi. chip = (teks, 'naik'|'turun') atau None."""
    c = f'<span class="chip {chip[1]}">{chip[0]}</span>' if chip else ""
    n, kls = skala_kpi(nilai)
    html(
        f'<div class="kpi{" putih" if putih else ""}" style="--d:{jeda}s">'
        f'<div class="kpi-top"><span>{label}</span><span class="kpi-btn">↗</span></div>'
        f'<div><div class="kpi-val" style="--n:{n}"><span class="v {kls}">{nilai}</span>{c}</div><div class="kpi-sub">{sub}</div></div></div>'
    )


def ctile(label: str, angka: str, sub: str, warna: str, jeda: float = 0, satuan: str = ""):
    """Kartu dengan kepala berwarna (seperti 'New orders / On way orders' di referensi)."""
    s = f"<small>{satuan}</small>" if satuan else ""
    html(
        f'<div class="ctile" style="--c:{warna};--d:{jeda}s"><div class="ctile-head">{label}</div>'
        f'<div class="ctile-body"><div class="ctile-num">{angka}{s}</div><div class="ctile-sub">{sub}</div></div></div>'
    )


def kepala_kartu(judul: str, sub: str = ""):
    html(f'<div class="card-kepala"><div class="card-title">{judul}<span class="card-sub">{sub}</span></div></div>')


def pill(teks: str, hex_warna: str) -> str:
    return f'<span class="pill" style="background:{hex_warna}2E;color:{hex_warna}">{teks}</span>'


# ikon garis sederhana (24x24) untuk kartu fitur
IKON = {
    "filter": '<path d="M3 5h18l-7 8v6l-4 2v-8z"/>',
    "layers": '<path d="M12 3l9 5-9 5-9-5z"/><path d="M3 13l9 5 9-5"/>',
    "sliders": '<path d="M4 7h10M18 7h2M4 17h2M10 17h10"/><circle cx="16" cy="7" r="2"/><circle cx="8" cy="17" r="2"/>',
    "tren": '<path d="M3 17l6-6 4 4 8-9"/><path d="M15 6h6v6"/>',
    "klaster": '<circle cx="7" cy="8" r="3"/><circle cx="17" cy="8" r="3"/><circle cx="12" cy="17" r="3"/>',
    "upload": '<path d="M12 16V4M7 9l5-5 5 5"/><path d="M4 15v3a3 3 0 0 0 3 3h10a3 3 0 0 0 3-3v-3"/>',
}


def kaki_sumber(S, D, ind, thn, jenis: str = "indikator"):
    """Baris sumber data di dasar sebuah kotak. Teksnya dibuat topik lewat Spek.sumber_kartu; topik tanpa itu tidak menampilkan apa pun."""
    if not getattr(S, "sumber_kartu", None):
        return
    t = S.sumber_kartu(D, ind, thn, jenis)
    if t:
        import html as _h
        html(f'<div class="catatan" style="margin-top:8px"><b>Sumber:</b> {_h.escape(t)}</div>')
