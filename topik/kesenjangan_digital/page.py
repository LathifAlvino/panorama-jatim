"""
Topik kesenjangan digital: dashboard buatan teman, ditampilkan apa adanya.
Kodenya ada di folder kawan/. Tombol Beranda ada di pojok kiri atas untuk kembali ke halaman awal.
"""
from core.kawan import kembali_beranda, sumber_data
from topik.kesenjangan_digital.kawan.app_kawan import jalankan


def render():
    kembali_beranda("#27446f")
    jalankan()
    sumber_data("Indeks Masyarakat Digital Indonesia (IMDI), 2023–2025")
