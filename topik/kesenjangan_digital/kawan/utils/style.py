"""CSS tema baby blue - cream - navy dan komponen HTML kecil."""
import base64
import html
from functools import lru_cache
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

NAVY, BLUE, CREAM = "#1f3556", "#a9d3f5", "#fdf1dc"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Inter:wght@400;500;600&display=swap');
html, body, [class*="css"], .stApp {font-family: Inter, sans-serif;}
h1,h2,h3,h4 {font-family: Poppins, sans-serif !important; color:#1f3556;}
.stApp {background: linear-gradient(135deg,#fff8ea 0%,#ffffff 45%,#dcecfb 100%) fixed;}
header[data-testid="stHeader"] {background: transparent;}
.block-container {max-width: 1100px; padding-top: 5.8rem; padding-bottom: 3rem;}
/* elemen pembantu (CSS, logo, menu fixed) tidak boleh memakan ruang/jarak di alur halaman */
[data-testid="stElementContainer"]:has(.kominfo), [data-testid="stElementContainer"]:has(> [data-testid="stMarkdown"] style),
[data-testid="stLayoutWrapper"]:has(> .st-key-nav), [data-testid="stVerticalBlockBorderWrapper"]:has(> .st-key-nav),
.element-container:has(.kominfo), .element-container:has(> [data-testid="stMarkdown"] style) {position:absolute !important; height:0 !important; width:0 !important; margin:0 !important; padding:0 !important; overflow:visible;}
div.stButton > button {border-radius: 999px; border: 1px solid #d6e6f6; background:#ffffffcc; color:#5b6f8e;
  font: 600 14px Poppins, sans-serif; padding:.55rem 1rem; transition:.25s; width:100%; box-shadow:0 4px 14px #a9d3f540;
  white-space:nowrap; overflow:hidden; text-overflow:ellipsis;}
div.stButton > button:hover {color:#1f3556; border-color:#e8c98f; background:#fffaf0;}
div.stButton > button[kind="primary"] {color:#fff; border:0; background:linear-gradient(120deg,#1f3556,#4a7bb7); box-shadow:0 8px 18px #1f355650;}

/* Menu atas: tetap di atas layar saat halaman di-scroll */
.st-key-nav {position: fixed; top: 14px; left: 50%; transform: translateX(-50%); z-index: 1000001;
  width: min(720px, calc(100vw - 2rem)); background:#ffffffee; backdrop-filter: blur(10px); border-radius:999px; padding:6px 10px;
  box-shadow:0 10px 30px #a9d3f55c, 0 0 0 1px #fff;}
.st-key-nav [data-testid="stHorizontalBlock"] {flex-wrap: nowrap !important; gap:.4rem;}
.st-key-nav [data-testid="stColumn"] {min-width: 0 !important;}
.st-key-nav div.stButton > button {border:0; box-shadow:none; background:transparent; padding:.5rem .4rem;}
.st-key-nav div.stButton > button:hover {background:#eaf3fc;}
.st-key-nav div.stButton > button[kind="primary"] {background:linear-gradient(120deg,#1f3556,#4a7bb7); box-shadow:0 6px 16px #1f355655;}

/* Logo Kominfo Jatim: pojok kanan atas, tetap terlihat saat di-scroll */
.kominfo {position: fixed; top: 14px; right: 18px; z-index: 1000001; display:flex; align-items:center;}
.kominfo img {height:52px; width:auto; display:block;}
@media (max-width: 1040px) {.st-key-nav {top:72px;} .block-container {padding-top:9rem;}}
@media (max-width: 640px) {
  .kominfo {top:14px; right:10px;} .kominfo img {height:42px;}
  .st-key-nav {width:calc(100vw - 1.4rem);}
  .st-key-nav div.stButton > button {font-size:11px; padding:.45rem .2rem;} .block-container {padding-top:8rem;}}

/* Tombol level drilldown: lebar dan jarak sama */
.st-key-bc [data-testid="stHorizontalBlock"] {display:grid !important; grid-template-columns:repeat(5, minmax(0,1fr)); gap:10px !important;}
.st-key-bc [data-testid="stColumn"] {width:100% !important; min-width:0 !important;}
/* pembungkus tooltip ikut selebar kolom, jadi jarak antar tombol level selalu sama */
.st-key-bc [data-testid="stColumn"] div {width:100% !important;}
.st-key-bc button div, .st-key-bc button p {justify-content:center !important; text-align:center !important;}
.st-key-bc div.stButton > button {width: 100% !important; height: 2.6rem; padding: .4rem .5rem;}
@media (max-width: 640px) {.st-key-bc [data-testid="stHorizontalBlock"] {gap: .3rem;} .st-key-bc div.stButton > button {font-size:10px; padding:.3rem .15rem;}}

div[data-testid="stPlotlyChart"] {background:#ffffffd9; border-radius:22px; padding:10px 12px; box-shadow:0 8px 24px #a9d3f540; overflow:hidden;}
.hero {position:relative; overflow:hidden; border-radius:28px; padding:34px; margin-bottom:18px;
  background:linear-gradient(120deg,#b9dcf8 0%,#e4eef8 50%,#fde8c4 100%); box-shadow:0 18px 40px #a9d3f55c;}
.hero:after {content:""; position:absolute; right:-70px; top:-70px; width:330px; height:330px; border-radius:50%; background:#ffffff66;}
.hero .top {display:flex; gap:22px; align-items:center; justify-content:space-between; position:relative; z-index:1;}
.hero .txt {flex:1 1 auto; min-width:0;}
.hero .logo {flex:0 0 auto; width:150px; display:flex; align-items:center; justify-content:center;}
.hero .logo img {width:100%; height:auto; display:block; filter:drop-shadow(0 12px 18px #1f355630);}
.hero h1 {font-size:clamp(26px,5vw,40px); margin:0 0 8px; color:#1f3556; line-height:1.15;}
.hero p {max-width:600px; color:#35507a; line-height:1.55; margin:0;}
.hero .st {display:flex; gap:12px; flex-wrap:wrap; margin-top:22px; position:relative; z-index:1;}
.hero .st div {background:#ffffff88; border:1px solid #fff; border-radius:18px; padding:12px 18px; min-width:150px;}
.hero .st b {font:700 26px Poppins; display:block; color:#1f3556;} .hero .st span {font-size:13px; color:#4a6389;}
@media (max-width: 640px) {.hero .top {flex-direction:column-reverse; align-items:flex-start;} .hero .logo {width:96px;}}
.kpi {position:relative; overflow:hidden; border-radius:20px; padding:18px 22px 16px 26px; height:100%; min-height:130px; display:flex; flex-direction:column;
  background:linear-gradient(180deg,#f3f8fe 0%,#ffffff 55%); border:1px solid #dbe8f6; color:#1f3556; box-shadow:0 6px 20px #4a7bb714;}
.kpi:before {content:""; position:absolute; left:0; top:0; bottom:0; width:6px; background:var(--ac,#8fc3ee);}
.kpi small {font-size:12.5px; font-weight:600; color:#5b7396; letter-spacing:.01em;}
.kpi b {font:700 26px Poppins; display:block; margin:6px 0 2px; line-height:1.2; color:#1f3556; word-break:normal !important; overflow-wrap:normal !important; hyphens:none !important;}
.kpi span {font-size:13px; color:#3f5a85;}
.k1 {--ac:#a9d3f5;} .k2 {--ac:#6fb0e6;} .k3 {--ac:#4a7bb7;} .k4 {--ac:#1f3556;}
.panel {background:#ffffffd9; border-radius:20px; padding:18px 22px 8px; margin:18px 0 18px; box-shadow:0 8px 24px #a9d3f540;}
.panel h4 {margin:0 0 12px; font-size:16px;}
.panel .g {display:grid; grid-template-columns:repeat(2, minmax(0,1fr)); gap:10px 26px;}
.panel .g div {font-size:13px; line-height:1.5; color:#34476b; padding-bottom:10px; border-bottom:1px solid #e6eff9;}
.panel .g b {color:#1f3556; display:block; margin-bottom:2px;}
@media (max-width: 640px) {.panel .g {grid-template-columns:1fr;}}
.card {background:#fff; border-radius:20px; padding:18px 22px; margin-bottom:14px; box-shadow:0 8px 24px #a9d3f540; border-left:5px solid #e8c98f;}
.card.b {border-left-color:#8fc3ee;} .card.n {border-left-color:#1f3556;} .card h4 {margin:0 0 8px; font-size:16px;}
.card p {margin:0; font-size:14px; line-height:1.55; color:#34476b;}
.card .line {font-size:13.5px; line-height:1.6; color:#34476b; margin:0 0 7px;}
.lbl {display:inline-block; padding:1px 9px; margin-right:7px; border-radius:99px; font:700 10.5px Poppins, sans-serif; letter-spacing:.04em; vertical-align:1px;}
.lbl.data {background:#d4e8fa; color:#1f3556;} .lbl.tafsir {background:#fdf1dc; color:#6b5427; box-shadow:inset 0 0 0 1px #e8c98f;}
.lbl.usul {background:#1f3556; color:#fff;}
.isec {display:flex; gap:14px; align-items:center; margin:34px 0 14px;}
.isec .no {flex:0 0 auto; width:40px; height:40px; border-radius:14px; display:grid; place-items:center; color:#fff;
  font:700 17px Poppins, sans-serif; background:linear-gradient(135deg,#1f3556,#4a7bb7); box-shadow:0 8px 18px #1f355540;}
.isec h3 {margin:0; font-size:21px; line-height:1.25;} .isec p {margin:2px 0 0; color:#5b6f8e; font-size:14px;}
.card .sub {margin:-2px 0 8px; font-size:12.5px; color:#6b7f9c; font-weight:600; letter-spacing:.02em;}
.chips {display:flex; flex-wrap:wrap; gap:8px; margin:2px 0 10px;}
.chip {display:inline-block; padding:4px 12px; border-radius:99px; font-size:12.5px; font-weight:600; background:#eaf3fc; color:#1f3556; box-shadow:inset 0 0 0 1px #d6e6f6;}
.chip.w {background:#fdf1dc; color:#6b5427; box-shadow:inset 0 0 0 1px #e8c98f;}
.note {background:#eaf3fc; border-radius:16px; padding:12px 16px; font-size:13px; line-height:1.55; color:#2b4468; margin:8px 0 14px;}
.tag {display:inline-block; padding:3px 12px; border-radius:99px; font-size:12px; font-weight:600;}
.lvl h3 {margin:6px 0 0; font-size:20px;} .lvl p {color:#5b6f8e; margin:2px 0 12px; font-size:14px;}
.rumus {background:#fff; border-radius:18px; padding:16px 20px; box-shadow:0 8px 24px #a9d3f540; font-size:13.5px; line-height:1.7; color:#34476b;}
.rumus code {background:#eaf3fc; color:#1f3556; padding:2px 7px; border-radius:8px; font-size:12.5px;}
div[data-testid="stMetric"] {background:#fff; border-radius:18px; padding:14px 18px; box-shadow:0 8px 24px #a9d3f540;}

/* Panel navigasi tetap (fixed) tidak boleh menutupi judul bagian saat halaman digulir atau dilompati: beri ruang atas sebesar tinggi panel */
html, [data-testid="stMain"], section.main {scroll-padding-top: 6.5rem;}
.st-key-kd .isec, .st-key-kd .lvl, .st-key-kd [data-testid="stHeading"], .st-key-kd h2, .st-key-kd h3 {scroll-margin-top: 6.5rem;}
@media (max-width: 640px) {html, [data-testid="stMain"], section.main {scroll-padding-top: 9.5rem;}
  .st-key-kd .isec, .st-key-kd .lvl, .st-key-kd [data-testid="stHeading"], .st-key-kd h2, .st-key-kd h3 {scroll-margin-top: 9.5rem;}}

/* Kartu metrik (What-If, Drilldown): nilai panjang ("Rendah → Rendah", "Infrastruktur & Ekosistem") dibungkus, tidak dipotong "..." */
.st-key-kd [data-testid="stMetricValue"] {font-size: 1.55rem; line-height: 1.25;}
.st-key-kd [data-testid="stMetricValue"] > div {white-space: normal !important; overflow: visible !important; text-overflow: clip !important; overflow-wrap: anywhere;}
.st-key-kd [data-testid="stMetricLabel"] p, .st-key-kd [data-testid="stMetricDelta"] > div {white-space: normal !important; overflow: visible !important; text-overflow: clip !important;}
.st-key-kd [data-testid="stMetricDelta"] {max-width: 100%;}

/* Catatan kecil (pengganti kalimat peringatan di paragraf) dan daftar poin rekomendasi */
.note.kecil {font-size:12.5px; padding:8px 14px; margin:6px 0 12px;}
.poin p {margin:0 0 8px; font-size:14px; line-height:1.55; color:#34476b;} .poin p b {color:#1f3556;}
</style>
"""

ASSETS = Path(__file__).resolve().parent.parent / "assets"


@lru_cache(maxsize=None)
def img_src(nama: str) -> str:
    """Gambar dari folder assets/ sebagai data-URI (supaya bisa dipakai di HTML)."""
    return "data:image/png;base64," + base64.b64encode((ASSETS / nama).read_bytes()).decode()


def inject():
    st.markdown(CSS, unsafe_allow_html=True)
    st.markdown(f'<div class="kominfo"><img src="{img_src("logo_kominfo.png")}" alt="Kominfo Jatim"></div>', unsafe_allow_html=True)


def scroll_top():
    """Gulir halaman ke atas (dipanggil setelah pindah menu)."""
    components.html("""<script>
    const d = window.parent.document;
    for (const s of ['[data-testid="stMain"]', 'section.main', '.main']) {
      const el = d.querySelector(s); if (el) el.scrollTo({top: 0, behavior: 'instant'});
    }
    window.parent.scrollTo(0, 0);
    </script>""", height=0)


def hero():
    st.markdown(f"""<div class="hero"><div class="top"><div class="txt"><h1>Kesenjangan Digital<br>Jawa Timur 2023–2025</h1>
<p>Pengelompokan (clustering) 38 kabupaten/kota berdasarkan empat pilar digital: infrastruktur, keterampilan,
pemberdayaan, dan pekerjaan. Untuk Komdigi dan Diskominfo Jatim.</p></div><div class="logo"><img src="{img_src('logo_hero.png')}" alt="Kesenjangan digital"></div></div>
<div class="st"><div><b>38</b><span>Kabupaten/Kota (29 kab, 9 kota)</span></div>
<div><b>4</b><span>Pilar digital</span></div><div><b>3</b><span>Cluster · 3 tahun</span></div></div></div>""", unsafe_allow_html=True)


def kpi(cls, judul, nilai, ket):
    fs = 26 if len(nilai) <= 8 else 21 if len(nilai) <= 14 else 17   # nilai panjang diperkecil agar tidak patah di tengah kata
    st.markdown(f'<div class="kpi {cls}"><small>{html.escape(judul)}</small><b style="font-size:{fs}px">{html.escape(nilai)}</b><span>{html.escape(ket)}</span></div>', unsafe_allow_html=True)


def panel_cara(items, judul="Cara menghitung setiap KPI"):
    """Panel lipat (klik untuk membuka). items = [(judul, penjelasan)]. Dipakai untuk 'Cara menghitung setiap KPI' dan 'Catatan membaca hasil'."""
    isi = "".join(f"<div><b>{html.escape(j)}</b>{html.escape(t)}</div>" for j, t in items)
    with st.expander(judul):
        st.markdown(f'<div class="panel" style="box-shadow:none;margin:0;padding:6px 4px 0"><div class="g">{isi}</div></div>', unsafe_allow_html=True)


def card(judul, isi, warna=""):
    st.markdown(f'<div class="card {warna}"><h4>{html.escape(judul)}</h4><p>{html.escape(isi)}</p></div>', unsafe_allow_html=True)


def insight_card(judul, teks, warna=""):
    """Kartu insight tanpa label. teks = satu kalimat/paragraf (str) atau daftar paragraf (list)."""
    paragraf = [teks] if isinstance(teks, str) else list(teks)
    isi = "".join(f'<p class="line">{html.escape(t)}</p>' for t in paragraf)
    h = f"<h4>{html.escape(judul)}</h4>" if judul else ""
    st.markdown(f'<div class="card {warna}">{h}{isi}</div>', unsafe_allow_html=True)


def poin(items, judul="", warna="b"):
    """Satu kartu berisi poin ringkas bernomor. items = [(judul singkat, isi 1-2 kalimat)]; teks di-escape."""
    isi = "".join(f"<p><b>{i}. {html.escape(j)}</b> {html.escape(t)}</p>" for i, (j, t) in enumerate(items, 1))
    h = f"<h4>{html.escape(judul)}</h4>" if judul else ""
    st.markdown(f'<div class="card {warna} poin">{h}{isi}</div>', unsafe_allow_html=True)


def bagian(no, judul, tanya=""):
    """Judul bagian halaman Insight: nomor di kotak biru, judul, dan satu kalimat pertanyaan yang dijawab bagian itu."""
    t = f"<p>{html.escape(tanya)}</p>" if tanya else ""
    st.markdown(f'<div class="isec"><div class="no">{no}</div><div><h3>{html.escape(judul)}</h3>{t}</div></div>', unsafe_allow_html=True)


def chips(daftar, warna=""):
    """Deretan label kecil (mis. nama wilayah). warna '' = biru muda, 'w' = krem."""
    if daftar:
        st.markdown('<div class="chips">' + "".join(f'<span class="chip {warna}">{html.escape(str(x))}</span>' for x in daftar) + "</div>", unsafe_allow_html=True)


def note(teks, kecil=False):
    st.markdown(f'<div class="note{" kecil" if kecil else ""}">{teks}</div>', unsafe_allow_html=True)


def tag(cluster, color):
    fg = "#fff" if cluster == "Tinggi" else "#1f3556"
    return f'<span class="tag" style="background:{color};color:{fg}">{cluster}</span>'


def legenda_cluster(jumlah: dict):
    """Legenda warna cluster untuk peta: Tinggi / Sedang / Rendah beserta jumlah wilayah."""
    from .data import CL, CL_COLOR
    isi = " ".join(tag(c, CL_COLOR[c]).replace("</span>", f" · {jumlah.get(c, 0)}</span>") for c in CL)
    st.markdown(f'<div style="margin:2px 0 6px">{isi}</div>', unsafe_allow_html=True)
