"""Halaman Data: tabel hasil analisis (114 baris = 38 wilayah × 3 tahun) dengan filter dan unduh CSV, plus tabel pola cluster tiap daerah."""
import pandas as pd
import streamlit as st
from topik.kesenjangan_digital.kawan.utils import analisis as a, data as d, ui
from topik.kesenjangan_digital.kawan.utils.data import fmt, tanda


def render():
    ui.banner()
    c = st.columns([1.3, 1.2, 1.6, 1.6])
    th = c[0].radio("Tahun", ["Semua"] + d.TAHUN, horizontal=True, key="dt_t")
    jn = c[1].radio("Tipe wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key="dt_j")
    cl = c[2].multiselect("Cluster", d.CL, default=d.CL, key="dt_c")
    q = c[3].text_input("Cari wilayah", key="dt_q")
    df = d.data()
    if th != "Semua": df = df[df.tahun == th]
    if jn != "Semua": df = df[df.jenis == jn]
    df = df[df.cluster.isin(cl) & df.wilayah.str.lower().str.contains(q.lower(), regex=False)]
    t = df[["tahun", "wilayah", "jenis"] + d.KEYS + ["total", "peringkat", "cluster", "borderline", "pilar_terlemah"]].rename(
        columns={**d.PILAR, "total": "Skor total", "borderline": "Dekat batas", "pilar_terlemah": "Pilar terlemah"})
    t["Dekat batas"] = t["Dekat batas"].map({True: "Ya", False: ""})
    t = t.sort_values(["tahun", "Skor total"], ascending=[True, False])
    ui.tabel(t, height=560)
    st.caption(f"{len(t)} baris")
    st.download_button("Export CSV", t.round(2).to_csv(index=False).encode("utf-8"), "p2_kesenjangan_digital.csv", "text/csv")

    # Tabel pola cluster tiap daerah (dipindah dari halaman Insight)
    T0, T1 = d.TAHUN[0], d.TAHUN[-1]
    st.subheader("Pola cluster tiap daerah")
    pola = a.pola()
    ui.tabel(pd.DataFrame({"Wilayah": pola.index, "Pola cluster": pola.pola.values, "Arah cluster": pola.arah.values,
                           f"Skor {T0}": pola.skor23.values, f"Skor {T1}": pola.skor25.values, "Δ skor": pola.d_skor.values,
                           f"Peringkat {T0}": pola.rank23.values, f"Peringkat {T1}": pola.rank25.values}),
             dec={"Δ skor": 2}, height=560)
    x = a.cluster_turun_skor_naik()
    if x["n"]:
        st.caption(f"Arah cluster dibandingkan antara {T0} dan {T1}, sedangkan Δ skor adalah selisih skor total. Skor bisa naik walau cluster turun: "
                   f"{x['n']} dari {x['dari']} daerah yang clusternya turun skornya justru naik, dari {d.short(x['kecil'])} ({tanda(x['d_kecil'])}) "
                   f"sampai {d.short(x['besar'])} ({tanda(x['d_besar'])}), karena kenaikannya lebih lambat dari rata-rata provinsi.")
    else:
        st.caption(f"Arah cluster dibandingkan antara {T0} dan {T1}, sedangkan Δ skor adalah selisih skor total.")
