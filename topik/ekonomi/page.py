"""Dashboard Ekonomi. Tampilan dan fitur dari core/engine.py; di sini hanya definisi data dan catatan topik."""
from core.config import KARTU_BY_ID
from core.engine import Spek, halaman
from topik.ekonomi import data as d

K = KARTU_BY_ID["ekonomi"]

EKONOMI = Spek(
    kartu=K, kunci="ek", muat=d.muat_ekonomi, urut_label=d.EKO_URUT, warna_label=d.EKO_WARNA, fitur=d.EKO_FITUR,
    tahun_klaster="2025", daftar_indikator=d.daftar_eko, ket_tanpa_data="tidak ada nilai di sumber",
    judul_sebaran="Sebaran klaster", ket_sebaran="PDRB per kapita vs kemiskinan · 2025",
    tampil_tile_klaster=False, tampil_rata_klaster=False, tampil_sebaran=False,
    tren_garis=True,
    catatan_tren=lambda ind, sat: ("PDRB per kapita ditampilkan dalam Rupiah (Rp)." if ind == "PDRB per kapita" else None),
    catatan_insight=lambda ind, sat: ("Sebagian nilai TPT punya galat relatif (RSE) 25–50% atau di atas 50% di sumber, "
                                      "jadi tafsirkan dengan hati-hati." if "TPT" in ind else None),
    catatan_metode=(
        "- Data: PDRB per kapita, persentase penduduk miskin, tingkat pengangguran terbuka (TPT), dan tingkat partisipasi "
        "angkatan kerja (TPAK), 38 kabupaten/kota dan Jawa Timur, tahun 2021–2025.\n"
        "- Klaster ekonomi dari dashboard tim dibentuk dari data 2025: Kinerja Ekonomi Tinggi, Sedang, dan Perlu "
        "Perhatian Ekonomi.\n"
        "- Beberapa nilai TPT diberi catatan galat relatif (RSE): \"RSE 25–50%\" atau \"NA (RSE > 50%)\" di sumber.\n"
        "- PDRB per kapita disimpan di database dalam ribu Rupiah, dan ditampilkan dalam Rupiah (nilai dikalikan 1.000)."),
)


def render():
    halaman(EKONOMI)
