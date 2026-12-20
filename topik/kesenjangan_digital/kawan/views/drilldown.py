"""Drilldown 5 langkah tanpa filter tahun, batang vertikal bergaya sama, tiap langkah punya insight dinamis.
Jawa Timur -> tahun -> cluster -> kabupaten/kota -> daftar wilayah -> profil (radar 4 pilar). Tombol Kembali naik satu langkah."""
import streamlit as st
from topik.kesenjangan_digital.kawan.utils import analisis, charts, data as d, style, ui
from topik.kesenjangan_digital.kawan.utils.data import fmt, tanda

S = "dd"
TYPE_COLOR = {"Kabupaten": "#8fc3ee", "Kota": "#e8c98f"}
YEAR_COLOR = "#8fc3ee"


def state():
    if S not in st.session_state:
        st.session_state[S] = dict(y=None, c=None, t=None, w=None, n=0)
    return st.session_state[S]


def goto(y=None, c=None, t=None, w=None):
    s = state()
    s.update(y=y, c=c, t=t, w=w, n=s["n"] + 1)  # n mengganti key grafik agar pilihan lama tidak terbawa
    st.rerun()


def kembali(s):
    """Naik satu langkah: profil -> daftar -> tipe -> cluster -> tahun -> Jawa Timur."""
    if s["w"]: goto(s["y"], s["c"], s["t"])
    elif s["t"]: goto(s["y"], s["c"])
    elif s["c"]: goto(s["y"])
    else: goto()


LEVEL = ["Jawa Timur", "Tahun", "Cluster", "Kota/Kabupaten", "Profil"]


def breadcrumb(s):
    """Tombol level: hanya level yang sudah dibuka yang tampil (Jawa Timur - Tahun - Cluster - Kota/Kabupaten - Profil).
    Semua tombol sama lebar dan sama jarak, rata kiri. Level aktif = biru tua; level sebelumnya bisa diklik untuk kembali.
    Pilihan yang sedang aktif (misal tahun 2025) tampil sebagai tooltip."""
    aktif = sum(1 for p in (s["y"], s["c"], s["t"], s["w"]) if p)          # indeks level yang sedang dibuka (0-4)
    tujuan = [lambda: goto(), lambda: goto(s["y"]), lambda: goto(s["y"], s["c"]), lambda: goto(s["y"], s["c"], s["t"])]
    info = ["Seluruh Jawa Timur", f"Tahun {s['y']}", f"Cluster {s['c']}", s["t"], d.short(s["w"]) if s["w"] else ""]
    with st.container(key="bc"):
        cols = st.columns(len(LEVEL))
        for n in range(aktif + 1):
            if cols[n].button(LEVEL[n], key=f"bc{n}_{s['n']}", help=info[n], type="primary" if n == aktif else "secondary") and n < aktif:
                tujuan[n]()


def head(judul, petunjuk):
    st.markdown(f'<div class="lvl"><h3>{judul}</h3><p>{petunjuk}</p></div>', unsafe_allow_html=True)


def manual(label, pilihan, key):
    with st.expander("Pilih manual"):
        p = st.selectbox(label, ["—"] + list(pilihan), key=key)
        return None if p == "—" else p


def insight(judul, teks):
    st.write("")
    style.insight_card(judul, teks, "b")


def render():
    ui.banner()
    s = state()
    breadcrumb(s)
    key = lambda b: f"{b}_{s['n']}"
    df = d.data()

    # Langkah 1: Jawa Timur -> pilih tahun
    if not s["y"]:
        head("Jawa Timur, 2023–2025", "Klik batang sebuah tahun untuk melihat cluster pada tahun itu. Garis = jumlah wilayah cluster Rendah.")
        mt = df.groupby("tahun").total.mean()
        rendah = [int((d.tahun_df(y).cluster == "Rendah").sum()) for y in d.TAHUN]
        hit = charts.vbar([str(y) for y in d.TAHUN], [mt[y] for y in d.TAHUN], key("l1"), YEAR_COLOR, line=rendah,
                          line_name="Jumlah wilayah cluster Rendah", dec=2, bar_width=.45, bar_name="Rata-rata skor total")
        hit = hit or manual("Tahun", [str(y) for y in d.TAHUN], key("m1"))
        insight("Gambaran Jawa Timur", analisis.insight_jatim())
        cat = analisis.catatan_konfirmasi()
        if cat:
            style.note(cat, kecil=True)
        if hit:
            goto(int(hit))
        return

    t = s["y"]
    cur = d.tahun_df(t)

    # Langkah 2: tahun -> cluster
    if not s["c"]:
        head(f"Cluster tahun {t}", "Klik sebuah batang cluster untuk memperbesar. Garis = rata-rata skor total cluster.")
        n = [int((cur.cluster == c).sum()) for c in d.CL]
        avg = [float(cur[cur.cluster == c].total.mean()) if k else 0 for c, k in zip(d.CL, n)]
        hit = charts.vbar(d.CL, n, key("l2"), [d.CL_COLOR[c] for c in d.CL], line=avg,
                          line_name="Rata-rata skor total", dec=0, bar_width=.45)
        hit = hit or manual("Cluster", d.CL, key("m2"))
        insight(f"Cluster {t}", analisis.insight_l1(t))
        if hit:
            goto(t, hit)

    # Langkah 3: cluster -> kabupaten atau kota
    elif not s["t"]:
        sub = cur[cur.cluster == s["c"]]
        tipe = [x for x in ["Kabupaten", "Kota"] if (sub.jenis == x).any()]
        head(f"Kabupaten atau kota, cluster {s['c']} ({t})", "Klik sebuah batang untuk membuka daftar wilayahnya. Garis = rata-rata skor total.")
        hit = charts.vbar(tipe, [int((sub.jenis == x).sum()) for x in tipe], key("l3"), [TYPE_COLOR[x] for x in tipe],
                          line=[float(sub[sub.jenis == x].total.mean()) for x in tipe], line_name="Rata-rata skor total",
                          dec=0, bar_width=.4)
        hit = hit or manual("Tipe wilayah", tipe, key("m3"))
        insight(f"Cluster {s['c']}: kabupaten dan kota", analisis.insight_l2(t, s["c"]))
        if hit:
            goto(t, s["c"], hit)

    # Langkah 4: daftar wilayah pada tipe itu
    elif not s["w"]:
        sub = cur[(cur.cluster == s["c"]) & (cur.jenis == s["t"])]
        full = {d.short(w): w for w in sub.wilayah}
        head(f"{s['t']} di cluster {s['c']} ({len(sub)} wilayah), {t}",
             "Diurutkan menurut skor total. Klik sebuah batang untuk membuka profil wilayah itu.")
        hit = charts.vbar(list(full), sub.total.values, key("l4"), d.CL_COLOR[s["c"]], dec=2, bar_name="Skor total")
        hit = hit or manual("Wilayah", full, key("m4"))
        insight(f"Daftar {s['t'].lower()} cluster {s['c']}", analisis.insight_l3(t, s["c"], s["t"]))
        if hit:
            goto(t, s["c"], s["t"], full[hit])

    # Langkah 5: profil wilayah, dimulai dari radar 4 pilar
    else:
        w = s["w"]
        r = df[df.wilayah == w].set_index("tahun")
        row = r.loc[t]
        cl = row.cluster
        warna = d.CL_COLOR.get(cl, "#1f3556")
        head(f"Profil {w}, {t}", "Radar empat pilar, riwayat cluster, tren 2023–2025, dan perbandingan pilar.")
        miskin = d.kemiskinan()
        mv = None if miskin is None else miskin[(miskin.wilayah == w) & (miskin.tahun == t)].miskin
        m = st.columns(4)
        sel = row.total - cur.total.mean()
        # tahun yang dipakai ditulis di label kartu skor (dan semua kartu di baris ini memakai tahun yang sama)
        ui.metrik(m[0], f"Skor total ({t})", fmt(row.total), f"{tanda(sel)} vs rata-rata Jatim {t}", arah="auto" if round(sel, 2) != 0 else "off",
                  delta_color="normal" if round(sel, 2) != 0 else "off")
        m[1].metric(f"Peringkat ({t})", f"{int(row.peringkat)} dari 38")
        m[2].metric(f"Cluster ({t})", str(cl), "dekat batas cluster" if row.borderline else None, delta_color="off")
        if mv is not None and len(mv):
            m[3].metric(f"Persentase penduduk miskin ({t})", f"{fmt(mv.iloc[0])}%")
        else:
            m[3].metric(f"Pilar terlemah ({t})", row.pilar_terlemah)

        a, b = st.columns([3, 2])
        with a:
            st.subheader("Radar empat pilar")
            charts.radar({w: (row[d.KEYS].astype(float).values, warna),
                          f"Rata-rata cluster {cl}": (d.rata_cluster(t, cl).values, "#d9a84f"),
                          "Rata-rata Jawa Timur": (cur[d.KEYS].mean().values, "#9fb3cc")}, key("rad"))
        with b:
            st.subheader("Riwayat cluster")
            st.markdown(" ".join(f"{y}: " + style.tag(r.loc[y].cluster, d.CL_COLOR.get(r.loc[y].cluster, "#ccc")) for y in d.TAHUN),
                        unsafe_allow_html=True)
            st.write("")
            st.markdown("**Pilar terlemah (relatif):** " + row.pilar_terlemah)
            st.markdown(f"**Jarak ke cluster terdekat lain ({row.cluster_terdekat}):** selisih {fmt(row.selisih_jarak)} (di bawah {fmt(d.BORDER)} = dekat batas)")

        insight(f"Profil {d.short(w)}", analisis.insight_l4(t, w))
        for cat in analisis.catatan_l4(t, w):
            style.note(cat, kecil=True)

        st.subheader("Tren 2023–2025")
        st.caption("Pilar dan skor total wilayah ini (garis putus-putus = skor total).")
        ser = {d.PILAR[k]: r.loc[d.TAHUN, k].tolist() for k in d.KEYS}
        ser["Skor total"] = r.loc[d.TAHUN, "total"].tolist()
        charts.tren_pilar(d.TAHUN, ser, key("tren"), yrange=(15, 95))

        st.subheader("Perbandingan pilar")
        st.caption(f"{w} dibanding rata-rata cluster {cl} dan Jawa Timur, {t}.")
        charts.banding({w: (row[d.KEYS].astype(float).values, warna),
                        f"Cluster {cl}": (d.rata_cluster(t, cl).values, "#d9a84f"),
                        "Jawa Timur": (cur[d.KEYS].mean().values, "#9fb3cc")}, key("band"))

        if miskin is not None:
            mw = miskin[miskin.wilayah == w].set_index("tahun").miskin
            if len(mw):
                st.subheader("Persentase penduduk miskin")
                charts.vbar([str(y) for y in d.TAHUN if y in mw.index], [mw[y] for y in d.TAHUN if y in mw.index],
                            key("mis"), "#8fc3ee", clickable=False, dec=2, unit="%", bar_width=.4, bar_name="Persentase penduduk miskin")
