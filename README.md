# Panorama

Potret Pembangunan Jawa Timur dari Kependudukan hingga Kesehatan.
Aplikasi dashboard gabungan (Python Streamlit + MySQL). Halaman awal berisi kartu topik; tiap kartu membuka dashboard topiknya.

## Struktur folder

```
panorama/
├── app.py                 titik masuk aplikasi (daftar halaman)
├── core/                  milik satu orang (penjaga kerangka): konfigurasi kartu, tema, koneksi DB
├── beranda/home.py        halaman awal (kartu dibuat otomatis dari core/config.py)
├── etl/                   menu ETL khusus admin (page.py tampilan, proses.py transform, muat.py simpan ke MySQL, target.py tabel tujuan)
├── topik/
│   ├── kesehatan_fasilitas/   kesehatan_lansia/   kependudukan/    ekonomi/   infrastruktur/   (sudah ada dashboard)
│   └── kemiskinan/ (Faktor Kemiskinan)   proyeksi_kemiskinan/   kesenjangan_digital/
└── database/
    ├── schema/            file .sql per topik
    ├── data/              data CSV pendukung
    └── muat_data.py       memuat data topik kesehatan fasilitas ke MySQL
```

## Menjalankan (Windows, PowerShell)

1. Nyalakan MySQL (XAMPP). Database yang dipakai: `jatim_kesehatan`.
2. Di folder proyek:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Salin `.env.example` menjadi `.env`, isi `DB_PASSWORD` kalau MySQL-mu memakai password, dan isi `ADMIN_USER` / `ADMIN_PASSWORD` untuk login admin.
4. Siapkan database (sekali saja). Impor `panorama-jatim.sql` (phpMyAdmin tab Impor, atau MySQL Workbench). File ini sudah memuat `CREATE DATABASE jatim_kesehatan`, jadi tidak perlu membuat database dulu (kalau memakai phpMyAdmin, jangan pilih database apa pun sebelum mengimpor). Lalu:
   ```
   python database/muat_data.py
   ```
   Skrip ini membuat tabel yang dibutuhkan dan memuat data. Kalau `data_kesehatan_long` sudah kamu isi lewat MySQL Workbench, bagian itu dilewati.
5. Jalankan:
   ```
   streamlit run app.py
   ```
   Aplikasi terbuka di http://localhost:8501

## Peta sebaran

Setiap dashboard topik punya kartu **Peta sebaran** (`core/peta.py`, dipasang di `core/engine.py`): warna menurut nilai indikator atau menurut klaster, plus daftar 5 tertinggi dan terendah. Mengikuti filter wilayah, indikator, tahun, dan kelompok yang dipilih. Batas wilayah ada di `assets/geo_jatim_kabkota.geojson` (diturunkan dari GADM, disederhanakan, nama sudah baku). Peta digambar sebagai poligon biasa, bukan subplot geo Plotly, supaya tidak perlu internet. Catatan: berkas sumber tidak memuat Kota Blitar (ditampilkan sebagai titik) dan salah melabeli Kabupaten Blitar (sudah dikoreksi). Batas GADM tidak mutakhir; ganti berkasnya bila ada sumber resmi, asalkan properti `nama` memakai "Kabupaten X"/"Kota X".

## Login admin dan menu ETL

Kartu "Unggah Data (ETL)" terkunci untuk umum. Admin masuk lewat tombol **Masuk** di bar atas (kredensial dari `.env`: `ADMIN_USER`, `ADMIN_PASSWORD` atau `ADMIN_PASSWORD_HASH`; hash dibuat dengan `python -m core.auth "kata-sandi"`). Halaman `/etl` juga dijaga di sisi server (`core/auth.wajib_admin`), jadi mengetik alamatnya tanpa login tetap ditolak. Login tersimpan di sesi browser: muat ulang halaman = keluar. Setelah 5 kali salah, login dikunci 60 detik. Jika `.env` tidak memuat kata sandi admin, login admin ditolak (tertutup).

Alur ETL (berlaku untuk semua topik; pilih topik tujuan lalu unggah CSV/Excel):
1. **Extract**: tampil nama file, jumlah baris dan kolom, periode data, kolom dikelompokkan per tipe (Tanggal, Teks, Bilangan bulat, Desimal), pratinjau 10 baris. Kolom wilayah/tahun/indikator/nilai dideteksi otomatis dan bisa diubah; file berbentuk panjang maupun lebar didukung.
2. **Transform**: 11 langkah (format baku, pembersihan teks, tipe data, missing values, validasi tahun, standarisasi wilayah dan indikator, jenis kelamin, validasi nilai, duplikasi, pemisahan provinsi/kab-kota), tiap langkah menampilkan jumlah terdampak; ada perbandingan sebelum/sesudah dan unduhan baris yang dikeluarkan.
3. **Load**: baris baru ditambahkan, nilai yang berbeda bisa diperbarui; seluruhnya dalam satu transaksi. Riwayat tercatat di tabel `etl_riwayat`. Tabel topik Kemiskinan (`kmd_faktor_long`, `kmd_proyeksi_long`) dan Kesenjangan Digital (`kmd_digital_long`) dibuat otomatis saat data pertama dimuat.

Menambah topik tujuan ETL baru: tambah satu entri di `etl/target.py`.

## Aturan kerja tim

1. **Setiap orang hanya mengubah foldernya sendiri** di `topik/<nama_topik>/`.
2. **`core/`, `beranda/`, `app.py` dipegang satu orang.** Butuh perubahan di sana (mis. menambah kartu)? Minta ke pemegangnya atau ajukan Pull Request.
3. **Kontrak topik:** file `topik/<nama_topik>/page.py` wajib punya fungsi `render()`. Aplikasi memanggil fungsi itu.
4. **Baca database lewat `core.db.query(sql)`**, jangan membuat koneksi sendiri. Password tidak boleh ditulis di kode.
5. **Tabel baru diberi awalan topik** supaya tidak bentrok: `kesfas_` (kesehatan fasilitas), `kesla_` (kesehatan lansia), `pei_` (ekonomi, infrastruktur), `kmd_` (kemiskinan & digital). Simpan skemanya sebagai file `.sql` di `database/schema/`.
6. **Gaya visual:** pakai `core.theme` (`pasang_tema`, `judul_halaman`, `seksi`) supaya tampilan seragam. Tanpa sidebar.
7. **Git:** satu branch per orang (`topik-kesehatan-fasilitas`, dst.), gabung ke `main` lewat Pull Request. Jangan commit `.env`.

## Mengubah isi halaman awal

Semua kartu didefinisikan di `core/config.py` (daftar `KARTU` dan kartu `ETL`); halaman awal menyusunnya 4 per baris. Menambah, menghapus, atau mengganti nama kartu cukup dengan mengubah daftar itu, ditambah satu baris di `app.py` untuk halamannya.

**Mengganti ilustrasi kartu:** taruh gambar baru (SVG, PNG, JPG, atau WEBP; sebaiknya latar transparan) di folder `assets/`, lalu ubah nilai `"gambar"` pada kartu terkait di `core/config.py`. Warna kartu diatur lewat `"bg"` (latar) dan `"fg"` (warna tulisan).


## Tema dan warna

Warna dan gaya ada di `core/theme.py` (bagian VARIABEL di atas file). Halaman awal memakai latar periwinkle (`tema_beranda`), halaman dashboard memakai tema terang hijau-teal bertema kesehatan (`tema_dashboard`). Palet dashboard ada di bagian VARIABEL (`BG_DASH`, `KARTU`, `AKSEN`, dst.); warna widget bawaan Streamlit diatur di `.streamlit/config.toml`, dan warna grafik di `TEKS`/`GRID` pada file `page.py`. Font (Poppins dan Inter) dimuat dari Google Fonts, jadi butuh koneksi internet saat aplikasi dibuka.

## Isi dashboard yang diminta dosen untuk tiap topik

Filter, drill down 3–4 tingkat langsung di dashboard, what-if analysis (bandingkan data faktual dan skenario), trend analysis, klaster wilayah (tinggi/sedang/rendah), dan insight di bagian bawah.

## Status

- Halaman awal: bar atas (logo, menu, tombol Masuk berupa tampilan contoh), hero berlatar ilustrasi, kartu angka, kartu topik bergaya bento, fitur, alur data, dan footer. Kerangka topik: ada.
- Kesehatan – Fasilitas (tema terang): filter, kartu ringkasan, tren, klaster, peringkat, insight, drill down 4 tingkat (`drilldown.py`), what-if analysis (`whatif.py`), daftar wilayah dengan ekspor CSV.
- ETL dan login admin: sudah jalan (lihat bagian di atas). Kemiskinan dan Kesenjangan Digital masih "segera hadir".

## Halaman awal (landing)

`beranda/home.py` menyusun halaman awal dari atas ke bawah. Hampir semua isinya diatur di `core/config.py`: menu (`NAV`), tombol hero (`HERO_TOMBOL`), kartu angka (dihitung otomatis dari data oleh `core/statistik.py`), fitur (`FITUR`), alur data (`ALUR`), dan footer (`FOOTER`; baris kontak yang dikosongkan tidak tampil). Logo dan ilustrasi hero ada di `assets/logo_panorama.svg` dan `assets/hero_panorama.svg`; ganti file itu (atau nilai `LOGO`/`HERO`) untuk mengubah tampilan. Tombol Masuk membuka dialog login admin (`core/auth.py`).

## Halaman di dalam kartu (topik)

Semua halaman topik memakai kerangka yang sama di `core/topik_ui.py`: latar gradasi lembut yang warna aksennya mengikuti warna kartu, bar nav kapsul kaca di kanan atas (tautan loncat ke bagian halaman), dan sampul berwarna kartu dengan tiga angka. Panel dashboard berwarna putih agak tembus supaya grafik tetap terbaca.

- Topik yang belum jadi otomatis tampil sebagai halaman "segera hadir" (rencana, progres, fitur, panduan tim) lewat `core/placeholder.py`. Isi `progres` (0 sampai 4) pada kartu di `core/config.py` untuk mengubah bar progresnya.
- Untuk membuat dashboard topik sendiri: panggil `tema_topik(k)`, `nav_topik(MENU)`, `sampul_topik(k, angka)`, lalu taruh `jangkar("id")` di tiap bagian yang mau dituju menu. Contohnya ada di `topik/kesehatan_fasilitas/page.py`.


## Database semua topik

`python database/muat_data.py` sekarang memuat data Fasilitas, Lansia, Ekonomi, dan Infrastruktur sekaligus ke database yang sama. Daftar tabel dan catatan datanya ada di `database/README.md`. Pengaturan `.env` tidak berubah.


## Dashboard topik (mesin umum)

Dashboard Kesehatan – Fasilitas dan Ekonomi memakai satu mesin: `core/engine.py`. Satu topik cukup mendefinisikan `Spek` (cara memuat data, label dan warna klaster, indikator klaster, catatan metode) di `topik/<nama>/page.py`; filter, ringkasan, tren, klaster, peringkat, insight, drill down (`core/drill.py`), what-if (`core/whatif_umum.py`), dan tabel data otomatis sama di semua topik.

- **Drill down** mengikuti contoh dosen: Jawa Timur → klaster → wilayah → indikator (tren, rincian jenis kelamin, dan rincian khusus topik). Klik batang grafik, atau pakai pilihan dan tombol "Telusuri" di bawah grafik.
- Isi tiap topik mengikuti dashboard tim masing-masing (Ekonomi: `dashboard-jatim`), dengan data dari database bersama (lihat `database/README.md`).
- **Infrastruktur tidak memakai mesin umum.** Halamannya (`topik/infrastruktur/`) dipindahkan dari `dashboard-jatim` Topik 3: ringkasan (KPI, peringkat, kondisi jalan), peta sebaran dengan animasi tahun, tren & bandingkan, tren & proyeksi (dua skenario dan pita galat), drill down 4 tingkat (Jawa Timur → kab/kota → kondisi → ruas jalan), what-if perbaikan jalan, insight, tabel wilayah, dan metodologi. `hitung.py` berisi rumus (tanpa Streamlit), `data.py` membaca `jalan_panjang`, `jalan_kondisi_provinsi`, dan `jalan_forecast`, `page.py` berisi tampilan.
- Dashboard Infrastruktur tidak memuat klaster (sama seperti dashboard asli), sehingga tabel `jalan_klaster` tidak dibaca halaman ini lagi. Tahun forecast dibaca dari tabel `jalan_forecast` (2026–2028).
- Setelah memperbarui kode, jalankan lagi `python database/muat_data.py`: tabel `jalan_forecast` dibuat ulang dari CSV supaya memuat tahun 2028.


## Perubahan revisi terbaru

- **Faktor Kemiskinan, Proyeksi Kemiskinan, dan Kependudukan hanya membaca database.** Impor `panorama-jatim.sql` ke database `jatim_kesehatan` sebelum menjalankan aplikasi.
- Topik **Pemakaian Internet** dihapus. Ditambah **Proyeksi Kemiskinan** (`topik/proyeksi_kemiskinan`); kartu **Kemiskinan** menjadi **Faktor Kemiskinan** (id `faktor-kemiskinan`, bagian "Faktor penentu"). Masing-masing punya kode dan data sendiri di folder `kawan/`. Ilustrasi: `assets/faktor_kemiskinan.svg`, `assets/proyeksi_kemiskinan.svg`. Datanya dibaca dari database: `kmd_faktor_long` dan `kmd_proyeksi_long` (dipisah, begitu juga target ETL-nya).
- Panel Fitur di beranda bertambah **Unggah data (ETL)** (tata letak 3 kolom).
- Kesenjangan Digital: peta cluster selebar halaman, ukuran tetap, tanpa zoom/geser (poligon biasa, tanpa unduhan peta dunia); "Catatan membaca hasil" menjadi panel lipat; halaman Insight ditulis ulang satu halaman, semua angka dan kalimat dihitung dari data.


## Kesehatan – Lansia (versi baru)

Topik ini diganti dengan dashboard terbaru tim Lansia: tab **Ringkasan | Drill Down | What If | Insight | Data** (peta nilai dan klaster, tren, proyeksi, klaster K-Means dengan kartu perhitungan, drill down 4 tingkat, what-if, insight dinamis). Isi, angka, dan metodenya sama dengan dashboard tim; yang disesuaikan hanya tampilannya (tema, font, kartu, dan kerangka halaman Panorama).

- Kode: `topik/kesehatan_lansia/` (`page.py` kerangka, `gaya.py` gaya, `data.py` pemuat data, `calc.py` perhitungan, `klaster.py` K-Means, `tab_*.py` tiap tab, `geo/jatim.json` batas wilayah). Halaman ini tidak lagi memakai `core/engine.py`.
- Data dibaca dari database bersama: `lansia_data_long`, `lansia_wilayah`, `lansia_penduduk`, `lansia_kemiskinan`. `data.py` menyusun ulang tabel dan view dashboard tim dari tabel itu, sehingga angkanya identik; data baru dari menu ETL (`lansia_data_long`) ikut tampil. Klaster dihitung otomatis dari data terbaru (tabel `lansia_klaster` tidak dipakai lagi oleh halaman ini).
- Setelah memperbarui kode, jalankan lagi `python database/muat_data.py`: tabel `lansia_wilayah` dibuat, `lansia_penduduk` dibuat ulang (kolom jumlah penduduk kini 3 desimal), dan penduduk serta kemiskinan memuat 2021–2025 (sebelumnya 2023–2025).
- Kunci widget memakai awalan `ls_`.

### Pembaruan: dashboard Lansia versi terbaru tim
Isi kartu ini disamakan dengan dashboard Lansia terbaru dari tim (kerangka, tema, dan cara membaca database tetap milik Panorama). Yang berubah:
- **Ditambah:** perkiraan jumlah orang pada kartu angka Ringkasan (sasaran lansia Dinkes × persen BPS), kartu *Temuan* di bawah peta, kartu *Posisi kabupaten/kota dibanding Jawa Timur* (menurut jenis kelamin), kartu pembanding *Cakupan skrining lansia (SPM)* menurut klaster, tooltip peta dengan penanda 5 tertinggi/5 terendah, selisih keluhan perempuan–laki-laki lintas tahun di Insight, serta indikator "Lansia sakit tak berobat (% dari seluruh lansia)" menggantikan "per 100 lansia".
- **Diubah:** istilah "kerentanan layanan" menjadi "prioritas layanan"; sumber ditulis sebagai publikasi *Profil Penduduk Lanjut Usia Jawa Timur* (BPS), bukan "Susenas"; pilihan indikator hanya muncul di halaman Drill Down dan Insight; peta Ringkasan langsung memakai klaster.
- **Dihapus dari tampilan:** data penduduk dan kemiskinan (versi tim tidak memakainya). Tabel `lansia_penduduk` dan `lansia_kemiskinan` tetap ada di database, hanya tidak dibaca lagi.
- **Data baru:** `database/data/lansia/lansia_jumlah.csv` dan `spm_skrining_lansia.csv` dimuat ke tabel `lansia_jumlah` dan `lansia_spm`. **Jalankan lagi `python database/muat_data.py`** setelah memperbarui kode; bila belum, dashboard tetap jalan tetapi perkiraan jumlah orang dan kartu SPM tidak tampil.
