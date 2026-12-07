"""Render an SVG file to PNG with headless Chrome/Edge (no extra Python deps).

Usage: python render.py input.svg [output.png] [--scale 1.0]
Width/height come from the SVG's width/height attributes or its viewBox.
"""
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
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    scale = 1.0
    if "--scale" in sys.argv:
        scale = float(sys.argv[sys.argv.index("--scale") + 1])
        args = [a for a in args if a != str(sys.argv[sys.argv.index("--scale") + 1])]
    src = Path(args[0]).resolve()
    out = Path(args[1]).resolve() if len(args) > 1 else src.with_suffix(".png")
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


if __name__ == "__main__":
    main()
