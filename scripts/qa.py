"""Tek komutla kalite kontrol — teslimden önce çalıştır.

    python qa.py scene.svg [--focus x,y,w,h]          # resim
    python qa.py spec.json [--mp4 film.mp4]           # film (her sahne SVG'si + spec + isteğe bağlı çıktı)
    python qa.py spec3d.json [--mp4 film.mp4]         # 3D film ("models" varsa film3d.py ile doğrular)

Resim:  svglint (yapı, kopuk parça, teğet, kontrast) → render.py --check (değer dağılımı, odak) → özet
Film:   her sahnenin SVG'si için svglint → film.py --dump (spec doğrulama, okuma süresi uyarıları)
        → film.py --still (orta kare; JS hatası / bulunmayan id) → (--mp4) süre, ses yüksekliği (−14 LUFS ±1.5)
Çıktı: ✔ geçti · ! bak · ✖ düzelt. Çıkış kodu: ✖ varsa 1.
Bu araç gözün yerine geçmez: sonunda render'ı ve kontakt sayfasını yine Read ile aç.
"""
import argparse
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PY = sys.executable
ROWS = []


def row(mark, what, detail=""):
    ROWS.append((mark, what, detail))


def run(*args, timeout=600):
    p = subprocess.run([PY, *map(str, args)], capture_output=True, text=True, encoding="utf-8", errors="replace",
                       timeout=timeout)
    return p.returncode, (p.stdout or "") + (p.stderr or "")


def lint(svg):
    code, out = run(HERE / "svglint.py", svg)
    errs = [l[6:].strip() for l in out.splitlines() if l.startswith("HATA")]
    warns = [l[6:].strip() for l in out.splitlines() if l.startswith("UYARI")]
    name = Path(svg).name
    row("✖" if errs else "✔", f"{name}: yapı (id, url(#), NaN, XML)", "; ".join(errs[:3]))
    for kind, label in (("kopuk parça", "kopuk parça / koordinat kayması"), ("teğet", "teğetler"),
                        ("kontrast", "metin kontrastı (WCAG AA)"), ("kadraj dışı", "kadraj taşması"),
                        ("filtre bölgesi", "filtre bölgesi")):
        hits = [w for w in warns if w.startswith(kind)]
        row("!" if hits else "✔", f"{name}: {label}", f"{len(hits)} uyarı — ilk: {hits[0][:110]}" if hits else "")


def check_image(svg, focus):
    with tempfile.TemporaryDirectory() as td:
        png = Path(td) / "qa.png"
        args = [HERE / "render.py", svg, png, "--check"] + (["--focus", focus] if focus else [])
        code, out = run(*args)
        if code:
            row("✖", "render", out.strip().splitlines()[-1][:160] if out.strip() else "render başarısız")
            return
        m = re.search(r"koyu %(\d+) · orta %(\d+) · açık %(\d+)", out)
        if m:
            d, mi, li = map(int, m.groups())
            ok = max(d, mi, li) >= 40
            row("✔" if ok else "!", "değer planı (bir değer ≥%40 baskın)", f"koyu {d} · orta {mi} · açık {li}")
        if focus:
            fm = re.search(r"sıra (\d+)/10", out)
            if fm:
                r = int(fm.group(1))
                row("✔" if r == 1 else "!", "odak en kontrastlı bölge", f"sıra {r}/10")
        keep = Path(svg).with_suffix(".check.png")
        src = Path(td) / "qa.check.png"
        if src.exists():
            keep.write_bytes(src.read_bytes())
            row("✔", "öz-eleştiri sayfası", f"{keep} → Read ile aç (gri, 3 değer, kısık göz, 200 px)")


def check_spec(spec_path, mp4):
    spec = json.loads(Path(spec_path).read_text(encoding="utf-8"))
    base = Path(spec_path).parent
    if "models" in spec:
        return check_spec3d(spec_path, spec, mp4)
    svgs = [spec.get("svg")] + [s.get("svg") for s in spec.get("scenes", [])]
    for s in dict.fromkeys(x for x in svgs if x):
        lint(base / s)
    code, out = run(HERE / "film.py", spec_path, "x", "--dump")
    warns = [l.split("warning:", 1)[1].strip() for l in out.splitlines() if "warning:" in l]
    if code:
        row("✖", "spec doğrulama", out.strip().splitlines()[-1][:200])
        return
    row("✔", "spec doğrulama (JSON, alanlar, ses dosyaları)")
    read = [w for w in warns if "readable" in w or "read best" in w]
    other = [w for w in warns if w not in read]
    row("!" if read else "✔", "okuma süresi (altyazı ≥ max(1.8 sn, konuşma+0.6), başlık ≥ 4 sn)",
        f"{len(read)} uyarı — ilk: {read[0][:110]}" if read else "")
    if other:
        row("!", "diğer spec uyarıları", "; ".join(other[:3])[:200])
    try:
        dur = json.loads(out[out.index("{"):])["duration"]
    except Exception:
        dur = None
    with tempfile.TemporaryDirectory() as td:
        code, out2 = run(HERE / "film.py", spec_path, Path(td) / "mid.png", "--still", f"{(dur or 2) / 2:.2f}")
        row("✖" if code else "✔", "çalışma zamanı (bulunmayan id, JS hatası, bilinmeyen ease/loop)",
            out2.strip().splitlines()[-1][:200] if code else "")
    check_mp4(mp4, dur)


def check_spec3d(spec_path, spec, mp4):
    base = Path(spec_path).parent
    for key in ("backgroundSvg", "overlaySvg"):
        if isinstance(spec.get(key), str):
            lint(base / spec[key])
    code, out = run(HERE / "film3d.py", spec_path, "x", "--dump")
    if code:
        row("✖", "3D spec doğrulama (film3d)", out.strip().splitlines()[-1][:200])
        return
    row("✔", "3D spec doğrulama (film3d: alanlar, klipler, ses dosyaları)")
    warns = [l.split("warning:", 1)[1].strip() for l in out.splitlines() if "warning:" in l]
    if warns:
        row("!", "spec uyarıları", "; ".join(warns[:3])[:200])
    dur = spec.get("duration")
    with tempfile.TemporaryDirectory() as td:
        code, out2 = run(HERE / "film3d.py", spec_path, Path(td) / "mid.png", "--still", f"{(dur or 2) / 2:.2f}")
        row("✖" if code else "✔", "3D çalışma zamanı (model yükleme, klip/kemik adı, WebGL)",
            out2.strip().splitlines()[-1][:200] if code else "")
        for l in out2.splitlines():
            if "framing" in l:
                row("·", "kadraj tablosu", l.split("framing", 1)[1].strip())
    check_mp4(mp4, dur)


def check_mp4(mp4, dur):
    if mp4:
        probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", mp4],
                               capture_output=True, text=True)
        try:
            d = float(probe.stdout.strip())
            row("✔" if dur is None or abs(d - dur) < 0.2 else "!", "MP4 süresi = spec süresi", f"{d:.2f} sn / spec {dur}")
        except ValueError:
            row("✖", "MP4 okunamadı", mp4)
        ff = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", mp4, "-af", "ebur128", "-f", "null", "-"],
                            capture_output=True, text=True, encoding="utf-8", errors="replace")
        m = re.findall(r"I:\s+(-?[\d.]+) LUFS", ff.stderr)
        if m:
            i = float(m[-1])
            row("✔" if abs(i + 14) <= 1.5 else "!", "ses yüksekliği (web: −14 LUFS ±1.5)", f"{i:.1f} LUFS")
        else:
            row("·", "ses yüksekliği", "ses izi yok")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("target", help="scene.svg ya da spec.json")
    ap.add_argument("--focus", help="resimde odak bölgesi x,y,w,h")
    ap.add_argument("--mp4", help="filmde render edilmiş çıktı (süre ve ses yüksekliği kontrolü)")
    a = ap.parse_args()
    t = Path(a.target)
    if t.suffix.lower() == ".svg":
        lint(t)
        check_image(t, a.focus)
    elif t.suffix.lower() == ".json":
        check_spec(t, a.mp4)
    else:
        sys.exit("hedef .svg ya da .json olmalı")
    w = max(len(r[1]) for r in ROWS)
    print(f"QA — {t.name}")
    for mark, what, detail in ROWS:
        print(f" {mark} {what.ljust(w)}  {detail}")
    bad = sum(1 for r in ROWS if r[0] == "✖")
    look = sum(1 for r in ROWS if r[0] == "!")
    print(f"\n{bad} düzeltilecek, {look} bakılacak. Sonra render'ı ve kontakt sayfasını Read ile aç.")
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    main()
