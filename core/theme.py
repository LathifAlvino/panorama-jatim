"""
Gaya visual bersama Panorama.
- tema_beranda()   : halaman awal (latar periwinkle, kartu warna-warni, gaya referensi 1)
- tema_dashboard() : halaman dashboard (terang, hijau-teal bertema kesehatan, kartu membulat)
Warna dan ukuran utama dikumpulkan di bagian VARIABEL supaya mudah diganti.
"""
import streamlit as st

from core import gerak

NAVY = "#14213D"  # dipertahankan agar kode lama tetap jalan

# ---------------------------------------------------------------- VARIABEL
BG_BERANDA = "#C9D4EB"
TEKS_BERANDA = "#1F2540"
# Palet dashboard (terang, hijau-teal). Ganti nilai di sini; CSS, grafik, dan config.toml mengikuti.
BG_DASH = "#EDF7F4"        # latar halaman
KARTU = "#FFFFFF"          # latar kartu
GARIS = "#D3E8E2"          # garis tepi kartu/tabel
GARIS_HOVER = "#A9D3C9"    # garis tepi saat disorot
TEKS_DASH = "#12312E"      # teks utama
TEKS_REDUP = "#5B7C77"     # teks sekunder
AKSEN = "#0F9D8A"          # warna utama (teal)
AKSEN_MUDA = "#DDF1ED"     # latar tombol/chip lembut
BARIS_HEAD = "#E3F3EF"     # kepala tabel / baris yang disorot

_DASAR = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@400;500;600;700&family=Inter:wght@400;500;600&display=swap');

html, body, .stApp, .stApp *:not([data-testid="stIconMaterial"]):not(.material-icons) { font-family: 'Inter', sans-serif; }
h1, h2, h3, .poppins, .kpi-val, .ctile-num, .card-title, .judul-halaman, .tile-title, .hero2 .judul, .seksi,
.brand-n, .hero .judul, .stat-n, .sec-title, .fitur-j, .step-no, .step-j, .footer h4 { font-family: 'Poppins', sans-serif !important; }

[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"] { display: none; }
footer, [data-testid="stToolbar"], [data-testid="stDecoration"] { visibility: hidden; }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1240px; }

@keyframes naik { from { opacity: 0; transform: translateY(22px) scale(.97); } to { opacity: 1; transform: none; } }
@keyframes muncul { from { opacity: 0; } to { opacity: 1; } }
@media (prefers-reduced-motion: reduce) { * { animation: none !important; transition: none !important; } }
</style>
"""

_BERANDA = """
<style>
.stApp { background: __BG__; color: __TEKS__; }
.hero2 { padding: 6px 4px 18px; animation: muncul .8s ease both; }
.hero2 .eyebrow { font-size: 11.5px; letter-spacing: .12em; color: #5C6B8F; font-weight: 600; margin-bottom: 8px; }
.hero2 .judul { font-weight: 700; font-size: 58px; line-height: 1.02; color: __TEKS__; letter-spacing: -.02em; }
.hero2 .tagline { font-size: 17px; color: #46557A; margin-top: 10px; max-width: 700px; line-height: 1.5; }

div[class*="st-key-tile-"] { position: relative; margin-bottom: 12px; }
div[class*="st-key-tile-"] [data-testid="stElementContainer"] { position: static !important; }
div[class*="st-key-tile-"] [data-testid="stPageLink"] { position: absolute; inset: 0 0 -12px 0; z-index: 20; height: auto; }
div[class*="st-key-tile-"] [data-testid="stPageLink"] > div { height: 100%; }
div[class*="st-key-tile-"] [data-testid="stButton"] { position: absolute; inset: 0 0 -12px 0; z-index: 20; height: auto; }
div[class*="st-key-tile-"] [data-testid="stButton"] > div { height: 100%; }
div[class*="st-key-tile-"] [data-testid="stButton"] button { display: block !important; width: 100% !important; height: 100% !important; min-height: 100% !important;
  opacity: 0; cursor: pointer; padding: 0 !important; }
div[class*="st-key-tile-"] [data-testid="stPageLink"] a { display: block !important; width: 100% !important; height: 100% !important; min-height: 100% !important; opacity: 0; cursor: pointer; padding: 0 !important; }

.tile { position: relative; height: 248px; border-radius: 30px; color: var(--fg); overflow: hidden;
  background: linear-gradient(150deg, var(--bg) 0%, var(--bg2) 100%);
  box-shadow: 0 16px 30px -16px rgba(31,37,64,.38);
  transition: transform .45s cubic-bezier(.2,.9,.25,1.15), box-shadow .45s ease;
  animation: naik .75s cubic-bezier(.2,.8,.2,1) var(--d, 0s) backwards; }
.tile-img { position: absolute; right: -4px; top: -6px; height: 64%; max-width: 66%; object-fit: contain;
  filter: drop-shadow(0 12px 10px rgba(20,28,60,.28)); pointer-events: none;
  transition: transform .55s cubic-bezier(.2,.9,.25,1.2); }
.tile-text { position: absolute; left: 22px; right: 16px; bottom: 20px; }
.tile-meta { display: inline-block; font-size: 11px; font-weight: 600; letter-spacing: .05em; padding: 3px 10px;
  border-radius: 999px; background: rgba(255,255,255,.26); margin-bottom: 8px; }
.tile-title { font-weight: 600; font-size: 21px; line-height: 1.16; letter-spacing: -.01em; }
.tile-lock { position: absolute; left: 20px; top: 18px; width: 36px; height: 36px; border-radius: 50%; display: grid; place-items: center;
  background: rgba(255,255,255,.55); color: #1F2540; }
.tile-lock svg { width: 19px; height: 19px; fill: none; stroke: currentColor; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
.tile.terkunci { background: linear-gradient(150deg, #A9CFCB, #C2DEDA); }
.tile.terkunci .tile-img { filter: grayscale(.55) opacity(.75) drop-shadow(0 12px 10px rgba(20,28,60,.2)); }

div[class*="st-key-tile-"]:hover .tile { transform: translateY(-10px) scale(1.035); box-shadow: 0 30px 44px -16px rgba(31,37,64,.5); }
div[class*="st-key-tile-"]:hover .tile-img { transform: translate(-6px, -8px) rotate(-4deg) scale(1.07); }
div[class*="st-key-tile-"]:active .tile { transform: translateY(-2px) scale(.985); transition-duration: .12s; }

.beranda-kaki { margin-top: 26px; font-size: 12.5px; color: #5C6B8F; }
/* ---------- landing: bar atas, hero, bagian, footer ---------- */
html { scroll-behavior: smooth; }
[data-testid="stMain"], [data-testid="stAppViewContainer"] { overflow-x: hidden; }
header[data-testid="stHeader"] { height: 0; min-height: 0; pointer-events: none; }
div.block-container, .stMainBlockContainer { padding-top: 0 !important; padding-bottom: 0 !important; }
/* blok yang hanya berisi <style> tidak boleh memakan jarak antar-elemen (itu yang membuat celah di atas halaman) */
[data-testid="stElementContainer"]:has(style) { display: none; }

/* bar atas: putih selebar layar, logo di ujung kiri, menu dan tombol di ujung kanan. Tidak menempel: ikut hilang saat scroll. */
.st-key-navbar { box-sizing: border-box; position: fixed !important; top: 0; left: 0; right: 0; z-index: 1000; flex: none !important; width: auto !important;
  max-width: none !important; margin: 0 !important; min-height: 72px; padding: 0 clamp(16px, 2.4vw, 36px); flex-wrap: nowrap !important; gap: 28px; align-items: center;
  background: #fff; box-shadow: 0 1px 0 rgba(16,38,79,.08), 0 10px 26px -18px rgba(16,38,79,.45);
  transition: transform .32s cubic-bezier(.3,.7,.2,1); will-change: transform; }
/* turun = bar naik menghilang; naik = bar muncul lagi (kelas diatur skrip di beranda/home.py) */
.st-key-navbar.nav-sembunyi { transform: translateY(-110%); box-shadow: none; }
/* tempat 72px di alur halaman supaya hero tidak tertarik ke atas saat bar dilepas dari alur */
div:has(> .st-key-navbar) { min-height: 72px; }
/* iframe skrip setinggi 0 tidak boleh menambah jarak antarelemen */
div:has(> .st-key-js-navbar) { position: absolute; width: 0; height: 0; margin: 0; overflow: hidden; }
.st-key-navbar > [data-testid="stElementContainer"], .st-key-navbar > [data-testid="stLayoutWrapper"] { width: auto !important; flex: 0 0 auto; }
.st-key-navbar > :first-child { margin-right: auto; }
.brand { display: flex; align-items: center; gap: 12px; }
.brand img { width: 40px; height: 40px; display: block; }
.brand-n { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 20px; color: #10264F; line-height: 1.05; }
.brand-s { font-size: 10.5px; font-weight: 600; letter-spacing: .08em; color: #E4572E; text-transform: uppercase; }
.navlinks { display: flex; gap: 30px; justify-content: flex-end; }
.navlinks a, .footer a { text-decoration: none !important; }
.navlinks a { color: #10264F !important; font-weight: 500; font-size: 15px; transition: color .25s ease; }
.navlinks a:hover { color: #0F9D8A !important; }
div[class*="st-key-btn_masuk"] button, div[class*="st-key-btn_keluar"] button { background: #10264F; color: #fff; border: 0; border-radius: 12px; padding: 6px 22px; min-width: 112px; white-space: nowrap;
  font-weight: 600; transition: transform .25s ease, background .25s ease; }
div[class*="st-key-btn_masuk"] button:hover, div[class*="st-key-btn_keluar"] button:hover { background: #0F9D8A; color: #fff; transform: translateY(-1px); }
div[class*="st-key-btn_masuk"] button p, div[class*="st-key-btn_keluar"] button p { color: #fff; white-space: nowrap; }

/* hero: satu gambar utuh (langit fajar + gunung) dengan empat kartu angka di dalamnya */
.hero { position: relative; width: 100vw; margin-left: calc(50% - 50vw); margin-top: -1rem; box-sizing: border-box;
  height: calc(100svh - 72px); min-height: 540px; max-height: 980px;
  padding: clamp(24px, 6vh, 76px) max(var(--pad, 1.25rem), calc((100vw - var(--isi, 1376px)) / 2)) clamp(18px, 3.4vh, 38px); background-size: cover; background-position: center bottom; background-color: #1A1F5C;
  border-radius: 0 0 48px 48px; display: flex; flex-direction: column; align-items: flex-start; text-align: left; overflow: hidden; }
.hero .eyebrow { font-size: 12px; letter-spacing: .16em; font-weight: 600; color: #FFD9A8; margin-bottom: 14px; animation: muncul .8s ease both; }
.hero .judul { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: clamp(46px, min(8.4vw, 14.5vh), 104px); line-height: 1; letter-spacing: -.03em; color: #fff;
  text-shadow: 0 6px 30px rgba(15,23,71,.45); animation: naik .8s cubic-bezier(.2,.8,.2,1) .05s backwards; }
.hero .tagline { font-size: clamp(16px, 2.6vh, 19px); color: #F3E9FF; margin-top: clamp(8px, 2vh, 16px); max-width: 520px; line-height: 1.55; animation: naik .8s cubic-bezier(.2,.8,.2,1) .15s backwards; }
.hero-tombol { display: flex; gap: 12px; margin-top: clamp(14px, 3.2vh, 30px); flex-wrap: wrap; animation: naik .8s cubic-bezier(.2,.8,.2,1) .25s backwards; }
.btn { display: inline-block; padding: 13px 26px; border-radius: 999px; font-weight: 600; font-size: 15px; text-decoration: none !important;
  transition: transform .3s cubic-bezier(.2,.8,.2,1), box-shadow .3s ease, background .3s ease; }
.btn:hover { transform: translateY(-3px); }
.btn.utama { background: #FF8A4C; color: #2B1240 !important; box-shadow: 0 14px 26px -12px rgba(255,138,76,.9); }
.btn.garis { background: rgba(255,255,255,.14); color: #fff !important; border: 1px solid rgba(255,255,255,.55); }
.btn.garis:hover { background: rgba(255,255,255,.26); }

.stats { margin-top: auto; padding-top: 20px; width: 100%; display: grid; grid-template-columns: repeat(4, 1fr); gap: 14px; }
.stat { position: relative; overflow: hidden; border-radius: 20px; padding: clamp(12px, 2.2vh, 20px) 20px clamp(10px, 2vh, 18px); color: #fff;
  background: linear-gradient(160deg, rgba(34,46,118,.86), rgba(16,26,74,.9)); border: 1px solid rgba(255,255,255,.26);
  box-shadow: 0 18px 30px -22px rgba(8,16,60,.9); transition: transform .4s cubic-bezier(.2,.8,.2,1), background .4s ease;
  animation: naik .8s cubic-bezier(.2,.8,.2,1) var(--d, 0s) backwards; }
.stat:hover { transform: translateY(-6px); background: linear-gradient(160deg, rgba(44,58,140,.9), rgba(22,34,92,.92)); }
.stat::before { content: ""; position: absolute; left: 0; top: 18px; bottom: 18px; width: 3px; border-radius: 0 3px 3px 0; background: #FFB36B; }
.stat-n { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: clamp(24px, 4.2vh, 32px); line-height: 1.1; }
.stat-l { font-weight: 600; font-size: 15px; margin-top: 2px; }
.stat-s { font-size: 12px; color: #E4DAF5; margin-top: 2px; }

.sec-head { margin: 58px 0 20px; scroll-margin-top: 90px; }
.sec-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: .14em; text-transform: uppercase; color: #0F9D8A; margin-bottom: 6px; }
.sec-title { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 32px; letter-spacing: -.015em; color: __TEKS__; }
.sec-sub { font-size: 15.5px; color: #46557A; margin-top: 6px; max-width: 640px; line-height: 1.55; }

.fitur-grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 14px; }
.fitur { background: #fff; border-radius: 24px; padding: 22px 20px; box-shadow: 0 14px 28px -22px rgba(31,37,64,.5);
  transition: transform .4s cubic-bezier(.2,.8,.2,1), box-shadow .4s ease; }
.fitur:hover { transform: translateY(-7px); box-shadow: 0 24px 36px -22px rgba(31,37,64,.55); }
.fitur-ikon { width: 46px; height: 46px; border-radius: 14px; display: grid; place-items: center; margin-bottom: 14px;
  background: color-mix(in srgb, var(--c) 16%, white); color: var(--c); }
.fitur-ikon svg { width: 24px; height: 24px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.fitur-j { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 17px; color: __TEKS__; margin-bottom: 6px; }
.fitur-d { font-size: 13.5px; color: #46557A; line-height: 1.55; }

.alur { background: #fff; border-radius: 28px; padding: 30px 26px; display: grid; grid-template-columns: repeat(5, 1fr); gap: 10px;
  box-shadow: 0 14px 28px -22px rgba(31,37,64,.5); }
.step { position: relative; text-align: center; padding: 0 6px; }
.step-no { width: 44px; height: 44px; border-radius: 50%; display: grid; place-items: center; margin: 0 auto 12px; color: #fff; font-weight: 700;
  font-family: 'Poppins', sans-serif; background: linear-gradient(150deg, #0F9D8A, #2563EB); position: relative; z-index: 2; }
.step:not(:last-child)::after { content: ""; position: absolute; top: 22px; left: calc(50% + 30px); width: calc(100% - 48px); border-top: 2px dashed #9FC3D9; }
.step-j { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 16px; color: __TEKS__; }
.step-d { font-size: 13px; color: #46557A; line-height: 1.5; margin-top: 4px; }

.footer { width: 100vw; margin-left: calc(50% - 50vw); margin-top: 64px; box-sizing: border-box; background: linear-gradient(180deg, #17205B, #0C3340); color: #fff;
  padding: 48px max(var(--pad, 1.25rem), calc((100vw - var(--isi, 1376px)) / 2)) 22px; }
.footer-grid { display: grid; grid-template-columns: 1.5fr 1fr 1.3fr; gap: 40px; }
.footer .brand-n { color: #fff; }
.footer-d { font-size: 14.5px; line-height: 1.65; color: #D4DCF2; margin-top: 16px; max-width: 420px; }
.footer-src { font-size: 12.5px; color: #A9B7DD; margin-top: 12px; }
.footer h4 { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 15px; margin: 0 0 14px; color: #fff; }
.footer a { color: #C8D3F0 !important; font-size: 14px; display: block; margin-bottom: 9px; transition: color .25s ease; }
.footer a:hover { color: #fff !important; }
.footer-k { font-size: 14px; color: #C8D3F0; line-height: 1.6; margin-bottom: 10px; }
.footer-k b { display: block; font-size: 11.5px; letter-spacing: .08em; text-transform: uppercase; color: #8FA0D0; font-weight: 600; margin-bottom: 1px; }
.footer-bawah { border-top: 1px solid rgba(255,255,255,.14); margin-top: 30px; padding-top: 18px; font-size: 13px; color: #A9B7DD; }

@supports (animation-timeline: view()) {
  .reveal { animation: naik linear both; animation-timeline: view(); animation-range: entry 4% entry 42%; }
}
@media (max-width: 960px) {
  .stats { grid-template-columns: repeat(2, 1fr); }
  .hero { height: auto; min-height: calc(100svh - 72px); max-height: none; }
  .stats { padding-top: 40px; }
  .fitur-grid { grid-template-columns: repeat(2, 1fr); }
  .alur { grid-template-columns: 1fr; gap: 22px; }
  .step:not(:last-child)::after { display: none; }
  .footer-grid { grid-template-columns: 1fr; gap: 26px; }
  .navlinks { display: none; }
}
@media (max-width: 1100px) { .tile { height: 220px; } .tile-title { font-size: 19px; } }
</style>
"""

_NAV_PIL = """
<style>
/* bar atas: pil kaca melayang di atas hero (gaya surabaya.go.id), berisi logo, menu, saklar mode, dan tombol Masuk */
.st-key-navbar { top: 14px !important; left: 50% !important; right: auto !important; width: min(var(--isi, 1376px), calc(100vw - 2 * var(--pad, 14px))) !important; margin: 0 !important;
  transform: translateX(-50%); min-height: 60px; padding: 0 12px 0 22px; gap: 22px; border-radius: 999px;
  background: rgba(14,20,62,.8); border: 1px solid rgba(255,255,255,.2); box-shadow: 0 18px 40px -22px rgba(6,10,40,.85); }
.st-key-navbar.nav-sembunyi { transform: translate(-50%, -150%); }
div:has(> .st-key-navbar) { min-height: 0 !important; }
.st-key-navbar .brand-n { color: #fff; }
.st-key-navbar .brand-s { color: #FFB36B; }
.st-key-navbar .navlinks { gap: 26px; }
.st-key-navbar .navlinks a { color: rgba(255,255,255,.92) !important; font-size: 14.5px; }
.st-key-navbar .navlinks a:hover { color: #FFD9A8 !important; }
.st-key-navbar div[class*="st-key-btn_masuk"] button, .st-key-navbar div[class*="st-key-btn_keluar"] button { background: #FF8A4C; color: #2B1240; border-radius: 999px; min-width: 104px; }
.st-key-navbar div[class*="st-key-btn_masuk"] button p, .st-key-navbar div[class*="st-key-btn_keluar"] button p { color: #2B1240; }
.st-key-navbar div[class*="st-key-btn_masuk"] button:hover, .st-key-navbar div[class*="st-key-btn_keluar"] button:hover { background: #FFA46E; color: #2B1240; }

/* isi bar atas pas di tengah: markdown bawaan Streamlit bermargin bawah -1rem, sehingga logo dan menu turun */
.st-key-navbar [data-testid="stMarkdownContainer"] { margin: 0 !important; }
.st-key-navbar .navlinks a { white-space: nowrap; line-height: 1.2; }
@media (max-width: 1150px) { .st-key-navbar .navlinks { gap: 16px; } .st-key-navbar .navlinks a { font-size: 13.5px; } }
@media (max-width: 1040px) { .st-key-navbar .navlinks { display: none; } }

/* panel unggah data: lebar penuh, warnanya sendiri sehingga sama di mode terang dan gelap */
.st-key-panel-unggah { background: linear-gradient(120deg, #6FD6CF, #BDEDE6); border-radius: 28px; padding: 24px 30px; box-shadow: 0 18px 34px -24px rgba(15,90,90,.65); }
.st-key-panel-unggah [data-testid="stMarkdownContainer"] { margin: 0 !important; }
.unggah { display: flex; align-items: center; gap: 26px; color: #1F2540; }
.unggah img { width: 108px; height: 108px; object-fit: contain; flex: 0 0 auto; }
.unggah-j { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 22px; }
.unggah-d { font-size: 14px; line-height: 1.55; margin-top: 4px; max-width: 640px; }
.unggah-tahap { display: flex; flex-wrap: wrap; gap: 8px; margin-top: 12px; }
.unggah-tahap span { display: inline-flex; align-items: center; gap: 8px; background: rgba(255,255,255,.62); border-radius: 999px; padding: 5px 14px 5px 6px; font-size: 13px; font-weight: 600; }
.unggah-tahap b { width: 20px; height: 20px; border-radius: 50%; display: grid; place-items: center; background: #0F766E; color: #fff; font-size: 11.5px; }
.st-key-panel-unggah button, .st-key-panel-unggah a[data-testid="stPageLink-NavLink"] { background: #0F4F4A !important; border: 0 !important; border-radius: 999px !important; min-height: 46px; justify-content: center; }
.st-key-panel-unggah button *, .st-key-panel-unggah a * { color: #fff !important; font-weight: 600; }
.st-key-panel-unggah button:hover, .st-key-panel-unggah a:hover { background: #0F766E !important; }
@media (max-width: 640px) { .unggah { flex-direction: column; align-items: flex-start; gap: 12px; } .unggah img { width: 76px; height: 76px; } .st-key-panel-unggah { padding: 20px; } }

/* footer: judul kolom sejajar dengan logo, menu dua lajur */
.footer-grid { align-items: start; }
.footer .footer-h { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 15px; line-height: 40px; color: #fff; margin: 0 0 16px; }
.footer-menu { display: grid; grid-template-columns: repeat(2, max-content); column-gap: 44px; row-gap: 12px; }
.footer .footer-menu a { margin: 0; line-height: 1.4; }
.footer-k { max-width: 320px; }

/* saklar mode terang/gelap */
div[class*="st-key-modeswitch"] button { position: relative; width: 60px; min-width: 60px; min-height: 32px !important; height: 32px; padding: 0; border-radius: 999px; overflow: hidden;
  border: 0; background: rgba(255,255,255,.2); box-shadow: inset 0 0 0 1px rgba(255,255,255,.3); transition: background .3s ease; }
div[class*="st-key-modeswitch"] button p { display: none; }
div[class*="st-key-modeswitch"] button::before { content: ""; position: absolute; top: 4px; left: 4px; width: 24px; height: 24px; border-radius: 50%;
  background: #FFD9A0 center / 15px no-repeat url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='none' stroke='%232B1240' stroke-width='2.2' stroke-linecap='round'%3E%3Ccircle cx='12' cy='12' r='4'/%3E%3Cpath d='M12 2v2M12 20v2M4.9 4.9l1.4 1.4M17.7 17.7l1.4 1.4M2 12h2M20 12h2M4.9 19.1l1.4-1.4M17.7 6.3l1.4-1.4'/%3E%3C/svg%3E");
  box-shadow: 0 3px 8px rgba(0,0,0,.28); transition: transform .35s cubic-bezier(.3,.8,.25,1.1), background-color .3s ease; }
div[class*="st-key-modeswitch"] button:hover { background: rgba(255,255,255,.3); }
div[class*="st-key-modeswitch-gelap"] button { background: rgba(70,84,170,.55); }
div[class*="st-key-modeswitch-gelap"] button::before { transform: translateX(28px); background-color: #D5D0FF;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 24 24' fill='%232B2A6B'%3E%3Cpath d='M20.5 14.2A8.5 8.5 0 0 1 9.8 3.5a8.5 8.5 0 1 0 10.7 10.7z'/%3E%3C/svg%3E"); }

/* hero: potongan lurus selebar layar (tanpa sudut membulat), bar atas melayang di atasnya */
.hero { height: 100svh; min-height: 600px; max-height: 1000px; border-radius: 0; margin-top: -1rem;
  padding-top: calc(74px + clamp(14px, 5vh, 60px)); }
@media (max-width: 960px) { .hero { height: auto; min-height: 100svh; } .st-key-navbar { padding-left: 16px; gap: 12px; } }
</style>
"""

_GELAP = """
<style>
/* mode gelap halaman awal */
.stApp { background: #0B1030 !important; color: #E6EAFB; }
.sec-title, .fitur-j, .step-j { color: #F2F4FF !important; }
.sec-sub, .fitur-d, .step-d { color: #AEB8DC !important; }
.sec-eyebrow { color: #5FD8C6; }
.fitur, .alur { background: #151C48 !important; box-shadow: 0 14px 28px -22px rgba(0,0,0,.85), inset 0 0 0 1px rgba(255,255,255,.07); }
.fitur-ikon { background: color-mix(in srgb, var(--c) 24%, #151C48); }
.step:not(:last-child)::after { border-top-color: #3A4A8A; }
.hero::before { content: ""; position: absolute; inset: 0; pointer-events: none;
  background: linear-gradient(180deg, rgba(5,9,44,.66), rgba(5,9,44,.42) 55%, rgba(5,9,44,.56)); }
.hero > * { position: relative; z-index: 1; }
.footer { background: linear-gradient(180deg, #0A0F33, #06222C); }
</style>
"""


_BAGIAN = """
<style>
/* ===== lebar konten: lebih lega, tidak lagi menumpuk di tengah ===== */
:root { --pad: clamp(18px, 3.4vw, 64px); --isi: 1376px; }
div.block-container, .stMainBlockContainer { max-width: calc(var(--isi) + 2 * var(--pad)) !important; padding-left: var(--pad) !important; padding-right: var(--pad) !important; }
.tile { height: clamp(232px, 17vw, 276px); }
.sec-head { margin-top: clamp(54px, 7vw, 92px); }
.sec-sub { max-width: 720px; }

/* ===== Tentang Panorama ===== */
.tentang { display: grid; grid-template-columns: minmax(0, 5fr) minmax(0, 7fr); gap: clamp(28px, 4.5vw, 72px); align-items: center; }
.tentang { margin-top: clamp(54px, 7vw, 92px); scroll-margin-top: 90px; }
.tentang .sec-head { margin: 0; }
.tentang .tentang-p { font-size: 16.5px; line-height: 1.78; color: #3A4870; margin: 18px 0 0; max-width: 560px; }
.tentang .tentang-p:first-of-type { margin-top: 22px; }
.tanya-grid { display: grid; grid-template-columns: 1fr 1fr; gap: 18px; align-items: start; }
.tanya { background: #fff; border-radius: 28px; padding: 26px 24px 28px; box-shadow: 0 16px 30px -22px rgba(31,37,64,.5); position: relative; overflow: hidden;
  transition: transform .4s cubic-bezier(.2,.8,.2,1), box-shadow .4s ease; }
.tanya::before { content: ""; position: absolute; right: -34px; top: -34px; width: 120px; height: 120px; border-radius: 50%;
  background: color-mix(in srgb, var(--c) 14%, transparent); }
.tanya:nth-child(even) { margin-top: 30px; }
.tanya:nth-child(odd) { margin-bottom: 30px; }
.tanya:hover { transform: translateY(-6px); box-shadow: 0 26px 38px -22px rgba(31,37,64,.55); }
.tanya-ikon { position: relative; width: 48px; height: 48px; border-radius: 15px; display: grid; place-items: center; margin-bottom: 16px;
  background: color-mix(in srgb, var(--c) 16%, white); color: var(--c); }
.tanya-ikon svg { width: 25px; height: 25px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.tanya-j { position: relative; font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 18.5px; line-height: 1.25; color: __TEKS__; margin-bottom: 8px; }
.tanya-d { position: relative; font-size: 14.5px; color: #46557A; line-height: 1.6; }

/* ===== Peta topik ===== */
.st-key-peta-pilih { margin: 4px 0 22px; }
.st-key-peta-pilih [data-testid="stButtonGroup"] { gap: 8px; flex-wrap: wrap; }
.st-key-peta-pilih button { border-radius: 999px !important; padding: 8px 18px !important; font-weight: 600 !important; font-size: 14px !important; min-height: 40px;
  background: #fff !important; color: #33406A !important; border: 1px solid rgba(31,37,64,.14) !important; box-shadow: 0 6px 14px -10px rgba(31,37,64,.4);
  transition: transform .25s ease, background .25s ease, color .25s ease, box-shadow .25s ease; }
.st-key-peta-pilih button:hover { transform: translateY(-2px); box-shadow: 0 12px 20px -12px rgba(31,37,64,.5); }
.st-key-peta-pilih button p { font-weight: 600 !important; }

.peta-wrap { position: relative; border-radius: 34px; padding: 24px 28px 20px; color: #fff; overflow: hidden; isolation: isolate;
  background: radial-gradient(120% 95% at 18% 0%, #25318C 0%, #151C55 52%, #0D1D49 100%); box-shadow: 0 32px 54px -32px rgba(10,16,60,.75); }
.peta-wrap::before { content: ""; position: absolute; inset: 0; z-index: -1; pointer-events: none;
  background: radial-gradient(rgba(255,255,255,.09) 1px, transparent 1.5px) 0 0 / 24px 24px; }
.peta-judul { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.peta-judul b { font-family: 'Poppins', sans-serif; font-weight: 600; font-size: 19px; }
.peta-judul span { font-size: 12.5px; color: #C7D0F6; background: rgba(255,255,255,.12); padding: 3px 12px; border-radius: 999px; }
.peta-svg { display: block; width: 100%; height: auto; max-height: 540px; margin: 10px auto 0; overflow: visible; }
.kab { stroke: #0D1448; stroke-width: 1; stroke-linejoin: round; cursor: pointer; transition: fill .4s ease; }
.k0 { fill: var(--k0); } .k1 { fill: var(--k1); } .k2 { fill: var(--k2); } .k3 { fill: var(--k3); } .k4 { fill: var(--k4); } .kx { fill: #3A4170; }
.kab:hover { stroke: #fff; stroke-width: 3; filter: brightness(1.18); }
.peta-kaki { display: flex; justify-content: space-between; align-items: flex-end; gap: 22px; flex-wrap: wrap; margin-top: 8px; }
.peta-info { min-width: 250px; min-height: 66px; display: flex; align-items: flex-end; }
.pinfo { display: none; flex-direction: column; gap: 1px; background: rgba(255,255,255,.13); border: 1px solid rgba(255,255,255,.24); border-radius: 20px; padding: 11px 18px; }
.pinfo.pi-awal { display: flex; background: rgba(255,255,255,.07); border-style: dashed; }
.pinfo i { font-style: normal; font-size: 13px; color: #D5DCFA; font-weight: 600; }
.pinfo b { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 22px; line-height: 1.2; }
.pinfo span { font-size: 12px; color: #C0CAF2; }
.peta-legenda { min-width: 200px; }
.lg-baris { display: flex; align-items: center; flex-wrap: wrap; }
.lg-k { display: block; width: 40px; height: 11px; }
.lg-k:first-child { border-radius: 8px 0 0 8px; } .lg-k:last-child { border-radius: 0 8px 8px 0; }
.lg-i { display: inline-flex; align-items: center; gap: 7px; margin-right: 16px; font-size: 13px; color: #E4E9FF; }
.lg-i i { display: block; width: 13px; height: 13px; border-radius: 4px; }
.lg-rentang { display: flex; justify-content: space-between; font-size: 11.5px; color: #B9C4F0; margin-top: 5px; gap: 16px; }
.peta-catatan { font-size: 11.5px; color: #8E9ADA; margin-top: 12px; }

.pside { position: relative; background: #fff; border-radius: 34px; padding: 28px 28px 24px; overflow: hidden; height: 100%; box-sizing: border-box;
  box-shadow: 0 18px 34px -24px rgba(31,37,64,.5); }
.pside::before { content: ""; position: absolute; left: 0; right: 0; top: 0; height: 8px; background: var(--ac); }
.pside-img { position: absolute; right: 14px; top: 20px; height: 104px; max-width: 42%; object-fit: contain; filter: drop-shadow(0 10px 10px rgba(20,28,60,.25)); pointer-events: none; }
.pside-no { font-size: 11.5px; font-weight: 700; letter-spacing: .14em; text-transform: uppercase; color: var(--acd); }
.pside-judul { font-family: 'Poppins', sans-serif; font-weight: 700; font-size: clamp(24px, 2vw, 30px); line-height: 1.12; color: __TEKS__; margin: 8px 0 0; max-width: 62%; }
.pside-ind { margin-top: 20px; font-size: 13px; color: #5A6890; }
.pside-ind b { display: block; font-size: 15px; color: __TEKS__; margin-top: 2px; }
.pside-duo { display: grid; grid-template-columns: 1fr 1fr; gap: 10px; margin-top: 14px; }
.pside-box { border-radius: 20px; padding: 13px 15px; background: color-mix(in srgb, var(--ac) 13%, white); }
.pside-box span { display: block; font-size: 11px; font-weight: 700; letter-spacing: .1em; text-transform: uppercase; color: var(--acd); }
.pside-box b { display: block; font-size: 14px; color: __TEKS__; margin-top: 3px; }
.pside-box em { display: block; font-style: normal; font-family: 'Poppins', sans-serif; font-weight: 700; font-size: 19px; color: __TEKS__; margin-top: 1px; }
.pside-baris { border-radius: 16px; padding: 10px 14px; margin-top: 8px; background: color-mix(in srgb, var(--ac) 11%, white); font-size: 13.5px; color: #33406A; line-height: 1.45; }
.pside-baris b { color: __TEKS__; }
.pside-selisih { margin-top: 14px; font-size: 14px; color: #46557A; }
.pside-selisih b { color: __TEKS__; }
.pside .pside-desk { margin: 16px 0 0; font-size: 14.5px; line-height: 1.65; color: #46557A; }
.pside-sub { display: flex; flex-wrap: wrap; gap: 7px; margin-top: 14px; }
.pside-sub span { font-size: 12px; font-weight: 600; padding: 5px 12px; border-radius: 999px; background: color-mix(in srgb, var(--ac) 16%, white); color: #33406A; }
.st-key-peta-cta { margin-top: 14px; }
.st-key-peta-cta a { display: flex !important; justify-content: center; align-items: center; gap: 8px; border-radius: 999px !important; padding: 15px 20px !important; font-weight: 700 !important;
  background: var(--cta-bg, #0F9D8A) !important; color: var(--cta-fg, #fff) !important; box-shadow: 0 16px 26px -16px var(--cta-bg, #0F9D8A); transition: transform .3s ease, filter .3s ease; }
.st-key-peta-cta a:hover { transform: translateY(-3px); filter: brightness(1.06); }
.st-key-peta-cta a p, .st-key-peta-cta a span { color: var(--cta-fg, #fff) !important; font-weight: 700 !important; font-size: 15.5px !important; }

@media (max-width: 1100px) { .tentang { grid-template-columns: 1fr; } }
@media (max-width: 640px) { .tanya-grid { grid-template-columns: 1fr; } .tanya:nth-child(n) { margin: 0; } .pside-judul { max-width: 100%; } .pside-img { display: none; } .peta-wrap { padding: 18px 16px; } }
</style>
"""

_GELAP_BAGIAN = """
<style>
.tentang .tentang-p, .tanya-d, .pside .pside-desk, .pside-ind, .pside-selisih { color: #AEB8DC; }
.tanya, .pside { background: #151C48; box-shadow: 0 14px 28px -22px rgba(0,0,0,.85), inset 0 0 0 1px rgba(255,255,255,.07); }
.tanya-j, .pside-judul, .pside-ind b, .pside-box b, .pside-box em, .pside-selisih b, .pside-baris b { color: #F2F4FF; }
.tanya-ikon { background: color-mix(in srgb, var(--c) 24%, #151C48); }
.pside-box, .pside-baris { background: color-mix(in srgb, var(--ac) 20%, #151C48); }
.pside-baris { color: #C6CFF0; }
.pside-sub span { background: color-mix(in srgb, var(--ac) 24%, #151C48); color: #E4E9FF; }
.pside-no { color: var(--ac); }
.st-key-peta-pilih button { background: #151C48 !important; color: #DDE3FF !important; border-color: rgba(255,255,255,.14) !important; }
</style>
"""

_DASHBOARD = """
<style>
.stApp { background: __BG__; color: __TEKS__; }
.stApp p, .stApp label, .stApp span { color: inherit; }

.judul-halaman { font-weight: 600; font-size: 38px; letter-spacing: -.02em; margin: 14px 0 2px; animation: muncul .6s ease both; }
.sub-halaman { color: __REDUP__; font-size: 14.5px; margin-bottom: 20px; max-width: 840px; line-height: 1.6; }
.seksi { font-weight: 600; font-size: 21px; margin: 30px 0 4px; }
.seksi-sub { color: __REDUP__; font-size: 13px; margin-bottom: 12px; }

div[class*="st-key-kembali"] [data-testid="stPageLink"] a { display: inline-flex; background: __KARTU__; border: 1px solid __GARIS__;
  border-radius: 999px; padding: 6px 16px 6px 12px; transition: all .3s ease; }
div[class*="st-key-kembali"] [data-testid="stPageLink"] a:hover { border-color: __GARIS_H__; transform: translateX(-3px); }
div[class*="st-key-kembali"] p { font-size: 13px; }

div[class*="st-key-card-"] { background: __KARTU__; border: 1px solid __GARIS__; border-radius: 24px; padding: 22px 24px 16px; box-shadow: 0 10px 26px -20px rgba(15,90,80,.35);
  transition: border-color .35s ease, transform .35s cubic-bezier(.2,.8,.2,1); animation: naik .7s cubic-bezier(.2,.8,.2,1) backwards; }
div[class*="st-key-card-"]:hover { border-color: __GARIS_H__; }
.card-title { font-weight: 600; font-size: 19px; display: flex; align-items: baseline; flex-wrap: wrap; column-gap: 10px; }
.card-sub { font-size: 12.5px; color: __REDUP__; font-weight: 400; font-family: 'Inter', sans-serif; }
.card-kepala { margin-bottom: 8px; }

.kpi { background: __KARTU__; border: 1px solid __GARIS__; border-radius: 22px; padding: 18px 20px; min-height: 174px; margin-bottom: 16px;
  display: flex; flex-direction: column; justify-content: space-between; gap: 10px; container-type: inline-size;
  transition: transform .4s cubic-bezier(.2,.8,.2,1), border-color .35s ease, box-shadow .4s ease;
  animation: naik .7s cubic-bezier(.2,.8,.2,1) var(--d, 0s) backwards; }
.kpi:hover { transform: translateY(-5px); border-color: __GARIS_H__; box-shadow: 0 18px 30px -18px rgba(15,90,80,.35); }
.kpi.putih { background: linear-gradient(150deg, __AKSEN__, #17B7A0); border-color: __AKSEN__; color: #FFFFFF; }
.kpi-top { display: flex; justify-content: space-between; align-items: flex-start; gap: 10px; font-size: 14px; line-height: 1.3; }
.kpi-top > span:first-child { min-width: 0; overflow-wrap: break-word; }
.kpi-btn { flex: none; width: 34px; height: 34px; border-radius: 50%; background: __AKSEN_MUDA__; display: grid; place-items: center; font-size: 15px; color: __AKSEN__; transition: transform .35s ease; }
.kpi:hover .kpi-btn { transform: rotate(45deg); }
.kpi.putih .kpi-btn { background: rgba(255,255,255,.26); color: #fff; }
.kpi-val { display: flex; flex-wrap: wrap; align-items: center; column-gap: 10px; row-gap: 6px; font-weight: 600; font-size: 28px;
  font-size: clamp(17px, calc(158cqw / var(--n, 9)), 33px); letter-spacing: -.02em; line-height: 1.12; overflow-wrap: break-word; }
.kpi-val .v { min-width: 0; }
.kpi-val .v.nw { white-space: nowrap; }
.kpi-sub { font-size: 12px; line-height: 1.4; margin-top: 4px; color: __REDUP__; }
.kpi.putih .kpi-sub { color: rgba(255,255,255,.85); }
.chip { display: inline-block; flex: none; white-space: nowrap; font-size: 11.5px; line-height: 1.3; font-weight: 600; padding: 3px 8px; border-radius: 999px; letter-spacing: 0; vertical-align: middle; font-family: 'Inter', sans-serif; }
.chip.naik { background: rgba(37,99,235,.12); color: #2563EB; }
.chip.turun { background: rgba(234,88,12,.13); color: #C2410C; }
.kpi.putih .chip.naik, .kpi.putih .chip.turun { background: rgba(255,255,255,.26); color: #fff; }

.ctile { background: __KARTU__; border: 1px solid __GARIS__; border-radius: 20px; overflow: hidden;
  transition: transform .4s cubic-bezier(.2,.8,.2,1), box-shadow .4s ease;
  animation: naik .7s cubic-bezier(.2,.8,.2,1) var(--d, 0s) backwards; }
.ctile:hover { transform: translateY(-5px); box-shadow: 0 18px 30px -18px rgba(15,90,80,.35); }
.ctile-head { padding: 10px 16px; font-size: 14px; font-weight: 600; background: var(--c); color: #0B2B27; }
.ctile-body { padding: 16px 16px 16px; display: flex; flex-wrap: wrap; align-items: flex-end; justify-content: space-between; gap: 6px 10px; }
.ctile-num { font-weight: 600; font-size: 40px; line-height: 1; }
.ctile-num small { font-size: 14px; font-weight: 400; color: __REDUP__; margin-left: 6px; font-family: 'Inter', sans-serif; }
.ctile-sub { font-size: 12px; line-height: 1.35; color: __REDUP__; text-align: right; margin-left: auto; }

.tbl-wrap { max-height: 470px; overflow: auto; border-radius: 14px; border: 1px solid __GARIS__; }
table.tbl { width: 100%; border-collapse: collapse; font-size: 13.5px; }
table.tbl th { border-bottom: none; border-top: none; position: sticky; top: 0; background: __HEAD__; color: __REDUP__; font-weight: 500; text-align: left; padding: 12px 14px; font-size: 12px; letter-spacing: .04em; }
table.tbl th, table.tbl td { border-left: none; border-right: none; }
table.tbl td { padding: 11px 14px; border-top: 1px solid __GARIS__; border-bottom: none; }
table.tbl tr { transition: background .25s ease; }
table.tbl tbody tr:hover { background: __HEAD__; }
.pill { display: inline-block; padding: 4px 12px; border-radius: 8px; font-size: 12px; font-weight: 500; }
.angka { text-align: right; font-variant-numeric: tabular-nums; }

.insight-list { font-size: 14px; line-height: 1.7; color: __TEKS__; margin: 0; padding-left: 18px; }
.insight-list li { margin-bottom: 8px; }
.insight-list b { color: #0B2B27; }
.catatan { font-size: 12.5px; color: __REDUP__; margin-top: 6px; }
.kpi-cap { font-size: 12px; color: __REDUP__; }

.placeholder { background: __KARTU__; border: 2px dashed __GARIS_H__; border-radius: 20px; padding: 26px 28px; color: __REDUP__; font-size: 14.5px; line-height: 1.7; animation: naik .7s ease backwards; }
.placeholder code { background: __AKSEN_MUDA__; padding: 1px 7px; border-radius: 6px; color: __TEKS__; }

div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { border-radius: 12px; }
.crumb { font-size: 13px; color: __REDUP__; margin: 2px 0 10px; }
.crumb b { color: __TEKS__; }
.delta-naik { color: #C2410C; font-weight: 600; }
.delta-turun { color: #0F7B6C; font-weight: 600; }
.delta-nol { color: __REDUP__; }
.tbl-wrap.pendek { max-height: 340px; }
</style>
"""


def _suntik(css: str, terang: bool):
    css = (css.replace("__BG__", BG_BERANDA if terang else BG_DASH)
           .replace("__TEKS__", TEKS_BERANDA if terang else TEKS_DASH)
           .replace("__KARTU__", KARTU).replace("__GARIS_H__", GARIS_HOVER).replace("__GARIS__", GARIS)
           .replace("__REDUP__", TEKS_REDUP).replace("__AKSEN_MUDA__", AKSEN_MUDA)
           .replace("__AKSEN__", AKSEN).replace("__HEAD__", BARIS_HEAD))
    st.markdown(css, unsafe_allow_html=True)


def mode_gelap() -> bool:
    """Pilihan mode terang/gelap, disimpan di sesi browser. Diganti lewat saklar di bar atas beranda."""
    return bool(st.session_state.get("mode_gelap", False))


def tema_beranda():
    st.markdown(_DASAR, unsafe_allow_html=True)
    _suntik(_BERANDA, True)
    st.markdown(_NAV_PIL, unsafe_allow_html=True)
    _suntik(_BAGIAN, True)
    if mode_gelap():
        st.markdown(_GELAP, unsafe_allow_html=True)
        _suntik(_GELAP_BAGIAN, True)
    gerak.pasang()


def tema_dashboard():
    st.markdown(_DASAR, unsafe_allow_html=True)
    _suntik(_DASHBOARD, False)
    gerak.pasang()


# nama lama dipertahankan: halaman lain memanggil pasang_tema()
pasang_tema = tema_dashboard


def judul_halaman(judul: str, sub: str = ""):
    st.markdown(f'<div class="judul-halaman">{judul}</div>', unsafe_allow_html=True)
    if sub:
        st.markdown(f'<div class="sub-halaman">{sub}</div>', unsafe_allow_html=True)


def seksi(judul: str, sub: str = ""):
    st.markdown(f'<div class="seksi">{judul}</div>', unsafe_allow_html=True)
    if sub:
        st.markdown(f'<div class="seksi-sub">{sub}</div>', unsafe_allow_html=True)
