"""What-if: dua skenario. Istilah: 'Aktual' = data apa adanya, 'Skenario' = hasil simulasi."""
import pandas as pd
import streamlit as st
from topik.kesenjangan_digital.kawan.utils import analisis, charts, data as d, style, ui
from topik.kesenjangan_digital.kawan.utils.data import fmt, tanda

SK_A = "A. Naikkan satu pilar"
SK_B = "B. Menyusul rata-rata cluster Tinggi"


@st.cache_data(show_spinner=False)
def _min_naik(t, wil, key):
    return d.kenaikan_minimum(t, wil, key)


def _rumus(t, wil, res, baru, jenis):
    """Rumus + angka yang dipakai untuk wilayah terpilih, tampil di layar."""
    f, s = res["faktual"], res["skenario"]
    nf, ns = res["nilai_faktual"], res["nilai_skenario"]
    jf = ", ".join(f"{c} {fmt(f['jarak'][c])}" for c in d.CL)
    js = ", ".join(f"{c} {fmt(s['jarak'][c])}" for c in d.CL)
    sf = " + ".join(fmt(nf[k]) for k in d.KEYS)
    ss = " + ".join(fmt(ns[k]) for k in d.KEYS)
    st.markdown(f"""<div class="rumus"><b>Rumus yang dipakai</b><br>
1. Skor total = <code>(Infrastruktur + Keterampilan + Pemberdayaan + Pekerjaan) ÷ 4</code><br>
&nbsp;&nbsp;&nbsp;Aktual: ({sf}) ÷ 4 = <b>{fmt(f['total'])}</b> &nbsp;·&nbsp; Skenario: ({ss}) ÷ 4 = <b>{fmt(s['total'])}</b><br>
2. z-score tiap pilar = <code>(nilai − rata-rata Jatim {t}) ÷ SD populasi Jatim {t}</code>, dihitung ulang dengan nilai skenario (daerah lain tetap).<br>
3. Cluster = pusat cluster terdekat (jarak Euclid pada empat z-score).<br>
&nbsp;&nbsp;&nbsp;Jarak Aktual: {jf}. Jarak Skenario: {js}.<br>
4. Peringkat = <code>1 + jumlah wilayah lain dengan skor total lebih tinggi</code>: Aktual {f['rank']}, Skenario {s['rank']}.<br>
<span style="color:#5b6f8e">Ini perkiraan statistik dengan asumsi daerah lain tidak berubah, bukan ramalan.</span></div>""", unsafe_allow_html=True)


def render():
    ui.banner()
    c = st.columns([1, 1.6, 2.2])
    t = c[0].radio("Tahun", d.TAHUN, horizontal=True, index=2, key="wi_t")
    cur = d.tahun_df(t).set_index("wilayah")
    wil = c[1].selectbox("Wilayah", sorted(cur.index), key="wi_w")
    sk = c[2].radio("Skenario", [SK_A, SK_B], key="wi_sk")
    st.caption("Skenario A: bagaimana jika satu pilar naik sekian poin, apakah cluster, skor, dan peringkatnya berubah?"
               if sk == SK_A else
               "Skenario B: bagaimana jika pilar yang tertinggal naik mendekati rata-rata cluster Tinggi, apakah wilayah ini ikut naik cluster?")
    resmi = cur.loc[wil]

    if sk == SK_A:
        cc = st.columns(2)
        k = cc[0].selectbox("Pilar yang dinaikkan", d.KEYS, format_func=lambda x: d.PILAR[x], key="wi_k")
        awal = float(resmi[k])
        maks = round(100 - awal, 1)
        tambah = cc[1].slider(f"Naikkan {d.PILAR[k]} sebanyak (poin)", 0.0, float(maks), min(10.0, float(maks)),
                              step=0.5, key=f"wi_tambah_{t}_{wil}_{k}")
        cc[1].caption(f"Nilai sekarang {fmt(awal)}. Skala nilai maksimal 100, jadi paling banyak bisa naik {fmt(maks)} poin.")
        res = d.skenario_satu_pilar(t, wil, k, tambah)
        baru = {kk: float(res["nilai_skenario"][kk]) for kk in d.KEYS}
        butuh = _min_naik(t, wil, k)
        if resmi.cluster == "Tinggi":
            info = "Sudah di cluster Tinggi, tidak ada cluster yang lebih tinggi."
        elif butuh is None:
            info = f"Menaikkan {d.PILAR[k]} saja (sampai 100) belum cukup untuk naik cluster."
        else:
            info = f"Agar naik dari {resmi.cluster}, {d.PILAR[k]} perlu naik minimal {tanda(butuh)} poin (pilar lain tetap)."
        style.note(info)
    else:
        persen = st.slider("Seberapa jauh menyusul rata-rata cluster Tinggi (% dari selisih)", 0, 100, 100, step=5, key="wi_persen")
        res = d.skenario_menyusul_tinggi(t, wil, persen)
        baru = {kk: float(res["nilai_skenario"][kk]) for kk in d.KEYS}
        ui.tabel(pd.DataFrame({"Pilar": [d.PILAR[kk] for kk in d.KEYS], "Aktual": [float(res["nilai_faktual"][kk]) for kk in d.KEYS],
                               "Rata-rata cluster Tinggi": [float(res["target"][kk]) for kk in d.KEYS],
                               "Skenario": [float(res["nilai_skenario"][kk]) for kk in d.KEYS]}))
        style.note("Pilar yang sudah di atas rata-rata cluster Tinggi tidak diturunkan; hanya pilar yang di bawahnya yang dinaikkan sebesar persen di atas.")

    a, b = res["faktual"], res["skenario"]
    m = st.columns(3)
    ganti = a["cluster"] != b["cluster"]
    ui.metrik(m[0], "Cluster (Aktual → Skenario)", f"{a['cluster']} → {b['cluster']}", "berubah" if ganti else "tidak berubah",
              arah="auto" if ganti else "off", delta_color="normal" if ganti else "off")
    dsk = b["total"] - a["total"]
    ui.metrik(m[1], "Skor total", f"{fmt(a['total'])} → {fmt(b['total'])}", tanda(dsk) if round(dsk, 2) != 0 else "tidak berubah",
              arah="auto" if round(dsk, 2) != 0 else "off", delta_color="normal" if round(dsk, 2) != 0 else "off")
    dr = a["rank"] - b["rank"]
    ui.metrik(m[2], "Peringkat", f"{a['rank']} → {b['rank']}", f"{tanda(dr, 0)} peringkat" if dr else "tidak berubah",
              arah="auto" if dr else "off", delta_color="normal" if dr else "off")

    style.insight_card("", analisis.insight_whatif(t, wil, res), "b")
    nr = analisis.naik_peringkat(t)
    style.note(f"Catatan: +4 poin pada satu pilar berarti skor total {tanda(nr['tambah'])}. Karena skor menumpuk di tengah, kenaikan sekecil itu bisa menaikkan peringkat "
               f"cukup jauh: pada {t}, paling banyak {nr['naik']} peringkat ({d.short(nr['maks'])}, {nr['r0']} → {nr['r1']}).",
               kecil=True)

    st.subheader("Aktual dan Skenario")
    charts.aktual_skenario(res["nilai_faktual"].values, res["nilai_skenario"].values, "wi_ba")
    with st.expander("Lihat cara hitung"):
        _rumus(t, wil, res, baru, sk)
