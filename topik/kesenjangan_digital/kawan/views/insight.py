"""Insight Kesenjangan Digital: satu halaman ringkas, empat blok, dibaca dari atas ke bawah.
  1. Temuan utama  2. Data yang perlu dikonfirmasi  3. Cluster dan daerah prioritas  4. Rekomendasi
Semua angka, nama wilayah, arah (naik/turun), dan status dihitung dari data setiap halaman dibuka, jadi isinya ikut berubah bila data atau
cluster diperbarui. Tiap teks insight maksimal 3 kalimat; tabel rinci dan catatan membaca hasil ada di panel lipat."""
import pandas as pd
import streamlit as st
from topik.kesenjangan_digital.kawan.utils import analisis as a, data as d, style, ui
from topik.kesenjangan_digital.kawan.utils.data import KEYS, PILAR, TAHUN, fmt, tanda


def pv(p):
    return "<0,001" if p < .001 else fmt(p, 3)


def arah(x, naik="naik", turun="turun"):
    return naik if x > 0 else turun


def komposisi(t):
    cur = d.tahun_df(t)
    return "/".join(str(int((cur.cluster == c).sum())) for c in d.CL)


def _tinggi_tabel(n, maks=560):
    """Tinggi tabel agar semua baris terlihat tanpa gulir di dalam tabel (baris pertama dan header tidak terpotong)."""
    return int(min(maks, 36 * (n + 1) + 6))


def render():
    ui.banner()
    df = d.data()
    T0, T1 = TAHUN[0], TAHUN[-1]
    n = int(df[df.tahun == T0].wilayah.nunique())
    mt = df.groupby("tahun").total.mean()
    sd = df.groupby("tahun").total.std(ddof=0)            # SD populasi (satu definisi di seluruh dashboard)
    rng = df.groupby("tahun").total.max() - df.groupby("tahun").total.min()
    cur = d.tahun_df(T1)
    kar, pola = a.karakter_cluster(), a.pola()
    sil = a.silhouette()
    wt = a.wilcoxon_table()
    sr = a.serempak_tabel()
    ot, lj = a.outlier_table(), a.lonjakan()
    pri = a.prioritas(T1)
    selalu_r = list(pola[(pola[["c23", "c24", "c25"]] == "Rendah").all(axis=1)].index)
    selalu_t = list(pola[(pola[["c23", "c24", "c25"]] == "Tinggi").all(axis=1)].index)
    ds, (d_rata, d_median) = mt[T1] - mt[T0], a.rata_median_naik(T0, T1)
    ds_sd = sd[T1] - sd[T0]
    kata_sd = "melebar" if ds_sd > .1 * sd[T0] else "menyempit" if ds_sd < -.1 * sd[T0] else "relatif tetap"

    # ------------------------------------------------------------ catatan membaca hasil (panel lipat)
    pr = kar["profil"]
    pil_r = pr.loc["Rendah", KEYS].idxmin()
    contoh = "; ".join(f"{r.Variabel} {r.Perbandingan}" for _, r in sr.head(2).iterrows())
    style.panel_cara([
        ("Cluster bersifat relatif",
         f"KMeans k=3 pada z-score per tahun, jadi cluster membandingkan daerah dengan daerah lain pada tahun yang sama, bukan dengan standar tetap. "
         f"Silhouette rata-rata {fmt(sil.mean())} ({fmt(sil.min())}–{fmt(sil.max())} per tahun): "
         + ("batas antar cluster lemah" if sil.mean() < .25 else "batas antar cluster tidak tegas" if sil.mean() < .5 else "batas antar cluster cukup tegas")
         + f". Pilar {PILAR[pil_r]} paling rendah di cluster Rendah (rata-rata {fmt(pr.loc['Rendah', pil_r])}). Baca cluster sebagai tingkatan, bukan sekat kaku."),
        ("Skor total dan cluster dibaca berdampingan",
         f"Skor total = rata-rata empat pilar. Rata-rata skor {arah(ds)} {fmt(abs(ds))} poin dari {T0} ke {T1}, sedangkan komposisi cluster Tinggi/Sedang/Rendah "
         f"{komposisi(T0)} → {komposisi(T1)}. Perubahan yang merata di semua daerah tidak terlihat dari cluster, tetapi terlihat di tren pilar."),
        ("Pergeseran serempak perlu dikonfirmasi",
         (f"Ada {len(sr)} perubahan pilar yang besar (median ≥ {fmt(a.SEREMPAK_POIN, 0)} poin) dan searah di ≥ {fmt(a.SEREMPAK_PORSI * 100, 0)}% daerah, antara lain {contoh}. "
          "Pola seperti ini lebih mirip pergeseran indikator atau metode daripada hasil kinerja tiap daerah, jadi sebaiknya dikonfirmasi ke sumber data.")
         if len(sr) else
         f"Tidak ada perubahan pilar yang besar (median ≥ {fmt(a.SEREMPAK_POIN, 0)} poin) dan searah di ≥ {fmt(a.SEREMPAK_PORSI * 100, 0)}% daerah pada data ini."),
        ("Arti 'signifikan'",
         "Wilcoxon berpasangan untuk perubahan antar tahun dan Mann-Whitney untuk kota vs kabupaten, dikoreksi Holm; signifikan berarti p Holm < 0,05. "
         "Itu artinya perubahan atau selisihnya konsisten, bukan berarti besar atau penting."),
        ("Simpangan baku (SD populasi)",
         "Semua SD di dashboard ini adalah SD populasi (pembagi N, bukan N − 1) dari skor total 38 wilayah pada tahun yang bersangkutan."),
        ("Pencilan dan lonjakan",
         "Pencilan memakai aturan Tukey (di luar 1,5 × rentang antar-kuartil). Lonjakan = perubahan satu pilar 20 poin atau lebih dalam setahun. Keduanya penanda untuk dicek, bukan bukti data salah."),
        ("Yang belum diuji",
         "Pola wilayah (misalnya Madura atau Jawa Timur bagian barat) belum diuji, jadi tidak dijadikan kesimpulan. "
         "Rekomendasi disusun dari data, bukan hasil evaluasi program."),
    ], judul="Catatan membaca hasil")

    # ============================================================ 1. Temuan utama
    style.bagian(1, "Temuan utama", "Ke arah mana skor bergerak, dan apa yang paling mendesak?")
    c = st.columns(3)
    with c[0]:
        style.kpi("k1", f"Skor rata-rata {arah(ds)}, kesenjangan {kata_sd}", f"{tanda(ds)} poin",
                  f"{fmt(mt[T0])} → {fmt(mt[T1])} · SD populasi {fmt(sd[T0])} → {fmt(sd[T1])}")
    with c[1]:
        style.kpi("k3", f"Cluster Rendah selama {len(TAHUN)} tahun", f"{len(selalu_r)} wilayah", "paling kritis" if selalu_r else "tidak ada")
    with c[2]:
        style.kpi("k4", "Perlu dikonfirmasi", f"{len(sr)} perubahan", f"pilar bergeser serempak ({T0}–{T1})")
    st.markdown('<div style="height:14px"></div>', unsafe_allow_html=True)
    kal = [f"Rata-rata skor total {arah(ds)} {tanda(d_rata)} poin dari {T0} ke {T1}, sedangkan median perubahan per daerah {tanda(d_median)} poin.",
           f"Kesenjangan {kata_sd}: SD populasi {fmt(sd[T0])} ({T0}) menjadi {fmt(sd[T1])} ({T1}), rentang skor {fmt(rng[T0])} menjadi {fmt(rng[T1])} poin."]
    if len(sr):
        kal.append(f"{len(sr)} perubahan pilar bergeser serempak, jadi kenaikan atau penurunan itu belum bisa dibaca sebagai perubahan riil sebelum dikonfirmasi.")
    style.insight_card("", " ".join(kal), "b")

    # ============================================================ 2. Data yang perlu dikonfirmasi
    style.bagian(2, "Data yang perlu dikonfirmasi", "Perubahan dan nilai mana yang perlu dicek ke sumber sebelum dipakai?")
    urut = {f"{x} → {y}" for x, y in zip(TAHUN, TAHUN[1:])}
    wb = wt[wt.Perbandingan.isin(urut)]
    sig = wb[wb.signifikan]
    n_pencilan = len(ot.groupby(["Wilayah", "Variabel", "Arah"])) if len(ot) else 0
    kal = (f"Dari {len(wb)} uji antar tahun berurutan, {len(sig)} signifikan setelah koreksi Holm dan {len(sr)} di antaranya besar serta searah di hampir semua daerah. "
           f"Selain itu ada {len(lj)} lonjakan 20 poin atau lebih dalam setahun dan {n_pencilan} pencilan (daerah × pilar). "
           + ("Pola serempak lebih mirip pergeseran indikator atau metode daripada kinerja tiap daerah, jadi konfirmasi ke sumber data dulu."
              if len(sr) else "Tidak ada pergeseran serempak, jadi perubahan yang tampak lebih mungkin berasal dari kondisi tiap daerah."))
    style.insight_card("", kal, "b")
    tk = a.tabel_konfirmasi()
    if len(tk):
        ui.tabel(tk, height=_tinggi_tabel(len(tk)), column_config={
            "Jenis": st.column_config.TextColumn("Jenis", width="medium"), "Yang dicek": st.column_config.TextColumn("Yang dicek", width="large"),
            "Periode": st.column_config.TextColumn("Periode", width="medium"), "Keterangan": st.column_config.TextColumn("Keterangan", width="large")})
    with st.expander("Semua hasil uji (termasuk lintas dua tahun)"):
        ui.tabel(pd.DataFrame({"Perbandingan": wt.Perbandingan, "Variabel": wt.Variabel, "Median selisih (poin)": wt["median"],
                               "Naik": wt.naik, "Turun": wt.turun, "p Holm": wt.p_holm.map(pv),
                               "Hasil": wt.signifikan.map({True: "Signifikan", False: "Tidak signifikan"})}))
    if len(lj):
        with st.expander("Daftar semua lonjakan"):
            ui.tabel(lj.reset_index(drop=True), dec={"Awal": 2, "Akhir": 2, "Selisih": 2})

    # ============================================================ 3. Cluster dan daerah prioritas
    style.bagian(3, "Cluster dan daerah prioritas", "Seberapa stabil posisi tiap daerah, dan siapa yang perlu didahulukan?")
    ar = pola.arah.value_counts()
    style.insight_card("Stabilitas posisi",
                       f"{ar.get('Stabil', 0)} daerah menetap di cluster yang sama, {ar.get('Naik', 0)} naik, {ar.get('Turun', 0)} turun, dan {ar.get('Naik-turun', 0)} berpindah lalu kembali ({T0} → {T1}). "
                       "Karena cluster bersifat relatif, naik atau turun bisa hanya karena daerah lain bergerak lebih cepat. "
                       "Pola cluster tiap daerah ada di halaman Data.", "")
    cs = st.columns(2)
    with cs[0]:
        st.caption(f"Selalu Rendah ({len(selalu_r)})")
        style.chips(selalu_r, "w") if selalu_r else st.caption("Tidak ada")
    with cs[1]:
        st.caption(f"Selalu Tinggi ({len(selalu_t)})")
        style.chips(selalu_t) if selalu_t else st.caption("Tidak ada")
    bl = cur[cur.borderline].sort_values("selisih_jarak")
    if len(bl):
        style.insight_card(f"Dekat batas cluster ({T1})",
                           f"{len(bl)} wilayah jaraknya ke cluster tetangga hampir sama dengan ke cluster sendiri (selisih jarak di bawah {fmt(d.BORDER)}), jadi labelnya mudah bergeser.", "b")
        style.chips([f"{x.wilayah} ({x.cluster}, dekat {x.cluster_terdekat})" for x in bl.itertuples()], "w")

    kk = a.kota_kab_table()
    k1 = kk[kk.tahun == T1]
    tk_ = k1[k1.Variabel == "Skor total"].iloc[0]
    n_kota, n_kab = int((cur.jenis == "Kota").sum()), int((cur.jenis == "Kabupaten").sum())
    rend = cur[cur.cluster == "Rendah"]
    style.insight_card("Kota dibanding kabupaten",
                       f"Pada {T1}, skor total rata-rata kota {fmt(tk_.Kota)} dan kabupaten {fmt(tk_.Kabupaten)} (selisih {tanda(tk_.Selisih)} poin, "
                       f"{'signifikan' if tk_.signifikan else 'tidak signifikan setelah koreksi Holm'}). "
                       f"Di cluster Rendah ada {int((rend.jenis == 'Kota').sum())} dari {n_kota} kota dan {int((rend.jenis == 'Kabupaten').sum())} dari {n_kab} kabupaten.", "b")
    with st.expander("Tabel kota vs kabupaten"):
        ui.tabel(pd.DataFrame({"Variabel": k1.Variabel, "Kota": k1.Kota, "Kabupaten": k1.Kabupaten, "Selisih (kota − kab)": k1.Selisih,
                               "p Holm": k1.p_holm.map(pv), "Hasil": k1.signifikan.map({True: "Signifikan", False: "Tidak signifikan"})}))

    # ============================================================ 4. Rekomendasi (maksimal 4 poin)
    style.bagian(4, "Rekomendasi", "Untuk Diskominfo Jatim dan dinas kominfo kabupaten/kota. Disusun dari hasil di atas.")
    kel = {g: pri[pri.kelompok == g] for g in a.GRUP_URUT}
    kritis, baru, tidak = kel[a.GRUP_URUT[0]], kel[a.GRUP_URUT[2]], kel[a.GRUP_URUT[3]]
    sebar = pri.pilar_terlemah.value_counts()
    poin = []
    if len(sr):
        poin.append(("Konfirmasi data lebih dulu.",
                     f"Tanyakan ke penyelenggara indeks apakah indikator atau metodenya berubah: {len(sr)} perubahan pilar bergeser serempak "
                     f"({a._daftar([f'{r.Variabel} {r.Perbandingan}' for _, r in sr.iterrows()], 2)})."))
    if len(kritis):
        poin.append(("Dahulukan daerah yang Rendah sepanjang periode.",
                     f"{a._daftar(kritis.wilayah, 4)} Rendah sejak {T0} (skor {T1} {fmt(kritis.total.min())}–{fmt(kritis.total.max())}); pendampingan bersama dinas kominfo kabupaten paling mendesak di sini."))
    if len(baru) or len(tidak):
        bag = ([f"{a._daftar(baru.wilayah, 3)} baru turun ke Rendah di {T1}"] if len(baru) else []) + ([f"{a._daftar(tidak.wilayah, 3)} naik-turun antar tahun"] if len(tidak) else [])
        poin.append(("Periksa daerah yang baru turun atau tidak stabil.",
                     " dan ".join(bag) + ". Cek apakah turunnya nyata"
                     + (f", dan pantau {len(bl)} daerah yang dekat batas cluster." if len(bl) else ".")))
    if len(pri):
        poin.append(("Fokus per pilar, bukan satu paket.",
                     f"Dari {len(pri)} daerah Rendah, pilar terlemahnya: " + ", ".join(f"{k} {v}" for k, v in sebar.items()) + ". "
                     + ("Titik lemah tersebar, jadi tidak ada satu pilar yang cocok untuk semua daerah." if sebar.max() - sebar.min() <= 1
                        else f"Titik lemah terbanyak adalah {sebar.index[0]}.")))
    if poin:
        style.poin(poin)
    if len(pri):
        with st.expander(f"Usulan rinci per daerah (cluster Rendah {T1})"):
            st.caption("Pilar terlemah di sini = terlemah relatif (z-score terhadap 38 daerah), bukan yang nilainya paling kecil secara mutlak.")
            t = pd.DataFrame({
                "Wilayah": pri.wilayah, "Kelompok": pri.kelompok, f"Skor {T1}": pri.total, "Peringkat": pri.peringkat,
                "Pilar terlemah": pri.pilar_terlemah, "Nilai pilar": pri.nilai_pilar, "Rata-rata cluster Sedang": pri.target_sedang,
                "Perlu naik (poin)": pri.kurang, "Dekat batas": pri.borderline.map({True: "Ya", False: ""})}).reset_index(drop=True)
            ui.tabel(t, height=_tinggi_tabel(len(t)), column_config={
                "Wilayah": st.column_config.TextColumn("Wilayah", width="large"),
                "Kelompok": st.column_config.TextColumn("Kelompok", width="large"),
                "Pilar terlemah": st.column_config.TextColumn("Pilar terlemah relatif", width="large",
                                                              help="Terlemah relatif (z-score terhadap 38 daerah)"),
                "Rata-rata cluster Sedang": st.column_config.Column("Rata-rata cluster Sedang", width="medium"),
                "Perlu naik (poin)": st.column_config.Column("Perlu naik (poin)", width="medium")})
