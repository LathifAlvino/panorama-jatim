"""
Peta Jawa Timur di halaman awal: gambaran SINGKAT satu indikator unggulan per topik, supaya pengunjung tertarik
membuka dashboard topiknya. Sengaja tanpa Plotly: peta digambar sebagai SVG biasa dan sorotan (hover) memakai CSS,
jadi ringan dan tidak butuh jaringan.

Tiap topik punya satu "indikator unggulan" (lihat IND di bawah) yang semuanya dibaca dari database.
Mau mengganti indikator unggulan suatu topik: ubah fungsi pemuatnya di IND. Mau menambah topik: tambah satu entri.

Catatan data peta (sama seperti core/peta.py):
  - Berkas batas tidak memuat Kota Blitar, jadi wilayah itu digambar sebagai titik di koordinatnya.
  - Pulau-pulau jauh di Laut Jawa (Bawean, Kepulauan Kangean, Masalembu) tidak digambar supaya daratan utama dan Madura
    tampil besar.
"""
import json
import math
from pathlib import Path

import pandas as pd
import streamlit as st

from core.db import query
from core.ui import ROOT

GEO = ROOT / "assets" / "geo_jatim_kabkota.geojson"
TITIK = {"Kota Blitar": (112.1609, -8.0954)}
LEBAR = 900                                   # lebar kanvas SVG (satuan bebas; yang dipakai hanya rasionya)
WARNA_RENDAH = "#2A3585"                      # ujung bawah skala warna; ujung atas = warna kartu topik
LONJAK = [0.10, 0.30, 0.52, 0.76, 1.0]        # posisi 5 kelas pada skala warna


# ------------------------------------------------------------------ pemuat indikator unggulan
def _terbaru(sql: str):
    d = query(sql)
    thn = int(d["tahun"].max())
    return thn, d[d["tahun"] == thn][["wilayah", "nilai"]].copy()


def _kesehatan():
    return _terbaru("SELECT kabupaten_kota AS wilayah, tahun, nilai FROM data_kesehatan_long "
                    "WHERE indikator = 'Persentase Penduduk dengan Keluhan Kesehatan'")


def _lansia():
    return _terbaru("SELECT kabupaten_kota AS wilayah, tahun, nilai FROM lansia_data_long "
                    "WHERE indikator = 'Lansia dengan keluhan kesehatan' AND jenis_kelamin = 'Total'")


def _kependudukan():
    d = query("SELECT kabupaten_kota AS wilayah, tahun, nilai FROM pdd_penduduk WHERE indikator = 'Jumlah penduduk'")
    thn = int(d["tahun"].max())
    return thn, d[d["tahun"] == thn][["wilayah", "nilai"]]


def _ekonomi():
    thn, d = _terbaru("SELECT kabupaten_kota AS wilayah, tahun, nilai FROM eko_data_long WHERE indikator = 'PDRB per kapita'")
    d["nilai"] = pd.to_numeric(d["nilai"]) / 1000          # ribu Rp -> juta Rp
    return thn, d


def _infrastruktur():
    return _terbaru("SELECT kabupaten_kota AS wilayah, tahun, jumlah_jalan AS nilai FROM jalan_panjang "
                    "WHERE jumlah_jalan IS NOT NULL")


def _kemiskinan():
    d = query("SELECT kabupaten_kota AS wilayah, tahun, nilai FROM kmd_faktor_long WHERE indikator = 'Persentase penduduk miskin'")
    thn = int(d["tahun"].max())
    return thn, d[d["tahun"] == thn][["wilayah", "nilai"]]


def _digital():
    return _terbaru("SELECT kabupaten_kota AS wilayah, tahun, klaster AS nilai FROM kmd_digital_klaster")


def _proyeksi_kemiskinan():
    """Persentase penduduk miskin hasil proyeksi (tren Drift 2017-2025) untuk tahun proyeksi terakhir. Dihitung ulang dari data tiap muat."""
    from topik.proyeksi_kemiskinan.kawan.core import data as kd
    kd.muat_db()
    thn = max(kd.PROJ)
    return thn, kd.proyeksi()[thn].rename("nilai").rename_axis("wilayah").reset_index()


# judul = nama indikator yang tampil di peta; satuan "" untuk klaster; kategori = urutan kelas (rendah -> tinggi)
IND = {
    "kesehatan-fasilitas": {"judul": "Penduduk dengan keluhan kesehatan", "satuan": "%", "dec": 1, "muat": _kesehatan},
    "kesehatan-lansia": {"judul": "Lansia dengan keluhan kesehatan", "satuan": "%", "dec": 1, "muat": _lansia},
    "kependudukan": {"judul": "Jumlah penduduk", "satuan": "ribu jiwa", "dec": 0, "muat": _kependudukan},
    "ekonomi": {"judul": "PDRB per kapita", "satuan": "juta Rp", "dec": 1, "muat": _ekonomi},
    "infrastruktur": {"judul": "Panjang jalan", "satuan": "km", "dec": 0, "muat": _infrastruktur},
    "faktor-kemiskinan": {"judul": "Penduduk miskin", "satuan": "%", "dec": 1, "muat": _kemiskinan},
    "proyeksi-kemiskinan": {"judul": "Proyeksi penduduk miskin", "satuan": "%", "dec": 1, "muat": _proyeksi_kemiskinan},
    "kesenjangan-digital": {"judul": "Klaster kesiapan digital", "satuan": "", "dec": 0, "muat": _digital,
                            "kategori": ["Rendah", "Sedang", "Tinggi"]},
}


# ------------------------------------------------------------------ bentuk peta
def _lompat(x: float, y: float) -> bool:
    """True bila titik (bujur, lintang) berada di pulau jauh yang tidak digambar."""
    return x > 114.95 or y > -6.72 or y < -8.9 or x < 110.8


@st.cache_data(show_spinner=False)
def _geometri():
    """(daftar [(nama, path_d)], titik {nama: (x, y)}, tinggi_kanvas). Proyeksi: bujur dikali cos(lintang tengah)."""
    fitur = json.loads(GEO.read_text(encoding="utf-8"))["features"]
    cincin = []                                   # (nama, [(lon, lat), ...])
    for f in fitur:
        g = f["geometry"]
        polis = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        for poli in polis:
            for r in poli:
                cx = sum(p[0] for p in r) / len(r)
                cy = sum(p[1] for p in r) / len(r)
                if not _lompat(cx, cy):
                    cincin.append((f["properties"]["nama"], r))
    xs = [p[0] for _, r in cincin for p in r] + [v[0] for v in TITIK.values()]
    ys = [p[1] for _, r in cincin for p in r] + [v[1] for v in TITIK.values()]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    k = math.cos(math.radians((y0 + y1) / 2))
    skala = (LEBAR - 20) / ((x1 - x0) * k)
    tinggi = (y1 - y0) * skala + 20

    def proj(lon, lat):
        return 10 + (lon - x0) * k * skala, 10 + (y1 - lat) * skala

    per_nama = {}
    for nama, r in cincin:
        pts = [proj(*p[:2]) for p in r]
        d = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in pts) + "Z"
        per_nama.setdefault(nama, []).append(d)
    bentuk = [(n, "".join(ds)) for n, ds in per_nama.items()]
    titik = {n: tuple(round(v, 1) for v in proj(*lonlat)) for n, lonlat in TITIK.items()}
    return bentuk, titik, round(tinggi)



def daftar_wilayah() -> list:
    """Urutan tetap: bentuk dari berkas batas, lalu titik. Dipakai untuk indeks kelas CSS."""
    bentuk, titik, _ = _geometri()
    return [n for n, _ in bentuk] + list(titik)


# ------------------------------------------------------------------ ringkasan per topik
def _angka(v: float, dec: int) -> str:
    s = f"{v:,.{dec}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def _singkat(nama: str) -> str:
    return nama.replace("Kabupaten ", "Kab. ")


def _campur(a: str, b: str, t: float) -> str:
    ra, rb = [tuple(int(h[i:i + 2], 16) for i in (1, 3, 5)) for h in (a, b)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(ra, rb))


@st.cache_data(ttl=300, show_spinner=False)
def ringkasan(id_: str) -> dict:
    """
    Hasil: tahun, judul, satuan, kategori(bool), nilai/teks/kelas/peringkat per wilayah, tertinggi/terendah, selisih, sebaran.
    Wilayah yang tidak punya nilai pada indikator tersebut diberi kelas -1 (digambar abu-abu).
    """
    spek = IND[id_]
    thn, df = spek["muat"]()
    ada = set(daftar_wilayah())
    df = df[df["wilayah"].isin(ada)].drop_duplicates("wilayah").reset_index(drop=True)
    out = {"tahun": thn, "judul": spek["judul"], "satuan": spek["satuan"], "kategori": "kategori" in spek, "n": len(df),
           "nilai": {}, "teks": {}, "kelas": {}, "peringkat": {}}
    if out["kategori"]:
        urut = spek["kategori"]
        for w, v in zip(df["wilayah"], df["nilai"]):
            out["teks"][w] = f"Klaster {v}"
            out["kelas"][w] = urut.index(v) if v in urut else -1
        sebaran = {k: sorted(_singkat(w) for w, v in zip(df["wilayah"], df["nilai"]) if v == k) for k in urut}
        out.update(urut=urut, sebaran=sebaran, nilai={w: v for w, v in zip(df["wilayah"], df["nilai"])})
        return out
    df["nilai"] = pd.to_numeric(df["nilai"], errors="coerce")
    df = df.dropna(subset=["nilai"]).sort_values("nilai", ascending=False).reset_index(drop=True)
    n = len(df)
    for i, (w, v) in enumerate(zip(df["wilayah"], df["nilai"])):
        out["nilai"][w] = float(v)
        out["teks"][w] = (f"{_angka(v, spek['dec'])} {spek['satuan']}").strip()
        out["peringkat"][w] = i + 1
        out["kelas"][w] = 4 - min(int(i / n * 5), 4)          # peringkat teratas -> kelas tertinggi (4)
    tinggi, rendah = df.iloc[0], df.iloc[-1]
    out.update(
        tertinggi=(_singkat(tinggi["wilayah"]), out["teks"][tinggi["wilayah"]]),
        terendah=(_singkat(rendah["wilayah"]), out["teks"][rendah["wilayah"]]),
        rata=(f"{_angka(df['nilai'].mean(), spek['dec'])} {spek['satuan']}").strip(),
        minimum=out["teks"][rendah["wilayah"]], maksimum=out["teks"][tinggi["wilayah"]],
    )
    if spek["satuan"] == "%":
        out["selisih"] = f"{_angka(tinggi['nilai'] - rendah['nilai'], 1)} poin persentase"
    elif rendah["nilai"] > 0:
        out["selisih"] = f"{_angka(tinggi['nilai'] / rendah['nilai'], 1)}× lipat"
    return out


# ------------------------------------------------------------------ gambar peta
def peta_html(id_: str, warna_tinggi: str) -> tuple:
    """(css, html): panel peta (SVG + legenda + kotak info sorotan) dan aturan sorotan per wilayah. Warna kelas lewat variabel CSS --k0..--k4.
    CSS harus dikirim sebagai elemen terpisah: elemen markdown yang memuat <style> disembunyikan oleh tema."""
    r = ringkasan(id_)
    bentuk, titik, tinggi = _geometri()
    nama = daftar_wilayah()
    skala = [_campur(WARNA_RENDAH, warna_tinggi, t) for t in LONJAK]
    if r["kategori"]:
        skala = [skala[0], skala[2], skala[4]] + skala[3:]       # 3 kelas: rendah, sedang, tinggi
    var = ";".join(f"--k{i}:{c}" for i, c in enumerate(skala))

    jalur, kotak, css = [], [], [".peta-wrap:has(.kab:hover) .pi-awal{display:none}"]
    for i, w in enumerate(nama):
        kls = r["kelas"].get(w, -1)
        cls = f"kab kab-{i} k{kls if kls >= 0 else 'x'}"
        label = _singkat(w)
        if w in r["teks"]:
            isi = f'<b>{r["teks"][w]}</b>'
            if r["peringkat"].get(w):
                isi += f'<span>peringkat {r["peringkat"][w]} dari {r["n"]}</span>'
        else:
            isi = "<span>belum ada data</span>"
        kotak.append(f'<div class="pinfo pi-{i}"><i>{label}</i>{isi}</div>')
        css.append(f".peta-wrap:has(.kab-{i}:hover) .pi-{i}{{display:flex}}")
        if w in titik:
            x, y = titik[w]
            jalur.append(f'<circle class="{cls}" cx="{x}" cy="{y}" r="6"/>')
        else:
            d = next(d for n, d in bentuk if n == w)
            jalur.append(f'<path class="{cls}" d="{d}"/>')

    if r["kategori"]:
        legenda = "".join(f'<span class="lg-i"><i style="background:var(--k{i})"></i>{u}</span>' for i, u in enumerate(r["urut"]))
        rentang = ""
    else:
        legenda = "".join(f'<i class="lg-k" style="background:var(--k{i})"></i>' for i in range(5))
        rentang = f'<span class="lg-t">{r["minimum"]}</span><span class="lg-t lg-r">{r["maksimum"]}</span>'

    return (f'<style>{"".join(css)}</style>', (
        f'<div class="peta-wrap" style="{var}">'
        f'<div class="peta-judul"><b>{r["judul"]}</b><span>{("%s · " % r["satuan"]) if r["satuan"] else ""}{r["tahun"]}</span></div>'
        f'<svg class="peta-svg" viewBox="0 0 {LEBAR} {tinggi}" role="img" aria-label="Peta kabupaten/kota Jawa Timur: {r["judul"]}">'
        f'{"".join(jalur)}</svg>'
        f'<div class="peta-kaki"><div class="peta-info"><div class="pinfo pi-awal"><i>Arahkan kursor ke wilayah</i>'
        f'<span>untuk melihat nilainya</span></div>{"".join(kotak)}</div>'
        f'<div class="peta-legenda"><div class="lg-baris">{legenda}</div><div class="lg-rentang">{rentang}</div></div></div>'
        f'<div class="peta-catatan">Kota Blitar ditandai titik. Pulau Bawean dan Kepulauan Kangean tidak digambar.</div>'
        f'</div>'
    ))
