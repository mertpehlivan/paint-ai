"""Devşirme sahnesi — Osmanlı minyatürü üslubunda SVG üretir.

python devsirme.py  ->  devsirme.svg
Prosedürel kısımlar (kayalıklar, çiçekler) sabit tohumla üretilir; figürler elle çizilmiştir.
Katmanlar <g id="..."> ile adlandırılmıştır, film.py ile canlandırılabilir.
"""
import math
import random
from pathlib import Path

random.seed(1558)  # Süleymanname'deki devşirme minyatürünün yılı

# --- Palet -------------------------------------------------------------
OL = "#2b1a12"        # kontur
PAPER = "#f4e9cc"
GOLD = "#c99a2e"
GOLD_L = "#e6c66a"
RED = "#b8232b"
RED_D = "#7d141a"
LAPIS = "#22408f"
LAPIS_D = "#162b63"
GREEN = "#2f6b3a"
SKIN = "#f0cda4"
WHITE = "#f7f3ea"
GROUND = "#b3bd7a"

W, H = 1000, 1300
X0, Y0, X1, Y1 = 80, 80, 920, 1220  # resim alanı


def stroke2(d, color, w, ol_extra=4, cap="round"):
    """Kalın koyu çizgi + üstüne renkli ince çizgi = konturlu kol/bacak."""
    return (f'<path d="{d}" fill="none" stroke="{OL}" stroke-width="{w + ol_extra}" stroke-linecap="{cap}" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" stroke-linecap="{cap}" stroke-linejoin="round"/>')


# --- Prosedürel kayalık ("sünger" tepeler) ---------------------------------
def scallop(poly, seg=28, bump=9):
    cx = sum(p[0] for p in poly) / len(poly)
    cy = sum(p[1] for p in poly) / len(poly)
    d = f"M{poly[0][0]:.1f},{poly[0][1]:.1f}"
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        L = math.hypot(x2 - x1, y2 - y1)
        n = max(1, int(L / seg))
        flat = y1 > 600 and y2 > 600  # alt kenar düz kalsın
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
    return [(ax + (x - ax) * k, ay + (y - ay) * k) for x, y in poly]


def hill(poly, fill, light):
    ax = sum(p[0] for p in poly) / len(poly)
    ay = max(p[1] for p in poly)
    out = f'<path d="{scallop(poly)}" fill="{fill}" stroke="{OL}" stroke-width="1.6"/>'
    out += f'<path d="{scallop(shrink(poly, 0.78, ax, ay), 22, 6)}" fill="{light}" opacity="0.85"/>'
    out += f'<path d="{scallop(shrink(poly, 0.5, ax, ay), 18, 5)}" fill="{fill}" opacity="0.55"/>'
    return out


def cypress(x, ybase, h, w=22):
    return (f'<path d="M{x},{ybase} Q{x - w},{ybase - h * 0.45} {x},{ybase - h} '
            f'Q{x + w},{ybase - h * 0.45} {x},{ybase}Z" fill="#2c5634" stroke="{OL}" stroke-width="1.4"/>'
            f'<path d="M{x},{ybase - 6} L{x},{ybase - h + 14}" stroke="#4d7a4a" stroke-width="1.2"/>')


def blossom_tree(x, ybase):
    s = f'<path d="M{x - 5},{ybase} Q{x - 2},{ybase - 60} {x - 12},{ybase - 100} M{x + 4},{ybase} Q{x + 6},{ybase - 50} {x + 18},{ybase - 95}" stroke="#6b4426" stroke-width="7" fill="none" stroke-linecap="round"/>'
    s += f'<ellipse cx="{x}" cy="{ybase - 120}" rx="58" ry="46" fill="#5f8a4c" stroke="{OL}" stroke-width="1.4"/>'
    for _ in range(45):
        a, r = random.uniform(0, 6.28), random.uniform(0, 1) ** 0.5
        s += f'<circle cx="{x + math.cos(a) * 50 * r:.1f}" cy="{ybase - 120 + math.sin(a) * 38 * r:.1f}" r="3.2" fill="{random.choice(["#f6d6de", "#fbeef0", "#e9a9b8"])}"/>'
    return s


def flower(x, y):
    c = random.choice(["#c0262d", "#f7f3ea", "#3b5fae", "#e7b33c"])
    s = f'<path d="M{x},{y} q-1,-8 0,-14" stroke="#4e6b2e" stroke-width="1.3" fill="none"/>'
    for k in range(5):
        a = k * 1.2566
        s += f'<circle cx="{x + math.cos(a) * 3:.1f}" cy="{y - 15 + math.sin(a) * 3:.1f}" r="2.4" fill="{c}"/>'
    return s + f'<circle cx="{x}" cy="{y - 15}" r="1.4" fill="#e7b33c"/>'


def tuft(x, y):
    return (f'<path d="M{x - 6},{y} q2,-9 -2,-14 M{x},{y} q0,-10 1,-16 M{x + 6},{y} q-1,-9 3,-13" '
            f'stroke="#6f8a3e" stroke-width="1.4" fill="none" stroke-linecap="round"/>')


# --- Figürler ------------------------------------------------------------
def boy(pid, x, y, s=1.0, hair="#5a3a22", bundle=False):
    g = f'<g id="{pid}" transform="translate({x},{y}) scale({s})">'
    g += f'<ellipse cx="-13" cy="-5" rx="13" ry="6" fill="#3b2418"/><ellipse cx="15" cy="-5" rx="13" ry="6" fill="#3b2418"/>'
    g += (f'<path d="M-20,-232 Q-40,-228 -44,-205 Q-52,-110 -58,-14 Q0,-4 58,-14 Q52,-110 44,-205 Q40,-228 20,-232 Q0,-226 -20,-232Z" '
          f'fill="{RED}" stroke="{OL}" stroke-width="2"/>')
    g += f'<path d="M-14,-140 Q-20,-80 -24,-14 M12,-140 Q16,-80 18,-12 M-2,-136 Q-2,-80 -2,-10" stroke="{RED_D}" fill="none" stroke-width="1.5"/>'
    g += f'<path d="M-47,-152 Q0,-142 47,-152 L48,-140 Q0,-130 -48,-140Z" fill="#e9d6a0" stroke="{OL}" stroke-width="1.2"/>'
    g += stroke2("M-40,-214 Q-52,-172 -12,-156", RED, 19)
    g += stroke2("M40,-214 Q52,-172 12,-156", RED, 19)
    g += f'<circle cx="0" cy="-157" r="10" fill="{SKIN}" stroke="{OL}" stroke-width="1.4"/>'
    if bundle:
        g += f'<path d="M-22,-150 Q0,-178 24,-150 Q26,-120 0,-118 Q-26,-120 -22,-150Z" fill="#ece2c6" stroke="{OL}" stroke-width="1.4"/>'
        g += f'<path d="M-6,-168 l6,-10 l6,10" stroke="{OL}" fill="none" stroke-width="1.4"/>'
    g += f'<path d="M-16,-231 Q0,-219 16,-231" stroke="{WHITE}" stroke-width="4" fill="none"/>'
    g += f'<rect x="-8" y="-248" width="16" height="18" fill="{SKIN}"/>'
    g += f'<ellipse cx="2" cy="-268" rx="23" ry="27" fill="{SKIN}" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<path d="M-21,-266 Q-25,-296 2,-298 Q26,-296 25,-272 Q14,-284 -4,-282 Q-14,-280 -21,-266Z" fill="{hair}"/>'
    g += f'<path d="M-23,-283 Q-18,-318 6,-322 Q27,-312 26,-283 Q2,-292 -23,-283Z" fill="#a51f26" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<ellipse cx="-20" cy="-265" rx="4" ry="6" fill="{SKIN}" stroke="{OL}" stroke-width="1.1"/>'
    g += f'<g id="{pid}-goz"><circle cx="8" cy="-266" r="2.1" fill="{OL}"/><circle cx="19" cy="-266" r="2.1" fill="{OL}"/></g>'
    g += f'<path d="M2,-273 q5,-3 10,-1 M15,-273 q4,-2 8,0" stroke="{OL}" stroke-width="1.6" fill="none"/>'
    g += f'<path d="M15,-262 q3,5 -1,7" stroke="{OL}" stroke-width="1.2" fill="none"/>'
    g += f'<path d="M8,-249 q4,-2 8,0" stroke="{RED_D}" stroke-width="1.6" fill="none"/>'
    return g + "</g>"


def janissary(pid, x, y, s=1.0, teber=False):
    g = f'<g id="{pid}" transform="translate({x},{y}) scale({s})">'
    # yatırma (börkün arkaya sarkan kısmı) — gövdenin arkasında
    g += (f'<path d="M6,-592 Q46,-574 50,-482 Q54,-400 48,-318 Q40,-310 32,-318 Q38,-420 16,-518Z" '
          f'fill="{WHITE}" stroke="{OL}" stroke-width="2"/>')
    g += f'<path d="M24,-540 Q42,-470 40,-334" stroke="#cfc6b2" stroke-width="2" fill="none"/>'
    # çizmeler
    g += f'<path d="M8,-100 L32,-100 L34,-12 Q36,0 20,0 L-6,0 Q-16,-3 -8,-11 L8,-14Z" fill="#d4a12a" stroke="{OL}" stroke-width="2"/>'
    g += f'<path d="M-34,-100 L-10,-100 L-10,-12 Q-10,0 -24,0 L-56,0 Q-66,-4 -55,-11 L-34,-14Z" fill="#d4a12a" stroke="{OL}" stroke-width="2"/>'
    # iç entari (al)
    g += f'<path d="M-40,-262 L40,-262 L44,-70 Q0,-62 -44,-70Z" fill="{RED}" stroke="{OL}" stroke-width="1.6"/>'
    # dolama (lacivert kaftan)
    g += (f'<path d="M-58,-402 Q-68,-330 -50,-262 L-102,-40 Q-80,-30 -60,-38 L-28,-255 L28,-255 L60,-38 Q80,-30 102,-40 '
          f'L50,-262 Q68,-330 58,-402 Q30,-416 0,-414 Q-30,-416 -58,-402Z" fill="{LAPIS}" stroke="{OL}" stroke-width="2"/>')
    g += f'<path d="M50,-262 L102,-40 Q88,-34 76,-36 L44,-250Z" fill="{LAPIS_D}" opacity="0.6"/>'
    g += f'<path d="M-28,-255 L-60,-38 M28,-255 L60,-38" stroke="{GOLD}" stroke-width="3"/>'
    g += f'<path d="M-70,-120 Q-60,-150 -40,-140 M70,-130 Q60,-160 44,-148" stroke="#30509f" stroke-width="2" fill="none"/>'
    g += f'<path d="M-17,-411 L0,-352 L17,-411Z" fill="{RED}" stroke="{OL}" stroke-width="1.4"/>'
    for yy in (-338, -318, -298):
        g += f'<path d="M-16,{yy} L16,{yy}" stroke="{GOLD_L}" stroke-width="3.5" stroke-linecap="round"/><circle cx="0" cy="{yy}" r="3" fill="{GOLD}"/>'
    # kuşak
    g += f'<path d="M-53,-282 Q0,-270 53,-282 L55,-246 Q0,-235 -55,-246Z" fill="url(#kusak)" stroke="{OL}" stroke-width="1.8"/>'
    g += f'<path d="M-44,-250 L-58,-186 L-40,-184 L-32,-248Z" fill="url(#kusak)" stroke="{OL}" stroke-width="1.5"/>'
    # yatağan
    g += f'<path d="M18,-244 Q32,-200 42,-150" stroke="#3b2418" stroke-width="10" stroke-linecap="round" fill="none"/>'
    g += f'<circle cx="42" cy="-150" r="5" fill="{GOLD}"/>'
    g += f'<path d="M14,-258 L2,-302" stroke="{OL}" stroke-width="11" stroke-linecap="round"/><path d="M14,-258 L2,-302" stroke="#efe4c8" stroke-width="8" stroke-linecap="round"/>'
    g += f'<path d="M2,-302 l-11,-7 M2,-302 l3,-13" stroke="#efe4c8" stroke-width="6" stroke-linecap="round"/>'
    # geri kol (ele yatağan kabzasına)
    g += stroke2("M50,-392 Q88,-330 30,-272", LAPIS, 28)
    g += f'<path d="M38,-282 L28,-272" stroke="{RED}" stroke-width="26"/>'
    g += f'<circle cx="22" cy="-268" r="11" fill="{SKIN}" stroke="{OL}" stroke-width="1.5"/>'
    if teber:
        g += f'<path d="M26,-640 L26,-2" stroke="#6b4426" stroke-width="6"/>'
        g += f'<path d="M26,-640 Q60,-628 66,-592 Q44,-600 26,-596Z M26,-652 l0,-20" fill="#c9c9c9" stroke="{OL}" stroke-width="2"/>'
        g += f'<circle cx="22" cy="-268" r="11" fill="{SKIN}" stroke="{OL}" stroke-width="1.5"/>'
    # boyun + baş
    g += f'<rect x="-13" y="-428" width="22" height="24" fill="{SKIN}"/>'
    g += f'<ellipse cx="-4" cy="-452" rx="27" ry="33" fill="{SKIN}" stroke="{OL}" stroke-width="2"/>'
    g += f'<ellipse cx="21" cy="-448" rx="5" ry="8" fill="{SKIN}" stroke="{OL}" stroke-width="1.4"/>'
    g += f'<circle cx="-16" cy="-438" r="7" fill="#e79c86" opacity="0.35"/>'
    g += f'<g id="{pid}-goz"><path d="M-27,-456 q5,-4 10,0 q-5,3 -10,0Z M-8,-456 q6,-4 12,0 q-6,3 -12,0Z" fill="#fff" stroke="{OL}" stroke-width="1.2"/>'
    g += f'<circle cx="-23" cy="-456" r="2.3" fill="{OL}"/><circle cx="-4" cy="-456" r="2.3" fill="{OL}"/></g>'
    g += f'<path d="M-30,-464 q7,-6 14,-2 M-9,-465 q8,-5 15,-1" stroke="{OL}" stroke-width="3" fill="none" stroke-linecap="round"/>'
    g += f'<path d="M-12,-452 q-7,10 1,12" stroke="{OL}" stroke-width="1.6" fill="none"/>'
    g += (f'<path d="M-36,-421 Q-32,-434 -12,-433 Q8,-436 16,-423 Q4,-428 -10,-427 Q-24,-427 -36,-421Z" '
          f'fill="#1d120c"/>')
    g += f'<path id="{pid}-agiz-kapali" d="M-16,-418 q5,2 10,0" stroke="{RED_D}" stroke-width="1.8" fill="none"/>'
    g += f'<ellipse id="{pid}-agiz" cx="-11" cy="-416" rx="5" ry="4" fill="#5a1a14" stroke="{OL}" stroke-width="1" opacity="0"/>'
    # börk
    g += (f'<path d="M-30,-470 Q-35,-540 -16,-597 Q4,-614 20,-594 Q33,-540 28,-470 Q-4,-480 -30,-470Z" '
          f'fill="{WHITE}" stroke="{OL}" stroke-width="2"/>')
    g += f'<path d="M14,-590 Q30,-540 26,-478" stroke="#d6cfbf" stroke-width="5" fill="none"/>'
    g += f'<path d="M-32,-473 Q-4,-483 29,-473 L29,-459 Q-4,-469 -32,-459Z" fill="{GOLD}" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<path d="M-21,-476 L-15,-536 L-6,-536 L-8,-476Z" fill="{GOLD_L}" stroke="{OL}" stroke-width="1.4"/>'
    g += f'<circle cx="-11" cy="-506" r="3.5" fill="{RED}" stroke="{OL}" stroke-width="0.8"/>'
    # ön kol: işaret eden — ayrı grup (omuz pivotu 0,0'da), canlandırmak için
    g += f'<g id="{pid}-kol" transform="translate(-52,-392) rotate(16)">'
    g += stroke2("M0,0 Q-50,28 -98,38", LAPIS, 28)
    g += f'<path d="M-86,37 L-100,39" stroke="{RED}" stroke-width="27"/>'
    g += (f'<path d="M-100,28 Q-118,24 -146,30 Q-149,36 -136,38 L-120,39 Q-126,48 -114,52 Q-102,52 -98,46Z" '
          f'fill="{SKIN}" stroke="{OL}" stroke-width="1.6"/>')
    g += "</g>"
    return g + "</g>"


def scribe(x, y):
    g = f'<g id="katip" transform="translate({x},{y})">'
    g += f'<path d="M-82,-10 Q-74,-52 -20,-62 Q32,-64 72,-42 Q88,-20 78,-6 Q0,6 -82,-10Z" fill="{GREEN}" stroke="{OL}" stroke-width="2"/>'
    g += f'<path d="M-36,-172 Q-50,-110 -52,-55 L52,-50 Q48,-110 36,-172 Q0,-182 -36,-172Z" fill="{GREEN}" stroke="{OL}" stroke-width="2"/>'
    g += f'<path d="M0,-176 L0,-56" stroke="{GOLD}" stroke-width="2.5"/>'
    g += f'<path d="M-40,-60 Q0,-48 44,-56" stroke="#1f4a28" stroke-width="2" fill="none"/>'
    # defter (sicil)
    g += stroke2("M32,-160 Q40,-110 -14,-80", GREEN, 22)
    g += f'<path d="M-100,-80 L-62,-92 L-24,-80 L-24,-64 L-62,-76 L-100,-64Z" fill="#fbf6e9" stroke="{OL}" stroke-width="1.6"/>'
    for i in range(4):
        g += f'<path d="M-95,{-76 + i * 3.5} L-66,{-86 + i * 3.5} M-58,{-86 + i * 3.5} L-29,{-76 + i * 3.5}" stroke="#555" stroke-width="0.8"/>'
    g += f'<circle cx="-16" cy="-80" r="9" fill="{SKIN}" stroke="{OL}" stroke-width="1.4"/>'
    # yazan el + kalem
    g += f'<g id="katip-el">'
    g += stroke2("M-30,-160 Q-62,-128 -58,-96", GREEN, 20)
    g += f'<path d="M-62,-94 L-80,-78" stroke="#6b4426" stroke-width="3" stroke-linecap="round"/>'
    g += f'<circle cx="-58" cy="-94" r="9" fill="{SKIN}" stroke="{OL}" stroke-width="1.4"/>'
    g += "</g>"
    # baş
    g += f'<ellipse cx="-4" cy="-196" rx="22" ry="27" fill="{SKIN}" stroke="{OL}" stroke-width="1.8"/>'
    g += f'<path d="M-25,-192 Q-28,-160 -8,-150 Q14,-158 17,-190 Q-4,-176 -25,-192Z" fill="#4a2f1d" stroke="{OL}" stroke-width="1"/>'
    g += f'<path d="M-20,-199 q4,3 8,0 M-6,-199 q4,3 8,0" stroke="{OL}" stroke-width="1.6" fill="none"/>'
    g += f'<path d="M-12,-194 q-5,8 1,9" stroke="{OL}" stroke-width="1.2" fill="none"/>'
    g += f'<ellipse id="katip-agiz" cx="-8" cy="-178" rx="4" ry="3" fill="#5a1a14" opacity="0"/>'
    g += f'<path d="M-6,-216 Q6,-260 18,-216Z" fill="{RED}" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<ellipse cx="-2" cy="-222" rx="33" ry="19" fill="{WHITE}" stroke="{OL}" stroke-width="1.8"/>'
    g += f'<path d="M-30,-226 Q-2,-212 30,-228 M-26,-216 Q0,-206 28,-218" stroke="#cfc6b2" stroke-width="1.6" fill="none"/>'
    g += f'<path d="M-6,-240 Q4,-276 16,-238" fill="{RED}" stroke="{OL}" stroke-width="1.4"/>'
    # divit (hokka)
    g += f'<path d="M-118,-18 L-104,-18 L-102,-2 L-120,-2Z" fill="#30282a" stroke="{OL}" stroke-width="1.4"/>'
    return g + "</g>"


def mother(x, y):
    g = f'<g id="anne" transform="translate({x},{y})">'
    g += f'<path d="M-22,-160 Q-36,-80 -42,-4 Q0,4 40,-4 Q34,-80 22,-160 Q0,-168 -22,-160Z" fill="#3d5f9e" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<path d="M-14,-112 L14,-112 L19,-8 L-19,-8Z" fill="#b2342f" stroke="{OL}" stroke-width="1.2"/>'
    for yy in (-90, -60, -30):
        g += f'<path d="M-16,{yy} L16,{yy}" stroke="#e7b33c" stroke-width="2.5"/>'
    g += f'<path d="M-24,-170 Q-28,-216 0,-218 Q26,-214 24,-172 Q30,-150 20,-140 L-20,-140 Q-30,-150 -24,-170Z" fill="#efe9dc" stroke="{OL}" stroke-width="1.5"/>'
    g += f'<ellipse cx="3" cy="-184" rx="13" ry="16" fill="{SKIN}" stroke="{OL}" stroke-width="1.2"/>'
    g += f'<path d="M-3,-187 q3,2 6,0 M7,-187 q3,2 6,0 M3,-175 q3,-2 6,0" stroke="{OL}" stroke-width="1.2" fill="none"/>'
    g += stroke2("M18,-150 Q30,-170 16,-178", "#3d5f9e", 12)
    g += f'<circle cx="15" cy="-178" r="6" fill="{SKIN}" stroke="{OL}" stroke-width="1"/>'
    return g + "</g>"


def father(x, y):
    g = f'<g id="baba" transform="translate({x},{y})">'
    g += f'<path d="M-16,-60 L-12,-4 L-2,-4 L-2,-60 M4,-60 L4,-4 L14,-4 L16,-60" fill="#e8dcc0" stroke="{OL}" stroke-width="1.4"/>'
    g += f'<path d="M-26,-176 Q-38,-110 -32,-50 Q0,-40 32,-50 Q38,-110 26,-176 Q0,-184 -26,-176Z" fill="#7a4a2a" stroke="{OL}" stroke-width="1.6"/>'
    g += f'<path d="M-30,-100 Q0,-94 30,-100" stroke="{RED}" stroke-width="6"/>'
    g += stroke2("M24,-168 Q46,-150 52,-140", "#7a4a2a", 13)
    g += f'<ellipse cx="2" cy="-198" rx="15" ry="18" fill="{SKIN}" stroke="{OL}" stroke-width="1.3"/>'
    g += f'<path d="M-15,-206 Q-14,-232 2,-232 Q18,-232 17,-206Z" fill="#2a2220" stroke="{OL}" stroke-width="1.2"/>'
    g += f'<path d="M-3,-200 q3,2 6,0 M7,-200 q3,2 6,0" stroke="{OL}" stroke-width="1.2" fill="none"/>'
    g += f'<path d="M-6,-188 Q3,-192 14,-188 Q4,-184 -6,-188Z" fill="#3a2a20"/>'
    return g + "</g>"


def house(x, y, w=150, h=95):
    s = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#efe6d6" stroke="{OL}" stroke-width="1.6"/>'
    s += f'<path d="M{x - 12},{y + 4} L{x + w / 2},{y - 46} L{x + w + 12},{y + 4}Z" fill="#a8432c" stroke="{OL}" stroke-width="1.6"/>'
    for i in range(6):
        s += f'<path d="M{x - 6 + i * (w + 12) / 6},{y} L{x + w / 2},{y - 44}" stroke="#7d2f1e" stroke-width="0.8"/>'
    s += f'<path d="M{x + w * 0.6},{y + h} L{x + w * 0.6},{y + h * 0.45} Q{x + w * 0.7},{y + h * 0.3} {x + w * 0.8},{y + h * 0.45} L{x + w * 0.8},{y + h}Z" fill="#3a2a20"/>'
    s += f'<rect x="{x + w * 0.15}" y="{y + h * 0.3}" width="{w * 0.18}" height="{h * 0.25}" fill="#3a2a20"/>'
    return s


def church(x, y):
    s = house(x, y, 130, 80)
    s += f'<rect x="{x + 125}" y="{y - 70}" width="40" height="150" fill="#efe6d6" stroke="{OL}" stroke-width="1.6"/>'
    s += f'<path d="M{x + 121},{y - 70} L{x + 145},{y - 112} L{x + 169},{y - 70}Z" fill="#a8432c" stroke="{OL}" stroke-width="1.6"/>'
    s += f'<path d="M{x + 145},{y - 112} L{x + 145},{y - 136} M{x + 137},{y - 126} L{x + 153},{y - 126}" stroke="{OL}" stroke-width="2.4"/>'
    s += f'<path d="M{x + 136},{y - 30} L{x + 136},{y - 50} Q{x + 145},{y - 60} {x + 154},{y - 50} L{x + 154},{y - 30}Z" fill="#3a2a20"/>'
    return s


# --- Sahne ---------------------------------------------------------------
def build():
    o = []
    o.append(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">')
    o.append(f"""<defs>
  <linearGradient id="gok" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f1da8e"/><stop offset="1" stop-color="#d8b459"/></linearGradient>
  <pattern id="kusak" width="10" height="36" patternUnits="userSpaceOnUse">
    <rect width="10" height="36" fill="#e3bd52"/><rect y="6" width="10" height="5" fill="{RED}"/><rect y="20" width="10" height="3" fill="{GREEN}"/><rect y="28" width="10" height="5" fill="{RED}"/></pattern>
  <pattern id="hali" width="22" height="22" patternUnits="userSpaceOnUse">
    <rect width="22" height="22" fill="#9c1f2a"/><path d="M11,3 L19,11 L11,19 L3,11Z" fill="#1f3f7a"/><circle cx="11" cy="11" r="2.5" fill="#e3bd52"/></pattern>
  <filter id="kagit" x="0" y="0" width="100%" height="100%">
    <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" seed="7"/>
    <feColorMatrix values="0 0 0 0 0.35  0 0 0 0 0.25  0 0 0 0 0.1  0 0 0 0.55 0"/>
  </filter>
  <clipPath id="alan"><rect x="{X0}" y="{Y0}" width="{X1 - X0}" height="{Y1 - Y0}"/></clipPath>
</defs>""")
    # sayfa + kenar süsü
    o.append(f'<g id="sayfa"><rect width="{W}" height="{H}" fill="{PAPER}"/>')
    for _ in range(70):
        x, y = random.uniform(15, W - 15), random.uniform(15, H - 15)
        if X0 - 30 < x < X1 + 30 and Y0 - 30 < y < Y1 + 30:
            continue
        o.append(f'<g opacity="0.45" transform="translate({x:.0f},{y:.0f}) rotate({random.randint(0, 360)})">'
                 f'<path d="M0,0 q6,-10 12,0 q-6,10 -12,0Z M0,0 q-6,-10 -12,0 q6,10 12,0Z" fill="{GOLD}"/></g>')
    o.append("</g>")

    o.append('<g clip-path="url(#alan)">')
    o.append(f'<g id="gokyuzu"><rect x="{X0}" y="{Y0}" width="{X1 - X0}" height="500" fill="url(#gok)"/>')
    for cx, cy in ((240, 170), (700, 140)):  # Çin bulutu (çintemani tarzı)
        o.append(f'<path d="M{cx - 60},{cy} q15,-22 35,-8 q12,-24 38,-6 q22,-18 40,4 q-20,16 -40,4 q-20,16 -38,0 q-20,14 -35,6Z" fill="#f8f0d8" stroke="{GOLD}" stroke-width="2"/>')
    o.append("</g>")

    o.append('<g id="tepeler">')
    o.append(hill([(80, 420), (140, 330), (230, 300), (310, 350), (340, 430), (340, 640), (80, 640)], "#b9a3c9", "#d4c4df"))
    o.append(hill([(270, 390), (360, 280), (470, 255), (560, 315), (610, 420), (610, 640), (270, 640)], "#e2b2a0", "#f0cfc2"))
    o.append(hill([(560, 360), (650, 295), (770, 262), (860, 300), (920, 360), (920, 640), (560, 640)], "#a9b98a", "#c8d4ad"))
    o.append(cypress(345, 330, 120))
    o.append(cypress(560, 330, 100, 18))
    o.append(cypress(890, 360, 110))
    o.append(hill([(80, 540), (190, 480), (310, 505), (390, 570), (390, 660), (80, 660)], "#d9a990", "#ecc8b6"))
    o.append(hill([(600, 540), (720, 490), (850, 505), (920, 545), (920, 660), (600, 660)], "#b9a3c9", "#d4c4df"))
    o.append("</g>")

    o.append('<g id="koy">')
    o.append(church(640, 410))
    o.append(house(840, 450, 70, 55))
    o.append(house(110, 500, 150, 95))
    o.append(blossom_tree(320, 600))
    o.append("</g>")

    o.append(f'<g id="zemin"><path d="M{X0},600 Q300,578 500,598 Q700,616 {X1},592 L{X1},{Y1} L{X0},{Y1}Z" fill="{GROUND}" stroke="{OL}" stroke-width="1.6"/>')
    for _ in range(140):
        x, y = random.uniform(X0 + 10, X1 - 10), random.uniform(625, Y1 - 10)
        o.append(tuft(x, y) if random.random() < 0.55 else flower(x, y))
    o.append(f'<path d="M680,1088 L912,1088 L922,1176 L670,1176Z" fill="url(#hali)" stroke="{OL}" stroke-width="2"/>')
    o.append(f'<path d="M690,1098 L902,1098 L910,1166 L682,1166Z" fill="none" stroke="#e3bd52" stroke-width="3"/>')
    o.append("</g>")

    o.append('<g id="aile">')
    o.append(father(150, 726))
    o.append(mother(205, 730))
    o.append("</g>")

    o.append('<g id="cocuklar">')
    o.append(boy("cocuk3", 225, 1065, 0.92, "#3a2516"))
    o.append(boy("cocuk4", 330, 1070, 0.92, "#7a5530", bundle=True))
    o.append(boy("cocuk1", 150, 1165, 1.0, "#5a3a22", bundle=True))
    o.append(boy("cocuk2", 275, 1172, 1.0, "#2e1d12"))
    o.append("</g>")

    o.append(janissary("yeniceri2", 655, 1010, 0.72, teber=True))
    o.append(scribe(815, 1158))
    o.append(janissary("yeniceri", 520, 1160, 1.0))
    o.append("</g>")  # clip

    # kâğıt dokusu
    o.append(f'<rect width="{W}" height="{H}" filter="url(#kagit)" opacity="0.18" style="mix-blend-mode:multiply"/>')

    # çerçeve (cetvel) + kartuş
    o.append('<g id="cerceve" fill="none">')
    o.append(f'<rect x="{X0}" y="{Y0}" width="{X1 - X0}" height="{Y1 - Y0}" stroke="{GOLD}" stroke-width="7"/>')
    o.append(f'<rect x="{X0 - 9}" y="{Y0 - 9}" width="{X1 - X0 + 18}" height="{Y1 - Y0 + 18}" stroke="{LAPIS}" stroke-width="2"/>')
    o.append(f'<rect x="{X0 - 14}" y="{Y0 - 14}" width="{X1 - X0 + 28}" height="{Y1 - Y0 + 28}" stroke="{RED}" stroke-width="1.5"/>')
    o.append(f'<rect x="{X0 - 30}" y="{Y0 - 30}" width="{X1 - X0 + 60}" height="{Y1 - Y0 + 60}" stroke="{GOLD}" stroke-width="1.5"/>')
    o.append("</g>")
    o.append(f'<g id="kartus"><rect x="340" y="92" width="320" height="58" rx="6" fill="{LAPIS}" stroke="{GOLD}" stroke-width="4"/>'
             f'<text x="500" y="133" text-anchor="middle" font-family="Georgia, \'Times New Roman\', serif" font-style="italic" '
             f'font-size="34" fill="{GOLD_L}">Devşirme · 1558</text></g>')
    o.append("</svg>")
    return "\n".join(o)


if __name__ == "__main__":
    out = Path(__file__).with_name("devsirme.svg")
    out.write_text(build(), encoding="utf-8")
    print(out)
