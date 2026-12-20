"""Muat dan cocokkan GeoJSON kabupaten/kota Jawa Timur dengan nama wilayah pada data."""
from __future__ import annotations
import json
import re
import unicodedata
from functools import lru_cache
from pathlib import Path

DIR = Path(__file__).resolve().parent.parent / "data"
TIPE_KATA = {"kota": "kota", "city": "kota", "kabupaten": "kab", "regency": "kab", "kab": "kab"}


def _norm(s):
    s = unicodedata.normalize("NFKD", str(s)).encode("ascii", "ignore").decode().lower()
    return re.sub(r"\s+", " ", re.sub(r"[^a-z ]", " ", s)).strip()


def _tipe_core(s):
    n = _norm(s)
    for p, t in (("kabupaten ", "kab"), ("kab ", "kab"), ("kota ", "kota")):
        if n.startswith(p):
            return t, n[len(p):]
    return None, n


@lru_cache(maxsize=4)
def _parse(raw: bytes):
    return json.loads(raw)


@lru_cache(maxsize=4)
def _baca(path: str, mtime: float):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def _folder():
    """Folder yang dicari: data/ di samping kode, data/ di folder kerja, dan folder kerja itu sendiri."""
    out = []
    for p in (DIR, Path.cwd() / "data", Path.cwd()):
        if p not in out:
            out.append(p)
    return out


def lokasi_dicari():
    return ", ".join(str(p) for p in _folder())


def cari_file():
    for folder in _folder():
        for p in [folder / "jatim_kabkota.geojson"] + sorted(folder.glob("*.geojson")) + sorted(folder.glob("*.json")):
            if p.exists():
                return p
    return None


def muat(upload: bytes | None = None):
    """Kembalikan dict GeoJSON mentah atau None bila belum ada."""
    if upload:
        return _parse(upload)
    p = cari_file()
    if p is None:
        return None
    g = _baca(str(p), p.stat().st_mtime)
    return g if isinstance(g, dict) and g.get("features") else None


def cocokkan(geo, names):
    """Tambahkan properties.__wk (nama wilayah di data) pada tiap fitur. Mengembalikan (geo, cocok, tak_cocok_fitur, tak_cocok_data)."""
    by_core = {}
    for n in names:
        t, c = _tipe_core(n)
        by_core.setdefault(c, []).append((t or ("kota" if n.startswith("Kota") else "kab"), n))
    fitur, cocok, tak = [], {}, []
    for ft in geo["features"]:
        props = {k: v for k, v in (ft.get("properties") or {}).items() if isinstance(v, str)}
        hint, pilihan = None, []
        for v in props.values():
            n = _norm(v)
            if n in TIPE_KATA:
                hint = TIPE_KATA[n]
                continue
            t, c = _tipe_core(v)
            if c in by_core:
                pilihan.append((t, c))
        hasil = None
        for t, c in sorted(pilihan, key=lambda x: x[0] is None):
            opsi = by_core[c]
            tipe = t or hint
            cand = [nm for tp, nm in opsi if tipe is None or tp == tipe]
            if len(cand) == 1:
                hasil = cand[0]
                break
            if tipe is None and len(opsi) == 1:
                hasil = opsi[0][1]
                break
        nf = {**ft, "properties": {**(ft.get("properties") or {}), "__wk": hasil}}
        fitur.append(nf)
        if hasil:
            cocok[hasil] = True
        else:
            tak.append(next(iter(props.values()), "?"))
    return {**geo, "features": fitur}, sorted(cocok), tak, sorted(set(names) - set(cocok))
