"""Bagian P1: Faktor yang berkaitan dengan kemiskinan (regresi linear berganda, OLS panel 2020-2025)."""
import math
import numpy as np
import pandas as pd
import streamlit as st
from scipy.stats import mannwhitneyu
from topik.kemiskinan.kawan.core import charts as c, data as d, insights as I, state as ss, style as sy
from topik.kemiskinan.kawan.core.format import daftar, idn, pct, sgn, tabel_idn
from . import common

# nilai asli (dipakai What-If dan tabel nilai): PDRB dalam ribu Rp, garis kemiskinan dalam Rp
RAW = {"ls": "ls", "pe": "pe", "lnp": "pdrb", "tpt": "tpt", "gk": "gk_rp", "ahh": "ahh"}
# nilai pada skala model (dipakai riwayat faktor): PDRB dalam ln
NAT = {"ls": "ls", "pe": "pe", "lnp": "lnp", "tpt": "tpt", "gk": "gk_rp", "ahh": "ahh"}
LAB = {"ls": "Lama sekolah (tahun)", "pe": "Pertumbuhan ekonomi (%)", "lnp": "PDRB per kapita (ln)", "tpt": "TPT (%)",
       "gk": "Garis kemiskinan (Rp)", "ahh": "Angka harapan hidup (tahun)"}

# warna: koral = menaikkan / lebih miskin, teal = menurunkan / lebih baik, abu-biru = sesuai prediksi. Signifikansi = pudar atau penuh.
KAT_WARNA = {d.KAT_MISKIN: c.CORAL, d.KAT_SESUAI: c.ABU, d.KAT_BAIK: c.TEAL}
LEG_KAT = [(k, KAT_WARNA[k]) for k in d.KATEGORI]
LEG_ARAH = [("Menaikkan kemiskinan", c.CORAL), ("Menurunkan kemiskinan", c.TEAL)]
LEG_SIG = [("Warna penuh = signifikan (p < 0,05)", c.SLATE, 1.0), ("Pudar = tidak signifikan", c.SLATE, c.OPAK_NS)]


def _m():
    return d.ols()["data"]


def _warna_arah(v):
    return c.CORAL if v > 0 else c.TEAL


def _sig(keys=None):
    p = d.ols()["coef"].p
    return [bool(p[k] < .05) for k in (keys or d.KEYS)]


def _nilai(k, v):
    """Nilai faktor pada skala model: PDRB sebagai ln, garis kemiskinan dalam Rp."""
    if k == "lnp":
        return idn(v, 2) + " (ln)"
    return "Rp" + idn(v, 0) if k == "gk" else idn(v, 2)


def _raw(k, v):
    return f"Rp{idn(v, 0)} ribu" if k == "lnp" else "Rp" + idn(v, 0) if k == "gk" else idn(v, 2)


def _sig_tahun():
    p = d.ols_per_tahun()
    return int((p.p_ls < .05).sum()), len(p)


def _sub(teks):
    st.markdown(f'<div class="sub">{teks}</div>', unsafe_allow_html=True)


def _p(x):
    return "< 0,001" if x < .001 else idn(x, 3)


# ------------------------------------------------------------------ RINGKASAN
def ringkasan():
    o, f = d.ols(), d.panel_full()
    f = f[f.tahun >= 2020]
    flt = ss.filter_bar("fk", d.YEARS_X, tahun_radio=True)
    t, names, lab = flt["tahun"], flt["names"], flt["label"]
    semua = f[f.tahun == t]
    cur = semua[semua.wilayah.isin(names)]
    cp = cur.set_index("wilayah")
    n = len(cur)
    beta = d.beta_std()
    kuat = beta.abs().idxmax()
    rm = d.rmse()

    prev = f[(f.tahun == t - 1) & f.wilayah.isin(names)].pm.mean() if t > 2020 else None
    awal = f[(f.tahun == 2020) & f.wilayah.isin(names)].set_index("wilayah").pm
    k = st.columns(4)
    with k[0]:
        sy.kpi("Rata-rata persentase penduduk miskin", pct(cur.pm.mean()), I._ubah(cur.pm.mean() - prev) + f" vs {t - 1}" if prev is not None else "Tahun pertama dalam model",
               f"Rata-rata sederhana persentase penduduk miskin dari {n} wilayah pada {t}.")
    with k[1]:
        if t > 2020:
            sy.kpi("Wilayah dengan kemiskinan naik sejak 2020", f"{int((cp.pm > awal.reindex(cp.index)).sum())}", f"dari {n} wilayah",
                   f"Jumlah wilayah yang tingkat kemiskinannya pada {t} lebih tinggi daripada 2020.")
        else:
            sy.kpi("Wilayah dengan kemiskinan naik sejak 2020", "—", "2020 adalah tahun dasar")
    with k[2]:
        if n > 1:
            sy.kpi("Rentang antarwilayah", f"{idn(cur.pm.max() - cur.pm.min(), 1)} poin", f"{idn(cur.pm.min(), 1)}% – {idn(cur.pm.max(), 1)}% · SD {idn(cur.pm.std(), 1)}",
                   "Selisih persentase penduduk miskin tertinggi dan terendah, dan simpangan baku antarwilayah.")
        else:
            sy.kpi("Rentang antarwilayah", "—", "Satu wilayah dipilih")
    with k[3]:
        sy.kpi("Faktor terkuat", d.VARS[kuat], f"Beta standar {idn(beta[kuat], 2)} · R² {idn(o['r2'], 3)}",
               "Beta standar: perubahan persentase penduduk miskin (dalam simpangan baku) bila faktor naik 1 simpangan baku (OLS panel 2020–2025). R² berlaku untuk seluruh Jatim.",
               dark=True, kecil=True)

    sy.insight("Insight", I.ringkasan(t, names, lab))

    # peta + posisi terhadap prediksi
    a, b = st.columns([1.55, 1])
    with a:
        st.subheader("Peta wilayah")
        mode = st.radio("Peta menampilkan", ["Persentase penduduk miskin aktual", "Selisih aktual − prediksi", "Lama sekolah (pembanding)"], horizontal=True, key="fk_peta")
        m = _m()
        yr = semua.set_index("wilayah")
        ada = yr.index.isin(names)
        if mode.startswith("Persentase"):
            _sub("Warna makin tua = persentase penduduk miskin makin tinggi. Rentang warna sama untuk semua tahun, jadi antartahun bisa dibandingkan.")
            ss.peta_panel(yr.pm.where(ada), "fk_map", "Persentase penduduk miskin", rng=(float(m.pm.min()), float(m.pm.max())), sel=names[0] if n == 1 else None)
        elif mode.startswith("Selisih"):
            _sub("Koral = lebih miskin dari prediksi model, teal = lebih baik dari prediksi, putih = sesuai prediksi.")
            mx = float(m.resid.abs().max())
            ss.peta_panel(yr.resid.where(ada), "fk_map", "Aktual − prediksi (poin)", unit="", diverging=True, rng=(-mx, mx), sel=names[0] if n == 1 else None)
        else:
            _sub("Warna makin tua = lama sekolah makin tinggi. Bandingkan dengan peta persentase penduduk miskin: pola keduanya berlawanan, sesuai koefisien lama sekolah yang negatif.")
            ss.peta_panel(yr.ls.where(ada), "fk_map", "Lama sekolah (tahun)", unit=" tahun", rng=(float(m.ls.min()), float(m.ls.max())), sel=names[0] if n == 1 else None)
    with b:
        st.subheader("Posisi terhadap prediksi")
        _sub(f"Jumlah wilayah menurut selisih aktual − prediksi, {t}, {lab}; selisih kurang dari ±{idn(rm, 2)} poin (RMSE model) dianggap sesuai prediksi.")
        kat = cur.resid.map(d.kategori_selisih).value_counts()
        c.donut(d.KATEGORI, [int(kat.get(x, 0)) for x in d.KATEGORI], [KAT_WARNA[x] for x in d.KATEGORI], f"{n} wilayah", "fk_donut", h=430)

    # KPI TPT
    st.subheader("KPI TPT")
    tp = cp.tpt
    pt = f[(f.tahun == t - 1) & f.wilayah.isin(names)].tpt.mean() if t > 2020 else None
    kot, kab = semua[semua.jenis == "Kota"].tpt.mean(), semua[semua.jenis == "Kabupaten"].tpt.mean()
    cf, pv = o["coef"].koef["tpt"], o["coef"].p["tpt"]
    q = st.columns(4)
    with q[0]:
        sy.kpi("Rata-rata TPT", pct(tp.mean(), 2), I._ubah(tp.mean() - pt) + f" vs {t - 1}" if pt is not None else "Tahun pertama dalam model", f"Rata-rata TPT {n} wilayah pada {t}.")
    with q[1]:
        sy.kpi("Rentang TPT", f"{idn(tp.min(), 1)}% – {idn(tp.max(), 1)}%", f"{d.short(tp.idxmin())} dan {d.short(tp.idxmax())}" if n > 1 else "Satu wilayah dipilih",
               "TPT terendah dan tertinggi di wilayah yang dipilih.", kecil=True)
    with q[2]:
        sy.kpi("Kota vs kabupaten", f"{idn(kot, 1)}% vs {idn(kab, 1)}%", f"Rata-rata TPT {t}, seluruh Jawa Timur", kecil=True)
    with q[3]:
        sy.kpi("Pengaruh TPT ke persentase penduduk miskin", "Signifikan" if pv < .05 else "Tidak signifikan", f"Koefisien {sgn(cf, 3)} · p = {idn(pv, 3)}", dark=True, kecil=True)
    r = float(_m().tpt.corr(_m().pm))
    if r < 0 and pv >= .05:
        sy.note(f"TPT berkorelasi negatif dengan persentase penduduk miskin (r = {idn(r, 2)}), tetapi di model pengaruhnya tidak signifikan dan tandanya tidak stabil antartahun. "
                "Dugaan bahwa kota punya TPT lebih tinggi sekaligus kemiskinan lebih rendah sudah diuji dengan menambah variabel jenis wilayah (kota/kabupaten) "
                "dan tidak didukung data.")
    with st.expander(f"Peringkat TPT {t}"):
        x, y = st.columns(2)
        for col, df, judul in ((x, tp.sort_values(ascending=False).head(5), "Lima tertinggi"), (y, tp.sort_values().head(5), "Lima terendah")):
            col.markdown(f"**{judul}**")
            col.dataframe(pd.DataFrame({"Wilayah": [d.short(w) for w in df.index], "TPT (%)": [idn(v, 2) for v in df.values]}), hide_index=True)

    # tren + pengaruh faktor
    a, b = st.columns([3, 2])
    with a:
        st.subheader("Tren aktual dan prediksi")
        _sub("Garis putus-putus adalah prediksi model.")
        g = f[f.wilayah.isin(names)].groupby("tahun")[["pm", "fitted"]].mean()
        c.garis([dict(name="Aktual", x=g.index, y=g.pm, color=c.NAVY), dict(name="Prediksi model", x=g.index, y=g.fitted.values, color=c.MID, dash="dash")], "fk_tren")
        if n == len(semua):
            _sub(f"Garis berhimpit karena model memuat variabel tahun; ketepatan model dinilai di tingkat wilayah (RMSE {idn(rm, 2)} poin).")
    with b:
        st.subheader("Pengaruh tiap faktor")
        _sub("Beta standar: perubahan persentase penduduk miskin (dalam simpangan baku) bila faktor naik 1 simpangan baku. Warna = arah, pudar = tidak signifikan.")
        c.hbar([d.VARS[x] for x in d.KEYS], beta[d.KEYS].values, "fk_ef", [_warna_arah(beta[x]) for x in d.KEYS], dec=2,
               legend_items=LEG_ARAH + LEG_SIG, signif=_sig(), h=420)


# ------------------------------------------------------------------ DRILLDOWN
def _tahun_dd(n):
    y0 = st.session_state.get("dd_fk_y", d.YEARS_X[-1])
    y = st.selectbox("Tahun", d.YEARS_X, index=d.YEARS_X.index(y0), key=f"ddth_{n}")
    st.session_state["dd_fk_y"] = y
    return y


def _kepala(n, nama, judul, petunjuk, s, tahun=True):
    """Judul level di kiri, pilihan tahun di kanan (satu baris supaya panel di bawahnya tidak terdorong)."""
    a, b = st.columns([4, 1.3], vertical_alignment="bottom")
    y = None
    if tahun:
        with b:
            y = _tahun_dd(s["n"])
    with a:
        sy.level(n, nama, judul.replace("{y}", str(y)), petunjuk)   # tahun terpilih selalu tertulis di judul
    return y


def drilldown():
    """Lima level: Jawa Timur → Kota vs kabupaten → Daftar kab/kota → Satu wilayah → Riwayat faktor. Setiap batang bisa diklik."""
    mk = "dd_fk"
    s = common.init(mk, dict(j=None, t=None, w=None, f=None))
    m = _m()
    rm = d.rmse()
    trail = [("Jawa Timur", {})]
    if s["j"]: trail.append(("Kota vs kabupaten", dict(j=1)))
    if s["t"]: trail.append((f"Daftar {s['t'].lower()}", dict(j=1, t=s["t"])))
    if s["w"]: trail.append((d.short(s["w"]), dict(j=1, t=s["t"], w=s["w"])))
    if s["f"]: trail.append((LAB[s["f"]], dict(j=1, t=s["t"], w=s["w"], f=s["f"])))
    common.breadcrumb(mk, s, trail)
    key = lambda b: f"{b}_fk_{s['n']}"
    pv = m.pivot(index="wilayah", columns="tahun", values="pm")

    if not s["j"]:
        rata, sd = m.groupby("tahun").pm.mean(), m.groupby("tahun").pm.std()
        _kepala(1, "Jawa Timur", "Jawa Timur, 2020–2025", "Rata-rata persentase penduduk miskin (batang) dan ketimpangan antarwilayah (garis = simpangan baku). Klik sebuah tahun untuk melihat kota vs kabupaten pada tahun itu.", s, tahun=False)
        hit = c.bar([str(y) for y in d.YEARS_X], rata.values, key("l1"), c.NAVY, line=sd.tolist(), line_name="Simpangan baku antarwilayah (poin)", dec=2, unit="%",
                    bar_name="Rata-rata persentase penduduk miskin", line_dec=2)
        hit = hit or common.manual("Tahun", [str(y) for y in d.YEARS_X], key("m1"))
        naik = [y for y in d.YEARS_X[1:] if rata[y] > rata[y - 1]]
        nk = int((pv[2025] > pv[2020]).sum())
        sy.insight("Insight 2020–2025", [
            f"Rata-rata persentase miskin {pct(rata[2020])} pada 2020 dan {pct(rata[2025])} pada 2025, {I._ubah(rata[2025] - rata[2020])}. "
            f"Simpangan baku antarwilayah {idn(sd[2020], 2)} pada 2020 dan {idn(sd[2025], 2)} pada 2025.",
            f"Dibanding 2020, {nk} dari {len(pv)} wilayah memiliki persentase penduduk miskin yang lebih tinggi pada 2025. "
            + (f"Rata-rata sempat naik pada {daftar(map(str, naik))}, selebihnya turun." if naik else "Rata-rata turun setiap tahun.")])
        if hit:
            st.session_state["dd_fk_y"] = int(hit)
            common.goto(mk, j=1)

    elif not s["t"]:
        y = _kepala(2, "Kota vs kabupaten", "Kota vs kabupaten, {y}", "Klik sebuah batang untuk membuka daftar wilayahnya.", s)
        mt = m[m.tahun == y]
        tipe = ["Kabupaten", "Kota"]
        lab = {f"{x} ({int((mt.jenis == x).sum())} wilayah)": x for x in tipe}
        st.subheader(f"Rata-rata persentase penduduk miskin, {y}")
        hit = c.bar(list(lab), [mt[mt.jenis == x].pm.mean() for x in tipe], key("l2"), c.NAVY, dec=2, unit="%", bar_width=.4, bar_name="Rata-rata persentase penduduk miskin")
        hit = lab.get(hit) or common.manual("Kelompok", tipe, key("m2"))
        kk, ko = mt[mt.jenis == "Kabupaten"], mt[mt.jenis == "Kota"]
        pu = mannwhitneyu(kk.pm, ko.pm).pvalue
        sy.insight(f"Insight {y}", [
            f"Pada {y}, rata-rata kabupaten {pct(kk.pm.mean())} ({len(kk)} wilayah) dan kota {pct(ko.pm.mean())} ({len(ko)} wilayah), selisih {idn(kk.pm.mean() - ko.pm.mean(), 2)} poin. "
            f"Uji Mann–Whitney memberi p {('= ' + _p(pu)) if pu >= .001 else _p(pu)}, jadi perbedaannya {'nyata' if pu < .05 else 'belum terbukti nyata'} secara statistik.",
            f"Selisih aktual dari prediksi model: kabupaten {sgn(kk.resid.mean())} poin, kota {sgn(ko.resid.mean())} poin. "
            + ("Perbedaan kota dan kabupaten sebagian besar sudah dijelaskan oleh faktor di model." if abs(kk.resid.mean() - ko.resid.mean()) < 1.5
               else "Selisihnya cukup besar, jadi ada hal di luar model yang ikut membedakan kota dan kabupaten.")])
        if hit:
            common.goto(mk, j=1, t=hit)

    elif not s["w"]:
        y = _kepala(3, "Daftar kab/kota", f"Daftar {s['t'].lower()}, {{y}}", f"Diurutkan dari persentase penduduk miskin tertinggi. Warna = selisih aktual − prediksi (batas ±{idn(rm, 2)} poin). Klik batang untuk melihat satu wilayah per tahun.", s)
        r = m[(m.tahun == y) & (m.jenis == s["t"])].set_index("wilayah").sort_values("pm", ascending=False)
        full = {d.short(w): w for w in r.index}
        st.subheader(f"Persentase penduduk miskin per wilayah, {y}")
        hit = c.bar(list(full), r.pm.values, key("l3"), [KAT_WARNA[d.kategori_selisih(v)] for v in r.resid], dec=2, unit="%", legend_items=LEG_KAT)
        hit = hit or common.manual("Wilayah", full, key("m3"))
        mis, baik = r[r.resid > rm].sort_values("resid", ascending=False), r[r.resid < -rm].sort_values("resid")
        turun = (pv.loc[r.index, 2020] - pv.loc[r.index, y]).sort_values(ascending=False)
        bag = []
        if len(mis):
            bag.append(f"Lebih miskin dari prediksi: {daftar(d.short(w) for w in mis.index[:3])}.")
        if len(baik):
            bag.append(f"Lebih baik dari prediksi: {daftar(d.short(w) for w in baik.index[:3])}.")
        if not bag:
            bag.append(f"Tidak ada wilayah yang menyimpang jelas dari prediksi (batas ±{idn(rm, 2)} poin).")
        sy.insight(f"Insight {y}", [
            f"{d.short(r.index[0])} tertinggi ({pct(r.pm.iloc[0])}) dan {d.short(r.index[-1])} terendah ({pct(r.pm.iloc[-1])}) di antara {len(r)} wilayah.",
            " ".join(bag) + (f" Penurunan terbesar sejak 2020 ada di {d.short(turun.index[0])} ({idn(turun.iloc[0], 2)} poin)." if y > 2020 else "")])
        with st.expander(f"Lihat tabel lengkap ({y})"):
            st.dataframe(pd.DataFrame({"Wilayah": [d.short(w) for w in r.index], f"Persentase penduduk miskin {y}": [idn(v, 2) for v in r.pm],
                                       "Perubahan sejak 2020 (poin)": [sgn(v) for v in (r.pm - pv.loc[r.index, 2020])],
                                       "Aktual − prediksi (poin)": [sgn(v) for v in r.resid]}), hide_index=True, height=340)
        if hit:
            common.goto(mk, j=1, t=s["t"], w=full[hit])

    elif not s["f"]:
        w = s["w"]
        y = _kepala(4, "Satu wilayah", f"{d.short(w)}, {{y}}",
                    "Aktual dibanding prediksi model dari tahun ke tahun, lalu kontribusi tiap faktor. Klik batang faktor untuk melihat riwayatnya.", s)
        o = d.ols()
        mt = m[m.tahun == y]
        row = mt[mt.wilayah == w].iloc[0]
        mw = m[m.wilayah == w].set_index("tahun")
        kon = d.kontribusi(w, y)
        c.garis([dict(name="Aktual", x=mw.index, y=mw.pm, color=c.NAVY), dict(name="Prediksi model", x=mw.index, y=mw.fitted, color=c.MID, dash="dash")], "fk_w_tren")
        k = st.columns(4)
        with k[0]:
            sy.kpi(f"Persentase penduduk miskin aktual {y}", pct(row.pm))
        with k[1]:
            sy.kpi(f"Prediksi model {y}", pct(row.fitted))
        with k[2]:
            kat = d.kategori_selisih(row.resid)
            sub = f"{I.arah_selisih(row.resid)} · " + (f"dalam batas ±{idn(rm, 2)} (sesuai prediksi)" if kat == d.KAT_SESUAI else f"melampaui batas ±{idn(rm, 2)}")
            sy.kpi("Aktual − prediksi", f"{sgn(row.resid)} poin", sub)
        with k[3]:
            sy.kpi("Peringkat", f"{int((mt.pm > row.pm).sum()) + 1} dari {len(mt)}", "(1 = termiskin)")
        st.subheader(f"Kontribusi faktor, {y}")
        _sub("Seberapa jauh tiap faktor menaikkan (koral) atau menurunkan (teal) persentase penduduk miskin wilayah ini dibanding rata-rata Jawa Timur. Klik batang untuk membuka riwayat faktornya.")
        lab = {LAB[v]: v for v in d.KEYS}
        hit = c.bar(list(lab), kon[d.KEYS].values, key("l4"), [_warna_arah(v) for v in kon[d.KEYS]], dec=2, signed=True, legend_items=LEG_ARAH + LEG_SIG,
                    bar_name="Kontribusi (poin)", signif=_sig())
        _sub("Garis kemiskinan tidak dibaca sebagai faktor yang bisa digeser: ia ikut menentukan siapa yang dihitung miskin.")
        pil = common.manual("Faktor", list(lab), key("m4"), "Buka")
        hit = lab.get(hit) or lab.get(pil)
        gap = row.pm - mt.pm.mean()
        tahun_resid = mw.resid
        isi = [f"Persentase miskin {d.short(w)} pada {y} {idn(abs(gap), 2)} poin {'di atas' if gap > 0 else 'di bawah'} rata-rata Jatim {y} ({pct(mt.pm.mean())}). "
               f"Berdasarkan kondisi indikatornya, model memperkirakan {idn(abs(kon.sum()), 2)} poin {'di atas' if kon.sum() > 0 else 'di bawah'} rata-rata Jatim; "
               f"sisanya {sgn(gap - kon.sum())} poin adalah selisih dari prediksi. Hubungan ini statistik, bukan sebab-akibat."]
        if len(tahun_resid) == len(d.YEARS_X) and ((tahun_resid > 0).all() or (tahun_resid < 0).all()):
            isi.append(f"Selisih ini konsisten {'lebih buruk' if tahun_resid.iloc[0] > 0 else 'lebih baik'} dari prediksi selama {len(tahun_resid)} tahun "
                       f"(kisaran {sgn(tahun_resid.min())} sampai {sgn(tahun_resid.max())} poin).")
        sy.insight(f"Insight {y}", isi)
        with st.expander(f"Lihat tabel nilai faktor ({y})"):
            b = o["coef"].koef
            nilai_w = {k: (row[NAT[k]] / 1e5 if k == "gk" else row[NAT[k]]) for k in d.KEYS}
            nilai_j = {k: (mt[NAT[k]].mean() / 1e5 if k == "gk" else mt[NAT[k]].mean()) for k in d.KEYS}
            satuan = {"ls": "tahun", "pe": "%", "lnp": "ln (ribu Rp)", "tpt": "%", "gk": "Rp100 ribu", "ahh": "tahun"}
            tab = pd.DataFrame({"Variabel": [d.VARS[k] for k in d.KEYS], "Satuan": [satuan[k] for k in d.KEYS], d.short(w): [nilai_w[k] for k in d.KEYS],
                                "Rata-rata Jatim": [nilai_j[k] for k in d.KEYS], "Selisih": [nilai_w[k] - nilai_j[k] for k in d.KEYS],
                                "Koefisien": [b[k] for k in d.KEYS], "Kontribusi (poin)": [kon[k] for k in d.KEYS]})
            tab = tabel_idn(tab, {d.short(w): 3, "Rata-rata Jatim": 3, "Selisih": 3, "Koefisien": 3, "Kontribusi (poin)": 3})
            tot = {"Variabel": "Total kontribusi", "Satuan": "", d.short(w): "", "Rata-rata Jatim": "", "Selisih": "", "Koefisien": "", "Kontribusi (poin)": idn(kon.sum(), 3)}
            tab = pd.concat([tab, pd.DataFrame([tot])], ignore_index=True)
            st.dataframe(tab, hide_index=True)
            st.caption("Kontribusi = koefisien × (nilai wilayah − rata-rata Jatim), dihitung pada skala model: PDRB per kapita dalam ln (dari ribu Rp), "
                       "garis kemiskinan dalam satuan Rp100 ribu (koefisien 1,32 berlaku per Rp100 ribu).")
        if hit:
            common.goto(mk, j=1, t=s["t"], w=w, f=hit)

    else:
        w, v = s["w"], s["f"]
        y = _kepala(5, "Riwayat faktor", f"{LAB[v]} di {d.short(w)}, {{y}}", "Riwayat faktor ini dibanding rata-rata Jawa Timur, dan kontribusinya ke selisih persentase penduduk miskin dari tahun ke tahun.", s)
        o = d.ols()
        col = NAT[v]
        mw = m[m.wilayah == w].set_index("tahun")
        mt = m[m.tahun == y]
        jt = m.groupby("tahun")[col].mean()
        kn = [d.kontribusi(w, yy)[v] for yy in d.YEARS_X]
        a, b = st.columns(2)
        with a:
            st.subheader("Riwayat faktor")
            _sub(f"{LAB[v]}: {d.short(w)} dan rata-rata Jawa Timur.")
            c.garis([dict(name=d.short(w), x=mw.index, y=mw[col], color=c.NAVY), dict(name="Rata-rata Jatim", x=jt.index, y=jt.values, color=c.BABY, dash="dash")], "fk_det1", unit="", dec=2)
        with b:
            st.subheader("Kontribusi ke persentase penduduk miskin")
            _sub("Poin yang ditambahkan (koral) atau dikurangkan (teal) dibanding rata-rata Jawa Timur.")
            sg = _sig([v])[0]
            c.bar([str(yy) for yy in d.YEARS_X], kn, key("l5"), [_warna_arah(x) for x in kn], clickable=False, dec=2, signed=True, legend_items=LEG_ARAH + LEG_SIG,
                  signif=[sg] * len(kn))
        nilai, rata = float(mt[mt.wilayah == w][col].iloc[0]), float(mt[col].mean())
        awal = float(mw[col].loc[2020])
        pv_, kf = float(o["coef"].p[v]), float(o["coef"].koef[v])
        sy.insight(f"Insight {y}", [
            f"Pada {y}, {I.NAMA[v]} {d.short(w)} {_nilai(v, nilai)}, dibanding rata-rata Jawa Timur {_nilai(v, rata)}. Sejak 2020 nilainya "
            + (f"{'naik' if nilai > awal else 'turun'} dari {_nilai(v, awal)}." if abs(nilai - awal) > 1e-9 else "tidak berubah."),
            f"Pada tahun itu faktor ini {'menaikkan' if kn[d.YEARS_X.index(y)] > 0 else 'menurunkan'} persentase penduduk miskin {d.short(w)} sebesar {idn(abs(kn[d.YEARS_X.index(y)]), 2)} poin dibanding rata-rata Jawa Timur. "
            + (f"Di model, faktor ini signifikan (koefisien {sgn(kf, 3)}, p {_p(pv_) if pv_ < .001 else '= ' + _p(pv_)})." if pv_ < .05
               else f"Di model, faktor ini belum signifikan (p = {_p(pv_)}), jadi kontribusinya dibaca hati-hati.")])


# ------------------------------------------------------------------ WHAT-IF
SPEC = {"ls": ("Δ Lama sekolah (tahun)", .1), "pe": ("Δ Pertumbuhan ekonomi (poin %)", .1), "lnp": ("Δ PDRB per kapita (%)", 1.0),
        "tpt": ("Δ TPT (poin %)", .1), "ahh": ("Δ Angka harapan hidup (tahun)", .1)}
SAT = {"ls": "tahun", "pe": "poin %", "lnp": "ribu Rp", "tpt": "poin %", "ahh": "tahun"}
UTAMA = ["ls", "pe"]
LAIN = ["lnp", "tpt", "ahh"]


def _batas(m, row, k):
    """Rentang slider agar nilai skenario tetap di dalam rentang data teramati (2020–2025, 38 wilayah)."""
    col, step = RAW[k], SPEC[k][1]
    obs, now = m[col], float(row[col])
    if k == "lnp":
        lo, hi = max((obs.min() / now - 1) * 100, -50), min((obs.max() / now - 1) * 100, 100)   # dibatasi agar tetap masuk akal
    else:
        lo, hi = obs.min() - now, obs.max() - now
    lo, hi = round(math.ceil(lo / step - 1e-9) * step, 6), round(math.floor(hi / step + 1e-9) * step, 6)
    return (lo, hi) if lo < hi else (-step, step)


def _opsi(lo, hi, step):
    n = int(round((hi - lo) / step))
    return [round(lo + i * step, 6) + 0.0 for i in range(n + 1)]


def _dlt(k, v):
    """Perubahan dengan tanda dan satuan: +51% · +0,5 tahun · −4,3 poin %."""
    if k == "lnp":
        return ("+" if v > 0 else "") + idn(v, 0) + "%"
    return sgn(v, 1) + f" {SAT[k]}"


def _contoh(wil, th, keys, opsi_ls):
    for k in keys:
        st.session_state[f"fw_{k}_{wil}_{th}"] = 0.0
    st.session_state[f"fw_ls_{wil}_{th}"] = min(opsi_ls, key=lambda x: abs(x - 0.5))


def _nol(wil, th, keys):
    for k in keys:
        st.session_state[f"fw_{k}_{wil}_{th}"] = 0.0


def whatif():
    o, m = d.ols(), _m()
    rg = d.rentang95()
    cols = st.columns([1.6, 1, 2.4], vertical_alignment="bottom")
    wil = cols[0].selectbox("Wilayah", d.nama_wilayah(), key="fw_w")
    th = cols[1].selectbox("Tahun dasar", d.YEARS_X, index=len(d.YEARS_X) - 1, key="fw_t")
    row = m[(m.wilayah == wil) & (m.tahun == th)].iloc[0]
    sim = UTAMA + LAIN
    opsi = {k: _opsi(*_batas(m, row, k), SPEC[k][1]) for k in sim}
    with cols[2]:
        b1, b2 = st.columns(2)
        b1.button("Contoh: +0,5 tahun lama sekolah", key="fw_contoh", on_click=_contoh, args=(wil, th, sim, opsi["ls"]), use_container_width=True)
        b2.button("Kembalikan ke 0", key="fw_nol", on_click=_nol, args=(wil, th, sim), use_container_width=True)
    sy.note(f"<b>Simulasi statistik, bukan dampak kebijakan.</b> Rentang 95% = ±{idn(rg, 2)} poin.")

    delta = {}

    def slider(k, wadah):
        lab, step = SPEC[k]
        delta[k] = wadah.select_slider(f"{lab} · Aktual {_raw(k, row[RAW[k]])}", options=opsi[k], value=0.0, format_func=lambda v, k=k: _dlt(k, v) if v else "0",
                                       key=f"fw_{k}_{wil}_{th}")

    sc = st.columns(2)
    for i, k in enumerate(UTAMA):
        slider(k, sc[i])
    judul_lain = "Faktor lain (tidak signifikan)" if all(o["coef"].p[k] >= .05 for k in LAIN) else "Faktor lain"
    with st.expander(judul_lain):
        sc2 = st.columns(3)
        for i, k in enumerate(LAIN):
            slider(k, sc2[i])
    st.caption("Garis kemiskinan dikunci: ia ikut menentukan siapa yang dihitung miskin, jadi bukan faktor yang bisa digeser. Slider dibatasi pada rentang nilai teramati.")

    r = d.simulasi_faktor(wil, th, delta)
    lo, hi = max(0.0, r["skenario"] - r["rentang"]), r["skenario"] + r["rentang"]
    tampil = dict(delta)
    ubah = [b for b in r["baris"] if b["delta"] != 0]
    total = r["total"]
    arah = "sama" if abs(total) < 0.005 else "turun" if total < 0 else "naik"

    mm = st.columns(3)
    with mm[0]:
        sy.kpi(f"Persentase penduduk miskin {th} · Aktual", pct(r["aktual"]), f"Tahun dasar {th}")
    with mm[1]:
        sy.kpi("Persentase penduduk miskin · Skenario", pct(r["skenario"]), f"Rentang 95%: {idn(lo, 2)}–{idn(hi, 2)}%", dark=True)
    with mm[2]:
        sy.kpi("Selisih skenario − aktual", f"{sgn(total)} poin", "", delta=(f"{sgn(total)} poin" if arah != "sama" else "tidak berubah", arah))

    a, b = st.columns([2, 3])
    with a:
        st.subheader("Aktual dan skenario")
        c.aktual_skenario(r["aktual"], r["skenario"], r["rentang"], "fw_fs")
    with b:
        st.subheader("Insight skenario")
        sy.insight("Insight skenario", I.whatif(wil, th, r, tampil))

    with st.expander("Lihat rincian perhitungan"):
        suku = " + ".join(f"({sgn(x['koef'], 3)} × {sgn(np.log1p(x['delta'] / 100) if x['k'] == 'lnp' else x['delta'], 3)})" for x in ubah) or "0"
        sy.formula("<b>Rumus</b><br><code>Persentase penduduk miskin Skenario = persentase penduduk miskin Aktual + Σ (koefisien × perubahan faktor)</code><br>"
                   f"<code>{idn(r['aktual'], 2)} + {suku} = {idn(r['skenario'], 2)}</code><br>"
                   f"<span style='font-size:12px;color:#6a7f99'>Untuk PDRB per kapita, perubahan = ln(1 + kenaikan%). Rentang 95% = ±(1,96 × galat baku residual {idn(d.se_resid(), 2)}) = ±{idn(rg, 2)} poin.</span>")
        q = st.columns([1, 2])
        with q[0]:
            sy.kpi("Prediksi model (tanpa ubah)", pct(row.fitted), f"Selisih aktual − prediksi {sgn(row.resid)} poin")
        q[1].caption("Skenario dihitung dari nilai aktual, sehingga selisih aktual − prediksi wilayah ini ikut terbawa.")
        st.subheader("Efek tiap faktor (poin)")
        if ubah:
            c.hbar([LAB[x["k"]] for x in ubah], [x["efek"] for x in ubah], "fw_ef", [_warna_arah(x["efek"]) for x in ubah], dec=2,
                   legend_items=LEG_ARAH + LEG_SIG, signif=[bool(o["coef"].p[x["k"]] < .05) for x in ubah])
            tab = pd.DataFrame({"Faktor": [LAB[x["k"]] for x in ubah], "Satuan": [SAT[x["k"]] for x in ubah],
                                "Aktual": [idn(x["awal"], 0 if x["k"] == "lnp" else 2) for x in ubah],
                                "Perubahan": [_dlt(x["k"], tampil[x["k"]]) for x in ubah], "Koefisien": [idn(x["koef"], 3) for x in ubah],
                                "Efek (poin)": [sgn(x["efek"]) for x in ubah]})
            st.dataframe(tab, hide_index=True)
        else:
            st.info("Geser slider atau pakai tombol contoh untuk melihat efeknya.")


# ------------------------------------------------------------------ INSIGHT
def insight():
    o, m = d.ols(), _m()
    coef, beta = o["coef"], d.beta_std()
    f = st.session_state.setdefault("fk_flt", {})
    c1, c2 = st.columns([3, 2])
    t = c1.radio("Tahun", d.YEARS_X, index=d.YEARS_X.index(f.get("tahun_fi", d.YEARS_X[-1])), horizontal=True, key="fi_t")
    jen_opsi = ["Semua", "Kabupaten", "Kota"]
    jenis = c2.radio("Kelompok wilayah", jen_opsi, index=jen_opsi.index(f.get("jenis_fi", "Semua")), horizontal=True, key="fi_j")
    f["tahun_fi"], f["jenis_fi"] = t, jenis
    ns, nt = _sig_tahun()

    st.subheader("Faktor mana yang berpengaruh")
    a, b = st.columns([3, 2])
    with a:
        _sub(f"Beta standar: perubahan persentase penduduk miskin (dalam simpangan baku) bila faktor naik 1 simpangan baku. Model gabungan 2020–2025, seluruh 38 wilayah (n = {o['n']}); tidak berubah mengikuti filter.")
        c.hbar([d.VARS[k] for k in d.KEYS], beta[d.KEYS].values, "fi_ef", [_warna_arah(beta[k]) for k in d.KEYS], dec=2,
               legend_items=LEG_ARAH + LEG_SIG, signif=_sig(), h=420)
    with b:
        sy.insight("Membaca hasil regresi", I.temuan(ns, nt))
    with st.expander("Lihat koefisien lengkap"):
        tab = coef.loc[d.KEYS].rename(index=d.VARS)
        st.dataframe(pd.DataFrame({"Koefisien": [idn(v, 3) for v in tab.koef], "Beta standar": [idn(v, 2) for v in beta[d.KEYS]], "Galat baku": [idn(v, 3) for v in tab.se],
                                   "p": [idn(v, 3) for v in tab.p], "Signifikansi": [d.bintang(p) for p in tab.p]}, index=tab.index))
        st.caption(f"R² {idn(o['r2'], 3)} · RMSE {idn(o['rmse'], 2)} · galat baku residual {idn(o['se_resid'], 2)} · n = {o['n']} ({o['G']} wilayah)")

    st.subheader(f"Wilayah dengan persentase penduduk miskin tertinggi, {t}")
    tp, kal = I.tertinggi(t, jenis)
    _sub(f"{len(tp)} wilayah dengan persentase penduduk miskin tertinggi di {I.cakupan(jenis)}. Warna = selisih aktual − prediksi (batas ±{idn(d.rmse(), 2)} poin).")
    c.bar([d.short(w) for w in tp.index], tp.pm.values, f"fi_top_{t}_{jenis}", [KAT_WARNA[d.kategori_selisih(v)] for v in tp.resid], dec=2, unit="%",
          legend_items=LEG_KAT, clickable=False)
    sy.insight(f"Membaca wilayah tertinggi, {t}", kal)

    st.subheader("Rekomendasi tindak lanjut")
    _sub(f"Disusun otomatis dari hasil model dan data {t} untuk {I.cakupan(jenis)}; berubah bila tahun atau kelompok wilayah diganti.")
    recs = I.rekomendasi(t, jenis)
    if not recs:
        st.info("Belum ada rekomendasi yang cukup berdasar data untuk pilihan ini.")
    for instansi, judul, paras, dasar in recs:
        sy.rec(instansi, judul, paras, dasar)
    with st.expander("Catatan untuk membaca hasil"):
        st.markdown("\n".join(f"- {x}" for x in I.catatan()))
