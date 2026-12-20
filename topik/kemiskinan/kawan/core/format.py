"""Format angka Indonesia: titik ribuan, koma desimal, tanda minus "−". Semua tampilan angka lewat helper di sini."""
import math

MINUS = "−"


def idn(x, dec=1):
    """5,94 · 423.150 · −0,81. Nilai yang membulat ke nol tidak diberi tanda minus."""
    if x is None or (isinstance(x, float) and math.isnan(x)):
        return "–"
    x = float(x)
    if round(x, dec) == 0:
        x = 0.0
    s = f"{x:,.{dec}f}".replace(",", "§").replace(".", ",").replace("§", ".")
    return s.replace("-", MINUS)


def pct(x, dec=2):
    return idn(x, dec) + "%"


def sgn(x, dec=2):
    """Angka bertanda (+/−) untuk selisih."""
    s = idn(abs(x), dec)
    return ("+" if round(x, dec) > 0 else MINUS if round(x, dec) < 0 else "") + s


def daftar(items, maks=None):
    """['A','B','C'] -> 'A, B, dan C'."""
    items = list(items)[:maks] if maks else list(items)
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " dan " + items[-1]


def tabel_idn(df, dec):
    """Salinan DataFrame dengan kolom angka diubah menjadi teks berformat Indonesia.
    dec = {kolom: jumlah desimal}; kolom yang tidak disebut dibiarkan."""
    out = df.copy()
    for kol, n in dec.items():
        if kol in out.columns:
            out[kol] = [idn(v, n) for v in out[kol]]
    return out
