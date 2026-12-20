"""
Halaman awal (landing) Panorama, dari atas ke bawah:
  bar atas (logo, menu, saklar mode, Masuk) -> hero berlatar ilustrasi dengan kartu angka -> Tentang Panorama
  -> peta Jawa Timur (pilih topik, lihat gambaran singkat) -> topik kami (kartu) -> unggah data -> fitur dashboard -> alur data -> footer.
Isi teks, angka, menu, dan kartu diatur di core/config.py. Ilustrasi hero dan logo ada di folder assets/.
"""
from datetime import date

import streamlit as st
import streamlit.components.v1 as components

from core import auth
from core.config import (ALUR, APP_INSTANSI, APP_NAME, APP_TAGLINE, ETL, FITUR, FOOTER, HERO, HERO_TOMBOL, KARTU,
                         LOGO, NAMA_DAERAH, NAV, PETA, TENTANG)
from core.gerak import jalankan_js
from core.nav import halaman
from core.peta_beranda import peta_html, ringkasan
from core.statistik import kartu_angka
from core.theme import mode_gelap, tema_beranda
from core.ui import IKON as ICONS
from core.ui import ROOT, campur_putih, data_uri, html

META = {"aktif": "TERSEDIA", "segera": "SEGERA HADIR", "menu": "MENU DATA"}

def _navbar():
    """Bar atas selebar layar: logo di ujung kiri; menu dan tombol Masuk/Keluar di ujung kanan. Tidak menempel saat scroll."""
    logo = data_uri(LOGO)
    menu = "".join(f'<a href="#{i}">{t}</a>' for t, i in NAV)
    with st.container(key="navbar", horizontal=True, vertical_alignment="center"):
        st.markdown(
            f'<div class="brand"><img src="{logo}" alt=""><div><div class="brand-n">{APP_NAME}</div>'
            f'<div class="brand-s">{NAMA_DAERAH}</div></div></div>', unsafe_allow_html=True)
        st.markdown(f'<div class="navlinks">{menu}</div>', unsafe_allow_html=True)
        gelap = mode_gelap()
        with st.container(key=f"modeswitch-{'gelap' if gelap else 'terang'}"):
            if st.button("Ganti mode", key="ganti_mode", help="Mode terang / gelap"):
                st.session_state["mode_gelap"] = not gelap
                st.rerun()
        if auth.adalah_admin():
            with st.container(key="btn_keluar"):
                if st.button("Keluar", icon=":material/logout:"):
                    auth.keluar()
                    st.rerun()
        else:
            with st.container(key="btn_masuk"):
                if st.button("Masuk", icon=":material/login:"):
                    auth.dialog_masuk()


def _url_hero() -> str:
    """Hero memakai gambar WebP jadi (static/hero_panorama.webp), bukan SVG berfilter yang berat digambar tiap scroll.
    Disajikan sebagai berkas statis supaya tidak ikut terkirim ulang di setiap render. Cadangan: SVG di assets/."""
    raster = ROOT / "static" / "hero_panorama.webp"
    if not raster.exists():
        return data_uri(HERO)
    try:
        if st.get_option("server.enableStaticServing"):
            dasar = (st.get_option("server.baseUrlPath") or "").strip("/")
            return f"{'/' + dasar if dasar else ''}/app/static/hero_panorama.webp"
    except Exception:
        pass
    return data_uri("static/hero_panorama.webp")


def _hero():
    tombol = "".join(f'<a class="btn {gaya}" href="#{i}">{t}</a>' for t, i, gaya in HERO_TOMBOL)
    kartu = "".join(
        f'<div class="stat" style="--d:{0.1 * i}s"><div class="stat-n">{n}</div><div class="stat-l">{l}</div>'
        f'<div class="stat-s">{s}</div></div>' for i, (n, l, s) in enumerate(kartu_angka()))
    html(
        f'<div class="hero" style="background-image:url({_url_hero()})">'
        f'<div class="eyebrow">{APP_INSTANSI}</div><div class="judul">{APP_NAME}</div>'
        f'<div class="tagline">{APP_TAGLINE}</div><div class="hero-tombol">{tombol}</div>'
        f'<div class="stats">{kartu}</div></div>'
    )


def _judul_bagian(id_: str, eyebrow: str, judul: str, sub: str = ""):
    s = f'<div class="sec-sub">{sub}</div>' if sub else ""
    html(f'<div class="sec-head reveal" id="{id_}"><div class="sec-eyebrow">{eyebrow}</div>'
         f'<div class="sec-title">{judul}</div>{s}</div>')


def _kartu(k: dict, jeda: float, terkunci: bool = False):
    """Satu kartu topik. Kartu terkunci (ETL untuk non-admin) membuka dialog login, bukan halamannya."""
    bg, fg = k["bg"], k["fg"]
    judul = k["judul"].replace(" – ", " –<br>")
    gambar = data_uri(k["gambar"])
    img = f'<img class="tile-img" src="{gambar}" alt="">' if gambar else ""
    meta = "KHUSUS ADMIN" if terkunci else META.get(k["status"], "")
    kunci = ('<span class="tile-lock"><svg viewBox="0 0 24 24"><rect x="5" y="11" width="14" height="9" rx="2"/>'
             '<path d="M8 11V8a4 4 0 0 1 8 0v3"/></svg></span>') if terkunci else ""
    with st.container(key=f"tile-{k['id']}"):
        html(
            f'<div class="tile{" terkunci" if terkunci else ""}" style="--bg:{bg};--bg2:{campur_putih(bg, .16)};--fg:{fg};--d:{jeda}s">'
            f'{img}{kunci}<div class="tile-text"><span class="tile-meta">{meta}</span>'
            f'<div class="tile-title">{judul}</div></div></div>'
        )
        if terkunci:
            if st.button(f"{k['judul']} (khusus admin)", key=f"buka-{k['id']}"):
                auth.dialog_masuk("etl")
        else:
            st.page_link(halaman(k["id"]), label=k["judul"])


def _tentang():
    """Pengantar: apa itu Panorama (teks di kiri, empat pertanyaan yang bisa dijawab Panorama di kanan)."""
    t = TENTANG
    par = "".join(f'<p class="tentang-p">{p}</p>' for p in t["paragraf"])
    tanya = "".join(
        f'<div class="tanya reveal" style="--c:{w}"><div class="tanya-ikon"><svg viewBox="0 0 24 24">{ICONS[ik]}</svg></div>'
        f'<div class="tanya-j">{j}</div><div class="tanya-d">{d}</div></div>' for j, d, ik, w in t["tanya"])
    html(f'<div class="tentang" id="tentang"><div><div class="sec-head reveal"><div class="sec-eyebrow">{t["eyebrow"]}</div>'
         f'<div class="sec-title">{t["judul"]}</div></div>{par}</div><div class="tanya-grid">{tanya}</div></div>')


def _samping(k: dict) -> str:
    """Kartu ringkas di samping peta: indikator yang digambar, angka tertinggi/terendah, dan isi dashboard topik."""
    r = ringkasan(k["id"])
    if r["kategori"]:
        baris = ""
        for kelas in reversed(r["urut"]):
            nama = r["sebaran"][kelas]
            tampil = ", ".join(nama[:3]) + (f" dan {len(nama) - 3} lainnya" if len(nama) > 3 else "")
            baris += f'<div class="pside-baris"><b>{kelas} · {len(nama)} wilayah</b><br>{tampil}</div>'
        angka = baris
    else:
        angka = (f'<div class="pside-duo"><div class="pside-box"><span>Tertinggi</span><b>{r["tertinggi"][0]}</b><em>{r["tertinggi"][1]}</em></div>'
                 f'<div class="pside-box"><span>Terendah</span><b>{r["terendah"][0]}</b><em>{r["terendah"][1]}</em></div></div>')
        if r.get("selisih"):
            angka += (f'<div class="pside-selisih">Selisih tertinggi dan terendah <b>{r["selisih"]}</b>. '
                      f'Rata-rata antarwilayah <b>{r["rata"]}</b>.</div>')
    chip = "".join(f"<span>{s}</span>" for s in k["subtopik"])
    gambar = data_uri(k["gambar"])
    img = f'<img class="pside-img" src="{gambar}" alt="">' if gambar else ""
    return (f'<div class="pside" style="--ac:{k["bg"]};--acd:{k["warna"]}">{img}<div class="pside-no">Topik {k["nomor"]}</div>'
            f'<div class="pside-judul">{k["judul"]}</div>'
            f'<div class="pside-ind">Yang digambar di peta<b>{r["judul"]} · {r["tahun"]}</b></div>{angka}'
            f'<p class="pside-desk">{k["deskripsi"]}</p><div class="pside-sub">{chip}</div></div>')


@st.fragment
def _peta_isi():
    """Bagian interaktif peta. Dijalankan sebagai fragment: ganti topik hanya menggambar ulang bagian ini, bukan seluruh halaman."""
    ids = [k["id"] for k in KARTU]
    oleh = {k["id"]: k for k in KARTU}
    with st.container(key="peta-pilih"):
        pilih = st.pills("Pilih topik", ids, format_func=lambda i: oleh[i]["judul"], key="peta_topik",
                         default=ids[0], label_visibility="collapsed")
    pilih = pilih or st.session_state.get("_peta_terakhir", ids[0])      # klik topik aktif tidak mengosongkan peta
    st.session_state["_peta_terakhir"] = pilih
    k = oleh[pilih]
    html(f'<style>.st-key-peta-pilih button[aria-checked="true"] {{ background: {k["bg"]} !important; color: {k["fg"]} !important; '
         f'border-color: {k["bg"]} !important; }} .st-key-peta-cta {{ --cta-bg: {k["warna"]}; --cta-fg: #fff; }}</style>')
    try:
        ringkasan(pilih)
    except Exception:          # topik yang datanya di database: jangan sampai beranda ikut gagal
        st.info("Data topik ini belum bisa dibaca dari database. Pastikan MySQL menyala dan panorama-jatim.sql sudah diimpor.")
        return
    kiri, kanan = st.columns([1.75, 1], gap="large")
    with kiri:
        css, panel = peta_html(pilih, k["bg"])
        html(css)
        html(panel)
    with kanan:
        html(_samping(k))
        with st.container(key="peta-cta"):
            st.page_link(halaman(k["id"]), label=f"Buka dashboard {k['judul']}", icon=":material/arrow_forward:", use_container_width=True)


def _peta():
    _judul_bagian("peta", PETA["eyebrow"], PETA["judul"], PETA["sub"])
    _peta_isi()


def _topik():
    _judul_bagian("topik", "Topik kami", "Jelajahi topik pembangunan",
                  "Klik salah satu kartu untuk membuka dashboard topiknya.")
    semua = KARTU
    for baris in range(0, len(semua), 4):
        kolom = st.columns(4, gap="small")
        for col, k in zip(kolom, semua[baris:baris + 4]):
            with col:
                _kartu(k, jeda=0.06 * semua.index(k))


def _unggah():
    """Unggah data (ETL) adalah fitur admin, bukan topik: tampil sebagai satu panel lebar di bawah topik."""
    _judul_bagian("unggah", "Menu admin", "Unggah data",
                  "Tambahkan data baru ke dashboard. Hanya admin yang bisa membuka menu ini.")
    tahap = "".join(f'<span><b>{i}</b>{t}</span>' for i, t in enumerate(("Baca file", "Validasi", "Simpan ke database"), start=1))
    gambar = data_uri(ETL["gambar"])
    img = f'<img src="{gambar}" alt="">' if gambar else ""
    with st.container(key="panel-unggah"):
        isi, aksi = st.columns([3.4, 1], vertical_alignment="center", gap="medium")
        with isi:
            html(f'<div class="unggah">{img}<div><div class="unggah-j">{ETL["judul"]}</div>'
                 f'<div class="unggah-d">{ETL["deskripsi"]}</div><div class="unggah-tahap">{tahap}</div></div></div>')
        with aksi:
            if auth.adalah_admin():
                st.page_link(halaman("etl"), label="Buka unggah data", icon=":material/arrow_forward:", use_container_width=True)
            elif st.button("Masuk sebagai admin", key="buka-etl", icon=":material/lock:", use_container_width=True):
                auth.dialog_masuk("etl")


def _fitur():
    _judul_bagian("fitur", "Fitur", "Perangkat yang tersedia",
                  "Tiap topik punya perangkat analisis yang sama, jadi cara membacanya seragam. Data baru dimasukkan lewat menu unggah data.")
    kartu = "".join(
        f'<div class="fitur reveal" style="--c:{w}"><div class="fitur-ikon"><svg viewBox="0 0 24 24">{ICONS[ik]}</svg></div>'
        f'<div class="fitur-j">{j}</div><div class="fitur-d">{d}</div></div>' for j, d, ik, w in FITUR)
    html(f'<div class="fitur-grid">{kartu}</div>')


def _alur():
    _judul_bagian("alur", "Alur data", "Dari sumber sampai dashboard",
                  "Data melewati tahap pemeriksaan sebelum tampil, supaya angka yang dibaca bisa dipertanggungjawabkan.")
    langkah = "".join(
        f'<div class="step"><div class="step-no">{i}</div><div class="step-j">{j}</div><div class="step-d">{d}</div></div>'
        for i, (j, d) in enumerate(ALUR, start=1))
    html(f'<div class="alur reveal">{langkah}</div>')


def _footer():
    f = FOOTER
    kontak = ""
    for kunci, label in (("alamat", "Alamat"), ("telepon", "Telepon"), ("email", "Email")):
        if f.get(kunci):
            kontak += f'<div class="footer-k"><b>{label}</b>{f[kunci]}</div>'
    menu = "".join(f'<a href="#{i}">{t}</a>' for t, i in NAV)
    html(
        f'<div class="footer"><div class="footer-grid">'
        f'<div><div class="brand"><img src="{data_uri(LOGO)}" alt=""><div><div class="brand-n">{APP_NAME}</div>'
        f'<div class="brand-s">{NAMA_DAERAH}</div></div></div><div class="footer-d">{f["deskripsi"]}</div>'
        f'<div class="footer-src">{f["sumber"]}</div></div>'
        f'<div><div class="footer-h">Menu</div><div class="footer-menu">{menu}</div></div>'
        f'<div><div class="footer-h">Kontak</div>{kontak}</div></div>'
        f'<div class="footer-bawah">© {date.today().year} {f["hak_cipta"]}. Seluruh hak dilindungi.</div></div>'
    )


_JS_NAVBAR = """
<script>
(function () {
  const P = window.parent, doc = P.document;
  const main = doc.querySelector('[data-testid="stMain"]');
  if (!main) return;
  if (P.__panoramaNav) main.removeEventListener('scroll', P.__panoramaNav);   // jangan dobel tiap rerun
  let terakhir = main.scrollTop;
  const gerak = function () {
    const bar = doc.querySelector('.st-key-navbar');
    if (!bar) return;
    const y = main.scrollTop, d = y - terakhir;
    if (y <= 8) bar.classList.remove('nav-sembunyi');               // di paling atas: selalu tampak
    else if (d > 6) bar.classList.add('nav-sembunyi');             // scroll ke bawah: sembunyi
    else if (d < -6) bar.classList.remove('nav-sembunyi');         // scroll ke atas: muncul
    terakhir = y;
  };
  P.__panoramaNav = gerak;
  main.addEventListener('scroll', gerak, { passive: true });
})();
</script>
"""


def _navbar_pintar():
    """Bar atas menghilang saat scroll turun dan muncul lagi saat scroll naik."""
    with st.container(key="js-navbar"):
        jalankan_js(_JS_NAVBAR)


def render():
    tema_beranda()
    _navbar()
    _navbar_pintar()
    _hero()
    _tentang()
    _peta()
    _topik()
    _unggah()
    _fitur()
    _alur()
    _footer()
