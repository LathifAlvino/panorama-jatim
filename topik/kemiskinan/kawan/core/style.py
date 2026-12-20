"""Tampilan: baby blue, putih, dan navy (navy hanya sebagai aksen). Menu atas melayang dan tetap terlihat saat scroll.

Aturan layout (satu untuk semua halaman):
- Menu (pill) melayang di atas; tinggi dan jaraknya ada di variabel CSS --nav-bawah dan --nav-jarak.
- Konten pertama (kotak utama di Ringkasan, judul halaman di tab lain) mulai --nav-jarak di bawah pill.
- Semua elemen Streamlit yang tidak punya isi terlihat (style, logo melayang, tombol Beranda, skrip gulir) dikeluarkan dari alur,
  supaya tidak menambah jarak 16 px per elemen kosong.
"""
import base64
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

LOGO = Path(__file__).resolve().parent.parent / "assets" / "kominfo_logo.png"
EYEBROW = "Kemiskinan · Faktor yang berkaitan"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Nunito+Sans:wght@400;500;600;700&display=swap');
:root{--navy:#1b3a6b;--mid:#4f84c4;--baby:#9cc9f0;--pale:#dcebf8;--mist:#eef6fd;--line:#e1ecf7;--ink:#24364f;--mut:#6a7f99;
  --naik:#e07b6a; --turun:#2fa39b; --sesuai:#b4c6dc;
  --nav-atas:14px; --nav-tinggi:52px; --nav-bawah:calc(var(--nav-atas) + var(--nav-tinggi)); --nav-jarak:28px;}
html, body, [class*="css"], .stApp {font-family:'Nunito Sans', sans-serif; color:var(--ink);}
.stApp {background:linear-gradient(135deg,#f3f8fe 0%,#ffffff 42%,#e8f2fc 100%); background-attachment:fixed;}
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
/* jarak atas: satu aturan untuk semua halaman, dan konten tidak tertutup menu saat digulir */
html, [data-testid="stMain"], [data-testid="stAppViewContainer"] {scroll-padding-top:calc(var(--nav-bawah) + 12px);}
.block-container, .stMainBlockContainer {max-width:1180px; padding:calc(var(--nav-bawah) + var(--nav-jarak)) 1.2rem 3rem !important;}
/* elemen tanpa isi terlihat: tidak ikut alur (tidak menambah celah antarelemen) */
[data-testid="stElementContainer"]:has(style):not(:has(.brand)) {display:none !important;}
[data-testid="stLayoutWrapper"]:has(> .st-key-nav), [data-testid="stLayoutWrapper"]:has(> .st-key-kembali-kawan) {display:contents !important;}
[data-testid="stElementContainer"]:has(.brand), [data-testid="stElementContainer"]:has(iframe[data-testid="stIFrame"]) {position:absolute !important; width:0; height:0; overflow:visible; margin:0;}
h1,h2,h3,h4 {font-family:'Poppins', sans-serif !important; color:var(--navy); letter-spacing:-.01em; font-weight:600;}
h3 {font-size:20px !important; margin-top:.4rem;}
[data-testid="stHeading"] h3 {margin-top:.9rem !important;}
/* menu atas: melayang, selalu terlihat */
.st-key-nav {position:fixed; top:var(--nav-atas); left:50%; transform:translateX(-50%); width:min(600px, 92vw); z-index:999990;
  height:var(--nav-tinggi); box-sizing:border-box; display:flex; align-items:center;
  background:rgba(255,255,255,.96); backdrop-filter:blur(10px); border-radius:999px; padding:0 8px;
  box-shadow:0 6px 24px rgba(40,90,150,.14); border:1px solid var(--line);}
.st-key-nav > div {width:100%;}
.st-key-nav [data-testid="stHorizontalBlock"] {flex-direction:row !important; flex-wrap:nowrap !important; gap:2px !important;}
.st-key-nav [data-testid="stColumn"], .st-key-nav [data-testid="column"] {min-width:0 !important; flex:1 1 0 !important;}
.st-key-nav button {border:0 !important; border-radius:999px !important; background:transparent !important; box-shadow:none !important;
  color:var(--mut) !important; font-weight:600; padding:.45rem .2rem !important; width:100%; min-height:0;}
.st-key-nav button:hover {color:var(--navy) !important; background:var(--mist) !important;}
.st-key-nav button[kind="primary"], .st-key-nav button[data-testid="stBaseButton-primary"] {background:var(--navy) !important; color:#fff !important;}
@media (max-width:520px){.st-key-nav button {font-size:13px !important; padding:.4rem 0 !important;} .st-key-nav p {font-size:13px !important;}}
.brand {position:fixed; top:11px; right:16px; z-index:999990; background:#fff; border:1px solid var(--line); border-radius:16px; padding:5px 9px;
  box-shadow:0 4px 14px rgba(40,90,150,.10); line-height:0;}
.brand img {height:46px; width:auto; display:block;}
/* layar sempit: menu pindah ke baris kedua supaya tidak menabrak tombol Beranda dan logo */
@media (max-width:920px){:root{--nav-atas:72px;} .brand img {height:38px;}}
/* hero (hanya di Ringkasan) */
.hero {position:relative; overflow:hidden; border-radius:32px; padding:44px 48px 40px; margin-bottom:26px;
  background:linear-gradient(135deg,#bddcf6 0%,#e3f0fb 55%,#ffffff 100%); box-shadow:0 14px 40px rgba(60,120,190,.12);}
.hero:after {content:""; position:absolute; right:-90px; top:-110px; width:420px; height:420px; border-radius:50%; background:rgba(255,255,255,.55);}
.hero > * {position:relative; z-index:1;}
.hero .eyebrow {font-size:12px; letter-spacing:.1em; text-transform:uppercase; color:var(--mid); font-weight:700;}
.hero h1 {font-size:42px; line-height:1.15; margin:6px 0 14px; max-width:640px; padding:0;}
.hero p {font-size:16.5px; line-height:1.65; max-width:620px; color:#36506f; margin:0 0 22px;}
.hero .chips {display:flex; gap:12px; flex-wrap:wrap;}
.hero .chip {background:rgba(255,255,255,.82); border:1px solid #fff; border-radius:18px; padding:12px 18px; min-width:120px;}
.hero .chip b {display:block; font-family:'Poppins'; font-size:26px; color:var(--navy); line-height:1.1;}
.hero .chip span {font-size:13px; color:var(--mut);}
.hero .art {position:absolute; right:44px; top:50%; transform:translateY(-50%); width:260px; height:260px;}
.hero .art img {width:100%; height:100%; display:block;}
@media (max-width:1100px){.hero .art{width:200px; height:200px; right:20px;}}
@media (max-width:900px){.hero{padding:30px 24px;} .hero h1{font-size:30px;} .hero .art{display:none;}}
/* judul halaman tab lain: ringkas */
.phead {margin:0 0 14px;} .phead .eyebrow {font-size:12px; letter-spacing:.1em; text-transform:uppercase; color:var(--mid); font-weight:700;}
.phead h2 {font-size:32px; margin:2px 0 4px; padding:0;} .phead p {color:var(--mut); margin:0; font-size:15.5px;}
@media (max-width:640px){.phead h2{font-size:26px;}}
/* filter */
div[role="radiogroup"] {gap:.3rem 1.1rem;}
[data-testid="stWidgetLabel"] p {font-weight:600; color:var(--ink);}
/* pilihan tahun (pil) dan slider pilihan: warna navy seperti widget lain */
button[data-variant="pills"] {border-radius:999px !important; border:1px solid var(--line) !important; background:#fff !important; color:var(--navy) !important; font-weight:600;}
button[data-variant="pills"][data-selected="true"] {background:var(--navy) !important; border-color:var(--navy) !important; color:#fff !important;}
[data-testid="stSelectSlider"] [role="slider"] {background-color:var(--navy) !important;}
[data-testid="stSelectSlider"] [data-testid="stSliderThumbValue"], [data-testid="stSelectSlider"] [data-testid="stThumbValue"] {color:var(--navy) !important;}
/* tombol */
div.stButton > button, div.stDownloadButton > button {border-radius:999px; border:1px solid var(--line); background:#fff; color:var(--navy); font-weight:600; padding:.45rem 1.1rem;}
div.stButton > button:hover, div.stDownloadButton > button:hover {border-color:var(--mid); color:var(--mid);}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {background:var(--navy); color:#fff; border-color:var(--navy);}
div.stButton > button[kind="primary"]:hover {background:var(--mid); border-color:var(--mid); color:#fff;}
.st-key-bagian div.stButton > button {border-radius:16px; padding:.8rem 1rem; font-size:15px; text-align:left;}
/* kartu */
div[data-testid="stPlotlyChart"] {background:#fff; border:1px solid var(--line); border-radius:22px; padding:10px 12px 14px; box-shadow:0 6px 22px rgba(60,120,190,.07);}
div[data-testid="stDataFrame"] {border:1px solid var(--line); border-radius:16px; overflow:hidden;}
.kpi {position:relative; background:#fff; border:1px solid var(--line); border-radius:22px; padding:18px 20px 16px 24px; height:100%; box-shadow:0 6px 22px rgba(60,120,190,.07); overflow:hidden;}
.kpi:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--baby);}
.kpi .l {font-size:13.5px; color:var(--mut); font-weight:700;}
.kpi .v {font-family:'Poppins'; font-size:30px; font-weight:600; color:var(--navy); font-variant-numeric:tabular-nums; margin:6px 0 2px; line-height:1.15;}
.kpi .v.sm {font-size:24px; padding-top:4px;}
.kpi .s {font-size:13.5px; color:var(--mut);}
.kpi .dl {display:inline-block; margin-top:6px; padding:2px 10px; border-radius:99px; font-size:13px; font-weight:700;}
.kpi .dl.naik {background:#fbe6e2; color:#b2493a;} .kpi .dl.turun {background:#dcf3f0; color:#1b7a73;} .kpi .dl.sama {background:#e9eff6; color:#56708f;}
.kpi.dark {background:var(--navy); border-color:var(--navy);} .kpi.dark:before {background:var(--baby);}
.kpi.dark .l, .kpi.dark .s {color:#bcd3ee;} .kpi.dark .v {color:#fff;}
.insight {background:#fff; border:1px solid var(--line); border-left:6px solid var(--baby); border-radius:22px; padding:18px 24px; margin:14px 0 12px; box-shadow:0 6px 22px rgba(60,120,190,.07);}
.insight h4 {font-size:16px; margin:0 0 8px;}
.insight p {font-size:15.5px; line-height:1.7; margin:0 0 8px; color:var(--ink);} .insight p:last-child {margin-bottom:0;}
.callout {border-left:6px solid var(--baby); background:#fff; border-radius:18px; padding:14px 20px; margin:4px 0 18px; font-size:15.5px; line-height:1.6; border:1px solid var(--line); border-left:6px solid var(--baby);}
.note {background:var(--mist); border-radius:14px; padding:11px 16px; font-size:14px; color:#38557a; margin:4px 0 8px;}
.formula {background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 18px; font-size:14px; line-height:1.7; margin:4px 0 8px;}
.formula code {background:var(--pale); color:var(--navy); padding:2px 6px; border-radius:6px;}
.lvl {margin:4px 0 8px;} .lvl .n {font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--mid); font-weight:700;}
.lvl h3 {margin:2px 0 2px; font-size:22px !important;} .lvl p {color:var(--mut); margin:0; font-size:14.5px;}
.pill {display:inline-block; padding:5px 14px; border-radius:999px; font-size:13px; font-weight:700;}
.tag {display:inline-block; padding:2px 10px; border-radius:99px; font-size:12px; font-weight:600;}
.sub {color:var(--mut); font-size:14.5px; margin:-4px 0 10px;}
.hint {color:var(--mut); font-size:13.5px; margin:6px 0 2px;}
/* drilldown: breadcrumb rapi */
.st-key-crumb [data-testid="stHorizontalBlock"] {flex-wrap:wrap !important; gap:.5rem !important; align-items:center;}
.st-key-crumb [data-testid="stColumn"], .st-key-crumb [data-testid="column"] {flex:0 0 auto !important; width:auto !important; min-width:0 !important;}
.st-key-crumb {margin-bottom:.4rem;}
[class*="st-key-pilih_"] {background:var(--mist); border-radius:16px; padding:12px 16px 4px; margin-top:8px;}
.rec {background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 20px; margin-bottom:12px; box-shadow:0 6px 22px rgba(60,120,190,.05);}
.rec .who {font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--mid); font-weight:700; margin-bottom:2px;}
.rec h4 {font-size:16px; margin:0 0 6px;} .rec p {margin:0 0 6px; font-size:15px; line-height:1.65;} .rec p:last-child {margin-bottom:0;}
.rec p.dasar {font-size:13.5px; color:var(--mut); border-top:1px dashed var(--line); padding-top:6px; margin-top:8px;}
</style>
"""

# logo di kotak utama = ilustrasi kartu topik ini di beranda
ILUSTRASI = Path(__file__).resolve().parents[4] / "assets" / "faktor_kemiskinan.svg"


def _ilustrasi():
    b64 = base64.b64encode(ILUSTRASI.read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="">'


def inject():
    """Satu blok CSS + logo melayang, dalam satu elemen saja."""
    logo = ""
    if LOGO.exists():
        b64 = base64.b64encode(LOGO.read_bytes()).decode()
        logo = f'<div class="brand"><img src="data:image/png;base64,{b64}" alt="Kominfo Jatim"></div>'
    st.markdown(CSS + logo, unsafe_allow_html=True)


def ke_atas():
    """Gulir ke atas setelah pindah halaman."""
    components.html("<script>const p=window.parent.document;(p.querySelector('[data-testid=\"stMain\"]')||p.querySelector('section.main')||p.documentElement).scrollTo(0,0);</script>", height=0)


def hero(judul, deskripsi, chips):
    cs = "".join(f'<div class="chip"><b>{a}</b><span>{b}</span></div>' for a, b in chips)
    st.markdown(f'<section class="hero"><div class="eyebrow">{EYEBROW}</div><h1>{judul}</h1><p>{deskripsi}</p>'
                f'<div class="chips">{cs}</div><div class="art">{_ilustrasi()}</div></section>', unsafe_allow_html=True)


def page_head(judul, sub):
    st.markdown(f'<div class="phead"><div class="eyebrow">{EYEBROW}</div><h2>{judul}</h2><p>{sub}</p></div>', unsafe_allow_html=True)


def kpi(label, nilai, sub="", cara="", dark=False, kecil=False, delta=None):
    """delta = (teks, arah) dengan arah 'naik' (persentase penduduk miskin naik, koral), 'turun' (persentase penduduk miskin turun, teal) atau 'sama' (tanpa panah)."""
    tip = f' title="{cara}"' if cara else ""
    badge = ""
    if delta:
        teks, arah = delta
        panah = {"naik": "↑ ", "turun": "↓ ", "sama": ""}[arah]
        badge = f'<div><span class="dl {arah}">{panah}{teks}</span></div>'
    s = f'<div class="s">{sub}</div>' if sub else ""
    st.markdown(f'<div class="kpi {"dark" if dark else ""}"{tip}><div class="l">{label}</div><div class="v {"sm" if kecil else ""}">{nilai}</div>'
                f'{s}{badge}</div>', unsafe_allow_html=True)


def callout(teks):
    st.markdown(f'<div class="callout">{teks}</div>', unsafe_allow_html=True)


def insight(judul, items):
    """items: daftar kalimat/paragraf. Pasangan (label, teks) dari kode lama tetap diterima, labelnya diabaikan."""
    paras = "".join(f"<p>{x[1] if isinstance(x, tuple) else x}</p>" for x in items)
    st.markdown(f'<div class="insight"><h4>{judul}</h4>{paras}</div>', unsafe_allow_html=True)


def note(teks):
    st.markdown(f'<div class="note">{teks}</div>', unsafe_allow_html=True)


def formula(html):
    st.markdown(f'<div class="formula">{html}</div>', unsafe_allow_html=True)


def rec(instansi, judul, paras, dasar=""):
    ps = "".join(f"<p>{x}</p>" for x in paras)
    ds = f'<p class="dasar">Dasar: {dasar}</p>' if dasar else ""
    st.markdown(f'<div class="rec"><div class="who">{instansi}</div><h4>{judul}</h4>{ps}{ds}</div>', unsafe_allow_html=True)


def level(n, nama, judul, petunjuk):
    st.markdown(f'<div class="lvl"><div class="n">Level {n} · {nama}</div><h3>{judul}</h3><p>{petunjuk}</p></div>', unsafe_allow_html=True)


def pills(items):
    """items: [(teks, bg, fg)] sebagai penanda kelompok."""
    st.markdown('<div class="chips2">' + "".join(f'<span class="pill" style="background:{b};color:{f}">{t}</span>' for t, b, f in items) + "</div>", unsafe_allow_html=True)


def tag(teks, bg="#dcebf8", fg="#1b3a6b"):
    return f'<span class="tag" style="background:{bg};color:{fg}">{teks}</span>'
