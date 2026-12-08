"""paintkit — painted (matte-painting / oil) SVG kit for realistic 2D films and illustrations.

Every function returns SVG text. Gradients, filters and clips are registered in a per-document Defs object (D):
ask for D.lin(...)/D.rad(...)/D.blur(...)/D.clip(...) and get back a url(#id); doc(D, body) wraps the document.
Typical use: paint static backgrounds with it once and rasterise them (render.py, 2x) to bg/*.jpg; keep the animated
layers (figures from figkit.py, water glitter, fire, smoke) vector on top (stagekit.py).

Contents: colour (rgb, mix, shade), Defs/doc, texture filters (relief, rough, canvas_filter), noise_clouds,
noise_layer, brush strokes, ridge/ridge_pts (mountains), sky, glow, fog, clouds, rays, tree, poplar, grass, house,
church, mosque, simple legacy figures (figure/walker, superseded by figkit), sheep, fire, lantern, vignette.
KINDS holds example costume palettes (shirt, vest, trousers, headwear kind, headwear colour, extra) - extend it.
"""
import colorsys
import math
import random

W, H = 1920, 1080


# ---------------------------------------------------------------- colour
def rgb(c):
    c = c.lstrip("#")
    return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))


def hexc(r, g, b):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in (r, g, b))


def mix(a, b, t):
    A, B = rgb(a), rgb(b)
    return hexc(*(A[i] + (B[i] - A[i]) * t for i in range(3)))


def shade(c, dv=0.0, ds=0.0, dh=0.0):
    r, g, b = (v / 255 for v in rgb(c))
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    l = max(0, min(1, l + dv))
    s = max(0, min(1, s + ds))
    h = (h + dh) % 1
    return hexc(*(v * 255 for v in colorsys.hls_to_rgb(h, l, s)))


# ---------------------------------------------------------------- defs registry
class Defs:
    def __init__(self, prefix="d"):
        self.items, self.n, self.p, self.cache = [], 0, prefix, {}

    def _id(self):
        self.n += 1
        return f"{self.p}{self.n}"

    def lin(self, stops, x1=0, y1=0, x2=0, y2=1, units=None):
        key = ("lin", tuple(map(tuple, stops)), x1, y1, x2, y2, units)
        if key in self.cache:
            return self.cache[key]
        i = self._id()
        u = f' gradientUnits="{units}"' if units else ""
        s = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else "") + "/>"
                    for o, c, *a in stops)
        self.items.append(f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{u}>{s}</linearGradient>')
        self.cache[key] = f"url(#{i})"
        return self.cache[key]

    def rad(self, stops, cx=0.5, cy=0.5, r=0.5, fx=None, fy=None, units=None):
        key = ("rad", tuple(map(tuple, stops)), cx, cy, r, fx, fy, units)
        if key in self.cache:
            return self.cache[key]
        i = self._id()
        u = f' gradientUnits="{units}"' if units else ""
        f = (f' fx="{fx}"' if fx is not None else "") + (f' fy="{fy}"' if fy is not None else "")
        s = "".join(f'<stop offset="{o}" stop-color="{c}"' + (f' stop-opacity="{a[0]}"' if a else "") + "/>"
                    for o, c, *a in stops)
        self.items.append(f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}"{f}{u}>{s}</radialGradient>')
        self.cache[key] = f"url(#{i})"
        return self.cache[key]

    def blur(self, sd):
        key = ("blur", sd)
        if key in self.cache:
            return self.cache[key]
        i = self._id()
        self.items.append(f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%">'
                          f'<feGaussianBlur stdDeviation="{sd}"/></filter>')
        self.cache[key] = f"url(#{i})"
        return self.cache[key]

    def clip(self, inner):
        i = self._id()
        self.items.append(f'<clipPath id="{i}">{inner}</clipPath>')
        return f"url(#{i})"

    def raw(self, s):
        self.items.append(s)

    def svg(self):
        return "<defs>" + "".join(self.items) + "</defs>"


def doc(D, body, w=W, h=H, extra_defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {w} {h}" width="{w}" height="{h}">{D.svg()}{extra_defs}{body}</svg>')


# ---------------------------------------------------------------- texture
def relief(D, freq=(0.01, 0.03), octaves=5, seed=1, az=225, el=35, scale=6, k=0.75, bright=1.25):
    """Filter: multiply the shape by a lit fractal-noise relief (rock, forest, grass, cloth). k = strength."""
    key = ("relief", freq, octaves, seed, az, el, scale, k, bright)
    if key in D.cache:
        return D.cache[key]
    i = D._id()
    fx, fy = freq if isinstance(freq, tuple) else (freq, freq)
    D.raw(f'<filter id="{i}" x="0" y="0" width="{W}" height="{H}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
          f'<feTurbulence type="fractalNoise" baseFrequency="{fx} {fy}" numOctaves="{octaves}" seed="{seed}" result="n"/>'
          f'<feDiffuseLighting in="n" surfaceScale="{scale}" diffuseConstant="{bright}" lighting-color="#fff" result="l">'
          f'<feDistantLight azimuth="{az}" elevation="{el}"/></feDiffuseLighting>'
          f'<feComposite in="SourceGraphic" in2="l" operator="arithmetic" k1="{k}" k2="{1 - k}" k3="0" k4="0" result="m"/>'
          f'<feComposite in="m" in2="SourceAlpha" operator="in"/></filter>')
    D.cache[key] = f"url(#{i})"
    return D.cache[key]


def rough(D, freq=0.04, scale=8, seed=3, octaves=3):
    """Filter: displace edges with noise (leafy canopies, rocky ridges, torn cloud edges)."""
    key = ("rough", freq, scale, seed, octaves)
    if key in D.cache:
        return D.cache[key]
    i = D._id()
    D.raw(f'<filter id="{i}" x="-10%" y="-10%" width="120%" height="120%">'
          f'<feTurbulence type="turbulence" baseFrequency="{freq}" numOctaves="{octaves}" seed="{seed}" result="n"/>'
          f'<feDisplacementMap in="SourceGraphic" in2="n" scale="{scale}" xChannelSelector="R" yChannelSelector="G"/></filter>')
    D.cache[key] = f"url(#{i})"
    return D.cache[key]


def noise_clouds(D, x, y, w, h, color="#fbf3e2", shade_col="#9aa6b4", freq=(0.0025, 0.009), seed=4, cover=0.55,
                 op=0.9, az=220, el=40, fade=0.7):
    """Volumetric-looking clouds: thresholded fractal noise, lit from az/el, coloured shadow->light."""
    i = D._id()
    a = 6.0
    b = -cover * a + 0.3
    sc, lc = rgb(shade_col), rgb(color)
    D.raw(f'<filter id="{i}" x="{x}" y="{y}" width="{w}" height="{h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
          f'<feTurbulence type="fractalNoise" baseFrequency="{freq[0]} {freq[1]}" numOctaves="6" seed="{seed}" result="n"/>'
          f'<feColorMatrix in="n" type="matrix" values="0 0 0 0 1  0 0 0 0 1  0 0 0 0 1  {a} 0 0 0 {b:.2f}" result="mask"/>'
          f'<feDiffuseLighting in="n" surfaceScale="9" diffuseConstant="1.1" lighting-color="#fff" result="lit">'
          f'<feDistantLight azimuth="{az}" elevation="{el}"/></feDiffuseLighting>'
          f'<feComponentTransfer in="lit" result="lit2">'
          f'<feFuncR type="table" tableValues="{sc[0] / 255:.2f} {lc[0] / 255:.2f}"/>'
          f'<feFuncG type="table" tableValues="{sc[1] / 255:.2f} {lc[1] / 255:.2f}"/>'
          f'<feFuncB type="table" tableValues="{sc[2] / 255:.2f} {lc[2] / 255:.2f}"/></feComponentTransfer>'
          f'<feComposite in="lit2" in2="mask" operator="in" result="c"/><feGaussianBlur in="c" stdDeviation="1.2"/></filter>')
    m = D._id()
    D.raw(f'<mask id="{m}" maskUnits="userSpaceOnUse" x="{x}" y="{y}" width="{w}" height="{h}">'
          f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{D.lin([(0, "#fff"), (fade, "#fff"), (1, "#000")])}"/></mask>')
    return f'<g mask="url(#{m})" opacity="{op}"><rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#{i})"/></g>'


def noise_layer(D, x, y, w, h, color, freq=0.02, seed=1, op=0.25, octaves=4, blend="multiply", contrast=2.2, clip=None):
    """Tinted fractal-noise mottling (breaks up flat fills: meadow patches, plaster stains, dust)."""
    i = D._id()
    c = rgb(color)
    fx, fy = freq if isinstance(freq, tuple) else (freq, freq)
    D.raw(f'<filter id="{i}" x="{x}" y="{y}" width="{w}" height="{h}" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">'
          f'<feTurbulence type="fractalNoise" baseFrequency="{fx} {fy}" numOctaves="{octaves}" seed="{seed}" result="n"/>'
          f'<feColorMatrix in="n" type="matrix" values="0 0 0 0 {c[0] / 255:.3f}  0 0 0 0 {c[1] / 255:.3f}  0 0 0 0 {c[2] / 255:.3f}  {contrast} 0 0 0 {-contrast * 0.45:.2f}"/></filter>')
    cp = f' clip-path="{clip}"' if clip else ""
    return f'<g{cp}><rect x="{x}" y="{y}" width="{w}" height="{h}" filter="url(#{i})" opacity="{op}" style="mix-blend-mode:{blend}"/></g>'

def canvas_filter(D, fid="tuval", op=0.10, freq=0.55):
    """Canvas/paper grain multiplied over everything (B8)."""
    D.raw(f'<filter id="{fid}" x="0" y="0" width="100%" height="100%">'
          f'<feTurbulence type="fractalNoise" baseFrequency="{freq}" numOctaves="3" seed="7" result="n"/>'
          f'<feDiffuseLighting in="n" surfaceScale="1.6" lighting-color="#fff" result="l">'
          f'<feDistantLight azimuth="135" elevation="55"/></feDiffuseLighting>'
          f'<feColorMatrix type="saturate" values="0"/></filter>')
    return f'<rect width="{W}" height="{H}" filter="url(#{fid})" opacity="{op}" style="mix-blend-mode:multiply"/>'


def brush(region, base, n, angle=0.0, L=(14, 34), w=(3, 7), dv=0.07, dh=0.01, ds=0.0, op=0.55, seed=1,
          curl=0.3, angle_fn=None, palette=None):
    """Oil-paint strokes inside region=(x0,y0,x1,y1) or a callable returning (x,y) or None."""
    rnd = random.Random(seed)
    out = []
    tries = 0
    while len(out) < n and tries < n * 6:
        tries += 1
        if callable(region):
            p = region(rnd)
            if p is None:
                continue
            x, y = p
        else:
            x0, y0, x1, y1 = region
            x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        a = (angle_fn(x, y) if angle_fn else angle) + rnd.gauss(0, 0.18)
        l, ww = rnd.uniform(*L), rnd.uniform(*w)
        b0 = rnd.choice(palette) if palette else base
        c = shade(b0, dv=rnd.uniform(-dv, dv), dh=rnd.uniform(-dh, dh), ds=rnd.uniform(-ds, ds) if ds else 0)
        dx, dy = math.cos(a) * l / 2, math.sin(a) * l / 2
        b = rnd.uniform(-curl, curl)
        qx, qy = x - dy * b, y + dx * b
        out.append(f'<path d="M{x - dx:.1f},{y - dy:.1f} Q{qx:.1f},{qy:.1f} {x + dx:.1f},{y + dy:.1f}" '
                   f'stroke="{c}" stroke-width="{ww:.1f}" stroke-linecap="round" fill="none"/>')
    return f'<g opacity="{op}">' + "".join(out) + "</g>"


def in_poly(poly):
    """Region sampler for brush(): random point inside a polygon (rejection in its bbox)."""
    xs, ys = [p[0] for p in poly], [p[1] for p in poly]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)

    def inside(x, y):
        c = False
        j = len(poly) - 1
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


def pts(poly):
    return " ".join(f"{x:.1f},{y:.1f}" for x, y in poly)


# ---------------------------------------------------------------- landscape
def ridge_pts(y0, amp, seed, x0=-20, x1=W + 20, step=8, freq=0.004, octaves=4, sharp=0.0):
    rnd = random.Random(seed)
    ph = [rnd.uniform(0, 6.28) for _ in range(octaves)]
    out = []
    x = x0
    while x <= x1 + step:
        y = y0
        for o in range(octaves):
            s = math.sin(x * freq * (2.1 ** o) + ph[o])
            if sharp:
                s = s * (1 - sharp) + (2 * abs(s) - 1) * sharp
            y += amp / (1.9 ** o) * s
        out.append((x, y))
        x += step
    return out


def ridge(D, y0, amp, seed, top, bottom=None, base=H + 10, op=1.0, blur=0, strokes=0, stroke_col=None,
          x0=-20, x1=W + 20, freq=0.004, octaves=4, rim=None, tex=None, edge=None, sharp=0.0):
    p = ridge_pts(y0, amp, seed, x0, x1, freq=freq, octaves=octaves, sharp=sharp)
    poly = p + [(x1, base), (x0, base)]
    fill = D.lin([(0, top), (1, bottom or top)]) if bottom else top
    f = f' filter="{D.blur(blur)}"' if blur else ""
    t = f' filter="{tex}"' if tex else ""
    e = f' filter="{edge}"' if edge else ""
    s = f'<g opacity="{op}"{f}><g{e}><polygon points="{pts(poly)}" fill="{fill}"{t}/></g>'
    if rim:
        s += f'<polyline points="{pts(p)}" fill="none" stroke="{rim}" stroke-width="2.2" opacity="0.55"/>'
    if strokes:
        cp = D.clip(f'<polygon points="{pts(poly)}"/>')
        ys = min(q[1] for q in p)
        s += f'<g clip-path="{cp}">' + brush((x0, ys, x1, base), stroke_col or top, strokes, angle=-0.25,
                                             L=(20, 60), w=(4, 10), op=0.45, seed=seed + 50) + "</g>"
    return s + "</g>"


def sky(D, stops, x=0, y=0, w=W, h=H):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{D.lin(stops)}"/>'


def glow(D, cx, cy, r, color, op=0.8, ry=None):
    g = D.rad([(0, color, op), (0.35, color, op * 0.45), (1, color, 0)])
    return f'<ellipse cx="{cx}" cy="{cy}" rx="{r}" ry="{ry or r}" fill="{g}"/>'


def fog(D, y, h, color, op=0.6, x=-20, w=W + 40):
    g = D.lin([(0, color, 0), (0.5, color, 1), (1, color, 0)])
    return f'<rect x="{x}" y="{y - h / 2:.1f}" width="{w}" height="{h}" fill="{g}" opacity="{op}"/>'


def clouds(D, y, n, color, seed, rx=(120, 320), ry=(18, 45), op=0.5, x0=0, x1=W, blur=10):
    rnd = random.Random(seed)
    s = f'<g filter="{D.blur(blur)}" opacity="{op}">'
    for _ in range(n):
        cx, cy = rnd.uniform(x0, x1), y + rnd.gauss(0, 25)
        a, b = rnd.uniform(*rx), rnd.uniform(*ry)
        s += f'<ellipse cx="{cx:.0f}" cy="{cy:.0f}" rx="{a:.0f}" ry="{b:.0f}" fill="{shade(color, rnd.uniform(-0.05, 0.05))}"/>'
    return s + "</g>"


def rays(D, ox, oy, n, length, spread, color, seed, op=0.22, width=(30, 90), ang0=1.2):
    """Light shafts from (ox,oy), fanning around angle ang0 (radians, 0 = right, pi/2 = down)."""
    rnd = random.Random(seed)
    g = D.lin([(0, color, 0.9), (1, color, 0)], x1=0, y1=0, x2=1, y2=0)
    s = f'<g filter="{D.blur(10)}" opacity="{op}" style="mix-blend-mode:screen">'
    for _ in range(n):
        a = ang0 + rnd.uniform(-spread, spread)
        wd = rnd.uniform(*width)
        L = length * rnd.uniform(0.7, 1.1)
        s += (f'<g transform="translate({ox},{oy}) rotate({math.degrees(a):.1f})">'
              f'<polygon points="0,{-wd * 0.15:.0f} {L:.0f},{-wd / 2:.0f} {L:.0f},{wd / 2:.0f} 0,{wd * 0.15:.0f}" fill="{g}"/></g>')
    return s + "</g>"


# ---------------------------------------------------------------- vegetation
def tree(D, x, y, h, dark, light, seed, lightdir=(-0.6, -0.8), trunk="#3b2c22", op=1.0, blobs=40, wide=0.55,
         strokes=60, blur=0):
    """Broad-leaf tree: overlapping canopy blobs, dark at the shadow side, light toward lightdir."""
    rnd = random.Random(seed)
    cw = h * wide
    cy = y - h * 0.62
    if h < 45:          # distant tree: soft painted dab, no trunk detail
        s = f'<g opacity="{op}" filter="{D.blur(max(0.4, h * 0.025))}">'
        s += f'<rect x="{x - h * 0.03:.1f}" y="{y - h * 0.35:.1f}" width="{max(1, h * 0.06):.1f}" height="{h * 0.35:.1f}" fill="{trunk}"/>'
        for k in range(5):
            bx, by = x + rnd.uniform(-cw * 0.3, cw * 0.3), cy + rnd.uniform(-h * 0.15, h * 0.12)
            r = h * rnd.uniform(0.18, 0.28)
            s += f'<ellipse cx="{bx:.1f}" cy="{by:.1f}" rx="{r * 1.1:.1f}" ry="{r:.1f}" fill="{mix(dark, light, max(0, 0.5 - (by - cy) / h * 2 - (bx - x) / cw))}"/>'
        return s + "</g>"
    f = f' filter="{D.blur(blur)}"' if blur else ""
    s = f'<g opacity="{op}"{f}>'
    tw = max(2, h * 0.045)
    s += (f'<path d="M{x - tw:.1f},{y} C{x - tw * 0.6:.1f},{y - h * 0.3:.1f} {x - tw * 0.4:.1f},{y - h * 0.45:.1f} {x - tw * 1.8:.1f},{cy:.1f} '
          f'L{x + tw * 1.4:.1f},{cy:.1f} C{x + tw * 0.4:.1f},{y - h * 0.45:.1f} {x + tw * 0.6:.1f},{y - h * 0.3:.1f} {x + tw:.1f},{y} Z" fill="{trunk}"/>')
    lx, ly = lightdir
    s += f'<g filter="{rough(D, 0.9 / max(8, h * 0.12), max(3, h * 0.07), seed % 7)}"><g filter="{relief(D, 0.25 / max(4, h * 0.02), 3, seed % 5, scale=3, k=0.55)}">'
    for k in range(blobs):
        a = rnd.uniform(0, 6.28)
        rr = rnd.uniform(0, 1) ** 0.6
        bx = x + math.cos(a) * rr * cw * 0.5
        by = cy + math.sin(a) * rr * h * 0.33
        r = h * rnd.uniform(0.07, 0.14)
        t = 0.5 + 0.5 * ((bx - x) / (cw * 0.5 + 1e-6) * lx + (by - cy) / (h * 0.33) * ly) / 1.2
        t = max(0, min(1, t + rnd.uniform(-0.15, 0.15)))
        c = mix(dark, light, t * 0.85)
        s += f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="{r:.1f}" fill="{c}"/>'
    s += "</g></g>"
    if strokes:
        s += brush(lambda r: (x + r.gauss(0, cw * 0.2) - cw * 0.08, cy + r.gauss(0, h * 0.12) - h * 0.05), mix(dark, light, 0.75),
                   strokes, angle=-0.6, L=(h * 0.02, h * 0.045), w=(h * 0.01, h * 0.02), op=0.35, seed=seed + 3, dv=0.05)
    return s + "</g>"


def poplar(D, x, y, h, dark, light, seed, op=1.0, blur=0):
    rnd = random.Random(seed)
    w = h * 0.13
    f = f' filter="{D.blur(blur)}"' if blur else ""
    g = D.lin([(0, light), (0.55, dark), (1, shade(dark, -0.06))], x1=0, y1=0, x2=1, y2=0)
    s = f'<g opacity="{op}"{f}><path d="M{x},{y - h} C{x + w},{y - h * 0.75} {x + w * 1.1},{y - h * 0.25} {x + w * 0.4},{y - h * 0.05} ' \
        f'L{x - w * 0.4},{y - h * 0.05} C{x - w * 1.1},{y - h * 0.25} {x - w},{y - h * 0.75} {x},{y - h} Z" fill="{g}"/>'
    s += brush((x - w * 0.8, y - h * 0.95, x + w * 0.2, y - h * 0.1), light, int(h / 6), angle=-1.3, L=(h * 0.05, h * 0.1),
               w=(1.5, 3.5), op=0.5, seed=seed)
    s += f'<rect x="{x - 1.5}" y="{y - h * 0.06}" width="3" height="{h * 0.06}" fill="#3a2c20"/></g>'
    return s


def grass(D, x0, x1, y0, y1, base, n, seed, op=0.6, hgt=(8, 22)):
    rnd = random.Random(seed)
    s = f'<g opacity="{op}">'
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        k = (y - y0) / max(1, y1 - y0)
        hh = rnd.uniform(*hgt) * (0.5 + k)
        c = shade(base, rnd.uniform(-0.08, 0.1))
        s += f'<path d="M{x:.0f},{y:.0f} q{rnd.uniform(-4, 4):.1f},{-hh * 0.6:.1f} {rnd.uniform(-6, 6):.1f},{-hh:.1f}" stroke="{c}" stroke-width="{1 + k * 1.5:.1f}" fill="none" stroke-linecap="round"/>'
    return s + "</g>"


# ---------------------------------------------------------------- architecture
def house(D, x, y, w, h, depth=0.45, roof_h=None, wall="#d9cfba", side=None, roof="#4a3a30", stone="#8a7d6a",
          light=1, lit=False, win_col="#ffb35c", door=True, chimney=True, seed=0, op=1.0, blur=0, eave=None,
          stone_frac=0.4, shadow="#2c2520"):
    """2.5-D Balkan village house. (x,y) = front-bottom-left corner. light=+1 sun from left (front lit),
    light=-1 sun from right (side lit)."""
    rnd = random.Random(seed)
    roof_h = roof_h or h * 0.75
    dw = w * depth
    dy = -dw * 0.28
    side = side or shade(wall, -0.18)
    fw, sw = (wall, side) if light > 0 else (shade(wall, -0.12), shade(wall, 0.05))
    f = f' filter="{D.blur(blur)}"' if blur else ""
    s = f'<g opacity="{op}"{f}>'
    # side wall (to the right, receding)
    s += f'<polygon points="{x + w},{y} {x + w + dw},{y + dy} {x + w + dw},{y + dy - h} {x + w},{y - h}" fill="{sw}"/>'
    # front wall: stone base + plaster
    sh = h * stone_frac
    s += f'<rect x="{x}" y="{y - h}" width="{w}" height="{h}" fill="{fw}"/>'
    s += f'<rect x="{x}" y="{y - sh}" width="{w}" height="{sh}" fill="{stone}"/>'
    s += f'<polygon points="{x + w},{y} {x + w + dw},{y + dy} {x + w + dw},{y + dy - sh} {x + w},{y - sh}" fill="{shade(stone, -0.12)}"/>'
    for _ in range(int(w * sh / 140)):
        sx, sy = rnd.uniform(x + 2, x + w - 8), rnd.uniform(y - sh + 2, y - 4)
        s += f'<rect x="{sx:.1f}" y="{sy:.1f}" width="{rnd.uniform(5, 12):.1f}" height="{rnd.uniform(3, 6):.1f}" rx="1.5" fill="{shade(stone, rnd.uniform(-0.1, 0.08))}" opacity="0.8"/>'
    # roof (hip roof: front plane + side plane)
    ev = eave or w * 0.08
    ry = y - h
    top_l, top_r = (x + w * 0.3, ry - roof_h), (x + w * 0.7 + dw, ry - roof_h + dy)
    s += f'<polygon points="{x - ev},{ry + ev * 0.3} {x + w + ev * 0.6},{ry + ev * 0.3} {top_r[0]},{top_r[1]} {top_l[0]},{top_l[1]}" fill="{roof if light > 0 else shade(roof, -0.08)}"/>'
    s += f'<polygon points="{x + w + ev * 0.6},{ry + ev * 0.3} {x + w + dw + ev},{ry + dy + ev * 0.3} {top_r[0]},{top_r[1]}" fill="{shade(roof, -0.12 if light > 0 else 0.06)}"/>'
    # roof shingle strokes
    cp = D.clip(f'<polygon points="{x - ev},{ry + ev * 0.3} {x + w + ev * 0.6},{ry + ev * 0.3} {top_r[0]},{top_r[1]} {top_l[0]},{top_l[1]}"/>')
    s += f'<g clip-path="{cp}">' + brush((x - ev, ry - roof_h, x + w + dw, ry + ev), roof, int(w * roof_h / 120),
                                          angle=1.45, L=(6, 14), w=(2, 4), op=0.55, seed=seed + 9, dv=0.09) + "</g>"
    # eave shadow on wall
    s += f'<rect x="{x}" y="{ry}" width="{w}" height="{max(3, h * 0.08):.1f}" fill="{shadow}" opacity="0.35"/>'
    # windows + door
    ww, wh = w * 0.14, h * 0.22
    for wx in (x + w * 0.16, x + w * 0.62):
        wy = y - h * 0.68
        if lit:
            s += glow(D, wx + ww / 2, wy + wh / 2, ww * 2.2, win_col, 0.35)
        s += f'<rect x="{wx:.1f}" y="{wy:.1f}" width="{ww:.1f}" height="{wh:.1f}" fill="{win_col if lit else "#2a2420"}"/>'
        s += f'<rect x="{wx - 1.5:.1f}" y="{wy + wh:.1f}" width="{ww + 3:.1f}" height="2.5" fill="{shade(wall, -0.25)}"/>'
    if door:
        dx0 = x + w * 0.4
        s += f'<rect x="{dx0:.1f}" y="{y - h * 0.5:.1f}" width="{w * 0.16:.1f}" height="{h * 0.5:.1f}" fill="#3b2a1e"/>'
    if chimney:
        cx = x + w * 0.62
        s += f'<rect x="{cx:.1f}" y="{ry - roof_h * 0.85:.1f}" width="{w * 0.07:.1f}" height="{roof_h * 0.5:.1f}" fill="{shade(stone, -0.05)}"/>'
    # ground contact shadow
    s += f'<ellipse cx="{x + w * 0.6 + dw * 0.3:.1f}" cy="{y + 2}" rx="{w * 0.7:.1f}" ry="{max(3, w * 0.04):.1f}" fill="{shadow}" opacity="0.35" filter="{D.blur(3)}"/>'
    return s + "</g>"


def church(D, x, y, s=1.0, wall="#cfc3a8", roof="#5a4636", stone="#9a8c74", light=1, bell_id=None, op=1.0, blur=0):
    """Small Serbian-Byzantine stone church with a bell gable. (x,y) = front-bottom-left. Returns (static svg,
    bell group svg placed at its pivot) so the bell can swing on a separate layer."""
    w, h = 220 * s, 150 * s
    out = house(D, x, y, w, h, depth=0.9, roof_h=70 * s, wall=wall, roof=roof, stone=stone, light=light,
                door=False, chimney=False, stone_frac=0.25, seed=5, op=op, blur=blur)
    # apse drum + dome
    cx, cy = x + w * 0.55, y - h - 70 * s
    g = D.lin([(0, shade(wall, 0.06)), (1, shade(wall, -0.2))], x1=0, y1=0, x2=1, y2=0)
    out += f'<rect x="{cx - 34 * s:.1f}" y="{cy - 40 * s:.1f}" width="{68 * s:.1f}" height="{60 * s:.1f}" fill="{g}"/>'
    out += f'<path d="M{cx - 40 * s:.1f},{cy - 38 * s:.1f} Q{cx:.1f},{cy - 100 * s:.1f} {cx + 40 * s:.1f},{cy - 38 * s:.1f} Z" fill="{roof}"/>'
    out += f'<line x1="{cx:.1f}" y1="{cy - 80 * s:.1f}" x2="{cx:.1f}" y2="{cy - 112 * s:.1f}" stroke="#2b2420" stroke-width="{3 * s:.1f}"/>'
    out += f'<line x1="{cx - 10 * s:.1f}" y1="{cy - 102 * s:.1f}" x2="{cx + 10 * s:.1f}" y2="{cy - 102 * s:.1f}" stroke="#2b2420" stroke-width="{3 * s:.1f}"/>'
    # arched door
    dx = x + w * 0.42
    out += f'<path d="M{dx:.1f},{y} v{-55 * s:.1f} a{16 * s:.1f},{16 * s:.1f} 0 0 1 {32 * s:.1f},0 v{55 * s:.1f} Z" fill="#2e241c"/>'
    # bell gable on the front-left
    gx, gy = x + w * 0.12, y - h - 30 * s
    out += f'<path d="M{gx - 26 * s:.1f},{gy + 32 * s:.1f} v{-70 * s:.1f} l{26 * s:.1f},{-24 * s:.1f} l{26 * s:.1f},{24 * s:.1f} v{70 * s:.1f} Z" fill="{shade(wall, 0.03)}"/>'
    out += f'<path d="M{gx - 14 * s:.1f},{gy + 10 * s:.1f} v{-40 * s:.1f} a{14 * s:.1f},{14 * s:.1f} 0 0 1 {28 * s:.1f},0 v{40 * s:.1f} Z" fill="#241c16"/>'
    bell = (f'<g id="{bell_id or "can"}" transform="translate({gx:.1f},{gy - 42 * s:.1f})">'
            f'<line x1="0" y1="0" x2="0" y2="{8 * s:.1f}" stroke="#3a2e22" stroke-width="{2 * s:.1f}"/>'
            f'<path d="M{-9 * s:.1f},{30 * s:.1f} C{-9 * s:.1f},{14 * s:.1f} {-6 * s:.1f},{7 * s:.1f} 0,{7 * s:.1f} C{6 * s:.1f},{7 * s:.1f} {9 * s:.1f},{14 * s:.1f} {9 * s:.1f},{30 * s:.1f} Z" '
            f'fill="{D.lin([(0, "#e0b860"), (1, "#7a5a26")], x1=0, y1=0, x2=1, y2=0)}"/></g>')
    return out, bell


def mosque(D, cx, y, s=1.0, col="#c9c2b2", dome="#8f969a", light=1, minarets=2, op=1.0, blur=0, lead=None):
    """Ottoman mosque silhouette: prayer hall + cascading half domes + main dome + pencil minarets."""
    f = f' filter="{D.blur(blur)}"' if blur else ""
    dk = shade(col, -0.18)
    lead = lead or dome
    gw = D.lin([(0, shade(col, 0.08) if light > 0 else dk), (1, dk if light > 0 else shade(col, 0.08))], x1=0, y1=0, x2=1, y2=0)
    gd = D.lin([(0, shade(lead, 0.12) if light > 0 else shade(lead, -0.12)), (1, shade(lead, -0.12) if light > 0 else shade(lead, 0.12))], x1=0, y1=0, x2=1, y2=0)
    o = f'<g opacity="{op}"{f}>'
    o += f'<rect x="{cx - 150 * s:.1f}" y="{y - 70 * s:.1f}" width="{300 * s:.1f}" height="{70 * s:.1f}" fill="{gw}"/>'
    for k in (-1, 1):   # half domes
        o += f'<path d="M{cx + k * 40 * s - 55 * s:.1f},{y - 70 * s:.1f} A{55 * s:.1f},{40 * s:.1f} 0 0 1 {cx + k * 40 * s + 55 * s:.1f},{y - 70 * s:.1f} Z" fill="{gd}"/>'
    o += f'<rect x="{cx - 62 * s:.1f}" y="{y - 112 * s:.1f}" width="{124 * s:.1f}" height="{44 * s:.1f}" fill="{gw}"/>'
    o += f'<path d="M{cx - 70 * s:.1f},{y - 110 * s:.1f} A{70 * s:.1f},{62 * s:.1f} 0 0 1 {cx + 70 * s:.1f},{y - 110 * s:.1f} Z" fill="{gd}"/>'
    o += f'<line x1="{cx:.1f}" y1="{y - 172 * s:.1f}" x2="{cx:.1f}" y2="{y - 196 * s:.1f}" stroke="#c8a24a" stroke-width="{2.5 * s:.1f}"/>'
    for i in range(minarets):
        mx = cx + (-1 if i % 2 == 0 else 1) * (165 + 30 * (i // 2)) * s
        mh = (300 - 40 * (i // 2)) * s
        o += f'<rect x="{mx - 7 * s:.1f}" y="{y - mh:.1f}" width="{14 * s:.1f}" height="{mh:.1f}" fill="{gw}"/>'
        o += f'<rect x="{mx - 11 * s:.1f}" y="{y - mh * 0.72:.1f}" width="{22 * s:.1f}" height="{4 * s:.1f}" fill="{dk}"/>'
        o += f'<path d="M{mx - 8 * s:.1f},{y - mh:.1f} L{mx:.1f},{y - mh - 55 * s:.1f} L{mx + 8 * s:.1f},{y - mh:.1f} Z" fill="{gd}"/>'
    return o + "</g>"


# ---------------------------------------------------------------- people
# Figure units: 100 = full height, feet at y=0. Light comes from `lx` (-1 left, +1 right).
SKIN = "#c8916c"
KINDS = {
    #          shirt      vest/robe   trousers   head        headcol    extra
    "man":    ("#e4dccb", "#4a3b2e", "#4e4236", "cap",      "#5a4632", None),
    "man2":   ("#ddd3bf", "#5d4a36", "#3f362e", "cap",      "#3c3228", None),
    "man3":   ("#e8e0d0", "#38404a", "#4a3e32", "hair",     "#3a2a1e", None),
    "woman":  ("#e8e0cf", "#5a2e2a", "#e8e0cf", "scarf",    "#efe6d2", "dress"),
    "woman2": ("#e2d8c4", "#2e3a4a", "#e2d8c4", "scarf",    "#d8c9a8", "dress"),
    "boy":    ("#e6decd", "#6a5640", "#5c4a38", "hair",     "#4a3424", None),
    "boy2":   ("#ddd4c0", "#5a6048", "#4e4032", "hair",     "#2e2218", None),
    "girl":   ("#ece4d2", "#7a3a30", "#ece4d2", "scarf",    "#e8d6b0", "dress"),
    "priest": ("#1e1c1e", "#1e1c1e", "#1e1c1e", "kalimavki", "#151314", "robe"),
    "memur":  ("#e8e2d2", "#2f4a3a", "#3a3a32", "kavuk",    "#f0ece2", "robe"),
    "katip":  ("#e8e2d2", "#5a4a32", "#3a3a32", "sarik",    "#ece6d6", "robe"),
    "surucu": ("#d8cdb4", "#6b4a2e", "#3e3428", "sarik",    "#e0d6c0", "robe"),
    "yeniceri": ("#e8e2d2", "#8e1a20", "#5a1418", "bork",   "#f2eee4", "robe"),
    "redboy": ("#e6decd", "#a3242a", "#5c4a38", "kulah",    "#a3242a", "cloak"),
    "merchant": ("#e0d4b8", "#6a3a5a", "#3e3428", "sarik",  "#e8dcc0", "robe"),
}


def _g(D, c, lx):
    """Horizontal light gradient for a body part."""
    hi, lo = shade(c, 0.07), shade(c, -0.13)
    return D.lin([(0, hi if lx < 0 else lo), (1, lo if lx < 0 else hi)], x1=0, y1=0, x2=1, y2=0)


def head_svg(D, kind, headcol, hair, lx, face=True, back=False, skin=SKIN):
    s = ""
    sk = _g(D, skin, lx)
    if kind == "kalimavki":
        s += f'<path d="M-7,-90 L-6.5,-104 L6.5,-104 L7,-90 Z" fill="{headcol}"/><rect x="-7.5" y="-105" width="15" height="2" fill="#2a2628"/>'
    s += f'<ellipse cx="0" cy="-92" rx="6" ry="7.4" fill="{sk}"/>'
    if back and kind != "scarf":
        s += f'<path d="M-6.3,-92 C-6.6,-99 -3,-100.5 0,-100.5 C3,-100.5 6.6,-99 6.3,-92 C6.2,-88 4.5,-85.2 0,-85 C-4.5,-85.2 -6.2,-88 -6.3,-92 Z" fill="{hair}"/>'
    if kind in ("hair", "kalimavki"):
        if back:
            pass
        elif kind == "hair":
            s += f'<path d="M-6.3,-92 C-7,-100 -2,-101.5 0.5,-101 C5,-100.5 7,-97 6.3,-91 C4,-95.5 -3,-96 -6.3,-92 Z" fill="{hair}"/>'
    if kind == "cap":
        s += f'<path d="M-6.8,-94 C-7,-101 -3,-103 0,-103 C4,-103 7,-100 6.8,-94 Z" fill="{headcol}"/>'
    if kind == "scarf":
        s += f'<path d="M-7.5,-84 C-8.5,-95 -5,-101.5 0,-101.5 C5,-101.5 8.5,-95 7.5,-84 L5.5,-86 C6,-92 4,-96.5 0,-96.5 C-4,-96.5 -6,-92 -5.5,-86 Z" fill="{_g(D, headcol, lx)}"/>'
        if back:
            s += f'<ellipse cx="0" cy="-93" rx="7" ry="8.5" fill="{_g(D, headcol, lx)}"/>'
    if kind in ("kavuk", "sarik"):
        big = 1.5 if kind == "kavuk" else 1.0
        s += f'<ellipse cx="0" cy="{-99 - 2 * big:.1f}" rx="{8.5 * big:.1f}" ry="{5.5 * big:.1f}" fill="{_g(D, headcol, lx)}"/>'
        s += f'<path d="M{-7 * big:.1f},{-100 - big:.1f} q{7 * big:.1f},-3 {14 * big:.1f},0" stroke="{shade(headcol, -0.15)}" stroke-width="0.8" fill="none"/>'
        if kind == "kavuk":
            s += f'<rect x="-3" y="-112" width="6" height="6" rx="2" fill="#a3242a" opacity="0.8"/>'
    if kind == "bork":
        s += (f'<path d="M-6.5,-96 L-5,-114 C-3,-118 3,-118 5,-114 L6.5,-96 Z" fill="{_g(D, headcol, lx)}"/>'
              f'<path d="M3,-113 C10,-110 12,-98 10,-82 L7,-82 C8,-96 6,-106 2,-110 Z" fill="{shade(headcol, -0.08)}"/>'
              f'<rect x="-2" y="-104" width="4" height="7" fill="#c8a24a"/>')
    if kind == "kulah":
        s += f'<path d="M-6.5,-96 L-1,-116 C0,-118 1.5,-117 2,-115 L6.5,-96 Z" fill="{_g(D, headcol, lx)}"/>'
        s += f'<ellipse cx="0" cy="-87" rx="6.6" ry="2.4" fill="{shade(SKIN, -0.12)}" opacity="0.0"/>'
    if face and not back:
        s += (f'<ellipse cx="-2.2" cy="-92.5" rx="0.9" ry="0.7" fill="#2a1d16"/>'
              f'<ellipse cx="2.2" cy="-92.5" rx="0.9" ry="0.7" fill="#2a1d16"/>'
              f'<path d="M-1.6,-87.6 q1.6,0.7 3.2,0" stroke="#7a4a36" stroke-width="0.6" fill="none"/>'
              f'<path d="M0,-91 l-0.6,2.4 l1.2,0" stroke="{shade(skin, -0.18)}" stroke-width="0.5" fill="none"/>')
    return s


def figure(D, fid, x, y, h, kind="man", lx=-1, back=False, beard=False, arms="down", walk=False, face=True,
           shadow=True, shadow_dx=None, colors=None, op=1.0, cloak=None, skin=SKIN, extra=""):
    """Front/back-view standing figure, painted. Moving parts are id'd: {fid}-kb/-kf legs (pivot hip),
    {fid}-ab/-af arms (pivot shoulder), {fid}-bas head (pivot neck), {fid}-goz eyes for blink."""
    shirt, vest, trou, hk, hc, xtra = KINDS[kind]
    if colors:
        shirt, vest, trou = colors.get("shirt", shirt), colors.get("vest", vest), colors.get("trou", trou)
        hc = colors.get("head", hc)
    sc = h / 100
    s = f'<g id="{fid}" transform="translate({x:.1f},{y:.1f}) scale({sc:.4f})" opacity="{op}">'
    if shadow:
        sdx = shadow_dx if shadow_dx is not None else -lx * 14
        s += f'<ellipse cx="{sdx:.1f}" cy="0" rx="{16 + abs(sdx) * 0.4:.1f}" ry="3.2" fill="#1a1410" opacity="0.45" filter="{D.blur(1.2)}"/>'
    long_ = xtra in ("dress", "robe")
    # legs
    for side, lid in ((-1, "kb"), (1, "kf")):
        lg = (f'<path d="M{side * 1 - 3.6:.1f},0 L{side * 1 - 3.2:.1f},-46 L{side * 1 + 3.4:.1f},-46 L{side * 1 + 3.2:.1f},0 Z" fill="{_g(D, trou, lx)}"/>'
              f'<path d="M{side * 1 - 4.4:.1f},0.6 C{side * 1 - 4.4:.1f},-3 {side * 1 + 4.5:.1f},-3 {side * 1 + 5:.1f},0.6 Z" fill="#2e241c"/>')
        if kind == "yeniceri":
            lg += f'<path d="M{side * 1 - 3.8:.1f},0 L{side * 1 - 3.6:.1f},-18 L{side * 1 + 3.6:.1f},-18 L{side * 1 + 3.5:.1f},0 Z" fill="#c9a03a"/>'
        s += f'<g id="{fid}-{lid}" transform="translate(0,-46)"><g transform="translate(0,46)">{lg}</g></g>'
    # torso
    if long_:
        hem = -2 if xtra == "dress" else -8
        s += f'<path d="M-10.5,-80 C-12,-60 -14,-30 -15,{hem} L15,{hem} C14,-30 12,-60 10.5,-80 Z" fill="{_g(D, vest if xtra != "dress" else shirt, lx)}"/>'
        if xtra == "dress":
            s += f'<path d="M-9,-62 C-10,-40 -11,-20 -11,{hem} L11,{hem} C11,-20 10,-40 9,-62 Z" fill="{_g(D, vest, lx)}" opacity="0.92"/>'
        if xtra == "robe" and kind not in ("priest",):
            s += f'<path d="M-2,-80 L-3,{hem} L3,{hem} L2,-80 Z" fill="{_g(D, shirt, lx)}"/>'
            s += f'<rect x="-11.5" y="-52" width="23" height="4" fill="{shade(vest, -0.2) if kind != "yeniceri" else "#a3242a"}"/>'
    else:
        s += f'<path d="M-10.5,-80 C-11.5,-66 -11.5,-52 -11,-42 L11,-42 C11.5,-52 11.5,-66 10.5,-80 Z" fill="{_g(D, shirt, lx)}"/>'
        s += f'<path d="M-10.5,-80 C-11.5,-66 -11.5,-52 -11,-46 L-4,-46 L-3.5,-78 Z" fill="{_g(D, vest, lx)}"/>'
        s += f'<path d="M10.5,-80 C11.5,-66 11.5,-52 11,-46 L4,-46 L3.5,-78 Z" fill="{_g(D, vest, lx)}"/>'
        s += f'<rect x="-11.3" y="-48" width="22.6" height="4" fill="{shade(vest, -0.15) if kind != "boy" else "#7a5a3a"}"/>'
    if xtra == "cloak" or cloak:
        cc = cloak or vest
        s += f'<path d="M-11,-82 C-15,-60 -17,-30 -17.5,-12 L-6,-14 L-5,-70 L5,-70 L6,-14 L17.5,-12 C17,-30 15,-60 11,-82 Z" fill="{_g(D, cc, lx)}"/>'
        if back:
            s += f'<path d="M-11,-82 C-15,-60 -17,-30 -17.5,-12 L17.5,-12 C17,-30 15,-60 11,-82 Z" fill="{_g(D, cc, lx)}"/>'
    # cloth folds
    fc = shade(vest if long_ else shirt, -0.22)
    s += (f'<path d="M-4,-70 C-5,-58 -6,-50 -6.5,-44 M5,-72 C5.5,-60 6,-52 7,-44" stroke="{fc}" stroke-width="0.9" fill="none" opacity="0.45"/>')
    if long_:
        s += (f'<path d="M-8,-40 C-9,-28 -10,-16 -11,-4 M7,-38 C8,-26 9,-14 10,-4 M0,-44 C0,-30 1,-16 0,-4" stroke="{fc}" stroke-width="1.1" fill="none" opacity="0.4"/>')
    # arms
    for side, aid in ((-1, "ab"), (1, "af")):
        sleeve = vest if (long_ and kind != "priest") or xtra == "cloak" or cloak else shirt
        if xtra == "cloak" or cloak:
            sleeve = cloak or vest
        if kind == "priest":
            sleeve = vest
        a = 0 if arms == "down" else (12 if arms == "behind" else 0)
        arm = (f'<path d="M{side * 10.5 - 2.8:.1f},-80 C{side * 12 - 3:.1f},-68 {side * 12.5 - 3:.1f},-58 {side * 12.2 - 2.2:.1f},-50 '
               f'L{side * 12.2 + 2.2:.1f},-50 C{side * 12.5 + 3:.1f},-58 {side * 12 + 3:.1f},-68 {side * 10.5 + 2.8:.1f},-80 Z" fill="{_g(D, sleeve, lx)}"/>'
               f'<ellipse cx="{side * 12.2:.1f}" cy="-48.5" rx="2.2" ry="2.8" fill="{skin}"/>')
        s += f'<g id="{fid}-{aid}" transform="translate({side * 10.5:.1f},-80) rotate({-side * a})"><g transform="translate({-side * 10.5:.1f},80)">{arm}</g></g>'
    # neck + head (+ beard)
    s += f'<rect x="-2.2" y="-86" width="4.4" height="6" fill="{shade(skin, -0.1)}"/>'
    hd = head_svg(D, hk, hc, KINDS[kind][4] if hk == "hair" else "#3a2a1e", lx, face=face, back=back, skin=skin)
    if beard and not back:
        bc = "#8a8580" if kind == "priest" else ("#3a2a1e" if beard is True else beard)
        hd += f'<path d="M-5.8,-90 C-6,-82 -3,-77 0,-76 C3,-77 6,-82 5.8,-90 C3,-86 -3,-86 -5.8,-90 Z" fill="{bc}"/>'
    if face and not back:
        hd = hd.replace('<ellipse cx="-2.2" cy="-92.5"', f'<g id="{fid}-goz" transform="translate(0,-92.5)"><g transform="translate(0,92.5)"><ellipse cx="-2.2" cy="-92.5"', 1)
        hd = hd.replace('<ellipse cx="2.2" cy="-92.5" rx="0.9" ry="0.7" fill="#2a1d16"/>', '<ellipse cx="2.2" cy="-92.5" rx="0.9" ry="0.7" fill="#2a1d16"/></g></g>', 1)
    s += f'<g id="{fid}-bas" transform="translate(0,-84)"><g transform="translate(0,84)">{hd}</g></g>'
    # rim light on the shadow side
    rx = 10.8 * (1 if lx < 0 else -1)
    s += f'<path d="M{rx:.1f},-80 C{rx * 1.08:.1f},-64 {rx * 1.06:.1f},-50 {rx:.1f},-44" stroke="#fff4dc" stroke-width="0.9" fill="none" opacity="0.35"/>'
    return s + extra + "</g>"


def walker(D, fid, x, y, h, kind="redboy", dirx=1, lx=-1, op=1.0, colors=None):
    """Side-view walker for long shots; legs {fid}-kb/-kf and arms {fid}-ab/-af swing around hip/shoulder."""
    shirt, vest, trou, hk, hc, xtra = KINDS[kind]
    if colors:
        shirt, vest, trou = colors.get("shirt", shirt), colors.get("vest", vest), colors.get("trou", trou)
        hc = colors.get("head", hc)
    sc = h / 100
    s = f'<g id="{fid}" transform="translate({x:.1f},{y:.1f}) scale({sc * dirx:.4f},{sc:.4f})" opacity="{op}">'
    s += f'<ellipse cx="{-lx * dirx * 10:.1f}" cy="0" rx="18" ry="3" fill="#1a1410" opacity="0.4"/>'
    leg = lambda c: f'<path d="M-3.5,0 L-3,-46 L3.5,-46 L3.5,0 Z" fill="{c}"/><path d="M-4,0.5 L-4,-3 L7,-2.5 L7.5,0.5 Z" fill="#2e241c"/>'
    s += f'<g id="{fid}-kb" transform="translate(0,-46)"><g transform="translate(0,46)">{leg(shade(trou, -0.12))}</g></g>'
    s += f'<g id="{fid}-ab" transform="translate(0,-79)"><g transform="translate(0,79)"><path d="M-3,-80 L-2.5,-50 L2.5,-50 L3,-80 Z" fill="{shade(vest if xtra else shirt, -0.15)}"/></g></g>'
    s += f'<g id="{fid}-kf" transform="translate(0,-46)"><g transform="translate(0,46)">{leg(trou)}</g></g>'
    body = vest if xtra in ("cloak", "robe", "dress") else shirt
    hem = -14 if xtra == "cloak" else (-6 if xtra else -42)
    s += f'<path d="M-6,-82 C-8,-64 -9,-40 -10,{hem} L9,{hem} C8,-40 7,-64 6,-82 Z" fill="{_g(D, body, lx * dirx)}"/>'
    s += f'<g id="{fid}-af" transform="translate(0,-79)"><g transform="translate(0,79)"><path d="M-3,-80 L-2.5,-50 L2.5,-50 L3,-80 Z" fill="{_g(D, vest if xtra else shirt, lx * dirx)}"/><circle cx="0" cy="-49" r="2.3" fill="{SKIN}"/></g></g>'
    s += f'<g id="{fid}-bas" transform="translate(0,-84)"><g transform="translate(0,84)">'
    s += f'<rect x="-2" y="-86" width="4" height="6" fill="{shade(SKIN, -0.1)}"/><ellipse cx="1" cy="-92" rx="5.6" ry="7.2" fill="{SKIN}"/>'
    if hk == "kulah":
        s += f'<path d="M-5.5,-95 L-1,-117 C0,-118 1.5,-118 2,-116 L6.5,-95 Z" fill="{hc}"/>'
    elif hk == "bork":
        s += f'<path d="M-5.5,-96 L-4.5,-114 C-3,-118 3,-118 4.5,-114 L5.5,-96 Z" fill="{hc}"/><path d="M-3,-112 C-10,-108 -11,-96 -9,-82 L-6,-82 C-7,-96 -6,-104 -2,-110 Z" fill="{shade(hc, -0.08)}"/>'
    elif hk in ("sarik", "kavuk"):
        s += f'<ellipse cx="0" cy="-100" rx="7.5" ry="5" fill="{hc}"/>'
    elif hk == "scarf":
        s += f'<path d="M-7,-84 C-8,-96 -4,-101 0,-101 C5,-101 8,-95 6.5,-86 Z" fill="{hc}"/>'
    elif hk == "cap":
        s += f'<path d="M-6,-94 C-6,-101 -2,-103 1,-103 C5,-103 7,-99 6.5,-94 Z" fill="{hc}"/>'
    else:
        s += f'<path d="M-5.6,-92 C-6,-100 -1,-101 1,-101 C5,-100.5 6.8,-97 6,-94 C3,-96 -2,-95 -5.6,-92 Z" fill="#3a2a1e"/>'
    s += "</g></g>"
    return s + "</g>"


def sheep(D, x, y, s=1.0, f=1, wool="#e8e2d2", lx=-1, sid=None):
    g = D.rad([(0, shade(wool, 0.05)), (0.7, wool), (1, shade(wool, -0.2))], cx=0.4 if lx < 0 else 0.6, cy=0.35)
    i = f' id="{sid}"' if sid else ""
    return (f'<g{i} transform="translate({x:.1f},{y:.1f}) scale({s * f:.3f},{s:.3f})">'
            f'<ellipse cx="0" cy="0" rx="20" ry="3" fill="#1a1410" opacity="0.35"/>'
            f'<rect x="-11" y="-12" width="3" height="12" fill="#3a3028"/><rect x="8" y="-12" width="3" height="12" fill="#3a3028"/>'
            f'<ellipse cx="0" cy="-17" rx="17" ry="10" fill="{g}"/>'
            f'<ellipse cx="17" cy="-21" rx="5" ry="6.5" fill="#3a302a"/><ellipse cx="14" cy="-25" rx="3" ry="1.5" fill="#3a302a"/></g>')


def fire(D, fid, x, y, s=1.0):
    """Campfire: logs + three flame tongues (ids fid-a/b/c scale-flicker) + glow (fid-isik)."""
    o = glow(D, x, y - 20 * s, 260 * s, "#ff9a3c", 0.38).replace("<ellipse", f'<ellipse id="{fid}-isik"', 1)
    o += f'<g transform="translate({x},{y}) scale({s})">'
    o += '<rect x="-30" y="-6" width="60" height="9" rx="4" fill="#3a2418" transform="rotate(12)"/>'
    o += '<rect x="-30" y="-6" width="60" height="9" rx="4" fill="#2e1c12" transform="rotate(-14)"/>'
    for k, (dx, hh, c) in enumerate(((-9, 46, "#ff7a22"), (8, 38, "#ffa63a"), (0, 58, "#ffd27a"))):
        gid = f"{fid}-{'abc'[k]}"
        o += (f'<g id="{gid}" transform="translate({dx},0)"><path d="M-10,0 C-12,-{hh * 0.4:.0f} -2,-{hh * 0.6:.0f} 0,-{hh} '
              f'C3,-{hh * 0.55:.0f} 12,-{hh * 0.35:.0f} 10,0 Z" fill="{c}" opacity="0.92"/></g>')
    return o + "</g>"


def lantern(D, x, y, s=1.0, lid=None):
    i = f' id="{lid}"' if lid else ""
    return (glow(D, x, y, 70 * s, "#ffb35c", 0.45) +
            f'<g{i} transform="translate({x},{y}) scale({s})"><line x1="0" y1="-26" x2="0" y2="-12" stroke="#2a2018" stroke-width="1.5"/>'
            f'<path d="M-7,-12 L7,-12 L9,8 L-9,8 Z" fill="#ffcf7a"/><path d="M-9,8 L9,8 L6,12 L-6,12 Z" fill="#2a2018"/>'
            f'<path d="M-7,-12 L0,-18 L7,-12 Z" fill="#2a2018"/></g>')


def vignette(D, op=0.55, color="#000"):
    g = D.rad([(0, color, 0), (0.62, color, 0), (1, color, 1)], cx=0.5, cy=0.5, r=0.75)
    return f'<rect width="{W}" height="{H}" fill="{g}" opacity="{op}"/>'
