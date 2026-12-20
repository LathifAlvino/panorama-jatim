"""Gaya grafik Plotly yang dipakai semua dashboard topik (terang, selaras dengan palet Panorama)."""
TEKS = "#3F5F5A"
GRID = "#DCEBE7"


def margin_kanan(teks, minimum=56, per_huruf=6.8):
    """Margin kanan (px) yang cukup untuk label batang di luar plot, supaya angka seperti 'Rp 79.424.753' tidak terpotong."""
    terpanjang = max((len(str(t)) for t in teks), default=0)
    return max(minimum, int(terpanjang * per_huruf) + 16)


def terang(fig, tinggi=None):
    fig.update_layout(
        separators=",.", paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter", color=TEKS, size=12), margin=dict(l=4, r=4, t=10, b=4),
        hoverlabel=dict(bgcolor="#FFFFFF", font_color="#12312E", bordercolor="#A9D3C9"),
        **({"height": tinggi} if tinggi else {}),
    )
    fig.update_xaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    fig.update_yaxes(gridcolor=GRID, zerolinecolor=GRID, linecolor=GRID)
    return fig
