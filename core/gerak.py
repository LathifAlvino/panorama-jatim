"""
Lapisan gerak dan interaksi Panorama: bikin semua yang bisa ditekan terasa hidup.
  - Kartu topik: miring 3D mengikuti kursor, kilau cahaya, tombol panah muncul, ilustrasi melayang pelan
  - Efek riak (ripple) saat menekan kartu, tombol, dan menu
  - Kartu KPI dan grafik: cahaya mengikuti kursor; angka menghitung naik saat muncul
  - Bar progres scroll di atas layar, bar loading saat data dihitung, tombol "ke atas"
  - Menu kapsul menandai bagian yang sedang dibaca (scrollspy)
  - Filter, slider, tombol, dan expander ikut lebih nyaman (hover, tekan, fokus)
Dipanggil otomatis dari core/theme.py. Semua animasi mati bila perangkat meminta reduced-motion.
"""
import re

import streamlit as st
import streamlit.components.v1 as components


def _rgb(hex_warna: str) -> str:
    h = hex_warna.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))

_CSS = """
<style>
@keyframes riak { from { transform: scale(0); opacity: .32; } to { transform: scale(1); opacity: 0; } }
@keyframes melayang { 0%, 100% { translate: 0 0; } 50% { translate: 0 -9px; } }
@keyframes kilau { from { transform: translateX(-130%) skewX(-18deg); } to { transform: translateX(330%) skewX(-18deg); } }
@keyframes geser { from { background-position: 0 0; } to { background-position: 200% 0; } }
@keyframes masuk { from { opacity: 0; } to { opacity: 1; } }

html { scroll-behavior: smooth; scroll-padding-top: 90px; }
[data-testid="stMainBlockContainer"] { animation: masuk .55s ease both; }
::selection { background: rgba(__AKSEN__, .28); }
:focus-visible { outline: 3px solid rgba(__AKSEN__, .55) !important; outline-offset: 3px; border-radius: 10px; }
div:has(> .st-key-js-gerak) { position: absolute; width: 0; height: 0; margin: 0; overflow: hidden; }
.ripple { position: absolute; border-radius: 50%; background: currentColor; pointer-events: none; transform: scale(0);
  animation: riak .65s cubic-bezier(.2,.7,.3,1) forwards; z-index: 30; }

/* bar progres scroll + bar loading */
#pano-progres { position: fixed; top: 0; left: 0; height: 3px; width: 100%; transform-origin: 0 50%; transform: scaleX(0); z-index: 1200;
  background: linear-gradient(90deg, #0F9D8A, #5BA8F0, #EF6B50); pointer-events: none; }
.stApp::before { content: ""; position: fixed; top: 0; left: 0; right: 0; height: 4px; z-index: 1300; pointer-events: none; opacity: 0;
  background: linear-gradient(90deg, transparent 0, rgba(__AKSEN__, .95) 25%, #5BA8F0 50%, rgba(__AKSEN__, .95) 75%, transparent 100%);
  background-size: 200% 100%; transition: opacity .25s ease; }
.stApp[data-test-script-state="running"]::before { opacity: 1; animation: geser 1s linear infinite; }

/* tombol ke atas */
#pano-atas { position: fixed; right: 26px; bottom: 26px; width: 48px; height: 48px; border-radius: 50%; border: 0; cursor: pointer; z-index: 1100;
  display: grid; place-items: center; color: #fff; background: linear-gradient(145deg, #0F9D8A, #17B7A0);
  box-shadow: 0 14px 26px -10px rgba(15,157,138,.7); opacity: 0; transform: translateY(18px) scale(.8); pointer-events: none;
  transition: opacity .3s ease, transform .35s cubic-bezier(.2,.9,.25,1.3), box-shadow .3s ease; }
#pano-atas svg { width: 22px; height: 22px; fill: none; stroke: currentColor; stroke-width: 2.6; stroke-linecap: round; stroke-linejoin: round; transition: transform .3s ease; }
#pano-atas.tampil { opacity: 1; transform: none; pointer-events: auto; }
#pano-atas:hover { transform: translateY(-4px) scale(1.06); box-shadow: 0 20px 30px -10px rgba(15,157,138,.8); }
#pano-atas:hover svg { transform: translateY(-2px); }
#pano-atas:active { transform: scale(.92); transition-duration: .1s; }

/* kartu topik di beranda */
div[class*="st-key-tile-"] { cursor: pointer; perspective: 1000px; }
.tile { --mx: 50%; --my: 50%; --rx: 0deg; --ry: 0deg; }
div[class*="st-key-tile-"]:hover .tile { will-change: transform; }
.tile::before { content: ""; position: absolute; inset: 0; z-index: 3; pointer-events: none; opacity: 0; transition: opacity .35s ease;
  background: radial-gradient(260px circle at var(--mx) var(--my), rgba(255,255,255,.42), transparent 62%); }
.tile::after { content: "↗"; position: absolute; left: 20px; top: 18px; z-index: 4; width: 42px; height: 42px; border-radius: 50%; display: grid; place-items: center;
  font-size: 20px; font-weight: 600; background: rgba(255,255,255,.92); color: #1F2540; box-shadow: 0 10px 18px -8px rgba(20,28,60,.45);
  opacity: 0; transform: translate(-10px, 10px) scale(.6); transition: opacity .3s ease, transform .4s cubic-bezier(.2,.9,.25,1.4); }
.tile.terkunci::after { display: none; }
.tile-img { animation: none; }   /* melayang hanya saat kartu disorot: animasi tanpa henti di 8 kartu membuat scroll berat */
div[class*="st-key-tile-"]:hover .tile-img { animation: melayang 3.4s ease-in-out infinite; }
div[class*="st-key-tile-"]:hover .tile {
  transform: perspective(1000px) translateY(-10px) scale(1.035) rotateX(var(--rx)) rotateY(var(--ry));
  transition: transform .18s ease-out, box-shadow .45s ease; }
div[class*="st-key-tile-"]:hover .tile::before { opacity: 1; }
div[class*="st-key-tile-"]:hover .tile::after { opacity: 1; transform: none; }
div[class*="st-key-tile-"]:hover .tile-text { transform: translateY(-3px); }
.tile-text { transition: transform .4s cubic-bezier(.2,.9,.25,1.2); }
div[class*="st-key-tile-"]:active .tile { transform: perspective(1000px) translateY(-2px) scale(.972); transition-duration: .1s; }
div[class*="st-key-tile-"]:active .tile::after { transform: scale(.9); }

/* kartu angka dan kartu grafik: cahaya mengikuti kursor */
.kpi, .ctile, div[class*="st-key-card-"] { --mx: 50%; --my: 50%; position: relative; }
.kpi::before, .ctile::before, div[class*="st-key-card-"]::before { content: ""; position: absolute; inset: 0; border-radius: inherit; pointer-events: none; z-index: 0;
  opacity: 0; transition: opacity .35s ease; background: radial-gradient(320px circle at var(--mx) var(--my), rgba(__AKSEN__, .10), transparent 65%); }
.kpi:hover::before, .ctile:hover::before, div[class*="st-key-card-"]:hover::before { opacity: 1; }
.kpi:active { transform: translateY(-2px) scale(.985); transition-duration: .1s; }
.sampul-angka, .sampul-chip, .stat, .fitur, .step { transition: transform .35s cubic-bezier(.2,.9,.25,1.2), background .3s ease, box-shadow .35s ease; }
.sampul-angka:hover { transform: translateY(-5px) scale(1.03); background: rgba(255,255,255,.32); }
.sampul-chip:hover { transform: translateY(-2px) scale(1.06); background: rgba(255,255,255,.4); }
.sampul-img { animation: melayang 6s ease-in-out infinite; }
.sampul-img { transition: filter .4s ease; }
.sampul:hover .sampul-img { filter: drop-shadow(0 22px 18px rgba(20,28,60,.35)); }
.step:hover { transform: translateY(-5px); }

/* menu kapsul + scrollspy */
.kapsul a { position: relative; overflow: hidden; transition: background .3s ease, color .3s ease, transform .25s cubic-bezier(.2,.9,.25,1.3); }
.kapsul a:hover { transform: translateY(-1px); }
.kapsul a:active { transform: scale(.94); }
.kapsul a:first-child:not(.aktif) { background: transparent; color: __TEKS__ !important; }
.kapsul a:first-child:not(.aktif):hover { background: rgba(__AKSEN__, .16); }
.kapsul a.aktif, .kapsul a.aktif:hover { background: #14213D; color: #fff !important; box-shadow: 0 8px 16px -8px rgba(20,33,61,.7); }

/* tombol, filter, slider, expander bawaan Streamlit */
[data-testid="stBaseButton-secondary"], [data-testid="stBaseButton-primary"], [data-testid="stBaseButton-secondaryFormSubmit"], [data-testid="stPopover"] button {
  position: relative; overflow: hidden; border-radius: 12px;
  transition: transform .25s cubic-bezier(.2,.9,.25,1.3), box-shadow .3s ease, border-color .25s ease, background .25s ease; }
[data-testid="stBaseButton-secondary"]:hover, [data-testid="stBaseButton-primary"]:hover, [data-testid="stPopover"] button:hover {
  transform: translateY(-2px); box-shadow: 0 12px 20px -12px rgba(__AKSEN__, .75); }
[data-testid="stBaseButton-secondary"]:active, [data-testid="stBaseButton-primary"]:active, [data-testid="stPopover"] button:active { transform: scale(.95); box-shadow: none; transition-duration: .08s; }
[data-testid="stBaseButton-primary"] { background-image: linear-gradient(135deg, __AKSEN__, #17B7A0); border: 0; }
div[data-baseweb="select"] > div, div[data-baseweb="input"] > div { transition: border-color .25s ease, box-shadow .3s ease, transform .25s ease; cursor: pointer; }
div[data-baseweb="select"]:hover > div { border-color: rgba(__AKSEN__, .85); transform: translateY(-1px); }
div[data-baseweb="select"]:focus-within > div, div[data-baseweb="input"]:focus-within > div { border-color: __AKSEN__; box-shadow: 0 0 0 4px rgba(__AKSEN__, .22); }
div[data-baseweb="popover"] li { transition: background .2s ease, padding-left .25s ease; }
div[data-baseweb="popover"] li:hover { padding-left: 22px; }
[data-baseweb="tag"] { border-radius: 999px; transition: transform .25s cubic-bezier(.2,.9,.25,1.4); }
[data-baseweb="tag"]:hover { transform: scale(1.06); }
[data-testid="stSlider"] [role="slider"] { transition: transform .25s cubic-bezier(.2,.9,.25,1.5), box-shadow .3s ease; }
[data-testid="stSlider"] [role="slider"]:hover { transform: scale(1.3); box-shadow: 0 0 0 8px rgba(__AKSEN__, .2); }
[data-testid="stSlider"] [role="slider"]:active { transform: scale(1.12); box-shadow: 0 0 0 12px rgba(__AKSEN__, .28); }
[data-testid="stExpander"] { transition: border-color .3s ease, box-shadow .35s ease; }
[data-testid="stExpander"]:hover { box-shadow: 0 12px 22px -16px rgba(__AKSEN__, .6); }
[data-testid="stExpander"] summary { transition: background .25s ease, padding-left .3s ease; border-radius: 12px; }
[data-testid="stExpander"] summary:hover { background: rgba(__AKSEN__, .1); padding-left: 1.1rem; }
[data-testid="stExpanderDetails"] { animation: masuk .4s ease both; }
.btn { position: relative; overflow: hidden; }
.btn:active { transform: scale(.95); transition-duration: .08s; }
table.tbl tbody tr { transition: background .25s ease, transform .25s ease; }
table.tbl tbody tr:hover { transform: translateX(3px); }


/* selama halaman digulir, kartu/grafik tidak menerima hover: tanpa ini tiap kartu yang lewat di bawah kursor memicu animasi sorot, dan scroll tersendat */
body.lagi-scroll div[class*="st-key-tile-"], body.lagi-scroll .stat, body.lagi-scroll .fitur, body.lagi-scroll .step, body.lagi-scroll .alur,
body.lagi-scroll .kpi, body.lagi-scroll .ctile, body.lagi-scroll div[class*="st-key-card-"], body.lagi-scroll .sampul-angka, body.lagi-scroll .sampul-chip,
body.lagi-scroll [data-testid="stPlotlyChart"], body.lagi-scroll table.tbl { pointer-events: none !important; }
@media (hover: none) { .tile::before { display: none; } }
@media (prefers-reduced-motion: reduce) { #pano-progres, #pano-atas, .ripple { display: none !important; } .tile-img, .sampul-img { animation: none !important; } }
</style>
"""

_JS = """
<script>
(function () {
  const P = window.parent, doc = P.document;
  if (P.__panoGerak) { try { P.__panoGerak(); } catch (e) {} }
  const kurang = P.matchMedia('(prefers-reduced-motion: reduce)').matches;
  const main = doc.querySelector('[data-testid="stMain"]');
  if (!main) return;
  const bersih = [];
  const on = (t, e, f, o) => { t.addEventListener(e, f, o); bersih.push(() => t.removeEventListener(e, f, o)); };

  /* ---------- bar progres scroll + tombol ke atas ---------- */
  let bar = doc.getElementById('pano-progres');
  if (!bar) { bar = doc.createElement('div'); bar.id = 'pano-progres'; doc.body.appendChild(bar); }
  let atas = doc.getElementById('pano-atas');
  if (!atas) {
    atas = doc.createElement('button'); atas.id = 'pano-atas'; atas.type = 'button'; atas.setAttribute('aria-label', 'Kembali ke atas');
    atas.innerHTML = '<svg viewBox="0 0 24 24"><path d="M12 19V5M5 12l7-7 7 7"/></svg>'; doc.body.appendChild(atas);
  }
  const keAtas = () => main.scrollTo({ top: 0, behavior: 'smooth' });
  on(atas, 'click', keAtas);

  /* ---------- scrollspy menu kapsul ---------- */
  const spy = () => {
    const links = [...doc.querySelectorAll('.kapsul a[href^="#"]')];
    if (!links.length) return;
    let aktif = links[0];
    links.forEach(a => {
      const el = doc.getElementById(a.getAttribute('href').slice(1));
      if (el && el.getBoundingClientRect().top <= 140) aktif = a;
    });
    if (main.scrollTop + main.clientHeight >= main.scrollHeight - 4) aktif = links[links.length - 1];
    links.forEach(a => a.classList.toggle('aktif', a === aktif));
  };

  let tunggu = false;
  const saatScroll = () => {
    if (tunggu) return; tunggu = true;
    P.requestAnimationFrame(() => {
      tunggu = false;
      const maks = main.scrollHeight - main.clientHeight;
      bar.style.transform = 'scaleX(' + (maks > 0 ? Math.min(1, main.scrollTop / maks) : 0) + ')';
      atas.classList.toggle('tampil', main.scrollTop > 520);
      spy();
    });
  };
  on(main, 'scroll', saatScroll, { passive: true });

  /* tandai "sedang digulir" agar hover kartu dimatikan sementara (lihat CSS body.lagi-scroll) */
  let timerScroll = 0;
  const tandaiScroll = () => {
    if (!doc.body.classList.contains('lagi-scroll')) doc.body.classList.add('lagi-scroll');
    clearTimeout(timerScroll);
    timerScroll = setTimeout(() => doc.body.classList.remove('lagi-scroll'), 140);
  };
  on(main, 'scroll', tandaiScroll, { passive: true });
  bersih.push(() => { clearTimeout(timerScroll); doc.body.classList.remove('lagi-scroll'); });

  /* ---------- riak saat menekan ---------- */
  const SEL_UMUM = 'button, .btn, .kapsul a, [data-testid="stPageLink"] a, #pano-atas';
  on(doc, 'pointerdown', e => {
    if (kurang || e.button > 0) return;
    const ubin = e.target.closest('div[class*="st-key-tile-"]');
    const host = ubin ? ubin.querySelector('.tile') : e.target.closest(SEL_UMUM);
    if (!host || host.id === 'pano-atas') return;
    const r = host.getBoundingClientRect(), d = Math.max(r.width, r.height) * 2.1;
    const s = doc.createElement('span'); s.className = 'ripple';
    s.style.cssText = 'width:' + d + 'px;height:' + d + 'px;left:' + (e.clientX - r.left - d / 2) + 'px;top:' + (e.clientY - r.top - d / 2) + 'px';
    if (ubin) s.style.color = '#fff';
    host.appendChild(s); setTimeout(() => s.remove(), 700);
  }, true);

  /* ---------- miring 3D + cahaya mengikuti kursor ---------- */
  let kena = null, rafGerak = 0;
  const lepas = el => { if (el) { el.style.setProperty('--rx', '0deg'); el.style.setProperty('--ry', '0deg'); } };
  on(doc, 'pointermove', e => {
    if (kurang || e.pointerType === 'touch') return;
    const x = e.clientX, y = e.clientY, tgt = e.target;
    if (rafGerak) return;
    rafGerak = P.requestAnimationFrame(() => {
      rafGerak = 0;
      const ubin = tgt.closest && tgt.closest('div[class*="st-key-tile-"]');
      const tile = ubin ? ubin.querySelector('.tile') : null;
      if (kena && kena !== tile) lepas(kena);
      kena = tile;
      if (tile) {
        const r = tile.getBoundingClientRect(), px = (x - r.left) / r.width, py = (y - r.top) / r.height;
        tile.style.setProperty('--mx', (px * 100) + '%'); tile.style.setProperty('--my', (py * 100) + '%');
        tile.style.setProperty('--ry', ((px - .5) * 11).toFixed(2) + 'deg'); tile.style.setProperty('--rx', ((.5 - py) * 9).toFixed(2) + 'deg');
      }
      const k = tgt.closest && tgt.closest('.kpi, .ctile, div[class*="st-key-card-"]');
      if (k) { const r = k.getBoundingClientRect(); k.style.setProperty('--mx', (x - r.left) + 'px'); k.style.setProperty('--my', (y - r.top) + 'px'); }
    });
  }, { passive: true });
  on(doc.documentElement, 'mouseleave', () => lepas(kena));

  /* ---------- angka menghitung naik ---------- */
  const SEL_ANGKA = '.kpi-val, .ctile-num, .sampul-angka .n, .stat-n';
  const parse = teks => {
    const m = teks.match(/^(\\D*?)(\\d[\\d.,]*)([\\s\\S]*)$/);
    if (!m) return null;
    const [, awal, num, akhir] = m;
    let nilai, des = 0, lokal = 'id-ID';
    if (num.includes(',')) { des = num.length - num.lastIndexOf(',') - 1; nilai = parseFloat(num.replace(/\\./g, '').replace(',', '.')); }
    else if (/^\\d{1,3}(\\.\\d{3})+$/.test(num)) { nilai = parseFloat(num.replace(/\\./g, '')); }
    else if (num.includes('.')) { des = num.length - num.lastIndexOf('.') - 1; nilai = parseFloat(num); lokal = 'en-US'; }
    else { nilai = parseFloat(num); if (num.length === 4 && nilai >= 1900 && nilai <= 2100) return null; }
    if (!isFinite(nilai) || /\\d/.test(awal) || /^[–-]/.test(akhir)) return null;
    return { awal, akhir, nilai, des, lokal };
  };
  const hitung = el => {
    const t = el.childNodes[0];
    if (!t || t.nodeType !== 3 || el.__cuJalan) return;
    const teks = t.nodeValue; if (teks === el.__cuAkhir) return;
    const p = parse(teks);
    el.__cuAkhir = teks; if (!p || kurang) return;
    const fmt = v => p.awal + v.toLocaleString(p.lokal, { minimumFractionDigits: p.des, maximumFractionDigits: p.des }) + p.akhir;
    const mulai = P.performance.now(), dur = 950; el.__cuJalan = true;
    const langkah = now => {
      const u = Math.max(0, Math.min(1, (now - mulai) / dur)), e = 1 - Math.pow(1 - u, 3);
      t.nodeValue = u < 1 ? fmt(p.nilai * e) : teks;
      if (u < 1) P.requestAnimationFrame(langkah); else el.__cuJalan = false;
    };
    P.requestAnimationFrame(langkah);
  };
  let rafScan = 0;
  const pindai = () => { rafScan = 0; doc.querySelectorAll(SEL_ANGKA).forEach(hitung); saatScroll(); };
  const mo = new P.MutationObserver(() => { if (!rafScan) rafScan = P.requestAnimationFrame(pindai); });
  mo.observe(main, { childList: true, subtree: true });
  bersih.push(() => mo.disconnect());
  setTimeout(pindai, 250);

  P.__panoGerak = () => bersih.forEach(f => f());
})();
</script>
"""


def jalankan_js(kode: str):
    """Menjalankan skrip tak terlihat. components.html dijadwalkan dihapus Streamlit, jadi st.iframe jadi cadangannya."""
    try:
        components.html(kode, height=0)
    except Exception:
        st.iframe(kode, height=1)


def pasang():
    """Pasang CSS dan skrip gerak. Aman dipanggil di setiap render (skrip lama dibersihkan dulu)."""
    from core import theme as t
    css = _CSS.replace("__AKSEN__", t.AKSEN).replace("__TEKS__", t.TEKS_DASH)
    # rgba(__AKSEN__, .x) memerlukan angka R,G,B, bukan hex
    css = re.sub(r"rgba\((#[0-9A-Fa-f]{6}),", lambda m: "rgba(" + _rgb(m.group(1)) + ",", css)
    st.markdown(css, unsafe_allow_html=True)
    with st.container(key="js-gerak"):
        jalankan_js(_JS)
