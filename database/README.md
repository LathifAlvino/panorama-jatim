# Database Panorama

Satu database MySQL (`database_panorama`, sesuai `.env`) berisi semua topik. Nama database tidak perlu diganti.
Semua tabel memakai nama wilayah baku yang sama: `Kabupaten X`, `Kota X`, dan `Jawa Timur` untuk tingkat provinsi.

Memuat semuanya (MySQL menyala): `python database/muat_data.py`. Aman dijalankan berulang.
Tabel data hanya diisi bila masih kosong; tabel klaster dan `kesfas_sumber_dokumen` dibuat ulang setiap kali. Data Kesehatan – Fasilitas versi lama (tenaga kesehatan, mengobati sendiri) otomatis diganti; `--ulang-kesfas` memaksa isi ulang isinya.

| Topik | Tabel | Isi |
|---|---|---|
| Kesehatan – Fasilitas | `data_kesehatan_long`, `kesfas_klaster`, `kesfas_sumber_dokumen` | 7 indikator, 2001–2025, klaster 2025 (lihat `topik/kesehatan_fasilitas/CATATAN_REVISI.md`) |
| Kesehatan – Lansia | `lansia_data_long` | keluhan, berobat jalan, alasan tidak berobat, tempat berobat; per jenis kelamin; 2021–2025 |
| | `lansia_wilayah` | kode BPS, nama baku, dan nama tampilan 39 wilayah (dibuat ulang tiap muat) |
| | `lansia_penduduk`, `lansia_kemiskinan` | penduduk dan kemiskinan; 2021–2025 (dibuat ulang tiap muat; tidak dipakai lagi oleh dashboard Lansia terbaru) |
| | `lansia_jumlah` | jumlah lansia (sasaran 60+, ribu orang) per kab/kota, Dinkes Jatim; 2021–2025 (dibuat ulang tiap muat) |
| | `lansia_spm` | cakupan skrining kesehatan lansia (SPM) per kab/kota, Dinkes Jatim; 2021–2025 (dibuat ulang tiap muat) |
| | `lansia_klaster` | klaster 2025 dengan label kerentanan; tidak dipakai dashboard baru (klaster dihitung otomatis) |
| Ekonomi | `eko_data_long`, `eko_klaster` | PDRB per kapita, kemiskinan, TPT, TPAK; 2021–2025; klaster ekonomi |
| Kependudukan | `pdd_penduduk` | jumlah penduduk (ribu jiwa) |
| Faktor Kemiskinan | `kmd_faktor_long` | 7 indikator, 2020–2025 |
| Proyeksi Kemiskinan | `kmd_proyeksi_long` | persentase dan jumlah miskin, 2017–2025 |
| Infrastruktur | `jalan_panjang`, `jalan_kondisi_provinsi`, `jalan_forecast` | panjang jalan 2016–2025, kondisi ruas jalan provinsi 2024–2025, prakiraan jalan provinsi 2026–2028 (tabel `jalan_forecast` dibuat ulang dari CSV setiap `muat_data.py` dijalankan) |

Skema ada di `schema/`, CSV sumber di `data/`. Data Kependudukan dan kemiskinan tidak punya CSV: isinya ada di `panorama-jatim.sql`. Sumber data dan analisis klaster berasal dari dashboard tim:
`lansia_klik` (Lansia) dan `dashboard-jatim` (Ekonomi, Infrastruktur).

## Hal yang perlu diketahui saat memakai datanya
- **Label klaster Lansia:** klaster asli hanya bernomor 0, 1, 2. Labelnya diurutkan menurut rata-rata "lansia sakit yang tidak berobat jalan" per klaster, sama seperti di dashboard tim Lansia. Silhouette klaster ini lemah (sekitar 0,20).
- **Satuan:** PDRB per kapita disimpan dalam ribu Rupiah (dashboard tim menampilkannya dalam juta). Panjang jalan dalam km menurut label di dashboard tim.
- **Nilai kosong:** sengaja dibiarkan NULL (mis. praktik batra 2022, atau alasan tidak berobat bila semua lansia berobat). Jangan diisi 0.
- **Kondisi jalan provinsi** hanya mencakup 34 dari 38 wilayah; empat wilayah (Kabupaten Bangkalan, Kota Madiun, Kota Mojokerto, Kota Probolinggo) tidak punya ruas jalan provinsi di data sumber.
- **Keterbatasan dari tim:** data Lansia ditranskripsi dari gambar dan angka kab/kota 2021–2022 sangat bergejolak (pakai tingkat Jatim untuk tren).
