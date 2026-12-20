"""
Dashboard Kesehatan - Lansia (versi terbaru dari tim Lansia): Ringkasan | Drill Down | What If | Insight | Data.
Isi, angka, dan metode sama dengan dashboard tim; tampilannya memakai kerangka Panorama (core.topik_ui, core.theme).
Data dibaca dari database bersama lewat topik/kesehatan_lansia/data.py (tabel lansia_*).
"""
import streamlit as st

from core.config import KARTU_BY_ID
from core.engine import cek_db
from core.nav import tautan_beranda
from core.topik_ui import nav_topik, sampul_topik, tema_topik
from core.ui import html
from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia import tab_data, tab_drill, tab_insight, tab_ringkasan, tab_whatif
from topik.kesehatan_lansia.calc import IND_GROUPS, ind_label

UMUM = "umum"   # belum memilih indikator tertentu: label umum; grafik per-indikator memakai tampilan awal (keluhan)
UMUM_LBL = "Semua indikator (umum)"
VIEWS = {"Ringkasan": tab_ringkasan, "Drill Down": tab_drill, "What If": tab_whatif, "Insight": tab_insight, "Data": tab_data}
ICON = {"Ringkasan": "dashboard", "Drill Down": "account_tree", "What If": "tune", "Insight": "lightbulb", "Data": "database"}


def _set_ind(k):
    st.session_state["ls_ind"] = k


def render():
    k = KARTU_BY_ID["kesehatan-lansia"]
    tema_topik(k)
    ui.pasang()
    st.session_state.setdefault("ls_view", "Ringkasan")
    # bar atas: tombol Beranda (kiri) dan pengalih halaman berbentuk kapsul kaca (kanan), sama seperti menu topik lain
    with st.container(key="navtopik"):
        a, b = st.columns([1, 3.4], gap="small", vertical_alignment="center")
        with a:
            tautan_beranda()
        with b.container(key="ls-views"):
            st.segmented_control("Halaman", list(VIEWS), key="ls_view", format_func=lambda v: f":material/{ICON[v]}: {v}", label_visibility="collapsed", selection_mode="single")
    cek_db()
    try:
        R = D.ringkas()
    except Exception as e:
        st.error("Tidak bisa membaca data Lansia. Pastikan MySQL menyala dan data sudah dimuat dengan `python database/muat_data.py`.")
        st.code(str(e)[:500])
        st.stop()
    years = sorted(int(t) for t in R.tahun.unique()); kab = R[R.tipe != "Provinsi"]

    sampul_topik({**k, "deskripsi": "Pantau keluhan kesehatan lansia, akses berobat jalan, dan lansia yang sakit tetapi tidak berobat.",
                  "subtopik": ["Profil Penduduk Lansia · BPS Jatim", "Drill-down 4 tingkat", "Peta klaster", f"Proyeksi {years[-1] + 1}–{years[-1] + 2}", "Simulasi what-if"]},
                 [(str(kab.kode.nunique()), "Kabupaten/Kota"), (f"{years[0]}–{years[-1]}", "Rentang tahun"), (str(sum(len(ks) for _, ks in IND_GROUPS)), "Indikator")])
    st.info("**Untuk siapa:** pimpinan Diskominfo dan Dinas Kesehatan Jawa Timur. **Keputusan yang dibantu:** kabupaten/kota mana yang diprioritaskan untuk menjangkau lansia yang sakit tetapi tidak berobat. Semua persen berasal dari publikasi Profil Penduduk Lanjut Usia Jawa Timur (BPS Provinsi Jawa Timur). Hanya perkiraan jumlah orang dan pembanding klaster memakai data Dinkes Jatim.")

    # ---------------------------------------------------------------- filter global
    st.session_state.setdefault("ls_ind", UMUM)
    st.session_state.setdefault("ls_tahun", years[-1])
    kab_now = kab[kab.tahun == years[-1]].sort_values("nama")
    fok_opts = {r.kode: ("" if r.tipe == "Kota" else "Kab. ") + r.nama for r in kab_now.itertuples()}
    st.session_state.setdefault("ls_fokus", next((kd for kd, v in fok_opts.items() if v == "Kota Surabaya"), next(iter(fok_opts))))

    with st.container(key="card-filter"):
        _pakai_ind = st.session_state.get("ls_view") in ("Drill Down", "Insight")
        if _pakai_ind:
            f1, f2, f3 = st.columns(3)
        else:
            f1, f3 = st.columns(2)      # tanpa pilihan indikator: dua pilihan dirapatkan, tanpa kolom kosong di tengah
        f1.selectbox("Tahun", years, key="ls_tahun")
        if _pakai_ind:     # pilihan indikator hanya untuk halaman yang memakainya; peta Ringkasan sudah menampilkan banyak indikator
            with f2:
                html('<div class="lbl-filter">Indikator (umum dan sub-indikator)</div>')
                with st.container(key="ls_filter_indpop"):
                    with st.popover(UMUM_LBL if st.session_state["ls_ind"] == UMUM else ind_label(st.session_state["ls_ind"]), width="stretch"):
                        st.caption("Pilih kelompok, lalu pilih sub-indikatornya.")
                        st.button(UMUM_LBL, key="ls_ind_umum", type="primary" if st.session_state["ls_ind"] == UMUM else "secondary", on_click=_set_ind, args=(UMUM,), width="stretch")
                        for g, ks in IND_GROUPS:
                            with st.expander(f"{g} · {len(ks)} indikator", expanded=False):
                                for kk in ks:
                                    st.button(ind_label(kk), key=f"ls_ind_{kk}", type="primary" if kk == st.session_state["ls_ind"] else "secondary", on_click=_set_ind, args=(kk,), width="stretch")
        f3.selectbox("Wilayah fokus (insight, perhitungan, sorotan peta)", list(fok_opts), format_func=fok_opts.get, key="ls_fokus")
        ui.chips([f"Tahun {st.session_state['ls_tahun']}"] + ([UMUM_LBL if st.session_state["ls_ind"] == UMUM else ind_label(st.session_state["ls_ind"])] if st.session_state.get("ls_view") in ("Drill Down", "Insight") else []) + ["Fokus: " + fok_opts[st.session_state["ls_fokus"]]])

    c = D.build(int(st.session_state["ls_tahun"]), "keluhan" if st.session_state["ls_ind"] == UMUM else st.session_state["ls_ind"], st.session_state["ls_fokus"])

    VIEWS[st.session_state.get("ls_view") or "Ringkasan"].render(c)
    html('<div class="catatan">Data berasal dari publikasi Profil Penduduk Lanjut Usia Jawa Timur (BPS Provinsi Jawa Timur), yang berbasis survei sampel, jadi angka wilayah kecil bisa berfluktuasi antar tahun. Tanda "-" di tabel BPS ditulis 0 (nol atau tidak ada sampel).</div>')
