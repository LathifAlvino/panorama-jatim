"""Format angka gaya Indonesia: titik untuk ribuan, koma untuk desimal."""
import math


def _kosong(x):
    return x is None or (isinstance(x, float) and math.isnan(x))


def angka(x, desimal=2):
    if _kosong(x):
        return "–"
    s = f"{x:,.{desimal}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def nilai_satuan(x, satuan):
    """Jumlah (unit/orang) ditampilkan bulat; persen dan hari 2 desimal."""
    if _kosong(x):
        return "–"
    if satuan == "Rp":
        return "Rp " + angka(x, 0)
    if satuan in ("unit", "orang"):
        return angka(x, 0)
    if satuan in ("persen", "%"):
        return angka(x, 2) + "%"
    return angka(x, 2) + (" " + satuan if satuan else "")


def nilai_rata(x, satuan):
    """Untuk rata-rata: jumlah (unit/orang) tetap diberi desimal supaya 1,47 tidak tampil sebagai 1."""
    if _kosong(x):
        return "–"
    if satuan == "Rp":
        return "Rp " + angka(x, 0)
    if satuan in ("unit", "orang"):
        return angka(x, 2 if abs(x) < 100 else 1)
    return nilai_satuan(x, satuan)


def hover_nilai(satuan, sumbu="y"):
    """Potongan hovertemplate Plotly untuk nilai berikut satuannya. Rupiah ditulis \"Rp\" di depan angka, satuan lain di belakang."""
    if satuan == "Rp":
        return "Rp %{" + sumbu + ":,.0f}"
    return "%{" + sumbu + ":,.2f} " + (satuan or "")


def teks_nilai(x, satuan):
    """Nilai + satuan untuk tooltip teks biasa (peta). Selain Rupiah, bentuknya sama seperti sebelumnya."""
    if satuan == "Rp":
        return "Rp " + angka(x, 0)
    return f"{x:,.2f} {satuan}"
