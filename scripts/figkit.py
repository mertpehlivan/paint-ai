"""figkit — painted, anatomically proportioned 2D figures and portraits for stagekit / film.py.

figure(D, fid, x, y, h, kind, lx, back, beard, arms, walk, turn, expr, sit, ...): full figure, 100 units = height,
feet at (0,0). Animatable ids: {fid}-kb/-kf legs (pivot hip, knee bends), {fid}-ab/-af arms (pivot shoulder),
{fid}-bas head (pivot neck), {fid}-goz eyelids (blink), {fid}-bak pupils (gaze), {fid}-kas brows,
{fid}-agiz-{rest,A,E,O,MBP,FV} mouth visemes. expr: neutral/worried/sad/stern/fear/smile.
arms: down/clasp/hips/point/reach/hold/behind. sit=True seats the figure (stagekit uses box -16 -88 16 0).
portrait(D, pid, x, y, s, kind, lx, expr, beard, turn, skin, light, age, seed): chest-up painted close-up, ~900 px
tall at s=1, origin bottom-centre; ids {pid}-gogus, -bas, -goz, -bak, -kas, -agiz-{rest,A,E,O,U,I,MBP,FV,etc}, -yas.
walker(...): lightweight walking extra. hand_rest / hand_pen: painted hands for inserts.
Costume palettes come from paintkit.KINDS (add your own kinds there).
"""
import math
import random

from paintkit import KINDS, SKIN, shade, mix, rgb


# ================================================================ path helpers
def _cr(pts):
    """Catmull-Rom through pts -> cubic path segments (without the initial M)."""
    d = ""
    n = len(pts)
    for i in range(n - 1):
        p0 = pts[max(0, i - 1)]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[min(n - 1, i + 2)]
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.2f},{c1[1]:.2f} {c2[0]:.2f},{c2[1]:.2f} {p2[0]:.2f},{p2[1]:.2f}"
    return d


def limb(center, halfw):
    """Smooth outline around a centre line with per-point half widths (limbs, torsos, garments)."""
    L, R = [], []
    n = len(center)
    for i, ((x, y), w) in enumerate(zip(center, halfw)):
        a = center[max(0, i - 1)]
        b = center[min(n - 1, i + 1)]
        dx, dy = b[0] - a[0], b[1] - a[1]
        l = math.hypot(dx, dy) or 1
        nx, ny = -dy / l, dx / l
        L.append((x + nx * w, y + ny * w))
        R.append((x - nx * w, y - ny * w))
    R = R[::-1]
    return f"M{L[0][0]:.2f},{L[0][1]:.2f}" + _cr(L) + f" L{R[0][0]:.2f},{R[0][1]:.2f}" + _cr(R) + " Z"


def gx(D, c, lx, k=1.0, mid=0.55):
    """Horizontal light gradient (light side toward lx). mid = where the local colour sits."""
    hi, lo = shade(c, 0.08 * k), shade(c, -0.16 * k)
    mid = max(0.15, min(0.85, mid if lx < 0 else 1 - mid))
    return D.lin([(0, hi if lx < 0 else lo), (round(mid, 2), c), (1, lo if lx < 0 else hi)], x1=0, y1=0, x2=1, y2=0)


def _p(p):
    return f"{p[0]:.2f},{p[1]:.2f}"


def _open(pts):
    return f"M{_p(pts[0])}" + _cr(pts)


def _closed(*segs):
    """Closed path from smooth segments joined by corners."""
    d = ""
    for i, sg in enumerate(segs):
        d += (f"M{_p(sg[0])}" if i == 0 else f" L{_p(sg[0])}") + _cr(sg)
    return d + " Z"


def _lerp(a, b, t):
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t)


CHILD = {"boy", "boy2", "girl", "redboy"}
FEM = {"woman", "woman2", "girl"}
SASH = {"man": "#8a2a22", "man2": "#2a4a6a", "man3": "#6a5a2a", "boy": "#7a3a2a", "boy2": "#4a5a3a"}
HAIRS = ["#3a2618", "#4a3020", "#2a1c12", "#5a3a22", "#6a4a2c"]
IRISES = ["#4a2e1a", "#5a3a20", "#3e2a1a", "#5f5a36", "#4e6070", "#6a4a26"]


# ================================================================ head model
# cross sections: (y, half-width a, front depth b, back depth c); eye line y=0, crown -1.45, chin 1.30
HEADP = [(-1.45, 0.08, 0.10, 0.10), (-1.40, 0.42, 0.40, 0.55), (-1.28, 0.70, 0.62, 0.85), (-1.08, 0.88, 0.80, 1.02),
         (-0.78, 0.97, 0.90, 1.12), (-0.40, 1.00, 0.95, 1.16), (-0.05, 0.99, 0.92, 1.12), (0.28, 0.96, 0.93, 0.98),
         (0.55, 0.88, 0.93, 0.70), (0.80, 0.78, 0.92, 0.45), (1.00, 0.62, 0.88, 0.25), (1.14, 0.44, 0.84, 0.10),
         (1.24, 0.27, 0.80, 0.05), (1.30, 0.08, 0.76, 0.0)]


def _ptab(age, fem):
    out = []
    for y, a, b, c in HEADP:
        if age == "child":
            y = y * 1.12 if y < 0 else y * 0.9
            if y > 0:
                a = a * 1.05
        if fem and y > 0.45:
            a *= 0.95
        if age == "old" and 0.25 < y < 0.9:
            a *= 0.975
        out.append((y, a, b, c))
    return out


def _interp(tab, y):
    if y <= tab[0][0]:
        return tab[0][1:]
    for i in range(len(tab) - 1):
        y0, y1 = tab[i][0], tab[i + 1][0]
        if y0 <= y <= y1:
            t = (y - y0) / (y1 - y0)
            return tuple(tab[i][k] + (tab[i + 1][k] - tab[i][k]) * t for k in (1, 2, 3))
    return tab[-1][1:]


class Head:
    """Head of radius R (half-width at the temples) whose eye-line centre sits at (ox, oy), yawed by turn."""

    def __init__(self, R, ox, oy, turn=0.0, age="adult", fem=False, back=False):
        self.R, self.ox, self.oy, self.turn, self.back = R, ox, oy, turn, back
        self.th = math.radians(40 * max(-1.0, min(1.0, turn)))
        self.s, self.c = math.sin(self.th), math.cos(self.th)
        self.tab = _ptab(age, fem)
        self.y0, self.y1 = self.tab[0][0], self.tab[-1][0]

    def abc(self, y):
        return _interp(self.tab, y)

    def zs(self, x, y):
        a, b, c = self.abc(y)
        u = min(1.0, abs(x) / max(a, 1e-3))
        return b * math.sqrt(max(0.0, 1 - u * u))

    def P(self, x, y, z):
        return (self.ox + self.R * (x * self.c + z * self.s), self.oy + self.R * y)

    def S(self, x, y, dz=0.0):
        return self.P(x, y, self.zs(x, y) + dz)

    def fs(self, x, y):
        e = 0.03
        return max(0.15, abs(self.S(x + e, y)[0] - self.S(x - e, y)[0]) / (2 * e * self.R))

    def sx(self, y, side, grow=0.0):
        a, b, c = self.abc(y)
        d = (b if side * self.th >= 0 else c) + grow
        a += grow
        return self.ox + self.R * side * math.sqrt((a * self.c) ** 2 + (d * self.s) ** 2)

    def Y(self, y):
        return self.oy + self.R * y

    def top(self, grow=0.0):
        return (self.ox + self.R * (-0.08 * self.s), self.Y(self.y0 - grow))

    def sides(self, grow, ya, yb, n=14):
        ys = [ya + (yb - ya) * i / (n - 1) for i in range(n)]
        right = [(self.sx(y, 1, grow), self.Y(y)) for y in ys]
        left = [(self.sx(y, -1, grow), self.Y(y)) for y in reversed(ys)]
        return right, left

    def sil(self, grow=0.0):
        r, l = self.sides(grow, self.y0 + 0.02, self.y1, 26)
        chin = self.P(0, self.y1 + grow * 0.6, self.abc(self.y1)[1])
        pts = [self.top(grow)] + r + [chin] + l
        n = len(pts)
        d = f"M{_p(pts[0])}"
        for i in range(n):
            p0, p1, p2, p3 = pts[(i - 1) % n], pts[i], pts[(i + 1) % n], pts[(i + 2) % n]
            c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
            c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
            d += f" C{c1[0]:.2f},{c1[1]:.2f} {c2[0]:.2f},{c2[1]:.2f} {p2[0]:.2f},{p2[1]:.2f}"
        return d + " Z"

    def dome(self, grow, yb, n=12):
        """Points over the top of the skull from the left side at yb to the right side at yb."""
        r, l = self.sides(grow, self.y0 + 0.03, yb, n)
        return l + [self.top(grow)] + r


def _fg(age="adult", fem=False):
    g = dict(eye_in=0.19, eye_out=0.70, tilt=-0.025, eye_up=0.105, eye_lo=0.07, iris=0.108,
             brow_y=-0.29, brow_in=0.13, brow_out=0.86, brow_arch=0.07, brow_w=0.07,
             nose_root=-0.10, nose_tip=0.40, nose_base=0.50, nose_w=0.205, nose_p=0.30,
             mouth_y=0.775, mouth_w=0.34, lip_up=0.064, lip_lo=0.085,
             ear_top=-0.28, ear_bot=0.50, hairline=-1.0, neck=0.50)
    if fem:
        g.update(brow_w=0.042, brow_arch=0.09, mouth_w=0.32, lip_up=0.072, lip_lo=0.098, nose_w=0.18, nose_p=0.25,
                 neck=0.42, eye_up=0.112, eye_lo=0.072)
    if age == "child":
        g.update(eye_in=0.2, eye_out=0.70, eye_up=0.12, eye_lo=0.08, iris=0.122, brow_y=-0.31, brow_w=0.045,
                 nose_root=-0.06, nose_tip=0.30, nose_base=0.38, nose_w=0.17, nose_p=0.19, mouth_y=0.65,
                 mouth_w=0.28, lip_up=0.058, lip_lo=0.078, ear_top=-0.26, ear_bot=0.42, hairline=-1.10, neck=0.40)
    if age == "old":
        g.update(eye_up=0.095, brow_w=0.065, lip_up=0.045, lip_lo=0.06)
    return g


def _vary(g, rnd):
    """Small per-person differences so faces built on the same model do not look like twins."""
    for k, a in (("nose_w", 0.1), ("nose_p", 0.15), ("nose_tip", 0.06), ("mouth_w", 0.06), ("lip_up", 0.15),
                 ("lip_lo", 0.15), ("eye_up", 0.08), ("brow_arch", 0.3), ("brow_w", 0.15), ("tilt", 0.6), ("eye_out", 0.03)):
        g[k] *= 1 + rnd.uniform(-a, a)
    g["brow_y"] += rnd.uniform(-0.025, 0.025)
    return g


# expression: brow inner/outer y offset (+ down), knit (inner ends toward centre), arch multiplier,
# eye opening up/lo multipliers, mouth corner drop cd (+ down), rest opening mo, rest width mw, pressed lips
EXPR = {
    "neutral": dict(bi=0.0, bo=0.0, knit=0.0, arch=1.0, up=1.0, lo=1.0, cd=0.012, mo=0.0, mw=1.0, press=False),
    "sad": dict(bi=-0.10, bo=0.045, knit=0.025, arch=0.35, up=0.80, lo=1.0, cd=0.065, mo=0.0, mw=0.95, press=False),
    "worried": dict(bi=-0.12, bo=0.0, knit=0.045, arch=0.6, up=1.10, lo=1.0, cd=0.04, mo=0.018, mw=0.93, press=False),
    "stern": dict(bi=0.085, bo=-0.035, knit=0.05, arch=0.45, up=0.78, lo=1.12, cd=0.035, mo=0.0, mw=1.0, press=True),
    "angry": dict(bi=0.14, bo=-0.075, knit=0.07, arch=0.35, up=0.72, lo=1.22, cd=0.055, mo=0.035, mw=0.98, press=False),
    "determined": dict(bi=0.055, bo=-0.02, knit=0.035, arch=0.55, up=0.85, lo=1.16, cd=0.018, mo=0.0, mw=1.0, press=True),
    "fear": dict(bi=-0.15, bo=-0.075, knit=0.035, arch=0.55, up=1.45, lo=0.95, cd=0.045, mo=0.08, mw=1.04,
                 press=False),
    "surprised": dict(bi=-0.18, bo=-0.11, knit=-0.02, arch=1.35, up=1.55, lo=1.25, cd=0.01, mo=0.17, mw=0.76,
                      press=False),
    "smile": dict(bi=-0.03, bo=-0.02, knit=0.0, arch=1.1, up=0.86, lo=1.45, cd=-0.075, mo=0.025, mw=1.1, press=False),
    "happy": dict(bi=-0.05, bo=-0.03, knit=0.0, arch=1.15, up=0.82, lo=1.62, cd=-0.105, mo=0.11, mw=1.18, press=False),
}
EXPR_NAMES = tuple(EXPR.keys())
CORE_EXPRS = ("neutral", "worried", "sad", "angry", "stern", "smile", "surprised")


def _norm_exprs(expr, exprs=None):
    """Return ordered deduplicated list of expression names, with initial `expr` first."""
    base = expr if expr in EXPR else "neutral"
    if not exprs:
        return [base]
    if exprs == "all":
        pool = EXPR_NAMES
    elif exprs == "core":
        pool = CORE_EXPRS
    else:
        pool = exprs
    out = [base]
    for e in pool:
        if e in EXPR and e not in out:
            out.append(e)
    return out


VIS = {   # openings sized to read on a phone screen (a real jaw drop, not a slit)
    "A": dict(w=0.9, op=0.44, tt=0.055, tongue=True),
    "E": dict(w=1.14, op=0.26, tt=0.05, tb=0.04),
    "I": dict(w=1.16, op=0.15, tt=0.048, tb=0.036),
    "O": dict(w=0.62, op=0.36, rnd=True, tt=0.025),
    "U": dict(w=0.42, op=0.16, rnd=True, pout=True),
    "MBP": dict(w=0.94, op=0.0, press=True),
    "FV": dict(w=0.98, op=0.08, fv=True),
    "L": dict(w=0.92, op=0.26, tt=0.045, tup=True),
    "WQ": dict(w=0.50, op=0.20, rnd=True, pout=True),
    "etc": dict(w=1.02, op=0.12, tt=0.035, tb=0.03),
}


# ================================================================ shared face geometry
def _eye_pts(H, g, side, ex, n=9):
    xi, xo = g["eye_in"], g["eye_out"]
    up, lo = g["eye_up"] * ex["up"], g["eye_lo"] * ex["lo"]
    U, Lw = [], []
    for i in range(n):
        f = i / (n - 1)
        x = side * (xi + (xo - xi) * f)
        yb = 0.02 + g["tilt"] * f
        yu = yb - up * math.sin(math.pi * f ** 0.85) ** 0.85
        yl = yb + lo * math.sin(math.pi * f ** 1.25) ** 0.9
        U.append(H.S(x, yu, -0.045))
        Lw.append(H.S(x, yl, -0.045))
    return U, Lw


def _iris(H, g, side):
    xm = side * (g["eye_in"] + g["eye_out"]) / 2
    c = H.S(xm, 0.025 + g["tilt"] * 0.5, -0.01)
    return c, g["iris"] * H.R * H.fs(xm, 0.02) * 1.05, g["iris"] * H.R


def _brow_pts(H, g, side, ex, n=8):
    xi, xo = g["brow_in"] - ex["knit"], g["brow_out"]
    pts, w = [], []
    for i in range(n):
        f = i / (n - 1)
        x = side * (xi + (xo - xi) * f)
        y = g["brow_y"] + ex["bi"] * (1 - f) ** 1.3 + ex["bo"] * f - g["brow_arch"] * ex["arch"] * math.sin(
            math.pi * f ** 1.6)
        pts.append(H.S(x, y, 0.035))
        w.append(g["brow_w"] * H.R * (1.0 - 0.62 * f) * (0.55 + 0.45 * math.sin(math.pi * min(1.0, 0.25 + f * 2.5))))
    return pts, w


def _nose3(g):
    p = g["nose_p"]
    return dict(root=(0, g["nose_root"], 0.02), mid=(0, (g["nose_root"] + g["nose_tip"]) * 0.5, p * 0.55),
                tip=(0, g["nose_tip"], p), base=(0, g["nose_base"], p * 0.42))


def _NP(H, x, y, dz):
    return H.P(x, y, H.zs(x, y) + dz)


def _mouth_geom(H, g, vk, ex):
    if vk == "rest":
        v = dict(w=ex["mw"], op=ex["mo"], tt=0.022 if ex["mo"] > 0.01 else 0.0, press=ex["press"])
        cd = ex["cd"]
    else:
        v = VIS[vk]
        cd = ex["cd"] * 0.45
    my, mw = g["mouth_y"], g["mouth_w"] * v.get("w", 1.0)
    op, rnd = v.get("op", 0.0), v.get("rnd", False)
    lu = g["lip_up"] * (0.5 if v.get("press") else 1) * (1.3 if rnd else 1)
    ll = g["lip_lo"] * (0.55 if v.get("press") else 1) * (1.2 if rnd else 1) * (0.75 if v.get("fv") else 1)
    pz = 0.05 if v.get("pout") or rnd else 0.0

    def pt(u, dy, dz=0.0):
        x = u * mw
        return H.S(x, my + dy + cd * min(1.0, u * u), 0.03 + pz * (1 - min(1, u * u)) - 0.05 * u * u + dz)

    us = [-1 + 2 * i / 12 for i in range(13)]
    if rnd:
        it = [pt(u, -op * 0.42 * math.sqrt(max(0, 1 - u * u))) for u in us]
        ib = [pt(u, op * 0.58 * math.sqrt(max(0, 1 - u * u))) for u in us]
        uo = [-1.3 + 2.6 * i / 14 for i in range(15)]
        ot = [pt(u, -(op * 0.42 + lu) * math.sqrt(max(0, 1 - (u / 1.3) ** 2))) for u in uo]
        ob = [pt(u, (op * 0.58 + ll) * math.sqrt(max(0, 1 - (u / 1.3) ** 2))) for u in uo]
    else:
        it = [pt(u, -op * 0.3 * (1 - u * u) ** 0.6) for u in us]
        ib = [pt(u, op * 0.7 * (1 - u * u) ** 0.75 - (0.012 if v.get("fv") else 0)) for u in us]

        def top(u):
            a = abs(u)
            return -lu * (1 - a ** 1.7) * (1 + 0.22 * math.exp(-((a - 0.3) / 0.15) ** 2)) + lu * 0.2 * math.exp(
                -(u / 0.11) ** 2)
        ot = [pt(u, top(u) - op * 0.3 * (1 - u * u) ** 0.6) for u in us]
        ob = [pt(u, op * 0.7 * (1 - u * u) ** 0.75 + ll * (1 - abs(u) ** 2.2) ** 0.8) for u in us]
    return dict(it=it, ib=ib, ot=ot, ob=ob, op=op, v=v, pt=pt, mw=mw, rnd=rnd, cd=cd, lu=lu, ll=ll)


def _lipcol(skin, fem, child):
    return mix(skin, "#b0484a" if fem else ("#b85a52" if child else "#9a4a42"), 0.5 if fem else 0.38)


# ================================================================ headwear / hair (shared, H-based)
def _ring(H, y, r, pitch=0.16, n=15, tilt=0.0, a0=-90.0, a1=90.0, xc=None):
    xc = -0.08 * H.s if xc is None else xc
    out = []
    for i in range(n):
        psi = math.radians(a1 - (a1 - a0) * i / (n - 1))
        phi = psi - H.th
        yy = y + pitch * r * math.cos(psi) + tilt * r * math.sin(phi)
        out.append((H.ox + H.R * (xc + r * math.sin(psi)), H.Y(yy)))
    return out


def _rprof(prof, y):
    for i in range(len(prof) - 1):
        (ya, ra), (yb, rb) = prof[i], prof[i + 1]
        if min(ya, yb) <= y <= max(ya, yb):
            t = (y - ya) / ((yb - ya) or 1e-6)
            return ra + (rb - ra) * t
    return prof[-1][1]


def _rev(H, prof, lean=0.0, pitch=0.16):
    """Body-of-revolution hat outline; prof [(y, r)] from the rim up to the top."""
    xc = -0.08 * H.s
    y0, yt = prof[0][0], prof[-1][0]

    def X(y, r, sd):
        t = (y0 - y) / max(1e-3, y0 - yt)
        return H.ox + H.R * (xc + sd * r + lean * t * t)
    left = [(X(y, r, -1), H.Y(y)) for y, r in prof]
    right = [(X(y, r, 1), H.Y(y)) for y, r in reversed(prof)]
    if prof[-1][1] < 0.02:
        right = right[1:]
    arc = _ring(H, y0, prof[0][1], pitch=pitch)
    return _closed(left + right, arc)


def _band(H, ya, ra, yb, rb, pitch=0.16, n=15):
    """Front band of a hat between two rings (ya lower)."""
    lo = _ring(H, ya, ra, pitch, n)
    hi = _ring(H, yb, rb, pitch, n)[::-1]
    return _closed(lo, hi)


def _strands(rnd, n, region, ang, L, w, cols, op=0.5, curl=0.25):
    out = []
    for _ in range(n * 4):
        if len(out) >= n:
            break
        p = region(rnd)
        if p is None:
            continue
        x, y = p
        a = ang(x, y) + rnd.gauss(0, 0.12) if callable(ang) else ang + rnd.gauss(0, 0.12)
        l = rnd.uniform(*L)
        dx, dy = math.cos(a) * l / 2, math.sin(a) * l / 2
        b = rnd.uniform(-curl, curl)
        out.append(f'<path d="M{x - dx:.2f},{y - dy:.2f} Q{x - dy * b:.2f},{y + dx * b:.2f} {x + dx:.2f},{y + dy:.2f}" '
                   f'stroke="{rnd.choice(cols)}" stroke-width="{rnd.uniform(*w):.2f}" fill="none" stroke-linecap="round"/>')
    return f'<g opacity="{op}">' + "".join(out) + "</g>"


def _inpoly(poly):
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def inside(x, y):
        c, j = False, len(poly) - 1
        for i in range(len(poly)):
            xi, yi = poly[i]
            xj, yj = poly[j]
            if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi:
                c = not c
            j = i
        return c

    def f(rnd):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        return (x, y) if inside(x, y) else None
    return f


def _hairline(H, g, style="man", n=13, dz=0.03):
    """Hairline from the right sideburn over the forehead to the left sideburn (surface points)."""
    hl = g["hairline"]
    base = [(0.985, -0.12), (0.95, -0.45), (0.86, -0.72), (0.62, hl + 0.12), (0.32, hl + 0.02), (0.0, hl)]
    if style == "boy":
        base = [(0.985, -0.18), (0.94, -0.5), (0.8, -0.68), (0.55, -0.74), (0.3, -0.8), (0.0, -0.76)]
    if style == "receding":
        base = [(0.985, -0.12), (0.95, -0.45), (0.84, -0.84), (0.6, hl - 0.02), (0.3, hl + 0.04), (0.0, hl + 0.05)]
    pts = base + [(-x, y) for x, y in reversed(base[:-1])]
    return [H.S(x, y, dz) for x, y in pts]


def _hw(D, H, g, hk, hc, hair, lx, back, kind, layer, hi=False, rnd=None, child=False, fem=False, k=4.0):
    """Hair / headwear around a Head. layer 'back' = behind the skull, 'front' = over it."""
    rnd = rnd or random.Random(7)
    R = H.R
    o = ""
    G = gx(D, hc, lx)
    hairG = D.lin([(0, shade(hair, 0.07)), (1, shade(hair, -0.06))], x1=0.2, y1=0, x2=0.8, y2=1)
    sw = max(0.03 * R, 0.5 / k)
    bare = hk == "hair"
    yat_side = -1 if H.turn > 0.05 else 1
    if layer == "back":
        if hk in ("hair", "cap", "kulah") and not back:
            yb = 0.62 if hk == "hair" else 0.5
            pts = H.dome(0.075, yb, 12)
            o += f'<path d="{_closed(pts)}" fill="{shade(hair, -0.08)}"/>'
        if hk == "scarf" and not back:
            pts = H.dome(0.17, 0.9, 10)
            drape = [(H.ox + R * (0.0 - 0.12 * H.s) + R * sd * w, H.Y(y)) for sd, w, y in
                     ((1, 1.12, 1.6), (1, 1.42, 2.4), (1, 1.5, 3.1), (-1, 1.5, 3.1), (-1, 1.42, 2.4), (-1, 1.12, 1.6))]
            pts = pts[len(pts) // 2:] + drape + pts[:len(pts) // 2]
            o += f'<path d="{_closed(pts)}" fill="{gx(D, shade(hc, -0.12), lx)}"/>'
            if hi:
                o += _strands(rnd, 40, _inpoly(pts), math.pi / 2, (0.3 * R, 0.8 * R), (0.01 * R, 0.025 * R),
                              [shade(hc, -0.2), shade(hc, 0.05)], 0.35, 0.1)
        if hk == "kalimavki":
            pts = H.dome(0.09, 0.4, 10)
            sd = H.ox - 0.1 * R * H.s
            pts = pts[len(pts) // 2:] + [(sd + 1.25 * R, H.Y(1.4)), (sd + 1.2 * R, H.Y(2.4)), (sd + 0.6 * R, H.Y(2.7)),
                                          (sd - 0.6 * R, H.Y(2.7)), (sd - 1.2 * R, H.Y(2.4)),
                                          (sd - 1.25 * R, H.Y(1.4))] + pts[:len(pts) // 2]
            o += f'<path d="{_closed(pts)}" fill="{gx(D, hair, lx)}"/>'
            if hi:
                o += _strands(rnd, 90, _inpoly(pts), math.pi / 2 + 0.1, (0.3 * R, 0.7 * R), (0.008 * R, 0.02 * R),
                              [shade(hair, -0.15), shade(hair, 0.12), shade(hair, 0.2)], 0.5, 0.25)
        if hk == "bork" and not back:
            sd = yat_side
            x0 = H.ox + R * (-0.08 * H.s)
            yt = [(x0 + sd * 0.55 * R, H.Y(-3.55)), (x0 + sd * 1.35 * R, H.Y(-3.0)), (x0 + sd * 1.62 * R, H.Y(-1.6)),
                  (x0 + sd * 1.7 * R, H.Y(0.4)), (x0 + sd * 1.62 * R, H.Y(2.3)), (x0 + sd * 1.02 * R, H.Y(2.2)),
                  (x0 + sd * 1.08 * R, H.Y(0.2)), (x0 + sd * 1.0 * R, H.Y(-1.8)), (x0 + sd * 0.6 * R, H.Y(-3.0))]
            o += f'<path d="{_closed(yt)}" fill="{gx(D, shade(hc, -0.1), lx)}"/>'
            o += (f'<path d="{_open([_lerp(yt[1], yt[8], 0.5), (x0 + sd * 1.32 * R, H.Y(-1.0)), (x0 + sd * 1.35 * R, H.Y(1.5))])}" '
                  f'stroke="{shade(hc, -0.25)}" stroke-width="{sw:.2f}" fill="none" opacity="0.5"/>')
        return o

    # ---------------------------------------------------------------- front layer
    if bare or hk in ("cap", "kulah"):
        style = "boy" if child and not fem else ("receding" if kind in ("man2",) else "man")
        if back:
            pts = H.dome(0.075, 0.62, 12)
            o += f'<path d="{_closed(pts)}" fill="{D.rad([(0, shade(hair, 0.08)), (1, shade(hair, -0.08))], cx=0.45, cy=0.3)}"/>'
            nape = [(H.sx(0.62, -1, 0.05), H.Y(0.62)), (H.ox, H.Y(0.78)), (H.sx(0.62, 1, 0.05), H.Y(0.62))]
            o += f'<path d="{_open(nape)}" stroke="{shade(hair, -0.15)}" stroke-width="{sw:.2f}" fill="none"/>'
            if hi:
                o += _strands(rnd, 120, _inpoly(pts), lambda x, y: math.atan2(y - H.Y(-1.5), x - H.ox),
                              (0.15 * R, 0.4 * R), (0.01 * R, 0.022 * R), [shade(hair, -0.15), shade(hair, 0.15)], 0.5)
        elif bare:
            hl = _hairline(H, g, style)
            dome = H.dome(0.075, -0.12, 12)
            pts = dome + hl
            o += f'<path d="{_closed(dome, hl)}" fill="{hairG}"/>'
            if style == "boy":       # loose locks over the fringe
                for i in range(1, 10):
                    a = hl[i]
                    b = hl[i + 1] if i + 1 < len(hl) else hl[i]
                    m = _lerp(a, b, 0.5)
                    tip = (m[0] + (rnd.uniform(-0.03, 0.05)) * R, m[1] + rnd.uniform(0.06, 0.13) * R)
                    o += f'<path d="M{_p(a)} Q{_p(_lerp(a, tip, 0.6))} {_p(tip)} Q{_p(_lerp(b, tip, 0.6))} {_p(b)} Z" fill="{hairG}"/>'
            st = [shade(hair, -0.14), shade(hair, 0.12), shade(hair, 0.2)]
            if hi:
                o += _strands(rnd, 170, _inpoly(pts), lambda x, y: math.atan2(y - H.Y(-1.6), x - (H.ox + 0.4 * R * H.s)) * 0.6
                              + (0.0 if x > H.ox else math.pi) * 0.4,
                              (0.12 * R, 0.38 * R), (0.008 * R, 0.022 * R), st, 0.55, 0.35)
            else:
                for i in range(5):
                    a = _lerp(dome[2 + i * 2], hl[3 + i], 0.15)
                    b = _lerp(dome[2 + i * 2], hl[3 + i], 0.85)
                    o += f'<path d="M{_p(a)} L{_p(b)}" stroke="{st[1]}" stroke-width="{sw * 0.6:.2f}" opacity="0.35"/>'
        if hk == "cap":
            prof = [(-0.66, 1.07), (-0.9, 1.1), (-1.25, 1.09), (-1.55, 0.99), (-1.78, 0.78), (-1.9, 0.42), (-1.94, 0.0)]
            if not back:   # hair showing under the cap at the temples
                for sd in (-1, 1):
                    t = [H.S(sd * 0.99, -0.72, 0.04), H.S(sd * 0.995, -0.35, 0.03), H.S(sd * 0.985, -0.05, 0.03),
                         H.S(sd * 0.93, -0.12, 0.03), H.S(sd * 0.9, -0.5, 0.04)]
                    o += f'<path d="{_closed(t)}" fill="{shade(hair, -0.05)}"/>'
            o += f'<path d="{_rev(H, prof, lean=0.06)}" fill="{G}"/>'
            o += f'<path d="{_band(H, -0.66, 1.08, -0.9, 1.11)}" fill="{gx(D, shade(hc, -0.12), lx)}"/>'
            o += f'<path d="{_open(_ring(H, -0.9, 1.11))}" stroke="{shade(hc, -0.28)}" stroke-width="{sw:.2f}" fill="none" opacity="0.6"/>'
            if hi:
                pts = _ring(H, -0.9, 1.1)[::-1] + [(H.ox + 0.7 * R, H.Y(-1.7)), (H.ox, H.Y(-1.92)), (H.ox - 0.7 * R, H.Y(-1.7))]
                o += _strands(rnd, 260, _inpoly(pts), lambda x, y: rnd.uniform(0, 6.28), (0.02 * R, 0.05 * R),
                              (0.006 * R, 0.012 * R), [shade(hc, -0.08), shade(hc, 0.07)], 0.25, 0.6)
                o += (f'<path d="{_open(_ring(H, -0.78, 1.1))}" stroke="{shade(hc, 0.12)}" stroke-width="{sw * 0.5:.2f}" '
                      f'fill="none" stroke-dasharray="{sw * 1.5:.2f} {sw:.2f}" opacity="0.5"/>')
        if hk == "kulah":
            prof = [(-0.84, 1.04), (-1.3, 0.92), (-2.0, 0.7), (-2.7, 0.46), (-3.3, 0.24), (-3.75, 0.08), (-3.85, 0.0)]
            if not back:
                for sd in (-1, 1):
                    t = [H.S(sd * 0.99, -0.72, 0.04), H.S(sd * 0.995, -0.35, 0.03), H.S(sd * 0.985, -0.05, 0.03),
                         H.S(sd * 0.93, -0.12, 0.03), H.S(sd * 0.9, -0.5, 0.04)]
                    o += f'<path d="{_closed(t)}" fill="{shade(hair, -0.05)}"/>'
            o += f'<path d="{_rev(H, prof, lean=0.22 * (1 if H.turn <= 0 else -1))}" fill="{G}"/>'
            o += f'<path d="{_band(H, -0.84, 1.05, -1.08, 1.0)}" fill="{gx(D, shade(hc, -0.2), lx)}"/>'
            if hi:
                pts = _ring(H, -1.1, 1.0)[::-1] + [(H.ox + 0.3 * R, H.Y(-3.2)), (H.ox - 0.3 * R, H.Y(-3.2))]
                o += _strands(rnd, 90, _inpoly(pts), -math.pi / 2, (0.15 * R, 0.4 * R), (0.01 * R, 0.025 * R),
                              [shade(hc, -0.12), shade(hc, 0.08)], 0.35, 0.1)
                xs = H.ox + R * (-0.08 * H.s + 0.45 * math.sin(-H.th * 0.5))
                o += (f'<path d="M{xs:.2f},{H.Y(-1.1):.2f} Q{xs + 0.06 * R:.2f},{H.Y(-2.4):.2f} {H.ox + 0.12 * R:.2f},{H.Y(-3.7):.2f}" '
                      f'stroke="{shade(hc, -0.25)}" stroke-width="{sw * 0.7:.2f}" fill="none" opacity="0.5"/>')
    elif hk == "scarf":
        dome = H.dome(0.17, 1.05, 12)
        if back:
            dr = [(H.ox + R * 1.25, H.Y(1.9)), (H.ox + R * 0.9, H.Y(3.4)), (H.ox, H.Y(3.9)), (H.ox - R * 0.9, H.Y(3.4)),
                  (H.ox - R * 1.25, H.Y(1.9))]
            o += f'<path d="{_closed(dome[len(dome) // 2:] + dr + dome[:len(dome) // 2])}" fill="{G}"/>'
            o += (f'<path d="M{H.ox:.2f},{H.Y(-1.2):.2f} Q{H.ox + 0.1 * R:.2f},{H.Y(1.0):.2f} {H.ox:.2f},{H.Y(3.8):.2f}" '
                  f'stroke="{shade(hc, -0.2)}" stroke-width="{sw:.2f}" fill="none" opacity="0.5"/>')
        else:
            inner = [H.S(x, y, 0.035) for x, y in ((0.0, -0.9), (0.5, -0.86), (0.86, -0.58), (0.97, -0.1), (0.95, 0.35),
                                                   (0.82, 0.78), (0.58, 1.08), (0.3, 1.24), (0.0, 1.3),
                                                   (-0.3, 1.24), (-0.58, 1.08), (-0.82, 0.78), (-0.95, 0.35),
                                                   (-0.97, -0.1), (-0.86, -0.58), (-0.5, -0.86))]
            chin = [H.P(0.62, 1.28, 0.45), H.P(0.3, 1.5, 0.62), H.P(0.0, 1.55, 0.66), H.P(-0.3, 1.5, 0.62),
                    H.P(-0.62, 1.28, 0.45)]
            outer = dome[len(dome) // 2:] + [(H.sx(1.05, 1, 0.17), H.Y(1.05))] + chin + \
                [(H.sx(1.05, -1, 0.17), H.Y(1.05))] + dome[:len(dome) // 2]
            n = len(inner)
            ring_d = _closed(outer) + " " + "M" + _p(inner[0]) + "".join(
                _cr([inner[i % n] for i in range(j, j + 2)]) for j in range(n)) + " Z"
            o += f'<path d="{ring_d}" fill-rule="evenodd" fill="{G}"/>'
            # the face-opening edge: shadowed fold + embroidered band
            edge = inner[8:] + inner[:9]
            o += f'<path d="{_open(edge)}" stroke="{shade(hc, -0.25)}" stroke-width="{sw * 1.6:.2f}" fill="none" opacity="0.55"/>'
            fr = [_lerp(p, (H.ox, H.Y(0.2)), -0.06) for p in edge]
            o += (f'<path d="{_open(fr)}" stroke="#9a2a24" stroke-width="{sw * (1.6 if hi else 1.3):.2f}" fill="none" '
                  f'stroke-dasharray="{sw * 1.2:.2f} {sw * 0.7:.2f}" opacity="0.85"/>')
            if hi:
                fr2 = [_lerp(p, (H.ox, H.Y(0.2)), -0.11) for p in edge]
                o += (f'<path d="{_open(fr2)}" stroke="#2a1a18" stroke-width="{sw * 0.6:.2f}" fill="none" '
                      f'stroke-dasharray="{sw * 0.5:.2f} {sw * 1.3:.2f}" opacity="0.7"/>')
                for t in (0.2, 0.45, 0.7):
                    a = (H.sx(-0.8 + t, -1, 0.17), H.Y(-0.8 + t))
                    o += (f'<path d="M{_p(a)} Q{H.ox - 0.6 * R:.2f},{H.Y(-1.3 + t):.2f} {H.ox:.2f},{H.Y(-1.62 + t * 0.2):.2f}" '
                          f'stroke="{shade(hc, -0.12)}" stroke-width="{sw * 1.2:.2f}" fill="none" opacity="0.35"/>')
                for sd in (-1, 1):
                    o += (f'<path d="M{_p(chin[2])} Q{H.ox + sd * 0.6 * R:.2f},{H.Y(1.55):.2f} {H.sx(0.7, sd, 0.15):.2f},{H.Y(0.6):.2f}" '
                          f'stroke="{shade(hc, -0.15)}" stroke-width="{sw:.2f}" fill="none" opacity="0.4"/>')
    elif hk == "kalimavki":
        if not back:
            for sd in (-1, 1):
                t = [H.S(sd * 0.92, -0.72, 0.07), (H.sx(-0.4, sd, 0.1), H.Y(-0.4)), (H.sx(0.6, sd, 0.12), H.Y(0.6)),
                     H.S(sd * 0.99, 0.55, 0.02), H.S(sd * 0.97, -0.1, 0.03)]
                o += f'<path d="{_closed(t)}" fill="{shade(hair, -0.04)}"/>'
                if hi:
                    o += _strands(rnd, 30, _inpoly(t), math.pi / 2 + sd * 0.15, (0.15 * R, 0.4 * R), (0.008 * R, 0.018 * R),
                                  [shade(hair, -0.15), shade(hair, 0.15)], 0.5)
        prof = [(-0.82, 1.03), (-1.3, 1.04), (-1.9, 1.06), (-2.32, 1.07), (-2.34, 0.0)]
        o += f'<path d="{_rev(H, prof, pitch=0.12)}" fill="{gx(D, hc, lx, 2.0)}"/>'
        xc = H.ox + R * (-0.08 * H.s)
        o += (f'<ellipse cx="{xc:.2f}" cy="{H.Y(-2.36):.2f}" rx="{1.2 * R:.2f}" ry="{0.17 * R:.2f}" '
              f'fill="{shade(hc, 0.1)}"/>')
        o += f'<path d="{_open(_ring(H, -2.33, 1.2, pitch=0.14))}" stroke="{shade(hc, 0.05)}" stroke-width="{0.07 * R:.2f}" fill="none"/>'
        o += f'<path d="{_open(_ring(H, -2.36, 1.19, pitch=0.14, a0=-60, a1=60))}" stroke="{shade(hc, 0.2)}" stroke-width="{0.015 * R:.2f}" fill="none" opacity="0.6"/>'
        if hi:
            o += f'<path d="{_open(_ring(H, -0.85, 1.03, pitch=0.12))}" stroke="{shade(hc, 0.1)}" stroke-width="{sw:.2f}" fill="none" opacity="0.5"/>'
    elif hk in ("kavuk", "sarik"):
        big = hk == "kavuk"
        prof = ([(-0.78, 1.12), (-1.1, 1.42), (-1.55, 1.58), (-2.0, 1.52), (-2.4, 1.24), (-2.68, 0.74), (-2.78, 0.0)]
                if big else
                [(-0.78, 1.1), (-1.02, 1.27), (-1.38, 1.36), (-1.75, 1.3), (-2.05, 1.05), (-2.24, 0.6), (-2.3, 0.0)])
        if big:
            o += (f'<ellipse cx="{H.ox + R * (-0.08 * H.s):.2f}" cy="{H.Y(-2.78):.2f}" rx="{0.55 * R:.2f}" ry="{0.42 * R:.2f}" '
                  f'fill="{gx(D, "#a3242a", lx)}"/>')
        elif hi or True:
            o += (f'<ellipse cx="{H.ox + R * (-0.08 * H.s):.2f}" cy="{H.Y(-2.22):.2f}" rx="{0.42 * R:.2f}" ry="{0.25 * R:.2f}" '
                  f'fill="{gx(D, shade(hc, -0.35) if kind != "katip" else "#3a5a3a", lx)}"/>')
        tb_d = _rev(H, prof)
        o += f'<path d="{tb_d}" fill="{D.rad([(0, shade(hc, 0.05)), (0.7, hc), (1, shade(hc, -0.18))], cx=0.5 - 0.15 * (lx < 0) + 0.15 * (lx > 0), cy=0.4)}"/>'
        tclip = D.clip('<path d="' + tb_d + '"/>')
        o += f'<g clip-path="{tclip}">'
        nf = 6 if big else 5
        for i in range(nf):
            y = prof[0][0] + (i + 0.6) * (prof[-2][0] - prof[0][0]) / (nf + 0.4)
            r = _rprof(prof, y) * 0.995
            tl = 0.16 * (1 if i % 2 else -1)
            arc = _ring(H, y, r, tilt=tl, n=13, a0=-84, a1=84)
            if hi:
                o += (f'<path d="{_open(arc)}" stroke="{shade(hc, -0.22)}" stroke-width="{0.09 * R:.2f}" fill="none" opacity="0.35" '
                      f'filter="{D.blur(0.03 * R)}"/>')
                arc2 = [(p[0], p[1] - 0.07 * R) for p in arc]
                o += f'<path d="{_open(arc2)}" stroke="{shade(hc, 0.12)}" stroke-width="{0.06 * R:.2f}" fill="none" opacity="0.5" filter="{D.blur(0.02 * R)}"/>'
                o += f'<path d="{_open(arc)}" stroke="{shade(hc, -0.25)}" stroke-width="{sw * 0.6:.2f}" fill="none" opacity="0.5"/>'
            else:
                o += f'<path d="{_open(arc)}" stroke="{shade(hc, -0.2)}" stroke-width="{sw:.2f}" fill="none" opacity="0.6"/>'
        o += "</g>"
    elif hk == "bork":
        prof = [(-0.84, 1.04), (-1.4, 1.06), (-2.1, 1.1), (-2.8, 1.12), (-3.3, 1.04), (-3.6, 0.72), (-3.72, 0.0)]
        o += f'<path d="{_rev(H, prof, lean=0.12 * yat_side)}" fill="{gx(D, hc, lx)}"/>'
        if back:
            x0 = H.ox + R * (-0.08 * H.s)
            yt = [(x0 - 0.5 * R, H.Y(-3.4)), (x0 + 0.5 * R, H.Y(-3.4)), (x0 + 0.7 * R, H.Y(0.0)), (x0 + 0.75 * R, H.Y(2.2)),
                  (x0 - 0.75 * R, H.Y(2.2)), (x0 - 0.7 * R, H.Y(0.0))]
            o += f'<path d="{_closed(yt)}" fill="{gx(D, shade(hc, -0.06), lx)}"/>'
            o += f'<path d="M{x0:.2f},{H.Y(-3.2):.2f} L{x0:.2f},{H.Y(2.1):.2f}" stroke="{shade(hc, -0.2)}" stroke-width="{sw:.2f}" opacity="0.5"/>'
        o += f'<path d="{_band(H, -0.84, 1.06, -1.12, 1.07)}" fill="{gx(D, "#c8a24a", lx)}"/>'
        if hi:
            o += (f'<path d="{_open(_ring(H, -0.98, 1.07))}" stroke="#f0d890" stroke-width="{sw * 0.8:.2f}" fill="none" '
                  f'stroke-dasharray="{sw * 0.6:.2f} {sw * 1.4:.2f}" opacity="0.8"/>')
        if not back:
            ps = H.th
            cx = H.ox + R * (-0.08 * H.s + 1.08 * math.sin(ps))
            wf = math.cos(ps)
            plate = [(cx - 0.2 * R * wf, H.Y(-1.0)), (cx - 0.16 * R * wf, H.Y(-2.05)), (cx, H.Y(-2.22)),
                     (cx + 0.16 * R * wf, H.Y(-2.05)), (cx + 0.2 * R * wf, H.Y(-1.0))]
            o += f'<path d="M{_p(plate[0])} L{_p(plate[1])} Q{_p(plate[2])} {_p(plate[3])} L{_p(plate[4])} Z" fill="{gx(D, "#d4ae52", lx)}"/>'
            if hi:
                o += (f'<path d="M{cx:.2f},{H.Y(-1.15):.2f} L{cx:.2f},{H.Y(-2.0):.2f}" stroke="#8a6a20" stroke-width="{sw * 0.8:.2f}"/>'
                      f'<circle cx="{cx:.2f}" cy="{H.Y(-1.6):.2f}" r="{0.055 * R:.2f}" fill="#8a1a20"/>'
                      f'<circle cx="{cx - 0.02 * R:.2f}" cy="{H.Y(-1.62):.2f}" r="{0.02 * R:.2f}" fill="#f0a0a0"/>')
            if hi:
                o += _strands(rnd, 60, _inpoly([(H.ox - R, H.Y(-1.2)), (H.ox + R, H.Y(-1.2)), (H.ox + R, H.Y(-3.3)),
                                                (H.ox - R, H.Y(-3.3))]), -math.pi / 2, (0.2 * R, 0.6 * R),
                              (0.015 * R, 0.035 * R), [shade(hc, -0.08), shade(hc, 0.04)], 0.35, 0.08)
    return o


def _ear(D, H, g, side, skin, lx, hi=False, k=4.0):
    R = H.R
    yt, yb = g["ear_top"], g["ear_bot"]
    near = side * H.th < 0
    vis = 0.16 + (0.32 * abs(H.s) if near else 0.0)
    if not near:
        vis = max(0.03, 0.16 - 0.5 * abs(H.s))
    x0 = H.P(side * 0.93, (yt + yb) / 2, -0.12)[0]
    w = vis * R
    def P(fx, fy):
        return (x0 + side * w * fx, H.Y(yt + (yb - yt) * fy))
    outer = [P(-0.1, 0.0), P(0.55, -0.04), P(0.98, 0.2), P(0.92, 0.55), P(0.6, 0.86), P(0.3, 1.02), P(0.0, 0.92)]
    col = mix(skin, "#c86a58", 0.18)
    o = f'<path d="{_closed(outer)}" fill="{gx(D, col, lx)}"/>'
    if (near and abs(H.s) > 0.12) or hi or w > 0.8 / max(k, 0.1):
        inner = [P(0.2, 0.18), P(0.62, 0.18), P(0.72, 0.5), P(0.45, 0.72), P(0.25, 0.6)]
        o += f'<path d="{_closed(inner)}" fill="{shade(col, -0.2)}" opacity="0.55"/>'
        o += (f'<path d="{_open([P(0.35, 0.1), P(0.78, 0.25), P(0.72, 0.62), P(0.45, 0.8)])}" stroke="{shade(col, 0.1)}" '
              f'stroke-width="{0.035 * R:.2f}" fill="none" opacity="0.6"/>')
    return o


# ================================================================ figure head (crowd / medium shots)
def _fig_head(D, fid, H, g, ex, kind, hk, hc, hair, lx, back, beard, face_on, skin, fem, child, iris_c, k, rnd,
              ex_list=None):
    R = H.R
    sh = shade(skin, -0.2)
    o = ""
    lw = lambda u, mpx: max(u * R, mpx / k)        # line width in figure units, at least mpx pixels
    o += _hw(D, H, g, hk, hc, hair, lx, back, kind, "back", child=child, fem=fem, k=k, rnd=rnd)
    near_ears = ""
    for side in (-1, 1):
        e = _ear(D, H, g, side, skin, lx, k=k)
        if back:
            near_ears += e
        elif side * H.th < -0.06:
            near_ears += e
        else:
            o += e
    sil = H.sil()
    o += f'<path d="{sil}" fill="{D.rad([(0, shade(skin, 0.07)), (0.6, skin), (1, shade(skin, -0.1))], cx=0.35 if lx < 0 else 0.65, cy=0.42)}"/>'
    shadow = D.lin([(0, sh, 0.0), (0.5, sh, 0.0), (1, sh, 0.5)] if lx < 0 else [(0, sh, 0.5), (0.5, sh, 0.0), (1, sh, 0.0)],
                   x1=0, y1=0, x2=1, y2=0)
    o += f'<path d="{sil}" fill="{shadow}"/>'
    if not back:
        o += near_ears
    if face_on and not back:
        o += _face_lo(D, fid, H, g, ex, skin, fem, child, iris_c, lx, beard, kind, hair, k, lw, ex_list=ex_list)
    o += _hw(D, H, g, hk, hc, hair, lx, back, kind, "front", child=child, fem=fem, k=k, rnd=rnd)
    if back:
        o += near_ears
    # rim light on the side away from the key
    rs = 1 if lx < 0 else -1
    r_, l_ = H.sides(0.0, -1.1, 0.9, 10)
    rim = r_ if rs > 0 else l_[::-1]
    rim = [(p[0] - rs * 0.02 * R, p[1]) for p in rim]
    o += f'<path d="{_open(rim)}" stroke="#fff0d0" stroke-width="{lw(0.05, 0.6):.2f}" fill="none" opacity="0.25"/>'
    return o


def _lid_mask_pts(U, Lw, pad_y):
    """Upper and lower skin-lid cover polygons around an eye opening."""
    u_top = [(p[0], p[1] - pad_y) for p in U]
    l_bot = [(p[0], p[1] + pad_y) for p in Lw]
    return _closed(u_top, U[::-1]), _closed(Lw, l_bot[::-1])


def _face_lo(D, fid, H, g, ex, skin, fem, child, iris_c, lx, beard, kind, hair, k, lw, ex_list=None):
    R = H.R
    sh = shade(skin, -0.22)
    o = ""
    small = R * k < 11          # head radius under ~11 px: crowd scale, simplify
    ns = 1 if lx < 0 else -1    # nose shadow side
    multi = ex_list and len(ex_list) > 1
    eye_ex = (dict(ex, up=max(EXPR[e]["up"] for e in ex_list), lo=max(EXPR[e]["lo"] for e in ex_list))
              if multi else ex)
    # sockets, cheek warmth, jaw
    for side in (-1, 1):
        c = H.S(side * 0.45, -0.03, -0.05)
        o += (f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{0.34 * R * H.fs(side * 0.45, 0):.2f}" ry="{0.2 * R:.2f}" '
              f'fill="{sh}" opacity="{0.42 if small else 0.3}"/>')
        c = H.S(side * 0.55, 0.42, 0)
        o += (f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{0.24 * R * H.fs(side * 0.55, 0.4):.2f}" ry="{0.15 * R:.2f}" '
              f'fill="#d0705a" opacity="{0.22 if fem or child else 0.15}"/>')
    c = H.S(0, 1.12, 0)
    o += f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{0.38 * R:.2f}" ry="{0.12 * R:.2f}" fill="{sh}" opacity="0.18"/>'
    # nose
    N = _nose3(g)
    npt = {kk: _NP(H, *v) for kk, v in N.items()}
    if abs(H.turn) > 0.08:
        fsd = 1 if H.turn > 0 else -1
        poly = [npt["root"], npt["mid"], npt["tip"], npt["base"], _NP(H, fsd * g["nose_w"], g["nose_tip"] + 0.06, 0.05),
                _NP(H, fsd * 0.1, (g["nose_root"] + g["nose_tip"]) / 2, 0.02)]
        o += f'<path d="{_closed(poly)}" fill="{skin if fsd != ns else shade(skin, -0.06)}"/>'
        o += (f'<path d="{_open([npt["root"], npt["mid"], npt["tip"], npt["base"]])}" stroke="{sh}" '
              f'stroke-width="{lw(0.035, 0.5):.2f}" fill="none" opacity="0.35"/>')
    side_pl = [_NP(H, ns * 0.08, g["nose_root"] + 0.1, 0.02), _NP(H, ns * 0.1, (g["nose_root"] + g["nose_tip"]) / 2, g["nose_p"] * 0.3),
               _NP(H, ns * g["nose_w"] * 0.95, g["nose_tip"] + 0.04, 0.05)]
    o += f'<path d="{_open(side_pl)}" stroke="{sh}" stroke-width="{lw(0.06, 0.7):.2f}" fill="none" opacity="0.4" stroke-linecap="round"/>'
    b = _NP(H, 0, g["nose_base"] + 0.01, g["nose_p"] * 0.3)
    o += f'<ellipse cx="{b[0]:.2f}" cy="{b[1]:.2f}" rx="{0.16 * R * H.fs(0, 0.5):.2f}" ry="{0.05 * R:.2f}" fill="{shade(skin, -0.32)}" opacity="0.55"/>'
    for side in (-1, 1):
        w = _NP(H, side * g["nose_w"] * 0.92, g["nose_tip"] + 0.05, 0.06)
        o += f'<path d="M{w[0]:.2f},{w[1] - 0.06 * R:.2f} q{side * 0.05 * R:.2f},{0.06 * R:.2f} 0,{0.1 * R:.2f}" stroke="{sh}" stroke-width="{lw(0.03, 0.4):.2f}" fill="none" opacity="0.45"/>'
    t = _NP(H, -ns * 0.03, g["nose_tip"] - 0.05, g["nose_p"] * 0.9)
    o += f'<ellipse cx="{t[0]:.2f}" cy="{t[1]:.2f}" rx="{0.06 * R:.2f}" ry="{0.05 * R:.2f}" fill="{shade(skin, 0.12)}" opacity="0.5"/>'
    # eyes (blink group, gaze group clipped to the eye openings; optional switchable eyelid expressions)
    ec = H.S(0, 0.0, 0)
    alm, irs, lids = [], "", ""
    white = mix(skin, "#f2ece2", 0.55 if small else 0.7)
    for side in (-1, 1):
        U, Lw = _eye_pts(H, g, side, eye_ex)
        alm.append(_closed(U, Lw[::-1]))
        c, rx, ry = _iris(H, g, side)
        if small:
            irs += f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{rx * 1.15:.2f}" ry="{ry * 1.15:.2f}" fill="#24160e"/>'
        else:
            irs += (f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" fill="{iris_c}"/>'
                    f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{rx * 0.45:.2f}" ry="{ry * 0.45:.2f}" fill="#120a06"/>'
                    f'<circle cx="{c[0] - 0.035 * R * (1 if lx < 0 else -1):.2f}" cy="{c[1] - 0.04 * R:.2f}" r="{0.025 * R:.2f}" fill="#fff" opacity="0.85"/>')
        if not multi:
            lid = [_lerp(U[0], U[1], 0.3)] + U[1:] + [(U[-1][0] + side * 0.04 * R, U[-1][1] + 0.01 * R)]
            lids += f'<path d="{_open(lid)}" stroke="#24160e" stroke-width="{lw(0.06, 0.8):.2f}" fill="none" stroke-linecap="round"/>'
            if not small:
                lids += f'<path d="{_open(Lw[2:-1])}" stroke="{sh}" stroke-width="{lw(0.02, 0.35):.2f}" fill="none" opacity="0.6"/>'
                cr = [(p[0], p[1] - (g["eye_up"] * 0.75) * R) for p in U[2:-2]]
                o += f'<path d="{_open(cr)}" stroke="{sh}" stroke-width="{lw(0.02, 0.35):.2f}" fill="none" opacity="0.45"/>'
    if multi:
        kap = f'<g id="{fid}-kapak">'
        for idx_e, ename in enumerate(ex_list):
            e_ = EXPR[ename]
            st_ = '' if idx_e == 0 else ' style="display:none"'
            ek = ""
            for side in (-1, 1):
                Ue, Le = _eye_pts(H, g, side, e_)
                ut, lb_ = _lid_mask_pts(Ue, Le, 0.28 * R)
                ek += f'<path d="{ut}" fill="{skin}"/><path d="{lb_}" fill="{skin}"/>'
                lid = [_lerp(Ue[0], Ue[1], 0.3)] + Ue[1:] + [(Ue[-1][0] + side * 0.04 * R, Ue[-1][1] + 0.01 * R)]
                ek += f'<path d="{_open(lid)}" stroke="#24160e" stroke-width="{lw(0.06, 0.8):.2f}" fill="none" stroke-linecap="round"/>'
                if not small:
                    ek += f'<path d="{_open(Le[2:-1])}" stroke="{sh}" stroke-width="{lw(0.02, 0.35):.2f}" fill="none" opacity="0.6"/>'
            kap += f'<g id="{fid}-kapak-{ename}"{st_}>{ek}</g>'
        lids = kap + "</g>"
    clip = D.clip("".join(f'<path d="{a}"/>' for a in alm))
    kg = 0.11 * R          # one unit of {fid}-bak translate = this many figure units (a full side glance)
    o += (f'<g id="{fid}-goz" transform="translate({ec[0]:.2f},{ec[1]:.2f})"><g transform="translate({-ec[0]:.2f},{-ec[1]:.2f})">'
          + "".join(f'<path d="{a}" fill="{white}"/>' for a in alm)
          + f'<g clip-path="{clip}"><g transform="translate({ec[0]:.2f},{ec[1]:.2f}) scale({kg:.4f})">'
            f'<g id="{fid}-bak" transform="translate(0,0)"><g transform="scale({1 / kg:.4f}) translate({-ec[0]:.2f},{-ec[1]:.2f})">'
          + irs + "</g></g></g>"
          + "".join(f'<path d="{a}" fill="{D.lin([(0, "#2a1a12", 0.45), (0.45, "#2a1a12", 0.0)])}"/>' for a in alm)
          + (lids if multi else "") + "</g>" + ("" if multi else lids) + "</g></g>")
    # brows (split left/right for tilt; switchable per expression when exprs is given)
    bc = mix(hair, "#1a120c", 0.3) if kind != "priest" else "#7a7570"
    if fem:
        bc = mix(hair, skin, 0.2)
    br = ""
    for side, sfx in ((-1, "l"), (1, "r")):
        sc_ = H.S(side * (g["brow_in"] + g["brow_out"]) * 0.5, g["brow_y"], 0.03)
        if multi:
            sw_b = f'<g id="{fid}-kas-{sfx}-sw">'
            for idx_e, ename in enumerate(ex_list):
                p, w = _brow_pts(H, g, side, EXPR[ename])
                w = [max(x, (0.45 if fem else 0.6) / k) for x in w]
                st_ = '' if idx_e == 0 else ' style="display:none"'
                sw_b += f'<g id="{fid}-kas-{sfx}-{ename}"{st_}><path d="{limb(p, w)}" fill="{bc}"/></g>'
            inner_b = sw_b + "</g>"
        else:
            p, w = _brow_pts(H, g, side, ex)
            w = [max(x, (0.45 if fem else 0.6) / k) for x in w]
            inner_b = f'<path d="{limb(p, w)}" fill="{bc}"/>'
        br += (f'<g id="{fid}-kas-{sfx}" transform="translate({sc_[0]:.2f},{sc_[1]:.2f})">'
               f'<g transform="translate({-sc_[0]:.2f},{-sc_[1]:.2f})">{inner_b}</g></g>')
    bcx = H.S(0, g["brow_y"], 0.03)
    o += (f'<g id="{fid}-kas" transform="translate({bcx[0]:.2f},{bcx[1]:.2f})"><g transform="translate({-bcx[0]:.2f},{-bcx[1]:.2f})">'
          f'{br}</g></g>')
    # beard mass (under the mouth), mouth, moustache — wrapped with ids so jaw/moustache sync with speech
    bcol = None
    if beard:
        bcol = "#8a8580" if kind == "priest" else ("#3a2a1e" if beard is True else beard)
        o += f'<g id="{fid}-sakal">' + _beard(D, H, g, kind, bcol, lx, False, rnd=random.Random(3), k=k) + "</g>"
    o += _mouth_group(D, fid, H, g, ex, skin, fem, child, lx, k, hi=False, keys=("rest", "A", "E", "O", "MBP", "FV"),
                      ex_list=ex_list)
    if beard:
        o += f'<g id="{fid}-biyik">' + _moustache(D, H, g, bcol, lx, False, k=k) + "</g>"
    return o


def _beard_pts(H, g, kind, long_):
    yb = 2.45 if long_ else 1.62
    wb = 0.42 if long_ else 0.55
    def edge(y, sd):      # far side: the silhouette; near side (turned): the cheek in front of the ear
        if sd * H.th < -0.05:
            a = H.abc(y)[0]
            return H.S(sd * min(0.96, a * 0.97), y, 0.05 + 0.05 * max(0, y))
        return (H.sx(y, sd, 0.04 + 0.06 * max(0, y)), H.Y(y))
    left = [edge(y, -1) for y in (-0.2, 0.1, 0.4, 0.7, 0.95)]
    right = [edge(y, 1) for y in (0.95, 0.7, 0.4, 0.1, -0.2)]
    bot = [H.P(-wb, yb - 0.25, 0.5), H.P(0, yb, 0.62), H.P(wb, yb - 0.25, 0.5)]
    inner_r = [H.S(x, y, 0.04) for x, y in ((0.86, -0.2), (0.8, 0.22), (0.62, 0.52), (0.42, 0.7))]
    my = g["mouth_y"]
    mouthb = [H.S(x, y, 0.06) for x, y in ((0.36, my + 0.05), (0.2, my + 0.13), (0.0, my + 0.15), (-0.2, my + 0.13),
                                           (-0.36, my + 0.05))]
    inner_l = [H.S(x, y, 0.04) for x, y in ((-0.42, 0.7), (-0.62, 0.52), (-0.8, 0.22), (-0.86, -0.2))]
    return left + bot + right, inner_r + mouthb + inner_l


def _beard(D, H, g, kind, bcol, lx, hi, rnd=None, k=4.0):
    long_ = kind in ("priest", "memur", "katip", "merchant")
    outer, inner = _beard_pts(H, g, kind, long_)
    R = H.R
    o = ""
    d = _closed(outer, inner)
    if hi:
        o += f'<path d="{d}" fill="{shade(bcol, -0.1)}" filter="{D.blur(0.025 * R)}" opacity="0.8"/>'
    o += f'<path d="{d}" fill="{gx(D, bcol, lx)}"/>'
    if hi:
        rnd = rnd or random.Random(5)
        poly = outer + inner
        cl = D.clip(f'<path d="{d}"/>')
        fl = lambda x, y: math.pi / 2 + (x - H.ox) / R * -0.45
        o += f'<g clip-path="{cl}">' + _strands(rnd, 380 if long_ else 300, _inpoly(poly), fl, (0.08 * R, 0.22 * R),
                                                (0.007 * R, 0.016 * R), [shade(bcol, -0.2), shade(bcol, 0.1), shade(bcol, 0.2), bcol],
                                                0.55, 0.3) + "</g>"
        o += _strands(rnd, 40, _inpoly(outer[:5] + outer[-5:]), fl, (0.05 * R, 0.12 * R), (0.006 * R, 0.01 * R),
                      [shade(bcol, 0.05)], 0.4, 0.3)
    else:
        for i in range(6):
            x = -0.45 + i * 0.18
            a, b = H.P(x, 1.0, 0.7), H.P(x * 0.8, 1.45 if not long_ else 2.2, 0.6)
            o += f'<path d="M{_p(a)} L{_p(b)}" stroke="{shade(bcol, 0.12)}" stroke-width="{max(0.025 * R, 0.4 / k):.2f}" opacity="0.4"/>'
    return o


def _moustache(D, H, g, bcol, lx, hi, k=4.0):
    my, nb = g["mouth_y"], g["nose_base"]
    o = ""
    R = H.R
    for sd in (-1, 1):
        # Inner bottom arch clears the upper lip so open speech visemes remain readable
        pts = [H.S(0.0, nb + 0.04, 0.12), H.S(sd * 0.16, nb + 0.05, 0.1), H.S(sd * 0.32, my - 0.11, 0.07),
               H.S(sd * 0.43, my + 0.04, 0.05), H.S(sd * 0.36, my - 0.005, 0.05), H.S(sd * 0.22, my - 0.065, 0.08),
               H.S(0.0, my - 0.075, 0.1)]
        o += f'<path d="{_closed(pts)}" fill="{gx(D, shade(bcol, 0.02), lx)}"/>'
        if hi:
            for i in range(14):
                t = i / 13
                a = _lerp(pts[0], pts[2], t)
                b = _lerp(pts[6], pts[3], t)
                o += f'<path d="M{_p(a)} Q{_p(_lerp(a, b, 0.5))} {_p(b)}" stroke="{shade(bcol, 0.15 if i % 2 else -0.1)}" stroke-width="{0.012 * R:.2f}" fill="none" opacity="0.6"/>'
    return o


def _mouth_group(D, fid, H, g, ex, skin, fem, child, lx, k, hi=False, keys=("rest",), light=None, ex_list=None):
    R = H.R
    mc = H.S(0, g["mouth_y"], 0.05)
    multi = ex_list and len(ex_list) > 1
    o = f'<g id="{fid}-agiz" transform="translate({mc[0]:.2f},{mc[1]:.2f})">'
    for vk in keys:
        st = '' if vk == "rest" else ' style="display:none"'
        if vk == "rest" and multi:
            inner = ""
            for idx_e, ename in enumerate(ex_list):
                est = '' if idx_e == 0 else ' style="display:none"'
                ebody = (_mouth_hi(D, H, g, "rest", EXPR[ename], skin, fem, child, lx, light) if hi
                         else _mouth_lo(D, H, g, "rest", EXPR[ename], skin, fem, child, lx, k))
                inner += f'<g id="{fid}-agiz-rest-{ename}"{est}>{ebody}</g>'
            o += f'<g id="{fid}-agiz-rest" transform="translate({-mc[0]:.2f},{-mc[1]:.2f})"{st}>{inner}</g>'
        else:
            body = _mouth_hi(D, H, g, vk, ex, skin, fem, child, lx, light) if hi else _mouth_lo(D, H, g, vk, ex, skin, fem, child, lx, k)
            o += f'<g id="{fid}-agiz-{vk}" transform="translate({-mc[0]:.2f},{-mc[1]:.2f})"{st}>{body}</g>'
    return o + "</g>"


def _mouth_lo(D, H, g, vk, ex, skin, fem, child, lx, k):
    R = H.R
    m = _mouth_geom(H, g, vk, ex)
    lip = _lipcol(skin, fem, child)
    lwid = max(0.035 * R, 0.55 / k)
    o = ""
    small = R * k < 11
    if not small:
        if m["rnd"]:
            o += f'<path d="{_closed(m["ot"])} {_closed(m["ob"][::-1])}" fill="{lip}"/>'
        else:
            o += f'<path d="{_closed(m["ot"], m["it"][::-1])}" fill="{shade(lip, -0.08)}"/>'
            o += f'<path d="{_closed(m["ib"], m["ob"][::-1])}" fill="{lip}"/>'
            lo = m["pt"](0, g["lip_lo"] * 1.9 + m["op"] * 0.7, 0)
            o += f'<ellipse cx="{lo[0]:.2f}" cy="{lo[1]:.2f}" rx="{0.17 * R:.2f}" ry="{0.04 * R:.2f}" fill="{shade(skin, -0.25)}" opacity="0.3"/>'
    if m["op"] > 0.001:
        o += f'<path d="{_closed(m["it"], m["ib"][::-1])}" fill="#2a0c0a"/>'
        v = m["v"]
        if v.get("tongue"):
            t = m["pt"](0, m["op"] * 0.48)
            o += f'<ellipse cx="{t[0]:.2f}" cy="{t[1]:.2f}" rx="{m["mw"] * 0.5 * R:.2f}" ry="{m["op"] * 0.2 * R:.2f}" fill="#9a3e38"/>'
        tt = v.get("tt", 0)
        if tt:
            us = [-0.7 + 1.4 * i / 8 for i in range(9)]
            a = [m["pt"](u, -m["op"] * 0.3 * (1 - u * u) ** 0.6 * (0.42 / 0.3 if m["rnd"] else 1) + 0.004) for u in us]
            b = [(p[0], p[1] + tt * R * (1 - abs(us[i]) ** 3) ** 0.5) for i, p in enumerate(a)]
            o += f'<path d="{_closed(a, b[::-1])}" fill="#e2d8c8"/>'
        tb = v.get("tb", 0)
        if tb:
            us = [-0.6 + 1.2 * i / 8 for i in range(9)]
            a = [m["pt"](u, m["op"] * 0.7 * (1 - u * u) ** 0.75 - 0.004) for u in us]
            b = [(p[0], p[1] - tb * R * (1 - abs(us[i]) ** 3) ** 0.5) for i, p in enumerate(a)]
            o += f'<path d="{_closed(a, b[::-1])}" fill="#cfc4b2"/>'
        if v.get("fv"):
            us = [-0.65 + 1.3 * i / 8 for i in range(9)]
            a = [m["pt"](u, -0.004) for u in us]
            b = [(p[0], p[1] + 0.05 * R) for p in a]
            o += f'<path d="{_closed(a, b[::-1])}" fill="#e2d8c8"/>'
    else:
        lw = lwid * (1.5 if m["v"].get("press") else 1.0)
        o += f'<path d="{_open(m["it"])}" stroke="#3a1612" stroke-width="{lw:.2f}" fill="none" stroke-linecap="round" opacity="0.85"/>'
    return o


# ================================================================ hands (figure units)
def _hand(D, x, y, ang, style, skin, lx, tside=1, sc=1.0):
    sk = gx(D, skin, lx)
    dk = shade(skin, -0.22)
    o = f'<g transform="translate({x:.2f},{y:.2f}) rotate({ang:.1f}) scale({tside * sc:.3f},{sc:.3f})">'
    if style == "point":
        fist = [(-1.15, 0), (-1.55, 1.6), (-1.6, 3.2), (-1.2, 4.5), (-0.2, 4.9), (0.9, 4.6), (1.35, 3.3), (1.25, 1.5), (1.05, 0)]
        o += f'<path d="{limb([(0.55, 3.6), (0.62, 5.8), (0.66, 8.2)], [0.5, 0.45, 0.36])}" fill="{sk}"/>'
        o += f'<path d="{_closed(fist)}" fill="{sk}"/>'
        o += f'<path d="M-1.3,3.3 Q-0.4,4.2 0.3,3.9 M-1.4,2.3 Q-0.5,3.1 0.2,2.9" stroke="{dk}" stroke-width="0.14" fill="none" opacity="0.55"/>'
        o += f'<path d="{limb([(0.9, 1.3), (1.45, 2.8), (1.0, 3.9)], [0.58, 0.5, 0.4])}" fill="{sk}"/>'
    elif style == "open":
        palm = [(-1.2, 0), (-1.7, 1.6), (-1.75, 3.5), (1.55, 3.6), (1.55, 1.6), (1.1, 0)]
        for fx, L in ((-1.25, 2.6), (-0.42, 3.2), (0.4, 3.1), (1.18, 2.5)):
            o += f'<path d="{limb([(fx, 3.2), (fx * 1.08, 3.2 + L * 0.55), (fx * 1.15, 3.2 + L)], [0.44, 0.4, 0.32])}" fill="{sk}"/>'
        o += f'<path d="{_closed(palm)}" fill="{sk}"/>'
        o += f'<path d="{limb([(1.1, 0.9), (2.1, 2.2), (2.5, 3.4)], [0.55, 0.47, 0.38])}" fill="{sk}"/>'
        o += f'<path d="M-1.5,3.4 Q0,3.8 1.5,3.4" stroke="{dk}" stroke-width="0.14" fill="none" opacity="0.45"/>'
    elif style == "fist":
        fist = [(-1.2, 0), (-1.65, 1.5), (-1.75, 3.1), (-1.2, 4.2), (0.2, 4.5), (1.4, 3.9), (1.6, 2.4), (1.2, 0)]
        o += f'<path d="{_closed(fist)}" fill="{sk}"/>'
        o += f'<path d="M-1.4,3.0 Q0,3.6 1.3,3.1 M-1.2,2.0 Q0,2.6 1.3,2.1" stroke="{dk}" stroke-width="0.14" fill="none" opacity="0.5"/>'
    else:   # relaxed, fingers together, a little curled
        out = [(-1.1, 0), (-1.45, 1.8), (-1.55, 3.6), (-1.35, 5.5), (-0.85, 6.9), (-0.15, 7.3), (0.5, 7.0), (0.95, 5.9),
               (1.2, 4.3), (1.3, 2.7), (1.15, 1.1), (1.0, 0)]
        o += f'<path d="{_closed(out)}" fill="{sk}"/>'
        o += f'<path d="M-0.55,4.3 Q-0.45,5.6 -0.2,6.9 M0.3,4.2 Q0.4,5.4 0.5,6.5" stroke="{dk}" stroke-width="0.13" fill="none" opacity="0.45"/>'
        o += f'<path d="{limb([(0.85, 1.1), (1.55, 2.7), (1.45, 4.1)], [0.6, 0.52, 0.4])}" fill="{sk}"/>'
    o += f'<path d="M-1.1,0.1 Q0,0.5 1.0,0.1" stroke="{dk}" stroke-width="0.2" fill="none" opacity="0.35"/>'
    return o + "</g>"


def _arm_pose(pose, side, sw, hipw, sit):
    """-> E (elbow), W (wrist), hand style, hand angle override (deg or None), thumb side, behind?"""
    shx = side * (sw - 0.6)
    if pose == "down" and sit:
        pose = "lap"
    if pose in ("point", "reach") and side < 0:
        pose = "down"
    if pose == "clasp":
        return (side * (sw + 1.2), -63.5), (side * 2.6, -54.5), "relax", None, -side, False
    if pose == "hips":
        return (side * (sw + 7.6), -64.5), (side * (hipw + 0.6), -52.0), "fist", side * 35.0, -side, False
    if pose == "point":
        return (shx + 12.5, -83.5), (shx + 24.0, -87.5), "point", None, 1, False
    if pose == "reach":
        return (shx + 6.5, -67.0), (shx + 14.5, -64.5), "open", None, 1, False
    if pose == "hold":
        return (side * (sw + 1.8), -63.0), (side * 4.8, -58.0), "relax", side * 70.0, side, False
    if pose == "lap":
        return (side * (sw + 1.4), -63.0), (side * 6.8, -51.0), "relax", side * 40.0, -side, False
    if pose == "staff":   # forearm forward, fist round an upright staff
        return (side * (sw + 2.4), -63.5), (side * (sw + 5.6), -60.5), "fist", -side * 90.0, side, False
    if pose == "behind":
        return (side * (sw + 0.8), -63.0), (side * (sw - 3.6), -50.5), None, None, 1, True
    return (side * (sw + 1.5), -62.5), (side * (sw + 1.05), -47.5), "relax", None, -side, False


def _arm(D, fid, aid, side, pose, sw, hipw, sit, sleeve, skin, lx, wscale, cuff_col=None, mid=0.55, staff=None):
    shx = side * (sw - 0.6)
    S = (shx, -79.5)
    E, Wr, hst, hang, tside, behind = _arm_pose(pose, side, sw, hipw, sit)
    o = ""
    if staff:     # held prop lives in the arm group, so it follows every arm swing; top end = staff units above ground
        sx = Wr[0] + side * 2.3 * wscale
        col = staff if isinstance(staff, str) else "#5a3e24"
        top = -(staff if isinstance(staff, (int, float)) and not isinstance(staff, bool) else 104)
        o += (f'<line x1="{sx:.2f}" y1="0" x2="{sx + side * 0.6:.2f}" y2="{top:.1f}" stroke="{shade(col, -0.35)}" stroke-width="2.3" stroke-linecap="round"/>'
              f'<line x1="{sx - side * 0.25:.2f}" y1="-1" x2="{sx + side * 0.35:.2f}" y2="{top + 1:.1f}" stroke="{col}" stroke-width="1.3" stroke-linecap="round"/>'
              f'<line x1="{sx - side * 0.45:.2f}" y1="-2" x2="{sx + side * 0.15:.2f}" y2="{top + 2:.1f}" stroke="{shade(col, 0.3)}" stroke-width="0.35" opacity="0.6"/>')
    if hst:
        dx, dy = Wr[0] - E[0], Wr[1] - E[1]
        ang = hang if hang is not None else math.degrees(math.atan2(-dx, dy))
        o += _hand(D, Wr[0], Wr[1] - 0.4, ang, hst, skin, lx, tside, 0.95 * wscale)
    if staff and hst:   # fingers closing round the front of the staff -> it reads as gripped, not touching
        fy = Wr[1] - 0.4
        for k, dy in enumerate((-1.25, 0.0, 1.25)):
            o += (f'<rect x="{sx - 1.6:.2f}" y="{fy + dy - 0.62:.2f}" width="3.2" height="1.24" rx="0.62" fill="{gx(D, skin, lx)}"/>'
                  f'<path d="M{sx - 1.4:.2f},{fy + dy + 0.62:.2f} H{sx + 1.4:.2f}" stroke="{shade(skin, -0.3)}" stroke-width="0.16" opacity="0.6"/>')
    w = [3.35 * wscale, 3.0 * wscale, 2.6 * wscale, 2.25 * wscale, 1.85 * wscale]
    cen = [S, _lerp(S, E, 0.5), E, _lerp(E, Wr, 0.5), Wr]
    o += f'<circle cx="{S[0]:.2f}" cy="{S[1] + 1.1:.2f}" r="{3.0 * wscale:.2f}" fill="{shade(sleeve, -0.03)}"/>'
    o += f'<path d="{limb(cen, w)}" fill="{gx(D, sleeve, lx, 1.0, mid)}"/>'
    # elbow crease when bent
    v1 = (E[0] - S[0], E[1] - S[1])
    v2 = (Wr[0] - E[0], Wr[1] - E[1])
    bend = abs(math.atan2(v1[0] * v2[1] - v1[1] * v2[0], v1[0] * v2[0] + v1[1] * v2[1]))
    if bend > 0.5:
        o += f'<circle cx="{E[0]:.2f}" cy="{E[1]:.2f}" r="{1.0 * wscale:.2f}" fill="{shade(sleeve, -0.25)}" opacity="0.35"/>'
    if hst:
        cw = limb([_lerp(E, Wr, 0.86), Wr], [1.95 * wscale, 1.9 * wscale])
        o += f'<path d="{cw}" fill="{cuff_col or shade(sleeve, -0.1)}"/>'
    o += f'<path d="{_open([_lerp(S, E, 0.15), _lerp(S, E, 0.8)])}" stroke="{shade(sleeve, -0.25)}" stroke-width="0.5" fill="none" opacity="0.3"/>'
    g = f'<g id="{fid}-{aid}" transform="translate({S[0]:.2f},{S[1]:.2f})"><g transform="translate({-S[0]:.2f},{-S[1]:.2f})">{o}</g></g>'
    return g, behind


# ================================================================ torso / garments (figure units)
def _torso(D, kind, xtra, shirt, vest, cloak, sw, hipw, lx, back, mid, ox, hem):
    s = ""

    def G(c, k=1.0):
        return gx(D, c, lx, k, mid)
    long_ = xtra in ("dress", "robe")
    yc = cloak or vest if xtra == "cloak" else vest
    if back and xtra == "dress":
        yc = shirt
    # shoulder yoke: trapezius slope from the neck to the shoulder points
    s += (f'<path d="M{-sw:.2f},-79.4 C{-sw * 0.72:.2f},-81.6 -4.6,-82.6 -2.6,-83.4 L2.6,-83.4 C4.6,-82.6 {sw * 0.72:.2f},-81.6 '
          f'{sw:.2f},-79.4 Z" fill="{G(yc)}"/>')
    if xtra == "dress":
        body = limb([(0, -80), (0, -70), (0, -55), (0, -40), (0, -20), (0, hem)], [sw - 0.6, 9.4, 8.0, 10.6, 12.6, 14.0])
        s += f'<path d="{body}" fill="{G(shirt)}"/>'
        apron = limb([(ox * 0.3, -54), (ox * 0.3, -40), (ox * 0.2, -20), (0, hem + 2)], [7.2, 8.6, 9.6, 10.2])
        s += f'<path d="{apron}" fill="{G(vest)}"/>'
        for k in range(4):
            yy = -44 + k * 9
            s += f'<path d="M{-8.6 - k * 0.3:.1f},{yy} L{8.6 + k * 0.3:.1f},{yy}" stroke="#c89a4a" stroke-width="0.8" opacity="0.55"/>'
        s += f'<path d="{limb([(0, -80), (0, -68), (0, -56)], [sw - 0.4, 9.6, 8.4])}" fill="{G(shade(vest, -0.05))}" opacity="0.94"/>'
        s += f'<path d="M{-3.2 + ox:.2f},-80 L{ox:.2f},-66 L{3.2 + ox:.2f},-80 Z" fill="{G(shirt)}"/>'
        s += f'<path d="M{-3.0 + ox:.2f},-79.6 Q{ox:.2f},-77.4 {3.0 + ox:.2f},-79.6" stroke="#9a2a24" stroke-width="0.7" fill="none" stroke-dasharray="0.6 0.4"/>'
    elif xtra == "robe" or xtra == "cloak" or kind == "priest":
        flare = 15.5 if xtra != "cloak" else 16.5
        hm = hem if hem is not None else -13
        body = limb([(0, -80), (0, -70), (0, -55), (0, -40), (0, -24), (0, hm)], [sw, 10.2, 9.0, 10.6, 12.8, flare])
        if xtra == "cloak":
            cc = cloak or vest
            s += f'<path d="{limb([(0, -80), (0, -60), (0, -42)], [7.0, 8.2, 8.8])}" fill="{G(shirt)}"/>'
            s += f'<path d="M-8.8,-44 L8.8,-44 L8.6,-41 L-8.6,-41 Z" fill="#7a3a2a"/>'
            s += f'<path d="{body}" fill="{G(cc)}"/>'
            s += f'<path d="M{-3.4 + ox:.2f},-79 C{-4.2 + ox:.2f},-60 {-5.2 + ox:.2f},-40 {-5.8 + ox:.2f},{hm:.1f} L{5.8 + ox:.2f},{hm:.1f} C{5.2 + ox:.2f},-40 {4.2 + ox:.2f},-60 {3.4 + ox:.2f},-79 Z" fill="{G(shirt)}"/>'
            for sd in (-1, 1):
                s += f'<path d="M{sd * 5.8 + ox:.2f},{hm:.1f} C{sd * 5.2 + ox:.2f},-40 {sd * 4.2 + ox:.2f},-60 {sd * 3.4 + ox:.2f},-79" stroke="{shade(cc, -0.25)}" stroke-width="0.9" fill="none"/>'
                s += f'<path d="M{sd * 8:.1f},-76 C{sd * 9.5:.1f},-55 {sd * 11:.1f},-35 {sd * 12.5:.1f},{hm + 2:.1f}" stroke="{shade(cc, -0.2)}" stroke-width="0.8" fill="none" opacity="0.45"/>'
            s += f'<path d="M-9,-80.5 C-4,-82.5 4,-82.5 9,-80.5 C5,-79 -5,-79 -9,-80.5 Z" fill="{shade(cc, 0.06)}"/>'
            s += f'<circle cx="{ox:.2f}" cy="-79.2" r="0.8" fill="#c8a24a"/>'
        else:
            s += f'<path d="{body}" fill="{G(vest)}"/>'
            if kind != "priest":
                s += f'<path d="M{-1.5 + ox:.2f},-80 L{-2.2 + ox:.2f},{hm:.1f} L{2.2 + ox:.2f},{hm:.1f} L{1.5 + ox:.2f},-80 Z" fill="{G(shade(shirt, -0.08))}" opacity="0.9"/>'
                belt = "#c8a24a" if kind == "yeniceri" else shade(vest, -0.22)
                s += f'<path d="M-9.4,-55.5 L9.4,-55.5 L9.6,-51.5 L-9.6,-51.5 Z" fill="{G(belt)}"/>'
                if kind == "yeniceri":
                    s += f'<rect x="{ox - 1.4:.2f}" y="-55.7" width="2.8" height="4.4" rx="0.5" fill="#e0c060"/>'
                    for k in range(4):
                        s += f'<path d="M{ox - 3.6:.2f},{-76 + k * 4.5} L{ox + 3.6:.2f},{-76 + k * 4.5}" stroke="#c8a24a" stroke-width="0.55" opacity="0.85"/>'
                s += f'<path d="M{-2.6 + ox:.2f},-80 L{ox:.2f},-72 L{2.6 + ox:.2f},-80" stroke="{shade(shirt, -0.2)}" stroke-width="0.6" fill="none"/>'
                if kind == "memur":
                    for sd in (-1, 1):
                        s += f'<path d="M{sd * 3 + ox:.2f},-80.5 C{sd * 5 + ox:.2f},-70 {sd * 3.6 + ox:.2f},-50 {sd * 3.2 + ox:.2f},{hm:.1f}" stroke="#6a4a30" stroke-width="1.8" fill="none"/>'
            else:
                s += f'<path d="M{ox:.2f},-80 L{ox:.2f},{hm:.1f}" stroke="#3a3436" stroke-width="0.5" opacity="0.6"/>'
                s += f'<path d="M{ox - 1.4:.2f},-72 L{ox + 1.4:.2f},-72 M{ox:.2f},-73.4 L{ox:.2f},-68.6" stroke="#c8a24a" stroke-width="0.8"/>'
                s += f'<path d="M{ox - 2.4:.2f},-80.5 Q{ox:.2f},-76 {ox + 2.4:.2f},-80.5" stroke="#c8a24a" stroke-width="0.25" fill="none" opacity="0.7"/>'
    else:
        shirt_p = limb([(0, -80), (0, -70), (0, -56), (0, -46), (0, -36)], [sw, 10.4, 9.0, 10.2, 11.0])
        s += f'<path d="{shirt_p}" fill="{G(shirt)}"/>'
        sc_ = SASH.get(kind, "#7a3a2a")
        s += f'<path d="M-9.1,-56.5 L9.1,-56.5 L9.4,-51.5 L-9.4,-51.5 Z" fill="{G(sc_)}"/>'
        s += f'<path d="M{ox - 0.6:.2f},-52 l-0.8,4.5 l1.4,0 Z M{ox + 0.4:.2f},-52 l0.6,4 l1.2,-0.3 Z" fill="{shade(sc_, -0.1)}"/>'
        for side in (-1, 1):
            vp = f"M{side * 3.2 + ox:.1f},-80.5 C{side * 4.2 + ox:.1f},-70 {side * 4.6 + ox:.1f},-62 {side * 4.8 + ox:.1f},-57 L{side * 9.2:.1f},-57 C{side * 9.8:.1f},-66 {side * 10.6:.1f},-74 {side * sw:.1f},-80 Z"
            s += f'<path d="{vp}" fill="{G(vest)}"/>'
            s += f'<path d="M{side * 3.2 + ox:.1f},-80.5 C{side * 4.2 + ox:.1f},-70 {side * 4.6 + ox:.1f},-62 {side * 4.8 + ox:.1f},-57" stroke="{shade(vest, 0.12)}" stroke-width="0.35" fill="none" opacity="0.7"/>'
        s += f'<path d="M{-2.6 + ox:.2f},-80.5 L{ox:.2f},-75 L{2.6 + ox:.2f},-80.5" stroke="{shade(shirt, -0.25)}" stroke-width="0.6" fill="none"/>'
        s += f'<path d="M-10.6,-36.4 C-4,-35 4,-35 11,-36.4" stroke="{shade(shirt, -0.2)}" stroke-width="0.7" fill="none" opacity="0.6"/>'
    fc = shade(vest if long_ or xtra == "cloak" else shirt, -0.25)
    s += f'<path d="M-4.5,-50 C-5,-42 -6,-34 -6.8,-26 M5,-48 C5.6,-40 6.4,-32 7.4,-24" stroke="{fc}" stroke-width="0.8" fill="none" opacity="{0.4 if long_ or xtra else 0.25}"/>'
    if back and (xtra in ("cloak", "robe", "dress")):
        hm = hem if hem is not None else -13
        bc = cloak or (vest if xtra != "dress" else shirt)
        s += f'<path d="{limb([(0, -80), (0, -70), (0, -55), (0, -40), (0, -24), (0, hm)], [sw, 10.2, 9.0, 10.6, 12.8, 16])}" fill="{G(bc)}"/>'
        s += f'<path d="M0,-78 C0.4,-60 0.2,-40 0,{hm + 2:.1f}" stroke="{shade(bc, -0.22)}" stroke-width="0.8" fill="none" opacity="0.5"/>'
        if xtra == "dress":
            s += f'<path d="{limb([(0, -56), (0, -40), (0, -20), (0, hm + 2)], [8.0, 10.0, 11.6, 12.4])}" fill="{G(vest)}" opacity="0.9"/>'
            s += f'<path d="M-9,-56 L9,-56 L9.2,-53 L-9.2,-53 Z" fill="{shade(vest, -0.2)}"/>'
        if xtra == "robe" and kind != "priest":
            belt = "#c8a24a" if kind == "yeniceri" else shade(vest, -0.22)
            s += f'<path d="M-9.4,-55.5 L9.4,-55.5 L9.6,-51.5 L-9.6,-51.5 Z" fill="{G(belt)}"/>'
    elif back:
        s += f'<path d="{limb([(0, -80), (0, -68), (0, -57)], [sw - 0.2, 10.2, 9.0])}" fill="{G(vest)}"/>'
        s += f'<path d="M0,-79 L0,-58" stroke="{shade(vest, -0.25)}" stroke-width="0.6" opacity="0.5"/>'
        s += f'<path d="M-9.1,-56.5 L9.1,-56.5 L9.4,-51.5 L-9.4,-51.5 Z" fill="{G(SASH.get(kind, "#7a3a2a"))}"/>'
    return s


def trou_c(kind):
    return KINDS[kind][2]


def _legs_stand(D, fid, kind, trou, lx, stance, hipw):
    s = ""
    for side, lid in ((-1, "kb"), (1, "kf")):
        bend = stance if (side == 1) else 0.0
        hx = side * 4.3
        kx = side * 4.0 + bend * 1.2
        ax = side * 3.8 + bend * 0.4
        pts = [(hx, -47), (hx * 0.98 + bend * 0.5, -36), (kx, -25), (kx * 0.99, -17), (ax, -3)]
        wd = [4.9, 4.2, 3.2, 3.5, 2.0]
        leg = f'<path d="{limb(pts, wd)}" fill="{gx(D, trou, lx)}"/>'
        if kind == "yeniceri":
            leg += f'<path d="{limb([(kx, -22), (kx * 0.99, -14), (ax, -3)], [3.6, 3.7, 2.4])}" fill="{gx(D, "#c99a32", lx)}"/>'
        leg += f'<path d="{limb([(kx, -24.5), (kx, -25.5)], [3.3, 3.3])}" fill="{shade(trou, -0.2)}" opacity="0.35"/>'
        shoe = "#2a1e16" if kind != "yeniceri" else "#a8801e"
        leg += f'<path d="M{ax - 2.6:.2f},-3.2 C{ax - 3.2:.2f},-0.4 {ax - 2:.2f},0.4 {ax:.2f},0.4 C{ax + 2:.2f},0.4 {ax + 3.2:.2f},-0.4 {ax + 2.6:.2f},-3.2 Z" fill="{shoe}"/>'
        s += f'<g id="{fid}-{lid}" transform="translate({hx:.2f},-47)"><g transform="translate({-hx:.2f},47)">{leg}</g></g>'
    return s


def _legs_sit(D, fid, kind, xtra, shirt, vest, trou, cloak, lx, back, fem):
    """Seated, front view: thighs foreshortened toward the camera, knees, shins down to the feet (y=0)."""
    s = ""
    shoe = "#2a1e16" if kind != "yeniceri" else "#a8801e"
    legs = ""
    for side, lid in ((-1, "kb"), (1, "kf")):
        kx = side * 5.6
        o = ""
        if not back:
            o += f'<path d="{limb([(kx, -25.5), (kx * 0.98, -14), (kx * 0.96, -3.2)], [3.3, 3.0, 2.1])}" fill="{gx(D, trou, lx)}"/>'
            if kind == "yeniceri":
                o += f'<path d="{limb([(kx, -21), (kx * 0.98, -12), (kx * 0.96, -3.2)], [3.4, 3.2, 2.4])}" fill="{gx(D, "#c99a32", lx)}"/>'
            o += f'<ellipse cx="{kx * 0.96:.2f}" cy="-1.4" rx="2.7" ry="1.75" fill="{shoe}"/>'
            o += f'<ellipse cx="{kx * 0.96:.2f}" cy="-2.2" rx="1.6" ry="0.6" fill="{shade(shoe, 0.12)}" opacity="0.6"/>'
            # thigh seen end-on + knee cap
            o += f'<ellipse cx="{kx:.2f}" cy="-29.5" rx="5.2" ry="5.4" fill="{gx(D, trou, lx)}"/>'
            o += f'<ellipse cx="{kx + side * 0.3:.2f}" cy="-26.6" rx="3.5" ry="2.2" fill="{shade(trou, 0.06)}" opacity="0.55"/>'
            o += f'<path d="M{kx - 3.4:.2f},-24.6 Q{kx:.2f},-22.8 {kx + 3.4:.2f},-24.6" stroke="{shade(trou, -0.25)}" stroke-width="0.7" fill="none" opacity="0.5"/>'
        legs += f'<g id="{fid}-{lid}" transform="translate({side * 4.4:.2f},-30)"><g transform="translate({-side * 4.4:.2f},30)">{o}</g></g>'
    s += legs
    # lap garment from the waist (y -34.5) down
    if back:
        bc = cloak or (vest if xtra in ("robe", "cloak") else shirt)
        s += f'<path d="{limb([(0, -35), (0, -29), (0, -25)], [10.2, 12.2, 12.6])}" fill="{gx(D, bc, lx)}"/>'
        return s
    if xtra == "dress":
        sk = [(-10.0, -35), (-12.6, -27), (-12.4, -20), (-13.8, -4.6), (13.8, -4.6), (12.4, -20), (12.6, -27), (10.0, -35)]
        s += f'<path d="{_closed(sk)}" fill="{gx(D, shirt, lx)}"/>'
        ap = [(-7.8, -35), (-9.6, -27), (-9.4, -20), (-9.8, -7.5), (9.8, -7.5), (9.4, -20), (9.6, -27), (7.8, -35)]
        s += f'<path d="{_closed(ap)}" fill="{gx(D, vest, lx)}"/>'
        for k in range(3):
            yy = -20 + k * 5.5
            s += f'<path d="M{-9.4:.1f},{yy} L{9.4:.1f},{yy}" stroke="#c89a4a" stroke-width="0.8" opacity="0.55"/>'
        s += f'<path d="M-6,-24.5 Q0,-22.6 6,-24.5" stroke="{shade(vest, -0.3)}" stroke-width="0.8" fill="none" opacity="0.5"/>'
        s += f'<path d="M-3,-20 C-3.4,-14 -3.6,-10 -3.8,-7.6 M3.4,-21 C3.6,-15 3.8,-11 4,-7.6" stroke="{shade(vest, -0.3)}" stroke-width="0.6" fill="none" opacity="0.4"/>'
        for side in (-1, 1):
            s += f'<ellipse cx="{side * 5.4:.2f}" cy="-1.5" rx="2.6" ry="1.6" fill="{shoe}"/>'
    elif xtra == "robe" or kind == "priest":
        cc = vest
        rb = [(-9.8, -35), (-12.4, -28), (-12.2, -20), (-13.0, -5.5), (13.0, -5.5), (12.2, -20), (12.4, -28), (9.8, -35)]
        s += f'<path d="{_closed(rb)}" fill="{gx(D, cc, lx)}"/>'
        s += f'<path d="M-11,-26 Q0,-22 11,-26" stroke="{shade(cc, 0.1)}" stroke-width="0.9" fill="none" opacity="0.4"/>'
        s += f'<path d="M0,-24 L0,-5.6 M-5.4,-23 C-5.8,-15 -6.4,-10 -7,-5.6 M5.4,-23 C5.8,-15 6.4,-10 7,-5.6" stroke="{shade(cc, -0.25)}" stroke-width="0.7" fill="none" opacity="0.45"/>'
        if kind != "priest":
            s += f'<path d="M-1.6,-35 L-2.2,-24 L2.2,-24 L1.6,-35 Z" fill="{gx(D, shade(shirt, -0.08), lx)}" opacity="0.85"/>'
    elif xtra == "cloak":
        cc = cloak or vest
        s += f'<path d="{_closed([(-8.8, -35), (-10.4, -30), (-9.6, -26.5), (9.6, -26.5), (10.4, -30), (8.8, -35)])}" fill="{gx(D, shirt, lx)}"/>'
        for side in (-1, 1):
            cl = [(side * 9.0, -35), (side * 13.4, -26), (side * 14.6, -12), (side * 10.8, -11), (side * 10.6, -24), (side * 8.2, -30)]
            s += f'<path d="{_closed(cl)}" fill="{gx(D, cc, lx)}"/>'
    else:
        st = [(-9.4, -35), (-10.8, -32.4), (-9.6, -30.4), (0, -29.4), (9.6, -30.4), (10.8, -32.4), (9.4, -35)]
        s += f'<path d="{_closed(st)}" fill="{gx(D, shirt, lx)}"/>'
        s += f'<path d="M-9.4,-30.6 Q0,-28.8 9.4,-30.6" stroke="{shade(shirt, -0.2)}" stroke-width="0.6" fill="none" opacity="0.6"/>'
    return s


# ================================================================ figure
def figure(D, fid, x, y, h, kind="man", lx=-1, back=False, beard=False, arms="down", walk=False, face_on=True,
           shadow=True, shadow_dx=None, colors=None, op=1.0, cloak=None, skin=SKIN, extra="", turn=None, stance=None,
           face=True, seed=None, expr="neutral", exprs=None, sit=False, staff=None):
    """Painted figure, 100 units tall (scaled to h px), feet at (x, y).

    expr: neutral|sad|worried|stern|angry|determined|fear|surprised|smile|happy.
    exprs: optional list (or "core"/"all") of switchable expressions for dynamic facial acting via stagekit sh.expr().
    arms: down|clasp|hips|point|reach|hold|behind.
    staff=True|length|"#col": front (+x) hand grips an upright staff drawn inside that arm group.
    sit=True: seated front view (seat top at y=-26, feet at 0).  turn -1..1 = 3/4 head/torso turn (+ = toward +x).
    """
    shirt, vest, trou, hk, hc, xtra = KINDS[kind]
    if colors:
        shirt, vest, trou = colors.get("shirt", shirt), colors.get("vest", vest), colors.get("trou", trou)
        hc = colors.get("head", hc)
    rnd = random.Random(seed if seed is not None else fid)
    turn = rnd.uniform(-0.35, 0.35) if turn is None else turn
    stance = rnd.choice((-1, 1)) * rnd.uniform(0.3, 1.0) if stance is None else stance
    child, fem = kind in CHILD, kind in FEM
    hair = rnd.choice(HAIRS)
    if kind == "priest":
        hair = "#8a8580"
    iris_c = rnd.choice(IRISES)
    ex = EXPR.get(expr, EXPR["neutral"])
    sw = 9.6 if fem else 10.8
    hipw = 10.2 if fem else 9.2
    sc = h / 100
    tw = 1 - 0.1 * abs(turn)
    ox = turn * 1.8 * (-1 if back else 1)
    mid = 0.55 - 0.22 * turn * (-lx) * (-1 if back else 1)
    s = f'<g id="{fid}" transform="translate({x:.1f},{y:.1f}) scale({sc:.4f})" opacity="{op}">'
    if shadow:
        sdx = shadow_dx if shadow_dx is not None else -lx * 16
        s += f'<ellipse cx="{sdx * 0.6:.1f}" cy="0.2" rx="{14 + abs(sdx) * 0.45:.1f}" ry="2.8" fill="#140e0a" opacity="0.5" filter="{D.blur(1.2)}"/>'
    hem = {"dress": -2.5, "robe": -7.0}.get(xtra)
    dy = 17.0 if sit else 0.0
    if sit:
        s += _legs_sit(D, fid, kind, xtra, shirt, vest, trou, cloak, lx, back, fem)
    else:
        s += _legs_stand(D, fid, kind, trou, lx, stance, hipw)
    # sleeve colour
    sleeve = shirt
    if xtra == "robe" or kind == "priest":
        sleeve = vest
    if xtra == "cloak":
        sleeve = cloak or vest
    wsc = 0.9 if fem else 1.0
    arm_s = {}
    for side, aid in ((-1, "ab"), (1, "af")):
        pose = "staff" if (staff and aid == "af") else arms
        g_, behind = _arm(D, fid, aid, side, pose, sw * tw, hipw, sit, sleeve, skin, lx, wsc, mid=mid,
                          staff=staff if aid == "af" else None)
        if back:     # seen from behind: hands in front are hidden by the body, hands behind the back show
            behind = pose in ("clasp", "hold", "lap") or (sit and pose == "down")
        arm_s[aid] = (g_, behind)
    up = f'<g transform="translate(0,{dy:.1f})">' if sit else ""
    for aid in ("ab", "af"):
        if arm_s[aid][1]:
            up += arm_s[aid][0]
    tor = _torso(D, kind, xtra, shirt, vest, cloak, sw, hipw, lx, back, mid, ox, hem)
    if sit:
        cl = D.clip('<rect x="-40" y="-130" width="80" height="78.6"/>')
        tor = f'<g clip-path="{cl}">{tor}</g>'
    up += f'<g transform="scale({tw:.3f},1)">{tor}</g>'
    for aid in ("ab", "af"):
        if not arm_s[aid][1]:
            up += arm_s[aid][0]
    # neck + head
    if child:
        R, chin = 5.75, -86.3
    else:
        R, chin = (4.7 if fem else 4.84), -86.6
    age = "child" if child else "adult"
    g = _fg(age, fem)
    g.update(iris=g["iris"] * 1.12, eye_up=g["eye_up"] * 1.15, eye_lo=g["eye_lo"] * 1.1, brow_w=g["brow_w"] * 1.1)
    _vary(g, random.Random(rnd.random()))
    tab = _ptab(age, fem)
    ye = chin - tab[-1][0] * R
    H = Head(R, 0.0, ye, -turn if back else turn, age, fem, back)
    nk_t = H.P(0, 0.7, -0.15)
    nw = g["neck"] * R
    nk = (f'<path d="M{nk_t[0] - nw:.2f},{nk_t[1]:.2f} C{nk_t[0] - nw:.2f},-84 {-nw * 1.05:.2f},-82 {-nw * 1.15:.2f},-80.2 '
          f'L{nw * 1.15:.2f},-80.2 C{nw * 1.05:.2f},-82 {nk_t[0] + nw:.2f},-84 {nk_t[0] + nw:.2f},{nk_t[1]:.2f} Z" fill="{gx(D, shade(skin, -0.06), lx)}"/>')
    if not back:
        nk += f'<path d="M{nk_t[0] - nw:.2f},{chin + 0.2:.2f} Q{nk_t[0]:.2f},{chin + 2.6:.2f} {nk_t[0] + nw:.2f},{chin + 0.2:.2f} L{nk_t[0] + nw:.2f},{chin - 1:.2f} L{nk_t[0] - nw:.2f},{chin - 1:.2f} Z" fill="{shade(skin, -0.3)}" opacity="0.5"/>'
    up += nk
    ex_list = _norm_exprs(expr, exprs)
    hd = _fig_head(D, fid, H, g, ex, kind, hk, hc, hair, lx, back, beard, face and face_on, skin, fem, child, iris_c,
                   sc, rnd, ex_list=ex_list)
    up += f'<g id="{fid}-bas" transform="translate(0,-86)"><g transform="translate(0,86)">{hd}</g></g>'
    rx = (sw - 0.2) * tw * (1 if lx < 0 else -1)
    up += f'<path d="M{rx:.1f},-80 C{rx * 1.02:.1f},-66 {rx * 0.88:.1f},-56 {rx * 0.86:.1f},-48" stroke="#fff2d6" stroke-width="0.7" fill="none" opacity="0.32"/>'
    if sit:
        up += "</g>"
    s += up
    return s + extra + "</g>"


# ================================================================ portrait (close-ups)
LIGHT = {
    "warm": dict(key="#ffd6a0", sh="#5a3424", rim="#ffeccc", amb="#6a4a3a", ly=-0.7, kop=0.32, shop=0.55),
    "cool": dict(key="#d4e2ff", sh="#2a3448", rim="#eaf2ff", amb="#4a5468", ly=-0.7, kop=0.3, shop=0.6),
    "fire": dict(key="#ff8a36", sh="#2a1008", rim="#ffb060", amb="#3a1c10", ly=0.8, kop=0.42, shop=0.72),
}


def _lightfx(D, d, bbox, lx, L, k=1.0, form=True):
    """Key tint + shadow side + (fire) under-light on a shape, clipped to it."""
    x0, y0, x1, y1 = bbox
    clip = D.clip(f'<path d="{d}"/>')
    o = f'<g clip-path="{clip}">'
    sh, key = L["sh"], L["key"]
    a = L["shop"] * k
    stops = [(0, sh, 0.0), (0.34, sh, 0.0), (0.62, sh, round(min(1, a * 0.55), 2)), (1, sh, round(min(1, a * 1.1), 2))]
    if lx > 0:
        stops = [(round(1 - o_, 2), c, al) for o_, c, al in reversed(stops)]
    o += f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="{D.lin(stops, x1=0, y1=0, x2=1, y2=0)}" style="mix-blend-mode:multiply"/>'
    if L["ly"] > 0:      # fire: light from below -> top falls off
        o += f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" fill="{D.lin([(0, sh, round(a * 0.7, 2)), (0.55, sh, 0.0), (1, sh, 0.0)])}" style="mix-blend-mode:multiply"/>'
    cx = 0.5 + 0.42 * (-1 if lx < 0 else 1)
    cy = 0.5 + 0.38 * L["ly"]
    o += (f'<rect x="{x0:.1f}" y="{y0:.1f}" width="{x1 - x0:.1f}" height="{y1 - y0:.1f}" '
          f'fill="{D.rad([(0, key, round(L["kop"] * k, 2)), (1, key, 0.0)], cx=round(cx, 2), cy=round(cy, 2), r=0.75)}" style="mix-blend-mode:screen"/>')
    return o + "</g>"


def _lit_group(D, gid, inner, bbox, lx, L, k=1.0):
    """Draw `inner` and light it with the key/shadow overlays masked by its own alpha."""
    x0, y0, x1, y1 = bbox
    m = D._id()
    D.raw(f'<mask id="{m}" style="mask-type:alpha" maskUnits="userSpaceOnUse" x="{x0 - 50:.0f}" y="{y0 - 50:.0f}" '
          f'width="{x1 - x0 + 100:.0f}" height="{y1 - y0 + 100:.0f}"><use href="#{gid}"/></mask>')
    fx = _lightfx(D, f"M{x0:.1f},{y0:.1f} H{x1:.1f} V{y1:.1f} H{x0:.1f} Z", bbox, lx, L, k)
    return f'<g id="{gid}">{inner}</g><g mask="url(#{m})">{fx}</g>'


def _rim(D, d, lx, L, w, op=0.75):
    clip = D.clip(f'<path d="{d}"/>')
    st = [(0, L["rim"], 0.0), (0.62, L["rim"], 0.0), (1, L["rim"], op)]
    if lx > 0:
        st = [(0, L["rim"], op), (0.38, L["rim"], 0.0), (1, L["rim"], 0.0)]
    return (f'<g clip-path="{clip}"><path d="{d}" fill="none" stroke="{D.lin(st, x1=0, y1=0, x2=1, y2=0)}" '
            f'stroke-width="{w:.2f}" filter="{D.blur(w * 0.25)}"/></g>')


def _bbox(pts):
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    return (min(xs), min(ys), max(xs), max(ys))


def _eyes_hi(D, pid, H, g, ex, skin, iris_c, lx, L, rnd, fem, child, old, ex_list=None):
    R = H.R
    sh = mix(shade(skin, -0.25), L["sh"], 0.25)
    under, gz, over = "", "", ""
    ec = H.S(0, 0.0, 0)
    alm, irs, lidsh = [], "", ""
    lsd = -1 if lx < 0 else 1
    multi = ex_list and len(ex_list) > 1
    eye_ex = (dict(ex, up=max(EXPR[e]["up"] for e in ex_list), lo=max(EXPR[e]["lo"] for e in ex_list))
              if multi else ex)

    def _eye_over(e_):
        ov, cr_ = "", ""
        for side in (-1, 1):
            Ue, Le = _eye_pts(H, g, side, e_, 11)
            if multi:
                ut, lb_ = _lid_mask_pts(Ue, Le, 0.32 * R)
                ov += f'<path d="{ut}" fill="{skin}"/><path d="{lb_}" fill="{skin}"/>'
            n = len(Ue)
            lash_c = Ue[1:] + [(Ue[-1][0] + side * 0.05 * R, Ue[-1][1] - 0.012 * R)]
            lw_ = [0.012 * R + 0.03 * R * (i / (len(lash_c) - 1)) ** 0.8 for i in range(len(lash_c))]
            lw_[-1] = 0.006 * R
            ov += f'<path d="{limb(lash_c, lw_)}" fill="#1e120c"/>'
            for i in range(4, n, 1):
                p = Ue[i]
                ln = (0.045 + 0.02 * (i / n)) * R * (1.25 if fem else 0.8)
                ov += (f'<path d="M{p[0]:.2f},{p[1]:.2f} q{side * ln * 0.3:.2f},{-ln * 0.6:.2f} {side * ln * 0.75:.2f},{-ln * 0.85:.2f}" '
                       f'stroke="#1e120c" stroke-width="{0.008 * R:.2f}" fill="none" opacity="0.7"/>')
            lo_rim = [(p[0], p[1] + 0.012 * R) for p in Le[1:-1]]
            ov += f'<path d="{_open(lo_rim)}" stroke="{mix(skin, "#e0b0a0", 0.5)}" stroke-width="{0.016 * R:.2f}" fill="none" opacity="0.8"/>'
            lo_sh = [(p[0], p[1] + 0.03 * R) for p in Le[2:]]
            ov += f'<path d="{_open(lo_sh)}" stroke="{sh}" stroke-width="{0.014 * R:.2f}" fill="none" opacity="0.5"/>'
            up = g["eye_up"] * e_["up"]
            crease = [(p[0], p[1] - (0.075 + up * 0.35) * R * (math.sin(math.pi * i / (len(Ue) - 1)) ** 0.6))
                      for i, p in enumerate(Ue)]
            crease = crease[1:]
            cr_ += f'<path d="{_closed(Ue[1:], crease[::-1])}" fill="{shade(skin, -0.02)}" opacity="0.6"/>'
            cr_ += f'<path d="{_open(crease[1:-1])}" stroke="{sh}" stroke-width="{0.016 * R:.2f}" fill="none" opacity="0.55"/>'
            m = crease[len(crease) // 2]
            cr_ += f'<ellipse cx="{m[0]:.2f}" cy="{m[1] + 0.03 * R:.2f}" rx="{0.08 * R:.2f}" ry="{0.025 * R:.2f}" fill="{shade(skin, 0.12)}" opacity="0.35"/>'
            bags = [(p[0], p[1] + (0.06 + (0.03 if old else 0)) * R) for p in Le[2:-1]]
            cr_ += f'<path d="{_open(bags)}" stroke="{sh}" stroke-width="{0.012 * R:.2f}" fill="none" opacity="{0.45 if old else 0.22}"/>'
            if old:
                o_ = Ue[-1]
                for j in range(3):
                    cr_ += (f'<path d="M{o_[0] + side * 0.05 * R:.2f},{o_[1] + (j - 1) * 0.05 * R:.2f} q{side * 0.08 * R:.2f},{(j - 1) * 0.02 * R:.2f} {side * 0.15 * R:.2f},{(j - 1) * 0.05 * R:.2f}" '
                            f'stroke="{sh}" stroke-width="{0.01 * R:.2f}" fill="none" opacity="0.5"/>')
        return ov, cr_

    for side in (-1, 1):
        U, Lw = _eye_pts(H, g, side, eye_ex, 11)
        a = _closed(U, Lw[::-1])
        alm.append(a)
        # closed lid underneath (seen when the goz group squashes in a blink)
        mid_line = [_lerp(u, l_, 0.62) for u, l_ in zip(U, Lw)]
        shadow_side = (side > 0) == (lx < 0)
        lidc = mix(shade(skin, -0.05), L["sh"], 0.3 if shadow_side else 0.06)
        under += f'<path d="{a}" fill="{lidc}"/>'
        under += f'<path d="{_open(mid_line)}" stroke="#2a1810" stroke-width="{0.022 * R:.2f}" fill="none"/>'
        # eyeball
        gz += f'<path d="{a}" fill="{D.rad([(0, "#f1e9df"), (0.6, mix("#e8ddd2", skin, 0.12)), (1, mix("#b8a090", skin, 0.4))], cx=0.5 - 0.12 * side, cy=0.55, r=0.62)}"/>'
        c, rx, ry = _iris(H, g, side)
        ic = iris_c
        irs += (f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{rx:.2f}" ry="{ry:.2f}" '
                f'fill="{D.rad([(0, shade(ic, -0.12)), (0.35, shade(ic, 0.08)), (0.78, ic), (0.92, shade(ic, -0.2)), (1, shade(ic, -0.32))])}"/>')
        for i in range(18):
            an = i / 18 * math.tau + rnd.uniform(-0.1, 0.1)
            irs += (f'<path d="M{c[0] + math.cos(an) * rx * 0.45:.2f},{c[1] + math.sin(an) * ry * 0.45:.2f} '
                    f'L{c[0] + math.cos(an) * rx * 0.9:.2f},{c[1] + math.sin(an) * ry * 0.9:.2f}" '
                    f'stroke="{shade(ic, 0.15 if i % 2 else -0.12)}" stroke-width="{0.008 * R:.2f}" opacity="0.6"/>')
        irs += f'<ellipse cx="{c[0]:.2f}" cy="{c[1]:.2f}" rx="{rx * 0.42:.2f}" ry="{ry * 0.42:.2f}" fill="#0c0806"/>'
        hlx = c[0] + lsd * rx * 0.38
        irs += (f'<ellipse cx="{hlx:.2f}" cy="{c[1] - ry * 0.36:.2f}" rx="{rx * 0.2:.2f}" ry="{ry * 0.17:.2f}" fill="#fffaf0" opacity="0.92"/>'
                f'<circle cx="{c[0] - lsd * rx * 0.3:.2f}" cy="{c[1] + ry * 0.35:.2f}" r="{rx * 0.07:.2f}" fill="#fff" opacity="0.5"/>')
        lidsh += f'<path d="{a}" fill="{D.lin([(0, "#2a1408", 0.6), (0.5, "#2a1408", 0.0)])}"/>'
        if shadow_side:
            lidsh += f'<path d="{a}" fill="{L["sh"]}" opacity="0.3"/>'
        car = U[0]
        lidsh += f'<ellipse cx="{car[0] + side * 0.035 * R:.2f}" cy="{car[1] + 0.005 * R:.2f}" rx="{0.035 * R:.2f}" ry="{0.024 * R:.2f}" fill="#d08a80" opacity="0.8"/>'
    clip = D.clip("".join(f'<path d="{a}"/>' for a in alm))
    kg = 0.11 * R
    if multi:
        kap = f'<g id="{pid}-kapak">'
        lids_sw = f'<g id="{pid}-kapak-ust">'
        for idx_e, ename in enumerate(ex_list):
            st_ = '' if idx_e == 0 else ' style="display:none"'
            ov, cr_ = _eye_over(EXPR[ename])
            kap += f'<g id="{pid}-kapak-{ename}"{st_}>{ov}</g>'
            lids_sw += f'<g id="{pid}-kapak-ust-{ename}"{st_}>{cr_}</g>'
        kap += "</g>"
        lids = lids_sw + "</g>"
        gz_full = (f'<g id="{pid}-goz" transform="translate({ec[0]:.2f},{ec[1]:.2f})"><g transform="translate({-ec[0]:.2f},{-ec[1]:.2f})">'
                   + gz + f'<g clip-path="{clip}"><g transform="translate({ec[0]:.2f},{ec[1]:.2f}) scale({kg:.4f})">'
                   f'<g id="{pid}-bak" transform="translate(0,0)"><g transform="scale({1 / kg:.5f}) translate({-ec[0]:.2f},{-ec[1]:.2f})">'
                   + irs + "</g></g></g>" + lidsh + kap + "</g></g></g>")
    else:
        over, lids = _eye_over(ex)
        gz_full = (f'<g id="{pid}-goz" transform="translate({ec[0]:.2f},{ec[1]:.2f})"><g transform="translate({-ec[0]:.2f},{-ec[1]:.2f})">'
                   + gz + f'<g clip-path="{clip}"><g transform="translate({ec[0]:.2f},{ec[1]:.2f}) scale({kg:.4f})">'
                   f'<g id="{pid}-bak" transform="translate(0,0)"><g transform="scale({1 / kg:.5f}) translate({-ec[0]:.2f},{-ec[1]:.2f})">'
                   + irs + "</g></g></g>" + lidsh + "</g>" + over + "</g></g>")
    return under, gz_full, lids


def _brows_hi(D, pid, H, g, ex, hair, skin, fem, rnd, kind, ex_list=None):
    R = H.R
    bc = mix(hair, "#1a120c", 0.25) if kind != "priest" else "#8a857e"
    if fem:
        bc = mix(hair, skin, 0.15)
    multi = ex_list and len(ex_list) > 1

    def _one(side, e_, seed_val):
        r_ = random.Random(seed_val)
        p, w = _brow_pts(H, g, side, e_, 10)
        s_ = f'<path d="{limb(p, w)}" fill="{bc}" opacity="0.55" filter="{D.blur(0.008 * R)}"/>'
        n = 34 if not fem else 26
        for _ in range(n):
            f = r_.uniform(0.0, 1.0)
            idx = f * (len(p) - 1)
            j = min(len(p) - 2, int(idx))
            q = _lerp(p[j], p[j + 1], idx - j)
            wj = w[j]
            q = (q[0] + r_.uniform(-0.3, 0.3) * wj, q[1] + r_.uniform(-0.6, 0.6) * wj)
            dx, dy = p[j + 1][0] - p[j][0], p[j + 1][1] - p[j][1]
            base = math.atan2(dy, dx)
            if f < 0.25:
                base = -math.pi / 2 + side * 0.5
            ln = r_.uniform(0.05, 0.1) * R * (0.7 if fem else 1.0)
            dxx, dyy = math.cos(base) * ln, math.sin(base) * ln
            s_ += (f'<path d="M{q[0] - dxx * 0.5:.2f},{q[1] - dyy * 0.5:.2f} q{dxx * 0.5:.2f},{dyy * 0.5 - 0.01 * R:.2f} {dxx:.2f},{dyy:.2f}" '
                   f'stroke="{shade(bc, r_.uniform(-0.08, 0.12))}" stroke-width="{0.011 * R:.2f}" fill="none" stroke-linecap="round" opacity="0.8"/>')
        return s_

    o = ""
    for side, sfx in ((-1, "l"), (1, "r")):
        base_seed = rnd.random()
        sc_ = H.S(side * (g["brow_in"] + g["brow_out"]) * 0.5, g["brow_y"], 0.03)
        if multi:
            sw = f'<g id="{pid}-kas-{sfx}-sw">'
            for idx_e, ename in enumerate(ex_list):
                st_ = '' if idx_e == 0 else ' style="display:none"'
                sw += f'<g id="{pid}-kas-{sfx}-{ename}"{st_}>{_one(side, EXPR[ename], base_seed)}</g>'
            inner = sw + "</g>"
        else:
            inner = _one(side, ex, base_seed)
        o += (f'<g id="{pid}-kas-{sfx}" transform="translate({sc_[0]:.2f},{sc_[1]:.2f})">'
              f'<g transform="translate({-sc_[0]:.2f},{-sc_[1]:.2f})">{inner}</g></g>')
    c = H.S(0, g["brow_y"], 0.03)
    return (f'<g id="{pid}-kas" transform="translate({c[0]:.2f},{c[1]:.2f})"><g transform="translate({-c[0]:.2f},{-c[1]:.2f})">'
            f'{o}</g></g>')


def _mouth_hi(D, H, g, vk, ex, skin, fem, child, lx, L):
    R = H.R
    m = _mouth_geom(H, g, vk, ex)
    lip = _lipcol(skin, fem, child)
    if L is not None:
        lip = mix(lip, L["key"], 0.08)
    o = ""
    lo_sh = m["pt"](0, g["lip_lo"] * 2.0 + m["op"] * 0.7, -0.02)
    o += f'<ellipse cx="{lo_sh[0]:.2f}" cy="{lo_sh[1]:.2f}" rx="{0.2 * R:.2f}" ry="{0.05 * R:.2f}" fill="{shade(skin, -0.28)}" opacity="0.35" filter="{D.blur(0.02 * R)}"/>'
    ulip = D.lin([(0, shade(lip, -0.02)), (1, shade(lip, -0.14))])
    llip = D.lin([(0, shade(lip, -0.06)), (0.45, shade(lip, 0.04)), (1, shade(lip, -0.1))])
    if m["rnd"]:
        o += f'<path d="{_closed(m["ot"])} {_closed(m["ob"][::-1])}" fill="{lip}"/>'
        o += f'<path d="{_closed(m["ot"])}" fill="{ulip}" opacity="0.6"/>'
    else:
        o += f'<path d="{_closed(m["ib"], m["ob"][::-1])}" fill="{llip}"/>'
        o += f'<path d="{_closed(m["ot"], m["it"][::-1])}" fill="{ulip}"/>'
        # lip outline softness + vermilion border highlight on the upper lip
        o += f'<path d="{_open(m["ot"][2:-2])}" stroke="{shade(lip, 0.14)}" stroke-width="{0.01 * R:.2f}" fill="none" opacity="0.45"/>'
    hl = m["pt"](-0.12 * (1 if lx < 0 else -1), m["op"] * 0.7 + m["ll"] * 0.5, 0.02)
    o += f'<ellipse cx="{hl[0]:.2f}" cy="{hl[1]:.2f}" rx="{0.08 * R:.2f}" ry="{0.018 * R:.2f}" fill="#fff4ec" opacity="0.35" filter="{D.blur(0.008 * R)}"/>'
    if m["op"] > 0.001:
        op_d = _closed(m["it"], m["ib"][::-1])
        clip = D.clip(f'<path d="{op_d}"/>')
        o += f'<path d="{op_d}" fill="{D.rad([(0, "#4a1612"), (1, "#1a0605")], cy=0.3)}"/>'
        inner = f'<g clip-path="{clip}">'
        v = m["v"]
        if v.get("tongue") or v.get("tup"):
            t = m["pt"](0, m["op"] * (0.55 if v.get("tongue") else 0.15))
            inner += f'<ellipse cx="{t[0]:.2f}" cy="{t[1]:.2f}" rx="{m["mw"] * 0.55 * R:.2f}" ry="{m["op"] * 0.32 * R:.2f}" fill="{D.rad([(0, "#c0605a"), (1, "#7a2a26")], cy=0.3)}"/>'
        tt = v.get("tt", 0)
        if tt:
            us = [-0.95 + 1.9 * i / 12 for i in range(13)]
            fac = 0.42 if m["rnd"] else 0.3
            a = [m["pt"](u, -m["op"] * fac * max(0, 1 - u * u) ** 0.6 - 0.02) for u in us]
            b = [(p[0], p[1] + 0.02 * R + tt * R * max(0, 1 - abs(us[i]) ** 3) ** 0.5) for i, p in enumerate(a)]
            inner += f'<path d="{_closed(a, b[::-1])}" fill="{D.lin([(0, "#efe7da"), (1, "#c8bba8")])}"/>'
            for u in (-0.42, -0.14, 0.14, 0.42):
                p = m["pt"](u, -m["op"] * fac * (1 - u * u) ** 0.6)
                inner += f'<path d="M{p[0]:.2f},{p[1]:.2f} l0,{(tt + 0.02) * R:.2f}" stroke="#a89884" stroke-width="{0.006 * R:.2f}" opacity="0.5"/>'
        tb = v.get("tb", 0)
        if tb:
            us = [-0.8 + 1.6 * i / 10 for i in range(11)]
            a = [m["pt"](u, m["op"] * 0.7 * max(0, 1 - u * u) ** 0.75 + 0.02) for u in us]
            b = [(p[0], p[1] - 0.02 * R - tb * R * max(0, 1 - abs(us[i]) ** 3) ** 0.5) for i, p in enumerate(a)]
            inner += f'<path d="{_closed(a, b[::-1])}" fill="#cbbfac"/>'
        if v.get("fv"):
            us = [-0.75 + 1.5 * i / 10 for i in range(11)]
            a = [m["pt"](u, -0.01) for u in us]
            b = [(p[0], p[1] + 0.06 * R) for p in a]
            inner += f'<path d="{_closed(a, b[::-1])}" fill="{D.lin([(0, "#efe7da"), (1, "#cfc2ae")])}"/>'
        inner += f'<path d="{op_d}" fill="{D.lin([(0, "#000", 0.35), (0.35, "#000", 0.0)])}"/>'
        o += inner + "</g>"
        if v.get("fv"):   # upper teeth resting on the tucked lower lip
            us = [-0.7 + 1.4 * i / 10 for i in range(11)]
            a = [m["pt"](u, -0.01) for u in us]
            b = [(p[0], p[1] + 0.055 * R) for p in a]
            o += f'<path d="{_closed(a, b[::-1])}" fill="{D.lin([(0, "#efe7da"), (1, "#cfc2ae")])}"/>'
        o += f'<path d="{_open(m["it"])}" stroke="#2a0c0a" stroke-width="{0.012 * R:.2f}" fill="none" opacity="0.6"/>'
    else:
        press = m["v"].get("press")
        o += f'<path d="{_open(m["it"])}" stroke="#3a1410" stroke-width="{(0.022 if press else 0.016) * R:.2f}" fill="none" stroke-linecap="round" opacity="0.9"/>'
        if press:
            b = m["pt"](0, g["lip_lo"] * 1.2)
            o += f'<ellipse cx="{b[0]:.2f}" cy="{b[1]:.2f}" rx="{0.2 * R:.2f}" ry="{0.03 * R:.2f}" fill="{shade(skin, 0.08)}" opacity="0.35" filter="{D.blur(0.01 * R)}"/>'
    for sd in (-1, 1):
        c = m["it"][0] if sd < 0 else m["it"][-1]
        o += f'<circle cx="{c[0]:.2f}" cy="{c[1]:.2f}" r="{0.018 * R:.2f}" fill="#3a1410" opacity="0.45"/>'
    return o


def _p_chest(D, kind, xtra, shirt, vest, hc, C, bw, lx, L, rnd, fem, child, nw, skin):
    """Shoulders + clothes (px). Returns (svg, silhouette path, bbox)."""
    pr = [(80, -368), (160, -350), (240, -330), (300, -304), (338, -262), (356, -196), (364, -100), (366, 0), (366, 40)]
    pr = [(x * bw, y if not child else y * 0.94) for x, y in pr]
    left = [C(-x, y) for x, y in reversed(pr)]
    right = [C(x, y) for x, y in pr]
    body = _closed(left + [C(0, -352 * (0.94 if child else 1))] + right)
    bb = _bbox(left + right)
    o = ""
    xk = (lambda x: x * bw)
    yk = (lambda y: y if not child else y * 0.94)

    def P(x, y):
        return C(xk(x), yk(y))

    def poly(ptsl, fill, extra=""):
        return f'<path d="{_closed([P(*p) for p in ptsl])}" fill="{fill}"{extra}/>'

    def strokes(ptsl, col, w, op_):
        return f'<path d="{_open([P(*p) for p in ptsl])}" stroke="{col}" stroke-width="{w:.1f}" fill="none" opacity="{op_}" stroke-linecap="round"/>'

    def G(c, k=1.0):
        return D.lin([(0, shade(c, 0.07 * k) if lx < 0 else shade(c, -0.12 * k)), (0.5, c),
                      (1, shade(c, -0.12 * k) if lx < 0 else shade(c, 0.07 * k))], x1=0, y1=0, x2=1, y2=0)
    tex = lambda col, n, op_=0.25: _strands(rnd, n, _inpoly(left + right), lambda x, y: math.pi / 2 + rnd.uniform(-0.4, 0.4),
                                            (14, 40), (1.5, 3.5), [shade(col, -0.05), shade(col, 0.04)], op_ * 0.6, 0.3)
    peasant = xtra is None
    arm_sep = ""
    for sd in (-1, 1):
        a = [P(sd * 262, -292), P(sd * 266, -200), P(sd * 280, -80), P(sd * 286, 40)]
        arm_sep += (f'<path d="{_open(a)}" stroke="#000" stroke-width="16" fill="none" opacity="0.22" filter="{D.blur(6)}"/>')
    if kind == "priest":
        base = vest
        o += f'<path d="{body}" fill="{G(base, 2.0)}"/>'
        o += tex(shade(base, 0.08), 120, 0.3)
        for sd in (-1, 1):
            o += poly([(sd * 70, -372), (sd * 120, -348), (sd * 90, -200), (sd * 120, 40), (sd * 40, 40), (sd * 42, -250)],
                      shade(base, 0.04), ' opacity="0.9"')
            o += strokes([(sd * 120, -348), (sd * 92, -200), (sd * 122, 40)], shade(base, 0.18), 3, 0.5)
        o += poly([(-74, -398), (74, -398), (80, -362), (0, -344), (-80, -362)], shade(base, 0.06))
        o += strokes([(-76, -384), (0, -366), (76, -384)], shade(base, 0.2), 2, 0.4)
        # pectoral cross on a chain
        o += strokes([(-70, -360), (-40, -250), (0, -190), (40, -250), (70, -360)], "#b89a4a", 2.4, 0.8)
        cx, cy = P(0, -150)
        o += (f'<g transform="translate({cx:.1f},{cy:.1f})"><path d="M-6,-40 L6,-40 L6,-18 L24,-18 L24,-6 L6,-6 L6,40 L-6,40 L-6,-6 L-24,-6 L-24,-18 L-6,-18 Z" '
              f'fill="{D.lin([(0, "#f0d890"), (0.5, "#c8a24a"), (1, "#8a6a20")], x1=0, y1=0, x2=1, y2=1)}" stroke="#6a4a10" stroke-width="1.2"/></g>')
    elif xtra == "cloak":
        cc = vest
        o += f'<path d="{body}" fill="{G(shirt)}"/>'
        for sd in (-1, 1):
            o += poly([(sd * 6, -350), (sd * 90, -372), (sd * 160, -340), (sd * 240, -306), (sd * 298, -274), (sd * 336, -226),
                       (sd * 350, -150), (sd * 356, 40), (sd * 52, 40), (sd * 36, -150), (sd * 14, -300)], G(cc))
            o += strokes([(sd * 14, -300), (sd * 36, -150), (sd * 52, 40)], shade(cc, -0.3), 4, 0.6)
            for k in range(3):
                xs = sd * (110 + k * 70)
                o += strokes([(xs, -330 + k * 20), (xs * 1.04, -180), (xs * 1.08, 0)], shade(cc, -0.22), 10, 0.25)
                o += strokes([(xs + sd * 18, -320 + k * 20), (xs * 1.04 + sd * 18, -170), (xs * 1.08 + sd * 18, 0)], shade(cc, 0.1), 6, 0.2)
        o += tex(cc, 140, 0.25)
        o += poly([(-84, -404), (84, -404), (92, -366), (0, -346), (-92, -366)], G(shade(cc, -0.08)))
        o += strokes([(-86, -392), (0, -362), (86, -392)], shade(cc, 0.14), 3, 0.5)
        cx, cy = P(0, -352)
        o += (f'<circle cx="{cx:.1f}" cy="{cy:.1f}" r="12" fill="{D.rad([(0, "#f0d890"), (1, "#8a6a20")], cx=0.35, cy=0.35)}"/>'
              f'<path d="M{cx - 4:.1f},{cy + 10:.1f} q-6,30 -12,60 M{cx + 4:.1f},{cy + 10:.1f} q6,30 10,62" stroke="#c8a24a" stroke-width="3" fill="none"/>')
    elif xtra in ("robe",):
        o += f'<path d="{body}" fill="{G(vest)}"/>'
        o += tex(vest, 130, 0.22)
        if kind == "yeniceri":
            o += poly([(-72, -378), (0, -250), (72, -378), (0, -362)], G(shirt))
            o += strokes([(-72, -378), (0, -252), (72, -378)], "#c8a24a", 5, 0.85)
            for k in range(4):
                yy = -230 + k * 58
                o += strokes([(-96, yy), (-40, yy + 6), (0, yy + 4), (40, yy + 6), (96, yy)], "#c8a24a", 5, 0.9)
                for sd in (-1, 1):
                    bx, by = P(sd * 100, yy)
                    o += f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="7" fill="{D.rad([(0, "#f4dc90"), (1, "#9a7420")], cx=0.35, cy=0.35)}"/>'
            for sd in (-1, 1):
                o += strokes([(sd * 140, -334), (sd * 170, -200), (sd * 200, 40)], shade(vest, -0.25), 9, 0.35)
        else:
            o += poly([(-74, -380), (-44, -300), (0, -282), (44, -300), (74, -380)], G(shirt))
            o += strokes([(-60, -350), (0, -300), (60, -350)], shade(shirt, -0.15), 2, 0.5)
            for sd in (-1, 1):
                if kind == "memur":
                    fur = [(sd * 150, -342), (sd * 100, -310), (sd * 58, -230), (sd * 46, 40), (sd * 4, 40), (sd * 14, -230),
                           (sd * 40, -296), (sd * 84, -372)]
                    o += poly(fur, G("#6a4a30"))
                    o += _strands(rnd, 120, _inpoly([P(*p) for p in fur]), lambda x, y: math.pi / 2 + rnd.uniform(-0.7, 0.7),
                                  (6, 16), (1.5, 3.5), ["#8a6a48", "#4a3220", "#a08060"], 0.6, 0.5)
                else:
                    band = [(sd * 82, -372), (sd * 44, -296), (sd * 20, -150), (sd * 16, 40), (sd * 0, 40), (sd * 4, -150),
                            (sd * 26, -290), (sd * 70, -380)]
                    o += poly(band, G(shade(vest, -0.15)))
                o += strokes([(sd * 150, -330), (sd * 180, -200), (sd * 210, 40)], shade(vest, -0.25), 9, 0.3)
            for k in range(4):
                bx, by = P(-10, -230 + k * 60)
                o += f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5" fill="#c8a24a" opacity="0.85"/>'
    elif xtra == "dress":
        o += f'<path d="{body}" fill="{G(shirt)}"/>'
        o += tex(shirt, 90, 0.2)
        for sd in (-1, 1):
            vp = [(sd * 100, -350), (sd * 200, -318), (sd * 262, -292), (sd * 270, -230), (sd * 284, -140), (sd * 294, 40),
                  (sd * 92, 40), (sd * 84, -120), (sd * 90, -230), (sd * 104, -300)]
            o += poly(vp, G(vest))
            o += strokes([(sd * 104, -300), (sd * 90, -230), (sd * 84, -120), (sd * 92, 40)], "#c89a4a", 4, 0.7)
        o += poly([(-34, -352), (34, -352), (30, -180), (-30, -180)], G(shade(shirt, 0.02)))
        for k in range(9):
            yy = -340 + k * 18
            cx, cy = P(0, yy)
            o += f'<path d="M{cx:.1f},{cy - 7:.1f} l7,7 l-7,7 l-7,-7 Z" fill="{"#9a2a24" if k % 2 else "#2a1a18"}" opacity="0.85"/>'
            for sd in (-1, 1):
                o += f'<circle cx="{cx + sd * 18:.1f}" cy="{cy:.1f}" r="2.4" fill="#9a2a24" opacity="0.8"/>'
        o += strokes([(-80, -378), (0, -350), (80, -378)], "#9a2a24", 5, 0.8)
    else:   # peasant: linen shirt + wool vest
        o += f'<path d="{body}" fill="{G(shirt)}"/>'
        o += tex(shirt, 80, 0.18)
        for sd in (-1, 1):
            o += strokes([(sd * 240, -300), (sd * 190, -200), (sd * 150, -100)], shade(shirt, -0.15), 8, 0.3)
            vp = [(sd * 96, -360), (sd * 175, -332), (sd * 250, -302), (sd * 262, -240), (sd * 276, -140), (sd * 286, 40),
                  (sd * 64, 40), (sd * 56, -120), (sd * 60, -230), (sd * 80, -322)]
            o += poly(vp, G(vest))
            o += _strands(rnd, 70, _inpoly([P(*p) for p in vp]), lambda x, y: math.pi / 2 + rnd.uniform(-0.3, 0.3),
                          (10, 30), (1.5, 3), [shade(vest, -0.06), shade(vest, 0.05)], 0.18, 0.2)
            o += strokes([(sd * 80, -322), (sd * 60, -230), (sd * 56, -120), (sd * 64, 40)],
                         SASH.get(kind, "#7a3a2a"), 5, 0.75)
            o += strokes([(sd * 96, -360), (sd * 175, -332), (sd * 250, -302)], shade(vest, -0.2), 4, 0.5)
        col = [P(*p) for p in [(-76, -402), (0, -384), (76, -402), (86, -372), (0, -342), (-86, -372)]]
        o += f'<path d="{_closed(col)}" fill="{G(shade(shirt, -0.04))}"/>'
        o += _lightfx(D, _closed(col), _bbox(col), lx, L, 0.9)
        o += strokes([(-82, -380), (0, -352), (82, -380)], shade(shirt, -0.2), 2, 0.5)
        if kind in ("boy", "boy2", "man3"):
            o += strokes([(-80, -373), (0, -346), (80, -373)], "#9a2a24", 3, 0.6)
        o += strokes([(0, -342), (0, -250)], shade(shirt, -0.3), 3, 0.65)
        o += strokes([(4, -340), (5, -252)], shade(shirt, 0.1), 2, 0.6)
    return o + arm_sep, body, bb


def portrait(D, pid, x, y, s=1.0, kind="man", lx=-1, expr="neutral", beard=False, turn=0.0, skin=SKIN,
             light="warm", age=None, seed=None, hair=None, exprs=None):
    """Head-and-shoulders bust for close-ups, ~900 px tall at s=1, origin bottom-centre of the chest.

    ids: {pid} root, {pid}-gogus chest (pivot chest centre, breathing = scaleY), {pid}-bas head (pivot neck),
    {pid}-goz lids/eyes (blink, pivot eye line), {pid}-bak irises (translate x/y +-1 = full glance),
    {pid}-kas brows ({pid}-kas-l / {pid}-kas-r for tilt), {pid}-agiz mouth
    (children {pid}-agiz-rest/A/E/I/O/U/MBP/FV/L/WQ/etc), {pid}-yas tear.
    exprs: optional list (or "core"/"all") to embed switchable expression layers ({pid}-kas-l/r-sw, {pid}-kapak,
    {pid}-mimik, {pid}-agiz-rest-{expr}) driven dynamically by stagekit sh.expr().
    age: None (auto from kind) | adult | child | old.  light: warm | cool | fire.
    """
    shirt, vest, trou, hk, hc, xtra = KINDS[kind]
    rnd = random.Random(seed if seed is not None else pid)
    fem = kind in FEM
    if age is None:
        age = "child" if kind in CHILD else "adult"
    child, old = age == "child", age == "old"
    L = LIGHT.get(light, LIGHT["warm"])
    ex = EXPR.get(expr, EXPR["neutral"])
    ex_list = _norm_exprs(expr, exprs)
    multi = len(ex_list) > 1
    g = _fg(age, fem)
    g.update(eye_up=g["eye_up"] * 1.1)
    _vary(g, random.Random(rnd.random()))
    R = 116 if child else (118 if fem else 124)
    chin_y = -410 if child else -436
    tab = _ptab(age, fem)
    ye = chin_y - tab[-1][0] * R
    H = Head(R, 0.0, ye, turn, age, fem)
    hair = hair or rnd.choice(HAIRS)
    if old or kind == "priest":
        hair = "#9a958c" if old else "#7a756e"
    bcol = None
    if beard:
        bcol = ("#a8a39a" if old else "#8a8580") if kind == "priest" or old else ("#3a2a1e" if beard is True else beard)
        if beard is True and kind not in ("priest",) and not old:
            bcol = mix(hair, "#2a1a10", 0.3)
    iris_c = rnd.choice(IRISES)
    bw = 0.72 if child else (0.86 if fem else 1.0)
    thb = H.th * 0.45
    cb, sb = math.cos(thb), math.sin(thb)
    skin_l = mix(skin, L["key"], 0.12)

    def C(px, py):
        dep = 70 * bw * max(0.0, 1 - (px / (380 * bw)) ** 2)
        return (px * cb + dep * sb, py)
    sk_sh = mix(shade(skin, -0.22), L["sh"], 0.3)
    o = f'<g id="{pid}" transform="translate({x:.1f},{y:.1f}) scale({s * 1.1:.4f})">'
    # ---- back hair / headwear behind the shoulders
    o += _lit_group(D, f"{pid}-arka", _hw(D, H, g, hk, hc, hair, lx, False, kind, "back", hi=True, rnd=random.Random(rnd.random()),
                                         child=child, fem=fem, k=1.0), (-3.2 * R, H.Y(-4.0), 3.2 * R, H.Y(3.6)), lx, L, 0.9)
    # ---- chest group
    cyc = -180
    ch = ""
    nw = g["neck"] * R
    nt = H.P(0, 0.6, -0.2)
    nb = C(0, -340)
    neck_d = (f'M{nt[0] - nw:.1f},{nt[1]:.1f} C{nt[0] - nw * 1.0:.1f},{nt[1] + 60:.1f} {nb[0] - nw * 1.1:.1f},{nb[1] - 60:.1f} {nb[0] - nw * 1.3:.1f},{nb[1] - 10:.1f} '
              f'L{nb[0] + nw * 1.3:.1f},{nb[1] - 10:.1f} C{nb[0] + nw * 1.1:.1f},{nb[1] - 60:.1f} {nt[0] + nw * 1.0:.1f},{nt[1] + 60:.1f} {nt[0] + nw:.1f},{nt[1]:.1f} Z')
    ch += f'<path d="{neck_d}" fill="{gx(D, shade(skin_l, -0.05), lx)}"/>'
    ncl = D.clip(f'<path d="{neck_d}"/>')
    jaw = H.P(0, 1.18, 0.2)
    ch += (f'<g clip-path="{ncl}"><ellipse cx="{jaw[0]:.1f}" cy="{jaw[1] + 0.12 * R:.1f}" rx="{nw * 1.3:.1f}" ry="{0.35 * R:.1f}" '
           f'fill="{sk_sh}" opacity="{0.55 if L["ly"] < 0 else 0.15}" filter="{D.blur(0.08 * R)}"/>')
    if not fem and not child:
        ch += f'<ellipse cx="{jaw[0] - 0.05 * R:.1f}" cy="{jaw[1] + 0.55 * R:.1f}" rx="{0.08 * R:.1f}" ry="{0.12 * R:.1f}" fill="{shade(skin, 0.06)}" opacity="0.4" filter="{D.blur(0.03 * R)}"/>'
    for sd in (-1, 1):
        ch += (f'<path d="M{nt[0] + sd * nw * 0.8:.1f},{nt[1] + 0.2 * R:.1f} Q{nt[0] + sd * nw * 0.4:.1f},{nb[1] - 60:.1f} {nb[0] + sd * 0.1 * R:.1f},{nb[1] - 15:.1f}" '
               f'stroke="{sk_sh}" stroke-width="{0.06 * R:.1f}" fill="none" opacity="0.25" filter="{D.blur(0.02 * R)}"/>')
    ch += "</g>"
    ch += _lightfx(D, neck_d, (nb[0] - nw * 1.4, nt[1], nb[0] + nw * 1.4, nb[1]), lx, L, 0.9)
    clothes, body_d, bb = _p_chest(D, kind, xtra, shirt, vest, hc, C, bw, lx, L, rnd, fem, child, nw, skin)
    ch += clothes
    ch += _lightfx(D, body_d, bb, lx, L, 0.65)
    ch += _rim(D, body_d, lx, L, 0.12 * R, 0.6)
    ccl = D.clip('<rect x="-900" y="-1400" width="1800" height="1400"/>')
    o += (f'<g id="{pid}-gogus" transform="translate(0,{cyc})"><g transform="translate(0,{-cyc})"><g clip-path="{ccl}">{ch}</g></g></g>')
    # ---- head group
    hd = ""
    near_ears, far_ears = "", ""
    for side in (-1, 1):
        e = _ear(D, H, g, side, skin_l, lx, hi=True, k=1.0)
        if side * H.th < -0.06:
            near_ears += e
        else:
            far_ears += e
    hd += far_ears
    sil = H.sil()
    r_, l_ = H.sides(0, H.y0, H.y1, 12)
    hbb = (min(p[0] for p in l_) - 5, H.Y(H.y0) - 5, max(p[0] for p in r_) + 5, H.Y(H.y1) + 5)
    cxr = 0.5 + 0.17 * (-1 if lx < 0 else 1)
    hd += (f'<path d="{sil}" fill="{D.rad([(0, shade(skin_l, 0.08)), (0.55, skin_l), (1, mix(shade(skin, -0.1), L["sh"], 0.15))], cx=round(cxr, 2), cy=round(0.45 + 0.1 * L["ly"], 2), r=0.65)}"/>')
    hclip = D.clip(f'<path d="{sil}"/>')
    fx = f'<g clip-path="{hclip}">'
    bl = lambda v: D.blur(round(v * R, 2))
    # big form: forehead plane, sockets, cheekbones, nose shadow side, jaw
    for side in (-1, 1):
        c = H.S(side * 0.45, -0.04, -0.05)
        fx += (f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.36 * R * H.fs(side * 0.45, 0):.1f}" ry="{0.22 * R:.1f}" '
               f'fill="{sk_sh}" opacity="{0.32 if L["ly"] < 0 else 0.15}" filter="{bl(0.07)}"/>')
        c = H.S(side * 0.58, 0.42, 0)
        fx += (f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.26 * R * H.fs(side * 0.58, 0.4):.1f}" ry="{0.17 * R:.1f}" '
               f'fill="#d0604c" opacity="{0.26 if fem or child else 0.16}" filter="{bl(0.09)}"/>')
        c = H.S(side * 0.62, 0.15, 0)
        lit = (side < 0) == (lx < 0)
        fx += (f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.18 * R:.1f}" ry="{0.1 * R:.1f}" fill="{shade(skin_l, 0.14)}" '
               f'opacity="{0.4 if lit else 0.12}" filter="{bl(0.06)}"/>')
        if old or ex is EXPR["smile"] or not child:
            nl = [_NP(H, side * g["nose_w"] * 1.15, g["nose_tip"] + 0.02, 0.0), H.S(side * 0.36, g["mouth_y"] - 0.12, 0),
                  H.S(side * 0.42, g["mouth_y"] + 0.1, 0)]
            fx += (f'<path d="{_open(nl)}" stroke="{sk_sh}" stroke-width="{0.035 * R:.1f}" fill="none" '
                   f'opacity="{0.45 if old or ex is EXPR["smile"] else (0.08 if fem else 0.16)}" filter="{bl(0.012)}"/>')
        if old:
            c = H.S(side * 0.62, 0.62, 0)
            fx += f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.16 * R:.1f}" ry="{0.22 * R:.1f}" fill="{sk_sh}" opacity="0.22" filter="{bl(0.08)}"/>'
    c = H.S(-0.2 * (1 if lx < 0 else -1), -0.7, 0)
    fx += f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.35 * R:.1f}" ry="{0.18 * R:.1f}" fill="{shade(skin_l, 0.12)}" opacity="0.3" filter="{bl(0.1)}"/>'
    c = H.S(0, 1.12, 0)
    fx += f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.16 * R:.1f}" ry="{0.08 * R:.1f}" fill="{shade(skin_l, 0.12)}" opacity="0.3" filter="{bl(0.04)}"/>'
    if not fem and not child and not beard:
        st = [H.S(x_, y_, 0) for x_, y_ in ((-0.75, 0.55), (-0.5, 0.95), (0, 1.25), (0.5, 0.95), (0.75, 0.55), (0.4, 0.62),
                                            (0.0, 0.56), (-0.4, 0.62))]
        fx += f'<path d="{_closed(st)}" fill="#4a5058" opacity="0.1" filter="{bl(0.05)}"/>'
    if old:
        for j in range(4):
            yy = -0.62 - j * 0.1
            a, b, c_ = H.S(-0.5, yy, 0.02), H.S(0, yy - 0.03, 0.02), H.S(0.5, yy, 0.02)
            fx += f'<path d="M{_p(a)} Q{_p(b)} {_p(c_)}" stroke="{sk_sh}" stroke-width="{0.012 * R:.1f}" fill="none" opacity="0.35"/>'
    def _mimik_lines(ename):
        ml = ""
        if ename in ("worried", "fear", "sad", "surprised"):
            for j in range(2):
                yy = -0.55 - j * 0.09
                a, b, c_ = H.S(-0.24, yy + 0.02, 0.02), H.S(0, yy - 0.025, 0.02), H.S(0.24, yy + 0.02, 0.02)
                ml += f'<path d="M{_p(a)} Q{_p(b)} {_p(c_)}" stroke="{sk_sh}" stroke-width="{0.013 * R:.1f}" fill="none" opacity="0.34"/>'
        if ename in ("stern", "worried", "angry", "determined"):
            op_g = 0.55 if ename == "angry" else 0.4
            for sd in (-1, 1):
                a, b = H.S(sd * 0.07, -0.33, 0.02), H.S(sd * 0.09, -0.17, 0.02)
                ml += f'<path d="M{_p(a)} L{_p(b)}" stroke="{sk_sh}" stroke-width="{0.018 * R:.1f}" opacity="{op_g}" filter="{bl(0.005)}"/>'
        if ename in ("smile", "happy"):
            for sd in (-1, 1):
                nl = [_NP(H, sd * g["nose_w"] * 1.15, g["nose_tip"] + 0.02, 0.0), H.S(sd * 0.37, g["mouth_y"] - 0.11, 0),
                      H.S(sd * 0.44, g["mouth_y"] + 0.1, 0)]
                ml += f'<path d="{_open(nl)}" stroke="{sk_sh}" stroke-width="{0.036 * R:.1f}" fill="none" opacity="0.45" filter="{bl(0.012)}"/>'
                cc = H.S(sd * 0.56, 0.36, 0)
                ml += f'<ellipse cx="{cc[0]:.1f}" cy="{cc[1]:.1f}" rx="{0.22 * R:.1f}" ry="{0.13 * R:.1f}" fill="#d86854" opacity="{0.22 if ename == "happy" else 0.14}" filter="{bl(0.07)}"/>'
        return ml

    if multi:
        fx += f'<g id="{pid}-mimik">'
        for idx_e, ename in enumerate(ex_list):
            st_ = '' if idx_e == 0 else ' style="display:none"'
            fx += f'<g id="{pid}-mimik-{ename}"{st_}>{_mimik_lines(ename)}</g>'
        fx += "</g>"
    else:
        fx += _mimik_lines(expr)
    # painterly skin strokes
    fx += _strands(rnd, 220, _inpoly(r_ + l_), lambda x_, y_: math.pi / 2 + (x_ - H.ox) / R * 0.8, (0.06 * R, 0.16 * R),
                   (0.015 * R, 0.035 * R), [shade(skin_l, 0.06), shade(skin_l, -0.06), mix(skin_l, "#d07060", 0.2)], 0.16, 0.4)
    fx += "</g>"
    hd += fx
    hd += _lightfx(D, sil, hbb, lx, L, 1.25)
    hd += near_ears
    # nose
    N = _nose3(g)
    npt = {kk: _NP(H, *v) for kk, v in N.items()}
    ns = 1 if lx < 0 else -1
    if abs(H.turn) > 0.06:
        fsd = 1 if H.turn > 0 else -1
        poly = [npt["root"], npt["mid"], npt["tip"], npt["base"], _NP(H, fsd * g["nose_w"], g["nose_tip"] + 0.06, 0.05),
                _NP(H, fsd * 0.12, (g["nose_root"] + g["nose_tip"]) / 2, 0.02)]
        hd += f'<path d="{_closed(poly)}" fill="{skin_l if fsd != ns else mix(skin_l, sk_sh, 0.25)}" filter="{bl(0.004)}"/>'
        hd += f'<path d="{_open([npt["root"], npt["mid"], npt["tip"]])}" stroke="{sk_sh}" stroke-width="{0.02 * R:.1f}" fill="none" opacity="0.3" filter="{bl(0.006)}"/>'
    side_pl = [_NP(H, ns * 0.09, g["nose_root"] + 0.02, 0.0), _NP(H, ns * 0.12, (g["nose_root"] + g["nose_tip"]) / 2, g["nose_p"] * 0.3),
               _NP(H, ns * g["nose_w"] * 1.0, g["nose_tip"] + 0.03, 0.04), _NP(H, ns * 0.05, g["nose_tip"] + 0.02, g["nose_p"] * 0.7)]
    hd += f'<path d="{_closed(side_pl)}" fill="{sk_sh}" opacity="0.6" filter="{bl(0.025)}"/>'
    br = [_NP(H, -ns * 0.03, g["nose_root"] + 0.08, 0.04), _NP(H, -ns * 0.035, (g["nose_root"] + g["nose_tip"]) / 2, g["nose_p"] * 0.55),
          _NP(H, -ns * 0.03, g["nose_tip"] - 0.08, g["nose_p"] * 0.95)]
    hd += f'<path d="{_open(br)}" stroke="{shade(skin_l, 0.16)}" stroke-width="{0.04 * R:.1f}" fill="none" opacity="0.45" filter="{bl(0.012)}" stroke-linecap="round"/>'
    t = npt["tip"]
    hd += f'<ellipse cx="{t[0]:.1f}" cy="{t[1]:.1f}" rx="{0.1 * R:.1f}" ry="{0.085 * R:.1f}" fill="{mix(skin_l, "#d07060", 0.18)}" opacity="0.5" filter="{bl(0.02)}"/>'
    t2 = _NP(H, -ns * 0.035, g["nose_tip"] - 0.03, g["nose_p"] * 0.95)
    hd += f'<ellipse cx="{t2[0]:.1f}" cy="{t2[1]:.1f}" rx="{0.03 * R:.1f}" ry="{0.022 * R:.1f}" fill="#fff6ea" opacity="0.55" filter="{bl(0.006)}"/>'
    for side in (-1, 1):
        w0 = _NP(H, side * g["nose_w"] * 0.95, g["nose_tip"] + 0.04, 0.05)
        wing = [_NP(H, side * g["nose_w"] * 0.6, g["nose_tip"] - 0.06, 0.12), _NP(H, side * g["nose_w"] * 1.02, g["nose_tip"] + 0.0, 0.05),
                _NP(H, side * g["nose_w"] * 0.95, g["nose_tip"] + 0.08, 0.04), _NP(H, side * g["nose_w"] * 0.6, g["nose_base"] + 0.01, 0.1)]
        hd += f'<path d="{_open(wing)}" stroke="{sk_sh}" stroke-width="{0.018 * R:.1f}" fill="none" opacity="{0.6 if side == ns else 0.4}" filter="{bl(0.004)}"/>'
        nst = _NP(H, side * 0.075, g["nose_base"] - 0.015, g["nose_p"] * 0.38)
        hd += (f'<ellipse cx="{nst[0]:.1f}" cy="{nst[1]:.1f}" rx="{0.05 * R * H.fs(side * 0.07, 0.5):.1f}" ry="{0.024 * R:.1f}" '
               f'fill="#3a1a12" opacity="0.75" transform="rotate({side * -12} {nst[0]:.1f} {nst[1]:.1f})"/>')
    b = _NP(H, 0, g["nose_base"] + 0.03, g["nose_p"] * 0.2)
    if L["ly"] < 0:
        hd += f'<ellipse cx="{b[0] + ns * 0.04 * R:.1f}" cy="{b[1] + 0.02 * R:.1f}" rx="{0.17 * R:.1f}" ry="{0.04 * R:.1f}" fill="{sk_sh}" opacity="0.4" filter="{bl(0.02)}"/>'
    else:
        c = _NP(H, 0, -0.1, 0.05)
        hd += f'<ellipse cx="{c[0]:.1f}" cy="{c[1]:.1f}" rx="{0.12 * R:.1f}" ry="{0.2 * R:.1f}" fill="{sk_sh}" opacity="0.35" filter="{bl(0.05)}"/>'
    for side in (-1, 1):    # philtrum ridges
        a = _NP(H, side * 0.035, g["nose_base"] + 0.03, g["nose_p"] * 0.2)
        b_ = H.S(side * 0.06, g["mouth_y"] - g["lip_up"] - 0.01, 0.05)
        hd += f'<path d="M{_p(a)} L{_p(b_)}" stroke="{shade(skin_l, 0.08 if side == -ns else -0.1)}" stroke-width="{0.016 * R:.1f}" opacity="0.35" filter="{bl(0.006)}"/>'
    # eyes
    under, gz, lids = _eyes_hi(D, pid, H, g, ex, skin_l, iris_c, lx, L, rnd, fem, child, old, ex_list=ex_list)
    hd += under + gz + lids
    hd += _brows_hi(D, pid, H, g, ex, hair, skin_l, fem, rnd, kind, ex_list=ex_list)
    # beard / mouth / moustache
    if beard:
        bb_ = (hbb[0] - 0.3 * R, H.Y(-0.4), hbb[2] + 0.3 * R, H.Y(2.7))
        hd += _lit_group(D, f"{pid}-sakal", _beard(D, H, g, kind, bcol, lx, True, rnd=random.Random(rnd.random())), bb_, lx, L, 0.8)
    hd += _mouth_group(D, pid, H, g, ex, skin_l, fem, child, lx, 1.0, hi=True,
                       keys=("rest", "A", "E", "I", "O", "U", "MBP", "FV", "L", "WQ", "etc"), light=L, ex_list=ex_list)
    if beard:
        hd += _lit_group(D, f"{pid}-biyik", _moustache(D, H, g, bcol, lx, True), (hbb[0], H.Y(0.3), hbb[2], H.Y(1.1)), lx, L, 0.8)
    # tear (hidden)
    ts = 1 if lx < 0 else -1
    tc = H.S(-ts * 0.42, g["eye_lo"] + 0.06, 0)
    hd += (f'<g id="{pid}-yas" opacity="0"><path d="M{tc[0]:.1f},{tc[1]:.1f} q{-0.02 * R:.1f},{0.12 * R:.1f} {0.005 * R:.1f},{0.32 * R:.1f}" '
           f'stroke="#fff8f0" stroke-width="{0.018 * R:.1f}" fill="none" opacity="0.55"/>'
           f'<path d="M{tc[0]:.1f},{tc[1] + 0.3 * R:.1f} c{0.03 * R:.1f},{0.04 * R:.1f} {0.03 * R:.1f},{0.08 * R:.1f} 0,{0.08 * R:.1f} '
           f'c{-0.03 * R:.1f},0 {-0.03 * R:.1f},{-0.04 * R:.1f} 0,{-0.08 * R:.1f} Z" fill="#f4ecea" opacity="0.8"/>'
           f'<circle cx="{tc[0] - 0.008 * R:.1f}" cy="{tc[1] + 0.35 * R:.1f}" r="{0.01 * R:.1f}" fill="#fff"/></g>')
    # light on the whole face (before hair so hair keeps its own values)
    hd += _rim(D, sil, lx, L, 0.06 * R, 0.7)
    hwb = (hbb[0] - 0.8 * R, H.Y(-4.0), hbb[2] + 0.8 * R, H.Y(1.8))
    hd += _lit_group(D, f"{pid}-sapka", _hw(D, H, g, hk, hc, hair, lx, False, kind, "front", hi=True, rnd=random.Random(rnd.random()),
                                          child=child, fem=fem, k=1.0), hwb, lx, L, 0.9)
    pv = H.P(0, 1.1, -0.3)
    o += (f'<g id="{pid}-bas" transform="translate({pv[0]:.1f},{pv[1]:.1f})"><g transform="translate({-pv[0]:.1f},{-pv[1]:.1f})">'
          f'{hd}</g></g>')
    return o + "</g>"


# ================================================================ legacy face/headwear (walker, old callers)
def face(D, fid, lx, turn=0.0, skin=SKIN, fem=False, child=False, eyes=True):
    """Painted face features on a head centred at (0,-93.5) (legacy, used by walker-style heads)."""
    t = turn * 1.3
    dk = shade(skin, -0.2)
    s = ""
    s += f'<ellipse cx="{-2.1 + t:.2f}" cy="-94" rx="1.6" ry="1.0" fill="{dk}" opacity="0.55"/>'
    s += f'<ellipse cx="{2.1 + t:.2f}" cy="-94" rx="1.6" ry="1.0" fill="{dk}" opacity="0.55"/>'
    if eyes:
        s += (f'<g id="{fid}-goz" transform="translate(0,-94)"><g transform="translate(0,94)">'
              f'<ellipse cx="{-2.1 + t * 1.1:.2f}" cy="-94" rx="0.95" ry="0.55" fill="#efe6da"/>'
              f'<ellipse cx="{2.1 + t * 1.1:.2f}" cy="-94" rx="0.95" ry="0.55" fill="#efe6da"/>'
              f'<circle cx="{-2.0 + t * 1.3:.2f}" cy="-94" r="0.45" fill="#2a1a10"/>'
              f'<circle cx="{2.2 + t * 1.3:.2f}" cy="-94" r="0.45" fill="#2a1a10"/></g></g>')
    bw = 0.45 if fem or child else 0.7
    s += f'<path d="M{-3.4 + t:.2f},-95.6 q1.3,-0.7 2.6,-0.2 M{0.8 + t:.2f},-95.8 q1.3,-0.5 2.6,0.2" stroke="#3a2618" stroke-width="{bw}" fill="none" stroke-linecap="round"/>'
    ns = 1 if lx < 0 else -1
    s += f'<path d="M{t * 1.6 + ns * 0.4:.2f},-93.2 q{ns * 0.6:.2f},2.2 {ns * 0.2:.2f},3.2" stroke="{dk}" stroke-width="0.55" fill="none" opacity="0.7"/>'
    s += f'<ellipse cx="{t * 1.6:.2f}" cy="-89.6" rx="1.1" ry="0.45" fill="{shade(skin, -0.12)}" opacity="0.7"/>'
    lip = "#9a5a48" if fem else "#7a4a3a"
    s += f'<path d="M{-1.5 + t * 1.4:.2f},-88.1 q1.5,0.6 3,0" stroke="{lip}" stroke-width="0.6" fill="none" stroke-linecap="round"/>'
    s += f'<ellipse cx="{-2.8 + t:.2f}" cy="-90.6" rx="1.4" ry="0.9" fill="#d07a62" opacity="0.18"/>'
    s += f'<ellipse cx="{2.8 + t:.2f}" cy="-90.6" rx="1.4" ry="0.9" fill="#d07a62" opacity="0.18"/>'
    return s


def headwear(D, kind, hk, hc, lx, back, hair, turn=0.0):
    """Legacy flat headwear on a head centred at (0,-93.5) (side-view walker)."""
    s = ""
    g = gx(D, hc, lx)
    if hk == "hair":
        if not back:
            s += f'<path d="M-5.7,-93.5 C-6.2,-100 -2.5,-101.4 0.4,-101.2 C4.4,-101 6.3,-98 5.7,-93 C4.6,-96.6 1.5,-97.6 -1.6,-97 C-3.4,-96.6 -4.9,-95.6 -5.7,-93.5 Z" fill="{hair}"/>'
    elif hk == "cap":
        s += f'<path d="M-6.1,-95.2 C-6.6,-101.5 -3.2,-103.6 0,-103.6 C3.4,-103.6 6.7,-101.6 6.1,-95.2 C3,-96.4 -3,-96.4 -6.1,-95.2 Z" fill="{g}"/>'
        s += f'<path d="M-6.1,-95.2 C-3,-96.6 3,-96.6 6.1,-95.2" stroke="{shade(hc, -0.2)}" stroke-width="1.0" fill="none"/>'
    elif hk == "scarf":
        if back:
            s += f'<path d="M-6.6,-86 C-7.4,-97 -4.4,-101.8 0,-101.8 C4.4,-101.8 7.4,-97 6.6,-86 C6,-82 3,-80 0,-80 C-3,-80 -6,-82 -6.6,-86 Z" fill="{g}"/>'
        else:
            g = gx(D, shade(hc, -0.06), lx)
            s += (f'<path d="M-6.9,-84 C-7.8,-96 -4.6,-102 0,-102 C4.6,-102 7.8,-96 6.9,-84 L5.3,-85.5 C5.8,-92.5 3.6,-97.6 0,-97.6 '
                  f'C-3.6,-97.6 -5.8,-92.5 -5.3,-85.5 Z" fill="{g}"/>')
            s += (f'<path d="M-5.3,-85.5 C-5.8,-92.5 -3.6,-97.6 0,-97.6 C3.6,-97.6 5.8,-92.5 5.3,-85.5" stroke="#8a3a2a" '
                  f'stroke-width="0.9" fill="none" stroke-dasharray="1.2 0.6"/>')
            s += f'<path d="M-5.2,-84.6 C-2.5,-82.6 2.5,-82.6 5.2,-84.6 L6.9,-84 C3,-80.6 -3,-80.6 -6.9,-84 Z" fill="{shade(hc, -0.12)}"/>'
    elif hk == "kalimavki":
        s += f'<path d="M-6.2,-95 L-6,-106 L6,-106 L6.2,-95 Z" fill="{g}"/><rect x="-6.6" y="-107" width="13.2" height="1.6" fill="#2a2628"/>'
        if not back:
            s += f'<path d="M-5.8,-95 C-6.4,-90 -6.5,-86 -6.6,-82 L-5.6,-82 C-5.4,-87 -5.2,-91 -4.8,-94.5 Z" fill="#8a8580"/>'
            s += f'<path d="M5.8,-95 C6.4,-90 6.5,-86 6.6,-82 L5.6,-82 C5.4,-87 5.2,-91 4.8,-94.5 Z" fill="#8a8580"/>'
    elif hk in ("kavuk", "sarik"):
        big = 1.5 if hk == "kavuk" else 1.05
        s += f'<ellipse cx="0" cy="{-99.5 - 2 * big:.1f}" rx="{7.8 * big:.1f}" ry="{5.4 * big:.1f}" fill="{g}"/>'
        for k in range(3):
            y = -97.5 - 2 * big - k * 1.8 * big
            s += f'<path d="M{-6.6 * big:.1f},{y:.1f} q{6.6 * big:.1f},{-2.4 - k * 0.5:.1f} {13.2 * big:.1f},0" stroke="{shade(hc, -0.14)}" stroke-width="0.6" fill="none" opacity="0.8"/>'
        if hk == "kavuk":
            s += f'<path d="M-3.4,-107 C-3.6,-112 3.6,-112 3.4,-107 Z" fill="#a3242a" opacity="0.85"/>'
    elif hk == "bork":
        s += (f'<path d="M-6.1,-96 L-5,-115 C-3,-119 3,-119 5,-115 L6.1,-96 Z" fill="{g}"/>'
              f'<path d="M-6.4,-96 L6.4,-96 L6,-99 L-6,-99 Z" fill="#c8a24a"/>'
              f'<path d="M-2.2,-104 L2.2,-104 L1.6,-98.8 L-1.6,-98.8 Z" fill="#c8a24a"/>')
        yat = f'<path d="M2.5,-115 C10,-112 12.5,-100 10.5,-81 L7.4,-81 C8.2,-96 6.4,-107 1.6,-111 Z" fill="{shade(hc, -0.1)}"/>'
        s = (yat + s) if not back else (s + yat)
    elif hk == "kulah":
        s += f'<path d="M-6,-95.5 L-1.2,-117.5 C-0.3,-119.5 1.4,-119 1.9,-117 L6,-95.5 Z" fill="{g}"/>'
        s += f'<path d="M-6.3,-95.5 C-3,-97 3,-97 6.3,-95.5 L6.3,-94 C3,-95.3 -3,-95.3 -6.3,-94 Z" fill="{shade(hc, -0.2)}"/>'
    return s


# ================================================================ hands + side walker
def _finger(D, joints, widths, sk, skin, nail=True, crease=True):
    o = f'<path d="{limb(joints, widths)}" fill="{sk}"/>'
    if crease:
        for (x, y), w in list(zip(joints, widths))[1:-1]:
            o += f'<path d="M{x - 1:.1f},{y - w * 0.55:.1f} q-2.5,{w * 0.55:.1f} 0,{w * 1.1:.1f}" stroke="{shade(skin, -0.22)}" stroke-width="1.3" fill="none" opacity="0.55"/>'
    if nail:
        (ax, ay), (bx, by) = joints[-2], joints[-1]
        dx, dy = bx - ax, by - ay
        l = math.hypot(dx, dy) or 1
        tx, ty = bx - dx / l * 3, by - dy / l * 3
        o += f'<path d="{limb([(tx - dx / l * 9, ty - dy / l * 9), (tx, ty)], [widths[-1] * 0.55, widths[-1] * 0.5])}" fill="#ebc3ad" opacity="0.75"/>'
    return o


def hand_rest(D, hid, x, y, s=1.0, f=1, skin="#c88c68", sleeve="#5a2e2a", rot=0):
    """Relaxed left hand seen from above, palm down, fingers toward -x draping over an edge. Origin ~ knuckles."""
    sk = D.lin([(0, shade(skin, 0.1)), (0.6, skin), (1, shade(skin, -0.16))], x1=0, y1=0, x2=0, y2=1)
    skd = D.lin([(0, shade(skin, 0.02)), (1, shade(skin, -0.24))], x1=0, y1=0, x2=0, y2=1)
    o = f'<g id="{hid}" transform="translate({x},{y}) rotate({rot}) scale({s * f},{s})">'
    o += f'<ellipse cx="40" cy="50" rx="190" ry="34" fill="#1a0406" opacity="0.4" filter="{D.blur(14)}"/>'
    # fingers back to front: pinky, ring, middle, index (bend down over the edge = +y)
    F = [((66, 34), 13, 0.8), ((62, 14), 16, 0.95), ((60, -8), 17, 1.0), ((62, -30), 16.5, 0.92)]
    for (kx, ky), w, L in F:
        j = [(kx, ky), (kx - 50 * L, ky + 4), (kx - 84 * L, ky + 14), (kx - 104 * L, ky + 30)]
        o += _finger(D, j, [w, w * 0.92, w * 0.82, w * 0.66], sk if w > 14 else skd, skin)
    # back of the hand
    o += (f'<path d="M66,-44 C110,-46 160,-44 205,-36 L215,52 C170,56 120,50 70,46 C58,30 52,-20 66,-44 Z" fill="{sk}"/>')
    # thumb on the top side, tucked toward the index
    o += f'<path d="{limb([(186, -34), (150, -56), (112, -66), (86, -62)], [20, 16, 13, 11])}" fill="{sk}"/>'
    o += _finger(D, [(112, -66), (86, -62), (74, -58)], [13, 11, 9], sk, skin, crease=False)
    # knuckles, tendons, veins
    for (kx, ky), w, L in F:
        o += f'<ellipse cx="{kx + 2}" cy="{ky}" rx="7" ry="{w * 0.45:.1f}" fill="{shade(skin, 0.14)}" opacity="0.55"/>'
        o += f'<path d="M{kx + 10},{ky} C{kx + 50},{ky * 0.8:.0f} {kx + 100},{ky * 0.5:.0f} 205,{ky * 0.3 + 6:.0f}" stroke="{shade(skin, 0.1)}" stroke-width="2.2" fill="none" opacity="0.35"/>'
    o += f'<path d="M150,-30 C160,-10 170,10 200,22" stroke="#8a7a9a" stroke-width="2.4" fill="none" opacity="0.25"/>'
    o += f'<path d="M70,46 C120,52 170,56 215,52" stroke="{shade(skin, -0.3)}" stroke-width="3" fill="none" opacity="0.45"/>'
    # sleeve over the wrist
    o += f'<path d="M196,-56 C260,-40 420,30 560,110 L520,200 C420,130 300,80 196,70 C188,30 188,-20 196,-56 Z" fill="{sleeve}"/>'
    o += f'<path d="M196,-56 C188,-20 188,30 196,70" stroke="{shade(sleeve, -0.15)}" stroke-width="4" fill="none" opacity="0.7"/>'
    o += f'<path d="M230,-40 C300,-10 400,40 520,104" stroke="{shade(sleeve, 0.12)}" stroke-width="5" fill="none" opacity="0.4"/>'
    return o + "</g>"


def hand_pen(D, hid, x, y, s=1.0, skin="#c8946e", sleeve="#2f4a3a"):
    """Writer's right hand from above-right holding a reed pen; pen tip at (0,0)."""
    sk = D.lin([(0, shade(skin, 0.12)), (0.55, skin), (1, shade(skin, -0.18))], x1=0, y1=0, x2=1, y2=1)
    skd = D.lin([(0, shade(skin, -0.02)), (1, shade(skin, -0.26))], x1=0, y1=0, x2=1, y2=1)
    o = f'<g id="{hid}" transform="translate({x},{y}) scale({s})">'
    o += f'<ellipse cx="120" cy="30" rx="130" ry="44" fill="#000" opacity="0.3" filter="{D.blur(16)}"/>'
    # curled ring + pinky under the palm (back), resting on the paper
    o += _finger(D, [(150, -4), (124, 16), (110, 28), (114, 38)], [15, 14, 12, 10], skd, skin, nail=False)
    o += _finger(D, [(160, 10), (140, 28), (130, 38), (134, 46)], [13, 12, 10, 8], skd, skin, nail=False)
    # pen, behind index finger, in front of curled fingers
    o += '<path d="M0,0 L130,-230" stroke="#b8945a" stroke-width="8" stroke-linecap="round"/>'
    o += '<path d="M2,-3 L130,-230" stroke="#e0c080" stroke-width="2" opacity="0.5"/>'
    o += '<path d="M0,0 L9,-16" stroke="#1e120a" stroke-width="5" stroke-linecap="round"/>'
    # thumb from below, pad against the pen
    o += _finger(D, [(110, -40), (80, -22), (62, -6), (58, 6)], [16, 14, 12, 9.5], skd, skin)
    o += _finger(D, [(160, 4), (100, -4), (46, -18), (10, -30)], [22, 17, 12.5, 9.5], sk, skin)
    # back of the hand (dorsum) toward the wrist
    o += (f'<path d="M80,-86 C120,-104 180,-104 214,-80 C236,-60 236,-10 214,20 C190,36 160,30 140,14 '
          f'C120,-6 100,-30 88,-46 C80,-58 76,-74 80,-86 Z" fill="{sk}"/>')
    # index finger along the pen down to the tip
    o += _finger(D, [(88, -76), (58, -72), (36, -58), (22, -40)], [17, 14, 11.5, 9], sk, skin)
    # knuckles + tendons
    for kx, ky in ((88, -76), (100, -50), (112, -26)):
        o += f'<ellipse cx="{kx}" cy="{ky}" rx="8" ry="7" fill="{shade(skin, 0.15)}" opacity="0.5"/>'
        o += f'<path d="M{kx + 8},{ky} C{kx + 40},{ky - 4} {kx + 80},{ky - 6} 214,{ky * 0.4 - 30:.0f}" stroke="{shade(skin, 0.1)}" stroke-width="2.2" fill="none" opacity="0.3"/>'
    o += f'<path d="M140,14 C170,32 200,30 220,12" stroke="{shade(skin, -0.3)}" stroke-width="3" fill="none" opacity="0.4"/>'
    # sleeve + shirt cuff
    o += f'<path d="M206,-96 C260,-80 330,-40 380,-10 L380,140 C320,110 250,60 206,30 C236,0 240,-60 206,-96 Z" fill="{sleeve}"/>'
    o += f'<path d="M206,-96 C240,-60 236,0 206,30" stroke="#e8e2d2" stroke-width="10" fill="none"/>'
    o += f'<path d="M250,-80 C300,-56 340,-30 380,-6" stroke="{shade(sleeve, 0.14)}" stroke-width="5" fill="none" opacity="0.4"/>'
    return o + "</g>"


def walker(D, fid, x, y, h, kind="redboy", dirx=1, lx=-1, op=1.0, colors=None, skin=SKIN):
    """Side-view walker (facing +x when dirx=1). Legs {fid}-kb/-kf pivot at hip, arms {fid}-ab/-af at shoulder."""
    shirt, vest, trou, hk, hc, xtra = KINDS[kind]
    if colors:
        shirt, vest, trou = colors.get("shirt", shirt), colors.get("vest", vest), colors.get("trou", trou)
        hc = colors.get("head", hc)
    l2 = lx * dirx
    sc = h / 100
    s = f'<g id="{fid}" transform="translate({x:.1f},{y:.1f}) scale({sc * dirx:.4f},{sc:.4f})" opacity="{op}">'
    s += f'<ellipse cx="{-l2 * 10:.1f}" cy="0.2" rx="17" ry="2.6" fill="#140e0a" opacity="0.45" filter="{D.blur(1)}"/>'

    def leg(c):
        p = limb([(0, -47), (0.8, -36), (1.6, -25), (0.6, -14), (-0.6, -3)], [5.0, 4.3, 3.2, 3.4, 2.1])
        shoe = "#2a1e16" if kind != "yeniceri" else "#a8801e"
        o = f'<path d="{p}" fill="{gx(D, c, l2)}"/>'
        if kind == "yeniceri":
            o += f'<path d="{limb([(1.4, -22), (0.6, -14), (-0.6, -3)], [3.6, 3.6, 2.4])}" fill="{gx(D, "#c99a32", l2)}"/>'
        o += f'<path d="M-3,-3.4 C-3.4,-0.2 -2,0.5 0,0.5 L6.5,0.5 C7.6,0.3 7.4,-2 5.2,-2.8 L2,-3.6 Z" fill="{shoe}"/>'
        return f'<g transform="translate(0,47)">{o}</g>'

    def arm(c, front):
        o = f'<path d="{limb([(0, -79.5), (0.6, -70), (0.4, -62.5), (1.8, -54), (2.6, -47)], [3.4, 3.0, 2.6, 2.3, 2.0])}" fill="{gx(D, c, l2)}"/>'
        o += f'<path d="{limb([(2.6, -47.5), (3.0, -44.5), (3.0, -42)], [1.8, 2.0, 1.4])}" fill="{gx(D, skin, l2)}"/>'
        return f'<g transform="translate(0,79.5)">{o}</g>'

    back_c = shade(trou, -0.14)
    sleeve = (cloak_c := (vest if xtra in ("cloak", "robe") else shirt))
    s += f'<g id="{fid}-kb" transform="translate(0,-47)">{leg(back_c)}</g>'
    s += f'<g id="{fid}-ab" transform="translate(0,-79.5)">{arm(shade(sleeve, -0.14), False)}</g>'
    s += f'<g id="{fid}-kf" transform="translate(0,-47)">{leg(trou)}</g>'
    if xtra == "dress":
        body = limb([(0, -80), (0.4, -66), (0.4, -52), (0, -30), (-0.5, -3)], [6.0, 6.4, 6.0, 8.6, 10.4])
        s += f'<path d="{body}" fill="{gx(D, shirt, l2)}"/>'
        s += f'<path d="{limb([(2.2, -54), (2.8, -30), (2.6, -6)], [3.2, 4.2, 5.4])}" fill="{gx(D, vest, l2)}"/>'
    elif xtra in ("cloak", "robe"):
        hem = -13 if xtra == "cloak" else -6
        body = limb([(0, -80), (0.2, -66), (0, -52), (-0.6, -32), (-1.4, hem)], [6.2, 6.6, 6.4, 8.2, 10.0])
        s += f'<path d="{body}" fill="{gx(D, vest, l2)}"/>'
        s += f'<path d="M5.4,-78 C6.4,-60 7.6,-40 8.6,{hem}" stroke="{shade(vest, -0.25)}" stroke-width="0.8" fill="none" opacity="0.6"/>'
        s += f'<path d="M-4,-60 C-4.6,-44 -6,-28 -7.4,{hem + 2}" stroke="{shade(vest, -0.25)}" stroke-width="0.8" fill="none" opacity="0.5"/>'
        if xtra == "robe":
            belt = "#c8a24a" if kind == "yeniceri" else shade(vest, -0.22)
            s += f'<path d="M-6.6,-55.5 L6.8,-55.5 L6.9,-51.5 L-6.7,-51.5 Z" fill="{belt}"/>'
    else:
        s += f'<path d="{limb([(0, -80), (0.4, -66), (0.2, -52), (0, -36)], [6.0, 6.6, 6.2, 7.6])}" fill="{gx(D, shirt, l2)}"/>'
        s += f'<path d="M-6.4,-56.5 L6.8,-56.5 L7,-51.5 L-6.6,-51.5 Z" fill="{SASH.get(kind, "#7a3a2a")}"/>'
        s += f'<path d="{limb([(-1.4, -80), (-1.8, -68), (-2.0, -57)], [4.4, 4.6, 4.4])}" fill="{gx(D, vest, l2)}"/>'
    hd = f'<path d="M-1.2,-87 L-1.6,-80.5 L3,-80.5 L2.6,-87 Z" fill="{shade(skin, -0.08)}"/>'
    hd += (f'<path d="M0.4,-100.8 C4.2,-100.8 6.1,-97.8 6.0,-95 L7.0,-92.4 L6.0,-91.6 C6.2,-89.2 5.0,-86.6 1.6,-86.4 '
           f'C-2.4,-86.6 -5.2,-89.4 -5.2,-93.6 C-5.2,-97.8 -3.2,-100.8 0.4,-100.8 Z" fill="{D.rad([(0, shade(skin, 0.05)), (0.75, skin), (1, shade(skin, -0.14))], cx=0.6, cy=0.4)}"/>')
    hd += f'<ellipse cx="-0.6" cy="-93" rx="1.1" ry="1.7" fill="{shade(skin, -0.1)}"/>'
    hd += f'<circle cx="3.8" cy="-94" r="0.5" fill="#2a1a10"/><path d="M2.6,-95.8 q1.4,-0.6 2.8,0" stroke="#3a2618" stroke-width="0.6" fill="none"/>'
    if hk in ("hair",) or hk == "cap":
        hd += f'<path d="M-5.4,-92 C-6,-100 -1,-101.4 1,-101.2 C4.6,-101 6.4,-98 5.8,-96 C3,-97.6 0,-97 -1.4,-95 C-2.6,-93 -4,-92 -5.4,-92 Z" fill="#3a2618"/>'
    hd += headwear(D, kind, hk, hc, l2, False, "#3a2618")
    s += f'<g id="{fid}-bas" transform="translate(0,-86)"><g transform="translate(0,86)">{hd}</g></g>'
    s += f'<g id="{fid}-af" transform="translate(0,-79.5)">{arm(sleeve, True)}</g>'
    return s + "</g>"
