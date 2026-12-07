"""Yayına hazır tek başına SVG üretir (web sitesi, sunum, uygulama).

    python svgexport.py scene.svg scene.web.svg --prefix gece --title "Gece kayığı" \
        [--desc "..."] [--precision 1] [--reduced-motion] [--aspect meet|slice|none] [--decorative]

Yaptıkları
  id izolasyonu   her id'ye ön ek: id, url(#..), href="#..", SMIL begin="x.end", <style> içindeki #x
                  → aynı sayfadaki iki SVG'nin gradyan/filtre/clip id'leri birbirini ezmez
  ondalık bütçesi etiket özniteliklerindeki sayıları --precision basamağa yuvarlar (metin içeriğine dokunmaz)
  erişilebilirlik role="img" + <title>/<desc> + aria-labelledby; --decorative ise aria-hidden="true"
  hareket         --reduced-motion: CSS animasyonlarını prefers-reduced-motion'da durduran kural
  oran            --aspect: preserveAspectRatio (meet = sığdır, slice = kırp, none = esnet)
  denetim         dış font (Google Fonts @import/link), jenerik yedeksiz font-family, SMIL varlığı uyarıları
  rapor           bayt boyutu önce/sonra
"""
import argparse
import re
import sys
from pathlib import Path

ATTR_SKIP = {"id", "href", "xlink:href", "class", "aria-labelledby", "font-family", "begin", "end"}
GENERIC = ("serif", "sans-serif", "monospace", "cursive", "fantasy", "system-ui", "ui-serif", "ui-sans-serif")


def namespace_ids(text, prefix):
    ids = re.findall(r'\sid="([^"]+)"', text)
    if not ids:
        return text, 0
    m = {i: f"{prefix}-{i}" for i in ids if not i.startswith(prefix + "-")}
    if not m:
        return text, 0
    alt = "|".join(sorted(map(re.escape, m), key=len, reverse=True))
    text = re.sub(rf'(\sid=")({alt})(")', lambda x: x.group(1) + m[x.group(2)] + x.group(3), text)
    text = re.sub(rf'url\(\s*#({alt})\s*\)', lambda x: f"url(#{m[x.group(1)]})", text)
    text = re.sub(rf'((?:xlink:)?href=")#({alt})(")', lambda x: x.group(1) + "#" + m[x.group(2)] + x.group(3), text)
    # SMIL syncbase / event refs:  begin="kapi.end+0.5s; dugme.click"
    def fix_begin(x):
        v = re.sub(rf'(^|[;\s])({alt})(\.(?:begin|end|click|mouseover|mouseout|repeat))',
                   lambda y: y.group(1) + m[y.group(2)] + y.group(3), x.group(2))
        return x.group(1) + v + x.group(3)
    text = re.sub(r'(\s(?:begin|end)=")([^"]*)(")', fix_begin, text)
    # CSS selectors inside <style>
    def fix_style(x):
        return re.sub(rf'#({alt})\b', lambda y: "#" + m[y.group(1)], x.group(0))
    text = re.sub(r'<style[^>]*>.*?</style>', fix_style, text, flags=re.S)
    return text, len(m)


def round_numbers(text, prec):
    num = re.compile(r'-?\d+\.\d{%d,}' % (prec + 1))

    def fmt(x):
        v = round(float(x.group(0)), prec)
        s = f"{v:.{prec}f}".rstrip("0").rstrip(".") if prec else str(int(v))
        return "0" if s in ("-0", "") else s

    def fix_attr(a):
        name, val = a.group(1), a.group(3)
        if name in ATTR_SKIP or name.startswith("data-"):
            return a.group(0)
        return f'{name}={a.group(2)}{num.sub(fmt, val)}{a.group(2)}'

    def fix_tag(tg):
        return re.sub(r'([\w:-]+)=(["\'])(.*?)\2', fix_attr, tg.group(0), flags=re.S)
    return re.sub(r'<[a-zA-Z][^>]*>', fix_tag, text)


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("src")
    ap.add_argument("out")
    ap.add_argument("--prefix", help="id ön eki (varsayılan: dosya adı)")
    ap.add_argument("--title", help="erişilebilir başlık (kısa, ne görünüyor)")
    ap.add_argument("--desc", help="uzun açıklama (isteğe bağlı)")
    ap.add_argument("--decorative", action="store_true", help="süs görseli: aria-hidden, başlık yok")
    ap.add_argument("--precision", type=int, default=1, help="ondalık basamak (varsayılan 1; küçük ikonlarda 2)")
    ap.add_argument("--reduced-motion", action="store_true")
    ap.add_argument("--aspect", choices=["meet", "slice", "none"])
    a = ap.parse_args()

    src = Path(a.src)
    text = src.read_text(encoding="utf-8")
    before = len(text.encode("utf-8"))
    prefix = re.sub(r"[^\w-]", "-", a.prefix or src.stem).strip("-") or "svg"
    warns = []

    text, n_ids = namespace_ids(text, prefix)
    text = round_numbers(text, a.precision)
    text = re.sub(r">\s*\n\s*<", ">\n<", text)       # trim indentation, keep one tag per line

    m = re.search(r"<svg\b[^>]*>", text)
    if not m:
        sys.exit("<svg> etiketi bulunamadı")
    tag = m.group(0)
    new = tag
    if 'xmlns="http://www.w3.org/2000/svg"' not in new:
        new = new.replace("<svg", '<svg xmlns="http://www.w3.org/2000/svg"', 1)
    if a.aspect:
        val = {"meet": "xMidYMid meet", "slice": "xMidYMid slice", "none": "none"}[a.aspect]
        new = re.sub(r'\spreserveAspectRatio="[^"]*"', "", new)
        new = new[:-1] + f' preserveAspectRatio="{val}">'
    inner = ""
    new = re.sub(r'\s(role|aria-labelledby|aria-hidden)="[^"]*"', "", new)
    if a.decorative:
        new = new[:-1] + ' aria-hidden="true" focusable="false">'
    else:
        if not a.title:
            warns.append("--title verilmedi: ekran okuyucu bu görseli adlandıramaz (süs ise --decorative)")
        else:
            ids = [f"{prefix}-title"] + ([f"{prefix}-desc"] if a.desc else [])
            new = new[:-1] + f' role="img" aria-labelledby="{" ".join(ids)}">'
            inner = f'<title id="{prefix}-title">{esc(a.title)}</title>' + (
                f'<desc id="{prefix}-desc">{esc(a.desc)}</desc>' if a.desc else "")
            text = re.sub(r"<title\b[^>]*>.*?</title>", "", text, count=1, flags=re.S)
    if a.reduced_motion:
        inner += ("<style>@media (prefers-reduced-motion: reduce){*{animation:none!important;"
                  "transition:none!important}}</style>")
    text = text.replace(tag, new + inner, 1)

    if re.search(r"<(animate|animateTransform|animateMotion|set)\b", text):
        warns.append("SMIL animasyonu var: prefers-reduced-motion CSS ile durdurulamaz. Hareket hassasiyeti önemliyse "
                     "5 sn'den uzun döngüleri kısalt ya da sayfada JS ile svg.pauseAnimations() çağır (WCAG 2.2.2).")
    if re.search(r"fonts\.googleapis|@import|<link\b", text):
        warns.append("dış font bağlantısı var: SVG <img> veya CSS arka planı olarak kullanılınca YÜKLENMEZ. "
                     "Sistem font yığını kullan, fontu base64 @font-face olarak göm ya da metni path'e çevir.")
    for fam in set(re.findall(r'font-family(?:="|:\s*)([^";]+)', text)):
        if not any(g in fam.lower() for g in GENERIC):
            warns.append(f"font-family '{fam.strip()}' jenerik yedek içermiyor → sonuna serif/sans-serif ekle")
    if "<text" in text and a.precision == 0:
        warns.append("precision 0 metin konumlarını 1 px kaydırabilir")

    Path(a.out).write_text(text, encoding="utf-8")
    after = len(text.encode("utf-8"))
    print(f"{a.out}: {before / 1024:.1f} KB → {after / 1024:.1f} KB (%{100 - 100 * after / max(1, before):.0f} küçüldü), "
          f"{n_ids} id '{prefix}-' ön ekiyle izole edildi")
    for w in warns:
        print("UYARI ", w)


if __name__ == "__main__":
    main()
