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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Kesehatan-Fasilitas 10 indikator inti 2001-2025. NULL berarti sumber menulis tanda strip.';

CREATE TABLE IF NOT EXISTS kesfas_klaster (
  kabupaten_kota VARCHAR(50) NOT NULL,
  klaster INT NULL,
  label VARCHAR(30) NULL,
  keluhan_kesehatan DECIMAL(6,2) NULL,
  keluhan_terganggu_aktivitas DECIMAL(6,2) NULL,
  mengobati_sendiri DECIMAL(6,2) NULL,
  rata2_lama_rawat_inap DECIMAL(6,2) NULL,
  tahun_data INT NULL,
  PRIMARY KEY (kabupaten_kota)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Klaster K-Means kondisi penduduk 2025 (4 indikator survei).';

CREATE TABLE IF NOT EXISTS kesfas_rs_kepemilikan (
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
  catatan VARCHAR(500) NULL,
  PRIMARY KEY (id),
  UNIQUE KEY uq_kesfas_rsk (kabupaten_kota, tahun, indikator),
  KEY idx_kesfas_rsk_indikator_tahun (indikator, tahun)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Tambahan di luar indikator inti RS Pemerintah dan RS Swasta. Tahun 2025 berstatus pendekatan.';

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
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Daftar dokumen sumber data kesehatan fasilitas.';

CREATE TABLE IF NOT EXISTS kesfas_bukti_file (
  no INT NOT NULL,
  folder VARCHAR(60) NULL,
  indikator VARCHAR(100) NULL,
  kode VARCHAR(5) NOT NULL,
  peran VARCHAR(60) NULL,
  tahun_didukung VARCHAR(60) NULL,
  file_di_zip VARCHAR(200) NULL,
  nama_file_asli VARCHAR(300) NULL,
  halaman_kolom VARCHAR(120) NULL,
  hasil_cek VARCHAR(500) NULL,
  sha256 VARCHAR(80) NULL,
  PRIMARY KEY (no),
  KEY idx_kesfas_bukti_kode (kode),
  CONSTRAINT fk_kesfas_bukti_file_kode FOREIGN KEY (kode) REFERENCES kesfas_sumber_dokumen (kode) ON UPDATE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Daftar file bukti per indikator.';

CREATE TABLE IF NOT EXISTS kesfas_validasi (
  no INT NOT NULL,
  pemeriksaan VARCHAR(200) NULL,
  dokumen VARCHAR(60) NULL,
  hasil TEXT NULL,
  status VARCHAR(40) NULL,
  PRIMARY KEY (no)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='Log pemeriksaan dan anomali data.';
