"""Statistik dan kalimat insight dinamis (semua angka dihitung dari data, bukan diketik).
Tanpa dependensi Streamlit. Tiap insight = daftar (label, teks) dengan label DATA / TAFSIRAN / USULAN."""
from functools import lru_cache
import numpy as np
import pandas as pd
from scipy import stats
from . import data as d
from .data import KEYS, PILAR, CL, TAHUN, fmt, tanda

ALPHA = 0.05
VARS = {**PILAR, "total": "Skor total"}
PAIRS = [(2023, 2024), (2024, 2025), (2023, 2025)]
# Perubahan pilar dianggap "serempak" bila signifikan, besar (median selisih >= poin ini), dan searah di >= porsi ini dari seluruh daerah.
SEREMPAK_POIN, SEREMPAK_PORSI = 5.0, 0.75


# ------------------------------------------------------------------ statistik
def holm(p) -> list:
    """Koreksi Holm-Bonferroni (menjaga peluang salah-positif keluarga uji tetap 5%)."""
    p = np.asarray(p, float)
    m = len(p)
    adj = np.empty(m)
    run = 0.0
    for rank, i in enumerate(np.argsort(p)):
        run = max(run, min(1.0, (m - rank) * p[i]))
        adj[i] = run
    return adj.tolist()


@lru_cache(maxsize=1)
def wilcoxon_table() -> pd.DataFrame:
    """Uji Wilcoxon signed-rank berpasangan (38 daerah) antar tahun untuk 4 pilar dan skor total; p dikoreksi Holm (15 uji)."""
    df = d.data()
    rows = []
    for a, b in PAIRS:
        for k, nama in VARS.items():
            w = df.pivot(index="wilayah", columns="tahun", values=k)
            dif = w[b] - w[a]
            rows.append(dict(Perbandingan=f"{a} → {b}", a=a, b=b, key=k, Variabel=nama,
                             median=float(dif.median()), naik=int((dif > 0).sum()), turun=int((dif < 0).sum()),
                             p=float(stats.wilcoxon(w[b], w[a]).pvalue)))
    t = pd.DataFrame(rows)
    t["p_holm"] = holm(t.p)
    t["signifikan"] = t.p_holm < ALPHA
    return t


@lru_cache(maxsize=1)
def outlier_table() -> pd.DataFrame:
    """Pencilan menurut aturan Tukey (di luar Q1 - 1,5 IQR dan Q3 + 1,5 IQR), per tahun."""
    df = d.data()
    rows = []
    for y, g in df.groupby("tahun"):
        for k, nama in VARS.items():
            q1, q3 = g[k].quantile([.25, .75])
            lo, hi = q1 - 1.5 * (q3 - q1), q3 + 1.5 * (q3 - q1)
            for _, r in g[(g[k] < lo) | (g[k] > hi)].iterrows():
                rows.append(dict(tahun=int(y), Variabel=nama, Wilayah=r.wilayah, Nilai=float(r[k]),
                                 Batas=float(hi if r[k] > hi else lo), Arah="tinggi" if r[k] > hi else "rendah"))
    return pd.DataFrame(rows, columns=["tahun", "Variabel", "Wilayah", "Nilai", "Batas", "Arah"])


@lru_cache(maxsize=1)
def lonjakan(batas: float = 20.0) -> pd.DataFrame:
    """Perubahan satu pilar >= batas poin dalam satu tahun (indikasi data tidak stabil / perubahan metode)."""
    df = d.data()
    rows = []
    for k, nama in PILAR.items():
        w = df.pivot(index="wilayah", columns="tahun", values=k)
        for a, b in [(2023, 2024), (2024, 2025)]:
            dif = w[b] - w[a]
            for wil in dif[dif.abs() >= batas].index:
                rows.append(dict(Wilayah=wil, Pilar=nama, Periode=f"{a} → {b}", Awal=w.at[wil, a], Akhir=w.at[wil, b], Selisih=dif[wil]))
    return pd.DataFrame(rows, columns=["Wilayah", "Pilar", "Periode", "Awal", "Akhir", "Selisih"])


@lru_cache(maxsize=1)
def bukti_serempak() -> pd.DataFrame:
    """Berapa daerah yang bergerak searah: bukti bahwa pergeseran 2024-2025 bukan kejadian per daerah."""
    df = d.data()
    w = {k: df.pivot(index="wilayah", columns="tahun", values=k) for k in KEYS}
    n = len(w["ket"])
    rows = [("Keterampilan Digital turun 2023 → 2025", int((w["ket"][2025] < w["ket"][2023]).sum())),
            ("Keterampilan Digital turun 2024 → 2025", int((w["ket"][2025] < w["ket"][2024]).sum())),
            ("Pemberdayaan naik 2024 → 2025", int((w["pem"][2025] > w["pem"][2024]).sum())),
            ("Pekerjaan naik 2023 → 2024", int((w["pek"][2024] > w["pek"][2023]).sum()))]
    return pd.DataFrame(rows, columns=["Indikator", "Jumlah daerah"]).assign(Dari=n)


@lru_cache(maxsize=1)
def kota_kab_table() -> pd.DataFrame:
    """Rata-rata kota vs kabupaten dan uji Mann-Whitney (9 kota vs 29 kabupaten), p dikoreksi Holm (15 uji)."""
    df = d.data()
    rows = []
    for y, g in df.groupby("tahun"):
        for k, nama in VARS.items():
            kota, kab = g[g.jenis == "Kota"][k], g[g.jenis == "Kabupaten"][k]
            rows.append(dict(tahun=int(y), Variabel=nama, Kota=float(kota.mean()), Kabupaten=float(kab.mean()),
                             Selisih=float(kota.mean() - kab.mean()), p=float(stats.mannwhitneyu(kota, kab).pvalue)))
    t = pd.DataFrame(rows)
    t["p_holm"] = holm(t.p)
    t["signifikan"] = t.p_holm < ALPHA
    return t


@lru_cache(maxsize=1)
def silhouette() -> pd.Series:
    """Silhouette cluster per tahun (z-score per tahun, label cluster yang dipakai dashboard). Makin dekat 1, makin tegas batas antar cluster."""
    from sklearn.metrics import silhouette_score
    out = {}
    for y, g in d.data().groupby("tahun"):
        z = (g[KEYS] - g[KEYS].mean()) / g[KEYS].std(ddof=0)
        out[int(y)] = float(silhouette_score(z, g.cluster))
    return pd.Series(out)


def karakter_cluster() -> dict:
    """Profil gabungan 3 tahun per cluster dan porsi pembeda antar cluster."""
    df = d.data()
    prof = df.groupby("cluster")[KEYS + ["total"]].mean().reindex(CL)
    prof["n"] = df.groupby("cluster").size().reindex(CL)
    th_sd = (prof.loc["Tinggi", KEYS] - prof.loc["Sedang", KEYS])
    sd_rd = (prof.loc["Sedang", KEYS] - prof.loc["Rendah", KEYS])
    return dict(profil=prof, tinggi_sedang=th_sd, sedang_rendah=sd_rd,
                porsi_ts=th_sd / th_sd.sum() * 100, porsi_sr=sd_rd / sd_rd.sum() * 100)


@lru_cache(maxsize=1)
def pola() -> pd.DataFrame:
    """Pola cluster 3 tahun per daerah dan kelompok prioritas bagi daerah Rendah 2025."""
    df = d.data()
    c = df.pivot(index="wilayah", columns="tahun", values="cluster")
    s = df.pivot(index="wilayah", columns="tahun", values="total")
    r = df.pivot(index="wilayah", columns="tahun", values="peringkat")
    out = pd.DataFrame({"c23": c[2023], "c24": c[2024], "c25": c[2025], "skor23": s[2023], "skor25": s[2025],
                        "d_skor": s[2025] - s[2023], "rank23": r[2023], "rank25": r[2025]})
    out["pola"] = out.c23 + " → " + out.c24 + " → " + out.c25
    idx = {c_: i for i, c_ in enumerate(CL)}        # 0 = Tinggi ... 2 = Rendah
    out["arah"] = [("Naik" if idx[x.c25] < idx[x.c23] else "Turun" if idx[x.c25] > idx[x.c23] else
                    ("Stabil" if x.c24 == x.c23 else "Naik-turun")) for x in out.itertuples()]

    def kel(x):
        if x.c25 != "Rendah":
            return ""
        if x.c23 == x.c24 == "Rendah":
            return "Rendah 3 tahun (paling kritis)"
        if x.c24 == "Rendah":
            return "Rendah sejak 2024"
        if x.c23 == "Rendah":
            return "Tidak stabil (Rendah → Sedang → Rendah)"
        return "Baru turun di 2025"
    out["kelompok"] = [kel(x) for x in out.itertuples()]
    return out


GRUP_URUT = ["Rendah 3 tahun (paling kritis)", "Rendah sejak 2024", "Baru turun di 2025", "Tidak stabil (Rendah → Sedang → Rendah)"]


def prioritas(t: int = 2025) -> pd.DataFrame:
    """Daerah cluster Rendah pada tahun t, pilar terlemah, dan jarak ke rata-rata cluster Sedang pada pilar itu."""
    cur = d.tahun_df(t)
    rendah = cur[cur.cluster == "Rendah"].copy()
    sedang = d.rata_cluster(t, "Sedang")
    inv = {v: k for k, v in PILAR.items()}
    rendah["kelompok"] = rendah.wilayah.map(pola().kelompok)
    rendah["nilai_pilar"] = [r[inv[r.pilar_terlemah]] for _, r in rendah.iterrows()]
    rendah["target_sedang"] = [sedang[inv[p]] for p in rendah.pilar_terlemah]
    rendah["kurang"] = rendah.target_sedang - rendah.nilai_pilar
    rendah["urut"] = rendah.kelompok.map({g: i for i, g in enumerate(GRUP_URUT)})
    return rendah.sort_values(["urut", "total"])


# ------------------------------------------------------------------ pembantu insight halaman Insight / Ringkasan
@lru_cache(maxsize=1)
def serempak_tabel() -> pd.DataFrame:
    """Perubahan pilar antar tahun berurutan yang signifikan (Holm), besar, dan searah di sebagian besar daerah. Urut menurut besar median."""
    wt = wilcoxon_table().copy()
    n = int(d.data().wilayah.nunique())
    wt["porsi"] = wt[["naik", "turun"]].max(axis=1) / n
    urut = {f"{x} → {y}" for x, y in zip(TAHUN, TAHUN[1:])}
    pil = wt[wt.Perbandingan.isin(urut) & (wt.key != "total")]
    sr = pil[pil.signifikan & (pil["median"].abs() >= SEREMPAK_POIN) & (pil.porsi >= SEREMPAK_PORSI)]
    return sr.reindex(sr["median"].abs().sort_values(ascending=False).index)


def catatan_konfirmasi(t=None) -> str:
    """Satu kalimat catatan 'perlu dikonfirmasi' (kosong bila tidak ada). t = hanya perubahan yang berakhir di tahun itu."""
    sr = serempak_tabel()
    if t is not None:
        sr = sr[sr.b == t]
    if sr.empty:
        return ""
    waktu = f" pada {t}" if t is not None else ""
    return (f"{len(sr)} perubahan pilar bergeser serempak di hampir semua daerah{waktu}; "
            "konfirmasi ke sumber data sebelum dibaca sebagai perubahan riil (rincian di halaman Insight).")


def rata_median_naik(t0=TAHUN[0], t1=TAHUN[-1]) -> tuple:
    """(kenaikan rata-rata skor total, median kenaikan per daerah) dari t0 ke t1."""
    s = d.data().pivot(index="wilayah", columns="tahun", values="total")
    return float((s[t1] - s[t0]).mean()), float((s[t1] - s[t0]).median())


def sd_populasi(t: int) -> float:
    """SD populasi (ddof=0) skor total semua wilayah pada tahun t; satu-satunya definisi SD di dashboard ini."""
    return float(d.tahun_df(t).total.std(ddof=0))


def naik_peringkat(t: int, poin: float = 4.0) -> dict:
    """Berapa peringkat naik bila satu pilar +poin (skor total +poin/4), daerah lain tetap. Dihitung untuk tiap wilayah pada tahun t."""
    cur = d.tahun_df(t).set_index("wilayah").total
    tambah = poin / len(KEYS)
    out = {}
    for w, v in cur.items():
        r0 = int((cur > v).sum()) + 1
        r1 = int((cur.drop(w) > v + tambah).sum()) + 1
        out[w] = (r0, r1)
    maks = max(out, key=lambda w: out[w][0] - out[w][1])
    return dict(tambah=tambah, maks=maks, r0=out[maks][0], r1=out[maks][1], naik=out[maks][0] - out[maks][1],
                median=float(pd.Series([a - b for a, b in out.values()]).median()))


def cluster_turun_skor_naik() -> dict:
    """Daerah yang clusternya turun (2023 -> 2025) tetapi skor totalnya naik; contoh = kenaikan terkecil dan terbesar."""
    p = pola()
    turun = p[p.arah == "Turun"]
    x = turun[turun.d_skor > 0].sort_values("d_skor")
    return dict(n=len(x), dari=len(turun), kecil=x.index[0] if len(x) else None, besar=x.index[-1] if len(x) else None,
                d_kecil=float(x.d_skor.iloc[0]) if len(x) else 0.0, d_besar=float(x.d_skor.iloc[-1]) if len(x) else 0.0)


@lru_cache(maxsize=1)
def tabel_konfirmasi() -> pd.DataFrame:
    """Satu tabel ringkas 'data yang perlu dikonfirmasi': pergeseran serempak, lonjakan, dan pencilan."""
    n = int(d.data().wilayah.nunique())
    rows = []
    for r in serempak_tabel().itertuples():
        k = r.naik if r.median > 0 else r.turun
        rows.append(("Pergeseran serempak", r.Variabel, r.Perbandingan,
                     f"median {tanda(r.median)} poin; {'naik' if r.median > 0 else 'turun'} di {k} dari {n} daerah"))
    lj = lonjakan()
    for (pil, per), g in lj.groupby(["Pilar", "Periode"], sort=False):
        x = g.loc[g.Selisih.abs().idxmax()]
        naik, turun = int((g.Selisih > 0).sum()), int((g.Selisih < 0).sum())
        arah_ = " dan ".join(([f"{naik} daerah naik"] if naik else []) + ([f"{turun} daerah turun"] if turun else []))
        rows.append(("Lonjakan ≥ 20 poin", pil, per, f"{arah_}; terbesar {x.Wilayah} ({tanda(x.Selisih)})"))
    ot = outlier_table()
    for (wil, var, ar_), g in ot.groupby(["Wilayah", "Variabel", "Arah"], sort=False):
        th = sorted(g.tahun)
        posisi = "di atas" if ar_ == "tinggi" else "di bawah"
        ket = (f"{posisi} batas Tukey di {len(th)} tahun" if len(th) > 1
               else f"{posisi} batas Tukey ({fmt(g.Nilai.iloc[0])} vs {fmt(g.Batas.iloc[0])})")
        rows.append(("Pencilan", f"{wil} · {var}", ", ".join(map(str, th)), ket))
    return pd.DataFrame(rows, columns=["Jenis", "Yang dicek", "Periode", "Keterangan"])


# ------------------------------------------------------------------ kalimat insight (maksimal 3 kalimat per teks)
def _daftar(ws, maks=6):
    ws = list(ws)
    if len(ws) > maks:
        return ", ".join(ws[:maks]) + f", dan {len(ws) - maks} lainnya"
    return ws[0] if len(ws) == 1 else ", ".join(ws[:-1]) + (" dan " if len(ws) == 2 else ", dan ") + ws[-1] if ws else ""


def _komposisi(cur):
    return "/".join(str(int((cur.cluster == c).sum())) for c in CL)


def ringkas_filter(t: int, jenis: str) -> str:
    """Insight Ringkasan (3 kalimat) sesuai filter tahun dan tipe wilayah: tertinggi/terendah, komposisi cluster, pilar terlemah."""
    cur = d.tahun_df(t)
    sub = cur if jenis == "Semua" else cur[cur.jenis == jenis]
    nama = "seluruh kabupaten/kota" if jenis == "Semua" else jenis.lower()
    top, bot = sub.iloc[0], sub.iloc[-1]
    mp = sub[KEYS].mean()
    return (f"Pada {t}, rata-rata skor total {nama} ({len(sub)} wilayah) adalah {fmt(sub.total.mean())}, tertinggi {top.wilayah} "
            f"({fmt(top.total)}) dan terendah {bot.wilayah} ({fmt(bot.total)}). "
            f"Komposisi cluster Tinggi/Sedang/Rendah = {_komposisi(sub)}, dengan {int((sub.cluster == 'Rendah').sum())} dari {len(sub)} wilayah di cluster Rendah. "
            f"Pilar terlemah rata-rata adalah {PILAR[mp.idxmin()]} ({fmt(mp.min())}).")


def insight_jatim() -> str:
    """Level 1 Drilldown: gambaran Jawa Timur tiga tahun (3 kalimat)."""
    df = d.data()
    mt = df.groupby("tahun").total.mean()
    mp = df.groupby("tahun")[KEYS].mean()
    ubah = mp.loc[2025] - mp.loc[2023]
    naik, turun = ubah.idxmax(), ubah.idxmin()
    komp = "; ".join(f"{y} {_komposisi(d.tahun_df(y))}" for y in TAHUN)
    return (f"Rata-rata skor total Jawa Timur naik dari {fmt(mt[2023])} (2023) ke {fmt(mt[2024])} (2024) lalu {fmt(mt[2025])} (2025). "
            f"Komposisi cluster Tinggi/Sedang/Rendah: {komp}. "
            f"Dari 2023 ke 2025, {PILAR[naik]} naik paling besar ({tanda(ubah[naik])} poin) "
            f"sedangkan {PILAR[turun]} {'turun' if ubah[turun] < 0 else 'naik paling kecil'} {fmt(abs(ubah[turun]))} poin.")


def insight_l1(t: int) -> str:
    """Level 2 Drilldown: komposisi cluster satu tahun (3 kalimat)."""
    cur = d.tahun_df(t)
    prof = cur.groupby("cluster")[KEYS + ["total"]].mean().reindex(CL)
    n = cur.groupby("cluster").size().reindex(CL).fillna(0).astype(int)
    gap = prof.loc["Tinggi", KEYS] - prof.loc["Rendah", KEYS]
    pil = gap.idxmax()
    return (f"{t}: cluster Tinggi {n['Tinggi']} wilayah, Sedang {n['Sedang']}, Rendah {n['Rendah']}, dengan rata-rata skor total "
            f"{fmt(prof.loc['Tinggi', 'total'])}, {fmt(prof.loc['Sedang', 'total'])}, dan {fmt(prof.loc['Rendah', 'total'])}. "
            f"Pilar yang paling membedakan Tinggi dan Rendah adalah {PILAR[pil]} (selisih {fmt(gap[pil])} poin). "
            f"{int(cur.borderline.sum())} wilayah dekat batas cluster, jadi perpindahan satu tingkat bisa hanya pergeseran tipis.")


def insight_l2(t: int, c: str) -> str:
    """Level 3 Drilldown: kabupaten dan kota dalam satu cluster (maksimal 3 kalimat)."""
    cur = d.tahun_df(t)
    sub = cur[cur.cluster == c]
    kab, kota = sub[sub.jenis == "Kabupaten"], sub[sub.jenis == "Kota"]
    s = f"Cluster {c} {t} berisi {len(sub)} wilayah ({len(kab)} kabupaten, {len(kota)} kota)"
    rata = ([f"kabupaten {fmt(kab.total.mean())}"] if len(kab) else []) + ([f"kota {fmt(kota.total.mean())}"] if len(kota) else [])
    s += f" dengan rata-rata skor {' dan '.join(rata)}."
    pt = sub.pilar_terlemah.value_counts()
    s += f" Pilar terlemah yang paling sering muncul adalah {pt.index[0]} ({pt.iloc[0]} dari {len(sub)} wilayah)."
    if len(kota):
        s += f" Kota di cluster ini: {_daftar(kota.wilayah, 4)}."
    return s


def insight_l3(t: int, c: str, jenis: str) -> str:
    """Level 4 Drilldown: daftar kabupaten atau kota (maksimal 3 kalimat)."""
    cur = d.tahun_df(t)
    sub = cur[(cur.cluster == c) & (cur.jenis == jenis)]
    top, bot = sub.iloc[0], sub.iloc[-1]
    s = (f"{len(sub)} {jenis.lower()} di cluster {c} ({t}) memiliki skor {fmt(bot.total)} ({bot.wilayah}) sampai {fmt(top.total)} ({top.wilayah}), "
         f"rentang {fmt(top.total - bot.total)} poin.")
    pt = sub.pilar_terlemah.value_counts()
    s += " Pilar terlemah per daerah: " + ", ".join(f"{k} {v}" for k, v in pt.items())
    s += "; titik lemahnya tersebar, jadi pembinaan lebih tepat per daerah." if len(pt) > 1 and pt.iloc[0] / len(sub) < .6 else "."
    nb = sub[sub.borderline]
    s += f" Dekat batas cluster: {_daftar(nb.wilayah, 4)}." if len(nb) else " Tidak ada yang dekat batas cluster."
    return s


def insight_l4(t: int, w: str) -> str:
    """Level 5 Drilldown: profil satu wilayah (3 kalimat). Penanda tambahan (dekat batas, lonjakan) ada di catatan_l4()."""
    df = d.data()
    r = df[df.wilayah == w].set_index("tahun")
    row = r.loc[t]
    riw = " → ".join(r.loc[y, "cluster"] for y in TAHUN)
    s = (f"{w} pada {t}: skor {fmt(row.total)}, peringkat {int(row.peringkat)} dari 38, cluster {row.cluster} (riwayat {riw}).")
    s += (f" Dari 2023 ke 2025 skornya {fmt(r.loc[2023, 'total'])} → {fmt(r.loc[2025, 'total'])} dan peringkatnya "
          f"{int(r.loc[2023, 'peringkat'])} → {int(r.loc[2025, 'peringkat'])}")
    if t > 2023 and r.loc[2023, "cluster"] != row.cluster and row.total > r.loc[2023, "total"] and CL.index(row.cluster) > CL.index(r.loc[2023, "cluster"]):
        s += "; cluster turun walau skor naik karena kenaikannya lebih lambat dari rata-rata provinsi."
    else:
        s += "."
    inv = {v: k for k, v in PILAR.items()}
    kunci = inv[row.pilar_terlemah]
    s += f" Pilar terlemahnya {row.pilar_terlemah} ({fmt(-row.gap_terlemah)} poin di bawah rata-rata Jatim)"
    nxt = {"Rendah": "Sedang", "Sedang": "Tinggi"}.get(row.cluster)
    if nxt:
        tgt = d.rata_cluster(t, nxt)[kunci]
        s += f"; untuk menyamai rata-rata cluster {nxt} perlu naik sekitar {fmt(max(tgt - row[kunci], 0))} poin ({fmt(row[kunci])} ke {fmt(tgt)})."
    else:
        s += "."
    return s


def catatan_l4(t: int, w: str) -> list:
    """Penanda kecil di bawah insight profil wilayah: dekat batas cluster dan lonjakan data."""
    row = d.data().query("wilayah == @w and tahun == @t").iloc[0]
    out = []
    if row.borderline:
        out.append(f"Dekat batas cluster {row.cluster_terdekat} (selisih jarak {fmt(row.selisih_jarak)}), jadi mudah berpindah.")
    lon = lonjakan()
    lon = lon[lon.Wilayah == w]
    if len(lon):
        x = lon.iloc[0]
        out.append(f"{x.Pilar} berubah {tanda(x.Selisih)} poin pada {x.Periode}, indikasi data kurang stabil.")
    return out


def insight_whatif(t: int, wil: str, res: dict) -> str:
    """Insight What-If dari hasil simulasi (3 kalimat)."""
    f, sk = res["faktual"], res["skenario"]
    sel = res["nilai_skenario"] - res["nilai_faktual"]
    if float(sel.abs().sum()) == 0:
        return f"{d.short(wil)} belum diubah. Geser pengaturan di atas untuk melihat simulasinya."
    p = sel.idxmax()
    pindah = (f"cluster berubah dari {f['cluster']} ke {sk['cluster']}" if f["cluster"] != sk["cluster"] else f"tetap di cluster {f['cluster']}")
    return (f"{wil} naik dari skor {fmt(f['total'])} ke {fmt(sk['total'])} ({tanda(sk['total'] - f['total'])}) pada {t}; peringkat {f['rank']} → {sk['rank']}, {pindah}. "
            f"Pilar yang paling bergerak adalah {PILAR[p]} ({tanda(sel[p])} poin). "
            f"Ini simulasi hitungan dengan asumsi daerah lain tetap, bukan prediksi sebab-akibat.")


# ------------------------------------------------------------------ cara hitung KPI
CARA_HITUNG = [
    ("Rata-rata skor total", "Skor total tiap wilayah = rata-rata 4 pilar (bobot sama). KPI = rata-rata skor total seluruh wilayah pada filter. Selisih dihitung terhadap 2023."),
    ("Wilayah cluster Rendah", "Jumlah wilayah berlabel Rendah pada tahun terpilih. Label berasal dari KMeans k=3 pada z-score per tahun; Rendah = rata-rata z-score total terendah."),
    ("Rentang kesenjangan", "Skor total tertinggi dikurangi terendah. SD populasi = simpangan baku populasi (pembagi N) skor total wilayah pada filter; definisi yang sama dipakai di seluruh dashboard."),
    ("Pilar terlemah", "Pilar dengan rata-rata nilai terendah di antara 4 pilar pada filter. Untuk satu daerah, pilar terlemah memakai z-score terendah (terlemah relatif terhadap 38 daerah)."),
]
