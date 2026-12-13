"""
Tampilan area kerja untuk topik yang dashboard-nya belum dibuat (sampul, rencana, progres, fitur).
Pemilik topik cukup mengganti isi topik/<nama_topik>/page.py dengan dashboard buatannya.
"""
from core.topik_ui import halaman_segera


def tampil_placeholder(kartu_id: str):
    halaman_segera(kartu_id)
