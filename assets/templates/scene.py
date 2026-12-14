"""{{TITLE}} — sahne üreticisi (python scene.py -> scene.svg).

Kurallar (paint-ai):
- Palet en üstte sabit; tüm renkler buradan.
- Katmanlar <g id="..."> ile adlandırılır; hareket edecek her parça ayrı grup.
- Döneceği nokta (omuz, boyun, bel) grubun (0,0)'ı olacak şekilde translate(...) içinde çiz.
- Konuşan karakter: 6 şekilli viseme ağız (`viseme_mouth(cid, ...)`: `-agiz-rest/A/E/O/MBP/FV`, gizli şekiller `style="display:none"` — `opacity="0"` kullanma), ayrı kaşlar (`brows(cid, ...)`), gözler `<id>-goz`.
- Prosedürel öğeler sabit tohumla: aynı komut her seferinde aynı resmi üretir.
- Hazır yardımcılar scripts/svgkit.py'de (kayalık/tepe, selvi, çiçek, bulut, doku, çerçeve, kartuş).
  Kalabalıkta yalnız ana karakterlere tam rig (kol pivotu, -agiz, -goz) ver; figüranlara id'li grup yeter.

Araştırma notları (3–6 somut görsel detay + kaynak):
-
"""
import math
import random
import sys
from pathlib import Path

sys.path.insert(0, r"{{SKILL_DIR}}/scripts")
from svgkit import (stroke2, gopen, pivot, scallop, shrink, hill, cypress, flower, tuft, cloud,  # noqa: E402,F401
                    paper_filter, paper_overlay, frame, cartouche, viseme_mouth, brows)
import svgkit  # noqa: E402

random.seed(1)

W, H = {{WIDTH}}, {{HEIGHT}}
# --- Palet ------------------------------------------------------------------
OL = "#2b1a12"      # kontur
BG = "#f4e9cc"
SKY = "#d8e6f0"
GROUND = "#b3bd7a"
SKIN = "#f0cda4"
C1, C2, C3 = "#b8232b", "#22408f", "#2f6b3a"
svgkit.OL = OL


def character(cid, x, y, s=1.0, coat=C2, expr="neutral"):
    """Örnek figür (ayak ortası = 0,0; yukarı negatif). Kendi karakterlerin için kopyala ve değiştir."""
    g = f'<g id="{cid}" data-actor="1" data-box="-60 -336 60 0" data-head="0.21" transform="translate({x},{y}) scale({s})">'
    g += f'<path d="M-40,-260 Q-52,-130 -60,-8 Q0,4 60,-8 Q52,-130 40,-260 Q0,-272 -40,-260Z" fill="{coat}" stroke="{OL}" stroke-width="2"/>'
    g += f'<g id="{cid}-bas" transform="translate(0,-266)"><g transform="translate(0,266)">'
    g += f'<ellipse cx="0" cy="-300" rx="28" ry="34" fill="{SKIN}" stroke="{OL}" stroke-width="2"/>'
    g += f'<g id="{cid}-goz"><circle cx="-10" cy="-304" r="2.6" fill="{OL}"/><circle cx="10" cy="-304" r="2.6" fill="{OL}"/></g>'
    g += brows(cid, 0, -313, span=26, color=OL, expr=expr)
    g += viseme_mouth(cid, 0, -284, s=0.9, ol=OL, expr=expr)
    g += '</g></g>'
    # kol: omuz pivotu (0,0)
    g += f'<g id="{cid}-kol" transform="translate(-38,-250)">' + stroke2("M0,0 Q-30,60 -20,120", coat, 24) + "</g>"
    return g + "</g>"


def build():
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">']
    o.append(f"<defs>{paper_filter()}</defs>")
    o.append(f'<g id="gok"><rect width="{W}" height="{H}" fill="{SKY}"/></g>')
    o.append(f'<g id="zemin"><rect y="{H * 0.62:.0f}" width="{W}" height="{H * 0.38:.0f}" fill="{GROUND}"/></g>')
    o.append(character("kahraman", W * 0.5, H * 0.92, 1.0))
    o.append(paper_overlay(W, H))
    # Çerçeve/kartuş isteğe bağlı (minyatür, kitap sayfası):
    # o.append(frame(40, 40, W - 40, H - 40)); o.append(cartouche(W / 2, 60, "{{TITLE}}"))
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    out = Path(__file__).with_name("scene.svg")
    out.write_text(build(), encoding="utf-8")
    print(out)
