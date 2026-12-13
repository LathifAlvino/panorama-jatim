"""Dashboard Infrastruktur. Tampilan dan fitur dari core/engine.py; di sini hanya definisi data dan catatan topik."""
from core.config import KARTU_BY_ID
from core.engine import Spek, halaman
from topik.infrastruktur import data as d
from topik.infrastruktur.proyeksi import render_proyeksi

K = KARTU_BY_ID["infrastruktur"]

INFRASTRUKTUR = Spek(
    kartu=K, kunci="in", muat=d.muat_jalan, urut_label=d.JALAN_URUT, warna_label=d.JALAN_WARNA, fitur=d.JALAN_FITUR,
    tahun_klaster="2025", daftar_indikator=d.daftar_jalan,
    tren_garis=True, proyeksi=render_proyeksi,
    tampil_tile_klaster=False, tampil_rata_klaster=False, tampil_sebaran=False,
    ket_tanpa_data="tidak punya ruas jalan provinsi",
    judul_sebaran="Sebaran klaster", ket_sebaran="jalan provinsi vs jalan kabupaten/kota · 2025",
    catatan_whatif="Klaster Infrastruktur dibuat oleh Panorama (bukan dari dashboard tim).",
    catatan_tren=lambda ind, sat: ("Garis putus-putus ungu = prakiraan 2026–2028 (2026–2027 dari dashboard tim, 2028 dihitung dengan metode yang sama), bukan hasil pengukuran."
                                   if ind == "Jalan provinsi" else None),
    catatan_metode=(
        "- Data: panjang jalan menurut kewenangan (negara, provinsi, kabupaten/kota; km) tahun 2016–2025, "
        "serta prakiraan jalan provinsi 2026–2028 (2026–2027 dari dashboard tim, 2028 dihitung dengan metode yang sama) "
        "(Machine Learning, regresi linear).\n"
        "- Ketersediaan tahun berbeda menurut indikator: jalan provinsi 2016–2025; jalan negara 2018–2023 dan 2025; jalan "
        "kabupaten/kota dan jumlah jalan 2021–2023 dan 2025. Tahun 2024 tidak ada untuk tiga indikator terakhir di sumber.\n"
        "- Hanya 34 dari 38 wilayah yang punya ruas jalan provinsi; sisanya kosong, bukan 0.\n"
        "- **Klaster Infrastruktur dibuat oleh Panorama**, karena dashboard tim tidak memuat klaster: K-Means (k = 3) pada "
        "panjang jalan negara, provinsi, dan kabupaten/kota 2025 yang distandardisasi, diberi label menurut rata-rata jumlah "
        "jalan. Klaster ini menggambarkan besar jaringan jalan, bukan kualitasnya, dan perlu dikonfirmasi pemilik topik.\n"
        "- Angka tertentu adalah angka revisi dan jalan provinsi 2024 memakai data Dinas PU Bina Marga (lihat kolom catatan "
        "pada tabel jalan_panjang)."),
)


def render():
    halaman(INFRASTRUKTUR)
