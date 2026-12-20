"""Peta batas wilayah Jawa Timur (GeoJSON kabupaten/kota) dan pencocokan nama ke 38 daerah. Tanpa dependensi Streamlit.

Urutan sumber:
1. data/jatim_kabkota.geojson  (taruh sendiri, atau dibuat otomatis oleh langkah 2)
2. unduh sekali dari arsip GeoJSON Indonesia di GitHub, saring Jawa Timur, simpan ke file di atas
3. gagal -> pemanggil memakai peta kotak (TILE) sebagai cadangan, dashboard tetap jalan.
Jalankan manual:  python -m utils.geo   (mengunduh dan menyimpan file GeoJSON)
"""
import json
import re
import urllib.request
from difflib import get_close_matches
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "data"
GEO_FILE = DIR / "jatim_kabkota.geojson"
SUMBER = [
    "https://raw.githubusercontent.com/fahadh4ilyas/indonesia-geojson-archive/master/Indonesia_cities.geojson",
    "https://raw.githubusercontent.com/fahadh4ilyas/indonesia-geojson-archive/main/Indonesia_cities.geojson",
]
MAKS_BYTE = 120_000_000

# Letak perkiraan (kolom, baris) untuk peta kotak cadangan: barat -> timur, utara -> selatan.
TILE = {
    "Kabupaten Ngawi": (1, 0), "Kabupaten Bojonegoro": (2, 0), "Kabupaten Tuban": (3, 0), "Kabupaten Lamongan": (4, 0),
    "Kabupaten Gresik": (5, 0), "Kota Surabaya": (6, 0), "Kabupaten Bangkalan": (7, 0), "Kabupaten Sampang": (8, 0),
    "Kabupaten Pamekasan": (9, 0), "Kabupaten Sumenep": (10, 0),
    "Kabupaten Magetan": (0, 1), "Kabupaten Madiun": (1, 1), "Kabupaten Nganjuk": (2, 1), "Kabupaten Jombang": (3, 1),
    "Kabupaten Mojokerto": (4, 1), "Kota Mojokerto": (5, 1), "Kabupaten Sidoarjo": (6, 1), "Kabupaten Pasuruan": (7, 1),
    "Kota Pasuruan": (8, 1), "Kabupaten Probolinggo": (9, 1), "Kota Probolinggo": (10, 1), "Kabupaten Situbondo": (11, 1),
    "Kabupaten Ponorogo": (0, 2), "Kota Madiun": (1, 2), "Kabupaten Kediri": (2, 2), "Kota Kediri": (3, 2),
    "Kabupaten Malang": (5, 2), "Kota Malang": (6, 2), "Kota Batu": (7, 2), "Kabupaten Lumajang": (8, 2),
    "Kabupaten Bondowoso": (9, 2), "Kabupaten Jember": (10, 2), "Kabupaten Banyuwangi": (11, 2),
    "Kabupaten Pacitan": (0, 3), "Kabupaten Trenggalek": (1, 3), "Kabupaten Tulungagung": (2, 3),
    "Kabupaten Blitar": (3, 3), "Kota Blitar": (4, 3),
}
TARGET = list(TILE)

_KOTA = ("kota", "kotamadya", "city", "municipality", "kota administrasi", "kodya")
_KAB = ("kabupaten", "regency", "kab.", "kab", "kabupaten administrasi")
_JATIM = ("jawa timur", "east java", "jatim", "jawatimur")


def _norm(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def _base_jenis(v: str):
    """('madiun','Kota') dari 'Kota Madiun' / 'KOTA MADIUN' / 'Madiun City'; jenis None bila tidak tertulis."""
    lv = re.sub(r"\s+", " ", v.strip().lower())
    for p in ("kota administrasi ", "kotamadya ", "kota ", "city of ", "kodya "):
        if lv.startswith(p):
            return _norm(lv[len(p):]), "Kota"
    for p in ("kabupaten ", "kab. ", "kab "):
        if lv.startswith(p):
            return _norm(lv[len(p):]), "Kabupaten"
    if lv.endswith(" city"):
        return _norm(lv[:-5]), "Kota"
    if lv.endswith(" regency"):
        return _norm(lv[:-8]), "Kabupaten"
    return _norm(lv), None


def _bbox_area(geom) -> float:
    xs, ys = [], []

    def walk(c):
        if c and isinstance(c[0], (int, float)):
            xs.append(c[0]); ys.append(c[1])
        else:
            for i in c:
                walk(i)
    walk(geom.get("coordinates", []))
    return (max(xs) - min(xs)) * (max(ys) - min(ys)) if xs else 0.0


def _info(feat):
    """Kumpulan kandidat nama dasar, petunjuk jenis, dan apakah fitur berasal dari Jawa Timur."""
    props = feat.get("properties") or {}
    names, hint, prov = set(), None, None
    for k, v in props.items():
        if not isinstance(v, str) or not v.strip():
            continue
        lk, lv = k.lower(), v.strip().lower()
        if any(j in lv for j in _JATIM):
            prov = True
        elif "prov" in lk or lk.endswith("_1") or lk in ("wadmpr", "nama_prov"):
            prov = prov or False
        if lv in _KOTA:
            hint = "Kota"; continue
        if lv in _KAB:
            hint = "Kabupaten"; continue
        base, jenis = _base_jenis(v)
        if jenis:
            hint = hint or jenis
        if base:
            names.add(base)
    return names, hint, prov


def cocokkan(features) -> dict:
    """{nama wilayah resmi: fitur}. Menangani Kota vs Kabupaten bernama sama (Madiun, Kediri, Blitar, Malang, ...)."""
    infos = [(f, *_info(f)) for f in features]
    infos = [x for x in infos if x[3] is not False]            # buang fitur provinsi lain bila ada keterangan provinsi
    semua_nama = {n for _, ns, _, _ in infos for n in ns}
    kembar = {_norm(w.split(" ", 1)[1]) for w in TARGET if w.startswith("Kota")} & \
             {_norm(w.split(" ", 1)[1]) for w in TARGET if w.startswith("Kabupaten")}
    hasil, ambigu = {}, {}
    for w in TARGET:
        jenis, base = w.split(" ", 1)[0], _norm(w.split(" ", 1)[1])
        if base not in semua_nama:
            m = get_close_matches(base, semua_nama, n=1, cutoff=0.88)
            base = m[0] if m else base
        cand = [(f, h) for f, ns, h, _ in infos if base in ns]
        pasti = [f for f, h in cand if h == jenis]
        tanpa = [f for f, h in cand if h is None]
        if pasti:
            hasil[w] = pasti[0]
        elif base not in kembar and cand:
            hasil[w] = cand[0][0]
        elif len(tanpa) == 1:
            hasil[w] = tanpa[0]
        elif len(tanpa) >= 2:
            ambigu.setdefault(base, tanpa)
    for base, fs in ambigu.items():             # dua fitur tanpa keterangan jenis: yang luasnya lebih kecil = Kota
        fs = sorted(fs, key=lambda f: _bbox_area(f["geometry"]))
        kota = next(w for w in TARGET if w.startswith("Kota") and _norm(w.split(" ", 1)[1]) == base)
        kab = next(w for w in TARGET if w.startswith("Kabupaten") and _norm(w.split(" ", 1)[1]) == base)
        hasil.setdefault(kota, fs[0]); hasil.setdefault(kab, fs[-1])
    ganda = [w for w in hasil if sum(hasil[w] is hasil[x] for x in hasil) > 1]   # satu fitur dipakai dua wilayah = tidak pasti
    return {w: f for w, f in hasil.items() if w not in ganda}


def _bulatkan(coords, nd=4):
    if coords and isinstance(coords[0], (int, float)):
        return [round(coords[0], nd), round(coords[1], nd)]
    return [_bulatkan(c, nd) for c in coords]


def _ke_koleksi(cocok: dict) -> dict:
    feats = []
    for w, f in cocok.items():
        g = {"type": f["geometry"]["type"], "coordinates": _bulatkan(f["geometry"]["coordinates"])}
        feats.append({"type": "Feature", "id": w, "properties": {"wilayah": w}, "geometry": g})
    return {"type": "FeatureCollection", "features": feats}


def unduh(simpan: bool = True, log=print):
    """Unduh GeoJSON Indonesia kab/kota, saring Jawa Timur. Mengembalikan FeatureCollection atau None."""
    for url in SUMBER:
        try:
            log(f"mengunduh {url}")
            req = urllib.request.Request(url, headers={"User-Agent": "dashboard-p2"})
            with urllib.request.urlopen(req, timeout=90) as r:
                raw = r.read(MAKS_BYTE + 1)
            if len(raw) > MAKS_BYTE:
                continue
            fc = json.loads(raw)
            cocok = cocokkan(fc["features"])
            if len(cocok) >= 30:
                out = _ke_koleksi(cocok)
                if simpan:
                    DIR.mkdir(exist_ok=True)
                    GEO_FILE.write_text(json.dumps(out), encoding="utf-8")
                return out
        except Exception as e:      # jaringan/format: coba sumber berikutnya
            log(f"gagal: {e}")
    return None


@lru_cache(maxsize=1)
def muat(coba_unduh: bool = True):
    """(FeatureCollection, jumlah_cocok) atau None. Fitur memakai id = nama wilayah resmi."""
    fc = None
    if GEO_FILE.exists():
        try:
            fc = json.loads(GEO_FILE.read_text(encoding="utf-8"))
        except Exception:
            fc = None
    if fc is None and coba_unduh:
        fc = unduh()
    if fc is None:
        return None
    if all(f.get("id") in TARGET for f in fc["features"]):       # sudah berformat dashboard
        return fc, len(fc["features"])
    cocok = cocokkan(fc["features"])                               # file buatan sendiri (format apa pun)
    if len(cocok) < 20:
        return None
    out = _ke_koleksi(cocok)
    return out, len(cocok)


if __name__ == "__main__":
    hasil = unduh()
    print("berhasil, disimpan di", GEO_FILE, f"({len(hasil['features'])} wilayah)" if hasil else "GAGAL: unduh manual lalu simpan sebagai data/jatim_kabkota.geojson")
