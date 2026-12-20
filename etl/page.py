"""
Menu ETL (khusus admin): Extract -> Transform -> Load, berlaku untuk semua topik.

1 Extract   : pilih topik tujuan, unggah file; langsung tampil detail (nama file, baris, kolom, periode),
              kolom dikelompokkan per tipe data, dan pratinjau 10 baris pertama.
2 Transform : langkah pembersihan ditampilkan satu per satu beserta jumlah baris terdampak, plus perbandingan sebelum/sesudah.
3 Load      : konfirmasi simpan ke MySQL, hasil, dan riwayat ETL.
"""
import html as _h

import pandas as pd
import streamlit as st

from core import auth
from core.config import ETL
from core.db import get_engine
from core.nav import halaman
from core.topik_ui import nav_topik, sampul_topik, tema_topik
from core.ui import html
from etl import muat as M
from etl import proses as P
from etl.target import TARGET

_K = dict(ETL, subtopik=["Extract", "Transform", "Load"])
_E = _h.escape

_CSS = """
<style>
.etl-tahap { display: flex; gap: 14px; align-items: center; margin: 26px 0 12px; }
.etl-no { width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center; font: 700 17px 'Poppins', sans-serif;
  color: #fff; background: #F08A4B; flex: none; }
.etl-no.selesai { background: #0F9D8A; }
.etl-jt { font: 600 21px 'Poppins', sans-serif; color: #12312E; line-height: 1.2; }
.etl-js { font-size: 13px; color: #5B7C77; margin-top: 2px; }
.etl-info { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.etl-i { background: rgba(255,255,255,.86); border: 1px solid #D3E8E2; border-radius: 18px; padding: 14px 18px; }
.etl-i .l { font-size: 12px; color: #5B7C77; } .etl-i .n { font: 600 20px 'Poppins', sans-serif; color: #12312E; margin-top: 2px; word-break: break-all; }
.etl-sub { font: 600 15px 'Poppins', sans-serif; color: #12312E; margin: 22px 0 8px; }
.etl-grup { margin-bottom: 10px; } .etl-grup .t { font-size: 12px; font-weight: 600; color: #5B7C77; margin-bottom: 5px; }
.etl-chip { display: inline-block; margin: 0 6px 6px 0; padding: 5px 12px; border-radius: 10px; font-size: 12.5px; background: #fff;
  border: 1px solid #D3E8E2; color: #12312E; }
.etl-langkah { display: grid; grid-template-columns: repeat(2, 1fr); gap: 10px; }
.etl-l { display: flex; gap: 12px; align-items: flex-start; background: rgba(255,255,255,.86); border: 1px solid #D3E8E2; border-radius: 16px; padding: 13px 16px; }
.etl-l .ik { width: 24px; height: 24px; border-radius: 50%; flex: none; display: grid; place-items: center; font-size: 13px; font-weight: 700; margin-top: 1px;
  background: #DDF1ED; color: #0F7B6C; }
.etl-l.peringatan .ik { background: #FDE8D6; color: #C2410C; } .etl-l.info .ik { background: #E4EAF7; color: #3E5C9C; }
.etl-l .j { font-weight: 600; font-size: 14px; color: #12312E; } .etl-l .k { font-size: 12.5px; color: #5B7C77; line-height: 1.5; margin-top: 2px; }
.etl-l .c { margin-left: auto; text-align: right; font: 600 15px 'Poppins', sans-serif; color: #12312E; white-space: nowrap; }
.etl-l .c small { display: block; font: 400 11px 'Inter', sans-serif; color: #5B7C77; }
.etl-ok { background: #E6F6EF; border: 1px solid #A9DCC6; border-radius: 18px; padding: 18px 22px; display: flex; gap: 14px; align-items: center; }
.etl-ok .ik { width: 38px; height: 38px; border-radius: 50%; background: #0F9D8A; color: #fff; display: grid; place-items: center; font-size: 19px; flex: none; }
.etl-ok .j { font: 600 17px 'Poppins', sans-serif; color: #0B3B33; } .etl-ok .k { font-size: 13.5px; color: #2E5F55; }
@media (max-width: 900px) { .etl-info, .etl-langkah { grid-template-columns: 1fr; } }
</style>
"""


def _tahap(no: int, judul: str, sub: str, selesai: bool = False):
    html(f'<div class="etl-tahap"><div class="etl-no{" selesai" if selesai else ""}">{"✓" if selesai else no}</div>'
         f'<div><div class="etl-jt">{judul}</div><div class="etl-js">{sub}</div></div></div>')


def _tabel(df: pd.DataFrame, maks: int = 10) -> str:
    kepala = "".join(f"<th>{_E(str(c))}</th>" for c in df.columns)
    baris = "".join("<tr>" + "".join(f"<td>{_E(str(v))}</td>" for v in r) + "</tr>" for r in df.head(maks).itertuples(index=False))
    return f'<div class="tbl-wrap pendek"><table class="tbl"><thead><tr>{kepala}</tr></thead><tbody>{baris}</tbody></table></div>'


def _angka(n) -> str:
    return f"{int(n):,}".replace(",", ".")


def _keluar_admin():
    if st.button("Keluar dari admin", icon=":material/logout:", key="etl_keluar"):
        auth.keluar()
        st.switch_page(halaman("beranda"))


# ---------------------------------------------------------------------------------------------- tahap 1
def _extract(S: dict, target):
    """Baca file dan tampilkan detailnya. Mengembalikan (df, peta, pilihan_ambigu, token) atau menghentikan halaman."""
    isi = S["isi"]
    lembar = None
    if S["nama"].lower().endswith((".xlsx", ".xlsm")):
        daftar = P.daftar_lembar(isi)
        if len(daftar) > 1:
            lembar = st.selectbox("Lembar Excel", daftar, key=f"etl_{S['token']}_lembar")
    try:
        df = P.baca_file(S["nama"], isi, lembar)
    except Exception as e:
        st.error(f"File tidak bisa dibaca: {e}")
        st.stop()
    if df.empty:
        st.error("File tidak berisi baris data.")
        st.stop()

    tebak = P.tebak_peta(df)
    t = S["token"] + str(lembar)
    opsi = ["(tidak ada)"] + list(df.columns)

    def pilih(label, nilai, kunci, wajib=False):
        i = opsi.index(nilai) if nilai in opsi else 0
        v = st.selectbox(label + (" *" if wajib else ""), opsi, index=i, key=f"etl_{t}_{kunci}")
        return None if v == "(tidak ada)" else v

    with st.expander("Pemetaan kolom (terdeteksi otomatis, ubah bila perlu)", expanded=bool(tebak.lengkap())):
        bentuk = st.radio("Bentuk file", ["Panjang: satu baris per indikator", "Lebar: satu kolom per indikator"], horizontal=True,
                          index=0 if tebak.bentuk == "panjang" else 1, key=f"etl_{t}_bentuk")
        c1, c2, c3 = st.columns(3)
        with c1:
            wil = pilih("Kolom wilayah", tebak.wilayah, "wil", True)
            tipe = pilih("Kolom tipe Kabupaten/Kota (opsional)", tebak.tipe, "tipe")
        with c2:
            thn = pilih("Kolom tahun", tebak.tahun, "thn", True)
            sat = pilih("Kolom satuan (opsional)", tebak.satuan, "sat")
        with c3:
            kel = pilih("Kolom jenis kelamin (opsional)", tebak.kelompok, "kel") if target.kelompok else None
            cat = pilih("Kolom catatan (opsional)", tebak.catatan, "cat") if target.panjang_catatan else None
        peta = P.Peta(bentuk="panjang" if bentuk.startswith("Panjang") else "lebar", wilayah=wil, tahun=thn, satuan=sat,
                      kelompok=kel, catatan=cat, tipe=tipe)
        if peta.bentuk == "panjang":
            a, b = st.columns(2)
            with a:
                peta.indikator = pilih("Kolom indikator", tebak.indikator, "ind", True)
            with b:
                peta.nilai = pilih("Kolom nilai", tebak.nilai, "nil", True)
        else:
            dasar = tebak.kolom_indikator or [c for c in df.columns if c not in (wil, thn, sat, kel, cat, tipe)]
            peta.kolom_indikator = st.multiselect("Kolom indikator (tiap kolom menjadi satu indikator)", list(df.columns),
                                                  default=dasar, key=f"etl_{t}_kolind")
    prof = P.profil(df, peta.tahun)

    html('<div class="etl-info">' + "".join(
        f'<div class="etl-i"><div class="l">{l}</div><div class="n">{_E(str(n))}</div></div>' for l, n in
        (("Nama file", S["nama"] + f" · {S['ukuran']}"), ("Jumlah baris", _angka(prof.baris)), ("Jumlah kolom", prof.kolom),
         ("Periode data", prof.periode))) + "</div>")

    html('<div class="etl-sub">Identifikasi kolom & tipe data</div>')
    grup = ""
    for jenis in P.JENIS:
        kol = prof.kolom_per_jenis.get(jenis, [])
        if kol:
            grup += (f'<div class="etl-grup"><div class="t">{jenis} ({len(kol)})</div>'
                     + "".join(f'<span class="etl-chip">{_E(c)}</span>' for c in kol) + "</div>")
    html(grup)
    html('<div class="etl-sub">Pratinjau 10 baris pertama</div>')
    html(_tabel(df))

    kurang = peta.lengkap()
    if kurang:
        st.warning("Belum bisa diproses. Lengkapi pemetaan kolom: " + ", ".join(kurang) + ".")
        st.stop()

    pilihan = {}
    amb = P.nama_ambigu(df, peta)
    if amb:
        html('<div class="etl-sub">Nama wilayah yang ambigu</div>')
        st.caption("Nama berikut tanpa awalan, bisa berarti Kabupaten atau Kota. Pilih artinya (berlaku untuk seluruh file).")
        cols = st.columns(min(4, len(amb)))
        for i, a in enumerate(amb):
            with cols[i % len(cols)]:
                pilihan[a] = st.radio(a.title(), ["Kabupaten", "Kota"], horizontal=True, key=f"etl_{t}_amb_{a}")
    return df, peta, pilihan, t


# ---------------------------------------------------------------------------------------------- tahap 2
def _tampil_transform(h: P.Hasil):
    ikon = {"ok": "✓", "info": "i", "peringatan": "!"}
    kartu = ""
    for l in h.langkah:
        kartu += (f'<div class="etl-l {l.status}"><div class="ik">{ikon[l.status]}</div><div><div class="j">{_E(l.judul)}</div>'
                  f'<div class="k">{_E(l.ket)}</div></div><div class="c">{_angka(l.jumlah)}<small>{l.satuan_jumlah}</small></div></div>')
    html('<div class="etl-sub">Langkah transformasi</div>')
    html(f'<div class="etl-langkah">{kartu}</div>')

    html('<div class="etl-sub">Sebelum dan sesudah</div>')
    baris = "".join(f'<tr><td>{k}</td><td class="angka">{_angka(h.sebelum[k])}</td><td class="angka">{_angka(h.sesudah[k])}</td></tr>'
                    for k in h.sebelum)
    html('<div class="tbl-wrap"><table class="tbl"><thead><tr><th>HAL</th><th class="angka">SEBELUM</th>'
         f'<th class="angka">SESUDAH</th></tr></thead><tbody>{baris}'
         f'<tr><td>Periode</td><td class="angka">–</td><td class="angka">{h.periode}</td></tr></tbody></table></div>')
    st.caption("Sebelum = data setelah disusun ke format baku; kolom sesudah = kolom yang ditulis ke tabel.")

    if len(h.ditolak):
        with st.expander(f"Baris yang dikeluarkan ({_angka(len(h.ditolak))})"):
            st.dataframe(h.ditolak.head(500), hide_index=True, width="stretch")
            st.download_button("Unduh daftar lengkap (CSV)", h.ditolak.to_csv(index=False).encode("utf-8"),
                               file_name="baris_dikeluarkan.csv", mime="text/csv")


# ---------------------------------------------------------------------------------------------- halaman
def render():
    auth.wajib_admin("Menu ETL khusus admin")          # penjaga di sisi server: baris pertama, sebelum apa pun dimuat
    tema_topik(_K)
    nav_topik([])
    html(_CSS)
    sampul_topik(_K, [("3", "Tahap"), (str(len(TARGET)), "Topik tujuan"), ("Admin", "Hak akses")])
    S = st.session_state.setdefault("etl", {"n": 0})

    # ---- tujuan + unggah
    with st.container(key="card-etl-tujuan"):
        a, b = st.columns([1.2, 1.6], gap="large")
        with a:
            tid = st.selectbox("Topik tujuan data", list(TARGET), format_func=lambda i: TARGET[i].judul, key="etl_topik")
            target = TARGET[tid]
            st.caption(f"{target.ket} Tabel: `{target.tabel}`")
        with b:
            berkas = st.file_uploader("Unggah file data (CSV atau Excel)", type=["csv", "xlsx", "xlsm"],
                                      key=f"etl_up_{S['n']}")
        _keluar_admin()

    if berkas is None:
        html('<div class="placeholder">Pilih topik tujuan lalu unggah file. Detail data, pembersihan, dan hasil muat akan '
             'tampil di sini secara bertahap.</div>')
    else:
        isi = berkas.getvalue()
        token = f"{tid}-{berkas.name}-{len(isi)}"
        if S.get("token") != token:
            n = S.get("n", 0)
            S.clear()
            S.update(n=n, token=token, nama=berkas.name, isi=isi,
                     ukuran=(f"{len(isi) / 1024 / 1024:.1f} MB" if len(isi) > 1024 * 1024 else
                            f"{len(isi) / 1024:.0f} KB" if len(isi) >= 1024 else f"{len(isi)} B"))
        _tahap(1, "Extract", "File dibaca dan strukturnya dikenali.", selesai="hasil" in S)
        df, peta, pilihan, t = _extract(S, target)
        satuan_bawaan = st.text_input("Satuan bawaan (dipakai bila file tidak punya kolom satuan dan indikatornya baru)",
                                      key=f"etl_{t}_satbaw", placeholder="mis. %, unit, orang")
        if st.button("Jalankan Transform", type="primary", icon=":material/auto_fix_high:", key=f"etl_{t}_jalan"):
            try:
                with get_engine().connect() as c:
                    ref = pd.read_sql(f"SELECT DISTINCT indikator, satuan FROM {target.tabel}", c) \
                        if "indikator" in target.kolom else pd.DataFrame(columns=["indikator", "satuan"])
            except Exception:
                ref = pd.DataFrame(columns=["indikator", "satuan"])   # tabel belum ada (topik baru)
            satuan_ref = dict(zip(ref["indikator"], ref["satuan"]))
            S["hasil"] = P.transform(df, peta, target, katalog=None if target.ketat else satuan_ref, satuan_ref=satuan_ref,
                                     satuan_bawaan=satuan_bawaan.strip(), pilihan_ambigu=pilihan)
            S.pop("load", None)
            S["target"] = tid
            st.rerun()

        # ---- tahap 2
        h = S.get("hasil")
        if h is not None and S.get("target") == tid:
            _tahap(2, "Transform", "Data divalidasi dan dibersihkan; hasilnya belum disimpan.", selesai="load" in S)
            _tampil_transform(h)
            eng = get_engine()
            if h.df.empty:
                st.error("Tidak ada baris yang lolos validasi, jadi tidak ada yang bisa dimuat. Periksa daftar baris yang dikeluarkan.")
            elif "load" not in S:
                try:
                    r = M.rencana(eng, target, h.df)
                except Exception as e:
                    st.error(f"Database belum bisa dihubungi: {getattr(e, 'orig', e)}")
                    st.stop()
                html(f'<div class="etl-sub">Rencana muat ke <code>{target.tabel}</code></div>')
                html('<div class="etl-info">' + "".join(
                    f'<div class="etl-i"><div class="l">{l}</div><div class="n">{_angka(n)}</div></div>' for l, n in
                    (("Baris baru", r.baru), ("Nilai berbeda", r.beda), ("Sudah sama (dilewati)", r.sama),
                     ("Total siap muat", len(h.df)))) + "</div>")
                mode = st.radio("Bila baris sudah ada di database dengan nilai berbeda",
                                ["Perbarui nilainya", "Biarkan yang lama"], horizontal=True, key=f"etl_{t}_mode")
                if r.baru == 0 and r.beda == 0:
                    st.info("Semua baris sudah ada di database dengan nilai yang sama, jadi tidak ada yang perlu dimuat.")
                elif st.button("Load ke MySQL", type="primary", icon=":material/database:", key=f"etl_{t}_load"):
                    try:
                        hasil = M.muat(eng, target, h.df, admin=auth.adalah_admin(), nama_admin=auth.nama_admin(),
                                       nama_file=S["nama"], baris_dibaca=h.baris_dibaca, periode=h.periode,
                                       mode=M.MODE_PERBARUI if mode.startswith("Perbarui") else M.MODE_LEWATI)
                    except PermissionError:
                        st.error("Sesi admin berakhir. Masuk kembali.")
                        st.stop()
                    except Exception as e:
                        st.error(f"Gagal memuat ke database; tidak ada data yang tersimpan. Rinciannya: {getattr(e, 'orig', e)}")
                        st.stop()
                    st.cache_data.clear()       # dashboard dan angka beranda membaca data terbaru
                    S["load"] = hasil
                    st.rerun()

            # ---- tahap 3
            if "load" in S:
                L = S["load"]
                _tahap(3, "Load", f"Data disimpan ke database MySQL (tabel {target.tabel}).", selesai=True)
                html(f'<div class="etl-ok"><div class="ik">✓</div><div><div class="j">Load berhasil</div><div class="k">'
                     f'{_angka(L["baru"])} baris baru disimpan ke MySQL, {_angka(L["diperbarui"])} diperbarui, '
                     f'{_angka(L["dilewati"])} dilewati karena sudah sama.</div></div></div>')
                st.write("")
                c1, c2, _ = st.columns([1, 1, 3], gap="small")
                if target.id in st.session_state.get("_halaman", {}):
                    c1.page_link(halaman(target.id), label="Buka Dashboard", icon=":material/dashboard:")
                if c2.button("Tambah Data", icon=":material/add:", key="etl_tambah"):
                    n = S.get("n", 0) + 1
                    S.clear()
                    S["n"] = n
                    st.rerun()

    # ---- riwayat
    html('<div class="etl-sub" style="margin-top:34px">Riwayat ETL</div>')
    try:
        rw = M.riwayat(get_engine())
    except Exception as e:
        st.warning(f"Riwayat belum bisa dibaca: {getattr(e, 'orig', e)}")
        return
    if rw.empty:
        html('<div class="catatan">Belum ada data yang dimuat lewat menu ini.</div>')
        return
    rw["waktu"] = pd.to_datetime(rw["waktu"]).dt.strftime("%d/%m/%Y, %H.%M.%S")
    kepala = ["WAKTU", "TOPIK", "FILE", "STATUS", "BARIS DIBACA", "BARU", "DIPERBARUI", "PERIODE DATA"]
    baris = "".join(
        f"<tr><td>{_E(r.waktu)}</td><td>{_E(r.topik)}</td><td>{_E(r.nama_file)}</td>"
        f'<td>{"✓ " if r.status == "Berhasil" else "✗ "}{_E(r.status)}</td><td class="angka">{_angka(r.baris_dibaca)}</td>'
        f'<td class="angka">{_angka(r.baris_baru)}</td><td class="angka">{_angka(r.baris_diperbarui)}</td>'
        f'<td>{_E(str(r.periode or "–"))}</td></tr>'
        for r in rw.itertuples(index=False))
    html('<div class="tbl-wrap pendek"><table class="tbl"><thead><tr>' + "".join(f"<th>{k}</th>" for k in kepala)
         + f"</tr></thead><tbody>{baris}</tbody></table></div>")
