-- Tabel kemiskinan: Faktor dan Proyeksi dipisah. Datanya ada di panorama-jatim.sql.

CREATE TABLE IF NOT EXISTS kmd_faktor_long (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(14,4) NULL,
  satuan VARCHAR(20) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
);

CREATE TABLE IF NOT EXISTS kmd_proyeksi_long (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(14,4) NULL,
  satuan VARCHAR(20) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
);

