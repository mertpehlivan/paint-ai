"""paint-ai SVG yardımcıları — sahne üreticilerinde (scene.py) kopyalamak yerine içe aktar.

    import sys; sys.path.insert(0, r"<SKILL_DIR>/scripts")
    from svgkit import *

Hepsi SVG metni (str) döndürür. Renk verilmezse OL (kontur) kullanılır; OL'yi
`svgkit.OL = "#..."` ile değiştirebilirsin. Rastgelelik `random` modülünden gelir:
üreticinin başında `random.seed(n)` çağır, aynı komut aynı resmi versin.

İçerik
  stroke2      konturlu uzuv/çizgi (kalın koyu + ince renkli)
  gopen        figür grubu: taban (0,0), ölçek, yön (f=-1 aynalar — 180° kuralına dikkat)
  scallop      dalgalı kenarlı kapalı şekil (minyatür "sünger kaya", bulut, ağaç tacı)
  shrink, hill iç içe küçülen açık tonlu kayalık/tepe
  cypress, flower, tuft, cloud   minyatür bitki ve gök öğeleri
  paper_filter, paper_overlay    kâğıt/grain dokusu (feTurbulence, multiply)
  frame        cetvelli çok çizgili çerçeve (minyatür, kitap sayfası)
  cartouche    yazı kartuşu (başlık levhası)
  pivot        döner parça grubu: pivot noktası grubun (0,0)'ı
  viseme_mouth 6 şekilli viseme ağız seti ({id}-agiz-rest/A/E/O/MBP/FV) — film.py dudak senkronu için
  brows        ayrı sol/sağ kaş grubu ({id}-kas, -kas-l, -kas-r) — yukarı/aşağı ve eğim animasyonu için
"""
import math
import random

OL = "#2b1a12"


def stroke2(d, color, w, ol_extra=4, cap="round", ol=None):
    """Konturlu uzuv: aynı path önce koyu ve kalın (w+ol_extra), sonra renkli ve ince (w)."""
    ol = ol or OL
    return (f'<path d="{d}" fill="none" stroke="{ol}" stroke-width="{w + ol_extra}" stroke-linecap="{cap}" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round"/>')


def gopen(gid, x, y, s=1.0, f=1):
    """Figür grubunu aç (kapatmayı unutma: '</g>'). Taban (0,0); f=1 sağa, f=-1 sola bakar."""
    return f'<g id="{gid}" transform="translate({x:.1f},{y:.1f}) scale({s * f:.3f},{s:.3f})">'


def pivot(gid, px, py, inner, rotate=0):
    """Döner parça: `inner` pivot (0,0)'a göre çizilmiş olmalı; film.py rotate'i bu gruba uygular."""
    r = f" rotate({rotate})" if rotate else ""
    return f'<g id="{gid}" transform="translate({px:.1f},{py:.1f}){r}">{inner}</g>'


def scallop(poly, seg=28, bump=9, flat_below=None):
    """Çokgen kenarlarını dışa doğru dalgalandırır. `flat_below`: bu y'nin altındaki kenarlar düz kalır
    (tepenin zemine oturan tabanı için). Tuvalden bağımsızdır; eşiği sen ver."""
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    d = f"M{poly[0][0]:.1f},{poly[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        n = max(1, int(math.hypot(x2 - x1, y2 - y1) / seg))
        flat = flat_below is not None and y1 >= flat_below and y2 >= flat_below
        for i in range(n):
            ax, ay = x1 + (x2 - x1) * i / n, y1 + (y2 - y1) * i / n
            bx, by = x1 + (x2 - x1) * (i + 1) / n, y1 + (y2 - y1) * (i + 1) / n
            mx, my = (ax + bx) / 2, (ay + by) / 2
            nx, ny = -(by - ay), (bx - ax)
            nl = math.hypot(nx, ny) or 1
            nx, ny = nx / nl, ny / nl
            if (mx - cx) * nx + (my - cy) * ny < 0:
                nx, ny = -nx, -ny
            b = 0 if flat else bump * random.uniform(0.6, 1.4)
            d += f" Q{mx + nx * b * 2:.1f},{my + ny * b * 2:.1f} {bx:.1f},{by:.1f}"
    return d + "Z"


def shrink(poly, k, ax, ay):
    """Çokgeni (ax, ay) çapasına doğru k oranında küçült."""
    return [(ax + (x - ax) * k, ay + (y - ay) * k) for x, y in poly]


def hill(poly, fill, light, ol=None, sw=1.6):
    """Minyatür tepesi: dalgalı dış şekil + %78 açık ton + %50 koyu ton, taban düz."""
    ol = ol or OL
    ax = sum(p[0] for p in poly) / len(poly)
    ay = max(p[1] for p in poly)
    return (f'<path d="{scallop(poly, flat_below=ay)}" fill="{fill}" stroke="{ol}" stroke-width="{sw}"/>'
            f'<path d="{scallop(shrink(poly, 0.78, ax, ay), 22, 6, ay)}" fill="{light}" opacity="0.85"/>'
            f'<path d="{scallop(shrink(poly, 0.5, ax, ay), 18, 5, ay)}" fill="{fill}" opacity="0.55"/>')


def cypress(x, ybase, h, w=20, fill="#2c5634", vein="#4d7a4a", ol=None):
    ol = ol or OL
    return (f'<path d="M{x},{ybase} Q{x - w},{ybase - h * 0.45} {x},{ybase - h} '
            f'Q{x + w},{ybase - h * 0.45} {x},{ybase}Z" fill="{fill}" stroke="{ol}" stroke-width="1.4"/>'
            f'<path d="M{x},{ybase - 6} L{x},{ybase - h + 14}" stroke="{vein}" stroke-width="1.2"/>')


def flower(x, y, colors=("#c0262d", "#f7f3ea", "#3b5fae", "#e7b33c", "#f7f3ea"), stem="#4e6b2e"):
    c = random.choice(colors)
    s = f'<path d="M{x:.1f},{y:.1f} q-1,-7 0,-12" stroke="{stem}" stroke-width="1.3" fill="none"/>'
    for k in range(5):
        a = k * 1.2566
        s += f'<circle cx="{x + math.cos(a) * 3:.1f}" cy="{y - 13 + math.sin(a) * 3:.1f}" r="2.3" fill="{c}"/>'
    return s + f'<circle cx="{x:.1f}" cy="{y - 13:.1f}" r="1.3" fill="#e7b33c"/>'


def tuft(x, y, color="#5f7a34"):
    return (f'<path d="M{x - 6:.1f},{y:.1f} q2,-9 -2,-14 M{x:.1f},{y:.1f} q0,-10 1,-16 M{x + 6:.1f},{y:.1f} q-1,-9 3,-13" '
            f'stroke="{color}" stroke-width="1.4" fill="none" stroke-linecap="round"/>')


def cloud(cx, cy, s=1.0, fill="#f8f0d8", stroke="#c99a2e"):
    """Minyatür/Çin etkili kıvrık bulut (çi bulutu)."""
    return (f'<path transform="translate({cx},{cy}) scale({s})" d="M-60,0 q15,-22 35,-8 q12,-24 38,-6 q22,-18 40,4 '
            f'q-20,16 -40,4 q-20,16 -38,0 q-20,14 -35,6Z" fill="{fill}" stroke="{stroke}" stroke-width="2"/>')


def paper_filter(fid="kagit", freq=0.85, seed=11, tint=(0.35, 0.25, 0.10), alpha=0.55):
    """<defs> içine koy. Kâğıt lifi/grain dokusu."""
    r, g, b = tint
    return (f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
            f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="2" seed="{seed}"/>'
            f'<feColorMatrix values="0 0 0 0 {r}  0 0 0 0 {g}  0 0 0 0 {b}  0 0 0 {alpha} 0"/></filter>')


def paper_overlay(w, h, fid="kagit", opacity=0.16):
    """Tüm resmin üstüne (çerçeveden önce) multiply doku katmanı. Filmde sahneyle birlikte hareket eder."""
    return f'<rect id="doku" width="{w}" height="{h}" filter="url(#{fid})" opacity="{opacity}" style="mix-blend-mode:multiply"/>'


def frame(x0, y0, x1, y1, rules=(("#c99a2e", 8, 0), ("#22408f", 2.5, 10), ("#b8232b", 1.5, 15), ("#c99a2e", 1.5, 34)),
          gid="cerceve"):
    """Cetvelli çerçeve. rules: (renk, kalınlık, dışa doğru uzaklık) listesi; varsayılan minyatür cetveli."""
    o = [f'<g id="{gid}" fill="none">']
    for color, sw, off in rules:
        o.append(f'<rect x="{x0 - off}" y="{y0 - off}" width="{x1 - x0 + 2 * off}" height="{y1 - y0 + 2 * off}" '
                 f'stroke="{color}" stroke-width="{sw}"/>')
    return "".join(o) + "</g>"


def cartouche(cx, y, text, w=None, h=62, size=34, fill="#22408f", border="#c99a2e", ink="#e6c66a",
              font="Georgia, 'Times New Roman', serif", italic=True, gid="kartus"):
    """Başlık levhası; genişlik verilmezse metin uzunluğundan tahmin edilir."""
    w = w or max(160, int(len(text) * size * 0.52 + 60))
    style = ' font-style="italic"' if italic else ""
    return (f'<g id="{gid}"><rect x="{cx - w / 2:.0f}" y="{y}" width="{w}" height="{h}" rx="6" fill="{fill}" '
            f'stroke="{border}" stroke-width="4"/><text x="{cx}" y="{y + h * 0.69:.0f}" text-anchor="middle" '
            f'font-family="{font}"{style} font-size="{size}" fill="{ink}">{text}</text></g>')


def viseme_mouth(cid, cx, cy, s=1.0, lip="#a04842", dark="#4a1410", teeth="#f0e8da", tongue="#b04c46",
                 ol=None, expr="neutral"):
    """6 şekilli viseme ağız grubu ({cid}-agiz-rest/A/E/O/MBP/FV).

    Merkezi (cx, cy) noktasına oturur; rest dışındaki şekiller style="display:none" ile gizlidir
    (opacity="0" kullanma). expr: neutral|smile|sad|worried|stern|angry|surprised.
    """
    ol = ol or OL
    cd = {"smile": -3.2, "happy": -4.0, "sad": 3.2, "worried": 2.2, "stern": 1.6, "angry": 2.8}.get(expr, 0.5)
    o = [f'<g id="{cid}-agiz" transform="translate({cx:.1f},{cy:.1f}) scale({s:.3f})">']
    # rest (ifade duygusunu taşır)
    if expr in ("surprised", "fear"):
        rest = (f'<ellipse cx="0" cy="1" rx="5.5" ry="6.2" fill="{dark}" stroke="{ol}" stroke-width="1.4"/>'
                f'<ellipse cx="0" cy="1" rx="6.6" ry="7.2" fill="none" stroke="{lip}" stroke-width="1.6" opacity="0.8"/>')
    elif expr == "happy":
        rest = (f'<path d="M-10,-1 Q0,9 10,-1 Q0,2 -10,-1 Z" fill="{dark}" stroke="{ol}" stroke-width="1.3"/>'
                f'<path d="M-8,0 Q0,3 8,0 L7,2.4 Q0,4 -7,2.4 Z" fill="{teeth}"/>')
    else:
        rest = f'<path d="M-9,{cd:.1f} Q0,{cd * -0.4 + 1.2:.1f} 9,{cd:.1f}" fill="none" stroke="{ol}" stroke-width="2" stroke-linecap="round"/>'
    shapes = {
        "rest": rest,
        "A": (f'<path d="M-10,-2 Q0,-4 10,-2 Q9,10 0,11 Q-9,10 -10,-2 Z" fill="{dark}" stroke="{ol}" stroke-width="1.4"/>'
              f'<path d="M-7.5,-2 Q0,-3 7.5,-2 L6.8,1.2 Q0,1.8 -6.8,1.2 Z" fill="{teeth}"/>'
              f'<ellipse cx="0" cy="7.2" rx="5.2" ry="2.6" fill="{tongue}"/>'),
        "E": (f'<path d="M-11,-1.5 Q0,-3 11,-1.5 Q10,6 0,6.5 Q-10,6 -11,-1.5 Z" fill="{dark}" stroke="{ol}" stroke-width="1.4"/>'
              f'<path d="M-8.5,-1.5 Q0,-2.2 8.5,-1.5 L8,1.2 Q0,1.6 -8,1.2 Z" fill="{teeth}"/>'
              f'<path d="M-7,4.8 Q0,5.2 7,4.8 L6.5,3.2 Q0,3.6 -6.5,3.2 Z" fill="{teeth}" opacity="0.85"/>'),
        "O": (f'<ellipse cx="0" cy="2.5" rx="6.2" ry="7.8" fill="{dark}" stroke="{lip}" stroke-width="2.2"/>'
              f'<ellipse cx="0" cy="2.5" rx="6.2" ry="7.8" fill="none" stroke="{ol}" stroke-width="1.2"/>'
              f'<path d="M-3.8,-3.5 Q0,-4.2 3.8,-3.5 L3.4,-1.6 Q0,-1.2 -3.4,-1.6 Z" fill="{teeth}"/>'),
        "MBP": (f'<path d="M-9.5,0.5 Q0,-0.8 9.5,0.5" fill="none" stroke="{lip}" stroke-width="3.2" stroke-linecap="round"/>'
                f'<path d="M-9.5,0.5 Q0,1.2 9.5,0.5" fill="none" stroke="{ol}" stroke-width="1.8" stroke-linecap="round"/>'),
        "FV": (f'<path d="M-9.5,-1 Q0,-2 9.5,-1 Q8,4 0,4.2 Q-8,4 -9.5,-1 Z" fill="{dark}" stroke="{ol}" stroke-width="1.3"/>'
               f'<path d="M-7.5,-1 L7.5,-1 L6.8,2.2 L-6.8,2.2 Z" fill="{teeth}"/>'
               f'<path d="M-8.5,2.4 Q0,4.8 8.5,2.4" fill="none" stroke="{lip}" stroke-width="2.2" stroke-linecap="round"/>'),
    }
    for k, body in shapes.items():
        st = '' if k == "rest" else ' style="display:none"'
        o.append(f'<g id="{cid}-agiz-{k}"{st}>{body}</g>')
    o.append("</g>")
    return "".join(o)


def brows(cid, cx, cy, span=26, w=2.4, color=None, expr="neutral"):
    """Ayrı sol/sağ pivotlu kaşlar ({cid}-kas, {cid}-kas-l, {cid}-kas-r); rotate ile kızgın/üzgün eğim verilebilir."""
    col = color or OL
    half = span / 2
    bw = span * 0.36
    tilt = {"angry": 15, "stern": 10, "sad": -13, "worried": -15, "fear": -10}.get(expr, 0)
    dy = {"surprised": -3.5, "fear": -2.5, "angry": 1.5, "stern": 1.0}.get(expr, 0.0)
    l_rot = f" rotate({tilt})" if tilt else ""
    r_rot = f" rotate({-tilt})" if tilt else ""
    return (f'<g id="{cid}-kas" transform="translate({cx:.1f},{cy + dy:.1f})">'
            f'<g id="{cid}-kas-l" transform="translate({-half * 0.65:.1f},0){l_rot}">'
            f'<path d="M{-bw * 0.55:.1f},0.6 Q0,-2.2 {bw * 0.55:.1f},0.2" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/></g>'
            f'<g id="{cid}-kas-r" transform="translate({half * 0.65:.1f},0){r_rot}">'
            f'<path d="M{-bw * 0.55:.1f},0.2 Q0,-2.2 {bw * 0.55:.1f},0.6" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/></g></g>')


__all__ = ["OL", "stroke2", "gopen", "pivot", "scallop", "shrink", "hill", "cypress", "flower", "tuft", "cloud",
           "paper_filter", "paper_overlay", "frame", "cartouche", "viseme_mouth", "brows", "math", "random"]
