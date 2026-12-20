-- Tabel untuk topik Kesehatan - Fasilitas (awalan kesfas_ untuk tabel tambahan).
-- Revisi 14 Des 2026 - tenaga kesehatan, mengobati sendiri, dan tabel RS kepemilikan, bukti, validasi dibuang.
-- Alasan lengkap ada di topik/kesehatan_fasilitas/CATATAN_REVISI.md.
-- Tanpa foreign key ke ref_wilayah supaya bisa dimuat di database yang belum punya tabel itu.
-- Hindari titik koma dan titik dua di dalam komentar karena skrip pemuat memecah file per titik koma.

-- Tabel untuk topik Kesehatan - Fasilitas (awalan kesfas_ untuk tabel baru).
-- Disusun dari master v8 (9 Des 2026). Tanpa foreign key ke ref_wilayah supaya bisa dimuat
-- di database yang belum punya tabel itu. Hindari titik koma dan titik dua di dalam komentar.

CREATE TABLE IF NOT EXISTS data_kesehatan_long (
  id INT NOT NULL,
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(12,2) NULL,
  satuan VARCHAR(10) NOT NULL,
  sumber VARCHAR(120) NULL,
  dokumen_sumber VARCHAR(150) NULL,
  status_data VARCHAR(20) NOT NULL DEFAULT 'resmi',
  verifikasi_sumber VARCHAR(20) NULL,
  catatan VARCHAR(300) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_dkl_wilayah_tahun_indikator (kabupaten_kota, tahun, indikator),
  KEY idx_dkl_indikator_tahun (indikator, tahun)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Kesehatan-Fasilitas 7 indikator 2001-2025. NULL berarti sumber menulis tanda strip.';

CREATE TABLE IF NOT EXISTS kesfas_klaster (
  kabupaten_kota VARCHAR(50) NOT NULL,
  klaster INT NULL,
  label VARCHAR(30) NULL,
  keluhan_kesehatan DECIMAL(6,2) NULL,
  keluhan_terganggu_aktivitas DECIMAL(6,2) NULL,
  rata2_lama_rawat_inap DECIMAL(6,2) NULL,
  tahun_data INT NULL,
  PRIMARY KEY (kabupaten_kota)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Klaster K-Means 3 kelompok dari 3 indikator survei 2025. Dihitung oleh database/hitung_klaster_kesfas.py.';

CREATE TABLE IF NOT EXISTS kesfas_sumber_dokumen (
  kode VARCHAR(5) NOT NULL,
  judul VARCHAR(300) NULL,
  penerbit VARCHAR(120) NULL,
  jenis VARCHAR(60) NULL,
  cakupan_tahun VARCHAR(80) NULL,
  tabel_dipakai VARCHAR(200) NULL,
  indikator VARCHAR(220) NULL,
  peran VARCHAR(60) NULL,
  link VARCHAR(400) NULL,
  file_unggahan VARCHAR(260) NULL,
  catatan VARCHAR(500) NULL,
  PRIMARY KEY (kode)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Dokumen sumber yang dipakai oleh data kesehatan fasilitas.';
