"""
What-if analysis umum: bandingkan kondisi faktual dengan skenario perubahan indikator klaster (dalam persen).

Klaster skenario ditentukan dengan menstandardisasi nilai skenario (rata-rata dan simpangan baku data faktual) lalu
menempatkan wilayah pada pusat klaster terdekat. Hanya wilayah yang hasil penempatannya BERBEDA dari penempatan
faktualnya yang dihitung "berpindah", jadi perbedaan kecil antara klaster asli dan penempatan pusat terdekat
tidak menimbulkan perpindahan palsu.
"""
import html as _h
import re

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from core.format import angka
from core.grafik import terang
from core.theme import AKSEN
from core.ui import html, kepala_kartu, pill, skala_kpi


def _terdekat(z, pusat):
    jarak = ((z[:, None, :] - pusat.values[None, :, :]) ** 2).sum(axis=2)
    return pusat.index.values[jarak.argmin(axis=1)]


def hitung_skenario(kl: pd.DataFrame, kolom: list, persen: dict, terpilih: pd.Series, kolom_persen=()) -> pd.DataFrame:
    x = kl[kolom].astype(float)
    x = x.fillna(x.median())
    rata, sd = x.mean(), x.std(ddof=0).replace(0, 1)
    pusat = ((x - rata) / sd).groupby(kl["label"]).mean()

    s = x.copy()
    for c in kolom:
        s.loc[terpilih, c] = x.loc[terpilih, c] * (1 + persen[c] / 100)
        if c in kolom_persen:
            s[c] = s[c].clip(upper=100)
    out = kl.copy()
    for c in kolom:
        out[c + "_skenario"] = s[c]
    pred_awal = _terdekat(((x - rata) / sd).values, pusat)
    pred_skenario = _terdekat(((s - rata) / sd).values, pusat)
    out["label_skenario"] = np.where(pred_skenario != pred_awal, pred_skenario, out["label"])
    return out


def _reset(prefix, kolom):
    for c in kolom:
        st.session_state[f"{prefix}_wi_{c}"] = 0


def render_whatif(S, kl: pd.DataFrame):
    kolom = list(S.fitur)
    kolom_persen = {c for c, nama in S.fitur.items() if "%" in nama}
    p = f"{S.kunci}"
    opsi_lingkup = ["Seluruh Jawa Timur"] + [f"Klaster {x}" for x in S.urut_label] + ["Pilih wilayah sendiri"]

    with st.container(key="card-whatif"):
        kepala_kartu("What-if analysis", f"kondisi faktual vs skenario · data klaster {S.tahun_klaster}")
        html('<div class="catatan" style="margin:0 0 10px">Geser persentase perubahan, lalu lihat dampaknya pada rata-rata '
             'dan pada klaster wilayah. Ini simulasi, bukan prakiraan.</div>')

        c0, c1 = st.columns([1.1, 2], gap="medium")
        with c0:
            lingkup = st.selectbox("Terapkan skenario pada", opsi_lingkup, key=f"{p}_wi_lingkup")
            wil = []
            if lingkup == "Pilih wilayah sendiri":
                wil = st.multiselect("Wilayah", sorted(kl["kabupaten_kota"]), key=f"{p}_wi_wilayah",
                                     placeholder="Pilih satu atau lebih wilayah")
            st.button("Kembalikan ke faktual", on_click=_reset, args=(p, kolom), width="stretch", key=f"{p}_wi_reset")
        persen = {}
        with c1:
            a, b = st.columns(2, gap="medium")
            for i, c in enumerate(kolom):
                with (a if i % 2 == 0 else b):
                    persen[c] = st.slider(S.fitur[c], -30, 30, 0, step=1, format="%d%%", key=f"{p}_wi_{c}")

        if lingkup == "Seluruh Jawa Timur":
            terpilih = pd.Series(True, index=kl.index)
        elif lingkup == "Pilih wilayah sendiri":
            terpilih = kl["kabupaten_kota"].isin(wil)
        else:
            terpilih = kl["label"] == lingkup.replace("Klaster ", "", 1)
        if not terpilih.any():
            html('<div class="catatan">Pilih minimal satu wilayah untuk melihat skenario.</div>')
            return
        if all(v == 0 for v in persen.values()):
            html('<div class="catatan">Semua perubahan masih 0%, jadi skenario sama dengan kondisi faktual. '
                 'Geser salah satu penggeser di atas.</div>')

        sk = hitung_skenario(kl, kolom, persen, terpilih, kolom_persen)

        st.write("")
        for baris in range(0, len(kolom), 4):
            kunci4 = kolom[baris:baris + 4]
            cols = st.columns(4, gap="small")
            for col, c in zip(cols, kunci4):
                f, s = sk[c].mean(), sk[c + "_skenario"].mean()
                sel = s - f
                kelas = "delta-naik" if sel > 1e-9 else "delta-turun" if sel < -1e-9 else "delta-nol"
                m = re.search(r"\(([^)]*)\)\s*$", S.fitur[c])
                satuan = m.group(1) if m else ""
                judul = re.sub(r"\s*\([^)]*\)\s*$", "", S.fitur[c])
                tanda = "+" if sel > 1e-9 else ""
                if satuan == "Rp":      # rupiah ditulis dengan "Rp" di depan angka, tanpa desimal
                    nilai_html, fakt, dlt = "Rp " + angka(s, 0), "Rp " + angka(f, 0), tanda + "Rp " + angka(sel, 0)
                else:
                    nilai_html = f'{angka(s, 2)}<small style="font-size:14px"> {_h.escape(satuan)}</small>'
                    fakt, dlt = angka(f, 2), tanda + angka(sel, 2)
                n, kls = skala_kpi(nilai_html)
                col.markdown(
                    f'<div class="kpi" style="min-height:150px;margin-bottom:8px"><div class="kpi-top"><span>'
                    f'{_h.escape(judul)}</span></div><div><div class="kpi-val" style="--n:{n}"><span class="v {kls}">{nilai_html}</span></div>'
                    f'<div class="kpi-sub">faktual {fakt} · <span class="{kelas}">{dlt}</span>'
                    f'</div></div></div>', unsafe_allow_html=True)

        st.write("")
        kiri, kanan = st.columns([1.1, 1.2], gap="medium")
        with kiri:
            faktual = kl["label"].value_counts().reindex(S.urut_label).fillna(0).astype(int)
            skenario = sk["label_skenario"].value_counts().reindex(S.urut_label).fillna(0).astype(int)
            fig = go.Figure()
            fig.add_trace(go.Bar(x=S.urut_label, y=faktual.values, name="Faktual", marker_color="#A7D8CE",
                                 marker_cornerradius=6, text=faktual.values, textposition="outside", cliponaxis=False))
            fig.add_trace(go.Bar(x=S.urut_label, y=skenario.values, name="Skenario", marker_color=AKSEN,
                                 marker_cornerradius=6, text=skenario.values, textposition="outside", cliponaxis=False))
            terang(fig, 330)
            y_atas = max(int(faktual.max()), int(skenario.max()), 1) * 1.22
            tick_lbl = []
            for x in S.urut_label:
                if len(x) > 10 and " " in x:
                    mid = min((i for i, ch in enumerate(x) if ch == " "), key=lambda i: abs(i - len(x) / 2))
                    tick_lbl.append(x[:mid] + "<br>" + x[mid + 1:])
                else:
                    tick_lbl.append(x)
            fig.update_layout(barmode="group", bargap=0.3, legend=dict(orientation="h", y=1.03, yanchor="bottom", x=0, title_text=""),
                              margin=dict(l=4, r=4, t=50, b=10))
            fig.update_yaxes(title_text="Jumlah wilayah", range=[0, y_atas])
            fig.update_xaxes(showgrid=False, tickangle=0, tickmode="array", tickvals=list(S.urut_label), ticktext=tick_lbl)
            st.plotly_chart(fig, width="stretch", config={"displayModeBar": False}, key=f"{p}_wi_chart")
        with kanan:
            pindah = sk[sk["label"] != sk["label_skenario"]]
            if pindah.empty:
                html('<div class="catatan" style="margin-top:14px">Tidak ada wilayah yang berpindah klaster pada skenario ini. '
                     'Perubahan yang lebih besar mungkin diperlukan agar klaster berubah.</div>')
            else:
                warna = S.warna_label
                baris = ""
                for r in pindah.sort_values("kabupaten_kota").itertuples():
                    baris += (f'<tr><td>{_h.escape(r.kabupaten_kota)}</td><td>{pill(r.label, warna.get(r.label, "#9AA0A6"))}</td>'
                              f'<td>→</td><td>{pill(r.label_skenario, warna.get(r.label_skenario, "#9AA0A6"))}</td></tr>')
                html(f'<div class="catatan" style="margin:0 0 6px"><b>{len(pindah)}</b> wilayah berpindah klaster</div>'
                     f'<div class="tbl-wrap pendek"><table class="tbl"><thead><tr><th>WILAYAH</th><th>FAKTUAL</th><th></th>'
                     f'<th>SKENARIO</th></tr></thead><tbody>{baris}</tbody></table></div>')
        html('<div class="catatan">Klaster skenario ditentukan dari pusat klaster terdekat pada data yang distandardisasi, '
             'sehingga perpindahan klaster adalah perkiraan, bukan hasil klastering ulang.'
             + (f' {S.catatan_whatif}' if S.catatan_whatif else '') + '</div>')
