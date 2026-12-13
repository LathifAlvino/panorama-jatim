import streamlit as st
from topik.kesenjangan_digital.kawan.utils import analisis, charts, data as d, geo, style, ui
from topik.kesenjangan_digital.kawan.utils.data import fmt, tanda


def render():
    ui.banner()
    f = st.columns([1.2, 1.6, 2])
    t = f[0].radio("Tahun", d.TAHUN, horizontal=True, index=2, key="rk_tahun")
    jenis = f[1].radio("Tipe wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key="rk_jenis")
    df = d.data()
    sub_all = df if jenis == "Semua" else df[df.jenis == jenis]
    cur = d.tahun_df(t)
    sub = cur if jenis == "Semua" else cur[cur.jenis == jenis]
    mp = sub_all.groupby("tahun")[d.KEYS].mean()
    mt = sub_all.groupby("tahun").total.mean()
    rng = sub.total.max() - sub.total.min()
    lemah = sub[d.KEYS].mean().idxmin()

    c = st.columns(4)
    with c[0]: style.kpi("k1", "Rata-rata skor total", fmt(mt[t]), f"{tanda(mt[t] - mt[2023])} poin vs 2023")
    with c[1]: style.kpi("k2", "Wilayah cluster Rendah", f"{int((sub.cluster == 'Rendah').sum())}", f"dari {len(sub)} kabupaten/kota")
    with c[2]: style.kpi("k3", "Rentang kesenjangan", fmt(rng), f"{fmt(sub.total.min())} – {fmt(sub.total.max())} · SD populasi {fmt(sub.total.std(ddof=0))}")
    with c[3]: style.kpi("k4", "Pilar terlemah", d.PILAR[lemah], f"rata-rata {fmt(sub[d.KEYS].mean()[lemah])}")
    st.markdown('<div style="height:22px"></div>', unsafe_allow_html=True)   # jarak antara 4 kotak KPI dan insight
    style.insight_card("Insight", analisis.ringkas_filter(t, jenis), "b")
    cat = analisis.catatan_konfirmasi(t)   # peringatan data dipindah dari paragraf insight ke catatan kecil
    if cat:
        style.note(cat, kecil=True)

    # Peta cluster: selebar halaman dan berukuran tetap (tanpa zoom/geser) supaya batas wilayah terbaca jelas.
    st.subheader("Peta cluster")
    with st.spinner("Memuat peta…"):
        g = geo.muat()
    if g is not None:
        fc, n = g
        st.caption(f"Warna = cluster {t}. Arahkan kursor ke wilayah untuk melihat nama, cluster, skor, dan peringkat. ({n} dari 38 wilayah terpetakan; pulau-pulau jauh tidak digambar)")
        style.legenda_cluster({k: int((cur.cluster == k).sum()) for k in d.CL})
        charts.peta(cur, "rk_peta", fc)
    else:
        st.caption("Peta kotak (letak perkiraan). Arahkan kursor untuk melihat nama, cluster, skor, dan peringkat. "
                   "Untuk peta batas wilayah, simpan GeoJSON kabupaten/kota Jatim di data/jatim_kabkota.geojson (lihat README).")
        style.legenda_cluster({k: int((cur.cluster == k).sum()) for k in d.CL})
        charts.peta(cur, "rk_peta_kotak", None)

    a, b = st.columns(2)
    with a:
        st.subheader("Komposisi cluster")
        st.caption(f"Mengikuti filter di atas: tahun {t}, tipe wilayah {jenis.lower()}.")
        charts.donut({k: int((sub.cluster == k).sum()) for k in d.CL}, "rk_donut", f"{len(sub)} wilayah")
    with b:
        st.subheader("Komposisi per tahun")
        st.caption(f"Semua tahun (2023–2025), hanya mengikuti filter tipe wilayah ({jenis.lower()}).")
        g2 = sub_all.groupby(["tahun", "cluster"]).size().unstack(fill_value=0)
        charts.komposisi(d.TAHUN, {k: [int(g2.loc[y].get(k, 0)) for y in d.TAHUN] for k in d.CL}, "rk_komp")

    st.subheader("Tren empat pilar")
    st.caption("Rata-rata wilayah terfilter. Garis putus-putus = skor total.")
    s = {d.PILAR[k]: mp[k].tolist() for k in d.KEYS}
    s["Skor total"] = mt.tolist()
    charts.tren_pilar(d.TAHUN, s, "rk_tren")

    style.panel_cara(analisis.CARA_HITUNG)
