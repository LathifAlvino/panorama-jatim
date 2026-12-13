"""Tab Ringkasan: KPI, kartu tempat berobat, peta (nilai / klaster), tren, proyeksi, klaster + kartu perhitungan."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from plotly.colors import sample_colorscale

from core.theme import AKSEN
from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import (ARAH, IND, METODE, MULTI_YEARS, TEMPAT_KEYS, TI, WARN_MULTI, dir_worse, forecast_series, has, ind_label, sgn, sumber_html, warn_text)
from topik.kesehatan_lansia.gaya import LVCOL, PAL, SEQ, num

ZERO_HIDE = dict(visible=False)


def kpi_rows(c):
    y = c.y; j = D.jatim(c, y); p = D.jatim(c, y - 1)
    sub = f"vs {y - 1}" if p is not None else "tahun pertama (tanpa pembanding)"
    dl = lambda col: float(j[col] - p[col]) if p is not None and has(p[col]) and has(j[col]) else None
    k = st.columns(4)
    ui.kpi(k[0], "Lansia Berkeluhan Kesehatan", num(j.keluhan) + "%", sub, "red", "♥", dl("keluhan"), True, putih=True)
    ui.kpi(k[1], "Berkeluhan yang Berobat Jalan", num(j.berobat_jalan) + "%", sub, "green", "✓", dl("berobat_jalan"), False)
    ui.kpi(k[2], "Berkeluhan yang Tidak Berobat", num(j.tidak_berobat) + "%", sub, "orange", "◷", dl("tidak_berobat"), True)
    ui.kpi(k[3], "Sakit Tak Berobat per 100 Lansia", num(j.tak100, 1), "estimasi: keluhan × % tidak berobat", "blue", "◎")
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


def map_fig(c, mode):
    gj, cen = D.geo(); y, ik = c.y, c.ik
    d = c.kab[c.kab.tahun == y].set_index("kode"); kodes = [f["properties"]["kode"] for f in gj["features"]]
    tp = lambda k: d.loc[k, "tipe"] if k in d.index else ""
    nmf = lambda k: ("" if tp(k) == "Kota" else "Kab. ") + d.loc[k, "nama"] if k in d.index else k
    val = lambda k: d.loc[k, ik] if k in d.index and has(d.loc[k, ik]) else None
    klaster = mode == "klaster" and len(c.K)
    vv = [val(k) for k in kodes if val(k) is not None]; lo, hi = (min(vv), max(vv)) if vv else (0, 1)
    fig = go.Figure(); tips = {}
    for f in gj["features"]:
        k = f["properties"]["kode"]; xs, ys = _ring_xy(f["geometry"]["coordinates"])
        if klaster:
            fill = LVCOL.get(c.KLV.get(k), "#E5E5EA")
            tip = f"<b>{nmf(k)}</b><br>Kerentanan layanan: {c.KLV.get(k, '-')}<br>{ind_label(ik)}: {num(val(k)) if val(k) is not None else '-'}"
        else:
            v = val(k); fill = _warna((v - lo) / (hi - lo if hi > lo else 1)) if v is not None else "#E5E5EA"
            tip = f"<b>{nmf(k)}</b><br>{num(v) + '%' if v is not None else 'tidak ada data'}" + (f"<br>Kerentanan layanan: {c.KLV[k]}" if k in c.KLV else "")
        tips[k] = tip
        fig.add_trace(go.Scatter(x=xs, y=ys, mode="lines", fill="toself", fillcolor=fill, line=dict(color="white", width=0.8), hoveron="fills", text=tip, hoverinfo="text",
                                 showlegend=False, name=""))
    if klaster:
        for lv in ["Tinggi", "Sedang", "Rendah"]:
            fig.add_trace(go.Scatter(x=[None], y=[None], mode="markers", marker=dict(size=11, color=LVCOL[lv], symbol="square"), name=f"Kerentanan {lv.lower()}"))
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


def peta(c):
    y, ik = c.y, c.ik
    with ui.kartu("peta"):
        h1, h2 = st.columns([3, 2])
        mode_lbl = h2.radio("Warna peta", ["Nilai indikator", "Klaster kerentanan"], horizontal=True, label_visibility="collapsed", key="ls_map_mode") if len(c.K) else "Nilai indikator"
        mode = "klaster" if mode_lbl == "Klaster kerentanan" else "nilai"
        with h1:
            ui.card_title(f"Peta sebaran klaster kerentanan layanan ({c.KT}) · EKSPLORATIF" if mode == "klaster" else f"Peta sebaran: {ind_label(ik)}, {y}",
                          f"Warna = tingkat kerentanan layanan hasil K-Means. Klaster dihitung otomatis dari data terbaru ({c.KT}) dan tidak berubah dengan filter tahun." if mode == "klaster"
                          else "Warna makin tua = nilai makin tinggi. Arahkan kursor untuk detail, klik wilayah untuk membuka drill-down. Titik kecil = kota; lingkaran tebal = wilayah fokus.")
        m, s = st.columns([4.4, 1])
        with m:
            ui.show(map_fig(c, mode), f"ls_map_{mode}", select=lambda: _klik_peta(c, mode))
        with s:
            d = c.kab[c.kab.tahun == y]
            if mode == "klaster":
                st.markdown("**Tingkat kerentanan layanan**")
                for lv in ["Tinggi", "Sedang", "Rendah"]:
                    g = c.K[c.K.kode.map(c.KLV) == lv]; pf = D.prof(c, lv)
                    st.markdown(f'<div class="lv"><i style="background:{LVCOL[lv]}"></i><b>{lv}</b> · {len(g)} wilayah</div>', unsafe_allow_html=True)
                    with st.expander("Daftar wilayah dan profil"):
                        st.write(", ".join(sorted(g.nama)))
                        st.caption(f"Rata-rata: keluhan {num(pf['keluhan'], 1)}%, berobat jalan {num(pf['berobat_jalan'], 1)}%, rumah sakit {num(pf['ke_rs'], 1)}%, dokter/bidan {num(pf['ke_dokter_bidan'], 1)}%.")
                st.caption(f"Silhouette {num(c.sil, 3)} (lemah): baca sebagai tipologi eksplorasi.")
                ui.src(f"<b>Sumber:</b> hasil K-Means yang dihitung otomatis dari data Susenas Maret {c.KT}, BPS Provinsi Jawa Timur (database dashboard); batas wilayah: data/geo/jatim.json.")
            else:
                dd = d[d[ik].notna()].sort_values(ik, ascending=False)
                li = lambda g: "".join(f"<li>{D.nm(r)} <b>{num(getattr(r, ik))}%</b></li>" for r in g.itertuples())
                st.markdown(f"**5 tertinggi**<ol style='margin:.2rem 0 .6rem 1.1rem;padding:0;font-size:.86rem;line-height:1.6'>{li(dd.head(5))}</ol>"
                            f"**5 terendah**<ol style='margin:.2rem 0 .6rem 1.1rem;padding:0;font-size:.86rem;line-height:1.6'>{li(dd.tail(5).iloc[::-1])}</ol>", unsafe_allow_html=True)
                st.caption(f"Rata-rata kab/kota. Angka Jawa Timur: {num(D.jatim(c, y)[ik])}%.")
        if mode == "nilai":
            ui.src(sumber_html([ik], [y], "Batas wilayah: data/geo/jatim.json."))


def _names(c):
    return ["Jawa Timur"] + sorted(c.kab.nama.unique())


def _val(c, nama, y, ind):
    d = c.R[(c.R.nama == nama) & (c.R.tahun == y)]
    return float(d[ind].iloc[0]) if len(d) and has(d[ind].iloc[0]) else None


TI_GROUPS = [("Umum", ["keluhan", "berobat_jalan", "tidak_berobat", "tak100"]), ("Alasan tidak berobat jalan", ["mengobati_sendiri"]),
             ("Tempat berobat jalan", ["ke_puskesmas", "ke_rs", "ke_klinik"])]


def _set_pick(key, k):
    st.session_state[key] = k


UMUM_IND = ["keluhan", "berobat_jalan", "tidak_berobat"]   # isi "Semua indikator (umum)" pada tren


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
        ref = st.checkbox("Tampilkan garis Jawa Timur sebagai pembanding", value=True, key="ls_tr_ref")
        if not sel:
            st.info("Pilih minimal satu wilayah.")
            return
        umum = ind == "umum"
        inds = UMUM_IND if umum else [ind]
        ui.card_title("Tren indikator umum" + (f": {sel[0]}" if len(sel) == 1 else "") if umum else f"Tren {IND[ind]}" + (f": {sel[0]}" if len(sel) == 1 else ""),
                      "Satu garis per wilayah, semua tahun yang tersedia." + (" Tampilan umum memuat tiga indikator utama; pilih indikator di atas untuk fokus ke satu." if umum else "") + " Awalnya menampilkan Kota Surabaya.")
        fig = go.Figure(); k = 0
        for n in sel:
            for ik2 in inds:
                nm = f"{n} · {ind_label(ik2)}" if umum and len(sel) > 1 else (ind_label(ik2) if umum else n)
                fig.add_trace(go.Scatter(x=c.years, y=[_val(c, n, y, ik2) for y in c.years], name=nm, mode="lines+markers", line=dict(color=SEQ[k % len(SEQ)], width=3, shape="spline", smoothing=.6), marker=dict(size=9))); k += 1
        if ref and "Jawa Timur" not in sel:
            for ik2 in inds:
                fig.add_trace(go.Scatter(x=c.years, y=[_val(c, "Jawa Timur", y, ik2) for y in c.years], name="Jawa Timur (pembanding)" + (f" · {ind_label(ik2)}" if umum else ""), mode="lines+markers", line=dict(color=PAL["gray"], width=2, dash="dash"), marker=dict(size=6)))
        fig.update_xaxes(dtick=1); fig.update_yaxes(title_text="% (lihat legenda)" if umum else IND[ind])
        ui.show(fig, "ls_tren", 340)
        for ik2 in inds:
            ui.notes(warn_text(ik2, c.years, any(n != "Jawa Timur" for n in sel)))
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
            lx, ly = pts[-1]; unit = "" if ind == "tak100" else "%"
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


def klaster_dan_hitung(c):
    if not len(c.K):
        st.warning("Klaster belum bisa dihitung karena data belum cukup lengkap (minimal 20 wilayah dengan enam indikator pada tahun terbaru).")
        return
    left, right = st.columns([1.55, 1], gap="medium")
    K = c.K
    with left.container(key="card-ls-klaster"):
        ui.card_title("Klaster kerentanan layanan", 'Tingkat diurutkan dari "sakit tak berobat per 100 lansia" (keluhan × % tidak berobat). Persen, kecuali jumlah wilayah.')
        rows = []
        for k in c.kUrut:
            g = K[K.klaster == k]
            rows.append({"Tingkat": f"Kerentanan layanan {c.kLv[k].lower()}", "Jumlah wilayah": len(g), "Sakit tak berobat per 100": round(float((g.keluhan * (100 - g.berobat_jalan) / 100).mean()), 1),
                         **{f.replace("_", " "): round(float(g[f].mean()), 1) for f in D.KF}})
        st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch")
        fig = go.Figure()
        for k in c.kUrut:
            g = K[K.klaster == k]
            fig.add_trace(go.Scatter(x=g.berobat_jalan, y=g.keluhan, mode="markers", name=f"Kerentanan {c.kLv[k].lower()}", text=g.nama, marker=dict(size=11, color=LVCOL[c.kLv[k]], line=dict(color="white", width=1)),
                                     hovertemplate="%{text}<br>berobat %{x:.2f}%, keluhan %{y:.2f}%<extra></extra>"))
        fig.update_xaxes(title_text="% berkeluhan yang berobat jalan"); fig.update_yaxes(title_text="% lansia berkeluhan")
        ui.show(fig, "ls_kl_scatter", 380)
        for k in reversed(c.kUrut):
            g = K[K.klaster == k]
            st.markdown(f"**Kerentanan {c.kLv[k].lower()} ({len(g)}):** " + ", ".join(g.nama))
        st.caption(f":orange[Eksploratif: klaster ini membantu melihat pola, bukan label resmi kerentanan wilayah.] K-Means (k = 3) pada keluhan, berobat jalan, mengobati sendiri, dan tempat berobat {c.KT} (distandarisasi), dihitung otomatis dari data terbaru. Struktur klaster lemah (silhouette sekitar 0,20), jadi baca sebagai tipologi untuk eksplorasi, bukan batas tegas.")
        ui.export_df(K.assign(tingkat=K.klaster.map(c.kLv)), f"klaster_{c.KT}")
        ui.src(f"<b>Sumber:</b> hasil K-Means yang dihitung otomatis dari data Susenas Maret {c.KT}, BPS Provinsi Jawa Timur.")
    with right.container(key="card-ls-hitung"):
        hitung(c)


def hitung(c):
    y = c.y; j = D.jatim(c, y); r = D.row_of(c, c.fokus, y)
    ui.card_title("Cara perhitungan", f"Contoh dihitung langsung untuk {D.nm(r) if r is not None else '-'} ({y}). Ganti lewat \"Wilayah fokus\" di bagian atas.")
    if r is None:
        return
    st.markdown("**1. Sakit tak berobat per 100 lansia**")
    st.markdown(f'<div class="fx">Rumus: keluhan (%) × tidak berobat jalan (%) ÷ 100<br><span class="eq">{num(r.keluhan)} × {num(r.tidak_berobat)} ÷ 100 = {num(r.tak100, 2)}</span><br>'
                f'Jawa Timur {y}: {num(j.keluhan)} × {num(j.tidak_berobat)} ÷ 100 = {num(j.tak100, 2)}. Ini estimasi per 100 lansia, bukan jumlah orang.</div>', unsafe_allow_html=True)
    st.markdown("**2. Tingkat kerentanan (klaster)**")
    st.markdown(f"1. Enam variabel {c.KT} (keluhan, berobat jalan, mengobati sendiri, puskesmas, rumah sakit, dokter/bidan) distandarkan: z = (nilai − rata-rata) ÷ simpangan baku.\n"
                "2. K-Means membagi 38 kab/kota menjadi 3 klaster.\n"
                "3. Klaster diurutkan dari rata-rata keluhan × (100 − berobat jalan) ÷ 100: terendah = rendah, tertinggi = tinggi. Nomor klaster bukan urutan kerentanan.")
    K = c.K; kr = K[K.kode == r.kode]
    if len(kr):
        X = K[D.KF].to_numpy(float); mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1; Z = (X - mu) / sd
        zr = Z[K.index.get_loc(kr.index[0])]; cl = K.klaster.to_numpy()
        dist = sorted([(c.kLv[k], float(np.sqrt(((zr - Z[cl == k].mean(0)) ** 2).sum()))) for k in c.kUrut], key=lambda t: t[1])
        st.markdown(f'<div class="fx">{D.nm(r)} masuk <b><span class="dot" style="background:{LVCOL[c.KLV[r.kode]]}"></span>kerentanan {c.KLV[r.kode].lower()}</b> (klaster {int(kr.klaster.iloc[0])}). '
                    f'Jarak ke pusat klaster dalam skor z (enam variabel {c.KT}):</div>', unsafe_allow_html=True)
        st.dataframe(pd.DataFrame([{"Tingkat": lv, "Jarak": round(d, 2), "": "terdekat = klaster wilayah ini" if i == 0 else ""} for i, (lv, d) in enumerate(dist)]), hide_index=True, width="stretch")
    st.caption(f"Silhouette k = 3: {num(c.sil, 3)}. Di bawah 0,25 berarti pemisahan lemah, jadi hasil dipakai sebagai tipologi eksplorasi.")
    st.markdown("**3. Indeks kerentanan (What If)**")
    st.markdown("1. Tiap komponen dinormalkan min-max antar kab/kota pada tahun dasar: (nilai − min) ÷ (maks − min) × 100.\n"
                "2. Berobat ke puskesmas/RS dibalik (100 − nilai) karena makin tinggi makin baik.\n"
                "3. Indeks = jumlah (bobot × komponen), bobot awal 25% tiap komponen.")


def render(c):
    kpi_rows(c)
    peta(c)
    tren(c)
    proyeksi(c)
    klaster_dan_hitung(c)
