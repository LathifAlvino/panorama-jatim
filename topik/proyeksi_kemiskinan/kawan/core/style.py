"""Tampilan: baby blue, putih, dan navy (navy hanya sebagai aksen). Menu atas melayang dan tetap terlihat saat scroll."""
import base64
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

LOGO = Path(__file__).resolve().parent.parent / "assets" / "kominfo_logo.png"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Nunito+Sans:wght@400;500;600;700&display=swap');
:root{--navy:#3d2b72;--mid:#7e5fc4;--baby:#c3b1ee;--pale:#ece5fa;--mist:#f6f2fd;--line:#e7dff6;--ink:#2d2745;--mut:#756f98;}
html, body, [class*="css"], .stApp {font-family:'Nunito Sans', sans-serif; color:var(--ink);}
.stApp {background:linear-gradient(135deg,#f9f6fe 0%,#ffffff 42%,#eee8fb 100%); background-attachment:fixed;}
html, [data-testid="stMain"], section.main {scroll-padding-top:96px;}
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"], [data-testid="stDecoration"] {display:none !important;}
.block-container, [data-testid="stMainBlockContainer"] {max-width:1180px !important; padding:98px 1.2rem 3rem !important;}
h1,h2,h3,h4 {font-family:'Poppins', sans-serif !important; color:var(--navy); letter-spacing:-.01em; font-weight:600;}
h3 {font-size:20px !important; margin-top:.4rem;}
/* rapikan elemen utilitas agar tidak menambah celah flex di atas konten */
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(style):not(:has(p,h1,h2,h3,h4,span,section,img,div.kpi,div.hero,div.phead,div.insight,div.agency,div.callout,div.note,div.formula,div.lvl,div.chips2,div.nav-bg)),
[data-testid="stMainBlockContainer"] [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:has(iframe.stIFrame) {
  position:fixed !important; top:0; left:0; width:0 !important; height:0 !important; margin:0 !important; padding:0 !important; overflow:visible !important;
}
/* pembungkus menu, tombol Beranda, logo, dan latar dibuat 'tembus': kalau dibiarkan fixed, z-index isinya terkurung dan grafik menimpanya */
[data-testid="stLayoutWrapper"]:has(> .st-key-nav), [data-testid="stLayoutWrapper"]:has(> .st-key-kembali-kawan),
[data-testid="stElementContainer"]:has(.brand), [data-testid="stElementContainer"]:has(.nav-bg) {display:contents !important;}
/* latar solid di belakang menu atas agar konten scroll tidak tembus / tertutup */
.nav-bg {position:fixed; top:0; left:0; right:0; height:80px; z-index:999980; background:#f8f5fe; border-bottom:1px solid var(--line); box-shadow:0 4px 16px rgba(75,50,140,.06);}
/* menu atas: melayang, selalu terlihat dengan latar solid */
.st-key-nav {position:fixed !important; top:14px; left:50%; transform:translateX(-50%); width:min(600px, 92vw); z-index:999990;
  background:#ffffff !important; border-radius:999px; padding:6px 8px;
  box-shadow:0 6px 24px rgba(75,50,140,.14); border:1px solid var(--line);}
.st-key-nav [data-testid="stHorizontalBlock"] {flex-direction:row !important; flex-wrap:nowrap !important; gap:2px !important;}
.st-key-nav [data-testid="stColumn"], .st-key-nav [data-testid="column"] {min-width:0 !important; flex:1 1 0 !important;}
.st-key-nav button {border:0 !important; border-radius:999px !important; background:transparent !important; box-shadow:none !important;
  color:var(--mut) !important; font-weight:600; padding:.45rem .2rem !important; width:100%; min-height:0;}
.st-key-nav button:hover {color:var(--navy) !important; background:var(--mist) !important;}
.st-key-nav button[kind="primary"], .st-key-nav button[data-testid="stBaseButton-primary"] {background:var(--navy) !important; color:#fff !important;}
.brand {position:fixed; top:11px; right:16px; z-index:999990; background:#fff; border:1px solid var(--line); border-radius:16px; padding:5px 9px;
  box-shadow:0 4px 14px rgba(75,50,140,.10); line-height:0;}
.brand img {height:46px; width:auto; display:block;}
@media (max-width:920px){.brand img {height:38px;} .st-key-nav {top:72px !important;} .nav-bg {height:134px;}
  .block-container, [data-testid="stMainBlockContainer"] {padding-top:150px !important;}
  html, [data-testid="stMain"], section.main {scroll-padding-top:146px;}}
/* offset scroll untuk target navigasi/konten */
.hero, .phead, .st-key-crumb, .lvl, h2, h3, [data-testid="stElementContainer"] {scroll-margin-top:86px;}
/* hero */
.hero {position:relative; overflow:hidden; border-radius:32px; padding:34px 44px 32px; margin:0 0 22px;
  background:linear-gradient(135deg,#d5c8f3 0%,#ebe4fa 55%,#ffffff 100%); box-shadow:0 14px 40px rgba(95,65,165,.12);}
.hero:after {content:""; position:absolute; right:-90px; top:-110px; width:420px; height:420px; border-radius:50%; background:rgba(255,255,255,.55);}
.hero > * {position:relative; z-index:1;}
.hero .eyebrow {font-size:12px; letter-spacing:.1em; text-transform:uppercase; color:var(--mid); font-weight:700;}
.hero h1 {font-size:40px; line-height:1.15; margin:6px 0 12px; max-width:640px; padding:0;}
.hero p {font-size:16px; line-height:1.6; max-width:620px; color:#4a3f70; margin:0 0 18px;}
.hero .chips {display:flex; gap:12px; flex-wrap:wrap;}
.hero .chip {background:rgba(255,255,255,.88); border:1px solid #fff; border-radius:18px; padding:10px 16px; min-width:120px;}
.hero .chip.single {border-radius:999px; padding:8px 18px; font-weight:700; font-size:14px; color:var(--navy);}
.hero .chip b {display:block; font-family:'Poppins'; font-size:26px; color:var(--navy); line-height:1.1;}
.hero .chip span {font-size:13px; color:var(--mut);}
.hero .art {position:absolute; right:44px; top:50%; transform:translateY(-50%); width:230px; height:230px;}
.hero .art img {width:100%; height:100%; display:block;}
@media (max-width:1100px){.hero .art{width:190px; height:190px; right:20px;}}
@media (max-width:900px){.hero{padding:26px 22px;} .hero h1{font-size:30px;} .hero .art{display:none;}}
.phead {margin:0 0 18px; padding:4px 0 6px;}
.phead h2 {font-size:30px; margin:0 0 4px; padding:0; line-height:1.2;} .phead p {color:var(--mut); margin:0; font-size:15.5px; line-height:1.5;}
/* filter */
div[role="radiogroup"] {gap:.3rem 1.1rem;}
[data-testid="stWidgetLabel"] p {font-weight:600; color:var(--ink);}
/* tombol */
div.stButton > button, div.stDownloadButton > button {border-radius:999px; border:1px solid var(--line); background:#fff; color:var(--navy); font-weight:600; padding:.45rem 1.1rem;}
div.stButton > button:hover, div.stDownloadButton > button:hover {border-color:var(--mid); color:var(--mid);}
div.stButton > button[kind="primary"], div.stDownloadButton > button[kind="primary"] {background:var(--navy); color:#fff; border-color:var(--navy);}
div.stButton > button[kind="primary"]:hover {background:var(--mid); border-color:var(--mid); color:#fff;}
.st-key-bagian div.stButton > button {border-radius:16px; padding:.8rem 1rem; font-size:15px; text-align:left;}
/* breadcrumb drilldown: kolom sama lebar, tombol penuh, jarak seragam */
.st-key-crumb [data-testid="stHorizontalBlock"] {gap:10px !important; margin-bottom:6px;}
.st-key-crumb div.stButton {width:100%;}
.st-key-crumb div.stButton > button {width:100%; min-height:44px; padding:.35rem .6rem; white-space:nowrap; overflow:hidden;}
.st-key-crumb div.stButton > button p {overflow:hidden; text-overflow:ellipsis; white-space:nowrap; margin:0;}
.lvl {padding-top:10px;}
/* kartu & grafik: tanpa scrollbar internal */
[data-testid="stElementContainer"]:has(> div[data-testid="stPlotlyChart"]) {
  background:#fff; border:1px solid var(--line); border-radius:22px; padding:10px 12px;
  box-shadow:0 6px 22px rgba(95,65,165,.07); overflow:hidden;
}
div[data-testid="stPlotlyChart"] {background:transparent; border:0; border-radius:0; padding:0; box-shadow:none; height:auto !important; overflow:visible !important;}
div[data-testid="stPlotlyChart"] > div, div[data-testid="stPlotlyChart"] .js-plotly-plot, div[data-testid="stPlotlyChart"] .plot-container {overflow:visible !important;}
div[data-testid="stMetric"] {background:#fff; border:1px solid var(--line); border-radius:18px; padding:14px 18px; box-shadow:0 6px 22px rgba(95,65,165,.06);}
div[data-testid="stMetricValue"] {color:var(--navy); font-family:'Poppins'; font-variant-numeric:tabular-nums; white-space:normal !important; overflow:visible !important; text-overflow:clip !important;}
div[data-testid="stDataFrame"] {border:1px solid var(--line); border-radius:16px; overflow:hidden;}
.kpi {position:relative; background:#fff; border:1px solid var(--line); border-radius:22px; padding:18px 20px 16px 24px; height:100%; box-shadow:0 6px 22px rgba(95,65,165,.07); overflow:visible;}
.kpi:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; border-radius:22px 0 0 22px; background:var(--baby);}
.kpi .l {font-size:13.5px; color:var(--mut); font-weight:700;}
.kpi .v {white-space:nowrap; font-family:'Poppins'; font-size:28px; font-weight:600; color:var(--navy); font-variant-numeric:tabular-nums; margin:6px 0 2px; line-height:1.15;}
.kpi .v.sm {font-size:23px; padding-top:4px;}
.kpi .v .u {font-size:14.5px; font-weight:600; color:var(--mut); margin-left:4px;}
.kpi.dark .v .u {color:#d9ccf5;}
.kpi .s {font-size:13.5px; color:var(--mut); line-height:1.45;}
.kpi .delta {display:inline-flex; align-items:center; gap:4px; margin-top:6px; padding:3px 10px; border-radius:999px; font-size:13px; font-weight:700; font-variant-numeric:tabular-nums;}
.kpi .delta.baik {background:#dcfce7; color:#15803d;}
.kpi .delta.buruk {background:#fee2e2; color:#b91c1c;}
.kpi .delta.netral {background:#f1eff7; color:var(--mut);}
.kpi.dark {background:var(--navy); border-color:var(--navy);} .kpi.dark:before {background:var(--baby);}
.kpi.dark .l, .kpi.dark .s {color:#d9ccf5;} .kpi.dark .v {color:#fff;}
.insight {background:#fff; border:1px solid var(--line); border-left:6px solid var(--baby); border-radius:22px; padding:18px 24px; margin:20px 0 26px; box-shadow:0 6px 22px rgba(95,65,165,.07);}
.insight h4 {font-size:16px; margin:0 0 8px;}
.insight p {font-size:15.5px; line-height:1.7; margin:0 0 8px; color:var(--ink);} .insight p:last-child {margin-bottom:0;}
.agency {background:#fff; border:1px solid var(--line); border-radius:18px; padding:14px 20px; margin-bottom:12px;}
.agency h4 {font-size:15px; margin:0 0 4px; color:var(--mid);} .agency p {margin:0; font-size:15px; line-height:1.65;}
.callout {border-left:6px solid var(--baby); background:#fff; border-radius:18px; padding:14px 20px; margin:4px 0 18px; font-size:15.5px; line-height:1.6; border:1px solid var(--line); border-left:6px solid var(--baby);}
.note {background:var(--mist); border-radius:14px; padding:11px 16px; font-size:14px; color:#4b3b80; margin:8px 0 14px;}
.formula {background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 18px; font-size:14px; line-height:1.7; margin:8px 0 14px;}
.formula code {background:var(--pale); color:var(--navy); padding:2px 6px; border-radius:6px;}
.lvl {margin:4px 0 8px;} .lvl .n {font-size:12px; letter-spacing:.08em; text-transform:uppercase; color:var(--mid); font-weight:700;}
.lvl h3 {margin:2px 0 2px; font-size:22px !important;} .lvl p {color:var(--mut); margin:0; font-size:14.5px;}
.chips2 {display:flex; gap:8px; flex-wrap:wrap; margin:6px 0 10px;}
.pill {display:inline-block; padding:5px 14px; border-radius:999px; font-size:13px; font-weight:700;}
.tag {display:inline-block; padding:2px 10px; border-radius:99px; font-size:12px; font-weight:600;}
.sub {color:var(--mut); font-size:14.5px; margin:-4px 0 10px;}
[data-testid="stCaptionContainer"], [data-testid="stCaptionContainer"] p {overflow:visible !important; text-overflow:clip !important; white-space:normal !important;}
</style>
"""

# logo di kotak utama = ilustrasi kartu topik ini di beranda
ILUSTRASI = Path(__file__).resolve().parents[4] / "assets" / "proyeksi_kemiskinan.svg"


def _ilustrasi():
    b64 = base64.b64encode(ILUSTRASI.read_bytes()).decode()
    return f'<img src="data:image/svg+xml;base64,{b64}" alt="">'


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown('<div class="nav-bg"></div>', unsafe_allow_html=True)
    if LOGO.exists():
        b64 = base64.b64encode(LOGO.read_bytes()).decode()
        st.markdown(f'<div class="brand"><img src="data:image/png;base64,{b64}" alt="Kominfo Jatim"></div>', unsafe_allow_html=True)


def ke_atas():
    """Gulir ke atas setelah pindah halaman."""
    components.html(
        "<script>const p=window.parent.document;const s=p.querySelector('[data-testid=\"stMain\"]')||p.querySelector('section.main')||p.documentElement;if(s){s.scrollTo(0,0);setTimeout(()=>s.scrollTo(0,0),60);}</script>",
        height=0,
    )


def hero(judul, deskripsi, chips):
    cs = "".join(
        f'<div class="chip"><b>{c[0]}</b><span>{c[1]}</span></div>' if isinstance(c, tuple)
        else f'<div class="chip single">{c}</div>'
        for c in chips
    )
    st.markdown(f'<section class="hero"><div class="eyebrow">Kemiskinan · Proyeksi</div><h1>{judul}</h1><p>{deskripsi}</p>'
                f'<div class="chips">{cs}</div><div class="art">{_ilustrasi()}</div></section>', unsafe_allow_html=True)


def page_head(judul, sub):
    st.markdown(f'<div class="phead"><h2>{judul}</h2><p>{sub}</p></div>', unsafe_allow_html=True)


def kpi(label, nilai, sub="", cara="", dark=False, kecil=False, delta=None, delta_arah=None):
    """Kartu KPI; delta_arah in {'baik','buruk','netral'} menentukan warna hijau/merah & panah."""
    tip = f' title="{cara}"' if cara else ""
    d_html = ""
    if delta is not None:
        arah = delta_arah or "netral"
        panah = "↓ " if arah == "baik" and delta.startswith("−") else "↑ " if arah == "buruk" and delta.startswith("+") else ""
        if arah == "baik" and delta.startswith("+"):
            panah = "↑ "
        elif arah == "buruk" and delta.startswith("−"):
            panah = "↓ "
        d_html = f'<div class="delta {arah}">{panah}{delta}</div>'
    s_html = f'<div class="s">{sub}</div>' if sub else ""
    st.markdown(f'<div class="kpi {"dark" if dark else ""}"{tip}><div class="l">{label}</div><div class="v {"sm" if kecil else ""}">{nilai}</div>'
                f'{d_html}{s_html}</div>', unsafe_allow_html=True)


def callout(teks):
    st.markdown(f'<div class="callout">{teks}</div>', unsafe_allow_html=True)


def insight(judul, items):
    """items: daftar kalimat/paragraf. Pasangan (label, teks) dari kode lama tetap diterima, labelnya diabaikan."""
    paras = "".join(f"<p>{x[1] if isinstance(x, tuple) else x}</p>" for x in items)
    st.markdown(f'<div class="insight"><h4>{judul}</h4>{paras}</div>', unsafe_allow_html=True)


def agency(nama, teks):
    st.markdown(f'<div class="agency"><h4>{nama}</h4><p>{teks}</p></div>', unsafe_allow_html=True)


def note(teks):
    st.markdown(f'<div class="note">{teks}</div>', unsafe_allow_html=True)


def formula(html):
    st.markdown(f'<div class="formula">{html}</div>', unsafe_allow_html=True)


def level(n, judul, petunjuk):
    st.markdown(f'<div class="lvl"><div class="n">Level {n}</div><h3>{judul}</h3><p>{petunjuk}</p></div>', unsafe_allow_html=True)


def pills(items):
    """items: [(teks, bg, fg)] sebagai penanda kelompok."""
    st.markdown('<div class="chips2">' + "".join(f'<span class="pill" style="background:{b};color:{f}">{t}</span>' for t, b, f in items) + "</div>", unsafe_allow_html=True)


def tag(teks, bg="#ece5fa", fg="#3d2b72"):
    return f'<span class="tag" style="background:{bg};color:{fg}">{teks}</span>'
