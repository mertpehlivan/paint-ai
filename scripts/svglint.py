"""SVG'yi göze bakmadan önce yapısal hatalara karşı tarar (Claude çizerken göremez; bu araç görür).

    python svglint.py scene.svg [--gap 12] [--json]

Kontroller (tarayıcıda gerçek geometriyle, Playwright + Chromium):
  HATA   XML ayrıştırma hatası, NaN/undefined/Infinity içeren öznitelik
  HATA   aynı id iki kez; url(#x) / href="#x" ile başvurulan ama olmayan id
  UYARI  kadraj dışı: id'li grubun %40'tan fazlası viewBox dışında
  UYARI  kopuk parça: id'li bir öğe, aynı gruptaki kardeşlerinin hiçbirine değmiyor
         (kafadan taşan göz, gövdeden kopan kol — "koordinat kayması")
  UYARI  teğet: iki id'li kardeş grubun kutuları arasında 0 < boşluk < --gap px (kenar kenara değme)
  UYARI  filtre bölgesi küçük: bulanıklık stdDeviation'ı filtre payını aşıyor (kenarlar kesilir)
  UYARI  metin kontrastı: WCAG AA (normal 4.5:1, büyük ≥24 px 3:1), zemin render edilip ölçülür
  BİLGİ  çizim sırası: arka plan adlı katman (gok/sky/zemin/background...) figürlerden sonra yazılmış

Çıkış kodu: hata varsa 1, yalnız uyarı varsa 0. Kutu analizi yaklaşık (dikdörtgen kutular);
uyarılar "bak" demektir, kesin hüküm değil. Sonra yine render.py --check ile gözle bak.
"""
import argparse
import json
import re
import sys
from pathlib import Path

JS = r"""
(gap) => {
  const svg = document.querySelector('svg'), out = { errors: [], warnings: [], info: [] };
  if (!svg) { out.errors.push('svg bulunamadı'); return out; }
  const vb = (svg.getAttribute('viewBox') || `0 0 ${svg.getAttribute('width') || 1000} ${svg.getAttribute('height') || 1000}`).split(/[\s,]+/).map(Number);
  // 1. bad numbers
  for (const el of svg.querySelectorAll('*')) for (const a of el.attributes)
    if (/\b(NaN|undefined|Infinity)\b/.test(a.value)) out.errors.push(`<${el.tagName} id="${el.id}"> ${a.name}="${a.value.slice(0, 60)}" geçersiz sayı içeriyor`);
  // 2. ids
  const seen = {};
  for (const el of svg.querySelectorAll('[id]')) seen[el.id] = (seen[el.id] || 0) + 1;
  for (const [id, n] of Object.entries(seen)) if (n > 1) out.errors.push(`id "${id}" ${n} kez tanımlı (film.py ve url(#) yalnız ilkini görür)`);
  for (const el of svg.querySelectorAll('*')) for (const a of el.attributes) {
    const refs = [...a.value.matchAll(/url\(#([^)]+)\)/g)].map(m => m[1]);
    if ((a.name === 'href' || a.name === 'xlink:href') && a.value.startsWith('#')) refs.push(a.value.slice(1));
    for (const r of refs) if (!seen[r]) out.errors.push(`<${el.tagName} id="${el.id}"> ${a.name} → #${r} yok`);
  }
  // geometry in viewBox units
  const ctm = svg.getScreenCTM().inverse();
  const box = el => { let r; try { r = el.getBoundingClientRect(); } catch (e) { return null; }
    if (!r || (!r.width && !r.height)) return null;
    const p = svg.createSVGPoint(); p.x = r.left; p.y = r.top; const a = p.matrixTransform(ctm);
    p.x = r.right; p.y = r.bottom; const b = p.matrixTransform(ctm);
    return { x: a.x, y: a.y, w: b.x - a.x, h: b.y - a.y }; };
  const skip = el => el.closest('defs,clipPath,mask,pattern,symbol,marker,filter,linearGradient,radialGradient') || el.getAttribute('display') === 'none' || getComputedStyle(el).display === 'none';
  const named = [...svg.querySelectorAll('[id]')].filter(el => !skip(el) && el !== svg);
  const B = new Map(); for (const el of named) { const b = box(el); if (b) B.set(el, b); }
  const gapOf = (a, b) => Math.max(a.x - (b.x + b.w), b.x - (a.x + a.w), a.y - (b.y + b.h), b.y - (a.y + a.h));
  // 3. off-canvas
  for (const [el, b] of B) {
    const ix = Math.max(0, Math.min(b.x + b.w, vb[0] + vb[2]) - Math.max(b.x, vb[0])), iy = Math.max(0, Math.min(b.y + b.h, vb[1] + vb[3]) - Math.max(b.y, vb[1]));
    const area = b.w * b.h; if (area > 4 && ix * iy / area < 0.6 && el.parentNode === svg)
      out.warnings.push(`kadraj dışı: #${el.id} kutusunun %${Math.round(100 - 100 * ix * iy / area)}'i viewBox dışında (filmde kadraja girecekse sorun değil)`);
  }
  // 4. detached parts: element vs union of its siblings inside the same parent group
  for (const [el, b] of B) {
    const par = el.parentNode; if (!par || par === svg || !par.id) continue;
    const sibs = [...par.children].filter(k => k !== el && !skip(k)).map(box).filter(Boolean);
    if (!sibs.length) continue;
    const g = Math.min(...sibs.map(s => gapOf(b, s)));
    if (g > 2) out.warnings.push(`kopuk parça: #${el.id}, #${par.id} içindeki diğer parçalara ${g.toFixed(0)} px uzakta (kaymış koordinat? translate/pivot'u kontrol et)`);
  }
  // 5. tangents between sibling named groups
  const big = b => b.w * b.h > 0.35 * vb[2] * vb[3];            // sky/ground planes are not "figures"
  const groups = [...B.keys()].filter(el => el.tagName === 'g' && !big(B.get(el)));
  const tang = [];
  for (let i = 0; i < groups.length; i++) for (let j = i + 1; j < groups.length; j++) {
    const a = groups[i], b2 = groups[j];
    if (a.parentNode !== b2.parentNode || a.contains(b2) || b2.contains(a)) continue;
    const g = gapOf(B.get(a), B.get(b2));
    if (g > 0 && g < gap) tang.push([g, a.id, b2.id]);
  }
  tang.sort((x, y) => x[0] - y[0]);
  for (const [g, x, y] of tang.slice(0, 12)) out.warnings.push(`teğet: #${x} ile #${y} kutuları arası ${g.toFixed(1)} px — render'da yakına bak (--crop); değiyorsa örtüştür ya da ≥${gap} px aç`);
  if (tang.length > 12) out.info.push(`${tang.length - 12} teğet adayı daha var (--json ile hepsi)`);
  // 6. filter region vs blur
  for (const el of svg.querySelectorAll('[filter]')) {
    const m = /url\(#([^)]+)\)/.exec(el.getAttribute('filter')); if (!m) continue;
    const f = document.getElementById(m[1]); if (!f) continue;
    const blur = Math.max(0, ...[...f.querySelectorAll('feGaussianBlur')].map(g => parseFloat(g.getAttribute('stdDeviation')) || 0));
    const b = box(el); if (!b || !blur) continue;
    const padX = (f.getAttribute('x') ? -parseFloat(f.getAttribute('x')) / 100 : 0.1) * b.w;
    if (f.getAttribute('filterUnits') !== 'userSpaceOnUse' && padX < blur * 3)
      out.warnings.push(`filtre bölgesi küçük: #${m[1]} (stdDeviation ${blur}) #${el.id || el.tagName} kenarında kesilir; filtreye x="-50%" width="200%" ver`);
  }
  // 7. painter's order hint
  const top = [...svg.children].filter(k => k.id && !skip(k));
  const bgRe = /^(gok|gök|sky|bg|background|arka|zemin|ground|uzak|far)/i;
  top.forEach((k, i) => { if (bgRe.test(k.id) && i > 0 && top.slice(0, i).some(p => !bgRe.test(p.id) && /figur|karakter|char|hero|kahraman|on-|fg|fore/i.test(p.id)))
    out.info.push(`çizim sırası: arka plan katmanı #${k.id}, ön plan katmanlarından sonra yazılmış (SVG'de sonra yazılan üstte)`); });
  // 8. lip-sync mouth hygiene: warn about static opacity="0" on mouth/viseme layers
  for (const el of svg.querySelectorAll('[id]')) {
    if (/(agiz|mouth)/i.test(el.id) && (el.getAttribute('opacity') === '0' || el.style.opacity === '0'))
      out.warnings.push(`dudak katmanı: #${el.id} üzerinde statik opacity="0" var — gizlemek için style="display:none" kullan (viseme / lipsync ile çakışmasın)`);
  }
  out.count = { named: B.size, groups: groups.length };
  return out;
}
"""


TEXT_JS = r"""
() => {
  const out = [];
  for (const el of document.querySelectorAll('svg text')) {
    if (el.closest('defs,clipPath,mask,pattern,symbol')) continue;
    const cs = getComputedStyle(el); if (cs.display === 'none' || cs.visibility === 'hidden' || +cs.opacity === 0) continue;
    const r = el.getBoundingClientRect(); if (r.width < 2 || r.height < 2) continue;
    const m = /rgba?\(([^)]+)\)/.exec(cs.fill); if (!m) continue;
    const k = el.getScreenCTM() ? Math.hypot(el.getScreenCTM().a, el.getScreenCTM().b) : 1;
    out.push({ id: el.id || el.textContent.trim().slice(0, 24), fill: m[1].split(',').map(Number).slice(0, 3),
               size: parseFloat(cs.fontSize) * k, bold: (+cs.fontWeight || 400) >= 700,
               box: { x: Math.max(0, r.left), y: Math.max(0, r.top), width: r.width, height: r.height } });
  }
  document.querySelectorAll('svg text').forEach(e => e.style.visibility = 'hidden');
  return out;
}
"""


def lum(c):
    def ch(v):
        v /= 255
        return v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4
    r, g, b = (ch(x) for x in c[:3])
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def text_contrast(page):
    """WCAG kontrastı: metin rengi ↔ metnin altındaki render edilmiş zemin (metin gizlenerek ölçülür)."""
    import io
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return []
    items = page.evaluate(TEXT_JS)
    warns = []
    vw, vh = page.viewport_size["width"], page.viewport_size["height"]
    for it in items:
        bx = it["box"]
        w, h = min(bx["width"], vw - bx["x"]), min(bx["height"], vh - bx["y"])
        if w < 2 or h < 2:
            continue
        img = Image.open(io.BytesIO(page.screenshot(clip={"x": bx["x"], "y": bx["y"], "width": w, "height": h}))).convert("RGB")
        bg = ImageStat.Stat(img).median
        l1, l2 = lum(it["fill"]), lum(bg)
        ratio = (max(l1, l2) + 0.05) / (min(l1, l2) + 0.05)
        large = it["size"] >= 24 or (it["bold"] and it["size"] >= 18.66)
        need = 3.0 if large else 4.5
        if ratio < need:
            warns.append(f"kontrast: metin '{it['id']}' {ratio:.1f}:1 (WCAG AA için ≥{need}:1; "
                         f"{'büyük' if large else 'normal'} yazı) → zemini koyulaştır/aç, kontur (paint-order:stroke) ya da yarı saydam şerit ekle")
    return warns


def main():
    for s in (sys.stdout, sys.stderr):
        if hasattr(s, "reconfigure"):
            s.reconfigure(encoding="utf-8")
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("svg")
    ap.add_argument("--gap", type=float, default=12, help="teğet eşiği (px, varsayılan 12)")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    text = Path(a.svg).read_text(encoding="utf-8")
    import xml.etree.ElementTree as ET
    try:
        ET.fromstring(text)
    except ET.ParseError as e:
        print(f"HATA  XML ayrıştırılamadı: {e}")
        sys.exit(1)
    from playwright.sync_api import sync_playwright
    m = re.search(r'viewBox="[\d.\-]+[ ,]+[\d.\-]+[ ,]+([\d.]+)[ ,]+([\d.]+)"', text)
    w, h = (int(float(m.group(1))), int(float(m.group(2)))) if m else (1000, 1000)
    html = f"<!doctype html><html><body style='margin:0'>{text}</body></html>"
    with sync_playwright() as pw:
        b = None
        for opts in ({}, {"channel": "chrome"}, {"channel": "msedge"}):
            try:
                b = pw.chromium.launch(**opts)
                break
            except Exception:
                continue
        if not b:
            sys.exit("Chromium açılamadı (python -m playwright install chromium)")
        page = b.new_page(viewport={"width": min(w, 4000), "height": min(h, 4000)})
        page.set_content(html)
        page.evaluate("() => { const s = document.querySelector('svg'); s.setAttribute('width', innerWidth); s.setAttribute('height', innerHeight); }")
        res = page.evaluate(JS, a.gap)
        res["warnings"] += text_contrast(page)
        b.close()
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    else:
        for e in res["errors"]:
            print("HATA  ", e)
        for wmsg in res["warnings"]:
            print("UYARI ", wmsg)
        for i in res["info"]:
            print("BİLGİ ", i)
        c = res.get("count", {})
        print(f"{len(res['errors'])} hata, {len(res['warnings'])} uyarı · {c.get('named', 0)} id'li öğe tarandı")
    sys.exit(1 if res["errors"] else 0)


if __name__ == "__main__":
    main()
