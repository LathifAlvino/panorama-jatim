# Catatan revisi – Kesehatan Fasilitas (14 Des 2026)

Catatan ini untuk mengingatkan **kenapa** bagian ini diubah, supaya mudah dijelaskan ke dosen dan ke tim.

## Revisi yang diterima
1. Clustering data, cek sumber.
2. Peta, sesuaikan warna dengan grafik.
3. Cek hasil analisis.

Keputusan: **tidak menambah fitur** (makin banyak fitur, makin banyak yang harus dipertanggungjawabkan).
Data yang tidak pasti atau tidak dipakai dibuang. Data lengkap sebelum revisi tetap tersimpan di
`database-panorama.sql` dan `panorama_kesfas_baru.zip`, jadi semua ini bisa dikembalikan.

## Yang dibuang dan alasannya

| Dibuang | Alasan |
|---|---|
| Tenaga medis dan paramedis Puskesmas (1.721 baris) | Definisinya masih "sementara" di catatan data (dokter umum + spesialis tanpa dokter gigi; perawat + bidan). Sumber campuran (buku kab/kota dan Profil Jatim), ada 16 sel yang melonjak lebih dari 50% (validasi no. 57), rata-rata tenaga medis naik 24,2% pada 2025, 2017–2018 hanya 1 baris, dan paramedis 2023 hanya ada di 7 wilayah. |
| Persentase mengobati sendiri (418 baris) | Judul tabel berbeda antarpublikasi: "Tidak berobat jalan dengan alasan mengobati sendiri" (S07–S09) dan "Pernah mengobati sendiri" (S10). Definisinya belum dikonfirmasi (validasi no. 11). Rata-rata melompat dari 70,8 (2020) ke 81,9 (2021). Indikator ini ikut menentukan klaster, jadi harus pasti. |
| Survei 2015–2017 (342 baris) | Untuk keluhan mengganggu, mengobati sendiri, dan lama rawat inap tidak ada tahun tumpang tindih dengan 2018, jadi definisi tidak bisa dicocokkan (validasi no. 26). Keluhan kesehatan sebenarnya bisa dipertahankan, tetapi ikut dipotong supaya periode survei seragam 2018–2025. Kalimat "naik/turun sejak 2015" di Insight ikut hilang. |
| Tabel `kesfas_rs_kepemilikan` (1.334 baris) | Tidak tampil di dashboard. RS pemerintah/swasta per kab/kota 2017–2024 tidak tersedia, dan 2025 berstatus "pendekatan". |
| Tabel `kesfas_bukti_file` dan `kesfas_validasi` | Catatan kerja internal dan daftar file bukti yang tidak ada di proyek. Tidak dipakai kode. |
| Tabel `data_kesehatan` (versi lama, melebar) | Tidak dipakai kode mana pun. |
| 8 kolom fasilitas di `hasil_klastering_baru.csv` | Tidak dipakai menghitung klaster, tetapi membuat file tampak seperti klaster dari 12 variabel. Empat di antaranya (Puskesmas Pembantu, Puskesmas Keliling, RS Pemerintah, RS Swasta) sudah tidak ada. |
| Dokumen sumber 76 menjadi 23 | Hanya dokumen yang dipakai data tersisa yang disimpan di `kesfas_sumber_dokumen`. |

## Klaster: apa yang berubah

| | Sebelum | Sesudah |
|---|---|---|
| Variabel | 4 survei (termasuk mengobati sendiri) | 3 survei (keluhan kesehatan, mengganggu aktivitas, lama rawat inap) |
| Silhouette | 0,261 | 0,316 |
| Ukuran klaster | 15 / 17 / 6 | 18 / 13 / 7 |
| Label | Keluhan Tinggi / **Sedang** / Keluhan Rendah | Keluhan Tinggi / **Rawat Inap Lama** / Keluhan Rendah |

Rata-rata per klaster (2025):

| Klaster | Wilayah | Keluhan kesehatan | Mengganggu aktivitas | Lama rawat inap |
|---|---|---|---|---|
| Keluhan Tinggi | 18 | 35,1% | 15,6% | 4,75 hari |
| Rawat Inap Lama | 7 | 27,6% | 10,7% | 5,68 hari |
| Keluhan Rendah | 13 | 26,1% | 11,3% | 4,26 hari |

Kenapa label "Sedang" diganti: klaster itu bukan "sedang", melainkan keluhannya rendah dengan rawat inap
paling lama. Label lama menyesatkan.

Uji ketahanan (jangan dilebih-lebihkan saat presentasi):
- k = 3 punya silhouette tertinggi dibanding k = 2 (0,308), 4, 5, dan 6, jadi pemilihan 3 klaster ada dasarnya.
- Tanpa Kab. Bangkalan (nilai ekstrem) hasilnya mirip (kesamaan ARI 0,82).
- Membuang salah satu variabel mengubah banyak anggota klaster (ARI 0,27 sampai 0,56). Klaster ini
  gambaran kondisi, bukan kategori yang pasti. Kab. Tuban dekat batas klaster.
- Klaster menggambarkan **kondisi penduduk**, bukan ketersediaan fasilitas.

Cara menghitung ulang, tanpa angka ketikan tangan: `python database/hitung_klaster_kesfas.py`.
Catatan: kalimat "deteksi outlier IQR" di catatan metode yang lama dihapus karena langkah itu tidak ada di skrip dan
klaster lama bisa direproduksi persis tanpa langkah itu. Kalau IQR memang pernah dikerjakan, tambahkan lagi.

## Hasil analisis: yang diperbaiki
- Kartu Insight untuk indikator fasilitas sekarang diberi catatan bahwa pembagian per klaster memakai klaster
  survei, bukan klaster fasilitas, jadi bukan bukti hubungan fasilitas dengan keluhan.
- Catatan tambahan: persentase perubahan dari angka kecil terlihat besar (mis. RS 1 menjadi 3 unit), dan hasil
  survei punya galat sampel.
- Catatan sumber ditampilkan di dashboard: Puskesmas 2023–2025 dari SK Menkes (Kemenkes), bukan BPS (dua wilayah 2025
  terbaca dari sisa halaman); RS 2023–2025 dari Open Data/Satu Data Jatim; Posyandu turun 969 pada 2024 dan
  penyebabnya belum dipastikan.

## Revisi warna dan urutan (14 Des 2026, lanjutan)
- Warna klaster: Keluhan Tinggi merah bata, Rawat Inap Lama biru, Keluhan Rendah kuning kecokelatan (sebelumnya hijau,
  bentrok dengan gradasi teal peta dan sulit dibedakan dari merah bagi buta warna).
- Peta mode "Nilai indikator": warna = klaster, tebal tipis = nilai (muda rendah, tua tinggi). Jadi tiga klaster tetap
  terbedakan di kedua mode. Diaktifkan lewat `Spek.gaya_klaster=True`, topik lain tidak berubah.
- Grafik peringkat: tombol "Urutkan menurut Nilai | Klaster". Urut Klaster = dikelompokkan per klaster, lalu urut nilai.
  Alasan urutan awal bercampur: klaster dihitung dari tiga indikator survei, bukan dari indikator yang sedang dipilih.

## Revisi peta dan urutan klaster (15 Des 2026)
- Tooltip peta (kursor di wilayah): memuat klaster dan nilai semua tujuh indikator wilayah itu pada tahun terpilih; indikator
  yang sedang dipilih ditebalkan (▸). Indikator tanpa data tahun itu ditulis "tidak ada data". Diaktifkan lewat
  `Spek.hover_semua=True` (topik lain tidak berubah).
- Urutan klaster di seluruh dashboard (legenda, peringkat, donut, tile): biru Rawat Inap Lama, kuning Keluhan Rendah,
  merah Keluhan Tinggi (`URUT_KLASTER` di data.py). Legenda peta juga mengikuti urutan itu.
- Grafik peringkat: pilihan "Urutkan menurut" sekarang terbuka di "Klaster" (bukan "Nilai"), jadi warna tidak bercampur
  saat halaman dibuka. Pilihan "Nilai" tetap tersedia.

## Sumber data di tiap kotak (15 Des 2026)
- Setiap kotak (ringkasan, tren, peta, peringkat, komposisi klaster, rata-rata per klaster, sebaran, insight, drill down, daftar
  wilayah) punya baris "Sumber" di dasarnya. Teksnya dibuat otomatis dari kolom `sumber` dan `dokumen_sumber` pada data
  (status "Terverifikasi") dan judul dokumen di tabel `kesfas_sumber_dokumen`, jadi mengikuti indikator dan tahun terpilih.
- Kotak tren menampilkan sumber per rentang tahun (misal RS: BPS/Dinkes 2019-2022, Open Data Jatim 2023-2024, Satu Data Jatim 2025).
- Kotak yang membagi nilai menurut klaster menulis dua hal: sumber nilai, dan asal klaster (K-Means dari tiga indikator
  survei 2025, diolah Diskominfo Jatim).
- Diaktifkan lewat `Spek.sumber_kartu` (fungsi `sumber_kartu` di data.py). Topik lain tidak berubah.
- Syarat: tabel `data_kesehatan_long` harus punya kolom sumber, dokumen_sumber, verifikasi_sumber (sudah ada di
  database/schema/kesehatan_fasilitas.sql). Jika database lama, jalankan ulang `python database/muat_data.py`.

## Belum dikerjakan (perlu keputusan atau izin tim)
1. ~~Warna peta dan grafik~~ sudah dikerjakan (lihat bagian revisi warna di atas), hanya untuk topik ini lewat `gaya_klaster`.
2. **Kalimat Insight otomatis** "Menurut klaster, rata-rata tertinggi pada ..." untuk indikator fasilitas berasal dari
   `core/`. Sudah diberi catatan peringatan, tetapi menghilangkannya perlu izin mengubah `core/`.
3. **Menu ETL** (`etl/target.py`) masih memakai struktur kolom lama untuk topik ini.
4. **Jumlah fasilitas belum dibagi jumlah penduduk**, jadi wilayah besar cenderung tampak unggul.
