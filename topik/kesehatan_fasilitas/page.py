"""Dashboard Kesehatan - Fasilitas. Tampilan dan fitur dari core/engine.py; di sini hanya definisi data dan catatan topik."""
from core.config import KARTU_BY_ID
from core.engine import Spek, halaman
from topik.kesehatan_fasilitas import data as d

CATATAN_SAMPEL = ("Nilai berasal dari survei sampel (Susenas), jadi selisih kecil antartahun atau antarwilayah "
                  "belum tentu perubahan yang sebenarnya.")
CATATAN_RS = ("Rumah sakit khusus mencakup rumah sakit bersalin (BPS: rumah sakit bersalin tidak ada lagi sejak 2024). "
              "Tanda “-” di sumber dibaca 0 karena berarti tidak ada rumah sakit jenis itu. Data baru ada sejak 2019, "
              "dan 2025 bersumber dari Satu Data Jatim (Dinas Kesehatan), bukan tabel BPS.")
CATATAN_PUSKESMAS = ("Puskesmas 2023–2025 bersumber dari data Puskesmas teregistrasi Kemenkes (SK Menkes); "
                     "sebelum 2023 dari tabel BPS/Dinas Kesehatan.")
CATATAN_POSYANDU = "Jumlah Posyandu turun 969 pada 2024 (46.165 dibanding 47.134 pada 2023); penyebabnya belum dipastikan."
CATATAN_JUMLAH = ("Jumlah fasilitas belum dibagi jumlah penduduk, jadi wilayah yang lebih besar "
                  "cenderung memiliki angka lebih tinggi.")
CATATAN_KLASTER_FAS = ("Pembagian per klaster di atas memakai klaster kondisi penduduk (survei), bukan klaster "
                       "fasilitas, jadi tidak menunjukkan hubungan fasilitas dengan keluhan.")
CATATAN_ANGKA_KECIL = "Persentase perubahan dari angka kecil (misalnya 1 menjadi 3 unit) terlihat besar."


def _catatan_tren(ind, sat):
    if ind in d.KOLOM_INDIKATOR_SURVEI:
        return CATATAN_SAMPEL
    if "Rumah Sakit" in ind:
        return CATATAN_RS
    if "Puskesmas" in ind:
        return CATATAN_PUSKESMAS
    if "Posyandu" in ind:
        return CATATAN_POSYANDU
    return None


def _catatan_insight(ind, sat):
    if ind in d.KOLOM_INDIKATOR_SURVEI:
        return CATATAN_SAMPEL
    if sat == "unit":
        return " ".join([CATATAN_JUMLAH, CATATAN_KLASTER_FAS] + ([CATATAN_ANGKA_KECIL] if "Rumah Sakit" in ind else []))
    return None


SPEK = Spek(
    kartu=KARTU_BY_ID["kesehatan-fasilitas"],
    kunci="kf",
    muat=lambda: (d.muat_data(), d.muat_klaster(), None),
    urut_label=d.URUT_KLASTER,
    warna_label=d.WARNA_KLASTER,
    fitur=d.KOLOM_KONDISI,
    tahun_klaster="2025",
    gaya_klaster=True,
    hover_semua=True,
    sumber_kartu=d.sumber_kartu,
    daftar_indikator=d.daftar_indikator,
    kategori={
        "Rumah sakit": ["Jumlah Rumah Sakit Umum", "Jumlah Rumah Sakit Khusus"],
        "Puskesmas & posyandu": ["Jumlah Puskesmas", "Jumlah Posyandu"],
        "Kondisi penduduk": ["Persentase Penduduk dengan Keluhan Kesehatan",
                             "Persentase Keluhan yang Mengganggu Aktivitas", "Rata-rata Lama Rawat Inap"],
    },
    catatan_tren=_catatan_tren,
    catatan_insight=_catatan_insight,
    ket_tanpa_data="sumber BPS menulis “-”",
    judul_sebaran="Sebaran klaster",
    ket_sebaran="kondisi penduduk 2025",
    catatan_metode=(
        "- Data: 3.344 baris, 38 kabupaten/kota, 7 indikator (BPS Provinsi Jawa Timur, Dinas Kesehatan, Kemenkes). "
        "Puskesmas dan posyandu 2001–2025, rumah sakit umum dan khusus 2019–2025, tiga indikator survei (Susenas) 2018–2025.\n"
        "- Sumber khusus: Puskesmas 2023–2025 dari data Puskesmas teregistrasi Kemenkes (SK Menkes), bukan tabel BPS. "
        "Dua wilayah pada 2025 (Kab. Mojokerto dan Kab. Jombang) terbaca dari sisa halaman karena watermark, "
        "dan total provinsinya cocok dengan sumber lain. Rumah sakit 2023–2025 dari Open Data/Satu Data Jatim.\n"
        "- Nilai kosong hanya 2 sel (Puskesmas dan Posyandu 2001, tanda \"-\" di sumber), ditampilkan sebagai tidak ada data, "
        "bukan 0. Khusus rumah sakit, \"-\" dibaca 0.\n"
        "- Sengaja tidak ditampilkan: tenaga medis dan paramedis Puskesmas (definisi masih sementara, sumber campuran, "
        "2017–2018 nyaris kosong), persentase mengobati sendiri (judul tabel berbeda antarpublikasi dan definisinya belum "
        "dikonfirmasi), survei 2015–2017 (tidak tumpang tindih dengan 2018 untuk sebagian indikator, jadi periode survei "
        "diseragamkan 2018–2025), serta rumah sakit pemerintah dan swasta (tabel per kab/kota 2017–2024 tidak tersedia).\n"
        "- Klaster: K-Means 3 kelompok dari tiga indikator survei 2025 (keluhan kesehatan, keluhan mengganggu aktivitas, "
        "lama rawat inap) yang distandardisasi. Silhouette 0,316; k = 3 tertinggi dibanding k = 2, 4, 5, dan 6. Artinya "
        "kelompok terbentuk tetapi batasnya tidak tegas. Klaster Rawat Inap Lama dibedakan oleh lama rawat inap, bukan "
        "keluhan. Karena dari satu tahun survei sampel, wilayah dekat batas (mis. Kab. Tuban) bisa berpindah klaster "
        "jika datanya berubah.\n"
        "- Klaster ini menggambarkan kondisi penduduk, bukan ketersediaan fasilitas. Cara menghitung ulang: "
        "database/hitung_klaster_kesfas.py.\n"
        "- Pengolahan: SQL (MySQL), standardisasi z-score, K-Means."),
)


def render():
    halaman(SPEK)
