"""Tab Ringkasan: KPI, kartu tempat berobat, peta (nilai / klaster), tren, proyeksi, klaster + kartu perhitungan."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from plotly.colors import sample_colorscale

from core.theme import AKSEN
from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import (ARAH, BASIS, IND, METODE, MULTI_YEARS, TEMPAT_KEYS, TI, WARN_MULTI, dir_worse, forecast_series, has, ind_label, sgn, sumber_html, warn_text)
from topik.kesehatan_lansia.gaya import LVCOL, PAL, SEQ, num

ZERO_HIDE = dict(visible=False)


def kpi_rows(c):
    y = c.y; j = D.jatim(c, y); p = D.jatim(c, y - 1)
    sub = f"vs {y - 1}" if p is not None else "tahun pertama (tanpa pembanding)"
    dl = lambda col: float(j[col] - p[col]) if p is not None and has(p[col]) and has(j[col]) else None
    k = st.columns(4)
    L = D.lansia_jumlah(); tot = float(L[L.tahun == y].jumlah_ribu.sum()) if len(L) else 0.0
    def org(frac, putih=False):   # warna mengikuti kartu: putih di kartu berlatar warna, teal tua di kartu terang
        return f'<br><b style="color:{"#fff" if putih else PAL["deep"]}">± {num(tot * frac / 100000, 2)} juta orang</b>' if tot > 0 and has(frac) else ""
    kel = float(j.keluhan) if has(j.keluhan) else None
    ui.kpi(k[0], "Lansia Berkeluhan Kesehatan", num(j.keluhan) + "%", sub + (org(kel, True) if kel is not None else ""), "red", "♥", dl("keluhan"), True, putih=True)
    ui.kpi(k[1], "Berkeluhan yang Berobat Jalan", num(j.berobat_jalan) + "%", sub + (org(kel * float(j.berobat_jalan) / 100) if kel is not None and has(j.berobat_jalan) else ""), "green", "✓", dl("berobat_jalan"), False)
    ui.kpi(k[2], "Berkeluhan yang Tidak Berobat", num(j.tidak_berobat) + "%", sub + (org(kel * float(j.tidak_berobat) / 100) if kel is not None and has(j.tidak_berobat) else ""), "orange", "◷", dl("tidak_berobat"), True)
    ui.kpi(k[3], "Lansia Sakit Tak Berobat (dari seluruh lansia)", num(j.tak100, 1) + "%", sub + org(float(j.tak100)), "blue", "◎", dl("tak100"), True)
    ui.notes([BASIS], warn=False)
    if tot > 0:
        ui.notes([f"± Jumlah orang adalah perkiraan: sasaran lansia 60+ Jawa Timur {y} ({num(tot / 1000, 2)} juta; Dinkes Jatim, Profil Kesehatan) × persen BPS. Sasaran adalah proyeksi dan bisa berubah antartahun, jadi jangan dibaca sebagai tren."], warn=False)
    ui.sec("Tempat berobat jalan", "komposisi lansia yang berobat jalan, Jawa Timur")
    k = st.columns(4)
    ui.kpi(k[0], "Berobat ke Rumah Sakit", num(j.ke_rs) + "%", f"pemerintah {num(j.ke_rs_pemerintah, 1)}% · swasta {num(j.ke_rs_swasta, 1)}%", "blue", "✚", dl("ke_rs"), None)
    ui.kpi(k[1], "Berobat ke Klinik", num(j.ke_klinik) + "%", sub, "orange", "◈", dl("ke_klinik"), None)
    ui.kpi(k[2], "Berobat ke Puskesmas/Pustu", num(j.ke_puskesmas) + "%", sub, "green", "⌂", dl("ke_puskesmas"), None)
    ui.kpi(k[3], "Berobat ke Praktik Dokter/Bidan", num(j.ke_dokter_bidan) + "%", sub, "red", "✎", dl("ke_dokter_bidan"), None)
    if y in MULTI_YEARS:
        ui.notes([WARN_MULTI])


def _ring_xy(polys):
    """MultiPolygon -> (x, y) dengan pemisah None, agar satu wilayah = satu trace (tanpa unduhan peta dasar dari internet)."""
    xs, ys = [], []
    for poly in polys:
        for ring in poly:
            xs += [p[0] for p in ring] + [None]; ys += [p[1] for p in ring] + [None]
    return xs, ys


_SKALA = [[0, "#EAF6F3"], [0.5, "#8FD3C4"], [1, AKSEN]]   # skala warna peta Panorama (muda ke tua = nilai rendah ke tinggi)


def _warna(t):
    return sample_colorscale(_SKALA, [min(max(t, 0), 1)])[0]


IK4 = ["keluhan", "berobat_jalan", "tidak_berobat", "tak100"]
SHORT = {"keluhan": "Berkeluhan", "berobat_jalan": "Berobat jalan", "tidak_berobat": "Tidak berobat", "tak100": "Sakit tak berobat"}


def tag_rank(c):
    """kode -> baris tooltip: nilai tiap indikator + penanda 5 tertinggi / 5 terendah pada indikator itu (tahun terpilih)."""
    d = c.kab[c.kab.tahun == c.y]; out = {k: [] for k in d.kode}
    for ik in IK4:
        dd = d[d[ik].notna()]; hi = set(dd.nlargest(5, ik).kode); lo = set(dd.nsmallest(5, ik).kode)
        for r in d.itertuples():
            v = getattr(r, ik)
            if not has(v):
                out[r.kode].append(f"{SHORT[ik]}: -"); continue
            t = " (5 tertinggi)" if r.kode in hi else " (5 terendah)" if r.kode in lo else ""
            out[r.kode].append(f"{SHORT[ik]}: {num(v)}%{t}")
    return out


def map_fig(c, mode):
    gj, cen = D.geo(); y, ik = c.y, c.ik
    d = c.kab[c.kab.tahun == y].set_index("kode"); kodes = [f["properties"]["kode"] for f in gj["features"]]
    tp = lambda k: d.loc[k, "tipe"] if k in d.index else ""
    nmf = lambda k: ("" if tp(k) == "Kota" else "Kab. ") + d.loc[k, "nama"] if k in d.index else k
    val = lambda k: d.loc[k, ik] if k in d.index and has(d.loc[k, ik]) else None
    klaster = mode == "klaster" and len(c.K)
    vv = [val(k) for k in kodes if val(k) is not None]; lo, hi = (min(vv), max(vv)) if vv else (0, 1)
    fig = go.Figure(); tips = {}; TR = tag_rank(c)
    for f in gj["features"]:
        k = f["properties"]["kode"]; xs, ys = _ring_xy(f["geometry"]["coordinates"])
        if klaster:
            fill = LVCOL.get(c.KLV.get(k), "#E5E5EA")
            tip = f"<b>{nmf(k)}</b><br>Klaster prioritas layanan: <b>{c.KLV.get(k, '-')}</b><br>" + "<br>".join(TR.get(k, []))
        else:
            v = val(k); fill = _warna((v - lo) / (hi - lo if hi > lo else 1)) if v is not None else "#E5E5EA"
            tip = f"<b>{nmf(k)}</b><br>{num(v) + '%' if v is not None else 'tidak ada data'}" + (f"<br>Prioritas layanan: {c.KLV[k]}" if k in c.KLV else "")
        tips[k] = tip
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=fill, line=dict(color="white", width=0.8), hoveron="fills", text=tip, hoverinfo="text",
                                 showlegend=False, name=""))
    if klaster:
        for lv in ["Tinggi", "Sedang", "Rendah"]:
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=11, color=LVCOL[lv], symbol="square"), name=f"Prioritas {lv.lower()}"))
    elif vv:
        fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", showlegend=False, hoverinfo="skip",
                                 marker=dict(size=0.1, color=[lo, hi], cmin=lo, cmax=hi, colorscale=_SKALA, showscale=True,
                                             colorbar=dict(title=dict(text="%", side="top"), thickness=12, len=.6, x=.98))))
    kota = [k for k in kodes if tp(k) == "Kota"]
    if kota:
        col = [LVCOL.get(c.KLV.get(k), "#E5E5EA") for k in kota] if klaster else [PAL["ink"]] * len(kota)
        fig.add_trace(go.Scatter(x=[cen[k][0] for k in kota], y=[cen[k][1] for k in kota], mode="markers", showlegend=False,
                                 marker=dict(size=9, color=col, line=dict(color="white", width=1.5)), text=[nmf(k) for k in kota], customdata=kota, hoverinfo="text"))
    # titik klik tak terlihat yang menutupi seluruh wilayah: klik di mana pun dalam wilayah -> drill-down; tooltip sama dengan poligon
    gx, gy, gk = D.klik_grid()
    fig.add_trace(go.Scatter(x=gx, y=gy, mode="markers", showlegend=False, text=[tips[k] for k in gk], customdata=gk, hoverinfo="text",
                             marker=dict(size=22, color="rgba(0,0,0,0)"), selected=dict(marker=dict(opacity=0)), unselected=dict(marker=dict(opacity=0))))
    fk = c.fokus
    if fk in cen:
        fig.add_trace(go.Scatter(x=[cen[fk][0]], y=[cen[fk][1]], mode="markers", showlegend=False, text=[f"Wilayah fokus: {nmf(fk)}"], hoverinfo="text",
                                 marker=dict(size=22, symbol="circle-open", line=dict(color=PAL["ink"], width=3))))
    fig.update_xaxes(visible=False, showgrid=False, zeroline=False, range=[110.8, 116.4])
    fig.update_yaxes(visible=False, showgrid=False, zeroline=False, scaleanchor="x", scaleratio=1.0, range=[-8.85, -4.95])
    fig.update_layout(margin=dict(l=0, r=0, t=0, b=0), height=620, paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", legend=dict(orientation="h", y=0.02, x=0), hovermode="closest")
    return fig


def _klik_peta(c, mode):
    """Callback klik peta: buka Drill Down untuk wilayah yang diklik."""
    try:
        pt = st.session_state[f"ls_map_{mode}"].selection.points[0]
        kode = pt.get("customdata")                      # kode wilayah dibawa tiap titik (kota maupun titik klik tak terlihat)
        kode = kode[0] if isinstance(kode, (list, tuple)) else kode
        if kode is None:
            kode = D.geo()[0]["features"][pt["point_index"]]["properties"]["kode"]
        r = D.row_of(c, kode, c.y)
        st.session_state["ls_dr"] = {"tipe": r.tipe, "kode": kode, "nama": r.nama, "sex": None}
        st.session_state["ls_view"] = "Drill Down"
    except Exception:
        pass


def temuan_peta(c):
    """Temuan: lima wilayah dengan keluhan tertinggi tidak sama dengan lima wilayah dengan berobat jalan tertinggi."""
    d = c.kab[c.kab.tahun == c.y].dropna(subset=["keluhan", "berobat_jalan"])
    kel = d.nlargest(5, "keluhan"); ber = d.nlargest(5, "berobat_jalan"); sama = set(kel.kode) & set(ber.kode)
    ber_lo = d.nsmallest(5, "berobat_jalan")
    nmx = lambda g: ", ".join(D.nm(r) for r in g.itertuples())
    with ui.kartu("temuan"):
        ui.card_title("Temuan: yang paling banyak mengeluh belum tentu yang paling banyak berobat", f"{c.y}. Dihitung dari peringkat 38 kab/kota.")
        st.markdown(f"- **5 tertinggi berkeluhan:** {nmx(kel)}.\n- **5 tertinggi berobat jalan:** {nmx(ber)}.\n- **5 terendah berobat jalan:** {nmx(ber_lo)}.\n"
                    f"- **Yang masuk kedua daftar teratas:** {', '.join(D.nm(r) for r in d[d.kode.isin(sama)].itertuples()) if sama else 'tidak ada'}.")
        st.caption("Artinya tingginya keluhan tidak otomatis diikuti tingginya berobat jalan, sehingga intervensi perlu melihat keduanya. Penyebabnya (misalnya jarak ke fasilitas, jumlah puskesmas dan rumah sakit, transportasi) belum dianalisis di dashboard ini karena datanya bukan dari publikasi ini; perlu ditelaah bersama Dinas Kesehatan.")
        ui.src(sumber_html(["keluhan", "berobat_jalan"], [c.y]))


def peta(c):
    y = c.y
    with ui.kartu("peta"):
        mode = "klaster" if len(c.K) else "nilai"
        ui.card_title(f"Peta klaster prioritas layanan, kab/kota Jawa Timur ({c.KT}) · EKSPLORATIF",
                      "Warna = klaster hasil K-Means. Arahkan kursor ke satu wilayah untuk melihat keluhan, berobat jalan, tidak berobat, dan sakit tak berobat sekaligus, lengkap dengan penanda 5 tertinggi / 5 terendah. Klik wilayah untuk membuka drill-down. Titik kecil = kota; lingkaran tebal = wilayah fokus.")
        m, s_ = st.columns([3.2, 2])
        with m:
            ui.show(map_fig(c, mode), f"ls_map_{mode}", select=lambda: _klik_peta(c, mode))
        with s_:
            d = c.kab[c.kab.tahun == y]
            if mode == "klaster":
                for lv in ["Tinggi", "Sedang", "Rendah"]:
                    g = c.K[c.K.kode.map(c.KLV) == lv]; pf = D.prof(c, lv)
                    st.markdown(f'<div class="lv"><i style="background:{LVCOL[lv]}"></i><b>Prioritas {lv.lower()}</b> · {len(g)} wilayah</div>', unsafe_allow_html=True)
                    st.caption(", ".join(sorted(g.nama)) + f". Rata-rata: keluhan {num(pf['keluhan'], 1)}%, berobat jalan {num(pf['berobat_jalan'], 1)}%, ke puskesmas {num(pf['ke_puskesmas'], 1)}%, mengobati sendiri {num(pf['mengobati_sendiri'], 1)}%.")
                st.caption(f"Dasar klaster: enam indikator Profil Penduduk Lanjut Usia {c.KT} (keluhan, berobat jalan, mengobati sendiri, ke puskesmas, ke rumah sakit, ke dokter/bidan). Tidak ada batas ambang baku; K-Means mengelompokkan wilayah yang mirip, lalu klaster diurutkan dari rata-rata sakit tak berobat. Silhouette {num(c.sil, 3)} (lemah).")
                tk = {lv: float((lambda g: (g.keluhan * (100 - g.berobat_jalan) / 100).mean())(c.K[c.K.kode.map(c.KLV) == lv])) for lv in ["Rendah", "Sedang", "Tinggi"]}
                st.caption(f"Rata-rata sakit tak berobat (% seluruh lansia): rendah {num(tk['Rendah'], 2)}%, sedang {num(tk['Sedang'], 2)}%, tinggi {num(tk['Tinggi'], 2)}%. Selisih rendah dan sedang sangat tipis, jadi yang jelas terpisah hanya prioritas tinggi.")
            st.markdown("**5 tertinggi / 5 terendah per indikator**")
            tabs = st.tabs([SHORT[k] for k in IK4])
            for tb, ik in zip(tabs, IK4):
                with tb:
                    dd = d[d[ik].notna()].sort_values(ik, ascending=False)
                    li = lambda g: "".join(f"<li>{D.nm(r)} <b>{num(getattr(r, ik))}%</b></li>" for r in g.itertuples())
                    st.markdown(f"**5 tertinggi**<ol style='margin:.2rem 0 .5rem 1.1rem;padding:0;font-size:.84rem;line-height:1.5'>{li(dd.head(5))}</ol>"
                                f"**5 terendah**<ol style='margin:.2rem 0 .3rem 1.1rem;padding:0;font-size:.84rem;line-height:1.5'>{li(dd.tail(5).iloc[::-1])}</ol>", unsafe_allow_html=True)
                    st.caption(f"Angka Jawa Timur: {num(D.jatim(c, y)[ik])}%.")
        ui.src(f"<b>Sumber:</b> Profil Penduduk Lanjut Usia Jawa Timur, BPS Provinsi Jawa Timur ({y}); klaster dari data {c.KT}; batas wilayah: data/geo/jatim.json.")
    temuan_peta(c)


def posisi_wilayah(c):
    """Perbandingan satu kab/kota dengan Jawa Timur menurut jenis kelamin; jumlah orang bila data jumlah lansia dimuat."""
    y = c.y; names = _names(c)[1:]
    with ui.kartu("posisi"):
        ui.card_title("Posisi kabupaten/kota dibanding Jawa Timur", "Keluhan, berobat jalan, dan tidak berobat menurut jenis kelamin. Wilayah mengikuti \"Wilayah fokus\" di atas.")
        r = D.row_of(c, c.fokus, y)
        if r is None:
            return
        n = r.nama; Lm, Pm = D.long_df(y, "laki_laki"), D.long_df(y, "perempuan"); Tm = D.long_df(y, "laki_laki_perempuan")
        kk = ["keluhan", "berobat_jalan", "tidak_berobat"]; lab = [SHORT[k] for k in kk]
        fig = go.Figure()
        for nm_, kode, col in [(D.nm(r), r.kode, SEQ[0]), ("Jawa Timur", "00", PAL["gray"])]:
            for sx, L, op in [("Laki-laki", Lm, 0.55), ("Perempuan", Pm, 1.0)]:
                fig.add_trace(go.Bar(x=lab, y=[D.nilai_long(L, kode, k) for k in kk], name=f"{nm_} · {sx}", marker_color=col, opacity=op))
        fig.update_layout(barmode="group"); fig.update_traces(texttemplate="%{y:.1f}", textposition="outside"); fig.update_yaxes(title_text="%")
        ui.show(fig, f"ls_pos_{r.kode}_{y}", 360)
        jt = D.jatim(c, y)
        tb = pd.DataFrame([{"Indikator": SHORT[k] + (" (% seluruh lansia)" if k == "keluhan" else " (% dari berkeluhan)"), D.nm(r): float(r[k]), "Jawa Timur": float(jt[k]),
                            "Selisih (poin)": float(r[k] - jt[k])} for k in kk] + [{"Indikator": "Sakit tak berobat (% seluruh lansia)", D.nm(r): float(r.tak100), "Jawa Timur": float(jt.tak100), "Selisih (poin)": float(r.tak100 - jt.tak100)}])
        st.dataframe(tb.round(2), hide_index=True, width="stretch")
        L = D.lansia_jumlah(); ll = L[(L.kode == r.kode) & (L.tahun == y)]
        if len(ll):
            jml = float(ll.jumlah_ribu.iloc[0]); kel = jml * r.keluhan / 100; ber = kel * r.berobat_jalan / 100; tdk = kel - ber
            k4 = st.columns(4)
            ui.kpi(k4[0], "Jumlah lansia", num(jml, 1) + " ribu", D.nm(r), "blue", "☺"); ui.kpi(k4[1], "Berkeluhan", num(kel, 1) + " ribu", "jumlah × % keluhan", "red", "♥")
            ui.kpi(k4[2], "Berobat jalan", num(ber, 1) + " ribu", "berkeluhan × % berobat", "green", "✓"); ui.kpi(k4[3], "Tidak berobat", num(tdk, 1) + " ribu", "berkeluhan − berobat", "orange", "◷")
            st.caption("Jumlah lansia = sasaran lansia 60+ menurut Dinkes Jatim (Profil Kesehatan 2025, Tabel 56), berupa perkiraan dan dapat berubah antartahun karena dasar proyeksinya berbeda (jangan dibaca sebagai tren). Jumlah berkeluhan dan berobat dihitung dari jumlah itu dikali persen BPS, sehingga bersifat perkiraan.")
        else:
            st.info("Jumlah lansia belum tersedia untuk tahun ini, jadi hanya persen yang ditampilkan.")
        ui.src(sumber_html(kk, [y], "Jenis kelamin: laki-laki dan perempuan dari publikasi yang sama."))


def _names(c):
    return ["Jawa Timur"] + sorted(c.kab.nama.unique())


def _val(c, nama, y, ind):
    d = c.R[(c.R.nama == nama) & (c.R.tahun == y)]
    return float(d[ind].iloc[0]) if len(d) and has(d[ind].iloc[0]) else None


TI_GROUPS = [("Umum", ["keluhan", "berobat_jalan", "tidak_berobat", "tak100"]), ("Alasan tidak berobat jalan", ["mengobati_sendiri"]),
             ("Tempat berobat jalan", ["ke_puskesmas", "ke_rs", "ke_klinik"])]


def _set_pick(key, k):
    st.session_state[key] = k


UMUM_IND = ["keluhan", "berobat_jalan", "tidak_berobat", "tak100", "mengobati_sendiri"]   # isi "Semua indikator (umum)" pada tren


def ind_picker(col, key, umum_lbl="Semua indikator (umum)"):
    """Dropdown indikator bertingkat (kelompok -> sub-indikator), sama seperti filter utama. Mengembalikan kunci indikator terpilih."""
    st.session_state.setdefault(key, "umum")
    cur = st.session_state[key]
    with col:
        st.markdown('<div class="lbl-filter">Indikator</div>', unsafe_allow_html=True)
        with st.container(key=f"{key}_indpop"):
            with st.popover(umum_lbl if cur == "umum" else ind_label(cur), width="stretch"):
                st.caption("Pilih kelompok, lalu pilih sub-indikatornya.")
                st.button(umum_lbl, key=f"{key}_umum", type="primary" if cur == "umum" else "secondary", on_click=_set_pick, args=(key, "umum"), width="stretch")
                for g, ks in TI_GROUPS:
                    with st.expander(f"{g} · {len(ks)} indikator"):
                        for k in ks:
                            st.button(ind_label(k), key=f"{key}_{k}", type="primary" if k == cur else "secondary", on_click=_set_pick, args=(key, k), width="stretch")
    return cur


def tren(c):
    names = _names(c)
    with ui.kartu("tren"):
        f1, f2 = st.columns([1, 2])
        ind = ind_picker(f1, "ls_tr_ind_v")
        sel = f2.multiselect("Wilayah (bisa pilih lebih dari satu)", names, default=["Kota Surabaya"] if "Kota Surabaya" in names else [names[1]], key="ls_tr_wil")
        ref = st.checkbox("Tampilkan garis Jawa Timur sebagai pembanding", value=False, key="ls_tr_ref")
        if not sel:
            st.info("Pilih minimal satu wilayah.")
            return
        umum = ind == "umum"
        inds = UMUM_IND if umum else [ind]
        ui.card_title("Tren indikator umum" + (f": {sel[0]}" if len(sel) == 1 else "") if umum else f"Tren {IND[ind]}" + (f": {sel[0]}" if len(sel) == 1 else ""),
                      "Satu garis per wilayah, semua tahun yang tersedia." + (" Tampilan umum memuat semua indikator utama dalam satu grafik (semua dalam %, lihat basis di keterangan); pilih indikator di atas untuk fokus ke satu." if umum else "") + " Awalnya menampilkan Kota Surabaya.")
        fig = go.Figure(); k = 0
        for n in sel:
            for ik2 in inds:
                nm = f"{n} · {ind_label(ik2)}" if umum and len(sel) > 1 else (ind_label(ik2) if umum else n)
                fig.add_trace(go.Scatter(x=c.years, y=[_val(c, n, y, ik2) for y in c.years], name=nm, mode="lines+markers", line=dict(color=SEQ[k % len(SEQ)], width=3, shape="spline", smoothing=.6), marker=dict(size=9))); k += 1
        if ref and "Jawa Timur" not in sel:
            for ik2 in inds:
                fig.add_trace(go.Scatter(x=c.years, y=[_val(c, "Jawa Timur", y, ik2) for y in c.years], name="Jawa Timur (pembanding)" + (f" · {ind_label(ik2)}" if umum else ""), mode="lines+markers", line=dict(color=PAL["gray"], width=2, dash="dash"), marker=dict(size=6)))
        fig.update_xaxes(dtick=1); fig.update_yaxes(title_text="% (lihat legenda)" if umum else IND[ind])
        fig.update_layout(legend=dict(orientation="h", y=-0.18, x=0))
        ui.show(fig, "ls_tren", 340)
        ui.notes(list(dict.fromkeys(m for ik2 in inds for m in warn_text(ik2, c.years, any(n != "Jawa Timur" for n in sel)))))
        ui.notes([BASIS], warn=False)
        base = ["keluhan", "tidak_berobat"] if ind == "tak100" else inds
        ui.src(sumber_html(base, c.years, "Indikator turunan: keluhan × % tidak berobat ÷ 100." if ind == "tak100" else ""))
        out = pd.DataFrame([{"wilayah": n, "tahun": y, **{i2: _val(c, n, y, i2) for i2 in inds}} for n in sel for y in c.years])
        ui.export_df(out, "tren_umum" if umum else f"tren_{ind}")


def _fc_pts(c, n, ind, old):
    return [(y, _val(c, n, y, ind)) for y in c.years if has(_val(c, n, y, ind)) and (n == "Jawa Timur" or old or y >= 2023)]


def proyeksi(c):
    names = _names(c); tg = [c.LAST + 1, c.LAST + 2]
    with ui.kartu("proyeksi"):
        ui.card_title("Proyeksi · INDIKATIF, BUKAN PREDIKSI", "Perkiraan 2 tahun ke depan dari pola tahun-tahun sebelumnya. Ini ekstrapolasi tren, bukan prediksi dampak kebijakan.")
        st.caption(":orange[Angka proyeksi bersifat indikatif untuk gambaran arah tren, bukan prediksi pasti. Data hanya beberapa tahun dan 2021–2022 kab/kota cukup berfluktuasi.]")
        f1, f2, f3 = st.columns(3)
        ind = ind_picker(f1, "ls_fc_ind_v", umum_lbl="Pilih indikator")
        n = f2.selectbox("Wilayah", names, index=names.index("Kota Surabaya") if "Kota Surabaya" in names else 1, key="ls_fc_wil")
        met = f3.selectbox("Metode", list(METODE), format_func=METODE.get, key="ls_fc_met")
        old = st.checkbox("Sertakan 2021–2022 untuk kab/kota (angka sangat bergejolak, tidak disarankan)", key="ls_fc_old")
        if ind == "umum":
            st.info("Pilih satu indikator di atas untuk melihat proyeksinya.")
            return
        pts = _fc_pts(c, n, ind, old); f = forecast_series(pts, met, tg)
        allv = [(y, _val(c, n, y, ind)) for y in c.years]
        st.markdown(f"**Proyeksi {IND[ind]}: {n}**")
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=[a for a, _ in allv], y=[b for _, b in allv], name="Data aktual", mode="lines+markers", line=dict(color=SEQ[0], width=3), marker=dict(size=9)))
        if not f:
            ui.notes([f"Proyeksi memerlukan minimal 3 tahun data. Untuk wilayah ini hanya {len(pts)} tahun yang dipakai."])
        else:
            lx, ly = pts[-1]; unit = "%"
            fig.add_trace(go.Scatter(x=[lx] + tg, y=[ly] + [o["y"] for o in f], name="Proyeksi", mode="lines+markers", line=dict(color=PAL["terra"], width=3, dash="dash"), marker=dict(size=10, symbol="diamond")))
            k = st.columns(3)
            ui.kpi(k[0], f"{lx} (aktual)", num(ly, 1) + unit, n, "blue", "◎")
            for i, o in enumerate(f):
                ui.kpi(k[i + 1], f"{o['x']} (proyeksi)", num(o["y"], 1) + unit, "perkiraan arah", "orange" if i == 0 else "red", "◇", o["y"] - ly, dir_worse(ind))
        fig.update_xaxes(dtick=1); fig.update_yaxes(title_text=IND[ind])
        ui.show(fig, "ls_fc", 340)
        if f:
            m = [f"Metode: {METODE[met]}, dari {len(pts)} titik data ({pts[0][0]}–{pts[-1][0]})."]
            if n != "Jawa Timur" and not old:
                m.append("Hanya 2023–2025 yang dipakai untuk kab/kota karena angka 2021–2022 sangat bergejolak.")
            if len(pts) <= 3:
                m.append("Dengan 3 titik data, baca proyeksi sebagai arah, bukan angka pasti.")
            if ind in TEMPAT_KEYS and any(a in MULTI_YEARS for a, _ in pts):
                m.append(WARN_MULTI)
            ui.notes(m, warn=False)
        rows = []
        for i in ["keluhan", "berobat_jalan", "tidak_berobat", "tak100"]:
            q = forecast_series(_fc_pts(c, "Jawa Timur", i, True), met, tg)
            if q:
                rows.append({"Indikator Jawa Timur": IND[i], f"{c.LAST} aktual": num(_val(c, "Jawa Timur", c.LAST, i), 1), f"{tg[0]} proyeksi": num(q[0]["y"], 1),
                             f"{tg[1]} proyeksi": num(q[1]["y"], 1)})
        st.markdown("**Proyeksi indikator utama Jawa Timur**")
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        ui.src(sumber_html(["keluhan", "tidak_berobat"] if ind == "tak100" else [ind], c.years, "Proyeksi dihitung di dashboard dari data tersebut."))
        csv = pd.DataFrame([{"wilayah": n, "tahun": a, "jenis": "aktual", "nilai": b} for a, b in allv] +
                           ([{"wilayah": n, "tahun": o["x"], "jenis": "proyeksi", "nilai": o["y"]} for o in f] if f else []))
        ui.export_df(csv, f"proyeksi_{ind}")


def spm_pembanding(c):
    """Pembanding dari luar klaster: cakupan skrining lansia (SPM) Dinkes Jatim 2025 menurut klaster."""
    S = D.spm_skrining(); S = S[S.tahun == c.KT]
    if not len(c.K) or not len(S):
        return
    d = c.K.merge(S, on="kode", how="inner")
    if not len(d):
        return
    with ui.kartu("spm"):
        ui.card_title("Pembanding dari luar klaster: cakupan skrining kesehatan lansia (SPM) 2025",
                      "Indikator ini tidak dipakai membentuk klaster. Dipakai untuk melihat apakah klaster searah dengan layanan yang diterima lansia. Target SPM 100%.")
        fig = go.Figure(); rng = np.random.default_rng(3)
        for i, k in enumerate(reversed(c.kUrut)):
            g = d[d.klaster == k]
            fig.add_trace(go.Scatter(x=i + rng.uniform(-0.18, 0.18, len(g)), y=g.persen_skrining, mode="markers", name=f"Prioritas {c.kLv[k].lower()}", text=g.nama,
                                     marker=dict(size=11, color=LVCOL[c.kLv[k]], line=dict(color="white", width=1)), hovertemplate="%{text}<br>skrining %{y:.1f}%<extra></extra>"))
            fig.add_shape(type="line", x0=i - 0.3, x1=i + 0.3, y0=g.persen_skrining.median(), y1=g.persen_skrining.median(), line=dict(color=PAL["ink"], width=3))
        fig.add_hline(y=100, line_dash="dash", line_color="#6B7280", annotation_text="Target 100%", annotation_position="top left")
        order = list(reversed(c.kUrut))
        fig.update_xaxes(tickmode="array", tickvals=list(range(len(order))), ticktext=[f"Prioritas {c.kLv[k].lower()} ({len(d[d.klaster == k])})" for k in order])
        fig.update_yaxes(title_text="% lansia yang mendapat skrining")
        ui.show(fig, "ls_spm_klaster", 380)
        rows = []
        for k in c.kUrut:
            g = d[d.klaster == k]
            rows.append({"Tingkat": f"Prioritas layanan {c.kLv[k].lower()}", "Jumlah wilayah": len(g), "Median skrining (%)": round(float(g.persen_skrining.median()), 1),
                         "Wilayah di bawah 95%": int((g.persen_skrining < 95).sum()), "Wilayah mencapai 100%": int((g.persen_skrining >= 100).sum())})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        st.caption("Cara membaca: klaster dengan prioritas tinggi cenderung lebih sering di bawah target skrining, jadi arahnya searah dengan klaster. Perbedaannya belum signifikan secara statistik (jumlah wilayah sedikit), dan prioritas sedang dengan rendah tidak dibedakan jelas oleh indikator ini. Garis tebal = median. Cakupan skrining mengukur layanan yang diberikan, bukan perilaku berobat lansia.")
        ui.export_df(d[["kode", "nama", "klaster", "puskesmas", "sasaran_lansia", "skrining_lansia", "persen_skrining"]].assign(tingkat=d.klaster.map(c.kLv)), "spm_klaster_2025")
        ui.src("<b>Sumber:</b> Dinas Kesehatan Provinsi Jawa Timur, Profil Kesehatan Provinsi Jawa Timur 2025, Tabel 56 (Laporan Program Lansia 2025 / Komdat Kesmas). Sumber berbeda dari data klaster (BPS) sehingga bisa dipakai sebagai pembanding independen.")


def klaster_dan_hitung(c):
    if not len(c.K):
        st.warning("Klaster belum bisa dihitung karena data belum cukup lengkap (minimal 20 wilayah dengan enam indikator pada tahun terbaru).")
        return
    left, right = st.columns([1.55, 1], gap="medium")
    K = c.K
    with left.container(key="card-ls-klaster"):
        ui.card_title("Klaster prioritas layanan", 'Tingkat diurutkan dari "sakit tak berobat" (% seluruh lansia = keluhan × % tidak berobat ÷ 100). Semua angka dalam persen, kecuali jumlah wilayah.')
        rows = []
        for k in c.kUrut:
            g = K[K.klaster == k]
            rows.append({"Tingkat": f"Prioritas layanan {c.kLv[k].lower()}", "Jumlah wilayah": len(g), "Sakit tak berobat (% seluruh lansia)": round(float((g.keluhan * (100 - g.berobat_jalan) / 100).mean()), 1),
                         **{f.replace("_", " "): round(float(g[f].mean()), 1) for f in D.KF}})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        fig = go.Figure()
        for k in c.kUrut:
            g = K[K.klaster == k]
            fig.add_trace(go.Scatter(x=g.berobat_jalan, y=g.keluhan, mode="markers", name=f"Prioritas {c.kLv[k].lower()}", text=g.nama, marker=dict(size=11, color=LVCOL[c.kLv[k]], line=dict(color="white", width=1)),
                                     hovertemplate="%{text}<br>berobat %{x:.2f}%, keluhan %{y:.2f}%<extra></extra>"))
        fig.update_xaxes(title_text="% berkeluhan yang berobat jalan"); fig.update_yaxes(title_text="% lansia berkeluhan")
        ui.show(fig, "ls_kl_scatter", 380)
        for k in reversed(c.kUrut):
            g = K[K.klaster == k]
            st.markdown(f"**Prioritas {c.kLv[k].lower()} ({len(g)}):** " + ", ".join(g.nama))
        st.caption(f":orange[Eksploratif: klaster ini membantu melihat pola, bukan label resmi prioritas wilayah.] K-Means (k = 3) pada enam indikator Profil Penduduk Lanjut Usia {c.KT}: keluhan, berobat jalan, mengobati sendiri, ke puskesmas, ke rumah sakit, dan ke dokter/bidan (distandarisasi), dihitung otomatis dari data terbaru. Tidak ada batas ambang baku; label rendah/sedang/tinggi hanya mengurutkan klaster dari rata-rata sakit tak berobat. Struktur klaster lemah (silhouette sekitar 0,20), jadi baca sebagai tipologi untuk eksplorasi, bukan batas tegas. Klaster ini potret satu tahun ({c.KT}). Sebagai pembanding dari luar klaster, lihat kartu cakupan skrining lansia (SPM) di bawah.")
        ui.export_df(K.assign(tingkat=K.klaster.map(c.kLv)), f"klaster_{c.KT}")
        ui.src(f"<b>Sumber:</b> hasil K-Means yang dihitung otomatis dari data publikasi Profil Penduduk Lanjut Usia Jawa Timur {c.KT}, BPS Provinsi Jawa Timur.")
    with right.container(key="card-ls-hitung"):
        hitung(c)


def hitung(c):
    y = c.y; j = D.jatim(c, y); r = D.row_of(c, c.fokus, y)
    ui.card_title("Cara perhitungan", f"Contoh dihitung langsung untuk {D.nm(r) if r is not None else '-'} ({y}). Ganti lewat \"Wilayah fokus\" di bagian atas.")
    if r is None:
        return
    st.markdown("**1. Lansia sakit tak berobat (% dari seluruh lansia)**")
    st.markdown(f'<div class="fx">Rumus: keluhan (%) × tidak berobat jalan (%) ÷ 100<br><span class="eq">{num(r.keluhan)} × {num(r.tidak_berobat)} ÷ 100 = {num(r.tak100, 2)}</span><br>'
                f'Jawa Timur {y}: {num(j.keluhan)} × {num(j.tidak_berobat)} ÷ 100 = {num(j.tak100, 2)}. Hasilnya persen dari seluruh lansia (bukan jumlah orang).</div>', unsafe_allow_html=True)
    st.markdown("**2. Tingkat prioritas (klaster)**")
    st.markdown(f"1. Enam variabel {c.KT} (keluhan, berobat jalan, mengobati sendiri, puskesmas, rumah sakit, dokter/bidan) distandarkan: z = (nilai − rata-rata) ÷ simpangan baku.\n"
                "2. K-Means membagi 38 kab/kota menjadi 3 klaster.\n"
                "3. Klaster diurutkan dari rata-rata keluhan × (100 − berobat jalan) ÷ 100: terendah = rendah, tertinggi = tinggi. Nomor klaster bukan urutan prioritas.")
    K = c.K; kr = K[K.kode == r.kode]
    if len(kr):
        X = K[D.KF].to_numpy(float); mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1; Z = (X - mu) / sd
        zr = Z[K.index.get_loc(kr.index[0])]; cl = K.klaster.to_numpy()
        dist = sorted([(c.kLv[k], float(np.sqrt(((zr - Z[cl == k].mean(0)) ** 2).sum()))) for k in c.kUrut], key=lambda t: t[1])
        st.markdown(f'<div class="fx">{D.nm(r)} masuk <b><span class="dot" style="background:{LVCOL[c.KLV[r.kode]]}"></span>prioritas {c.KLV[r.kode].lower()}</b> (klaster {int(kr.klaster.iloc[0])}). '
                    f'Jarak ke pusat klaster dalam skor z (enam variabel {c.KT}):</div>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([{"Tingkat": lv, "Jarak": round(d, 2), "": "terdekat = klaster wilayah ini" if i == 0 else ""} for i, (lv, d) in enumerate(dist)]), hide_index=True, width="stretch")
    st.caption(f"Silhouette k = 3: {num(c.sil, 3)}. Di bawah 0,25 berarti pemisahan lemah, jadi hasil dipakai sebagai tipologi eksplorasi.")
    st.markdown("**3. Indeks prioritas (What If)**")
    st.markdown("1. Tiap komponen dinormalkan min-max antar kab/kota pada tahun dasar: (nilai − min) ÷ (maks − min) × 100.\n"
                "2. Berobat ke puskesmas/RS dibalik (100 − nilai) karena makin tinggi makin baik.\n"
                "3. Indeks = jumlah (bobot × komponen), bobot awal 25% tiap komponen.")


def render(c):
    kpi_rows(c)
    peta(c)
    posisi_wilayah(c)
    tren(c)
    proyeksi(c)
    klaster_dan_hitung(c)
    spm_pembanding(c)
