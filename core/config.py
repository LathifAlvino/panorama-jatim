"""
Pengaturan bersama aplikasi Panorama.
Daftar kartu di bawah ini yang menentukan isi halaman awal.
Mau menambah, menghapus, atau mengubah kartu: cukup ubah daftar KARTU.
"""

APP_NAME = "Panorama"
APP_TAGLINE = "Potret Pembangunan Jawa Timur dari Kependudukan hingga Kesehatan"
APP_INSTANSI = "DISKOMINFO PROVINSI JAWA TIMUR  ·  BIDANG DATA DAN STATISTIK"

# status: "aktif" (sudah ada dashboard) atau "segera" (masih area kerja)
# Satu kartu = satu topik = satu halaman. "warna" dipakai sebagai aksen dashboard topik itu.
KARTU = [
    {
        "id": "kesehatan-fasilitas", "gambar": "assets/kesehatan_fasilitas.svg", "bg": "#EF6B50", "fg": "#FFFFFF", "nomor": "01",
        "judul": "Kesehatan – Fasilitas",
        "deskripsi": "Ketersediaan fasilitas dan tenaga kesehatan, kondisi kesehatan penduduk, "
                     "dan pengelompokan (klaster) kabupaten/kota.",
        "subtopik": ["Fasilitas & tenaga kesehatan", "Kondisi penduduk", "Klaster wilayah"],
        "pemilik": "Lathif", "status": "aktif", "warna": "#C1432D",
    },
    {
        "id": "kesehatan-lansia", "gambar": "assets/kesehatan_lansia.svg", "bg": "#B392E8", "fg": "#FFFFFF", "nomor": "02",
        "judul": "Kesehatan – Lansia",
        "deskripsi": "Kondisi kesehatan penduduk lanjut usia: keluhan kesehatan, berobat jalan, "
                     "serta alasan dan tempat berobat di kabupaten/kota Jawa Timur.",
        "subtopik": ["Keluhan kesehatan", "Berobat jalan", "Alasan & tempat berobat"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#4C8C5B",
    },
    {
        "id": "kependudukan", "gambar": "assets/kependudukan.svg", "bg": "#6FCB84", "fg": "#FFFFFF", "nomor": "03",
        "judul": "Kependudukan",
        "deskripsi": "Jumlah penduduk 2018–2026, laju pertumbuhan, dan forecast 2027–2029 di 38 kabupaten/kota Jawa Timur.",
        "subtopik": ["Jumlah penduduk", "Laju pertumbuhan", "Forecast 2027–2029"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#2F8F4E",
    },
    {
        "id": "ekonomi", "gambar": "assets/ekonomi.svg", "bg": "#5BA8F0", "fg": "#FFFFFF", "nomor": "04",
        "judul": "Ekonomi",
        "deskripsi": "PDRB per kapita, penduduk miskin, pengangguran, dan partisipasi angkatan kerja antarwilayah.",
        "subtopik": ["PDRB per kapita", "Pengangguran", "Angkatan kerja"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#2563EB",
    },
    {
        "id": "infrastruktur", "gambar": "assets/infrastruktur.svg", "bg": "#F59E4B", "fg": "#FFFFFF", "nomor": "05",
        "judul": "Infrastruktur",
        "deskripsi": "Panjang jalan negara, provinsi, dan kabupaten/kota, serta prakiraan jalan provinsi.",
        "subtopik": ["Panjang jalan", "Prakiraan"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#C2410C",
    },
    {
        "id": "faktor-kemiskinan", "gambar": "assets/faktor_kemiskinan.svg", "bg": "#F6D04D", "fg": "#1F2540", "nomor": "06",
        "judul": "Faktor Kemiskinan",
        "deskripsi": "Faktor penentu persentase penduduk miskin di 38 kabupaten/kota: regresi enam faktor (lama sekolah, PDRB, pengangguran, dan lainnya), 2020–2025.",
        "subtopik": ["Regresi enam faktor", "Drilldown", "What-if faktor"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#B8860B",
    },
    {
        "id": "proyeksi-kemiskinan", "gambar": "assets/proyeksi_kemiskinan.svg", "bg": "#3FBFD0", "fg": "#FFFFFF", "nomor": "07",
        "judul": "Proyeksi Kemiskinan",
        "deskripsi": "Ke mana arah kemiskinan Jawa Timur? Proyeksi persentase dan jumlah penduduk miskin 2026–2028 di 38 kabupaten/kota dari tren 2017–2025.",
        "subtopik": ["Proyeksi 2026–2028", "Dua skenario tren", "Drilldown & what-if"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#1E8FA0",
    },
    {
        "id": "kesenjangan-digital", "gambar": "assets/kesenjangan_digital.svg", "bg": "#F28BB0", "fg": "#FFFFFF", "nomor": "08",
        "judul": "Kesenjangan Digital",
        "deskripsi": "Kesenjangan digital antarwilayah 2023–2025: pengelompokan (cluster) kabupaten/kota dan profil empat pilar.",
        "subtopik": ["Cluster wilayah", "Profil empat pilar", "Drilldown & what-if"],
        "pemilik": "(isi nama)", "status": "aktif", "warna": "#BE3A74",
    },
]

# Langkah pengerjaan satu topik. Isi "progres" pada tiap kartu dengan jumlah langkah yang sudah selesai (0 sampai 4).
PROGRES_LANGKAH = ["Data dikumpulkan", "Data dibersihkan (ETL)", "Wilayah dikelompokkan", "Dashboard siap"]
for _k in KARTU:
    _k.setdefault("progres", 4 if _k["status"] == "aktif" else 0)

KARTU_BY_ID = {k["id"]: k for k in KARTU}

# Kartu ETL: hanya admin yang bisa membuka (lihat core/auth.py). Untuk umum tampil terkunci.
ETL = {
    "id": "etl",
    "nomor": "",
    "judul": "Unggah Data (ETL)",
    "deskripsi": "Masukkan data baru: Extract (baca file), Transform (validasi), Load (simpan ke database).",
    "status": "menu",
    "gambar": "assets/etl.svg",
    "bg": "#6FD6CF",
    "fg": "#1F2540",
    "warna": "#0F766E",
}

# Semua kartu di halaman awal (urut tampil: 4 kartu per baris).
KARTU_TAMPIL = KARTU + [ETL]
KARTU_TAMPIL_BY_ID = {k["id"]: k for k in KARTU_TAMPIL}


# ---------------------------------------------------------------- halaman awal (landing)
LOGO = "assets/logo_panorama.svg"
HERO = "assets/hero_panorama.svg"
NAMA_DAERAH = "Jawa Timur"

# Menu di bar atas: (label, id bagian di halaman awal)
NAV = [("Tentang", "tentang"), ("Peta", "peta"), ("Topik", "topik"), ("Unggah Data", "unggah"), ("Fitur", "fitur"), ("Alur Data", "alur")]

HERO_TOMBOL = [("Kenali Panorama", "tentang", "utama"), ("Jelajahi peta", "peta", "garis")]

# Kartu angka di bawah hero: dihitung otomatis dari data (core/statistik.py). Teks pendamping di sini.
STATISTIK_KET = {
    "wilayah": "cakupan wilayah Jawa Timur",
    "topik": "kesehatan hingga kesenjangan digital",
    "indikator": "dari seluruh topik yang datanya tersedia",
    "rentang": "bersumber dari BPS Jawa Timur",
}

# Bagian "Tentang Panorama": pengantar singkat apa itu Panorama. "tanya" = (judul, isi, nama ikon di core/ui.py IKON, warna).
TENTANG = {
    "eyebrow": "Tentang Panorama",
    "judul": "Satu tempat untuk membaca pembangunan Jawa Timur",
    "paragraf": [
        "Panorama adalah dashboard data pembangunan Jawa Timur yang dikembangkan di Bidang Data dan Statistik, "
        "Diskominfo Provinsi Jawa Timur. Data publikasi BPS Provinsi Jawa Timur dikumpulkan dalam satu tempat, "
        "dari kependudukan, ekonomi, dan infrastruktur sampai kesehatan dan kesenjangan digital.",
        "Setiap topik disajikan sampai tingkat kabupaten/kota, sehingga perbedaan antarwilayah mudah dilihat dan "
        "dibandingkan tanpa membuka tabel mentah satu per satu.",
    ],
    "tanya": [
        ("Wilayah mana yang tertinggal?", "Bandingkan kabupaten/kota dalam satu layar dan lihat pengelompokannya: tinggi, sedang, rendah.", "klaster", "#7C5CD6"),
        ("Bagaimana perubahannya?", "Ikuti nilai indikator dari tahun ke tahun, lalu bandingkan beberapa wilayah sekaligus.", "tren", "#D4A017"),
        ("Bagaimana jika angkanya berubah?", "Ubah nilai indikator dan lihat perbandingan faktual dengan skenario what-if.", "sliders", "#EF6B50"),
        ("Seberapa dalam datanya?", "Telusuri dari Jawa Timur sampai satu kabupaten/kota dalam empat tingkat.", "layers", "#2563EB"),
    ],
}

# Bagian peta Jatim: teks pengantar. Indikator unggulan tiap topik diatur di core/peta_beranda.py (IND).
PETA = {
    "eyebrow": "Peta topik",
    "judul": "Jawa Timur dalam satu peta",
    "sub": "Pilih satu topik untuk melihat gambaran singkatnya, lalu buka dashboard-nya untuk tren, perbandingan wilayah, dan analisis lengkap.",
}

# Fitur dashboard (sesuai yang diminta dosen). Kolom 3 = nama ikon di home.py (ICONS).
FITUR = [
    ("Filter", "Pilih tipe wilayah, indikator, dan tahun; seluruh grafik ikut berubah.", "filter", "#0F9D8A"),
    ("Drill down", "Telusuri dari Jawa Timur sampai satu kabupaten/kota dalam 4 tingkat.", "layers", "#2563EB"),
    ("What-if", "Ubah angka indikator, lihat perbandingan faktual dan skenario.", "sliders", "#EF6B50"),
    ("Tren", "Pantau perubahan nilai dari tahun ke tahun dan bandingkan wilayah.", "tren", "#D4A017"),
    ("Klaster & insight", "Wilayah dikelompokkan tinggi/sedang/rendah, lengkap dengan temuan.", "klaster", "#7C5CD6"),
    ("Unggah data (ETL)", "Admin memasukkan data baru: file dibaca, divalidasi, lalu disimpan ke database. Dashboard ikut diperbarui.", "upload", "#0F766E"),
]

# Alur data. Kolom 1 = judul, kolom 2 = penjelasan singkat.
ALUR = [
    ("Sumber", "Data publikasi BPS Provinsi Jawa Timur."),
    ("Extract", "File dibaca; jumlah baris dan kolom dicek."),
    ("Transform", "Validasi tipe data, nilai kosong, duplikat, dan outlier."),
    ("Load", "Data bersih disimpan ke database MySQL."),
    ("Dashboard", "Data ditampilkan, dianalisis, dan dikelompokkan."),
]

FOOTER = {
    "deskripsi": "Dashboard gabungan potret pembangunan Jawa Timur: dari kependudukan, ekonomi, dan infrastruktur "
                 "hingga kesehatan dan kesenjangan digital.",
    "sumber": "Sumber data: BPS Provinsi Jawa Timur dan Indeks Masyarakat Digital Indonesia (IMDI)",
    "hak_cipta": "Diskominfo Provinsi Jawa Timur · Bidang Data dan Statistik",
    # Isi kontak yang mau ditampilkan; yang dikosongkan ("") tidak muncul. Periksa kembali alamatnya.
    "alamat": "Jl. Ahmad Yani No. 242-244, Gayungan, Surabaya, Jawa Timur 60235",
    "telepon": "",
    "email": "",
}
