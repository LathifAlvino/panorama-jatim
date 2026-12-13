"""Insight dinamis.

Butir insight tidak ditulis dari satu kerangka tetap: tiap butir hanya muncul bila datanya memenuhi syarat, dan kalimatnya
berubah menurut kondisi (naik/turun, lebar/sempit kesenjangan, wilayah yang disorot). Semuanya dihitung dari data pada
filter yang sedang dipilih: indikator, tahun, kelompok, tipe wilayah, dan wilayah sorotan dari kartu Tren.

Kalimatnya netral. Tidak ada penilaian "baik" atau "buruk", karena tinggi-rendahnya nilai bisa berarti hal berbeda
tergantung indikator (jumlah fasilitas vs persentase keluhan).
"""
import html as _h
import math

import pandas as pd

from core.format import angka, nilai_rata, nilai_satuan

MAKS_BUTIR = 6


def _b(x):
    return f"<b>{_h.escape(str(x))}</b>"


def _persen_satuan(sat):
    return sat in ("persen", "%")


def _perubahan(v0, v1, sat):
    """(arah, teks besar perubahan). Indikator persentase memakai poin persentase, lainnya memakai persen relatif."""
    if v0 is None or v1 is None or pd.isna(v0) or pd.isna(v1):
        return None
    d = v1 - v0
    arah = "naik" if d > 0 else "turun" if d < 0 else "tetap"
    if arah == "tetap":
        return arah, "0"
    if _persen_satuan(sat):
        return arah, f"{angka(abs(d), 2)} poin persentase"
    if not v0:
        return None
    return arah, f"{angka(abs(d / v0 * 100), 1)}%"


def _kata(arah):
    return "tidak berubah" if arah == "tetap" else arah


def _seri_wilayah(sub, wilayah):
    s = sub[sub["kabupaten_kota"] == wilayah].dropna(subset=["nilai"]).groupby("tahun")["nilai"].mean()
    return s.sort_index()


def buat_insight(ind, sat, thn, sub, ada, rata_tahun, per_k, urut, wil=None):
    """Kembalikan daftar butir insight (HTML kecil) untuk filter yang aktif."""
    poin = []
    n = len(ada)
    if n == 0:
        return poin
    rata = ada["nilai"].mean()
    hi = ada.loc[ada["nilai"].idxmax()]
    lo = ada.loc[ada["nilai"].idxmin()]
    sebelum = rata_tahun[rata_tahun.index < thn]
    t0 = int(sebelum.index[-1]) if len(sebelum) else None

    # ---- 1. wilayah sorotan (dipilih di kartu Tren)
    if wil and wil != "(tanpa wilayah)":
        baris = ada[ada["kabupaten_kota"] == wil]
        if baris.empty:
            poin.append(f"{_b(wil)} tidak punya data pada indikator dan tahun {thn} ini.")
        else:
            r = baris.iloc[0]
            peringkat = int(ada["nilai"].rank(ascending=False, method="min")[baris.index[0]])
            kalimat = (f"{_b(wil)} bernilai {_b(nilai_satuan(r['nilai'], sat))}, peringkat {_b(peringkat)} dari {n} wilayah")
            if rata:
                selisih = (r["nilai"] - rata) / abs(rata) * 100
                if abs(selisih) < 3:
                    kalimat += ", hampir sama dengan rata-rata"
                else:
                    kalimat += f", {_b(angka(abs(selisih), 1) + '%')} {'di atas' if selisih > 0 else 'di bawah'} rata-rata"
            kalimat += f", masuk klaster {_b(r['label'])}." if r["label"] != "Belum diklaster" else "."
            poin.append(kalimat)
            s = _seri_wilayah(sub, wil)
            sebelum_w = s[s.index < thn]
            if len(sebelum_w) and thn in s.index:
                tw = int(sebelum_w.index[-1])
                ch = _perubahan(sebelum_w.iloc[-1], s.loc[thn], sat)
                ch_rata = _perubahan(rata_tahun.get(tw), rata_tahun.get(thn), sat) if tw in rata_tahun.index else None
                if ch:
                    teks = f"Dibanding {tw}, {_b(wil)} {_kata(ch[0])}" + ("" if ch[0] == "tetap" else f" {_b(ch[1])}")
                    if ch_rata and ch[0] != "tetap" and ch_rata[0] != "tetap":
                        if ch[0] != ch_rata[0]:
                            teks += f", berlawanan arah dengan rata-rata wilayah yang {ch_rata[0]}"
                        else:
                            teks += f", searah dengan rata-rata wilayah yang juga {ch_rata[0]}"
                    poin.append(teks + ".")

    # ---- 2. kesenjangan antarwilayah
    kalimat = (f"Tertinggi di {_b(hi['kabupaten_kota'])} ({_b(nilai_satuan(hi['nilai'], sat))}), terendah di "
               f"{_b(lo['kabupaten_kota'])} ({_b(nilai_satuan(lo['nilai'], sat))}); rata-rata {_b(nilai_rata(rata, sat))}.")
    if n >= 3 and rata and ada["nilai"].std() == ada["nilai"].std():
        cv = ada["nilai"].std() / abs(rata)
        if cv < 0.08:
            kalimat += " Nilai antarwilayah relatif merata."
        elif cv < 0.3:
            kalimat += " Ada selisih antarwilayah, tetapi masih dalam kisaran sedang."
        else:
            kalimat += " Kesenjangan antarwilayah lebar."
        if lo["nilai"] > 0 and hi["nilai"] / lo["nilai"] >= 2:
            kalimat += f" Nilai tertinggi sekitar {_b(angka(hi['nilai'] / lo['nilai'], 1) + ' kali')} nilai terendah."
    poin.append(kalimat)

    # ---- 3. perubahan rata-rata: tahun sebelumnya dan jangka panjang (sampai tahun terpilih)
    sampai = rata_tahun[rata_tahun.index <= thn]
    bag = []
    if t0 is not None:
        ch = _perubahan(rata_tahun.loc[t0], rata, sat)
        if ch:
            bag.append((ch, f"dibanding {t0}"))
    if len(sampai) >= 3:
        awal = int(sampai.index[0])
        if t0 is None or awal != t0:
            ch = _perubahan(sampai.iloc[0], rata, sat)
            if ch:
                bag.append((ch, f"sejak {awal}"))
    if bag:
        potongan = [f"{_kata(c[0])}{'' if c[0] == 'tetap' else ' ' + _b(c[1])} {ket}" for c, ket in bag]
        teks = "Rata-rata " + ", dan ".join(potongan) + "."
        if len(bag) == 2 and bag[0][0][0] != bag[1][0][0] and "tetap" not in (bag[0][0][0], bag[1][0][0]):
            teks += " Arahnya berbeda antara jangka pendek dan jangka panjang."
        poin.append(teks)

    # ---- 4. wilayah yang paling bergerak dibanding tahun sebelumnya
    if t0 is not None:
        lalu = sub[sub["tahun"] == t0].groupby("kabupaten_kota")["nilai"].mean()
        m = ada.set_index("kabupaten_kota")["nilai"].to_frame("kini").join(lalu.rename("lalu")).dropna()
        m = m[m["lalu"] != 0] if not _persen_satuan(sat) else m
        if len(m) >= 3:
            m["d"] = (m["kini"] - m["lalu"]) if _persen_satuan(sat) else (m["kini"] - m["lalu"]) / m["lalu"].abs() * 100
            naik, turun = m["d"].idxmax(), m["d"].idxmin()
            satuan_d = " poin" if _persen_satuan(sat) else "%"
            bagian = []
            if m.loc[naik, "d"] > 0:
                bagian.append(f"kenaikan terbesar di {_b(naik)} ({_b('+' + angka(m.loc[naik, 'd'], 1) + satuan_d)})")
            if m.loc[turun, "d"] < 0:
                bagian.append(f"penurunan terbesar di {_b(turun)} ({_b('−' + angka(abs(m.loc[turun, 'd']), 1) + satuan_d)})")
            if bagian:
                poin.append(f"Dibanding {t0}, " + " dan ".join(bagian) + ".")
            else:
                poin.append(f"Dibanding {t0}, tidak ada wilayah yang berubah naik maupun turun.")

    # ---- 5. kabupaten vs kota
    if "tipe" in ada.columns and set(ada["tipe"]) >= {"Kabupaten", "Kota"}:
        mk = ada[ada["tipe"] == "Kota"]["nilai"].mean()
        mb = ada[ada["tipe"] == "Kabupaten"]["nilai"].mean()
        if mb and mk == mk and mb == mb:
            rasio = mk / mb
            if rasio >= 1.25:
                poin.append(f"Rata-rata kota ({_b(nilai_rata(mk, sat))}) lebih tinggi dari kabupaten ({_b(nilai_rata(mb, sat))}), "
                            f"sekitar {_b(angka(rasio, 1) + ' kali')}.")
            elif rasio <= 0.8:
                poin.append(f"Rata-rata kabupaten ({_b(nilai_rata(mb, sat))}) lebih tinggi dari kota ({_b(nilai_rata(mk, sat))}).")
            else:
                poin.append(f"Rata-rata kota ({_b(nilai_rata(mk, sat))}) dan kabupaten ({_b(nilai_rata(mb, sat))}) tidak berbeda jauh.")

    # ---- 6. klaster
    pk = per_k.reindex(urut).dropna()
    if len(pk) >= 2:
        besar = ada["label"].value_counts()
        besar = besar[besar.index != "Belum diklaster"]
        teks = (f"Menurut klaster, rata-rata tertinggi pada klaster {_b(pk.idxmax())} ({nilai_rata(pk.max(), sat)}) "
                f"dan terendah pada {_b(pk.idxmin())} ({nilai_rata(pk.min(), sat)})")
        if len(besar):
            teks += f"; klaster terbesar adalah {_b(besar.index[0])} dengan {int(besar.iloc[0])} wilayah ({angka(besar.iloc[0] / n * 100, 0)}%)"
        poin.append(teks + ".")

    # ---- 7. nilai yang mencolok (jauh dari rata-rata)
    sd = ada["nilai"].std()
    if n >= 8 and sd and sd == sd:
        z = (ada["nilai"] - rata) / sd
        atas = ada[z > 2]["kabupaten_kota"].tolist()
        bawah = ada[z < -2]["kabupaten_kota"].tolist()
        if atas:
            poin.append(f"Nilai {', '.join(_b(x) for x in atas[:3])} mencolok jauh di atas wilayah lain.")
        if bawah:
            poin.append(f"Nilai {', '.join(_b(x) for x in bawah[:3])} mencolok jauh di bawah wilayah lain.")

    return poin[:MAKS_BUTIR]
