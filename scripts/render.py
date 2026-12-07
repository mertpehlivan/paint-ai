"""Render an SVG file to PNG with headless Chrome/Edge (no extra Python deps).

Usage: python render.py input.svg [output.png] [--scale 1.0] [--check] [--focus x,y,w,h] [--crop x,y,w,h]
       python render.py kare.png --check [--focus ...] [--crop ...]   # hazır PNG/JPG (film --still karesi)
Width/height come from the SVG's width/height attributes or its viewBox.

--check  ölçülebilir öz-eleştiri sayfası (<çıktı>.check.png, Pillow gerekir):
         [renk | gri ton | 3 değer (koyu/orta/açık) | kısık göz (bulanık kütle) | 200 px] yan yana
         ve koyu/orta/açık alan yüzdeleri. Odak gri tonda ve küçük resimde de okunmalı.
--focus  odak bölgesi (SVG birimi). --check ile birlikte: odağın yerel kontrastını resmin 3×3
         ızgarasındaki diğer hücrelerle karşılaştırır; odak en kontrastlı bölge değilse uyarır.
--crop   bölgeyi ayrıca <çıktı>.crop.png olarak kaydeder (yakın bakış; --scale 2 ile ayrıntı).
         Tekrarlanabilir: --crop 400,600,300,300 --crop 0,0,500,400
"""
import argparse
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CANDIDATES = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
]


def find_browser():
    for name in ("chrome", "google-chrome", "chromium", "msedge"):
        p = shutil.which(name)
        if p:
            return p
    for p in CANDIDATES:
        if os.path.exists(p):
            return p
    sys.exit("Chrome/Edge bulunamadi")


def svg_size(text):
    w = re.search(r'<svg[^>]*\swidth="([\d.]+)', text)
    h = re.search(r'<svg[^>]*\sheight="([\d.]+)', text)
    if w and h:
        return float(w.group(1)), float(h.group(1))
    vb = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', text)
    if vb:
        return float(vb.group(1)), float(vb.group(2))
    return 1024.0, 1024.0


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out", nargs="?")
    ap.add_argument("--scale", type=float, default=1.0)
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--focus", type=box)
    ap.add_argument("--crop", type=box, action="append", default=[])
    a = ap.parse_args()
    scale = a.scale
    src = Path(a.src).resolve()
    if src.suffix.lower() in (".png", ".jpg", ".jpeg"):   # hazır kare (ör. film.py --still): render yok, yalnız kontrol/kırp
        if a.check:
            check_sheet(src, a.focus)
        for i, c in enumerate(a.crop):
            crop(src, c, i if len(a.crop) > 1 else None)
        return
    out = Path(a.out).resolve() if a.out else src.with_suffix(".png")
    text = src.read_text(encoding="utf-8")
    w, h = svg_size(text)
    W, H = int(w * scale), int(h * scale)
    html = (
        "<!doctype html><html><head><style>html,body{margin:0;padding:0;overflow:hidden;background:#fff}"
        f"img{{display:block;width:{W}px;height:{H}px}}</style></head>"
        f'<body><img src="{src.as_uri()}"></body></html>'
    )
    with tempfile.TemporaryDirectory() as td:
        page = Path(td) / "page.html"
        page.write_text(html, encoding="utf-8")
        cmd = [
            find_browser(), "--headless=new", "--disable-gpu", "--hide-scrollbars",
            "--allow-file-access-from-files", f"--user-data-dir={td}/prof",
            f"--window-size={W},{H}", f"--screenshot={out}", page.as_uri(),
        ]
        subprocess.run(cmd, check=True, capture_output=True, timeout=120)
    print(f"{out} ({W}x{H})")
    if a.check:
        check_sheet(out, a.focus and [v * scale for v in a.focus])
    for i, c in enumerate(a.crop):
        crop(out, [v * scale for v in c], i if len(a.crop) > 1 else None)


def box(s):
    v = [float(x) for x in s.replace(" ", "").split(",")]
    if len(v) != 4:
        raise argparse.ArgumentTypeError("x,y,w,h bekleniyor")
    return v


def crop(png, b, idx=None):
    try:
        from PIL import Image
    except ImportError:
        print("--crop için Pillow gerekli: pip install pillow")
        return
    x, y, w, h = b
    im = Image.open(png).crop((int(x), int(y), int(x + w), int(y + h)))
    if im.width < 600:  # küçük bölgeyi okunur büyüt (piksel çoğaltma, yumuşatma yok)
        k = max(1, 600 // max(1, im.width))
        im = im.resize((im.width * k, im.height * k), Image.NEAREST)
    out = Path(png).with_suffix(f".crop{'' if idx is None else idx + 1}.png")
    im.save(out)
    print(f"{out}")


def local_contrast(gray, b):
    """Bölgenin gri ton standart sapması (yerel kontrast)."""
    from PIL import ImageStat
    x, y, w, h = (int(v) for v in b)
    reg = gray.crop((max(0, x), max(0, y), min(gray.width, x + w), min(gray.height, y + h)))
    return ImageStat.Stat(reg).stddev[0] if reg.width and reg.height else 0.0


def check_sheet(png, focus=None):
    """Renk / gri / 3 değer / küçük resim yan yana + değer dağılımı."""
    try:
        from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps
    except ImportError:
        print("--check için Pillow gerekli: pip install pillow")
        return
    im = Image.open(png).convert("RGB")
    H = 420
    W = round(im.width * H / im.height)
    col = im.resize((W, H), Image.LANCZOS)
    gray = ImageOps.grayscale(col)
    lut = [0 if v < 85 else (128 if v < 170 else 255) for v in range(256)]
    three = gray.point(lut)
    squint = gray.filter(ImageFilter.GaussianBlur(max(2, W * 0.018)))   # kısık göz testi: ayrıntı gider, kütle kalır
    tw = 200
    thumb = im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS)
    pad = 16
    sheet = Image.new("RGB", (W * 4 + tw + pad * 6, H + pad * 2 + 22), "#2b2b2b")
    x = pad
    d = ImageDraw.Draw(sheet)
    font = None
    for name in ("arial.ttf", "DejaVuSans.ttf", "Arial.ttf", "/System/Library/Fonts/Supplemental/Arial.ttf"):
        try:
            font = ImageFont.truetype(name, 15)
            break
        except OSError:
            pass
    for label, tile in (("renk", col), ("gri ton", gray.convert("RGB")),
                        ("3 değer", three.convert("RGB")), ("kısık göz", squint.convert("RGB")), ("200 px", thumb)):
        sheet.paste(tile, (x, pad + 22))
        d.text((x, pad), label if font else label.encode("ascii", "ignore").decode(), fill="#ddd", font=font)
        x += tile.width + pad
    hist = gray.histogram()
    n = sum(hist)
    dark, mid = sum(hist[:85]) / n, sum(hist[85:170]) / n
    light = 1 - dark - mid
    out = Path(png).with_suffix(".check.png")
    sheet.save(out)
    print(f"{out}  değer dağılımı: koyu %{dark*100:.0f} · orta %{mid*100:.0f} · açık %{light*100:.0f}")
    if max(dark, mid, light) < 0.4:
        print("  uyarı: baskın değer yok (hiçbiri ≥%40) — resim bulanık/dağınık okunabilir; bir değeri baskın yap.")
    if focus:
        full = ImageOps.grayscale(im)
        fc = local_contrast(full, focus)
        cells = []
        for r in range(3):
            for c in range(3):
                cells.append(local_contrast(full, (c * im.width / 3, r * im.height / 3, im.width / 3, im.height / 3)))
        best = max(cells)
        rank = 1 + sum(1 for v in cells if v > fc)
        print(f"  odak kontrastı: {fc:.0f} (ızgara hücreleri: en yüksek {best:.0f}, en düşük {min(cells):.0f}) → sıra {rank}/10")
        if fc < best:
            print("  uyarı: odaktan daha kontrastlı bölge var — odağı koyu/açık zıtlıkla güçlendir ya da çevreyi sakinleştir.")


if __name__ == "__main__":
    main()
