"""Gaya dashboard Kesehatan - Lansia di Panorama.

Dashboard tim Lansia memakai tema ungu-indigo dan font Nunito. Di Panorama tampilannya diselaraskan: warna, font, kartu, dan kerangka
halaman mengikuti core.theme / core.topik_ui. Yang ada di sini hanya komponen khusus topik ini (kartu insight, catatan, kotak rumus,
profil wilayah, pengalih halaman) dan pembantu grafik. Angka, teks, dan isi dashboard tidak diubah.
"""
import streamlit as st

from core.grafik import terang
from core.theme import AKSEN, AKSEN_MUDA, GARIS, TEKS_DASH, TEKS_REDUP, seksi
from core.ui import html, kepala_kartu, skala_kpi

# Palet grafik: seri utama teal Panorama; makna warna (merah = tinggi, kuning = sedang, biru = rendah) tetap seperti dashboard tim.
PAL = {"deep": "#0B7A6B", "teal": AKSEN, "warm": "#F2B84B", "terra": "#E0705A", "steel": "#4A9FD0", "gray": "#8A97A6", "ink": TEKS_DASH, "muted": TEKS_REDUP}
SEQ = [PAL["teal"], PAL["warm"], PAL["steel"], PAL["terra"], "#B392E8", "#4CB59A", PAL["gray"], "#E0B000"]
TIPE_COLOR = {"Kabupaten": PAL["teal"], "Kota": PAL["warm"], "Provinsi": PAL["gray"]}
LVCOL = {"Rendah": PAL["steel"], "Sedang": PAL["warm"], "Tinggi": PAL["terra"]}

_CSS = """
<style>
/* ===== pengalih halaman (Ringkasan | Drill Down | What If | Insight | Data): kapsul kaca di bar atas, seperti menu topik lain ===== */
.st-key-ls-views { display: flex; justify-content: flex-end; }
.st-key-ls-views [data-testid="stElementContainer"], .st-key-ls-views [data-testid="stButtonGroup"] { width: auto !important; }
.st-key-ls-views [data-testid="stButtonGroup"] { justify-content: flex-end; }
.st-key-ls-views [data-testid="stButtonGroup"] > div, .st-key-ls-views [role="radiogroup"] { display: inline-flex !important; flex-wrap: wrap; gap: 2px; padding: 5px;
  border-radius: 999px; background: rgba(255,255,255,.62); backdrop-filter: blur(16px) saturate(1.3); -webkit-backdrop-filter: blur(16px) saturate(1.3);
  border: 1px solid rgba(255,255,255,.85); box-shadow: 0 12px 26px -18px rgba(20,60,70,.5); width: auto !important; max-width: none !important; }
.st-key-ls-views button[data-variant="segmented_control"] { flex: 0 0 auto; border: 0 !important; border-radius: 999px; background: transparent; min-height: 0; padding: 8px 16px;
  color: __TEKS__; font-size: 13.5px; font-weight: 500; transition: background .25s ease, color .25s ease; }
.st-key-ls-views button[data-variant="segmented_control"] * { overflow: visible !important; text-overflow: clip !important; white-space: nowrap !important; max-width: none !important; }
.st-key-ls-views button[data-variant="segmented_control"] p { font-size: 13.5px; font-weight: 500; }
.st-key-ls-views button[data-variant="segmented_control"]:hover { background: rgba(15,157,138,.16); color: __TEKS__; }
.st-key-ls-views button[data-variant="segmented_control"][data-selected="true"] { background: #14213D; color: #fff; box-shadow: none; }
.st-key-ls-views button[data-variant="segmented_control"][data-selected="true"] p, .st-key-ls-views button[data-variant="segmented_control"][data-selected="true"] span { color: #fff !important; }
@media (max-width: 900px) { .st-key-ls-views { justify-content: flex-start; } .st-key-ls-views button[data-variant="segmented_control"] { padding: 7px 12px; } }

/* baris kartu angka: jarak 16px seperti baris kartu kecil lain, dan tetap sebaris di layar lebar */
[data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]:has(.kpi) { gap: 16px; }
@media (min-width: 900px) { [data-testid="stMainBlockContainer"] > [data-testid="stVerticalBlock"] > [data-testid="stLayoutWrapper"] > [data-testid="stHorizontalBlock"]:has(.kpi) { flex-wrap: nowrap; } }

/* ===== kartu angka: kerangka .kpi Panorama, ikon dan penanda naik/turun berwarna menurut makna (merah = buruk, hijau = baik) ===== */
.kpi[class*="k-"] .kpi-btn { font-size: 15px; }
.kpi.k-red .kpi-btn { background: rgba(224,112,90,.16); color: #C2410C; }
.kpi.k-green .kpi-btn { background: rgba(15,157,138,.14); color: #0F7B6C; }
.kpi.k-orange .kpi-btn { background: rgba(232,169,31,.2); color: #B7791F; }
.kpi.k-blue .kpi-btn { background: rgba(74,159,208,.16); color: #2B7BA8; }
.kpi.putih[class*="k-"] .kpi-btn { background: rgba(255,255,255,.26); color: #fff; }
.kpi[class*="k-"]:hover .kpi-btn { transform: scale(1.1); }
.chip.baik { background: rgba(15,157,138,.13); color: #0F7B6C; }
.chip.buruk { background: rgba(234,88,12,.13); color: #C2410C; }
.chip.netral { background: rgba(91,124,119,.13); color: __REDUP__; }
.kpi.putih .chip.baik, .kpi.putih .chip.buruk, .kpi.putih .chip.netral { background: rgba(255,255,255,.26); color: #fff; }

/* ===== kartu insight ===== */
.icards { display: grid; grid-template-columns: repeat(auto-fit, minmax(290px, 1fr)); gap: 14px; margin: 4px 0 12px; }
.icard { display: flex; gap: 12px; align-items: flex-start; padding: 14px 16px; border-radius: 18px; background: var(--bg); border: 1px solid var(--bd); }
.icard .ic { flex: none; width: 38px; height: 38px; border-radius: 12px; display: grid; place-items: center; background: var(--ac); color: #fff; font-size: 15px; }
.icard .tg { font-size: 11px; font-weight: 700; letter-spacing: .08em; text-transform: uppercase; color: var(--ac); }
.icard p { margin: 2px 0 0; font-size: 13.5px; line-height: 1.55; color: __TEKS__; }
.icard.warn { --bg: #FFF4E5; --bd: #F7DEB5; --ac: #E8891F; }
.icard.good { --bg: #E9F7F3; --bd: #CBEAE2; --ac: #0F9D8A; }
.icard.info { --bg: #EEF5FB; --bd: #D3E4F2; --ac: #4A9FD0; }

/* ===== catatan, sumber, rumus, profil wilayah ===== */
.note { border-left: 4px solid __AKSEN__; background: #EAF6F3; border-radius: 0 12px 12px 0; padding: 10px 14px; font-size: 13px; line-height: 1.55; margin: 8px 0; color: __TEKS__; }
.note.warn { border-left-color: #E8891F; background: #FFF4E5; }
.src { font-size: 12px; color: __REDUP__; margin-top: 12px; padding-top: 8px; border-top: 1px dashed __GARIS__; line-height: 1.5; }
.src b { color: __TEKS__; font-weight: 600; }
.fx { background: #EAF6F3; border: 1px solid __GARIS__; border-radius: 14px; padding: 10px 14px; margin: 6px 0 14px; font-size: 13.5px; line-height: 1.65; }
.fx .eq { font-weight: 600; font-variant-numeric: tabular-nums; }
.pstrip { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 10px; margin: 4px 0 14px; }
.pstrip > div { background: #EAF6F3; border: 1px solid __GARIS__; border-radius: 14px; padding: 10px 14px; }
.pstrip .l { font-size: 12px; color: __REDUP__; } .pstrip .v { font-size: 18px; font-weight: 600; font-family: 'Poppins', sans-serif; } .pstrip .s { font-size: 12px; color: __REDUP__; }
.ls-chip { display: inline-block; background: __AKSEN_MUDA__; color: #0B7A6B; border-radius: 999px; padding: 2px 12px; font-size: 12.5px; margin-right: 6px; font-weight: 600; }
.ls-filter-aktif { font-size: 13px; color: __REDUP__; }
.dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 6px; }
.lv { display: flex; align-items: center; gap: 8px; font-size: 14px; margin: 4px 0; } .lv i { width: 14px; height: 14px; border-radius: 4px; display: inline-block; }
.rec h4 { margin: 16px 0 4px; font-size: 16px; font-family: 'Poppins', sans-serif; font-weight: 600; } .rec ul { margin: 2px 0 4px 18px; padding: 0; font-size: 14px; line-height: 1.65; }
.ls-daftar { margin: 4px 0 10px 18px; padding: 0; font-size: 13.5px; line-height: 1.65; }

/* ===== tombol dan peta ===== */
div[class*="st-key-card-"] .stButton > button, div[class*="st-key-card-"] .stDownloadButton > button { border-radius: 999px; font-weight: 500; font-size: 13px; }
div[class*="st-key-card-ls-wi-skenario"] button { height: auto; min-height: 38px; padding: 6px 10px; }
div[class*="st-key-card-ls-wi-skenario"] button p { white-space: normal; line-height: 1.25; text-align: center; }
div[class*="st-key-ls_map"] .nsewdrag { cursor: pointer !important; }
</style>
"""


def pasang():
    """Pasang CSS khusus topik ini (setelah tema_topik)."""
    html(_CSS.replace("__TEKS__", TEKS_DASH).replace("__REDUP__", TEKS_REDUP).replace("__GARIS__", GARIS)
         .replace("__AKSEN_MUDA__", AKSEN_MUDA).replace("__AKSEN__", AKSEN))


def kartu(nama: str):
    """Kartu putih agak tembus ala Panorama (container ber-key card-...), nama harus unik di satu halaman."""
    return st.container(key=f"card-ls-{nama}")


def card_title(title, sub=""):
    kepala_kartu(title, sub)


def sec(title, small=""):
    seksi(title, small)


def chips(items):
    html('<div class="ls-filter-aktif">Filter aktif: ' + "".join(f'<span class="ls-chip">{i}</span>' for i in items) + "</div>")


def num(x, dec=2):
    if x is None or x != x:
        return "-"
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def kpi(col, label, value, sub="", color="blue", icon="●", delta=None, worse_up=True, putih=False):
    """Kartu angka bergaya Panorama. delta = selisih (poin); worse_up True bila kenaikan berarti memburuk, False bila membaik, None bila netral."""
    chip = ""
    if delta is not None and delta == delta:
        cls = "netral" if (abs(delta) < 1e-9 or worse_up is None) else ("buruk" if (delta > 0) == worse_up else "baik")
        arrow = "▲" if delta > 0 else ("▼" if delta < 0 else "■")
        chip = f'<span class="chip {cls}">{arrow} {num(abs(delta))} poin</span>'
    n, kls = skala_kpi(value)
    col.markdown(f'<div class="kpi k-{color}{" putih" if putih else ""}"><div class="kpi-top"><span>{label}</span><span class="kpi-btn">{icon}</span></div>'
                 f'<div><div class="kpi-val" style="--n:{n}"><span class="v {kls}">{value}</span>{chip}</div><div class="kpi-sub">{sub}</div></div></div>',
                 unsafe_allow_html=True)


def cards(items):
    """items: [(tag, kelas, ikon, teks)] -> grid kartu insight (kelas: warn, good, info)."""
    h = "".join(f'<div class="icard {k}"><span class="ic">{i}</span><div><div class="tg">{t}</div><p>{x}</p></div></div>' for t, k, i, x in items)
    html(f'<div class="icards">{h}</div>')


def src(teks):
    html(f'<div class="src">{teks}</div>')


def notes(msgs, warn=True):
    for m in msgs:
        html(f'<div class="note{" warn" if warn else ""}">{m}</div>')


def style(fig, height=None):
    terang(fig, height)
    fig.update_layout(margin=dict(l=10, r=10, t=40, b=10), legend=dict(orientation="h", y=1.1, x=0, title_text=""))
    fig.update_xaxes(fixedrange=True)   # fixedrange + dragmode pan: grafik diam, tidak bisa zoom/geser
    fig.update_yaxes(fixedrange=True)
    fig.update_layout(dragmode="pan")
    return fig


def show(fig, key, height=None, select=False):
    """Tampilkan grafik Plotly; select=True mengembalikan event klik (untuk drill-down)."""
    fig = style(fig, height)
    if select:   # select=True -> event klik; select=fungsi -> dipanggil sebelum rerun (boleh mengubah state widget lain)
        return st.plotly_chart(fig, width="stretch", key=key, on_select=select if callable(select) else "rerun", selection_mode="points", config={"displayModeBar": False, "scrollZoom": False})
    st.plotly_chart(fig, width="stretch", key=key, config={"displayModeBar": False, "scrollZoom": False})


def export_df(df, name, label="Unduh data (CSV)"):
    st.download_button(label, df.to_csv(index=False).encode("utf-8"), f"{name}.csv", "text/csv", key=f"ls_dl_{name}")
