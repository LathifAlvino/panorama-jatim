-- Tabel topik tim. Awalan: lansia_ (Kesehatan - Lansia), eko_ (Ekonomi), jalan_ (Infrastruktur jalan).
-- Semua nama wilayah memakai bentuk baku yang sama dengan data Fasilitas: "Kabupaten X", "Kota X", dan "Jawa Timur" untuk tingkat provinsi.

CREATE TABLE IF NOT EXISTS lansia_data_long (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  jenis_kelamin VARCHAR(20) NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(8,2) NULL,
  satuan VARCHAR(10) NOT NULL,
  PRIMARY KEY (kabupaten_kota, tahun, jenis_kelamin, indikator)
);

-- Referensi wilayah dashboard Lansia: kode BPS, nama baku (kabupaten_kota, kunci gabung ke tabel lain), dan nama seperti di dashboard tim (nama).
CREATE TABLE IF NOT EXISTS lansia_wilayah (
  kode VARCHAR(4) PRIMARY KEY,
  kabupaten_kota VARCHAR(50) NOT NULL,
  nama VARCHAR(50) NOT NULL,
  tipe VARCHAR(10) NOT NULL
);

CREATE TABLE IF NOT EXISTS lansia_penduduk (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  jumlah_penduduk_ribu DECIMAL(10,3) NULL,
  laju_pertumbuhan_persen DECIMAL(6,2) NULL,
  persentase_penduduk DECIMAL(6,2) NULL,
  kepadatan_per_km2 INT NULL,
  rasio_jenis_kelamin DECIMAL(6,1) NULL,
  acuan_laju_pertumbuhan VARCHAR(60) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

CREATE TABLE IF NOT EXISTS lansia_kemiskinan (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  persen_miskin DECIMAL(6,2) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

-- Jumlah lansia (sasaran 60+, ribu orang) per kab/kota-tahun, Dinkes Provinsi Jawa Timur (Profil Kesehatan 2021-2025). Dipakai untuk perkiraan jumlah orang.
CREATE TABLE IF NOT EXISTS lansia_jumlah (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  jumlah_ribu DECIMAL(10,3) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

-- Cakupan skrining kesehatan usia lanjut (SPM) per kab/kota-tahun, Dinkes Provinsi Jawa Timur (Profil Kesehatan 2021-2025). Pembanding klaster.
CREATE TABLE IF NOT EXISTS lansia_spm (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  puskesmas INT NULL,
  sasaran_lansia INT NULL,
  skrining_lansia INT NULL,
  persen_skrining DECIMAL(6,1) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

CREATE TABLE IF NOT EXISTS lansia_klaster (
  kabupaten_kota VARCHAR(50) PRIMARY KEY,
  klaster INT,
  label VARCHAR(30),
  keluhan DECIMAL(6,2),
  berobat_jalan DECIMAL(6,2),
  mengobati_sendiri DECIMAL(6,2),
  ke_puskesmas DECIMAL(6,2),
  ke_rs DECIMAL(6,2),
  ke_dokter_bidan DECIMAL(6,2),
  tahun_data INT
);

CREATE TABLE IF NOT EXISTS eko_data_long (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(60) NOT NULL,
  nilai DECIMAL(12,2) NULL,
  satuan VARCHAR(10) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
);

CREATE TABLE IF NOT EXISTS eko_klaster (
  kabupaten_kota VARCHAR(50) PRIMARY KEY,
  klaster_id INT,
  nama_klaster VARCHAR(40),
  pdrb_per_kapita DECIMAL(12,2),
  persen_kemiskinan DECIMAL(6,2),
  tpt_persen DECIMAL(6,2),
  tpak_persen DECIMAL(6,2)
);

CREATE TABLE IF NOT EXISTS jalan_panjang (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  jalan_negara DECIMAL(10,2) NULL,
  jalan_provinsi DECIMAL(10,2) NULL,
  jalan_kabupaten_kota DECIMAL(10,2) NULL,
  jumlah_jalan DECIMAL(10,2) NULL,
  catatan VARCHAR(200) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

CREATE TABLE IF NOT EXISTS jalan_kondisi_provinsi (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  periode VARCHAR(20) NOT NULL,
  nama_ruas VARCHAR(150) NOT NULL,
  kondisi VARCHAR(20) NOT NULL,
  km DECIMAL(10,2) NULL
);

CREATE TABLE IF NOT EXISTS jalan_forecast (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  jalan_provinsi_forecast DECIMAL(10,2) NULL,
  metode VARCHAR(120) NULL,
  PRIMARY KEY (kabupaten_kota, tahun)
);

CREATE TABLE IF NOT EXISTS jalan_klaster (
  kabupaten_kota VARCHAR(50) PRIMARY KEY,
  klaster INT,
  label VARCHAR(30),
  jalan_negara DECIMAL(10,2),
  jalan_provinsi DECIMAL(10,2),
  jalan_kabupaten_kota DECIMAL(10,2),
  jumlah_jalan DECIMAL(10,2),
  tahun_data INT
);
