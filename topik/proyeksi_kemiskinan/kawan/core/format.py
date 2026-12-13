"""Format angka Indonesia: titik ribuan, koma desimal."""


def idn(x, dec=1):
    return f"{x:,.{dec}f}".replace(",", "§").replace(".", ",").replace("§", ".")


def pct(x, dec=2):
    return idn(x, dec) + "%"


def sgn(x, dec=2):
    """Angka bertanda (+/−) untuk selisih."""
    s = idn(abs(x), dec)
    return ("+" if x > 0 else "−" if x < 0 else "") + s


def daftar(items, maks=None, penanda_potong="antara lain "):
    """['A','B','C'] -> 'A, B dan C'. Jika dipotong oleh maks, pakai 'antara lain A, B, ...'."""
    items = list(items)
    if maks is not None and len(items) > maks:
        return penanda_potong + ", ".join(items[:maks])
    if len(items) <= 1:
        return "".join(items)
    return ", ".join(items[:-1]) + " dan " + items[-1]
