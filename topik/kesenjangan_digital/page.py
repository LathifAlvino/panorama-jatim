"""
Topik kesenjangan digital: dashboard buatan teman, ditampilkan apa adanya.
Kodenya ada di folder kawan/. Tombol Beranda melayang di pojok kiri bawah untuk kembali ke halaman awal.
"""
from core.kawan import kembali_beranda
from topik.kesenjangan_digital.kawan.app_kawan import jalankan


def render():
    kembali_beranda("#27446f")
    jalankan()
