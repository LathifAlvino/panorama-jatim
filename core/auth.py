"""
Login admin. Hanya admin yang boleh membuka menu ETL (unggah dan ubah data).

Kredensial dibaca dari file .env (tidak ada di kode, tidak masuk GitHub):
    ADMIN_USER=admin
    ADMIN_PASSWORD=...            # cara paling sederhana
    ADMIN_PASSWORD_HASH=...       # opsional, lebih aman; buat dengan:  python -m core.auth "kata-sandi-anda"
Kalau keduanya diisi, yang dipakai ADMIN_PASSWORD_HASH. Kalau tidak ada yang diisi, login admin ditolak (tertutup).

Status login disimpan di sesi browser (st.session_state): tutup tab atau muat ulang halaman = keluar lagi.
Halaman ETL memeriksa ulang di sisi server, jadi mengetik alamat /etl langsung tidak bisa menembus.
"""
import hashlib
import hmac
import os
import secrets
import time

import streamlit as st
from dotenv import load_dotenv

load_dotenv()

_ITER = 200_000
_MAKS_GAGAL = 5
_KUNCI_DETIK = 60


def buat_hash(kata_sandi: str) -> str:
    garam = secrets.token_hex(16)
    h = hashlib.pbkdf2_hmac("sha256", kata_sandi.encode(), bytes.fromhex(garam), _ITER).hex()
    return f"pbkdf2_sha256${_ITER}${garam}${h}"


def _cocok_hash(kata_sandi: str, simpan: str) -> bool:
    try:
        _, iter_, garam, h = simpan.split("$")
        baru = hashlib.pbkdf2_hmac("sha256", kata_sandi.encode(), bytes.fromhex(garam), int(iter_)).hex()
        return hmac.compare_digest(baru, h)
    except Exception:
        return False


def _periksa(user: str, kata_sandi: str) -> bool:
    user_benar = os.getenv("ADMIN_USER", "admin")
    hash_simpan = os.getenv("ADMIN_PASSWORD_HASH", "").strip()
    polos = os.getenv("ADMIN_PASSWORD", "")
    if hash_simpan:
        sandi_ok = _cocok_hash(kata_sandi, hash_simpan)
    elif polos:
        sandi_ok = hmac.compare_digest(kata_sandi.encode(), polos.encode())
    else:
        return False
    user_ok = hmac.compare_digest(user.strip().encode(), user_benar.encode())
    return user_ok and sandi_ok


def sudah_diatur() -> bool:
    return bool(os.getenv("ADMIN_PASSWORD_HASH", "").strip() or os.getenv("ADMIN_PASSWORD", ""))


def adalah_admin() -> bool:
    return bool(st.session_state.get("_admin"))


def nama_admin() -> str:
    return st.session_state.get("_nama_admin", "admin")


def sisa_kunci() -> int:
    return max(0, int(st.session_state.get("_kunci_sampai", 0) - time.time()))


def masuk(user: str, kata_sandi: str) -> tuple[bool, str]:
    """Coba masuk. Mengembalikan (berhasil, pesan)."""
    if not sudah_diatur():
        return False, "Akun admin belum diatur. Isi ADMIN_USER dan ADMIN_PASSWORD di file .env, lalu jalankan ulang aplikasi."
    if sisa_kunci():
        return False, f"Terlalu banyak percobaan. Coba lagi dalam {sisa_kunci()} detik."
    if _periksa(user, kata_sandi):
        st.session_state["_admin"] = True
        st.session_state["_nama_admin"] = user.strip()
        st.session_state["_gagal"] = 0
        return True, ""
    st.session_state["_gagal"] = st.session_state.get("_gagal", 0) + 1
    if st.session_state["_gagal"] >= _MAKS_GAGAL:
        st.session_state["_kunci_sampai"] = time.time() + _KUNCI_DETIK
        st.session_state["_gagal"] = 0
        return False, f"Terlalu banyak percobaan. Login dikunci {_KUNCI_DETIK} detik."
    return False, "Nama pengguna atau kata sandi salah."


def keluar():
    st.session_state["_admin"] = False


@st.dialog("Masuk sebagai admin")
def dialog_masuk(setelah: str | None = None):
    """Dialog login. `setelah` = id halaman yang dibuka setelah berhasil masuk (mis. 'etl')."""
    st.caption("Khusus admin untuk mengunggah dan mengelola data.")
    with st.form("form_masuk", border=False):
        u = st.text_input("Nama pengguna", placeholder="nama pengguna")
        p = st.text_input("Kata sandi", type="password", placeholder="kata sandi")
        kirim = st.form_submit_button("Masuk", type="primary", width="stretch")
    if kirim:
        ok, pesan = masuk(u, p)
        if ok:
            if setelah:
                from core.nav import halaman
                st.switch_page(halaman(setelah))
            st.rerun()
        else:
            st.error(pesan)


def wajib_admin(judul: str = "Halaman ini khusus admin"):
    """Taruh di awal halaman terbatas. Bukan admin = tampil pesan terkunci dan eksekusi berhenti."""
    if adalah_admin():
        return
    from core.nav import tautan_beranda
    tautan_beranda()
    st.markdown(f"### {judul}")
    st.write("Menu ini mengubah isi database, jadi hanya bisa dibuka oleh admin Panorama.")
    if st.button("Masuk sebagai admin", type="primary", icon=":material/lock:"):
        dialog_masuk("etl")
    st.stop()


if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        print('Pemakaian: python -m core.auth "kata-sandi-anda"')
    else:
        print("Salin baris ini ke file .env:\nADMIN_PASSWORD_HASH=" + buat_hash(sys.argv[1]))
