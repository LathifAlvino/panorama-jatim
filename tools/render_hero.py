"""Render hero_panorama.svg menjadi WebP (sekali saja). Jalankan: python tools/render_hero.py
Browser tidak perlu lagi menggambar ulang ratusan efek filter SVG tiap kali halaman dibuka atau di-scroll."""
import asyncio, io, sys
from pathlib import Path
from playwright.async_api import async_playwright
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent if Path(__file__).parent.name == "tools" else Path(__file__).resolve().parent / "panorama"
SVG = ROOT / "assets" / "hero_panorama.svg"
OUT = ROOT / "static" / "hero_panorama.webp"
SKALA = 1.5           # 1600x760 -> 2400x1140
KUALITAS = int(sys.argv[1]) if len(sys.argv) > 1 else 80

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch()
        pg = await b.new_page(viewport={"width": 1600, "height": 760}, device_scale_factor=SKALA)
        await pg.goto(SVG.as_uri()); await pg.wait_for_timeout(800)
        png = await pg.screenshot(type="png")
        await b.close()
    OUT.parent.mkdir(exist_ok=True)
    Image.open(io.BytesIO(png)).convert("RGB").save(OUT, "WEBP", quality=KUALITAS, method=6)
    print(OUT, OUT.stat().st_size // 1024, "KB")

asyncio.run(main())
