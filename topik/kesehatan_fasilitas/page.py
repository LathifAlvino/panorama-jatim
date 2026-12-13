"""Dashboard Kesehatan - Fasilitas. Tampilan dan fitur dari core/engine.py; di sini hanya definisi data dan catatan topik."""
import streamlit as st

from core.config import KARTU_BY_ID
from core.engine import Spek, angka_sampul, cek_db, isi, menu_topik, siapkan
from core.format import angka
from core.topik_ui import nav_topik, sampul_topik, tema_topik
from topik.kesehatan_fasilitas import analisis as a
from topik.kesehatan_fasilitas import data as d
from topik.kesehatan_fasilitas import tambahan as t

CATATAN_SURVEI = ("Deret survei 2015–2025 dirangkai dari beberapa publikasi BPS. Untuk tiga indikator (gangguan aktivitas, "
                  "mengobati sendiri, lama rawat inap), 2015–2017 tidak tumpang tindih dengan 2018, jadi definisinya "
                  "belum bisa dicocokkan sel demi sel; baca perubahan antartahun dengan hati-hati.")
CATATAN_RS = ("Rumah sakit khusus mencakup rumah sakit bersalin (BPS tidak memisahkannya lagi sejak 2024). "
              "Tanda “-” di sumber dibaca 0 karena berarti tidak ada rumah sakit jenis itu. Data baru ada sejak 2019.")
CATATAN_TENAGA = ("Tenaga medis = dokter umum + spesialis (tanpa dokter gigi), paramedis = perawat + bidan; "
                  "definisinya masih sementara. 2017–2018 hampir kosong, dan paramedis 2023 hanya tersedia di 7 wilayah.")
CATATAN_POSYANDU = "Jumlah Posyandu turun 969 pada 2024 (46.165 dibanding 47.134 pada 2023); penyebabnya belum dipastikan."
CATATAN_JUMLAH = ("Jumlah fasilitas/tenaga belum dibagi jumlah penduduk, jadi wilayah yang lebih besar "
                  "cenderung memiliki angka lebih tinggi.")
CATATAN_JUMLAH_ADA_RASIO = ("Ini jumlah mentah, jadi wilayah yang lebih besar cenderung tampak lebih tinggi. "
                            "Untuk perbandingan antarwilayah, pilih kategori Rasio per 100 ribu penduduk (2018–2025).")
CATATAN_RASIO = ("Rasio = jumlah fasilitas ÷ penduduk (ribu jiwa, tabel pdd_penduduk) × 100, hanya untuk tahun yang punya kedua data (2018–2025). "
                 "Posyandu dan tenaga puskesmas dibagi penduduk total, bukan sasarannya (mis. balita), sehingga hanya gambaran kasar.")


def _catatan_tren(ind, sat):
    if sat == a.SATUAN_RASIO:
        return CATATAN_RASIO
    if ind in d.KOLOM_INDIKATOR_SURVEI:
        return CATATAN_SURVEI
    if "Rumah Sakit" in ind:
        return CATATAN_RS
    if "Tenaga" in ind:
        return CATATAN_TENAGA
    if "Posyandu" in ind:
        return CATATAN_POSYANDU
    return None


def _spek_survei():
    """Tampilan lama (klaster dari 4 indikator survei). Dipakai hanya bila tabel pdd_penduduk belum terisi."""
    S = Spek(
    kartu=KARTU_BY_ID["kesehatan-fasilitas"],
    kunci="kf",
    muat=lambda: (d.muat_data(), d.muat_klaster(), None),
    urut_label=d.URUT_KLASTER,
    warna_label=d.WARNA_KLASTER,
    fitur=d.KOLOM_KONDISI,
    tahun_klaster="2025",
    daftar_indikator=d.daftar_indikator,
    kategori={
        "Rumah sakit": ["Jumlah Rumah Sakit Umum", "Jumlah Rumah Sakit Khusus"],
        "Puskesmas & posyandu": ["Jumlah Puskesmas", "Jumlah Posyandu"],
        "Tenaga kesehatan": ["Jumlah Tenaga Medis di Puskesmas", "Jumlah Tenaga Paramedis di Puskesmas"],
        "Kondisi penduduk": ["Persentase Penduduk dengan Keluhan Kesehatan",
                             "Persentase Keluhan yang Mengganggu Aktivitas",
                             "Persentase Penduduk yang Mengobati Sendiri", "Rata-rata Lama Rawat Inap"],
    },
    catatan_tren=_catatan_tren,
    catatan_insight=lambda ind, sat: CATATAN_JUMLAH if sat in ("unit", "orang") else None,
    ket_tanpa_data="sumber BPS menulis “-”",
    judul_sebaran="Sebaran klaster",
    ket_sebaran="kondisi penduduk 2025",
    catatan_metode=(
        "- Data: 5.825 baris, 38 kabupaten/kota, 10 indikator, tahun 2001–2025 (BPS Provinsi Jawa Timur, "
        "Dinas Kesehatan, dan Kemenkes; master v8, 9 Des 2026).\n"
        "- Periode tiap indikator berbeda: Puskesmas, posyandu, dan tenaga kesehatan 2001–2025; rumah sakit umum "
        "dan khusus 2019–2025; empat indikator kondisi penduduk (survei) 2015–2025.\n"
        "- Nilai kosong berasal dari tanda \"-\" di sumber (terutama tenaga kesehatan 2001–2002 dan 2012–2016); "
        "ditampilkan sebagai tidak ada data, bukan 0. Khusus rumah sakit, \"-\" dibaca 0.\n"
        "- Rumah sakit pemerintah dan swasta tidak ditampilkan karena tabel per kab/kota 2017–2024 tidak tersedia; "
        "datanya disimpan terpisah di tabel kesfas_rs_kepemilikan.\n"
        "- Klaster dihitung dari data 2025 (silhouette 0,261): kelompok terbentuk, tetapi batas "
        "antarklaster tidak tegas.\n"
        "- Pengolahan: SQL (MySQL), deteksi outlier IQR, standardisasi (StandardScaler), K-Means."),
)
    S.muat = lambda: (d.muat_data(), d.muat_klaster(), None)
    return S

KATEGORI_BASE = {
    "Rumah sakit": ["Jumlah Rumah Sakit Umum", "Jumlah Rumah Sakit Khusus"],
    "Puskesmas & posyandu": ["Jumlah Puskesmas", "Jumlah Posyandu"],
    "Tenaga kesehatan": ["Jumlah Tenaga Medis di Puskesmas", "Jumlah Tenaga Paramedis di Puskesmas"],
    "Kondisi penduduk": ["Persentase Penduduk dengan Keluhan Kesehatan", "Persentase Keluhan yang Mengganggu Aktivitas",
                         "Persentase Penduduk yang Mengobati Sendiri", "Rata-rata Lama Rawat Inap"],
}


def _catatan_metode(P):
    m = P["model"]
    n_wil = int(P["df"]["kabupaten_kota"].nunique())
    baris_data = int((~P["df"]["id"].between(a.ID_RASIO, a.ID_RASIO + 10_000_000)).sum())
    return (
        f"- Data: {angka(baris_data, 0)} baris, {n_wil} kabupaten/kota, 10 indikator, tahun 2001–2025 (BPS Provinsi Jawa Timur, Dinas Kesehatan, dan Kemenkes; master v8, 9 Des 2026).\n"
        "- Periode tiap indikator berbeda: Puskesmas, posyandu, dan tenaga kesehatan 2001–2025; rumah sakit umum dan khusus 2019–2025; "
        "empat indikator kondisi penduduk (survei) 2015–2025.\n"
        "- Rasio per 100 ribu penduduk = jumlah ÷ penduduk × 100, memakai pdd_penduduk, untuk 2018–2025 (tahun yang punya kedua data).\n"
        "- Nilai kosong berasal dari tanda \"-\" di sumber (terutama tenaga kesehatan 2001–2002 dan 2012–2018); ditampilkan sebagai tidak ada data, bukan 0. "
        "Khusus rumah sakit, \"-\" dibaca 0.\n"
        "- Rumah sakit pemerintah dan swasta tidak ditampilkan karena tabel per kab/kota 2017–2024 tidak tersedia; datanya disimpan terpisah di tabel kesfas_rs_kepemilikan.\n"
        f"- Klaster dibentuk dari 5 rasio fasilitas {a.TAHUN_AKHIR_FASILITAS} (puskesmas, posyandu, rumah sakit umum, tenaga medis, tenaga paramedis; "
        f"K-Means, k=3, distandardisasi, random_state tetap). Silhouette {angka(m['sil_dipakai'], 3)}"
        + (": batas antarklaster tidak tegas.\n" if m["sil_dipakai"] < 0.5 else ".\n")
        + "- Klaster lama dari 4 indikator survei 2025 (silhouette 0,261) tetap disimpan sebagai pembanding dan dipertemukan dengan fasilitas di bagian Fasilitas dan kondisi penduduk.\n"
        "- Proyeksi: Holt atau drift per wilayah, dipilih lewat uji mundur 3 tahun. Pengolahan: SQL (MySQL), standardisasi (StandardScaler), K-Means, Spearman, Kruskal-Wallis, Wilcoxon, koreksi Holm."
    )


def _spek_fasilitas(P):
    kategori = {"Rasio per 100 ribu penduduk": d.NAMA_RASIO, **KATEGORI_BASE}
    return Spek(
        kartu=KARTU_BY_ID["kesehatan-fasilitas"],
        kunci="kf",
        muat=lambda: (P["df"], P["kl"], P["prak"]),
        urut_label=d.URUT_KLASTER_FAS,
        warna_label=d.WARNA_KLASTER_FAS,
        fitur=d.KOLOM_FITUR_FAS,
        tahun_klaster=str(a.TAHUN_AKHIR_FASILITAS),
        daftar_indikator=d.daftar_indikator,
        kategori=kategori,
        catatan_tren=_catatan_tren,
        catatan_insight=lambda ind, sat: CATATAN_JUMLAH_ADA_RASIO if sat in ("unit", "orang") else None,
        ket_tanpa_data="sumber BPS menulis “-”",
        judul_sebaran="Sebaran klaster fasilitas",
        ket_sebaran="puskesmas dan posyandu per 100 ribu penduduk, 2025",
        proyeksi=t.render_semua,
        catatan_metode=_catatan_metode(P),
    )


def render():
    P = d.paket()
    S = _spek_fasilitas(P) if P["mode"] == "fasilitas" else _spek_survei()
    tema_topik(S.kartu)
    menu = menu_topik(S)
    if P["mode"] == "fasilitas":
        i = menu.index(("Proyeksi", "proyeksi")) + 1
        menu[i:i] = [("Fasilitas & kondisi", "pertemuan"), ("Temuan", "temuan")]
        # Menu atas diringkas; bagiannya tetap ada di halaman, hanya tautannya yang dikurangi.
        sembunyi = {"klaster", "drilldown", "whatif"}
        menu = [m for m in menu if m[1] not in sembunyi]
    nav_topik(menu)
    cek_db()
    D = siapkan(S)
    sampul_topik(S.kartu, angka_sampul(D))
    isi(S, D)
