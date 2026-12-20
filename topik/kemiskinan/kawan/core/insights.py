"""Kalimat insight dinamis. Semua angka dihitung dari data; tidak bergantung pada Streamlit."""
import pandas as pd
from . import data as d
from .format import daftar, idn, pct, sgn

NAMA = {"ls": "lama sekolah", "pe": "pertumbuhan ekonomi", "lnp": "PDRB per kapita (ln)", "tpt": "tingkat pengangguran (TPT)",
        "gk": "garis kemiskinan", "ahh": "angka harapan hidup"}
SATUAN = {"ls": "tahun", "pe": "poin", "lnp": "satuan ln PDRB", "tpt": "poin", "ahh": "tahun"}
ANGKA = ["nol", "satu", "dua", "tiga", "empat", "lima", "enam"]
# Wilayah yang pengamatannya berpengaruh besar pada model (Cook's D), menurut analisis tim. Ubah di sini bila analisisnya berubah.
BERPENGARUH = {"Kota Batu"}


def _ubah(x, eps=0.005):
    """'naik 0,31 poin' / 'turun 0,31 poin' / 'hampir tidak berubah'."""
    return "hampir tidak berubah" if abs(x) < eps else f"{'naik' if x > 0 else 'turun'} {idn(abs(x), 2)} poin"


def _n(idx):
    return daftar(d.short(w) for w in idx)


def _cap(x):
    return x[0].upper() + x[1:]


def _p(p):
    return "< 0,001" if p < .001 else "= " + idn(p, 3)


def kekuatan(p):
    return "signifikan kuat" if p < .01 else "signifikan tipis" if p >= .04 else "signifikan"


def cakupan(jenis):
    return "Jawa Timur (38 wilayah)" if jenis == "Semua" else f"{jenis.lower()} Jawa Timur ({len(d.pilih_nama(jenis))} wilayah)"


def _data_tahun(t, jenis):
    o = d.ols()
    cur = o["data"][o["data"].tahun == t].set_index("wilayah")
    return cur, cur[cur.index.isin(d.pilih_nama(jenis))]


def arah_selisih(sel):
    return "lebih baik dari prediksi" if sel < 0 else "lebih miskin dari prediksi" if sel > 0 else "sama dengan prediksi"


# ------------------------------------------------------------------ Ringkasan
def ringkasan(t, names, label):
    """Insight sesuai filter tahun, tipe wilayah, dan wilayah. Mengembalikan daftar paragraf."""
    f = d.panel_full()
    semua = f[f.tahun == t]
    cur = semua[semua.wilayah.isin(names)]
    n, jatim = len(cur), semua.pm.mean()
    out = []

    if n == 1:
        r = cur.iloc[0]
        rank = int((semua.pm > r.pm).sum()) + 1
        gap = r.pm - jatim
        out.append(f"Pada {t}, persentase penduduk miskin {d.short(r.wilayah)} adalah {pct(r.pm)}, peringkat {rank} dari {len(semua)} wilayah "
                   f"(peringkat 1 = tertinggi). Angka ini {idn(abs(gap), 2)} poin {'di atas' if gap > 0 else 'di bawah'} rata-rata Jawa Timur ({pct(jatim)}).")
    else:
        top, bot = cur.loc[cur.pm.idxmax()], cur.loc[cur.pm.idxmin()]
        out.append(f"Pada {t}, rata-rata persentase penduduk miskin di {label} adalah {pct(cur.pm.mean())}. "
                   f"Yang tertinggi {d.short(top.wilayah)} ({pct(top.pm)}) dan yang terendah {d.short(bot.wilayah)} ({pct(bot.pm)}).")

    if t > 2020:
        rata = cur.pm.mean()
        sebelum = f[(f.tahun == t - 1) & f.wilayah.isin(names)].pm.mean()
        awal = f[(f.tahun == 2020) & f.wilayah.isin(names)].pm.mean()
        s = f"Dibanding {t - 1}, angka ini {_ubah(rata - sebelum)}"
        if t - 2020 > 1:
            s += f"; dibanding 2020, {_ubah(rata - awal)}"
        out[0] += " " + s + "."

    if n > 1 and t > 2020:
        awal_w = f[(f.tahun == 2020) & f.wilayah.isin(names)].set_index("wilayah").pm
        nk = int((cur.set_index("wilayah").pm > awal_w.reindex(cur.wilayah).values).sum())
        out[0] += (" Tidak ada wilayah yang tingkat kemiskinannya lebih tinggi daripada 2020." if nk == 0 else f" Sebanyak {nk} dari {n} wilayah tingkat kemiskinannya lebih tinggi daripada 2020.")

    o = d.ols()
    rm = d.rmse()
    if n == 1:
        r = cur.iloc[0]
        kat = d.kategori_selisih(r.resid)
        out.append(f"Model memprediksi {pct(r.fitted)}, jadi angka aktual {idn(abs(r.resid), 2)} poin {'lebih tinggi' if r.resid > 0 else 'lebih rendah'} dari prediksi "
                   f"({kat.lower()}; batas ±{idn(rm, 2)} poin).")
    else:
        pos = cur[cur.resid > rm].sort_values("resid", ascending=False)
        if len(pos):
            out.append(f"Menurut model, {len(pos)} dari {n} wilayah lebih miskin dari prediksi (selisih lebih dari +{idn(rm, 2)} poin). "
                       f"Selisih terbesar ada di {d.short(pos.iloc[0].wilayah)} ({sgn(pos.iloc[0].resid)} poin).")
        else:
            out.append("Tidak ada wilayah di kelompok ini yang menyimpang jelas dari prediksi model.")

    if n < len(semua):
        kr = pd.DataFrame([d.kontribusi(w, t) for w in cur.wilayah]).mean()
        naik, turun = kr.idxmax(), kr.idxmin()
        out.append(f"Dibanding rata-rata Jawa Timur, faktor yang paling menaikkan persentase miskin di {label} adalah {NAMA[naik]} ({sgn(kr[naik])} poin), "
                   f"dan yang paling menurunkan adalah {NAMA[turun]} ({sgn(kr[turun])} poin).")
    else:
        b = o["coef"].koef["ls"]
        out.append(f"Dari enam faktor, lama sekolah paling menonjol: tiap tambahan satu tahun berkaitan dengan persentase miskin yang {idn(-b, 2)} poin lebih rendah.")
    return out


# ------------------------------------------------------------------ What-If
def _frasa(k, v):
    arah = "naik" if v > 0 else "turun"
    if k in ("ls", "ahh"):
        return f"{NAMA[k]} {arah} {idn(abs(v), 1)} tahun"
    if k in ("pe", "tpt"):
        return f"{NAMA[k]} {arah} {idn(abs(v), 1)} poin"
    if k == "lnp":
        return f"PDRB per kapita {arah} {idn(abs(v), 0)}%"
    return f"{NAMA[k]} {arah} Rp{idn(abs(v), 0)}"


def whatif(wil, th, r, tampil):
    """r = hasil d.simulasi_faktor; tampil = {faktor: nilai slider}. Mengembalikan daftar paragraf."""
    o = d.ols()
    mt = o["data"][o["data"].tahun == th]
    jatim = mt.pm.mean()
    nama = d.short(wil)
    ubah = [b for b in r["baris"] if b["delta"] != 0]
    rank0 = int((mt.pm > r["aktual"]).sum()) + 1
    if not ubah:
        gap = r["aktual"] - jatim
        return [f"Pada {th}, persentase miskin {nama} adalah {pct(r['aktual'])}, {idn(abs(gap), 2)} poin {'di atas' if gap > 0 else 'di bawah'} "
                f"rata-rata Jawa Timur ({pct(jatim)}). Geser salah satu slider atau pakai tombol contoh untuk melihat perkiraan perubahannya."]

    frasa = daftar(_frasa(b["k"], tampil[b["k"]]) for b in ubah)
    lo, hi = max(0.0, r["skenario"] - r["rentang"]), r["skenario"] + r["rentang"]
    rank1 = int((mt[mt.wilayah != wil].pm > r["skenario"]).sum()) + 1
    gap = r["skenario"] - jatim
    p1 = (f"Jika {frasa}, persentase miskin {nama} diperkirakan {'turun' if r['total'] < 0 else 'naik'} dari {pct(r['aktual'])} "
          f"menjadi {pct(r['skenario'])} ({sgn(r['total'])} poin), dengan rentang 95% {idn(lo, 2)}–{idn(hi, 2)}%.")
    p2 = (f"Peringkatnya bergeser dari {rank0} ke {rank1} dari {len(mt)} wilayah (peringkat 1 = tertinggi)" if rank1 != rank0
          else f"Peringkatnya tetap {rank0} dari {len(mt)} wilayah")
    p2 += (f", dan angkanya masih {idn(gap, 2)} poin di atas rata-rata Jawa Timur ({pct(jatim)})." if gap > 0
           else f", dan angkanya sudah {idn(abs(gap), 2)} poin di bawah rata-rata Jawa Timur ({pct(jatim)}).")
    out = [p1, p2]

    if len(ubah) > 1:
        besar = max(ubah, key=lambda b: abs(b["efek"]))
        out.append(f"Pengaruh terbesar pada skenario ini datang dari {NAMA[besar['k']]} ({sgn(besar['efek'])} poin).")
    lemah = [NAMA[b["k"]] for b in ubah if o["coef"].p[b["k"]] >= .05]
    cat = []
    if abs(r["total"]) < r["rentang"]:
        cat.append(f"Perubahannya lebih kecil dari rentang 95% (±{idn(r['rentang'], 2)} poin), jadi arahnya belum bisa dipastikan.")
    if lemah:
        cat.append(f"{_cap(daftar(lemah))} tidak signifikan di model, sehingga hasil dari faktor ini sebaiknya dibaca hati-hati.")
    if cat:
        out.append(" ".join(cat))
    return out


# ------------------------------------------------------------------ halaman Insight (semua dihitung dari data dan model)
def temuan(ns, nt):
    """Tiga kalimat hasil regresi; menyesuaikan faktor yang signifikan pada model."""
    o = d.ols()
    coef, ef = o["coef"], d.beta_std()
    sig = [k for k in d.KEYS if coef.p[k] < .05]
    non = [k for k in d.KEYS if coef.p[k] >= .05]
    out = []
    if not sig:
        out.append("Tidak ada faktor yang signifikan secara statistik pada model ini.")
    else:
        kuat = max(sig, key=lambda k: abs(ef[k]))
        s = f"{_cap(NAMA[kuat])} paling kuat ({sgn(coef.koef[kuat], 2)} poin per {SATUAN[kuat]}"
        s += f"; signifikan {ns} dari {nt} tahun)." if kuat == "ls" else ")."
        out.append(s)
        lain = [k for k in sig if k != kuat]
        if lain:
            out.append(_cap(daftar(f"{NAMA[k]} {kekuatan(coef.p[k])} ({sgn(coef.koef[k], 2)}; p {_p(coef.p[k])})" for k in lain)) + ".")
    if non:
        s = f"{_cap(ANGKA[len(non)])} faktor lain tidak terbukti berpengaruh"
        s += "; garis kemiskinan tidak dibaca sebagai faktor yang bisa digeser." if "gk" in non else "."
        out.append(s)
    return out


def tertinggi(t, jenis):
    """Wilayah dengan persentase penduduk miskin tertinggi (5 untuk Semua/Kabupaten, 3 untuk Kota). Mengembalikan (DataFrame, kalimat)."""
    semua, cur = _data_tahun(t, jenis)
    jml = 3 if jenis == "Kota" else 5
    tp = cur.sort_values("pm", ascending=False).head(jml)
    jatim = semua.pm.mean()
    t3 = tp.head(3)
    out = [f"Pada {t}, persentase penduduk miskin tertinggi di {cakupan(jenis)} ada di " + daftar(f"{d.short(w)} ({pct(v)})" for w, v in t3.pm.items()) + "."]
    if (tp.pm < jatim).all():
        out.append(f"Seluruh wilayah ini masih di bawah rata-rata Jawa Timur ({pct(jatim)}); yang tertinggi {d.short(tp.index[0])} dengan {pct(tp.pm.iloc[0])}.")
    else:
        out.append(f"Rata-rata persentase penduduk miskin {len(tp)} wilayah ini {pct(tp.pm.mean())}, dibanding {pct(jatim)} di seluruh Jawa Timur.")
    rm = d.rmse()
    mis, baik = tp[tp.resid > rm], tp[tp.resid < -rm]
    if len(mis) or len(baik):
        bagian = []
        if len(mis):
            bagian.append(f"lebih miskin dari prediksi: {_n(mis.index)}")
        if len(baik):
            bagian.append(f"lebih baik dari prediksi: {_n(baik.index)}")
        out.append("Di antara wilayah ini, " + "; ".join(bagian) + f" (batas ±{idn(rm, 2)} poin).")
    else:
        out.append("Tidak ada wilayah yang menyimpang jelas dari prediksi.")
    return tp, out


def rekomendasi(t, jenis):
    """Maksimal 3 kartu: (instansi, judul, [kalimat], dasar). Semua isi berasal dari model dan data tahun t pada kelompok terpilih."""
    o = d.ols()
    coef = o["coef"]
    semua, cur = _data_tahun(t, jenis)
    if len(cur) < 3:
        return []
    rm = d.rmse()
    out = []
    # 1) lama sekolah di wilayah yang lama sekolahnya di bawah rata-rata Jatim
    if coef.p["ls"] < .05:
        rata = semua.ls.mean()
        kon = pd.Series({w: d.kontribusi(w, t)["ls"] for w in cur.index})
        tg = kon[(kon > 0) & (cur.ls < rata)].sort_values(ascending=False).head(3)
        if len(tg):
            kuat = kekuatan(coef.p["ls"])
            judul = ("Pantau" if kuat == "signifikan tipis" else "Prioritaskan") + f" lama sekolah di {_n(tg.index)}"
            out.append(("Dinas Pendidikan Jatim", judul,
                        [f"Lama sekolah {_n(tg.index)} di bawah rata-rata Jawa Timur ({idn(rata, 1)} tahun) dan menaikkan persentase penduduk miskin {sgn(tg.min(), 2)} sampai {sgn(tg.max(), 2)} poin dibanding rata-rata Jatim.",
                         f"Tiap tambahan satu tahun lama sekolah berkaitan dengan persentase penduduk miskin {idn(abs(coef.koef['ls']), 2)} poin lebih rendah."],
                        f"koefisien {sgn(coef.koef['ls'], 3)}, p {_p(coef.p['ls'])} ({kuat}); lama sekolah {idn(cur.loc[tg.index, 'ls'].mean(), 1)} tahun di wilayah ini."))
    # 2) faktor signifikan lain yang bisa digerakkan (signifikan tipis: 'Pantau', bukan 'Prioritaskan')
    for k in ("pe", "lnp", "tpt", "ahh"):
        if coef.p[k] >= .05:
            continue
        kon = pd.Series({w: d.kontribusi(w, t)[k] for w in cur.index})
        tg = kon[kon > 0].sort_values(ascending=False).head(3)
        if tg.empty:
            continue
        kuat = kekuatan(coef.p[k])
        judul = ("Pantau" if kuat == "signifikan tipis" else "Prioritaskan") + f" {NAMA[k]} di {_n(tg.index)}"
        out.append(("Bappeda Jatim", judul,
                    [f"{_n(tg.index)} {NAMA[k]}nya menaikkan persentase penduduk miskin {sgn(tg.min(), 2)} sampai {sgn(tg.max(), 2)} poin dibanding rata-rata Jawa Timur.",
                     "Pengaruhnya tipis secara statistik, jadi jadikan pendukung dan bukan satu-satunya dasar keputusan." if kuat == "signifikan tipis" else
                     f"Tiap {SATUAN[k] if k != 'pe' else 'poin'} tambahan berkaitan dengan persentase penduduk miskin {idn(abs(coef.koef[k]), 2)} poin {'lebih rendah' if coef.koef[k] < 0 else 'lebih tinggi'}."],
                    f"koefisien {sgn(coef.koef[k], 3)}, p {_p(coef.p[k])} ({kuat})."))
    # 3) wilayah yang menyimpang dari prediksi
    pos = cur[cur.resid > rm].sort_values("resid", ascending=False).head(3)
    neg = cur[cur.resid < -rm].sort_values("resid").head(3)
    if len(pos):
        out.append(("Dinas Sosial Jatim dan BP Taskin", f"Telaah penyebab di luar model di {_n(pos.index)}",
                    [f"{_n(pos.index)} lebih miskin dari prediksi, melampaui batas ±{idn(rm, 2)} poin (selisih {sgn(pos.resid.min(), 2)} sampai {sgn(pos.resid.max(), 2)} poin)."],
                    f"selisih aktual − prediksi tahun {t}; RMSE model {idn(rm, 2)} poin."))
    if len(neg):
        cat = [f"{_n(neg.index)} lebih baik dari prediksi, melampaui batas ±{idn(rm, 2)} poin (selisih {sgn(neg.resid.min(), 2)} sampai {sgn(neg.resid.max(), 2)} poin)."]
        if any(w in BERPENGARUH for w in neg.index):
            cat.append("Kota Batu adalah pengamatan berpengaruh (Cook's D), jadi bacalah hati-hati.")
        out.append(("Bappeda Jatim", f"Telaah penyebab di {_n(neg.index)}", cat, f"selisih aktual − prediksi tahun {t}; RMSE model {idn(rm, 2)} poin."))
    return out[:3]


def catatan():
    o = d.ols()
    return ["Hubungan statistik, bukan sebab-akibat: koefisien tidak membuktikan bahwa mengubah satu faktor akan mengubah kemiskinan.",
            f"Model memakai data {d.YEARS_X[0]}–{d.YEARS_X[-1]} (n = {o['n']}), dengan {o['G']} wilayah per tahun.",
            f"Sekitar {idn((1 - o['r2']) * 100, 0)}% variasi persentase miskin tidak dijelaskan enam faktor ini.",
            f"Prediksi dianggap sesuai bila selisih aktual − prediksi dalam ±{idn(d.rmse(), 2)} poin (RMSE). Rentang simulasi 95% = ±{idn(d.rentang95(), 2)} poin.",
            "Metodologi garis kemiskinan antartahun bisa berbeda."]
