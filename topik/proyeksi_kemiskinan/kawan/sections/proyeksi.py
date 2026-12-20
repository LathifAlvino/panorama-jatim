"""Bagian P3: Proyeksi persentase dan jumlah penduduk miskin (Drift, 2017-2025 → 2026-2028)."""
import numpy as np
import pandas as pd
import streamlit as st
from topik.proyeksi_kemiskinan.kawan.core import charts as c, data as d, state as ss, style as sy
from topik.proyeksi_kemiskinan.kawan.core.format import daftar, idn, pct, sgn
from . import common

ALL = d.YEARS + d.PROJ
WARNA = {"Rendah": c.PALE, "Sedang": c.BABY, "Tinggi": c.NAVY}   # urut rendah ke tinggi
TIPE = {"Kabupaten": c.BABY, "Kota": c.MID}
LEG_AP = [("Aktual", c.BABY), ("Proyeksi", c.PALE)]
LEG_RATA = [("Di atas rata-rata Jatim", c.NAVY), ("Di bawah rata-rata Jatim", c.BABY)]
KETERBATASAN = ["Proyeksi memakai tren linear (Drift) 2017–2025 tanpa guncangan baru (mis. pandemi 2020) dan tidak divalidasi untuk horizon > 3 tahun.",
                "Galat proyeksi sekitar ±0,87 poin pada horizon 3 tahun sehingga hasil bersifat indikatif.",
                "Jumlah penduduk adalah aproksimasi (jumlah penduduk miskin ÷ persentase) dan dianggap tetap pada level 2025 kecuali diubah di What-If.",
                "Rata-rata Jawa Timur memakai rata-rata sederhana (tidak tertimbang penduduk) dan ambang kategori (10% & 15%) ditetapkan peneliti."]
KAT_LABEL = {"Rendah": "Rendah (< 10%)", "Sedang": "Sedang (10–15%)", "Tinggi": "Tinggi (≥ 15%)"}


def _delta_turun(val, dec=2, suf=""):
    r = round(float(val), dec)
    if r == 0:
        return f"{idn(0.0, dec)}{suf}", "netral"
    return f"{sgn(r, dec)}{suf}", ("baik" if r < 0 else "buruk")


def jiwa(x):
    """Data disimpan dalam ribu jiwa; yang ditampilkan jiwa penuh."""
    return idn(x * 1000, 0)


def jiwa_sgn(x):
    return sgn(x * 1000, 0)


def LAB(y):
    return str(y) if y <= 2025 else f"{y} (proyeksi)"


def _proj_series(vals, color, name, dash="dash"):
    return dict(name=name, x=[2025] + d.PROJ, y=[vals[2025]] + [vals[y] for y in d.PROJ], color=color, dash=dash)


def _band(vals, g):
    return dict(x=[2025] + d.PROJ, lo=[vals[2025]] + [max(0, vals[y] - g * (y - 2025) / 3) for y in d.PROJ],
                hi=[vals[2025]] + [vals[y] + g * (y - 2025) / 3 for y in d.PROJ], name=f"Pita galat (±{idn(g, 2)} poin pada 2028)")


# ------------------------------------------------------------------ RINGKASAN
def ringkasan():
    flt = ss.filter_bar("pj", ALL, ylabel=LAB, skenario=True)
    t, names, lab, start, sk = flt["tahun"], flt["names"], flt["label"], flt["start"], flt["sk"]
    g = d.galat_3th()
    pm = d.seri_pm(start).loc[names]
    jm = d.seri_jm(start).loc[names]
    pm_o = d.seri_pm(2023 if start == 2017 else 2017).loc[names]
    mp, mj = pm.mean(), jm.sum()
    n10 = int((pm[2028] > 10).sum())
    sy.callout(f"<b>{lab}:</b> rata-rata persentase penduduk miskin turun dari {pct(mp[2017])} (2017) ke {pct(mp[2025])} (2025) dan diproyeksikan {pct(mp[2028])} pada 2028 "
               f"(skenario {sk.split(' (')[0].lower()}; skenario lain {pct(pm_o[2028].mean())}). {n10} dari {len(names)} wilayah masih di atas 10% pada 2028.")
    k = st.columns(5)
    with k[0]: sy.kpi(f"Persentase penduduk miskin {LAB(t)}", pct(mp[t]), lab, f"rata-rata sederhana persentase penduduk miskin {len(names)} wilayah" + ("; tahun proyeksi = Drift." if t > 2025 else "."))
    with k[1]: sy.kpi(f"Jumlah penduduk miskin {LAB(t)}", f'{jiwa(mj[t])}<span class="u">jiwa</span>', lab, "jumlah dari data" + ("; proyeksi = % proyeksi × penduduk 2025 (jumlah penduduk miskin ÷ persentase)." if t > 2025 else "; dijumlah dari wilayah terpilih."))
    with k[2]: sy.kpi("Perubahan sejak 2017", f"{sgn(mp[t] - mp[2017])} poin", f"{sgn((mp[t] / mp[2017] - 1) * 100, 1)}% · penduduk miskin {jiwa_sgn(mj[t] - mj[2017])} jiwa<br><span style='font-size:12px'>dihitung dari angka tak dibulatkan</span>", "Persentase penduduk miskin tahun terpilih − persentase penduduk miskin 2017 (dihitung dari angka tak dibulatkan); persen = selisih ÷ nilai 2017.")
    with k[3]: sy.kpi("Proyeksi 2028", pct(mp[2028]), f"skenario lain {pct(pm_o[2028].mean())}", f"Drift: Persentase penduduk miskin 2025 + laju tren ({sk.split(' (')[0].lower()}) × 3 tahun.")
    with k[4]: sy.kpi(f"Wilayah dengan kemiskinan ≥ 10%", f"{int((pm[t] >= 10).sum())}", f"dari {len(names)} wilayah ({LAB(t)})", "jumlah wilayah dengan persentase penduduk miskin ≥ 10 pada tahun terpilih.", dark=True)
    st.write("")

    a, b = st.columns([3, 2])
    with a:
        st.subheader("Tren historis dan proyeksi")
        ser = [dict(name="Aktual", x=d.YEARS, y=[mp[y] for y in d.YEARS], color=c.NAVY),
               _proj_series(mp, c.MID, "Proyeksi (skenario terpilih)"), _proj_series(pm_o.mean(), c.BABY, "Proyeksi (skenario lain)", "dot")]
        c.garis(ser, "pj_tren", band=_band(mp, g), vline=2025.5)
    with b:
        st.subheader("Jumlah penduduk miskin")
        c.bar([LAB(y) if y <= 2025 else f"{y}*" for y in ALL], [mj[y] * 1000 for y in ALL], "pj_jm", [c.BABY if y <= 2025 else c.PALE for y in ALL],
              clickable=False, dec=0, legend_items=LEG_AP, bar_name="Jumlah penduduk miskin (jiwa)")
        st.caption(r"\* proyeksi, dalam jiwa. Penduduk 2025 dianggap tetap (aproksimasi).")

    p28 = pm[2028]
    cnt = {k: int((p28.map(d.kategori) == k).sum()) for k, _ in d.KATEGORI}
    full_pm, full_jm = d.seri_pm(start), d.seri_jm(start)
    ada, sel = full_pm.index.isin(names), (names[0] if len(names) == 1 else None)
    a, b = st.columns([1.55, 1])
    with a:
        st.subheader("Peta wilayah")
        mode = st.radio("Peta menampilkan", ["Kategori proyeksi 2028", "Persentase penduduk miskin", "Penurunan 2017–2025", "Jumlah penduduk miskin"], horizontal=True, key="pj_peta")
        if mode.startswith("Kategori"):
            sy.pills([(f"Tinggi · {cnt['Tinggi']}", c.NAVY, "#fff"), (f"Sedang · {cnt['Sedang']}", c.BABY, c.NAVY), (f"Rendah · {cnt['Rendah']}", c.PALE, c.NAVY)])
            st.caption(f"Dasar: hasil proyeksi Drift persentase penduduk miskin 2028 tiap wilayah (skenario {sk.split(' (')[0].lower()}), bukan data aktual. Arahkan kursor untuk melihat nama dan angkanya.")
            ss.peta_panel(p28.where(p28.index.isin(names)), "pj_map", "Proyeksi 2028", fn=d.kategori, warna=WARNA)
        elif mode == "Persentase penduduk miskin":
            st.caption(f"Warna makin tua = persentase penduduk miskin makin tinggi ({LAB(t)}). Rentang warna sama untuk semua tahun.")
            ss.peta_panel(full_pm[t].where(ada), "pj_map", f"Persentase penduduk miskin {LAB(t)}", rng=(float(full_pm.values.min()), float(full_pm.values.max())), sel=sel)
        elif mode.startswith("Penurunan"):
            st.caption("Selisih persentase penduduk miskin 2017 dikurangi 2025. Warna makin tua = penurunan makin besar; yang pucat turun paling lambat.")
            ss.peta_panel((full_pm[2017] - full_pm[2025]).where(ada), "pj_map", "Penurunan", unit=" poin", sel=sel)
        else:
            st.caption(f"Jumlah penduduk miskin dalam jiwa ({LAB(t)}). Berbeda dengan peta persentase: wilayah berpenduduk besar tampak gelap meski persentasenya sedang.")
            ss.peta_panel((full_jm[t] * 1000).where(ada), "pj_map", f"Penduduk miskin {LAB(t)}", unit=" jiwa", dec=0, rng=(float(full_jm.values.min()) * 1000, float(full_jm.values.max()) * 1000), sel=sel)
    with b:
        st.subheader("Komposisi kategori proyeksi 2028")
        st.caption(f"Tiap wilayah dihitung proyeksi Drift persentase penduduk miskin 2028-nya ({sk.split(' (')[0].lower()}: nilai 2025 + laju tren {start}–2025 × 3 tahun), "
                   f"lalu digolongkan dengan ambang tetap: Rendah < 10%, Sedang 10–15%, Tinggi ≥ 15%. Angka di donat = jumlah wilayah. {lab}.")
        c.donut([KAT_LABEL[k] for k, _ in d.KATEGORI], [cnt[k] for k, _ in d.KATEGORI], [WARNA[k] for k, _ in d.KATEGORI], f"{len(names)} wilayah", "pj_donut", h=410)
    dekat = [w for w in names if min(abs(p28[w] - 10), abs(p28[w] - 15)) <= g]
    sy.note("Ambang 10% dan 15% ditetapkan peneliti untuk memudahkan pembacaan, bukan hasil metode statistik. "
            + (f"Galat proyeksi sekitar ±{idn(g, 2)} poin, jadi {len(dekat)} wilayah pada {lab} bisa berpindah kategori karena nilainya dekat ambang: "
               f"{daftar(f'{d.short(w)} ({idn(p28[w], 2)}%)' for w in dekat)}." if dekat else f"Galat proyeksi sekitar ±{idn(g, 2)} poin; tidak ada wilayah pada {lab} yang dekat ambang."))

    lam, _, _ = d.lebih_lambat()
    lam_in = [w for w in lam.index if w in names]
    laju = d.laju(start)[names].mean()
    sy.insight("Insight", [
        f"Dengan tren {sk.split(' (')[0].lower()} (laju {sgn(laju, 3)} poin/tahun), persentase penduduk miskin {lab} pada 2028 diproyeksikan {pct(mp[2028])} "
        f"({cnt['Tinggi']} wilayah tinggi, {cnt['Sedang']} sedang, {cnt['Rendah']} rendah).",
        (f"{len(lam_in)} wilayah pada {lab} berada di atas rata-rata Jatim dan turun lebih lambat sejak 2017 "
         f"(5 paling lambat: {', '.join(d.short(w) for w in lam_in[:5])})." if len(lam_in) > 5 else
         f"{len(lam_in)} wilayah pada {lab} berada di atas rata-rata Jatim dan turun lebih lambat sejak 2017: {daftar(d.short(w) for w in lam_in)}." if lam_in
         else f"Tidak ada wilayah pada {lab} yang berada di atas rata-rata Jatim sekaligus turun lebih lambat.")])


# ------------------------------------------------------------------ DRILLDOWN
def drilldown():
    mk = "dd_pj"
    s = common.init(mk, dict(y=None, t=None, w=None, r=None))
    sk = st.radio("Skenario proyeksi", list(d.SKEN), horizontal=True, key="pd_sk")
    start = d.SKEN[sk]
    pm, jm, jn, g = d.seri_pm(start), d.seri_jm(start), d.jenis_map(), d.galat_3th()
    trail = [("Jawa Timur", {})]
    if s["y"]: trail.append((LAB(s["y"]).replace(" (proyeksi)", "*"), dict(y=s["y"])))
    if s["t"]: trail.append((s["t"], dict(y=s["y"], t=s["t"])))
    if s["w"]: trail.append((d.short(s["w"]), dict(y=s["y"], t=s["t"], w=s["w"])))
    if s["r"]: trail.append(("Riwayat & proyeksi", dict(y=s["y"], t=s["t"], w=s["w"], r=1)))
    common.breadcrumb(mk, s, trail)
    key = lambda b: f"{b}_pj_{s['n']}_{start}"

    if s["y"] is None:
        sy.level(1, "Jawa Timur", "Klik batang sebuah tahun (pucat = proyeksi) untuk turun ke kelompok wilayah. Garis = jumlah penduduk miskin (jiwa).")
        mp = pm.mean()
        hit = c.bar([LAB(y) if y <= 2025 else f"{y} (proy.)" for y in ALL], [mp[y] for y in ALL], key("l1"), [c.BABY if y <= 2025 else c.PALE for y in ALL],
                    line=[jm[y].sum() * 1000 for y in ALL], line_name="Jumlah penduduk miskin (jiwa)", dec=2, unit="%", legend_items=LEG_AP, bar_name="Rata-rata persentase penduduk miskin", line_dec=0)
        hit = hit or common.manual("Tahun", [LAB(y) for y in ALL], key("m1"))
        dk = d.dekomposisi(d.nama_wilayah(), 2017, 2025, start)
        sy.insight("Insight", [
            ("DATA", f"2017 → 2025: Persentase penduduk miskin {pct(mp[2017])} → {pct(mp[2025])} ({sgn((mp[2025] / mp[2017] - 1) * 100, 1)}%); jumlah penduduk miskin {jiwa(jm[2017].sum())} → {jiwa(jm[2025].sum())} jiwa ({sgn((jm[2025].sum() / jm[2017].sum() - 1) * 100, 1)}%)."),
            ("DATA", f"Proyeksi 2028 ({sk.split(' (')[0].lower()}): {pct(mp[2028])}, sekitar {jiwa(jm[2028].sum())} jiwa jika penduduk tetap."),
            ("TAFSIRAN", f"Jumlah penduduk miskin turun lebih lambat daripada persentasenya karena efek penduduk ({jiwa_sgn(dk.efek_penduduk.sum())} jiwa) menahan penurunan dari efek persentase ({jiwa_sgn(dk.efek_persentase.sum())} jiwa).")])
        if hit:
            common.goto(mk, y=dict((LAB(y) if y <= 2025 else f"{y} (proy.)", y) for y in ALL).get(hit, int(str(hit)[:4])))

    elif not s["t"]:
        y = s["y"]
        tipe = ["Kabupaten", "Kota"]
        sy.level(2, f"Kelompok wilayah, {LAB(y)}", "Klik sebuah batang untuk membuka daftar wilayahnya. Garis = jumlah wilayah.")
        vy = pm[y]
        hit = c.bar(tipe, [vy[jn == x].mean() for x in tipe], key("l2"), [TIPE[x] for x in tipe], line=[int((jn == x).sum()) for x in tipe],
                    line_name="Jumlah wilayah", dec=2, unit="%", bar_width=.4, bar_name="Rata-rata persentase penduduk miskin")
        hit = hit or common.manual("Kelompok", tipe, key("m2"))
        kk, ko = vy[jn == "Kabupaten"], vy[jn == "Kota"]
        sy.insight("Insight", [
            ("DATA", f"{LAB(y)}: kabupaten {pct(kk.mean())} (n = {len(kk)}), kota {pct(ko.mean())} (n = {len(ko)}); selisih {idn(kk.mean() - ko.mean(), 2)} poin."),
            ("DATA", f"Wilayah ≥ 10%: {int((kk >= 10).sum())} kabupaten dan {int((ko >= 10).sum())} kota."),
            ("TAFSIRAN", "Kemiskinan terkonsentrasi di kabupaten; kota berada jauh di bawah rata-rata." if kk.mean() > 1.5 * ko.mean() else "Selisih kota dan kabupaten relatif kecil pada tahun ini.")])
        if hit:
            common.goto(mk, y=y, t=hit)

    elif not s["w"]:
        y = s["y"]
        r = pm[y][jn == s["t"]].sort_values(ascending=False)
        full = {d.short(w): w for w in r.index}
        rj = pm[y].mean()
        sy.level(3, f"{s['t']} ({len(r)} wilayah), {LAB(y)}", "Diurutkan dari persentase penduduk miskin tertinggi. Biru tua = di atas rata-rata Jatim. Klik batang untuk profil wilayah.")
        hit = c.bar(list(full), r.values, key("l3"), [c.NAVY if v >= rj else c.BABY for v in r.values], dec=2, unit="%", legend_items=LEG_RATA)
        hit = hit or common.manual("Wilayah", full, key("m3"))
        tot = jm[y].sum()
        sy.insight("Insight", [
            ("DATA", f"Pada {LAB(y)}, tertinggi {d.short(r.index[0])} ({pct(r.iloc[0])}), terendah {d.short(r.index[-1])} ({pct(r.iloc[-1])}); {int((r >= rj).sum())} dari {len(r)} wilayah di atas rata-rata Jatim ({pct(rj)})."),
            ("DATA", f"Tiga wilayah teratas di daftar ini menyumbang {idn(jm[y][r.index[:3]].sum() / tot * 100, 1)}% dari jumlah penduduk miskin Jawa Timur ({LAB(y)})."),
            ("TAFSIRAN", "Persentase tinggi belum tentu volume tinggi; cek juga jumlah penduduk miskin pada profil wilayah.")])
        if hit:
            common.goto(mk, y=y, t=s["t"], w=full[hit])

    elif not s["r"]:
        w = s["w"]
        a = d.wide("pm")
        kq = d.kuadran().loc[w]
        lam, _, rel = d.lebih_lambat()
        laju = d.laju(start)[w]
        rank = int((pm[2025] > pm.loc[w, 2025]).sum()) + 1
        cat_th = f" (drilldown {LAB(s['y'])}; profil memakai data aktual terakhir 2025)" if s["y"] != 2025 else ""
        sy.level(4, f"Profil {w}", f"Posisi wilayah pada 2025 dibanding rata-rata Jawa Timur{cat_th}. Lanjut ke riwayat dan proyeksi untuk detail.")
        k = st.columns(4)
        d_pm, arah_pm = _delta_turun(a.loc[w, 2025] - a.loc[w, 2017], 2, " poin vs 2017")
        with k[0]: sy.kpi("Persentase penduduk miskin 2025", pct(a.loc[w, 2025]), "", delta=d_pm, delta_arah=arah_pm)
        with k[1]: sy.kpi("Jumlah penduduk miskin 2025", f'{jiwa(jm.loc[w, 2025])}<span class="u">jiwa</span>')
        with k[2]: sy.kpi("Laju tren", f'{sgn(laju, 3)}<span class="u">poin/th</span>', f"skenario {sk.split(' (')[0].lower()}")
        with k[3]: sy.kpi("Proyeksi 2028", pct(pm.loc[w, 2028]), f"tren {start}–2025")
        jat = pm.mean()
        lbl = ["Persentase penduduk miskin 2025", "Penurunan 2017–2025 (poin)", "Proyeksi 2028"]
        c.banding(lbl, {d.short(w): ([a.loc[w, 2025], a.loc[w, 2017] - a.loc[w, 2025], pm.loc[w, 2028]], c.NAVY),
                        "Rata-rata Jatim": ([jat[2025], jat[2017] - jat[2025], jat[2028]], c.BABY)}, key("l4"), dec=2)
        sy.insight("Insight", [
            ("DATA", f"{d.short(w)} (data 2025{'; tahun dipilih ' + LAB(s['y']) if s['y'] != 2025 else ''}): Persentase penduduk miskin {pct(a.loc[w, 2025])} ({idn(kq.rasio, 2)}× rata-rata Jatim), peringkat {rank} dari 38 (1 = termiskin); jumlah penduduk miskin {jiwa(kq.jm)} jiwa."),
            ("DATA", f"Kuadran prioritas 2025: {kq.kuadran}. Penurunan relatif 2017→2025 {idn(rel[w] * 100, 1)}% (rata-rata Jatim {idn(rel.mean() * 100, 1)}%)."),
            ("TAFSIRAN", ("Di atas rata-rata Jatim dan turun lebih lambat: perlu dipantau." if w in lam.index else
                          "Penurunan wilayah ini tidak tertinggal dibanding rata-rata Jatim." if rel[w] >= rel.mean() else
                          "Penurunan di bawah rata-rata Jatim, tetapi level kemiskinannya sudah rendah."))])
        if st.button("Lihat riwayat dan proyeksi →", key=key("go5"), type="primary"):
            common.goto(mk, y=s["y"], t=s["t"], w=w, r=1)

    else:
        w = s["w"]
        sy.level(5, f"Riwayat dan proyeksi, {w}", "Garis putus-putus = proyeksi. Pita = galat backtesting. Dekomposisi memisahkan efek persentase dan efek penduduk.")
        a1 = d.wide("pm").loc[w]
        pu, pt = d.seri_pm(2017).loc[w], d.seri_pm(2023).loc[w]
        c.garis([dict(name="Aktual", x=d.YEARS, y=a1.values, color=c.NAVY), _proj_series(pu, c.MID, "Proyeksi utama (2017–2025)"),
                 _proj_series(pt, c.BABY, "Proyeksi terkini (2023–2025)", "dot")], key("l5"), band=_band(pu, g), vline=2025.5)
        dk1, dk2 = d.dekomposisi([w], 2017, 2025, start), d.dekomposisi([w], 2025, 2028, start)
        st.subheader("Dekomposisi perubahan jumlah penduduk miskin (jiwa)")
        c.stack(["2017 → 2025", "2025 → 2028 (proyeksi)"],
                {"Efek persentase": ([dk1.efek_persentase.iloc[0] * 1000, dk2.efek_persentase.iloc[0] * 1000], c.NAVY),
                 "Efek penduduk": ([dk1.efek_penduduk.iloc[0] * 1000, dk2.efek_penduduk.iloc[0] * 1000], c.BABY),
                 "Interaksi": ([dk1.interaksi.iloc[0] * 1000, dk2.interaksi.iloc[0] * 1000], c.PALE)}, key("dek"), dec=0, h=340)
        tab = pd.DataFrame({"Tahun": [LAB(y) for y in ALL], "Persentase penduduk miskin": [round(pm.loc[w, y], 2) for y in ALL], "Jumlah penduduk miskin (jiwa)": [jiwa(jm.loc[w, y]) for y in ALL]})
        st.dataframe(tab, hide_index=True, height=(len(tab) + 1) * 35 + 3)
        sy.insight("Insight", [
            ("DATA", f"2017 → 2025 jumlah penduduk miskin berubah {jiwa_sgn(dk1.total.iloc[0])} jiwa: efek persentase {jiwa_sgn(dk1.efek_persentase.iloc[0])}, efek penduduk {jiwa_sgn(dk1.efek_penduduk.iloc[0])}, interaksi {jiwa_sgn(dk1.interaksi.iloc[0])}."),
            ("DATA", f"Proyeksi 2028: utama {pct(pu[2028])}, terkini {pct(pt[2028])} (selisih {idn(abs(pu[2028] - pt[2028]), 2)} poin antarskenario)."),
            ("TAFSIRAN", f"Pita galat ±{idn(g, 2)} poin pada 3 tahun; proyeksi mengasumsikan tren tetap dan penduduk 2025 tidak berubah, jadi pakai sebagai arah, bukan angka pasti.")])
        if st.button("⤴ Kembali ke profil wilayah", key=key("zo")):
            common.goto(mk, y=s["y"], t=s["t"], w=w)


# ------------------------------------------------------------------ WHAT-IF
def whatif():
    a = d.wide("pm")
    pop = d.pop2025()
    cols = st.columns([1.8, 2.2])
    scope = cols[0].selectbox("Cakupan", ["Jawa Timur (rata-rata)"] + d.nama_wilayah(), key="pw_scope")
    sk = cols[1].radio("Skenario dasar (Faktual)", list(d.SKEN), horizontal=True, key="pw_sk")
    start = d.SKEN[sk]
    jat = scope.startswith("Jawa Timur")
    ser = a.mean() if jat else a.loc[scope]
    pop0 = float(pop.sum() if jat else pop[scope])
    slope = float((ser[2025] - ser[start]) / (2025 - start))        # poin/tahun (negatif = turun)
    laju_f = -slope
    g = d.galat_3th()
    sy.note("<b>Simulasi statistik, bukan dampak kebijakan.</b> Faktual = proyeksi Drift (tren linear dari titik awal ke 2025). Skenario = laju penurunan yang Anda tentukan. "
            f"Pita galat melebar bertahap sampai ±{idn(g, 2)} poin pada 2028 (galat backtesting).")
    s = st.columns(2)
    laju_ops = sorted(set([round(-0.5 + i * 0.01, 2) for i in range(351)] + [laju_f]))
    laju_s = s[0].select_slider(
        f"Laju penurunan tahunan (poin/tahun) · Faktual {idn(laju_f, 3)}",
        options=laju_ops,
        value=laju_f,
        format_func=lambda v: idn(v, 3),
        key=f"pw_laju_{scope}_{start}",
    )
    gp_ops = [round(-1.0 + i * 0.1, 1) for i in range(41)]
    gp = s[1].select_slider(
        "Pertumbuhan penduduk (%/tahun, opsional)",
        options=gp_ops,
        value=0.0,
        format_func=lambda v: idn(v, 1),
        key="pw_g",
    )

    pf = {y: max(0.0, float(ser[2025] - laju_f * (y - 2025))) for y in d.PROJ}
    ps = {y: max(0.0, float(ser[2025] - laju_s * (y - 2025))) for y in d.PROJ}
    jf = {y: pf[y] / 100 * pop0 for y in d.PROJ}
    js = {y: ps[y] / 100 * pop0 * (1 + gp / 100) ** (y - 2025) for y in d.PROJ}
    pop_ket = "jumlah penduduk 38 wilayah (jumlah penduduk miskin ÷ persentase tiap wilayah, dijumlahkan)" if jat else "jumlah penduduk miskin ÷ persentase (aproksimasi, jiwa)"
    sy.formula("<b>Rumus</b><br><code>Persentase(t) = persentase penduduk miskin 2025 − laju penurunan × (t − 2025)</code><br>"
               "<code>Jumlah penduduk miskin(t) = Persentase(t) ÷ 100 × penduduk 2025 × (1 + pertumbuhan penduduk)<sup>(t − 2025)</sup></code><br>"
               f"<code>2028: {idn(ser[2025], 2)} − {idn(laju_s, 3)} × 3 = {idn(ps[2028], 2)}%</code> · "
               f"<code>{idn(ps[2028], 2)} ÷ 100 × {jiwa(pop0)} × (1 + {idn(gp / 100, 3)})³ = {jiwa(js[2028])} jiwa</code><br>"
               f"<span style='font-size:12px;color:#5f7392'>Penduduk 2025 = {pop_ket}.</span>")
    m = st.columns(4)
    d_p, arah_p = _delta_turun(ps[2028] - pf[2028], 2, " poin")
    d_j, arah_j = _delta_turun((js[2028] - jf[2028]) * 1000, 0, " jiwa")
    with m[0]: sy.kpi("Persentase penduduk miskin 2028 · Faktual", pct(pf[2028]), "proyeksi Drift")
    with m[1]: sy.kpi("Persentase penduduk miskin 2028 · Skenario", pct(ps[2028]), "", delta=d_p, delta_arah=arah_p)
    with m[2]: sy.kpi("Penduduk miskin 2028 · Faktual", f'{jiwa(jf[2028])}<span class="u">jiwa</span>')
    with m[3]: sy.kpi("Penduduk miskin 2028 · Skenario", f'{jiwa(js[2028])}<span class="u">jiwa</span>', "", delta=d_j, delta_arah=arah_j)
    x, y2 = st.columns(2)
    with x:
        st.subheader("Persentase miskin")
        c.garis([dict(name="Aktual", x=d.YEARS, y=[ser[y] for y in d.YEARS], color=c.NAVY), _proj_series({**ser.to_dict(), **pf}, c.BABY, "Faktual (Drift)", "dot"),
                 _proj_series({**ser.to_dict(), **ps}, c.MID, "Skenario")], "pw_pct", band=_band({**ser.to_dict(), **ps}, g), vline=2025.5)
    with y2:
        st.subheader("Jumlah penduduk miskin (jiwa)")
        c.banding([str(y) for y in d.PROJ], {"Faktual": ([jf[y] * 1000 for y in d.PROJ], c.BABY), "Skenario": ([js[y] * 1000 for y in d.PROJ], c.NAVY)}, "pw_jm", dec=0)
# ------------------------------------------------------------------ INSIGHT
def insight():
    flt = ss.filter_bar("pi", [2025], skenario=True, tanpa_tahun=True)
    names, lab, start, sk = flt["names"], flt["label"], flt["start"], flt["sk"]
    skn = sk.split(" (")[0].lower()
    one = len(names) == 1
    g = d.galat_3th()
    bt = d.backtest()
    a = d.wide("pm")
    ja = d.wide("jm")
    pm = d.seri_pm(start).loc[names]
    pm_o = d.seri_pm(2023 if start == 2017 else 2017).loc[names]
    jm = d.seri_jm(start).loc[names]
    mp, mo = pm.mean(), pm_o.mean()
    p28, kat = pm[2028], pm[2028].map(d.kategori)
    grp = {k: [w for w in names if kat[w] == k] for k, _ in d.KATEGORI}
    q = d.kuadran()
    lam, _, rel = d.lebih_lambat()
    lam_in = [w for w in lam.index if w in names]
    n = lambda idx, m=None: daftar([d.short(w) for w in list(idx)], m)
    rel_sel = (a[2017] - a[2025]).loc[names].mean() / a[2017].loc[names].mean() * 100
    jat_rel = (a[2017] - a[2025]).mean() / a[2017].mean() * 100
    kejut = ja[2020].loc[names].sum() - ja[2019].loc[names].sum()
    dekat = [w for w in names if min(abs(p28[w] - 10), abs(p28[w] - 15)) <= g]

    # --- pembacaan proyeksi (maks 3 butir, tanpa mengulang angka Ringkasan)
    if one:
        w = names[0]
        rank = int((a[2025] > a[2025][w]).sum()) + 1
        baris = [f"{d.short(w)} turun {idn((a.loc[w, 2017] - a.loc[w, 2025]) / a.loc[w, 2017] * 100, 1)}% secara relatif sejak 2017, "
                 f"{'lebih lambat' if rel[w] < rel.mean() else 'lebih cepat'} daripada rata-rata Jatim ({idn(jat_rel, 1)}%), pada peringkat {rank} dari 38 ({idn(q.loc[w, 'rasio'], 2)}× rata-rata Jatim).",
                 f"Selisih proyeksi 2028 antarskenario sebesar {idn(abs(p28[w] - pm_o.loc[w, 2028]), 2)} poin (skenario lain {pct(pm_o.loc[w, 2028])}).",
                 f"Posisi pada matriks intensitas dan volume 2025: {q.loc[w, 'kuadran'].lower()}."]
    else:
        top3 = p28.sort_values(ascending=False).head(3).index
        jn = d.jenis_map().loc[names]
        baris = [f"Penurunan relatif persentase penduduk miskin 2017→2025 pada {lab} mencapai {idn(rel_sel, 1)}% (rata-rata Jatim {idn(jat_rel, 1)}%), dengan guncangan 2020 mengubah jumlah penduduk miskin {jiwa_sgn(kejut)} jiwa dalam setahun.",
                 (f"Tiga kantong proyeksi tertinggi pada 2028 adalah {', '.join(f'{d.short(w)} ({pct(p28[w])})' for w in top3)}."
                  if len(names) > 3 else f"Rentang proyeksi 2028 pada {lab}: {pct(p28.min())} sampai {pct(p28.max())}."),
                 (f"Selisih proyeksi 2028 antarskenario sebesar {idn(abs(mp[2028] - mo[2028]), 2)} poin, sementara {len(dekat)} wilayah berada di dekat ambang kategori (±{idn(g, 2)} poin): {n(dekat, 4)}."
                  if dekat else f"Selisih proyeksi 2028 antarskenario sebesar {idn(abs(mp[2028] - mo[2028]), 2)} poin; tidak ada wilayah yang dekat ambang kategori (±{idn(g, 2)} poin).")]
    sy.insight("Pembacaan proyeksi", baris)

    # --- satu grafik
    if not one:
        top = p28.sort_values(ascending=False).head(10)
        st.subheader(f"{len(top)} wilayah dengan proyeksi persentase penduduk miskin 2028 tertinggi")
        c.hbar([d.short(w) for w in top.index], top.values, "pi_top", [WARNA[kat[w]] for w in top.index], dec=2, unit="%",
               legend_items=[(KAT_LABEL[k], WARNA[k]) for k, _ in reversed(d.KATEGORI)], signed=False)

    # --- alasan memilih Drift (ringkas, tanpa tabel)
    st.subheader("Mengapa Drift")
    cols = st.columns(4)
    best = bt.MAE.idxmin()
    for col, m in zip(cols, ["Drift", "Naive", "Tren 3 tahun", "Holt"]):
        with col:
            sy.kpi(f"MAE {m}", f"{idn(bt.MAE[m], 3)}", "poin" + (" · terendah" if m == best else ""), "Rolling-origin backtest, horizon 1–3 tahun, 38 wilayah.", dark=m == best)
    st.caption(f"Uji mundur rolling-origin (latih ≥ 5 tahun, uji 1–3 tahun ke depan). Galat Drift pada horizon 3 tahun ±{idn(g, 2)} poin, sehingga proyeksi bersifat indikatif.")

    # --- rekomendasi dinamis (maks 2 kalimat per instansi)
    st.subheader("Rekomendasi per instansi")
    inten = a[2025].loc[names].sort_values(ascending=False).head(3).index
    volum = ja[2025].loc[names].sort_values(ascending=False).head(3).index
    dua = [w for w in names if q.loc[w, "kuadran"] == "Tinggi di keduanya"]
    if grp["Tinggi"]:
        rb = f"Fokuskan intervensi intensif dengan target per wilayah di {n(grp['Tinggi'], 4)} yang diproyeksikan tetap ≥ 15% pada 2028 ({', '.join(pct(p28[w]) for w in grp['Tinggi'][:3])})."
    elif grp["Sedang"]:
        rb = f"Fokuskan program pada kategori sedang ({n(p28[grp['Sedang']].sort_values(ascending=False).index, 4)}) agar turun di bawah 10% karena tidak ada wilayah ≥ 15%."
    else:
        rb = "Pertahankan capaian dan pantau tren wilayah terpilih karena seluruhnya diproyeksikan sudah di bawah 10%."
    if lam_in:
        rb += f" Pantau pula {len(lam_in)} wilayah yang di atas rata-rata Jatim dan penurunannya tertinggal ({n(lam_in, 4)})."
    sy.agency("Bappeda Provinsi Jawa Timur", rb)
    if one:
        ds = f"Wilayah {d.short(names[0])} berada pada kuadran “{q.loc[names[0], 'kuadran'].lower()}” ({pct(a.loc[names[0], 2025])}; {jiwa(ja.loc[names[0], 2025])} jiwa pada 2025). Gunakan persentase untuk ketepatan lokasi dan jumlah jiwa untuk skala anggaran."
    else:
        ds = (f"Tentukan lokasi prioritas dari intensitas tertinggi ({n(inten)}) dan skala anggaran dari volume terbesar ({n(volum)})."
              + (f" Wilayah yang tinggi di keduanya (di atas rata-rata persentase dan jumlah penduduk miskin 2025): {n(dua, 6)}." if dua else " Tidak ada wilayah yang tinggi di keduanya pada pilihan ini."))
    sy.agency("Dinas Sosial", ds)
    sy.agency("BPBD dan Dinas Sosial", f"Siapkan cadangan bantuan sosial untuk guncangan seperti 2020: jumlah penduduk miskin {'naik' if kejut > 0 else 'turun'} {jiwa(abs(kejut))} jiwa dalam setahun "
              f"({idn(abs(kejut) / ja[2019].loc[names].sum() * 100, 1)}% dari 2019) pada {lab}. Proyeksi Drift tidak memuat guncangan semacam ini.")
    sy.agency("BPS dan Diskominfo", f"Laporkan penurunan dalam persen dan poin sekaligus dengan label indikatif (±{idn(g, 2)} poin pada 3 tahun), lalu perbarui proyeksi tiap ada data tahunan baru."
              + (f" Terdapat {len(dekat)} wilayah dekat ambang kategori ({n(dekat, 4)}) sehingga kategorinya bisa bergeser." if dekat else " Tidak ada wilayah pada pilihan ini yang dekat ambang kategori."))
    with st.expander("Keterbatasan", expanded=False):
        st.markdown("\n".join(f"- {x}" for x in KETERBATASAN))
