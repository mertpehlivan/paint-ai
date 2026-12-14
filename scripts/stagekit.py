"""stagekit — staging / shot library for painted 2D films (film.py specs).

What it gives you, so a 2D film does not look amateur (docs/yonetmenlik.md §6.5-6.7):
  * Scene: background (optionally a blurred crop = shallow depth of field) + actors depth-sorted by their feet (y),
    z= override for actors that spend the film elsewhere; .fig/.walker/.prop/.add/.stage()
  * cu(): close-up portrait scenes (figkit.portrait) on a blurred crop of a location, with vignette
  * cut(t, svg, v0, v1): shots that last until the next cut; camera views from V(cx, cy, w) or auto-framing
    F(*ids, size="WS|MWS|MS|MCU", k, lead, dx, dy) computed from where the actors really are in that shot
  * Shot verbs: key, loop, route, hide, only, show, at, walk/arrive (legs+arms+bob), turn, look, brow, arm, nod, tear
  * life pass (automatic): breathing, blinking, head sway, gaze drift, idle arms, root sway, hand-held camera
  * declutter (automatic): extras whose head the framing would slice are hidden for that shot (listed at build)
  * wcut(lid, frac | word=): cut points on word boundaries of the voice lines (voice.py alignment JSON)
  * speaks(lid, *ids): viseme lip-sync for figures / portraits that carry {id}-agiz-{A,E,O,...,rest} groups
  * build(title): writes svg/<scene>.svg + spec.json (audio/subtitles from ses/film-audio.json) and prints stats;
    then run blocking.py spec.json and film.py spec.json film.mp4

Minimal use (project root has ses/manifest.json + ses/film-audio.json from voice.py, bg/<name>.jpg backgrounds):

    import sys; sys.path.insert(0, SKILL_DIR + "/scripts")
    from stagekit import *
    setup(".")                                     # reads ses/manifest.json
    S = Scene("ev", "ev"); S.fig("baba", 1180, 1000, 560, "man", beard=True); S.stage()
    cu("cu_baba", "ev", (760, 600, 900), "pB", "man", x=760, beard=True, expr="stern", light="fire")
    sh = cut(0, "ev", F("baba", size="WS"), F("baba", size="MWS"))
    sh = cut(T("l01") - 0.3, "cu_baba", V(960, 560, 1920), V(1000, 545, 1780)); speaks("l01", "pB")
    build("Film")
"""
import json
import math
import random
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from paintkit import *  # noqa
import figkit as figs  # noqa

ROOT = Path(".").resolve()
SES = ROOT / "ses"
LINES = {}           # line id -> {"t", "end", "json"}
DURATION = 0.0
FPS = 24


def snap(t):
    """Round a time to the frame grid."""
    return round(round(t * FPS) / FPS, 4)


def setup(root=".", ses="ses", manifest=None, duration=None, fps=24, lines=None):
    """Point stagekit at a project: voice.py's ses/manifest.json gives every line's start and length.
    lines= {id: {"t":, "end":, "json": path}} overrides (e.g. a re-timed cut)."""
    global ROOT, SES, DURATION, FPS
    LINES.clear()
    SC.clear()
    ACT.clear()
    _ALN.clear()
    SHOTS.clear()
    SPEAK.clear()
    DROPPED.clear()
    PENDING.clear()
    AUTOHIDE.clear()
    ROOT, FPS = Path(root).resolve(), fps
    SES = ROOT / ses
    DURATION = 0.0
    (ROOT / "svg").mkdir(exist_ok=True)
    mf = Path(manifest) if manifest else SES / "manifest.json"
    if mf.exists():
        m = json.loads(mf.read_text(encoding="utf8"))
        for ln in m["lines"]:
            LINES[ln["id"]] = {"t": ln["t"], "end": ln["t"] + ln["duration"], "json": str(SES / (Path(ln["file"]).stem + ".json"))}
        DURATION = m.get("total", 0.0)
    if lines:
        LINES.update(lines)
    if duration:
        DURATION = duration
    return LINES


def T(lid, d=0.0):
    """Start of voice line lid (+d s)."""
    return LINES[lid]["t"] + d


def E(lid, d=0.0):
    """End of voice line lid (+d s)."""
    return LINES[lid]["end"] + d


R16 = 9 / 16
LB = 2.39
FIG_VIS = ["A", "E", "O", "MBP", "FV", "rest"]
POR_VIS = ["A", "E", "O", "U", "I", "MBP", "FV", "L", "WQ", "etc", "rest"]


def V(cx, cy, w):
    """Camera view [x, y, w, h] centred on (cx, cy). The visible letterbox band is w/2.39 tall, centred on cy."""
    h = w * R16
    return [round(cx - w / 2, 1), round(cy - h / 2, 1), round(w, 1), round(h, 1)]


def frame(top, bottom, cx, pad=0.06):
    """View whose visible (letterboxed) band spans top..bottom (+pad of the span above, half below)."""
    span = bottom - top
    t, b = top - span * pad, bottom + span * pad * 0.5
    w = (b - t) * LB
    return V(cx, (t + b) / 2, w)


# ============================================================== scenes
SC = {}
ACT = {}          # scene name -> {fid: dict(x, y, h, kind)}


class Scene:
    def __init__(self, name, bg, w=W, h=H, crop=None, blur=0.0, tint=None):
        self.name, self.bg, self.D = name, bg, Defs(name[:3] + "_")
        self.w, self.h, self.crop, self.blur, self.tint = w, h, crop, blur, tint
        self.back, self.front, self.actors, self.after_stage = [], [], [], False
        ACT[name] = {}
        SC[name] = self

    def add(self, s):
        (self.front if self.after_stage else self.back).append(s)
        return self

    def stage(self):
        """Everything added after this is drawn in front of the actors (foreground, grades, fog)."""
        self.after_stage = True
        return self

    def _reg(self, fid, x, y, h, kind, s, z=None):
        ACT[self.name][fid] = dict(x=x, y=y, h=h, kind=kind)
        self.actors.append((y if z is None else z, len(self.actors), s))

    def fig(self, fid, x, y, h, kind="man", z=None, **kw):
        """z: depth-sort key if the actor spends the film somewhere else than its home spot (default: feet y)."""
        s = figs.figure(self.D, fid, x, y, h, kind, **kw)
        if 'data-actor' not in s[:400]:
            box = ' data-box="-16 -88 16 0"' if kw.get("sit") and "data-box" not in s[:400] else ""
            s = s.replace(f'<g id="{fid}"', f'<g id="{fid}" data-actor="1"{box}', 1)
        self._reg(fid, x, y, h, kind, s, z)
        ACT[self.name][fid]["expr"] = kw.get("expr", "neutral")
        if kw.get("sit"):
            ACT[self.name][fid]["sit"] = True
        return self

    def walker(self, fid, x, y, h, kind="redboy", **kw):
        s = figs.walker(self.D, fid, x, y, h, kind, **kw)
        s = s.replace(f'<g id="{fid}"', f'<g id="{fid}" data-actor="1" data-box="-12 -112 12 0"', 1)
        self._reg(fid, x, y, h, kind, s)
        return self

    def prop(self, s, y):
        """Any object standing on the ground at feet-line y (depth-sorted with the actors)."""
        self.actors.append((y, len(self.actors), s))
        return self

    def write(self):
        self.hidden = set()

        def unhide(m):
            self.hidden.add(m.group(2))
            return m.group(1) + 'opacity="1"'
        stage = "".join(s for _, _, s in sorted(self.actors, key=lambda a: (a[0], a[1])))
        body = "".join(self.back) + stage + "".join(self.front)
        body = re.sub(r'(<\w+ id="([^"]+)"[^>]*?)opacity="0(?:\.0)?"', unhide, body)
        img = ""
        if self.bg:
            if self.crop:
                cx, cy, cw = self.crop
                ch = cw * R16
                sc = self.w / cw
                flt = f' filter="{self.D.blur(self.blur)}"' if self.blur else ""
                img = (f'<g{flt}><image href="../bg/{self.bg}.jpg" x="0" y="0" width="{W}" height="{H}" preserveAspectRatio="none" '
                       f'transform="scale({sc:.4f}) translate({-(cx - cw / 2):.1f},{-(cy - ch / 2):.1f})"/></g>')
            else:
                img = f'<image href="../bg/{self.bg}.jpg" x="0" y="0" width="{self.w}" height="{self.h}" preserveAspectRatio="none"/>'
            if self.tint:
                img += f'<rect width="{self.w}" height="{self.h}" fill="{self.tint[0]}" opacity="{self.tint[1]}" style="mix-blend-mode:{self.tint[2] if len(self.tint) > 2 else "multiply"}"/>'
        svg = doc(self.D, img + body, self.w, self.h)
        self.ids = set(re.findall(r'\bid="([^"]+)"', svg))
        (ROOT / "svg" / f"{self.name}.svg").write_text(svg, encoding="utf8")


def cu(name, bg, crop, pid, kind, x=1180, y=1180, s=1.0, blur=9, tint=None, extra="", fg="", **kw):
    """Close-up scene: a painted portrait in front of a blurred crop of a background (shallow depth of field)."""
    S = Scene(name, bg, crop=crop, blur=blur, tint=tint)
    S.add(extra)
    S.add(figs.portrait(S.D, pid, x, y, s, kind, **kw))
    ACT[name][pid] = dict(x=x, y=y, h=900 * s, kind=kind, portrait=True, expr=kw.get("expr", "neutral"))
    S.add(fg)
    S.add(f'<rect width="{W}" height="{H}" fill="{D_vig(S.D)}"/>')
    return S


def D_vig(D):
    return D.rad([(0, "#000", 0), (0.62, "#000", 0), (1, "#000", 0.55)], r=0.75)


# ============================================================== words (cut on word boundaries)
_ALN = {}


def aln_path(lid):
    return LINES[lid]["json"]


def words(lid):
    """[(word, start, end)] in film time for voice line lid."""
    if lid not in _ALN:
        d = json.loads(Path(aln_path(lid)).read_text(encoding="utf8"))
        _ALN[lid] = [(w["word"], T(lid, w["start"]), T(lid, w["end"])) for w in d.get("words", [])]
    return _ALN[lid]


def wcut(lid, frac=None, word=None, after=True):
    """Time right after (or before) a word of line lid: by word index/text, or the word boundary nearest frac."""
    ws = words(lid)
    if word is not None:
        if isinstance(word, int):
            w = ws[word]
        else:
            w = next(x for x in ws if x[0].lower().strip(".,!?;:") .startswith(word.lower()))
        return snap(w[2] + 0.05 if after else w[1] - 0.05)
    tgt = T(lid) + (E(lid) - T(lid)) * frac
    best = min(ws, key=lambda x: abs(x[2] - tgt))
    return snap(best[2] + 0.05)


# ============================================================== shots
SHOTS = []


class Shot:
    def __init__(self, t0, t1, svg, cam, tr=None, xf=0.0):
        self.t0, self.t1, self.svg, self.tr, self.xf = snap(t0), snap(t1), svg, tr, xf
        self.camera = cam
        self.tracks, self.loops, self.routes, self.switches = {}, [], {}, {}
        self._exprs = []
        self.still = set()

    def switch(self, gid, t, show):
        """Show child id `show` inside switch container `gid` starting at film time t."""
        self.switches.setdefault(gid, []).append({"t": max(0.0, self.L(t)), "show": show})
        return self

    # ---- basics
    def L(self, t):
        return round(t - self.t0, 3)

    def key(self, lid, t, **p):
        self.tracks.setdefault(lid, []).append(dict(t=self.L(t), **p))
        return self

    def loop(self, **lp):
        for k in ("t0", "t1"):
            if k in lp:
                lp[k] = self.L(lp[k])
        self.loops.append(lp)
        return self

    def route(self, lid, path):
        self.routes[lid] = path
        return self

    def hide(self, *ids):
        for i in ids:
            self.key(i, self.t0, opacity=0)
        return self

    def only(self, *ids):
        """Hide every actor of this scene except ids."""
        keep = set(ids)
        for fid in ACT[self.svg]:
            if fid not in keep:
                self.key(fid, self.t0, opacity=0)
        return self

    def show(self, lid, t, d=0.6, a=1.0, b=0.0):
        self.key(lid, t, opacity=b)
        self.key(lid, t + d, opacity=a, ease="easeInOutSine")
        return self

    def at(self, fid, x=0, y=0):
        """Place an actor at an offset for the whole shot."""
        return self.key(fid, self.t0, x=x, y=y)

    # ---- acting verbs (all in figure units / degrees)
    def walk(self, fid, t0, t1, dx, dy=0.0, period=0.95, amp=20, arms=14, x0=0.0, y0=0.0, ease="linear", scale=None,
             arms_f=None):
        """arms_f: swing of the front (+x) arm alone, e.g. small for a figure gripping a staff (figure(staff=...))."""
        self.key(fid, t0, x=x0, y=y0)
        self.key(fid, t1, x=x0 + dx, y=y0 + dy, ease=ease)
        if scale:
            self.key(fid, t0, scale=scale[0]).key(fid, t1, scale=scale[1], ease=ease)
        ph = random.Random(fid).random()
        for part, a, p in (("kf", amp, 0), ("kb", amp, 0.5), ("af", arms if arms_f is None else arms_f, 0.5), ("ab", arms, 0)):
            if a:
                self.loop(layer=f"{fid}-{part}", type="oscillate", prop="rotate", amp=a, period=period,
                          phase=(ph + p) % 1, t0=t0, t1=t1, ramp=0.2)
        self.loop(layer=fid, type="oscillate", prop="y", amp=1.2, period=period / 2, abs=True, t0=t0, t1=t1, ramp=0.2)
        self.still.add(fid)
        return self

    def arrive(self, fid, t0, t1, x0, y0=0.0, **kw):
        return self.walk(fid, t0, t1, -x0, -y0, x0=x0, y0=y0, **kw)

    def turn(self, fid, t, deg, d=0.5, hold=None):
        """Head tilt/turn (rotate the head group)."""
        self.key(f"{fid}-bas", t, rotate=0 if not self.tracks.get(f"{fid}-bas") else self.tracks[f"{fid}-bas"][-1].get("rotate", 0))
        self.key(f"{fid}-bas", t + d, rotate=deg, ease="easeInOutSine")
        if hold:
            self.key(f"{fid}-bas", t + d + hold, rotate=deg).key(f"{fid}-bas", t + d * 2 + hold, rotate=0, ease="easeInOutSine")
        return self

    def look(self, fid, t, dx, dy=0.0, d=0.25, hold=None):
        """Eyes: dx/dy in -1..1 (±1 = full glance). Values beyond ±1 are read as old-style px (÷6)."""
        if abs(dx) > 1:
            dx = max(-1.0, min(1.0, dx / 6.0))
        if abs(dy) > 1:
            dy = max(-1.0, min(1.0, dy / 6.0))
        last = self.tracks.get(f"{fid}-bak", [{}])[-1]
        px, py = last.get("x", 0), last.get("y", 0)
        self.key(f"{fid}-bak", t, x=px, y=py).key(f"{fid}-bak", t + d, x=dx, y=dy, ease="easeOutCubic")
        if hold:
            self.key(f"{fid}-bak", t + d + hold, x=dx, y=dy).key(f"{fid}-bak", t + 2 * d + hold, x=px, y=py, ease="easeInOutSine")
        return self

    def brow(self, fid, t, dy=0.0, tilt=0.0, d=0.4, hold=None):
        """Brows: dy in figure units (-0.5 = small raise; portraits scaled x4).
        tilt in degrees: +10 = inward angry/stern slant, -10 = inward sad/worried lift."""
        if ACT.get(self.svg, {}).get(fid, {}).get("portrait"):
            dy *= 4
        if dy != 0.0 or f"{fid}-kas" in self.tracks:
            prev = self.tracks.get(f"{fid}-kas", [{}])[-1].get("y", 0)
            self.key(f"{fid}-kas", t, y=prev).key(f"{fid}-kas", t + d, y=dy, ease="easeInOutSine")
            if hold:
                self.key(f"{fid}-kas", t + d + hold, y=dy).key(f"{fid}-kas", t + 2 * d + hold, y=prev, ease="easeInOutSine")
        if tilt != 0.0 or f"{fid}-kas-l" in self.tracks or f"{fid}-kas-r" in self.tracks:
            for sfx, sgn in (("l", 1), ("r", -1)):
                lid = f"{fid}-kas-{sfx}"
                p_ = self.tracks.get(lid, [{}])[-1].get("rotate", 0)
                self.key(lid, t, rotate=p_).key(lid, t + d, rotate=round(tilt * sgn, 2), ease="easeInOutSine")
                if hold:
                    self.key(lid, t + d + hold, rotate=round(tilt * sgn, 2)).key(lid, t + 2 * d + hold, rotate=p_, ease="easeInOutSine")
        return self

    def expr(self, fid, t, name, brow_beat=True, blink=True):
        """Change facial expression dynamically at film time t (neutral|sad|worried|stern|angry|determined|fear|surprised|smile|happy).
        Switches multi-expression layers when the figure/portrait was built with exprs=...; otherwise falls back to brow height + tilt."""
        self._exprs.append((fid, t, name, brow_beat, blink))
        return self

    def arm(self, fid, side, t, deg, d=0.6, hold=None):
        lid = f"{fid}-{'af' if side == 'f' else 'ab'}"
        prev = self.tracks.get(lid, [{}])[-1].get("rotate", 0)
        self.key(lid, t, rotate=prev).key(lid, t + d, rotate=deg, ease="easeInOutSine")
        if hold:
            self.key(lid, t + d + hold, rotate=deg).key(lid, t + 2 * d + hold, rotate=prev, ease="easeInOutSine")
        return self

    def nod(self, fid, t, deg=6, n=1):
        for i in range(n):
            self.key(f"{fid}-bas", t + i * 0.5, rotate=0).key(f"{fid}-bas", t + i * 0.5 + 0.22, rotate=deg, ease="easeOutSine") \
                .key(f"{fid}-bas", t + i * 0.5 + 0.5, rotate=0, ease="easeInOutSine")
        return self

    def tear(self, pid, t, d=1.5):
        return self.key(f"{pid}-yas", t, opacity=0).key(f"{pid}-yas", t + d, opacity=0.9, ease="easeInSine")

    def fire_light(self, *ids, amp=0.06):
        for i, f in enumerate(ids):
            self.loop(layer=f, type="oscillate", prop="opacity", amp=amp, period=0.23 + i * 0.07)
        return self

    def _apply_exprs(self, ids):
        # Fallback brow (dy, tilt_deg) when character wasn't built with multi-expression layers
        fb = {"neutral": (0.0, 0.0), "sad": (-0.25, -12.0), "worried": (-0.45, -14.0), "stern": (0.35, 10.0),
              "angry": (0.55, 16.0), "determined": (0.25, 8.0), "fear": (-0.75, -10.0),
              "surprised": (-0.95, 0.0), "smile": (-0.2, -3.0), "happy": (-0.35, -4.0)}
        for fid, t, name, brow_beat, blink in self._exprs:
            init_ex = ACT.get(self.svg, {}).get(fid, {}).get("expr", "neutral")
            lt = max(0.0, self.L(t))
            switched = False
            pairs = ((f"{fid}-kas-l-sw", f"{fid}-kas-l"), (f"{fid}-kas-r-sw", f"{fid}-kas-r"),
                     (f"{fid}-kapak", f"{fid}-kapak"), (f"{fid}-kapak-ust", f"{fid}-kapak-ust"),
                     (f"{fid}-mimik", f"{fid}-mimik"), (f"{fid}-agiz-rest", f"{fid}-agiz-rest"))
            for gid, pref in pairs:
                target = f"{pref}-{name}"
                if gid in ids and target in ids:
                    keys = self.switches.setdefault(gid, [])
                    if not keys and lt > 0.0 and f"{pref}-{init_ex}" in ids:
                        keys.append({"t": 0.0, "show": f"{pref}-{init_ex}"})
                    keys.append({"t": lt, "show": target})
                    switched = True
            if not switched:
                dy, tilt = fb.get(name, (0.0, 0.0))
                self.brow(fid, t, dy=dy, tilt=tilt, d=0.35)
            elif brow_beat and f"{fid}-kas" in ids:
                por = bool(ACT.get(self.svg, {}).get(fid, {}).get("portrait"))
                amp = -4.0 if por else -0.35
                self.loops.append(dict(layer=f"{fid}-kas", type="oscillate", prop="y", amp=amp,
                                       t0=lt, t1=round(lt + 0.28, 3), period=0.56, phase=0, ramp=0.05))
            if blink and lt > 0.08 and f"{fid}-goz" in ids:
                self.loops.append(dict(layer=f"{fid}-goz", type="blink", times=[round(max(0.0, lt - 0.05), 3)], duration=0.15))

    def json(self, nxt_xf, ids):
        d = {"name": self.svg + f"@{self.t0:.2f}", "svg": f"svg/{self.svg}.svg",
             "duration": round(self.t1 - self.t0 + nxt_xf, 4), "camera": self.camera}
        if self.tr:
            d["transition"] = self.tr if isinstance(self.tr, dict) else {"type": self.tr, "duration": self.xf}
        for hid in SC[self.svg].hidden:
            if not any("opacity" in k for k in self.tracks.get(hid, [])):
                self.tracks.setdefault(hid, []).insert(0, {"t": 0, "opacity": 0})
        self._apply_exprs(ids)
        self.life(ids)
        tr = {}
        for k, v in self.tracks.items():
            if k not in ids:
                DROPPED.add((self.svg, k))
                continue
            v = sorted(v, key=lambda q: q["t"])
            tr[k] = {"path": self.routes[k], "keys": v} if k in self.routes else v
        if tr:
            d["tracks"] = tr
        sw = {}
        for gid, keys in self.switches.items():
            if gid not in ids:
                DROPPED.add((self.svg, gid))
                continue
            sw[gid] = sorted(keys, key=lambda q: q["t"])
        if sw:
            d["switches"] = sw
        lp = []
        for l in self.loops:
            if l["layer"] != "@camera" and l["layer"] not in ids and l.get("type") != "particles":
                DROPPED.add((self.svg, l["layer"]))
                continue
            lp.append(l)
        if lp:
            d["loops"] = lp
        return d

    # ---- the life pass: nobody is a statue
    def life(self, ids):
        hidden_now = {k for k, v in self.tracks.items() if v and sorted(v, key=lambda q: q["t"])[0].get("opacity") == 0
                      and not any(q.get("opacity", 0) > 0 for q in v)}
        dur = self.t1 - self.t0
        for i, (fid, a) in enumerate(ACT[self.svg].items()):
            if fid in hidden_now:
                continue
            r = random.Random(f"{fid}{self.t0}")
            if a.get("portrait"):
                self.loops += [
                    dict(layer=f"{fid}-gogus", type="oscillate", prop="scaleY", amp=0.009, period=r.uniform(3.4, 4.4)),
                    dict(layer=f"{fid}-bas", type="oscillate", prop="rotate", amp=r.uniform(0.6, 1.1), period=r.uniform(5, 7), phase=r.random()),
                    dict(layer=f"{fid}-bas", type="oscillate", prop="x", amp=r.uniform(2, 4), period=r.uniform(6, 9), phase=r.random()),
                    dict(layer=f"{fid}-goz", type="blink", every=r.uniform(2.6, 3.8), offset=r.uniform(0.4, 1.6), jitter=0.9),
                ]
                if f"{fid}-bak" not in self.tracks:
                    self.loops.append(dict(layer=f"{fid}-bak", type="oscillate", prop="x", amp=r.uniform(0.12, 0.25), period=r.uniform(3.5, 6), phase=r.random()))
                continue
            if a["h"] < 45:
                continue
            self.loops.append(dict(layer=fid, type="oscillate", prop="scaleY", amp=0.005, period=r.uniform(3.2, 4.6), phase=r.random()))
            if f"{fid}-bas" not in self.tracks:
                self.loops.append(dict(layer=f"{fid}-bas", type="oscillate", prop="rotate", amp=r.uniform(1.5, 3.5),
                                       period=r.uniform(3.5, 6.5), phase=r.random()))
            self.loops.append(dict(layer=f"{fid}-goz", type="blink", every=r.uniform(2.8, 4.4), offset=r.uniform(0.2, 2), jitter=0.9))
            if f"{fid}-bak" not in self.tracks:
                self.loops.append(dict(layer=f"{fid}-bak", type="oscillate", prop="x", amp=0.25, period=r.uniform(4, 8), phase=r.random()))
            if fid not in self.still:
                for side in ("af", "ab"):
                    if f"{fid}-{side}" not in self.tracks:
                        self.loops.append(dict(layer=f"{fid}-{side}", type="oscillate", prop="rotate", amp=r.uniform(1.2, 2.6),
                                               period=r.uniform(3.8, 6), phase=r.random()))
                if fid not in self.tracks or not any("x" in q for q in self.tracks[fid]):
                    self.loops.append(dict(layer=fid, type="oscillate", prop="rotate", amp=r.uniform(0.3, 0.7),
                                           period=r.uniform(5, 8), phase=r.random()))
        w = self.camera[0]["view"][2]
        self.loops += [dict(layer="@camera", type="oscillate", prop="x", amp=w * 0.0016, period=6.7, phase=(self.t0 * 0.37) % 1),
                       dict(layer="@camera", type="oscillate", prop="y", amp=w * 0.0011, period=5.3, phase=(self.t0 * 0.61) % 1)]


DROPPED = set()


PENDING = []


class F:
    """Auto-framing: a camera view computed from where the actors really are in the shot (at its start or end).

    size: 'WS' full figures + floor, 'MWS' knees up, 'MS' waist up, 'MCU' chest up (of the tallest framed actor).
    Headroom is always kept, the band never leaves the painted background, k<1 tightens, dx/dy nudge (px).
    """
    TOP = 1.12                     # head-top in figure heights (incl. headwear)
    CUTS = {"WS": None, "MWS": 0.72, "MS": 0.5, "MCU": 0.3}

    def __init__(self, *ids, size="WS", k=1.0, dx=0.0, dy=0.0, lead=0.0, minw=500):
        self.ids, self.size, self.k, self.dx, self.dy, self.lead, self.minw = ids, size, k, dx, dy, lead, minw

    def resolve(self, sh, t):
        boxes = []
        for fid in self.ids:
            a = ACT[sh.svg][fid]
            ox, oy, sc = (_samp(sh.tracks.get(fid, []), sh.L(t), p, d) for p, d in (("x", 0.0), ("y", 0.0), ("scale", 1.0)))
            h = a["h"] * sc * (0.78 if a.get("sit") else 1.0)
            x, y = a["x"] + ox, a["y"] + oy
            boxes.append((x - 0.22 * h, y - self.TOP * h, x + 0.22 * h, y, h))
        x0 = min(b[0] for b in boxes); x1 = max(b[2] for b in boxes)
        top = min(b[1] for b in boxes); feet = max(b[3] for b in boxes)
        hmax = max(b[4] for b in boxes)
        cut = self.CUTS[self.size]
        bot = feet + 0.05 * hmax if cut is None else top + self.TOP * hmax * cut / 1.0 + 0.04 * hmax
        span = bot - top
        top -= span * 0.10
        band = (bot - top) / self.k
        w = max(band * LB, (x1 - x0) * 1.18 / self.k, self.minw)
        band = w / LB
        cx = (x0 + x1) / 2 + self.dx + self.lead * w
        cy = (top + bot) / 2 + self.dy + (band - (bot - top)) * 0.0
        if cut is not None:            # keep the heads where they were: grow the band downward only
            cy = top + band / 2 - span * 0.02
        w = min(w, W)
        band = w / LB
        cx = min(max(cx, w / 2), W - w / 2)
        cy = min(max(cy, band / 2), H - band / 2)
        return V(round(cx, 1), round(cy, 1), round(w, 1))


def _samp(keys, t, p, d):
    ks = sorted((k for k in keys if p in k), key=lambda k: k["t"])
    if not ks:
        return d
    if t <= ks[0]["t"]:
        return ks[0][p] if not isinstance(ks[0][p], list) else ks[0][p][1]
    for a, b in zip(ks, ks[1:]):
        if a["t"] <= t <= b["t"]:
            va = a[p][1] if isinstance(a[p], list) else a[p]
            vb = b[p][1] if isinstance(b[p], list) else b[p]
            u = (t - a["t"]) / max(1e-6, b["t"] - a["t"])
            return va + (vb - va) * u
    v = ks[-1][p]
    return v[1] if isinstance(v, list) else v


def cut(t, svg, v0, v1=None, ease="easeInOutSine", xf=0.0, xtype="crossfade"):
    """Start a shot at t; it lasts until the next cut (end set by finish())."""
    sh = Shot(t, t + 1, svg, [{"t": 0, "view": v0}], tr=xtype if xf else None, xf=xf)
    sh._v1, sh._ease = v1, ease
    PENDING.append(sh)
    return sh


def finish():
    PENDING.sort(key=lambda s: s.t0)
    for a, b in zip(PENDING, PENDING[1:] + [None]):
        a.t1 = b.t0 if b else snap(DURATION or a.t0 + 4.0)
        a._F0, a._F1 = a.camera[0]["view"], a._v1
        if isinstance(a.camera[0]["view"], F):
            a.camera[0]["view"] = a.camera[0]["view"].resolve(a, a.t0 + 0.01)
        if isinstance(a._v1, F):
            a._v1 = a._v1.resolve(a, a.t1 - 0.01)
        if a._v1:
            a.camera.append({"t": round(a.t1 - a.t0, 3), "view": a._v1, "ease": a._ease})
        for k in a.camera:
            k["view"] = clamp_view(k["view"])
        declutter(a)
        SHOTS.append(a)


AUTOHIDE = []


def clamp_view(v, margin=0.985):
    """Keep the camera on the painting: width <= canvas (minus room for the hand-held drift), the letterboxed band
    inside the canvas vertically, the view inside it horizontally."""
    x, y, w, h = v
    cx, cy = x + w / 2, y + h / 2
    w = min(w, W * margin)
    h = w * R16
    band = w / LB
    cx = min(max(cx, w / 2 + W * (1 - margin) / 2), W - w / 2 - W * (1 - margin) / 2)
    cy = min(max(cy, band / 2 + 2), H - band / 2 - 2)
    return V(round(cx, 1), round(cy, 1), round(w, 1))


def declutter(sh):
    """Extras whose head the framing would slice (or leave out while the body is in) are taken out of this shot.
    Actors the shot animates or frames explicitly are kept (fix those by hand: blocking.py reports them)."""
    keep = set()
    for c in (sh.camera[0]["view"], getattr(sh, "_F0", None), getattr(sh, "_F1", None)):
        if isinstance(c, F):
            keep |= set(c.ids)
    keep |= set(getattr(sh, "_keep", ()))
    views = [(0.0, sh.camera[0]["view"])] + [(k["t"], k["view"]) for k in sh.camera[1:]]
    for fid, a in ACT[sh.svg].items():
        if a.get("portrait") or fid in keep:
            continue
        tr = sh.tracks.get(fid, [])
        moving = any(len({str(k[p]) for k in tr if p in k}) > 1 for p in ("x", "y", "scale", "rotate"))
        if moving or any(l.get("layer") == fid for l in sh.loops if l.get("prop") in ("x", "y")):
            continue                        # animated on purpose
        ox, oy, sc = (_samp(tr, 0.0, p, d) for p, d in (("x", 0.0), ("y", 0.0), ("scale", 1.0)))
        op = [k for k in tr if "opacity" in k]
        if op and op[0]["opacity"] == 0 and not any(k["opacity"] > 0 for k in op):
            continue
        h = a["h"] * sc * (0.78 if a.get("sit") else 1.0)
        X, Y = a["x"] + ox, a["y"] + oy
        hx0, hx1 = X - 0.12 * h, X + 0.12 * h
        ht, hb, feet = Y - F.TOP * h, Y - F.TOP * h + 0.16 * h, Y
        bad = False
        for t, v in views:
            x, y, w, vh = v
            band = w / LB
            top, bot = y + (vh - band) / 2, y + (vh + band) / 2
            if h / vh * H < 40:
                continue
            if hx1 < x or hx0 > x + w:
                continue
            body_in = feet > top and ht < bot
            if body_in and (ht < top - 0.02 * h or hb > bot):
                bad = True
        if bad:
            sh.key(fid, sh.t0, opacity=0)
            AUTOHIDE.append(f"{sh.svg}@{sh.t0:.1f}:{fid}")


def shot(t0, t1, svg, v0, v1=None, ease="easeInOutSine", xf=0.0, xtype="crossfade", hold0=0.0):
    cam = [{"t": 0, "view": v0}]
    if hold0:
        cam.append({"t": hold0, "view": v0})
    if v1:
        cam.append({"t": round(snap(t1) - snap(t0), 3), "view": v1, "ease": ease})
    sh = Shot(t0, t1, svg, cam, tr=xtype if xf else None, xf=xf)
    SHOTS.append(sh)
    return sh


def push(v, k=0.86, dx=0.0, dy=0.0):
    x, y, w, h = v
    cx, cy = x + w / 2 + dx, y + h / 2 + dy
    return V(cx, cy, w * k)


# ============================================================== common animated layers
def glitter(D, gid, x0, y0, x1, y1, n, seed, col="#fff6e0", w=(20, 70), op=0.7):
    rnd = random.Random(seed)
    s = f'<g id="{gid}" opacity="{op}" style="mix-blend-mode:screen">'
    for _ in range(n):
        x, y = rnd.uniform(x0, x1), rnd.uniform(y0, y1)
        l = rnd.uniform(*w) * (0.4 + 0.6 * (y - y0) / max(1, y1 - y0))
        s += f'<rect x="{x:.0f}" y="{y:.0f}" width="{l:.0f}" height="{1.2 + 2.0 * (y - y0) / max(1, y1 - y0):.1f}" rx="1" fill="{col}" opacity="{rnd.uniform(0.3, 1):.2f}"/>'
    return s + "</g>"


def fogbank(D, gid, y, h, col, op, x=-400, w=W + 800):
    g = D.lin([(0, col, 0), (0.5, col, 1), (1, col, 0)])
    return f'<g id="{gid}" opacity="{op}"><rect x="{x}" y="{y - h / 2}" width="{w}" height="{h}" fill="{g}" filter="{D.blur(18)}"/></g>'


def smoke(D, sid, x, y, s=1.0, col="#d8d4cc"):
    o = f'<g id="{sid}" opacity="0.55" filter="{D.blur(6 * s)}">'
    for k in range(5):
        o += f'<ellipse cx="{x + k * 6 * s:.0f}" cy="{y - k * 26 * s:.0f}" rx="{(10 + k * 6) * s:.0f}" ry="{(9 + k * 4) * s:.0f}" fill="{col}" opacity="{0.8 - k * 0.14:.2f}"/>'
    return o + "</g>"


def gull(gid, x, y, s=1.0):
    return (f'<g id="{gid}" transform="translate({x},{y}) scale({s})"><g id="{gid}-k" transform="translate(0,0)">'
            f'<path d="M-22,0 Q-11,-10 0,0 Q11,-10 22,0" stroke="#2a2a30" stroke-width="2.6" fill="none" stroke-linecap="round"/></g></g>')


def grade(gid, col, op=0.0, blend="multiply"):
    return f'<rect id="{gid}" width="{W}" height="{H}" fill="{col}" opacity="{op}" style="mix-blend-mode:{blend}"/>'


def flame(fid, x, y, s=1.0):
    return (f'<g id="{fid}" transform="translate({x},{y}) scale({s})"><ellipse cx="0" cy="-6" rx="14" ry="20" fill="#ffb35c" opacity="0.35"/>'
            f'<path d="M-3.5,0 C-5,-6 -1,-12 0,-18 C1,-12 5,-6 3.5,0 Z" fill="#ffd890"/></g>')


def horse_rider(D, hid, x, y, s=1.0, f=1, rider="memur", horse="#4a3426"):
    """Side-view horse + rider; legs {hid}-l1..l4 for a trot cycle. Painted (tapered legs, neck, tail, saddle)."""
    from figkit import limb, gx
    sh, vest, trou, hk, hc, _ = KINDS[rider]
    hg = D.lin([(0, shade(horse, 0.1)), (1, shade(horse, -0.15))])
    o = f'<g id="{hid}" transform="translate({x},{y}) scale({s * f},{s})">'
    o += f'<ellipse cx="0" cy="0" rx="62" ry="5" fill="#1a1410" opacity="0.4" filter="{D.blur(2)}"/>'
    for i, lx in enumerate((-36, -24, 26, 38)):
        leg = limb([(lx, -62), (lx + 2, -40), (lx, -24), (lx + 1, -4)], [7, 5, 3.4, 3.2])
        o += (f'<g id="{hid}-l{i + 1}" transform="translate({lx},-60)"><g transform="translate({-lx},60)">'
              f'<path d="{leg}" fill="{shade(horse, -0.12 if i % 2 else 0)}"/><rect x="{lx - 4}" y="-4" width="9" height="4" fill="#1a1410"/></g></g>')
    o += f'<path d="M-56,-74 C-56,-96 -20,-98 10,-96 C40,-96 58,-92 60,-74 C62,-58 40,-50 0,-52 C-40,-50 -58,-56 -56,-74 Z" fill="{hg}"/>'
    o += f'<path d="{limb([(44, -84), (60, -104), (74, -122), (80, -128)], [16, 12, 9, 8])}" fill="{hg}"/>'
    o += f'<path d="M72,-134 C84,-136 98,-126 100,-116 C100,-110 94,-108 88,-112 L76,-118 Z" fill="{shade(horse, -0.05)}"/>'
    o += f'<path d="M48,-96 C58,-110 68,-124 76,-134" stroke="#1a1210" stroke-width="5" fill="none"/>'
    o += f'<path d="M-56,-82 C-70,-74 -74,-50 -66,-30" stroke="#1a1210" stroke-width="7" fill="none" stroke-linecap="round"/>'
    o += f'<path d="M-18,-96 C-14,-102 14,-102 18,-96 L16,-86 L-16,-86 Z" fill="#5a2a1a"/>'
    o += f'<path d="M-9,-96 L-12,-132 C-10,-136 10,-136 12,-132 L9,-96 Z" fill="{gx(D, vest, -1)}"/>'
    o += f'<path d="{limb([(0, -100), (8, -88), (6, -74)], [5, 4.6, 3.6])}" fill="{trou}"/>'
    o += f'<ellipse cx="0" cy="-142" rx="6.5" ry="8" fill="{SKIN}"/>'
    o += f'<ellipse cx="0" cy="-151" rx="{10 if hk == "kavuk" else 8}" ry="6.5" fill="{hc}"/>'
    if hk == "bork":
        o += f'<path d="M-6,-152 L-5,-170 C-3,-173 3,-173 5,-170 L6,-152 Z" fill="{hc}"/>'
    return o + "</g>"


def trot(sh, hid, t0, t1, period=0.5):
    for i in range(4):
        sh.loop(layer=f"{hid}-l{i + 1}", type="oscillate", prop="rotate", amp=18, period=period,
                phase=[0, 0.5, 0.5, 0][i], t0=t0, t1=t1)
    sh.loop(layer=hid, type="oscillate", prop="y", amp=2, period=period / 2, abs=True, t0=t0, t1=t1)


def smooth_path(p):
    d = f"M{p[0][0]},{p[0][1]}"
    for i in range(1, len(p)):
        x0, y0 = p[i - 1]
        x1, y1 = p[i]
        d += f" C{x0 + (x1 - x0) * 0.5:.1f},{y0} {x0 + (x1 - x0) * 0.5:.1f},{y1} {x1},{y1}"
    return d


# ============================================================== lip-sync
SPEAK = {}        # line id -> list of actor ids that should move their mouth for it


def speaks(lid, *ids):
    SPEAK.setdefault(lid, []).extend(ids)


def lipsync_entries(all_ids):
    out = []
    for lid, ids in SPEAK.items():
        for a in dict.fromkeys(ids):
            is_por = f"{a}-agiz-U" in all_ids
            vis = POR_VIS if is_por else FIG_VIS
            m = {k: f"{a}-agiz-{k}" for k in vis if f"{a}-agiz-{k}" in all_ids}
            if "A" not in m or "rest" not in m:
                continue
            ent = {"alignment": Path(aln_path(lid)).relative_to(ROOT).as_posix() if Path(aln_path(lid)).is_absolute() else aln_path(lid),
                   "t": round(T(lid), 3), "visemes": m}
            if f"{a}-biyik" in all_ids:
                ent["moustache"] = f"{a}-biyik"
                ent["moustacheAmp"] = 4.5 if is_por else 0.55
            if f"{a}-sakal" in all_ids:
                ent["jaw"] = f"{a}-sakal"
                ent["jawAmp"] = 7.0 if is_por else 0.9
            out.append(ent)
    return out


def talk_pass(load):
    """Speech body language: every spoken word gets a small head beat on its speaker (portrait: nod + tilt,
    figure: head turn), stressed words get subtle brow punctuation, and phrase pauses trigger a motivated blink.
    Windowed additive loops: they ride on top of turn()/look()/expr() keys and the life pass."""
    for lid, ids in SPEAK.items():
        try:
            words = load(lid).get("words") or []
        except OSError:
            continue
        t0 = T(lid)
        for sh in SHOTS:
            for a in dict.fromkeys(ids):
                act = ACT.get(sh.svg, {}).get(a)
                if not act:
                    continue
                por = bool(act.get("portrait"))
                last_brow = -99.0
                prev_end = None
                pause_blinks = []
                for i, w in enumerate(words):
                    a0, a1 = t0 + w["start"], t0 + w["end"]
                    if prev_end is not None and a0 - prev_end >= 0.55 and sh.t0 < prev_end + 0.1 < sh.t1:
                        pause_blinks.append(round(sh.L(prev_end + 0.1), 3))
                    prev_end = a1
                    if a1 - a0 < 0.12 or a1 <= sh.t0 or a0 >= sh.t1:
                        continue
                    d = min(a1 - a0, 0.6)
                    l0 = round(max(0.0, sh.L(a0)), 3)
                    sg = 1 if i % 2 == 0 else -1
                    win = dict(t0=l0, t1=round(l0 + d, 3), period=round(2 * d, 3), phase=0, ramp=0.04)
                    if por:
                        sh.loops.append(dict(layer=f"{a}-bas", type="oscillate", prop="y", amp=5.0, **win))
                        sh.loops.append(dict(layer=f"{a}-bas", type="oscillate", prop="rotate", amp=1.4 * sg, **win))
                    else:
                        sh.loops.append(dict(layer=f"{a}-bas", type="oscillate", prop="rotate", amp=4.0 * sg, **win))
                    # Subtle brow punctuation on emphasized/longer words (skip if user keyed brows manually)
                    if a1 - a0 >= 0.34 and l0 - last_brow >= 1.1 and f"{a}-kas" not in sh.tracks:
                        bd = min(a1 - a0, 0.55)
                        sh.loops.append(dict(layer=f"{a}-kas", type="oscillate", prop="y",
                                             amp=-5.5 if por else -0.45,
                                             t0=l0, t1=round(l0 + bd, 3), period=round(2 * bd, 3), phase=0, ramp=0.06))
                        last_brow = l0
                if pause_blinks:
                    sh.loops.append(dict(layer=f"{a}-goz", type="blink", times=pause_blinks, duration=0.16))


# ============================================================== spec
def build(title, out="spec.json", audio=None, extra=None, letterbox=2.39, size=(1920, 1080)):
    """Write every scene SVG and the film.py spec. audio: film-audio.json from voice.py (audio + subtitles);
    extra: dict merged into the spec (music, titles, fade, loudness, ...)."""
    finish()
    for sc in SC.values():
        sc.write()
    SHOTS.sort(key=lambda s: s.t0)
    talk_pass(lambda lid: json.loads((Path(aln_path(lid)) if Path(aln_path(lid)).is_absolute() else ROOT / aln_path(lid)).read_text(encoding="utf8")))
    for a, b in zip(SHOTS, SHOTS[1:]):
        assert abs(a.t1 - b.t0) < 1e-6, (a.svg, a.t0, a.t1, b.svg, b.t0)
        assert b.t1 - b.t0 > 0.4, ("shot shorter than 0.4 s", b.svg, b.t0, b.t1)
    assert SHOTS[0].t0 == 0, "the first cut must be at t=0"
    fa = Path(audio) if audio else SES / "film-audio.json"
    fa_d = json.loads(fa.read_text(encoding="utf8")) if fa.exists() else {}

    def rel(p):
        q = Path(p)
        try:
            return (q if q.is_absolute() else (fa.parent.parent / q)).resolve().relative_to(ROOT).as_posix()
        except ValueError:
            return p
    scenes = []
    for i, sh in enumerate(SHOTS):
        nxt = SHOTS[i + 1].xf if i + 1 < len(SHOTS) else 0.0
        scenes.append(sh.json(nxt, SC[sh.svg].ids))
    all_ids = set().union(*(sc.ids for sc in SC.values()))
    spec = {"title": title, "fps": FPS, "size": list(size), "fit": "cover", "background": "#000",
            "defaultEase": "easeInOutSine", "letterbox": letterbox, "scenes": scenes,
            "audio": [dict(a, file=rel(a["file"])) for a in fa_d.get("audio", [])],
            "subtitles": [dict(x, **({"from": rel(x["from"])} if "from" in x else {})) for x in fa_d.get("subtitles", [])],
            "lipsync": lipsync_entries(all_ids), "crf": 22, "grain": 4, "loudness": -14}
    spec.update(extra or {})
    (ROOT / out).write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf8")
    lens = [s.t1 - s.t0 for s in SHOTS]
    print(f"{len(SHOTS)} shots (avg {sum(lens) / len(lens):.1f}s, max {max(lens):.1f}s), {len(SC)} svgs, "
          f"{len(spec['lipsync'])} lip-sync entries, {SHOTS[-1].t1:.2f}s")
    if AUTOHIDE:
        print(f"auto-hidden extras ({len(AUTOHIDE)}):", ", ".join(AUTOHIDE)[:1200])
    if DROPPED:
        print("dropped (id not in scene):", ", ".join(sorted(f"{a}:{b}" for a, b in DROPPED))[:1500])
    return spec
