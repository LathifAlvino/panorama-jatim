-- Tabel topik Kependudukan (awalan pdd_). Satu indikator: Jumlah penduduk (ribu jiwa), bentuk panjang seperti eko_data_long.
-- Nama wilayah baku: "Kabupaten X", "Kota X", dan "Jawa Timur" untuk tingkat provinsi.
-- nilai DECIMAL(14,3): sumber memuat tiga angka desimal (mis. 42089.271), jadi tidak boleh dibulatkan ke dua.

CREATE TABLE IF NOT EXISTS pdd_penduduk (
  kabupaten_kota VARCHAR(50) NOT NULL,
  tahun INT NOT NULL,
  indikator VARCHAR(80) NOT NULL,
  nilai DECIMAL(14,3) NULL,
  satuan VARCHAR(20) NOT NULL,
  catatan VARCHAR(100) NULL,
  PRIMARY KEY (kabupaten_kota, tahun, indikator)
);
