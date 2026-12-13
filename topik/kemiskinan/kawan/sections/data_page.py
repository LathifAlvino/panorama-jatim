"""Halaman Data: data yang dipakai dashboard, dengan pilihan tahun, unduh CSV dan XLSX (header ramah), dan kamus variabel."""
import io
import pandas as pd
import streamlit as st
from topik.kemiskinan.kawan.core import data as d
from topik.kemiskinan.kawan.core.format import idn, tabel_idn

SEMUA_TAHUN = d.YEARS_X

# nama kolom data -> header ramah (satuan PDRB: ribu Rp, sesuai katalog data)
HEADER = {"wilayah": "Wilayah", "jenis": "Jenis", "tahun": "Tahun", "pm": "% penduduk miskin", "ls": "Lama sekolah (tahun)",
          "pe": "Pertumbuhan ekonomi (%)", "pdrb": "PDRB per kapita (ribu Rp)", "tpt": "TPT (%)", "gk_rp": "Garis kemiskinan (Rp)",
          "ahh": "Angka harapan hidup (tahun)", "fitted": "Prediksi model (%)", "resid": "Selisih aktual − prediksi (poin)"}
DESIMAL = {"% penduduk miskin": 2, "Lama sekolah (tahun)": 2, "Pertumbuhan ekonomi (%)": 2, "PDRB per kapita (ribu Rp)": 0, "TPT (%)": 2,
           "Garis kemiskinan (Rp)": 0, "Angka harapan hidup (tahun)": 2, "Prediksi model (%)": 2, "Selisih aktual − prediksi (poin)": 2}

# kamus variabel: definisi satu baris (umum) dan perlakuan di model. Sumber dan satuan diambil dari tabel database bila terisi.
KAMUS = [
    ("Persentase penduduk miskin", "% penduduk miskin", "Persentase penduduk dengan pengeluaran di bawah garis kemiskinan.", "Variabel yang dijelaskan (y)."),
    ("Rata-rata lama sekolah", "Lama sekolah", "Rata-rata jumlah tahun yang dijalani penduduk dalam pendidikan formal.", "Dipakai apa adanya (tahun)."),
    ("Pertumbuhan ekonomi", "Pertumbuhan ekonomi", "Laju pertumbuhan PDRB dari tahun ke tahun.", "Dipakai apa adanya (%); boleh negatif (mis. 2020)."),
    ("PDRB per kapita", "PDRB per kapita", "Nilai tambah ekonomi per penduduk.", "Diubah ke logaritma natural (ln) sebelum masuk model."),
    ("Tingkat pengangguran terbuka (TPT)", "TPT", "Persentase angkatan kerja yang menganggur.", "Dipakai apa adanya (%)."),
    ("Garis kemiskinan", "Garis kemiskinan", "Batas pengeluaran per kapita untuk dihitung miskin.", "Dibagi Rp100 ribu; koefisien berlaku per Rp100 ribu."),
    ("Angka harapan hidup", "Angka harapan hidup", "Perkiraan rata-rata tahun hidup sejak lahir.", "Dipakai apa adanya (tahun)."),
]


def render():
    _faktor()


def _pilih(kode):
    c = st.columns([3.4, 2, 2.4])
    tahun = c[0].pills("Tahun", SEMUA_TAHUN, selection_mode="multi", default=SEMUA_TAHUN, key=f"dt_{kode}_th")
    jenis = c[1].radio("Tipe wilayah", ["Semua", "Kabupaten", "Kota"], horizontal=True, key=f"dt_{kode}_j")
    wil = c[2].selectbox("Wilayah tertentu", ["Semua wilayah"] + d.nama_wilayah(), key=f"dt_{kode}_w")
    return list(tahun) or SEMUA_TAHUN, d.pilih_nama(jenis, wil)


def _xlsx(df):
    buf = io.BytesIO()
    with pd.ExcelWriter(buf, engine="openpyxl") as w:
        df.to_excel(w, index=False, sheet_name="Data")
        ws = w.sheets["Data"]
        for i, kol in enumerate(df.columns, start=1):
            ws.column_dimensions[ws.cell(row=1, column=i).column_letter].width = max(12, len(kol) + 3)
    return buf.getvalue()


LEBAR_TETAP = {"Wilayah": 190, "Jenis": 100, "Tahun": 80}


def _lebar(kol):
    """Lebar kolom (px) menurut panjang header, supaya header dan isi tidak terpotong."""
    return LEBAR_TETAP.get(kol) or max(96, int(len(kol) * 8.4) + 40)


def _kamus():
    from core.db import query
    try:
        meta = query("SELECT indikator, MAX(satuan) AS satuan, MAX(catatan) AS catatan FROM kmd_faktor_long GROUP BY indikator").set_index("indikator")
    except Exception:
        meta = pd.DataFrame(columns=["satuan", "catatan"])
    rows = []
    for ind, nama, definisi, model in KAMUS:
        sat = str(meta.satuan.get(ind, "")) if ind in meta.index else ""
        cat = meta.catatan.get(ind) if ind in meta.index else None
        sumber = str(cat) if cat and str(cat).strip() not in ("", "None", "nan") else "[ISI: sumber resmi (mis. BPS) dan tabel/publikasinya]"
        rows.append({"Variabel": nama, "Sumber": sumber, "Tahun": f"{d.YEARS_X[0]}–{d.YEARS_X[-1]}", "Satuan": sat or "[ISI: satuan]",
                     "Definisi": definisi, "Perlakuan di model": model})
    return pd.DataFrame(rows)


def _faktor():
    tahun, names = _pilih("f")
    f = d.panel_full()
    kolom = list(HEADER)
    df = f[kolom].rename(columns=HEADER)
    df = df[df["Wilayah"].isin(names) & df["Tahun"].isin(tahun)]
    urut = st.columns([2.4, 1.6, 3.4], vertical_alignment="bottom")
    k_urut = urut[0].selectbox("Urutkan menurut", list(df.columns), index=0, key="dt_f_urut")
    naik = urut[1].radio("Arah", ["Naik", "Turun"], horizontal=True, key="dt_f_arah") == "Naik"
    df = df.sort_values([k_urut, "Tahun", "Wilayah"] if k_urut not in ("Tahun", "Wilayah") else [k_urut, "Wilayah", "Tahun"], ascending=naik).reset_index(drop=True)
    # tampilan: angka berformat Indonesia (teks); unduhan: angka asli, header ramah
    tampil = tabel_idn(df, DESIMAL)
    tampil["Tahun"] = tampil["Tahun"].astype(str)
    st.dataframe(tampil, hide_index=True, height=480, column_config={k: st.column_config.TextColumn(k, width=_lebar(k)) for k in tampil.columns})
    unduh = df.round({k: v for k, v in DESIMAL.items()})
    a, b, c = st.columns([1, 1, 4])
    with a:
        st.download_button("Unduh CSV", unduh.to_csv(index=False).encode("utf-8-sig"), "kemiskinan_faktor_berkaitan.csv", "text/csv", key="dl_faktor_csv", type="primary", disabled=df.empty)
    with b:
        st.download_button("Unduh XLSX", _xlsx(unduh), "kemiskinan_faktor_berkaitan.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                           key="dl_faktor_xlsx", type="primary", disabled=df.empty)
    c.caption(f"{idn(len(df), 0)} baris, tahun {', '.join(map(str, sorted(df['Tahun'].unique()))) or '-'}. Unduhan mengikuti filter di atas.")
    with st.expander("Sumber data dan kamus variabel"):
        st.dataframe(_kamus(), hide_index=True)
        st.caption("Definisi bersifat umum. Bagian bertanda [ISI: …] belum tercatat di database atau kode dan perlu dilengkapi oleh tim data.")
