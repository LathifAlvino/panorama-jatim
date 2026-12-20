"""Tab What If: ubah komponen prioritas di wilayah pilihan lalu lihat dampaknya pada indeks dan peringkat."""
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import sumber_html
from topik.kesehatan_lansia.gaya import PAL, num

KOMP = {"keluhan": ("Keluhan kesehatan (%)", 1), "tidak_berobat": ("Tidak berobat jalan (%)", 1), "mengobati_sendiri": ("Mengobati sendiri (%)", 1), "faskes": ("Berobat ke puskesmas/RS (%)", -1)}
SK = {"keluhan": ("Ubah keluhan kesehatan (poin)", 0.0), "tidak_berobat": ("Ubah % tidak berobat jalan (poin)", -5.0), "mengobati_sendiri": ("Ubah % mengobati sendiri (poin)", 0.0),
      "faskes": ("Ubah % berobat ke puskesmas/RS (poin)", 5.0)}
PRESET = {"Edukasi swamedikasi": dict(keluhan=0.0, tidak_berobat=-5.0, mengobati_sendiri=-10.0, faskes=0.0), "Perkuat puskesmas/RS": dict(keluhan=0.0, tidak_berobat=-5.0, mengobati_sendiri=0.0, faskes=10.0),
          "Gabungan": dict(keluhan=-3.0, tidak_berobat=-8.0, mengobati_sendiri=-8.0, faskes=8.0), "Kembali ke awal": dict(keluhan=0.0, tidak_berobat=-5.0, mengobati_sendiri=0.0, faskes=5.0)}


def _preset(o):
    for k, v in o.items():
        st.session_state[f"ls_s_{k}"] = v


def _pick(names):
    st.session_state["ls_wi_sel"] = list(names)


def indeks(df, w, lo, hi):
    s = np.zeros(len(df))
    for k, (_, sign) in KOMP.items():
        n = ((df[k] - lo[k]) / ((hi[k] - lo[k]) or 1)).clip(0, 1).to_numpy() * 100
        s += w[k] * (n if sign > 0 else 100 - n)
    return s


def render(c):
    y = c.y; ss = st.session_state
    base = c.kab[c.kab.tahun == y].copy().reset_index(drop=True); base["mengobati_sendiri"] = base.mengobati_sendiri.fillna(0); base["faskes"] = base.ke_puskesmas + base.ke_rs
    lo = {k: float(base[k].min()) for k in KOMP}; hi = {k: float(base[k].max()) for k in KOMP}
    for k in KOMP:
        ss.setdefault(f"ls_w_{k}", 25); ss.setdefault(f"ls_s_{k}", SK[k][1])
    raw = {k: float(ss[f"ls_w_{k}"]) for k in KOMP}; tot = sum(raw.values())
    w = {k: v / tot for k, v in raw.items()} if tot else {k: .25 for k in KOMP}
    a0 = indeks(base, w, lo, hi); top5 = list(base.nama.iloc[np.argsort(-a0)[:5]])
    if ss.get("ls_wi_year") != y:
        ss["ls_wi_year"] = y; ss["ls_wi_sel"] = top5
    ss["ls_wi_sel"] = [n for n in ss.get("ls_wi_sel", []) if n in set(base.nama)]
    c1, c2 = st.columns(2, gap="medium")
    with c1.container(key="card-ls-wi-wilayah"):
        ui.card_title("1. Wilayah yang mendapat intervensi", "Awalnya 5 wilayah paling rentan. Pakai tombol pilih cepat atau ubah manual.")
        b = st.columns(3)
        b[0].button("5 paling rentan", on_click=_pick, args=(top5,), width="stretch", key="ls_pk1")
        b[1].button("Klaster tinggi", on_click=_pick, args=(list(base[base.kode.map(c.KLV) == "Tinggi"].nama),), width="stretch", key="ls_pk2")
        b[2].button("Wilayah fokus", on_click=_pick, args=(list(base[base.kode == c.fokus].nama),), width="stretch", key="ls_pk3")
        b = st.columns(3)
        b[0].button("Semua kota", on_click=_pick, args=(list(base[base.tipe == "Kota"].nama),), width="stretch", key="ls_pk4")
        b[1].button("Semua kabupaten", on_click=_pick, args=(list(base[base.tipe == "Kabupaten"].nama),), width="stretch", key="ls_pk5")
        b[2].button("Kosongkan", on_click=_pick, args=([],), width="stretch", key="ls_pk6")
        st.multiselect("Wilayah terpilih", list(base.nama), key="ls_wi_sel", label_visibility="collapsed")
    with c2.container(key="card-ls-wi-skenario"):
        ui.card_title("2. Skenario perubahan", "Berlaku untuk wilayah terpilih. Skenario siap pakai:")
        b = st.columns(4)
        for i, (t, o) in enumerate(PRESET.items()):
            b[i].button(t, on_click=_preset, args=(o,), width="stretch", key=f"ls_pre{i}")
        s1, s2 = st.columns(2)
        for i, k in enumerate(KOMP):
            (s1 if i % 2 == 0 else s2).slider(SK[k][0], -15.0, 15.0, step=0.5, key=f"ls_s_{k}")
    with st.expander("3. Bobot komponen indeks (awalnya sama, 25% masing-masing)"):
        cols = st.columns(4)
        for i, k in enumerate(KOMP):
            cols[i].slider(KOMP[k][0], 0, 100, key=f"ls_w_{k}")
        if not tot:
            st.error("Jumlah bobot nol. Naikkan minimal satu bobot.")
            return
    sel = set(ss["ls_wi_sel"])
    sc = base.copy(); m = sc.nama.isin(sel)
    for k in KOMP:
        sc.loc[m, k] = (sc.loc[m, k] + ss[f"ls_s_{k}"]).clip(0, 100)
    a, b = indeks(base, w, lo, hi), indeks(sc, w, lo, hi)
    rank = lambda v: pd.Series(v).rank(ascending=False, method="min").astype(int).to_numpy()
    ra, rb = rank(a), rank(b)
    al = pd.DataFrame({"Wilayah": base.nama, "Tipe": base.tipe, "pilih": m, "Indeks faktual": a, "Indeks skenario": b, "Selisih": b - a, "Peringkat faktual": ra, "Peringkat skenario": rb,
                       "Tak berobat/100 faktual": base.keluhan * base.tidak_berobat / 100, "Tak berobat/100 skenario": sc.keluhan * sc.tidak_berobat / 100})
    P = al[al.pilih].copy(); P["_abs"] = P.Selisih.abs(); P = P.sort_values(["_abs", "Indeks skenario"], ascending=False).drop(columns="_abs")
    mP0, mP1 = (P["Indeks faktual"].mean(), P["Indeks skenario"].mean()) if len(P) else (0, 0); tk0, tk1 = (P["Tak berobat/100 faktual"].mean(), P["Tak berobat/100 skenario"].mean()) if len(P) else (0, 0)
    if len(P):
        gain = (P["Peringkat skenario"] - P["Peringkat faktual"]); bi = gain.idxmax(); best, g = P.loc[bi, "Wilayah"], int(gain.max())
    k = st.columns(4)
    ui.kpi(k[0], "Indeks rata-rata, seluruh wilayah", num(b.mean(), 1), f"faktual {num(a.mean(), 1)}", "blue", "◎", float(b.mean() - a.mean()), True)
    ui.kpi(k[1], "Indeks rata-rata, wilayah terpilih", num(mP1, 1), f"faktual {num(mP0, 1)}", "green", "✓", float(mP1 - mP0), True)
    ui.kpi(k[2], "Sakit tak berobat, % seluruh lansia (terpilih)", num(tk1, 1) + "%", f"faktual {num(tk0, 1)}%", "orange", "◷", float(tk1 - tk0), True)
    ui.kpi(k[3], "Peringkat paling membaik", f"{'+' if g > 0 else ''}{g} posisi" if len(P) else "-", f"{best} (1 = paling rentan)" if len(P) else "pilih wilayah", "red", "↗")
    if not len(P):
        st.info("Pilih minimal satu wilayah untuk mensimulasikan intervensi.")
        return
    arah = "turun" if mP1 < mP0 else "naik" if mP1 > mP0 else "tidak berubah"
    st.markdown(f'<div class="note">Skenario: indeks rata-rata {len(P)} wilayah terpilih {arah} {num(abs(mP1 - mP0), 1)} poin ({num(mP0, 1)} menjadi {num(mP1, 1)}). Indeks 0-100, makin tinggi makin rentan. '
                f'Wilayah yang tidak dipilih tetap pada nilai faktual, tetapi peringkatnya bisa bergeser.</div>', unsafe_allow_html=True)
    with ui.kartu("wi-hasil"):
        top = P.head(8)
        ui.card_title("Indeks faktual vs skenario", f"Menampilkan {len(top)} wilayah dengan perubahan terbesar dari {len(P)} yang dipilih." if len(P) > 8 else "Wilayah terpilih")
        fig = go.Figure()
        fig.add_trace(go.Bar(y=top.Wilayah, x=top["Indeks faktual"], orientation="h", name="Faktual", marker_color="#8A97A6"))
        fig.add_trace(go.Bar(y=top.Wilayah, x=top["Indeks skenario"], orientation="h", name="Skenario", marker_color=PAL["terra"]))
        fig.update_layout(barmode="group"); fig.update_yaxes(autorange="reversed")
        ui.show(fig, "ls_wi_chart", max(240, 44 * len(top) + 80))
        comp = pd.DataFrame([{"Komponen (rata-rata wilayah terpilih)": KOMP[k][0], "Faktual": round(float(base.loc[m, k].mean()), 2), "Skenario": round(float(sc.loc[m, k].mean()), 2),
                              "Selisih (poin)": round(float(sc.loc[m, k].mean() - base.loc[m, k].mean()), 2)} for k in KOMP])
        st.dataframe(comp, hide_index=True, width="stretch")
        semua = st.checkbox(f"Tampilkan semua wilayah terpilih ({len(P)})", key="ls_wi_all") if len(P) > 5 else True
        st.dataframe((P if semua else P.head(5)).drop(columns="pilih").round(2), hide_index=True, width="stretch")
        ui.src(sumber_html(["keluhan", "tidak_berobat", "mengobati_sendiri", "ke_puskesmas", "ke_rs"], [y], "Skenario adalah asumsi pengguna (contoh angka, bukan target program); indeks dihitung ulang di dashboard."))
        ui.export_df(al.drop(columns="pilih").round(3), "whatif_hasil")
