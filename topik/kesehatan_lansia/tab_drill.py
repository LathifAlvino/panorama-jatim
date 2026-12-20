"""Tab Drill Down: Jawa Timur -> kabupaten/kota -> wilayah -> jenis kelamin -> tempat berobat dan alasan tidak berobat."""
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import ALASAN, IND, IND3, MULTI_YEARS, SEXL, TEMPAT, WARN_MULTI, has, sgn, sumber_html, warn_text
from topik.kesehatan_lansia.gaya import LVCOL, PAL, TIPE_COLOR, num

EMPTY = {"tipe": None, "kode": None, "nama": None, "sex": None}


def _set(**kw):
    st.session_state["ls_dr"] = {**EMPTY, **kw}


def _crumbs(dr):
    cr = [("Jawa Timur", {})]
    if dr["tipe"]:
        cr.append((dr["tipe"], {"tipe": dr["tipe"]}))
    if dr["kode"]:
        cr.append((dr["nama"], {"tipe": dr["tipe"], "kode": dr["kode"], "nama": dr["nama"]}))
    if dr["sex"]:
        cr.append((SEXL[dr["sex"]], dict(dr)))
    return cr


def _click(ev):
    try:
        pts = ev.selection.points
        return pts[0]["point_index"] if pts else None
    except Exception:
        return None


def profil(c, kode):
    y, ik = c.y, c.ik; r = D.row_of(c, kode, y)
    if r is None:
        return
    j = D.jatim(c, y); same = c.kab[(c.kab.tahun == y) & c.kab[ik].notna()]; tk = c.kab[c.kab.tahun == y]
    rk = 1 + int((same[ik] > r[ik]).sum()) if has(r[ik]) else None; rt = 1 + int((tk.tak100 > r.tak100).sum())
    cell = lambda l, v, s: f'<div><div class="l">{l}</div><div class="v">{v}</div><div class="s">{s}</div></div>'
    kl = c.KLV.get(kode)
    html = (cell("Nilai indikator", num(r[ik]) + "%" if has(r[ik]) else "-", f"{sgn(r[ik] - j[ik])} poin vs Jawa Timur" if has(r[ik]) else "tidak ada data") +
            cell("Peringkat (1 = tertinggi)", f"{rk} dari {len(same)}" if rk else "-", IND[ik].lstrip("% ")) +
            cell("Sakit tak berobat (% seluruh lansia)", num(r.tak100, 1) + "%", f"peringkat {rt} dari {len(tk)}") +
            cell("Tingkat klaster", f'<span class="dot" style="background:{LVCOL[kl]}"></span>{kl}' if kl else "-", f"prioritas layanan ({c.KT})") +
            cell("Keluhan kesehatan", num(r.keluhan) + "%" if has(r.keluhan) else "-", "% dari seluruh lansia") +
            cell("Berobat jalan", num(r.berobat_jalan) + "%" if has(r.berobat_jalan) else "-", "% dari lansia berkeluhan"))
    st.markdown(f'<div class="pstrip">{html}</div>', unsafe_allow_html=True)


def render(c):
    y, ik = c.y, c.ik; lbl = IND[ik]
    if "ls_dr" not in st.session_state:      # drill-down dimulai dari wilayah fokus
        fk0 = D.row_of(c, c.fokus, y)
        st.session_state["ls_dr"] = {**EMPTY, "tipe": fk0.tipe, "kode": fk0.kode, "nama": fk0.nama} if fk0 is not None else dict(EMPTY)
    dr = st.session_state["ls_dr"]
    level = 1 if not dr["tipe"] else 2 if not dr["kode"] else 3 if not dr["sex"] else 4
    with ui.kartu("drill"):
        cr = _crumbs(dr); cols = st.columns(len(cr) + 2)
        for i, (t, kw) in enumerate(cr):
            cols[i].button(("› " if i else "") + t, key=f"ls_cr{i}", on_click=_set, kwargs=kw, disabled=(i == len(cr) - 1), width="stretch")
        if level > 1:
            back = {1: {}, 2: {}, 3: {"tipe": dr["tipe"]}, 4: {"tipe": dr["tipe"], "kode": dr["kode"], "nama": dr["nama"]}}[level]
            cols[len(cr)].button("← Kembali satu tingkat", key="ls_dback", on_click=_set, kwargs=back, width="stretch")
        fk = D.row_of(c, c.fokus, y)
        if fk is not None:
            cols[len(cr) + 1].button("Mulai dari wilayah fokus", key="ls_dfok", on_click=_set, kwargs={"tipe": fk.tipe, "kode": fk.kode, "nama": fk.nama}, width="stretch")
        msgs = warn_text(ik, [y])
        rows = pd.DataFrame()
        if level == 1:
            ui.card_title(f"Level 1: {lbl}, kabupaten vs kota", f"Jawa Timur {y}. Klik salah satu batang untuk masuk ke daftar wilayahnya.")
            d = pd.DataFrame([{"tipe": t, "nilai": float(c.kab[(c.kab.tahun == y) & (c.kab.tipe == t)][ik].mean())} for t in ["Kabupaten", "Kota"]])
            fig = go.Figure(go.Bar(x=d.tipe, y=d.nilai, marker_color=[TIPE_COLOR[t] for t in d.tipe], text=[num(v, 1) + "%" for v in d.nilai], textposition="outside"))
            fig.add_hline(y=float(D.jatim(c, y)[ik]), line_dash="dash", annotation_text="Jatim"); fig.update_yaxes(title_text=lbl)
            i = _click(ui.show(fig, f"ls_dd_c1_{y}_{ik}", 300, select=True))
            if i is not None:
                _set(tipe=d.tipe[i]); st.rerun()
            rows = d
        elif level == 2:
            ui.card_title(f"Level 2: {lbl}, {dr['tipe'].lower()} di Jawa Timur",
                          f"{y}. Klik satu {dr['tipe'].lower()} untuk melihat perbandingan jenis kelamin. Garis putus-putus = angka Jawa Timur." + (" Panjang batang = nilai indikator yang dipilih. Warna batang = klaster prioritas layanan dari enam indikator (biru rendah, kuning sedang, merah tinggi), jadi bisa berbeda dari urutan batang: wilayah dengan keluhan tinggi tetap berwarna biru bila berobat jalannya juga tinggi." if len(c.K) else ""))
            d = c.kab[(c.kab.tahun == y) & (c.kab.tipe == dr["tipe"]) & c.kab[ik].notna()].sort_values(ik, ascending=False).reset_index(drop=True)
            col = [LVCOL[c.KLV[k]] if k in c.KLV else TIPE_COLOR[dr["tipe"]] for k in d.kode]
            fig = go.Figure(go.Bar(x=d[ik], y=d.nama, orientation="h", marker_color=col, text=[num(v, 1) for v in d[ik]], textposition="outside",
                                   customdata=[c.KLV.get(k, "-") for k in d.kode], hovertemplate="%{y}: %{x:.2f}<br>Prioritas layanan: %{customdata}<extra></extra>"))
            fig.add_vline(x=float(D.jatim(c, y)[ik]), line_dash="dash", annotation_text="Jatim"); fig.update_yaxes(autorange="reversed"); fig.update_xaxes(title_text=lbl)
            if len(c.K):
                for lv in ["Tinggi", "Sedang", "Rendah"]:
                    fig.add_trace(go.Bar(x=[None], y=[None], marker_color=LVCOL[lv], name=f"Prioritas {lv.lower()}", showlegend=True))
                fig.update_layout(legend=dict(orientation="h", y=1.02, x=0))
            i = _click(ui.show(fig, f"ls_dd_c2_{dr['tipe']}_{y}_{ik}", max(280, 24 * len(d) + 60), select=True))
            if i is not None:
                _set(tipe=dr["tipe"], kode=d.kode[i], nama=d.nama[i]); st.rerun()
            rows = d[["kode", "nama", "tipe", "tahun", ik]]
        elif level == 3:
            profil(c, dr["kode"])
            ui.card_title(f"Level 3: {dr['nama']}, menurut jenis kelamin", f"{lbl}, {y}, dibanding Jawa Timur. Klik laki-laki atau perempuan untuk melihat tempat berobat dan alasan tidak berobat.")
            Lm, Pm = D.long_df(y, "laki_laki"), D.long_df(y, "perempuan")
            v = lambda L, k: D.nilai_long(L, k, ik)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=["Laki-laki", "Perempuan"], y=[v(Lm, dr["kode"]), v(Pm, dr["kode"])], name=dr["nama"], marker_color=PAL["terra"]))
            fig.add_trace(go.Bar(x=["Laki-laki", "Perempuan"], y=[v(Lm, "00"), v(Pm, "00")], name="Jawa Timur", marker_color="#8A97A6"))
            fig.update_traces(texttemplate="%{y:.1f}", textposition="outside"); fig.update_layout(barmode="group"); fig.update_yaxes(title_text=lbl)
            i = _click(ui.show(fig, f"ls_dd_c3_{dr['kode']}_{y}_{ik}", 320, select=True))
            if i is not None:
                _set(tipe=dr["tipe"], kode=dr["kode"], nama=dr["nama"], sex=["laki_laki", "perempuan"][i]); st.rerun()
            rows = pd.DataFrame([{"wilayah": dr["nama"], "jenis_kelamin": s, "tahun": y, "nilai": v(L, dr["kode"]), "jatim": v(L, "00")} for s, L in [("laki_laki", Lm), ("perempuan", Pm)]])
        else:
            profil(c, dr["kode"])
            ui.card_title(f"Level 4: {dr['nama']}, {SEXL[dr['sex']].lower()}", f"{y}. Kiri: tempat berobat jalan. Kanan: alasan tidak berobat jalan. Keduanya dibanding Jawa Timur (%).")
            tempat, alasan = D.rincian(y, dr["sex"], dr["kode"])
            a, b = st.columns(2)
            for col, df, mp, title, key in [(a, tempat, TEMPAT, "Tempat berobat jalan", "t"), (b, alasan, ALASAN, "Alasan tidak berobat jalan", "a")]:
                with col:
                    st.markdown(f"**{title}**")
                    x = df[df.kode == dr["kode"]]; z = df[df.kode == "00"]
                    fig = go.Figure()
                    fig.add_trace(go.Bar(y=list(mp.values()), x=[float(x[k].iloc[0]) if len(x) and has(x[k].iloc[0]) else None for k in mp], orientation="h", name=dr["nama"], marker_color=PAL["terra"]))
                    fig.add_trace(go.Bar(y=list(mp.values()), x=[float(z[k].iloc[0]) if len(z) and has(z[k].iloc[0]) else None for k in mp], orientation="h", name="Jawa Timur", marker_color="#8A97A6"))
                    fig.update_traces(texttemplate="%{x:.1f}", textposition="outside"); fig.update_layout(barmode="group"); fig.update_yaxes(autorange="reversed")
                    ui.show(fig, f"ls_dd_c4{key}_{dr['kode']}_{dr['sex']}_{y}", 430)
            xa = alasan[alasan.kode == dr["kode"]]
            if len(xa) and not has(xa["mengobati_sendiri"].iloc[0]):
                msgs.append(f"{dr['nama']} ({SEXL[dr['sex']].lower()}) tidak punya lansia yang tidak berobat pada {y}, sehingga grafik alasan kosong.")
            if y in MULTI_YEARS:
                msgs.append(WARN_MULTI)
            rows = tempat.assign(jenis_kelamin=dr["sex"])
        ui.notes(list(dict.fromkeys(msgs)))
        ui.src(sumber_html(["ke_rs", "mengobati_sendiri"] if level == 4 else [ik], [y], f"Warna batang: klaster K-Means {c.KT}." if level == 2 and len(c.K) else ""))
        if len(rows):
            ui.export_df(rows, f"drilldown_level{level}_{y}")
