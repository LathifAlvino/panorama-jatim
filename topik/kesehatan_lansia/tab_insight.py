"""Tab Insight: sorotan wilayah fokus, insight provinsi untuk indikator terpilih, wilayah prioritas, rekomendasi. Semua teks dihitung dari data aktif."""
import numpy as np
import pandas as pd
import streamlit as st

from topik.kesehatan_lansia import data as D
from topik.kesehatan_lansia import gaya as ui
from topik.kesehatan_lansia.calc import ALASAN, ARAH, IND, IND3, MULTI_YEARS, arah_kata, forecast_series, has, sumber_html, tone, warn_text
from topik.kesehatan_lansia.gaya import num
from topik.kesehatan_lansia.tab_ringkasan import _fc_pts


def sg(v, d=2):
    return ("+" if v > 0 else "−" if v < 0 else "") + num(abs(v), d)


def fokus_cards(c):
    y, ik, lbl = c.y, c.ik, IND[c.ik]; j = D.jatim(c, y); p = D.jatim(c, y - 1); r = D.row_of(c, c.fokus, y)
    yk = c.kab[c.kab.tahun == y]; same = yk[yk[ik].notna()]; F = []
    if r is None:
        return F
    nm = D.nm(r); rp = D.row_of(c, r.kode, y - 1); v = r[ik]; pj = j[ik]
    if has(v):
        d = v - pj; rk = 1 + int((same[ik] > v).sum())
        F.append(("Posisi", tone(d, ik), "⌖", f"{lbl} di {nm} {num(v)}% pada {y}, {'lebih tinggi' if d >= 0 else 'lebih rendah'} {num(abs(d))} poin dari Jawa Timur ({num(pj)}%). Peringkat {rk} dari {len(same)} kab/kota (1 = tertinggi)."))
    else:
        F.append(("Posisi", "info", "⌖", f"Data {lbl.lower()} untuk {nm} tidak tersedia pada {y} (mis. tidak ada sampel lansia yang tidak berobat)."))
    if rp is not None and has(rp[ik]) and has(v):
        dr = v - rp[ik]; dj = (j[ik] - p[ik]) if p is not None and has(p[ik]) else None
        F.append(("Perubahan", tone(dr, ik), "↗", f"Dibanding {y - 1}, angkanya {arah_kata(dr)} {num(abs(dr))} poin ({num(rp[ik])}% menjadi {num(v)}%)"
                  + (f", sedangkan Jawa Timur {arah_kata(dj)} {num(abs(dj))} poin" if dj is not None else "") + "." + (" Angka kab/kota 2021–2022 sangat bergejolak, baca dengan hati-hati." if y <= 2022 else "")))
    if has(r.tak100):
        d = r.tak100 - j.tak100; rt = 1 + int((yk.tak100 > r.tak100).sum())
        F.append(("Sakit tak berobat", "warn" if d > 0 else "good", "!", f"{num(r.tak100, 1)}% dari seluruh lansia di {nm} sakit tetapi tidak berobat jalan, {'di atas' if d >= 0 else 'di bawah'} Jawa Timur ({num(j.tak100, 1)}%). Peringkat {rt} dari {len(yk)}."))
    kl = c.KLV.get(r.kode)
    if kl:
        pf = D.prof(c, kl)
        F.append(("Klaster", "warn" if kl == "Tinggi" else "good" if kl == "Rendah" else "info", "◐", f"{nm} termasuk kelompok prioritas layanan {kl.lower()} (klaster {c.KT}) bersama {pf['n'] - 1} wilayah lain. Rata-rata kelompok ini: berobat jalan {num(pf['berobat_jalan'], 1)}%, rumah sakit {num(pf['ke_rs'], 1)}%, praktik dokter/bidan {num(pf['ke_dokter_bidan'], 1)}%."))
    if ik in IND3:
        try:
            lv, pv = D.nilai_long(D.long_df(y, "laki_laki"), r.kode, ik), D.nilai_long(D.long_df(y, "perempuan"), r.kode, ik)
            if has(lv) and has(pv):
                g = pv - lv
                F.append(("Jenis kelamin", "info", "⚥", f"{lbl}: perempuan {num(pv)}% dan laki-laki {num(lv)}% (perempuan {'lebih tinggi' if g >= 0 else 'lebih rendah'} {num(abs(g))} poin)."))
        except Exception:
            pass
    pts = _fc_pts(c, r.nama, ik, False); fc = forecast_series(pts, "linear", [c.LAST + 1]) if y == c.LAST else None
    if fc and has(v):
        F.append(("Proyeksi", tone(fc[0]["y"] - v, ik), "↗", f"Jika tren {pts[0][0]}–{c.LAST} berlanjut, {lbl.lower()} di {nm} sekitar {num(fc[0]['y'])}% pada {c.LAST + 1}. Ekstrapolasi tren dari {len(pts)} tahun, bukan prediksi pasti."))
    return F


def prov_cards(c):
    y, ik, lbl = c.y, c.ik, IND[c.ik]; j = D.jatim(c, y); p = D.jatim(c, y - 1); yk = c.kab[c.kab.tahun == y]; same = yk[yk[ik].notna()]
    sex, alasan = D.temuan(); al = alasan[alasan.tahun == y]; al = al.iloc[0] if len(al) else None
    S = lambda i, sx: (lambda d: float(d.persen.iloc[0]) if len(d) else None)(sex[(sex.indikator == i) & (sex.jenis_kelamin == sx) & (sex.tahun == y)])
    gap = (S("keluhan", "perempuan") or np.nan) - (S("keluhan", "laki_laki") or np.nan)
    I = []
    dd = (j[ik] - p[ik]) if p is not None and has(p[ik]) else None
    I.append(("Jawa Timur", tone(dd, ik) if dd is not None and ARAH.get(ik) else "info", "♥", f"{lbl} di Jawa Timur {num(j[ik])}% pada {y}" + (f" ({arah_kata(dd)} {num(abs(dd))} poin dari {y - 1})" if dd is not None else "") + "." +
              (f" Sekitar {round(j.keluhan / 10)} dari 10 lansia mengalami keluhan kesehatan." if ik == "keluhan" else "")))
    if len(same):
        srt = same.sort_values(ik, ascending=False); hi_r, lo_r = srt.iloc[0], srt.iloc[-1]; above = int((same[ik] > j[ik]).sum())
        I.append(("Rentang wilayah", "info", "⌖", f"Tertinggi di {D.nm(hi_r)} ({num(hi_r[ik])}%), terendah di {D.nm(lo_r)} ({num(lo_r[ik])}%): selisih {num(hi_r[ik] - lo_r[ik])} poin. {above} dari {len(same)} kab/kota berada di atas angka Jawa Timur."))
    dK, dB = same[same.tipe == "Kota"][ik].mean(), same[same.tipe == "Kabupaten"][ik].mean()
    if has(dK) and has(dB):
        I.append(("Kota vs kabupaten", "info", "▦", f"Rata-rata antarwilayah: kota {num(dK)}% dan kabupaten {num(dB)}% (kota {'lebih tinggi' if dK >= dB else 'lebih rendah'} {num(abs(dK - dB))} poin). Faktor penyebab seperti jumlah rumah sakit dan puskesmas, jarak, dan transportasi belum ada di dashboard dan perlu ditelaah dengan data Dinas Kesehatan."))
    if y > c.years[0]:
        prev = c.kab[c.kab.tahun == y - 1].set_index("kode")[ik]
        ch = [(r, r[ik] - prev[r.kode]) for _, r in same.iterrows() if r.kode in prev.index and has(prev[r.kode])]
        ch.sort(key=lambda t: -t[1])
        if ch:
            I.append((f"Perubahan vs {y - 1}", "info", "↗", f"{sum(1 for _, d in ch if d > 0)} kab/kota naik dan {sum(1 for _, d in ch if d < 0)} turun. Kenaikan terbesar di {D.nm(ch[0][0])} ({sg(ch[0][1])} poin), penurunan terbesar di {D.nm(ch[-1][0])} ({sg(ch[-1][1])} poin)." + (" Angka 2021–2022 sangat bergejolak." if y <= 2022 else "")))
    I.append(("Perlu perhatian", "warn", "!", f"{num(j.tidak_berobat)}% lansia yang berkeluhan tidak berobat jalan. Dihitung dari seluruh lansia, {num(j.tak100, 1)}% lansia sakit tetapi tidak berobat jalan."))
    if al is not None:
        urut = sorted([(k, al[k]) for k in ALASAN if k != "lainnya" and has(al[k])], key=lambda t: -t[1])
        if len(urut) > 1:
            I.append(("Penyebab utama", "info", "?", f"Alasan terbesar tidak berobat adalah {ALASAN[urut[0][0]].lower()} ({num(urut[0][1])}%), disusul {ALASAN[urut[1][0]].lower()} ({num(urut[1][1])}%). Alasan \"tidak ada biaya\" hanya {num(al.tidak_ada_biaya)}%, jadi hambatannya lebih ke kebiasaan dan persepsi daripada biaya."))
    gk = []
    for yy in c.years:
        a, b = [(lambda d: float(d.persen.iloc[0]) if len(d) else None)(sex[(sex.indikator == "keluhan") & (sex.jenis_kelamin == sx) & (sex.tahun == yy)]) for sx in ("perempuan", "laki_laki")]
        if a is not None and b is not None:
            gk.append((yy, a - b))
    if gk:
        I.append(("Selisih jenis kelamin lintas tahun", "info", "⚥", "Selisih keluhan perempuan dikurangi laki-laki (poin, Jawa Timur): " + "; ".join(f"{yy} {sg(g)}" for yy, g in gk) +
                  ". Selisih dihitung langsung dari angka BPS Jawa Timur tiap tahun, dan besarnya berubah-ubah antar tahun karena angka survei bergeser."))
    if has(gap):
        I.append(("Jenis kelamin", "info", "⚥", f"Keluhan perempuan {'lebih tinggi' if gap >= 0 else 'lebih rendah'} {num(abs(gap))} poin daripada laki-laki ({num(S('keluhan', 'perempuan'))}% dan {num(S('keluhan', 'laki_laki'))}%)."))
    if has(j.ke_klinik):
        I.append(("Tempat berobat", "info", "▦", f"Dari lansia yang berobat jalan, {num(j.ke_dokter_bidan)}% ke praktik dokter/bidan, {num(j.ke_puskesmas)}% ke puskesmas/pustu, {num(j.ke_rs)}% ke rumah sakit (pemerintah {num(j.ke_rs_pemerintah, 1)}%, swasta {num(j.ke_rs_swasta, 1)}%), dan {num(j.ke_klinik)}% ke klinik." +
                  (" Pada 2021–2023 jawaban ganda, jadi jumlahnya bisa melebihi 100%." if y in MULTI_YEARS else "")))
    return I, dK, dB, gap


def rekomendasi(c, dK, dB, gap):
    y, ik = c.y, c.ik; j = D.jatim(c, y); r = D.row_of(c, c.fokus, y); yk = c.kab[c.kab.tahun == y]
    prio = yk[(yk.keluhan > j.keluhan) & (yk.tak100 > j.tak100)].sort_values("tak100", ascending=False)
    top = prio if len(prio) else yk.sort_values("tak100", ascending=False).head(5)
    names3 = ", ".join(top.head(3).nama)
    fr = []
    if r is not None:
        n = D.nm(r)
        if c.KLV.get(r.kode) == "Tinggi":
            fr.append(f"{n} berada di kelompok prioritas layanan tinggi: prioritaskan penguatan puskesmas dan penjangkauan lansia berkeluhan.")
        if has(r.tidak_berobat) and r.tidak_berobat > j.tidak_berobat:
            fr.append(f"Lansia berkeluhan yang tidak berobat di {n} ({num(r.tidak_berobat)}%) melampaui Jawa Timur ({num(j.tidak_berobat)}%): adakan kunjungan rumah dan posyandu lansia.")
        if has(r.mengobati_sendiri) and has(j.mengobati_sendiri) and r.mengobati_sendiri > j.mengobati_sendiri:
            fr.append(f"Pengobatan mandiri lebih sering ({num(r.mengobati_sendiri)}% vs {num(j.mengobati_sendiri)}%): perkuat edukasi swamedikasi yang aman.")
        if has(r.ke_puskesmas) and r.ke_puskesmas < j.ke_puskesmas:
            fr.append(f"Pemanfaatan puskesmas/pustu ({num(r.ke_puskesmas)}%) di bawah Jawa Timur ({num(j.ke_puskesmas)}%): tinjau jam layanan, jarak, dan transportasi lansia.")
        if not fr:
            fr.append(f"{n} relatif baik pada indikator di atas; pertahankan dan jadikan contoh praktik baik bagi wilayah sekelompoknya.")
    kab_note = f", karena berobat jalan di kabupaten ({num(dB)}%) tertinggal dari kota ({num(dK)}%)" if ik == "berobat_jalan" and has(dK) and has(dB) and dK > dB else ""
    rec = ([(f"Untuk {D.nm(r)} (wilayah fokus)", fr)] if r is not None else []) + [
        ("Dinas Kesehatan dan Puskesmas", [f"Prioritaskan penjangkauan lansia yang sakit tetapi tidak berobat di {names3}, mis. posyandu lansia, puskesmas keliling, dan kunjungan rumah.",
                                           f"Perkuat akses di kabupaten{kab_note}: puskesmas pembantu, transportasi, dan layanan jemput bagi lansia yang sulit datang.",
                                           "Sediakan skrining sederhana dan edukasi swamedikasi yang aman, karena alasan utama tidak berobat adalah mengobati sendiri dan merasa tidak perlu, bukan biaya.",
                                           f"Rancang layanan yang peka gender, karena keluhan perempuan lebih tinggi (selisih {num(gap)} poin)." if has(gap) and gap > 0.5 else ""]),
        ("Diskominfo Jawa Timur", ["Jalankan kampanye edukasi kesehatan lansia di kanal digital dan media lokal (bahasa sederhana, melibatkan keluarga dan kader), diarahkan ke wilayah prioritas, bersama Dinas Kesehatan.",
                                   "Pakai dashboard ini sebagai alat pantau tahunan: setiap data BPS baru dimasukkan lewat master dashboard, lalu insight dan wilayah prioritas diperbarui otomatis.",
                                   "Gabungkan dashboard lintas topik dalam satu portal data Jawa Timur agar perencana dapat melihat banyak sektor dari satu pintu."]),
        ("Bappeda, Dinas Sosial, dan BPS", ["Tetapkan prioritas kab/kota memakai rata-rata beberapa tahun, bukan satu tahun, karena angka per kab/kota 2021-2022 sangat berfluktuasi.",
                                            "Lengkapi data pendukung: jumlah lansia absolut per wilayah, jenis keluhan, jarak ke fasilitas kesehatan, dan kepesertaan JKN, agar analisis kebutuhan layanan lebih tajam."])]
    return prio, top, rec


def render(c):
    y, ik = c.y, c.ik; r = D.row_of(c, c.fokus, y)
    with ui.kartu("sorotan"):
        ui.card_title(f"Sorotan: {D.nm(r)}" if r is not None else "Sorotan wilayah", f"{y} · {IND[ik]}. Berubah otomatis mengikuti tahun, indikator, dan wilayah fokus di bagian atas.")
        ui.cards(fokus_cards(c))
    I, dK, dB, gap = prov_cards(c)
    prio, top, rec = rekomendasi(c, dK, dB, gap)
    with ui.kartu("insight"):
        ui.card_title(f"Insight utama: {IND[ik]}", f"Seluruh Jawa Timur, {y}. Dihitung dari data untuk tahun dan indikator yang dipilih di filter atas.")
        ui.cards(I)
        ui.notes(warn_text(ik, [y]))
        st.markdown("#### Wilayah prioritas")
        st.caption(f"{len(prio)} wilayah memiliki keluhan DAN lansia tak berobat di atas angka Jawa Timur ({y}); 8 teratas ditampilkan." if len(prio)
                   else f"Tidak ada wilayah yang melampaui angka Jawa Timur pada kedua ukuran; ditampilkan 5 wilayah dengan lansia tak berobat terbanyak ({y}).")
        t = top.head(8)[["nama", "tipe", "keluhan", "tidak_berobat", "tak100"]].copy(); t.insert(2, "Prioritas layanan", top.head(8).kode.map(c.KLV).fillna("-").to_numpy())
        t.columns = ["Wilayah", "Tipe", "Prioritas layanan", "Keluhan (%)", "Tidak berobat (%)", "Sakit tak berobat (% seluruh lansia)"]
        st.dataframe(t.round(2), hide_index=True, width="stretch")
        ui.src(sumber_html(["keluhan", "tidak_berobat"], [y], f"Kolom prioritas layanan: klaster K-Means {c.KT}."))
    with ui.kartu("rekomendasi"):
        ui.card_title("Rekomendasi untuk instansi", "Usulan berbasis data, belum dikaji bersama pemangku kebijakan. Nama wilayah dan angka mengikuti tahun, indikator, dan wilayah fokus.")
        st.markdown("".join(f'<div class="rec"><h4>{who}</h4><ul>{"".join(f"<li>{t}</li>" for t in lst if t)}</ul></div>' for who, lst in rec), unsafe_allow_html=True)
    st.markdown('<div class="note warn"><b>Cara membaca dashboard ini.</b> Angka berasal dari survei sampel (sebagaimana dimuat di Profil Penduduk Lanjut Usia), jadi selisih kecil belum tentu berarti. Angka per kab/kota 2021–2022 jauh lebih bergejolak daripada 2023–2025, '
                'sehingga untuk perbandingan wilayah 2023–2025 lebih andal; tingkat Jawa Timur stabil sepanjang 2021–2025. Hasil klaster, proyeksi, dan what-if bersifat eksploratif.</div>', unsafe_allow_html=True)
