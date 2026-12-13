"""
Kerangka tampilan halaman topik (di dalam kartu): latar gradasi lembut berwarna kartu, bar nav kapsul kaca,
sampul topik, dan halaman "segera hadir". Dipakai oleh dashboard dan area kerja semua topik.
Warna aksen otomatis mengikuti warna kartu (config.KARTU[...]["bg"]).
"""
import streamlit as st

from core.config import FITUR, KARTU_BY_ID, PROGRES_LANGKAH
from core.nav import halaman, tautan_beranda
from core.theme import TEKS_DASH, TEKS_REDUP, tema_dashboard
from core.ui import IKON, campur_putih, data_uri, html

_POLA = ("url(\"data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='72' height='72'%3E%3Cpath d='M36 30v12M30 36h12' "
         "stroke='%230F9D8A' stroke-opacity='.10' stroke-width='3' stroke-linecap='round'/%3E%3C/svg%3E\")")

_TOPIK = """
<style>
.stApp { background: __POLA__,
  radial-gradient(900px 620px at 6% -4%, rgba(__ACC__,.30), transparent 62%),
  radial-gradient(760px 560px at 98% 6%, rgba(167,139,250,.26), transparent 62%),
  radial-gradient(900px 700px at 72% 104%, rgba(20,184,166,.22), transparent 62%),
  linear-gradient(180deg, #F3FBF8, #E7F4F2);
  background-attachment: fixed; }
header[data-testid="stHeader"] { height: 0; min-height: 0; pointer-events: none; }
html { scroll-behavior: smooth; }
[data-testid="stElementContainer"]:has(style) { display: none; }
.jangkar { height: 0; scroll-margin-top: 96px; }

/* panel putih agak tembus: grafik dan tabel tetap terbaca */
div[class*="st-key-card-"] { background: rgba(255,255,255,.86); backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px);
  border: 1px solid rgba(255,255,255,.8); }


/* ===== sistem jarak: antarblok 24px, antarkolom 24px, grid kecil (KPI, tile klaster) 16px ===== */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] { gap: 24px; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] { gap: 24px; align-items: stretch; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]:has(.ctile) { gap: 16px; }
/* kolom: isi mengisi tinggi baris, kartu bertumpuk membagi tinggi sama rata, sehingga tepi bawah sejajar */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"] { height: 100%; gap: 24px; }
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"] > [data-testid="stColumn"] > [data-testid="stVerticalBlock"]:has(.kpi) { gap: 16px; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"]:has(> div[class*="st-key-card-"]) { flex: 1 1 auto; display: flex; flex-direction: column; }
[data-testid="stColumn"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > div[class*="st-key-card-"] { flex: 1 1 auto; }
/* jangkar menu (tinggi 0) dan blok teks kosong tidak boleh menambah celah */
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] .jangkar) { margin-bottom: -24px; }
[data-testid="stColumn"] [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] .jangkar) { margin-bottom: -24px; }
[data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] [data-testid="stMarkdownContainer"]:empty) { display: none; }
/* markdown bawaan Streamlit memberi margin bawah -16px; untuk blok HTML kartu itu membuat isinya meluber */
[data-testid="stMarkdownContainer"]:has(> .ctile) { margin-bottom: 0; }
.sampul { margin: 0; }

/* kartu: bantalan seragam, bawah sedikit lebih lega agar teks penutup tidak menempel ke tepi */
div[class*="st-key-card-"] { padding: 24px 26px 30px; box-sizing: border-box; }
div[class*="st-key-card-filter"] { padding: 18px 24px 20px; margin-bottom: 0; }
div[class*="st-key-card-filter"] > div { gap: 14px; }

/* pilih indikator bertingkat: tombol popover bergaya kolom pilihan, isi berupa sub menu kategori */
.lbl-filter { font-size: 14px; color: __TEKS__; margin: 0 0 6px; line-height: 1.4; }
div[class*="st-key-"][class*="_indpop"] [data-testid="stPopover"] button { justify-content: space-between; text-align: left; font-weight: 400;
  background: #fff; border: 1px solid #D3E8E2; border-radius: 10px; min-height: 42px; color: __TEKS__; }
div[class*="st-key-"][class*="_indpop"] [data-testid="stPopover"] button:hover { border-color: #A9D3C9; }
div[data-testid="stPopoverBody"] { border-radius: 16px; padding: 10px 12px; min-width: min(560px, 92vw); max-height: 70vh; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] { border: 1px solid #D3E8E2; border-radius: 12px; background: #fff; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] summary { font-weight: 600; padding: 8px 12px; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] button { justify-content: flex-start; text-align: left; border-radius: 9px; min-height: 36px; }
div[data-testid="stPopoverBody"], div[data-testid="stPopoverBody"] *:not([data-testid="stIconMaterial"]):not(.material-icons) { font-family: 'Inter', sans-serif; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] button { width: 100%; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] button > div, div[data-testid="stPopoverBody"] [data-testid="stExpander"] button p { text-align: left !important; justify-content: flex-start !important; width: 100%; font-size: 14px; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] button[kind="secondary"] { border-color: transparent; background: transparent; }
div[data-testid="stPopoverBody"] [data-testid="stExpander"] button[kind="secondary"]:hover { background: rgba(__ACC__,.12); }

/* batang drill down yang bisa diklik */
div[class*="st-key-"][class*="_dd_c"] .nsewdrag { cursor: pointer !important; }

/* bar nav kapsul kaca */
.st-key-navtopik, [data-testid="stLayoutWrapper"]:has(> .st-key-navtopik) { position: sticky; top: 12px; z-index: 200; }
.st-key-navtopik { margin-bottom: 6px; }
div[class*="st-key-kembali"] [data-testid="stPageLink"] a { background: rgba(255,255,255,.62); backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(255,255,255,.85); box-shadow: 0 12px 26px -18px rgba(20,60,70,.5); }
.kapsul-wrap { display: flex; justify-content: flex-end; }
.kapsul { display: inline-flex; gap: 2px; padding: 5px; border-radius: 999px; background: rgba(255,255,255,.62);
  backdrop-filter: blur(16px) saturate(1.3); -webkit-backdrop-filter: blur(16px) saturate(1.3);
  border: 1px solid rgba(255,255,255,.85); box-shadow: 0 12px 26px -18px rgba(20,60,70,.5); }
.kapsul a { padding: 8px 16px; border-radius: 999px; font-size: 13.5px; font-weight: 500; color: __TEKS__ !important; text-decoration: none !important;
  transition: background .25s ease, color .25s ease; white-space: nowrap; }
.kapsul a:hover { background: rgba(__ACC__,.18); }
.kapsul a:first-child { background: #14213D; color: #fff !important; }
.kapsul a:first-child:hover { background: #1E2F57; }

/* sampul topik */
.sampul { position: relative; overflow: hidden; border-radius: 32px; padding: 34px 38px 28px; margin: 10px 0 8px; color: var(--fg);
  background: linear-gradient(135deg, var(--a), var(--b)); box-shadow: 0 28px 50px -32px rgba(__ACC__,.9); animation: naik .7s cubic-bezier(.2,.8,.2,1) both; }
.sampul::before { content: ""; position: absolute; right: -90px; top: -110px; width: 380px; height: 380px; border-radius: 50%; background: rgba(255,255,255,.18); }
.sampul::after { content: ""; position: absolute; left: 38%; bottom: -150px; width: 300px; height: 300px; border-radius: 50%; background: rgba(255,255,255,.10); }
.sampul-img { position: absolute; right: 26px; top: -6px; height: 250px; max-width: 34%; object-fit: contain; z-index: 1; pointer-events: none;
  filter: drop-shadow(0 18px 16px rgba(20,28,60,.30)); }
.sampul-teks { position: relative; z-index: 2; max-width: 62%; }
.sampul-eyebrow { font-size: 12px; font-weight: 600; letter-spacing: .16em; opacity: .85; }
.sampul-judul { font-family: 'Poppins', sans-serif !important; font-weight: 700; font-size: clamp(30px, 4.2vw, 46px); line-height: 1.08; letter-spacing: -.02em; margin: 8px 0 10px; }
.sampul-desk { font-size: 15px; line-height: 1.6; opacity: .92; }
.sampul-chips { display: flex; gap: 8px; flex-wrap: wrap; margin-top: 16px; }
.sampul-chip { padding: 5px 13px; border-radius: 999px; font-size: 12.5px; font-weight: 600; background: rgba(255,255,255,.26); border: 1px solid rgba(255,255,255,.45); }
.sampul-angka-baris { position: relative; z-index: 2; display: grid; grid-template-columns: repeat(3, 1fr); gap: 12px; margin-top: 26px; }
.sampul-angka { border-radius: 20px; padding: 16px 20px; background: rgba(255,255,255,.22); border: 1px solid rgba(255,255,255,.5);
  backdrop-filter: blur(14px); -webkit-backdrop-filter: blur(14px); }
.sampul-angka .n { font-family: 'Poppins', sans-serif !important; font-weight: 700; font-size: 28px; line-height: 1.1; }
.sampul-angka .l { font-size: 13px; opacity: .9; margin-top: 2px; }

/* panel kaca umum + bagian halaman "segera hadir" */
.kaca { background: rgba(255,255,255,.58); backdrop-filter: blur(18px) saturate(1.3); -webkit-backdrop-filter: blur(18px) saturate(1.3);
  border: 1px solid rgba(255,255,255,.8); border-radius: 26px; box-shadow: 0 18px 40px -28px rgba(20,60,70,.5); }
.t-grid { display: grid; gap: 14px; }
.t-grid.tiga { grid-template-columns: repeat(3, 1fr); }
.t-grid.lima { grid-template-columns: repeat(5, 1fr); }
.t-kartu { padding: 22px 22px 20px; transition: transform .4s cubic-bezier(.2,.8,.2,1); }
.t-kartu:hover { transform: translateY(-6px); }
.t-no { width: 34px; height: 34px; border-radius: 11px; display: grid; place-items: center; font-weight: 700; font-size: 14px; color: #fff; background: rgb(__ACC__); margin-bottom: 12px; }
.t-j { font-family: 'Poppins', sans-serif !important; font-weight: 600; font-size: 17px; color: __TEKS__; margin-bottom: 6px; }
.t-d { font-size: 13.5px; line-height: 1.55; color: __REDUP__; }
.t-ikon { width: 44px; height: 44px; border-radius: 14px; display: grid; place-items: center; margin-bottom: 12px;
  background: color-mix(in srgb, var(--c) 16%, white); color: var(--c); }
.t-ikon svg { width: 23px; height: 23px; fill: none; stroke: currentColor; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round; }
.progres { display: grid; grid-template-columns: repeat(4, 1fr); gap: 10px; padding: 26px 22px; }
.p-langkah { position: relative; text-align: center; padding: 0 6px; }
.p-bulat { width: 42px; height: 42px; border-radius: 50%; margin: 0 auto 10px; display: grid; place-items: center; font-weight: 700; position: relative; z-index: 2;
  background: rgba(255,255,255,.8); color: __REDUP__; border: 2px dashed rgba(91,124,119,.45); }
.p-langkah.selesai .p-bulat { background: rgb(__ACC__); color: #fff; border: 2px solid rgb(__ACC__); }
.p-langkah.kini .p-bulat { border: 2px solid rgb(__ACC__); color: rgb(__ACC__); box-shadow: 0 0 0 6px rgba(__ACC__,.18); }
.p-langkah:not(:last-child)::after { content: ""; position: absolute; top: 21px; left: calc(50% + 28px); width: calc(100% - 44px); border-top: 2px dashed rgba(91,124,119,.35); }
.p-langkah.selesai:not(:last-child)::after { border-top: 2px solid rgb(__ACC__); }
.p-nama { font-weight: 600; font-size: 14px; color: __TEKS__; }
.p-ket { font-size: 12px; color: __REDUP__; margin-top: 2px; }
@media (max-width: 900px) {
  .sampul-teks { max-width: 100%; } .sampul-img { display: none; }
  .sampul-angka-baris, .t-grid.tiga, .t-grid.lima, .progres { grid-template-columns: 1fr; }
  .p-langkah:not(:last-child)::after { display: none; } .kapsul { display: none; }
}
</style>
"""


def _rgb(hex_warna: str) -> str:
    h = hex_warna.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def tema_topik(k: dict):
    """Pasang tema dashboard + latar gradasi dengan warna aksen kartu `k`."""
    tema_dashboard()
    st.markdown(_TOPIK.replace("__POLA__", _POLA).replace("__ACC__", _rgb(k["bg"]))
                .replace("__TEKS__", TEKS_DASH).replace("__REDUP__", TEKS_REDUP), unsafe_allow_html=True)


def jangkar(id_: str):
    html(f'<div class="jangkar" id="{id_}"></div>')


def nav_topik(menu: list):
    """Bar atas: tombol Beranda (kiri) dan kapsul kaca berisi tautan loncat ke bagian halaman (kanan)."""
    with st.container(key="navtopik"):
        a, b = st.columns([1, 3.4], gap="small", vertical_alignment="center")
        with a:
            tautan_beranda()
        if menu:
            links = "".join(f'<a href="#{i}">{t}</a>' for t, i in menu)
            b.markdown(f'<div class="kapsul-wrap"><div class="kapsul">{links}</div></div>', unsafe_allow_html=True)


def sampul_topik(k: dict, angka: list):
    """Sampul berwarna kartu. angka = tiga pasangan (nilai, label) yang tampil sebagai kartu kaca."""
    gambar = data_uri(k.get("gambar", ""))
    img = f'<img class="sampul-img" src="{gambar}" alt="">' if gambar else ""
    chips = "".join(f'<span class="sampul-chip">{s}</span>' for s in k.get("subtopik", []))
    kartu = "".join(f'<div class="sampul-angka"><div class="n">{n}</div><div class="l">{l}</div></div>' for n, l in angka)
    nomor = f'TOPIK {k["nomor"]}' if k.get("nomor") else "MENU DATA"
    html(
        f'<div class="sampul" style="--a:{k["bg"]};--b:{campur_putih(k["bg"], .3)};--fg:{k["fg"]}">{img}'
        f'<div class="sampul-teks"><div class="sampul-eyebrow">{nomor}</div><div class="sampul-judul">{k["judul"]}</div>'
        f'<div class="sampul-desk">{k["deskripsi"]}</div><div class="sampul-chips">{chips}</div></div>'
        f'<div class="sampul-angka-baris">{kartu}</div></div>'
    )


def _bagian(id_: str, judul: str, sub: str):
    jangkar(id_)
    html(f'<div class="seksi">{judul}</div><div class="seksi-sub">{sub}</div>')


def halaman_segera(kartu_id: str):
    """Halaman untuk topik yang dashboard-nya belum dibuat: sampul, rencana, progres, fitur, dan panduan tim."""
    k = KARTU_BY_ID[kartu_id]
    folder = "topik/" + kartu_id.replace("-", "_")
    tema_topik(k)
    nav_topik([("Rencana", "rencana"), ("Progres", "progres"), ("Fitur", "fitur-topik"), ("Panduan tim", "panduan-tim")])
    sampul_topik(k, [(str(len(k["subtopik"])), "Subtopik"), ("38", "Kabupaten/Kota"), ("Segera", "Status")])

    _bagian("rencana", "Yang akan dibahas", "Tiap subtopik akan punya bagian sendiri di dashboard ini.")
    kartu = "".join(
        f'<div class="kaca t-kartu"><div class="t-no">{i}</div><div class="t-j">{s}</div>'
        f'<div class="t-d">Perbandingan antar kabupaten/kota, perubahan dari tahun ke tahun, dan pengelompokan wilayah '
        f'untuk subtopik ini.</div></div>' for i, s in enumerate(k["subtopik"], start=1))
    html(f'<div class="t-grid tiga">{kartu}</div>')

    _bagian("progres", "Progres pengerjaan", "Kemajuan topik ini dari data mentah sampai dashboard.")
    selesai = int(k.get("progres", 0))
    langkah = ""
    for i, nama in enumerate(PROGRES_LANGKAH):
        kelas = "selesai" if i < selesai else "kini" if i == selesai else ""
        ket = "Selesai" if i < selesai else "Sedang menunggu" if i == selesai else "Belum dimulai"
        langkah += (f'<div class="p-langkah {kelas}"><div class="p-bulat">{"✓" if i < selesai else i + 1}</div>'
                    f'<div class="p-nama">{nama}</div><div class="p-ket">{ket}</div></div>')
    html(f'<div class="kaca progres">{langkah}</div>')

    _bagian("fitur-topik", "Fitur yang akan tersedia", "Sama seperti dashboard Kesehatan – Fasilitas.")
    fitur = "".join(
        f'<div class="kaca t-kartu" style="--c:{w}"><div class="t-ikon"><svg viewBox="0 0 24 24">{IKON[ik]}</svg></div>'
        f'<div class="t-j">{j}</div><div class="t-d">{d}</div></div>' for j, d, ik, w in FITUR)
    html(f'<div class="t-grid lima">{fitur}</div>')

    st.write("")
    c1, c2, _ = st.columns([1.3, 1, 2.2], gap="small")
    c1.page_link(halaman("kesehatan-fasilitas"), label="Lihat dashboard yang sudah jadi", icon=":material/dashboard:")
    c2.page_link(halaman("beranda"), label="Kembali ke beranda", icon=":material/home:")

    _bagian("panduan-tim", "Panduan untuk tim", "Bagian ini hanya untuk pemilik topik, bukan untuk pengunjung.")
    with st.expander(f"Cara mengisi halaman ini (pemilik: {k['pemilik']})"):
        st.markdown(
            f"Ganti isi `{folder}/page.py` dengan dashboard kamu. Fungsi `render()` di file itu yang dipanggil aplikasi. "
            "Pakai `core.db.query()` untuk membaca MySQL, `core.theme` untuk gaya grafik, dan `core.topik_ui` "
            "(`tema_topik`, `nav_topik`, `sampul_topik`) supaya kerangkanya sama dengan Kesehatan – Fasilitas. "
            "Setelah dashboard jadi, ubah `status` kartu menjadi `\"aktif\"` dan isi `progres` di `core/config.py`. "
            "Bagian yang diminta dosen: filter, drill down 3–4 tingkat, what-if analysis, trend analysis, klaster, dan insight.")
