"""
Tujuan data ETL: ke tabel MySQL mana tiap topik dimuat, kuncinya apa, dan aturan khususnya.
Menambah topik tujuan baru cukup menambah satu entri di TARGET.
"""
from dataclasses import dataclass, field


@dataclass(frozen=True)
class Target:
    id: str                       # sama dengan id kartu/halaman topik
    judul: str
    tabel: str
    kunci: tuple                  # kolom yang menentukan "satu baris yang sama"
    kolom: tuple                  # kolom yang ditulis ke tabel
    kelompok: str | None = None   # nama kolom kelompok (mis. jenis_kelamin), None kalau tabel tidak punya
    bentuk: str = "panjang"       # "panjang" = satu baris per indikator; "jalan" = lebar khusus tabel jalan_panjang
    ketat: bool = False           # True: indikator di luar katalog ditolak (dashboard hanya menampilkan indikator dikenal)
    id_otomatis: bool = False     # tabel memakai kolom id tanpa auto-increment
    panjang_catatan: int | None = None
    ddl: str = ""                 # CREATE TABLE IF NOT EXISTS untuk tabel yang dibuat ETL
    katalog: dict = field(default_factory=dict)   # nama resmi indikator -> satuan bawaan (untuk target ketat)
    alias: dict = field(default_factory=dict)     # penulisan lain (nama kolom di file) -> nama resmi indikator
    ket: str = ""
    boleh_negatif: tuple = ()     # indikator yang sah bernilai negatif (mis. pertumbuhan ekonomi saat 2020)


_EKO_ALIAS = {
    "PDRB per kapita": "ribu Rp",
    "Persentase penduduk miskin": "%",
    "Tingkat pengangguran terbuka (TPT)": "%",
    "Tingkat partisipasi angkatan kerja (TPAK)": "%",
}
_EKO_NAMA_KOLOM = {"pdrb_per_kapita": "PDRB per kapita", "persen_kemiskinan": "Persentase penduduk miskin",
                   "tpt_persen": "Tingkat pengangguran terbuka (TPT)", "tpak_persen": "Tingkat partisipasi angkatan kerja (TPAK)",
                   "tpt": "Tingkat pengangguran terbuka (TPT)", "tpak": "Tingkat partisipasi angkatan kerja (TPAK)",
                   "kemiskinan": "Persentase penduduk miskin"}
_PDD = {"Jumlah penduduk": "ribu jiwa"}
_DDL_PDD = """CREATE TABLE IF NOT EXISTS pdd_penduduk (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(14,3) NULL,
  satuan VARCHAR(20) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
)"""
_JALAN = {"Jumlah jalan": "km", "Jalan negara": "km", "Jalan provinsi": "km", "Jalan kabupaten/kota": "km"}
JALAN_KOLOM = {"Jumlah jalan": "jumlah_jalan", "Jalan negara": "jalan_negara", "Jalan provinsi": "jalan_provinsi",
               "Jalan kabupaten/kota": "jalan_kabupaten_kota"}

_DDL_KMD = """CREATE TABLE IF NOT EXISTS {t} (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(14,4) NULL,
  satuan VARCHAR(20) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
)"""
# nama indikator resmi -> satuan, dan nama kolom di file -> nama resmi
_FAKTOR = {"Persentase penduduk miskin": "%", "Tingkat pengangguran terbuka (TPT)": "%", "PDRB per kapita": "ribu Rp", "Pertumbuhan ekonomi": "%", "Rata-rata lama sekolah": "tahun", "Angka harapan hidup": "tahun", "Garis kemiskinan": "Rp"}
_FAKTOR_KOLOM = {"persentase_miskin": "Persentase penduduk miskin", "tpt": "Tingkat pengangguran terbuka (TPT)", "pdrb_per_kapita": "PDRB per kapita", "pertumbuhan_ekonomi": "Pertumbuhan ekonomi", "lama_sekolah": "Rata-rata lama sekolah", "angka_harapan_hidup": "Angka harapan hidup", "garis_kemiskinan": "Garis kemiskinan"}
_PROYEKSI = {"Persentase penduduk miskin": "%", "Jumlah penduduk miskin": "ribu jiwa"}
_PROYEKSI_KOLOM = {"persentase_miskin": "Persentase penduduk miskin", "jumlah_miskin_ribu": "Jumlah penduduk miskin"}

TARGET = {t.id: t for t in [
    Target("kesehatan-fasilitas", "Kesehatan – Fasilitas", "data_kesehatan_long", ("kabupaten_kota", "tahun", "indikator"),
           ("id", "kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "sumber", "catatan"),
           id_otomatis=True, panjang_catatan=10,
           ket="Fasilitas dan tenaga kesehatan, kondisi penduduk. Indikator baru boleh ditambahkan."),
    Target("kesehatan-lansia", "Kesehatan – Lansia", "lansia_data_long", ("kabupaten_kota", "tahun", "jenis_kelamin", "indikator"),
           ("kabupaten_kota", "tahun", "jenis_kelamin", "indikator", "nilai", "satuan"), kelompok="jenis_kelamin",
           ket="Keluhan, berobat jalan, alasan dan tempat berobat lansia, per jenis kelamin."),
    Target("kependudukan", "Kependudukan", "pdd_penduduk", ("kabupaten_kota", "tahun", "indikator"),
           ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "catatan"), ketat=True, panjang_catatan=100,
           ddl=_DDL_PDD, katalog=_PDD, ket="Jumlah penduduk (ribu jiwa) per kabupaten/kota; forecast dihitung ulang otomatis di dashboard."),
    Target("ekonomi", "Ekonomi", "eko_data_long", ("kabupaten_kota", "tahun", "indikator"),
           ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "catatan"), ketat=True, panjang_catatan=100,
           katalog=_EKO_ALIAS, alias=_EKO_NAMA_KOLOM, ket="PDRB per kapita, kemiskinan, TPT, dan TPAK."),
    Target("infrastruktur", "Infrastruktur", "jalan_panjang", ("kabupaten_kota", "tahun"),
           ("kabupaten_kota", "tahun", "jalan_negara", "jalan_provinsi", "jalan_kabupaten_kota", "jumlah_jalan", "catatan"),
           bentuk="jalan", ketat=True, panjang_catatan=200, katalog=_JALAN,
           ket="Panjang jalan negara, provinsi, dan kabupaten/kota (km)."),
    Target("faktor-kemiskinan", "Faktor Kemiskinan", "kmd_faktor_long", ("kabupaten_kota", "tahun", "indikator"),
           ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "catatan"), panjang_catatan=100, ketat=True,
           ddl=_DDL_KMD.format(t="kmd_faktor_long"), katalog=_FAKTOR, alias=_FAKTOR_KOLOM, boleh_negatif=("Pertumbuhan ekonomi",),
           ket="Persentase miskin dan enam faktornya (lama sekolah, pertumbuhan ekonomi, PDRB per kapita, TPT, garis kemiskinan, harapan hidup)."),
    Target("proyeksi-kemiskinan", "Proyeksi Kemiskinan", "kmd_proyeksi_long", ("kabupaten_kota", "tahun", "indikator"),
           ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "catatan"), panjang_catatan=100, ketat=True,
           ddl=_DDL_KMD.format(t="kmd_proyeksi_long"), katalog=_PROYEKSI, alias=_PROYEKSI_KOLOM,
           ket="Persentase dan jumlah penduduk miskin per tahun (dasar proyeksi 2026–2028)."),
    Target("kesenjangan-digital", "Kesenjangan Digital", "kmd_digital_long", ("kabupaten_kota", "tahun", "indikator"),
           ("kabupaten_kota", "tahun", "indikator", "nilai", "satuan", "catatan"), panjang_catatan=100,
           ddl=_DDL_KMD.format(t="kmd_digital_long"), ket="Topik baru: tabel dibuat otomatis saat data pertama dimuat."),
]}
