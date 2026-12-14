#!/usr/bin/env python3
"""film.py -- SVG drawing + JSON timeline  ->  film (MP4), any length.

Deterministic frame renderer for the paint-ai skill.

    python film.py spec.json out.mp4                 # full render (H.264, yuv420p, + audio)
    python film.py spec.json out.mp4 --preview       # contact sheet PNG + small GIF (fast check)
    python film.py spec.json frame.png --still 3.5   # one frame at t=3.5 s
    python film.py spec.json out.mp4 --scale 0.5     # half-resolution draft

How it works
------------
1. The spec (JSON) is loaded and *normalized* in Python: aliases resolved, keyframes split
   into per-property channels, scene start times computed, alignment files (ElevenLabs
   /with-timestamps format) turned into lip-sync intervals and subtitles.
2. Every scene's SVG is inlined into one HTML page (ids are prefixed per scene so two
   scenes may use the same drawing). Relative <image href> files are embedded once per page (base64 ->
   one shared blob: URL), however many scenes reuse them.
3. A small JS runtime in the page exposes applyFrame(t). It sets transform / opacity /
   viewBox / visibility for time t *from scratch* (no state carried between frames), so
   any frame can be rendered in any order -> deterministic output.
4. Playwright (Chromium) screenshots each frame; PNG bytes are piped straight into ffmpeg
   (image2pipe -> libx264, yuv420p). Audio clips/music are mixed in the same ffmpeg call.

Requirements: Python 3.9+, playwright (+ a Chromium: `python -m playwright install chromium`
or system Chrome via --browser chrome), Pillow (preview only), ffmpeg on PATH.
The full spec reference lives in docs/film-yapimi.md.
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import math
import mimetypes
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

# ----------------------------------------------------------------------------------------
# Constants
# ----------------------------------------------------------------------------------------
TOP_KEYS = {"interactive", "bpm", "beatOffset", "stepFps", "svg", "fps", "duration", "size", "background", "fit", "defaultEase", "camera",
            "tracks", "loops", "switches", "parallax", "subtitles", "subtitleStyle", "titles",
            "audio", "music", "lipsync", "scenes", "fade", "crf", "grain", "loudness", "letterbox",
            "comment", "_comment", "title", "notes"}
SCENE_KEYS = {"stepFps", "svg", "duration", "background", "fit", "camera", "tracks", "loops", "switches",
              "parallax", "subtitles", "titles", "audio", "lipsync", "transition", "name",
              "comment", "_comment", "notes"}
KEY_PROPS = {"x", "y", "rotate", "scaleX", "scaleY", "skewX", "skewY", "opacity", "draw", "blur", "progress"}
OVERLAP_TRANSITIONS = {"crossfade", "dissolve", "wipe-left", "wipe-right", "wipe-up",
                       "wipe-down", "iris", "slide-left", "slide-right", "whip-left", "whip-right"}
DIP_TRANSITIONS = {"fade", "fadeblack", "dip", "fadewhite"}
# Vowels (Turkish + Latin) -> "mouth open" for the simple lip-sync heuristic.
_TR_LOWER = str.maketrans({"İ": "i", "I": "ı"})


def _tr_lower(ch: str) -> str:
    """Turkish-safe lowercase (avoids Python's 'İ'.lower() == 'i\\u0307' 2-char bug)."""
    return ch.translate(_TR_LOWER).lower().replace("\u0307", "")


VOWELS = set("aeıioöuüâîûàáäèéêëìíòóôùúåæøœ")

WARNINGS: list[str] = []
LOG_TAG = "film"  # message prefix; film3d.py (which imports these helpers) sets "film3d"


def warn(msg: str) -> None:
    WARNINGS.append(msg)
    print(f"[{LOG_TAG}] warning: {msg}", file=sys.stderr)


def die(msg: str, code: int = 2) -> None:
    print(f"[{LOG_TAG}] error: {msg}", file=sys.stderr)
    sys.exit(code)


# ----------------------------------------------------------------------------------------
# SVG helpers
# ----------------------------------------------------------------------------------------
def svg_base_view(text: str) -> list[float]:
    """Root viewBox [x,y,w,h] (falls back to width/height)."""
    m = re.search(r"<svg\b[^>]*>", text, re.S)
    root = m.group(0) if m else ""
    vb = re.search(r'viewBox\s*=\s*["\']([^"\']+)["\']', root)
    if vb:
        nums = [float(v) for v in re.split(r"[\s,]+", vb.group(1).strip()) if v]
        if len(nums) == 4:
            return nums
    w = re.search(r'\swidth\s*=\s*["\']([\d.]+)', root)
    h = re.search(r'\sheight\s*=\s*["\']([\d.]+)', root)
    if w and h:
        return [0.0, 0.0, float(w.group(1)), float(h.group(1))]
    return [0.0, 0.0, 1280.0, 720.0]


def svg_ids(text: str) -> set[str]:
    return set(re.findall(r'\sid\s*=\s*["\']([^"\']+)["\']', text))


IMG_POOL: dict = {}    # absolute image path -> pool key (see pooled_images_html)


def pooled_images_html() -> str:
    """Embed each pooled image once (base64) and point every <image href="#pimgN"> at one shared blob: URL,
    so the browser decodes it a single time however many scenes reuse it."""
    if not IMG_POOL:
        return ""
    data = {}
    for path, key in IMG_POOL.items():
        p = Path(path)
        mime = mimetypes.guess_type(str(p))[0] or "application/octet-stream"
        data[key] = [mime, base64.b64encode(p.read_bytes()).decode()]
    return ("<script>(() => { const P = " + json.dumps(data) + ", U = {};"
            "for (const [k, [m, b]] of Object.entries(P)) { const s = atob(b), a = new Uint8Array(s.length);"
            "for (let i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);"
            "U[k] = URL.createObjectURL(new Blob([a], {type: m})); }"
            "for (const im of document.querySelectorAll('image')) { const h = im.getAttribute('href') || im.getAttribute('xlink:href') || '';"
            "if (h[0] === '#' && U[h.slice(1)]) { im.setAttribute('href', U[h.slice(1)]); im.removeAttribute('xlink:href'); } } })();</script>")


def prepare_svg(text: str, prefix: str, base_dir: Path) -> str:
    """Make an SVG safe to inline next to other scenes: strip prolog, prefix ids and
    every reference to them (url(#id), href="#id", #id in <style>), embed local images."""
    text = re.sub(r"<\?xml[^>]*\?>", "", text)
    text = re.sub(r"<!DOCTYPE[^>]*>", "", text, flags=re.I)
    ids = svg_ids(text)

    text = re.sub(r'(\sid\s*=\s*["\'])([^"\']+)(["\'])',
                  lambda m: m.group(1) + prefix + m.group(2) + m.group(3), text)

    def url_ref(m):
        ident = m.group(1)
        return f"url(#{prefix}{ident})" if ident in ids else m.group(0)
    text = re.sub(r'url\(\s*["\']?#([^)"\'\s]+)["\']?\s*\)', url_ref, text)

    def href_ref(m):
        ident = m.group(2)
        return m.group(1) + "#" + (prefix + ident if ident in ids else ident)
    text = re.sub(r'((?:xlink:)?href\s*=\s*["\'])#([^"\']+)', href_ref, text)

    def style_block(m):
        body = re.sub(r"#([A-Za-z_][\w\-]*)",
                      lambda mm: "#" + prefix + mm.group(1) if mm.group(1) in ids else mm.group(0),
                      m.group(2))
        return m.group(1) + body + m.group(3)
    text = re.sub(r"(<style[^>]*>)(.*?)(</style>)", style_block, text, flags=re.S)

    def embed_image(m):
        ref = m.group(2)
        if ref.startswith(("data:", "http:", "https:", "#")):
            return m.group(0)
        p = (base_dir / ref).resolve()
        if not p.exists():
            warn(f"image not found: {ref}")
            return m.group(0)
        # pooled: every distinct file is embedded once per page and shared by all scenes that use it
        # (a long film may reuse one painted background in dozens of shots)
        key = IMG_POOL.setdefault(str(p), f"pimg{len(IMG_POOL)}")
        return f'{m.group(1)}#{key}{m.group(3)}'
    text = re.sub(r'(<image\b[^>]*?(?:xlink:)?href\s*=\s*["\'])([^"\']+)(["\'])', embed_image, text, flags=re.S)
    return text.strip()


# ----------------------------------------------------------------------------------------
# Alignment (ElevenLabs /with-timestamps) helpers
# ----------------------------------------------------------------------------------------
def load_alignment(path: Path) -> dict:
    """Return {"chars": [(ch, t0, t1)], "words": [(word, t0, t1)]} from an alignment JSON.
    Accepts the raw ElevenLabs object, one nested under "alignment"/"normalized_alignment",
    and/or a "words" list [{"word","start","end"}]."""
    if not path.exists():
        die(f"alignment file not found: {path}")
    data = json.loads(path.read_text(encoding="utf-8"))
    al = data
    for k in ("alignment", "normalized_alignment"):
        if isinstance(data.get(k), dict) and "characters" in data[k]:
            al = data[k]
            break
    chars = []
    if "characters" in al:
        cs, st, en = al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]
        chars = [(c, float(a), float(b)) for c, a, b in zip(cs, st, en)]
    words = []
    if isinstance(data.get("words"), list) and data["words"]:
        words = [(w["word"], float(w["start"]), float(w["end"])) for w in data["words"]]
    elif chars:  # derive words from characters
        cur, t0, t1 = "", None, None
        for c, a, b in chars + [(" ", 0, 0)]:
            if c.isspace():
                if cur:
                    words.append((cur, t0, t1))
                cur, t0 = "", None
            else:
                if t0 is None:
                    t0 = a
                cur += c
                t1 = b
    if not chars and not words:
        die(f"alignment file has neither 'characters' nor 'words': {path}")
    return {"chars": chars, "words": words}


def merge_intervals(iv: list[list[float]], gap: float = 0.0) -> list[list[float]]:
    out: list[list[float]] = []
    for a, b in sorted(iv):
        if out and a - out[-1][1] <= gap:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def mouth_open_intervals(al: dict, offset: float, fps: float) -> list[list[float]]:
    """Heuristic: mouth open while a vowel is being spoken. Tiny gaps are bridged and
    very short opens are stretched so they survive at the film's frame rate."""
    min_len = 1.5 / fps
    iv = []
    if al["chars"]:
        for c, a, b in al["chars"]:
            if _tr_lower(c) in VOWELS and b > a:
                iv.append([a + offset, max(b, a + min_len) + offset])
    else:  # words only: open/close at ~8 Hz inside each word
        for _, a, b in al["words"]:
            t = a
            while t < b:
                iv.append([t + offset, min(b, t + 0.07) + offset])
                t += 0.125
    return merge_intervals(iv, gap=1.0 / fps)


# Visemes (Preston Blair style mouth set) for Turkish + Latin letters.
# Turkish phonetics: 'ö' is rounded-open (O, not tight U); 'ğ' lengthens the previous vowel;
# 'y' is a brief palatal glide (falls to 'etc' so it does not steal adjacent open vowels like 'ya'/'yo').
VISEME_LETTERS = {"A": "aâáàäå", "E": "eéêëæ", "I": "ıiîíì", "O": "oöóôòõø", "U": "uüûúù",
                  "MBP": "mbp", "FV": "fv", "L": "l", "WQ": "wq"}
VISEME_OF = {ch: k for k, letters in VISEME_LETTERS.items() for ch in letters}
VISEME_HOLD = set("ğ")
VISEME_VOWELS = {"A", "E", "I", "O", "U"}
VISEME_FALLBACK = {"I": "E", "U": "O", "O": "A", "E": "A", "WQ": "U", "L": "etc", "FV": "etc",
                   "etc": "E", "MBP": "rest", "A": None, "rest": None}
VISEME_KEYS = set(VISEME_FALLBACK)
VISEME_OPEN = {"A": 1.0, "O": 0.8, "E": 0.6, "L": 0.48, "U": 0.42, "WQ": 0.38, "I": 0.35, "etc": 0.22, "FV": 0.14,
               "MBP": 0.0, "rest": 0.0}


def viseme_of(ch: str):
    c = _tr_lower(ch)
    if not c:
        return None
    if c in VISEME_HOLD:
        return "_hold"
    if c in VISEME_OF:
        return VISEME_OF[c]
    return "etc" if c.isalpha() else None          # other consonants: teeth together, lips slightly open


VISEME_PRIORITY = {"MBP": 6.0, "A": 5.4, "O": 5.3, "E": 5.2, "U": 5.1, "I": 5.0,
                   "FV": 4.0, "WQ": 3.0, "L": 2.0, "etc": 1.0}


def viseme_segments(al: dict, offset: float, fps: float, lead: float | None = None) -> list[list]:
    """Alignment -> [[t0, t1, viseme], ...] on the global timeline, animated "on twos": every 2-frame window
    shows the most visible shape spoken in it (lip closure M/B/P first when meaningfully present, then open vowels
    weighted by openness + overlap duration, F/V, ...), so each shape holds >= 2 frames and short vowels are not
    swallowed. The mouth leads the sound by one frame; silences > 0.12 s close it ('rest')."""
    lead = 1.0 / fps if lead is None else lead
    step, close_gap = 2.0 / fps, 0.12
    raw = []
    if al["chars"]:
        prev_v = None
        for c, a, b in al["chars"]:
            v = viseme_of(c)
            if v == "_hold":
                v = prev_v if prev_v in VISEME_VOWELS else None
            if v and b > a:
                raw.append((a + offset - lead, b + offset - lead, v))
                if v in VISEME_VOWELS:
                    prev_v = v
            elif v is None and c.isspace():
                prev_v = None
    else:                                           # words only: alternate A / E / rest at ~8 Hz
        for wi, (_, a, b) in enumerate(al["words"]):
            t, k_ = a, 0
            while t < b:
                raw.append((t + offset - lead, min(b, t + 0.07) + offset - lead, "A" if (wi + k_) % 2 == 0 else "E"))
                t += 0.125; k_ += 1
    if not raw:
        return []
    raw.sort()
    k, end, j = math.floor(raw[0][0] / step), raw[-1][1], 0
    wins = []
    while k * step < end:
        w0, w1 = k * step, (k + 1) * step
        while j < len(raw) and raw[j][1] <= w0:
            j += 1
        durs: dict[str, float] = {}
        for c0, c1, v in raw[j:]:
            if c0 >= w1:
                break
            ov = min(c1, w1) - max(c0, w0)
            if ov > 0:
                durs[v] = durs.get(v, 0.0) + ov
        best = None
        if durs:
            # Avoid letting a 1-2 ms edge clip of MBP swallow an entire stressed vowel window.
            if "MBP" in durs and len(durs) > 1 and durs["MBP"] < 0.18 * step:
                durs.pop("MBP")
            best = max(durs, key=lambda v: (VISEME_PRIORITY[v], durs[v]))
        wins.append([w0, w1, best]); k += 1
    out = []
    for w0, w1, v in wins:
        if v is None:                               # silence: bridge if short, close the mouth if long
            v = "_gap"
        if out and out[-1][2] == v:
            out[-1][1] = w1
        else:
            out.append([w0, w1, v])
    res = []
    for i, (a, b, v) in enumerate(out):
        if v == "_gap":
            if b - a > close_gap or i == len(out) - 1:
                v = "rest"
            elif res:
                res[-1][1] = b; continue
            else:
                v = "rest"
        if res and res[-1][2] == v:
            res[-1][1] = b
        else:
            res.append([a, b, v])
    return res


def resolve_visemes(vmap: dict, where: str) -> dict:
    """{'A': id, 'O': id, ...} -> every viseme key mapped to an id (or None) through the fallback chain."""
    bad = set(vmap) - VISEME_KEYS
    if bad:
        die(f"{where}: unknown viseme key(s) {sorted(bad)}; use {sorted(VISEME_KEYS)}")
    out = {}
    for k in VISEME_KEYS:
        cur, seen = k, set()
        while cur is not None and cur not in vmap and cur not in seen:
            seen.add(cur); cur = VISEME_FALLBACK[cur]
        out[k] = vmap.get(cur) if cur is not None else None
    if not any(out.values()):
        die(f"{where}: visemes map has no layer ids")
    return out


def subtitles_from_alignment(al: dict, offset: float, speaker, max_chars: int = 42,
                             max_dur: float = 3.5, pause: float = 0.6) -> list[dict]:
    lines, cur = [], []

    def flush():
        if cur:
            t0, speech = cur[0][1] + offset, cur[-1][2] - cur[0][1]
            # reading time: at least max(1.8 s, speech + 0.6 s) on screen (capped below by next line)
            lines.append({"t0": t0, "t1": max(cur[-1][2] + offset + 0.25, t0 + max(1.8, speech + 0.6)),
                          "text": " ".join(w for w, _, _ in cur), "_speech": speech})
            cur.clear()
    for w, a, b in al["words"]:
        if cur:
            text_len = len(" ".join(x for x, _, _ in cur)) + 1 + len(w)
            if text_len > max_chars or b - cur[0][1] > max_dur or a - cur[-1][2] > pause:
                flush()
        cur.append((w, a, b))
        if w[-1:] in ".!?…":
            flush()
    flush()
    for i in range(len(lines) - 1):  # do not overlap the next line
        lines[i]["t1"] = min(lines[i]["t1"], lines[i + 1]["t0"])
    if speaker:
        for ln in lines:
            ln["speaker"] = speaker
    return lines


# ----------------------------------------------------------------------------------------
# Spec normalization
# ----------------------------------------------------------------------------------------
def num(v, what):
    try:
        return float(v)
    except (TypeError, ValueError):
        die(f"{what}: expected a number, got {v!r}")


BEAT_RE = re.compile(r"^(-?\d+(?:\.\d+)?)b$")
BEAT_TIMES = {"t", "t0", "t1", "start", "idle", "hover", "click"}                            # absolute: beat * spb + beatOffset
BEAT_SPANS = {"hold", "duration", "stagger", "period", "every", "fadeIn", "fadeOut", "ramp"}  # lengths: beat * spb


def resolve_beats(obj, spb: float, offset: float, key: str = ""):
    """'8b' -> seconds on the spec's BPM grid (bpm + beatOffset)."""
    if isinstance(obj, dict):
        return {k: resolve_beats(v, spb, offset, k) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve_beats(v, spb, offset, key) for v in obj]
    if isinstance(obj, str):
        m = BEAT_RE.match(obj.strip())
        if m:
            if not spb:
                die(f"'{obj}': beat times need a top-level \"bpm\"")
            b = float(m.group(1)) * spb
            if key in BEAT_TIMES:
                return round(b + offset, 4)
            if key in BEAT_SPANS:
                return round(b, 4)
            die(f"'{key}': '{obj}' — beat values are allowed only in {sorted(BEAT_TIMES | BEAT_SPANS)}")
    return obj


def expand_holds(keys: list[dict]) -> list[dict]:
    """{"t":2, ..., "hold":1}  ->  same pose again at t=3 (a held pose)."""
    out = []
    for k in keys:
        k = dict(k)
        h = k.pop("hold", None)
        out.append(k)
        if h:
            k2 = {p: v for p, v in k.items() if p not in ("t", "ease")}
            k2["t"] = num(k["t"], "key.t") + num(h, "hold")
            k2["ease"] = "linear"
            out.append(k2)
    return out


def norm_track(layer: str, tr, default_ease: str) -> dict:
    if isinstance(tr, list):
        tr = {"keys": tr}
    ease = tr.get("ease", default_ease)
    channels: dict[str, list] = {}
    attrs: dict[str, list] = {}
    morph: list = []
    keys = sorted(expand_holds(tr.get("keys", [])), key=lambda k: num(k.get("t"), f"tracks.{layer} key t"))
    for k in keys:
        t = num(k["t"], f"tracks.{layer} key t")
        e = k.get("ease", ease)
        vals = {}
        for name, v in k.items():
            if name in ("t", "ease", "comment"):
                continue
            if name == "attr":
                if not isinstance(v, dict):
                    die(f"tracks.{layer}: 'attr' must be an object, e.g. {{\"stdDeviation\": 4}}")
                for an, av in v.items():
                    if not (isinstance(av, (int, float)) or (isinstance(av, str) and re.fullmatch(r"#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?", av))):
                        die(f"tracks.{layer}.attr.{an}: number or #rgb/#rrggbb colour expected, got {av!r}")
                    attrs.setdefault(an, []).append({"t": t, "v": av, "e": e})
                continue
            if name in ("d", "morph"):
                morph.append({"t": t, name: v, "e": e})
                continue
            if name == "translate":
                vals["x"], vals["y"] = v[0], v[1]
            elif name == "scale":
                if isinstance(v, (list, tuple)):
                    vals["scaleX"], vals["scaleY"] = v[0], v[1]
                else:
                    vals["scaleX"] = vals["scaleY"] = v
            elif name in ("rotation", "angle"):
                vals["rotate"] = v
            elif name == "alpha":
                vals["opacity"] = v
            elif name in KEY_PROPS:
                vals[name] = v
            else:
                warn(f"tracks.{layer}: unknown key property '{name}' (ignored)")
        for n, v in vals.items():
            channels.setdefault(n, []).append({"t": t, "v": num(v, f"tracks.{layer}.{n}"), "e": e})
    if "progress" in channels and not tr.get("path"):
        die(f"tracks.{layer}: 'progress' keys need a track-level \"path\": \"<route path id>\"")
    return {"pivot": tr.get("pivot"), "channels": channels, "parallax": tr.get("parallax"), "attrs": attrs,
            "morph": morph, "path": tr.get("path"), "autoRotate": bool(tr.get("autoRotate")),
            "rotateOffset": float(tr.get("rotateOffset", 0)), "motionBlur": float(tr.get("motionBlur", 0)),
            "stepFps": float(tr.get("stepFps", 0))}


def norm_camera(keys, base: list[float], W: int, H: int, default_ease: str) -> list[dict]:
    """Every camera key becomes {t, v:[cx, cy, w, h], e}."""
    out = []
    aspect = H / W
    for k in sorted(expand_holds(keys or []), key=lambda k: num(k.get("t"), "camera t")):
        if "view" in k:
            x, y, w = k["view"][:3]
            h = k["view"][3] if len(k["view"]) > 3 and k["view"][3] else w * aspect
            v = [x + w / 2, y + h / 2, w, h]
        elif "zoom" in k or "center" in k:
            z = num(k.get("zoom", 1), "camera zoom")
            cx, cy = k.get("center", [base[0] + base[2] / 2, base[1] + base[3] / 2])
            w = base[2] / z
            v = [cx, cy, w, w * aspect]
        elif "w" in k:
            w = num(k["w"], "camera w")
            h = num(k.get("h"), "camera h") if k.get("h") else w * aspect
            v = [num(k.get("x", 0), "camera x") + w / 2, num(k.get("y", 0), "camera y") + h / 2, w, h]
        else:
            die(f"camera key needs 'view', 'x/y/w(/h)' or 'center/zoom': {k}")
        out.append({"t": num(k["t"], "camera t"), "v": [float(a) for a in v], "e": k.get("ease", default_ease)})
    return out


def as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def normalize(spec: dict, base_dir: Path, allow_no_svg: bool = False) -> dict:
    """allow_no_svg: a timeline with no SVG at all (film3d.py: picture comes from WebGL,
    this only builds subtitles / titles / audio / fade). Needs 'duration'."""
    for k in spec:
        if k not in TOP_KEYS:
            warn(f"unknown top-level field '{k}' (ignored)")
    fps = num(spec.get("fps", 24), "fps")
    W, H = [int(v) for v in spec.get("size", [1280, 720])]
    if W % 2 or H % 2:
        die("size must be even numbers (H.264/yuv420p)")
    default_ease = spec.get("defaultEase", "easeInOutCubic")
    background = spec.get("background", "#000")
    fit = spec.get("fit", "cover")

    raw_scenes = spec.get("scenes")
    single = not raw_scenes
    if single and allow_no_svg and not spec.get("svg"):
        if "duration" not in spec:
            die("'duration' is required")
        raw_scenes, single = [], False
    if single:
        raw_scenes = [{k: spec[k] for k in ("svg", "duration", "camera", "tracks", "loops", "switches",
                                            "parallax", "background", "fit", "stepFps") if k in spec}]
        if "duration" not in spec:
            die("'duration' is required (or use 'scenes' with per-scene durations)")

    scenes, svg_cache = [], {}
    prev_end = 0.0
    for i, sc in enumerate(raw_scenes):
        for k in sc:
            if k not in SCENE_KEYS:
                warn(f"scenes[{i}]: unknown field '{k}' (ignored)")
        svg_rel = sc.get("svg", spec.get("svg"))
        if not svg_rel:
            die(f"scene {i}: no 'svg'")
        svg_path = (base_dir / svg_rel).resolve()
        if not svg_path.exists():
            die(f"svg not found: {svg_path}")
        if svg_path not in svg_cache:
            svg_cache[svg_path] = re.sub(r"<!--.*?-->", "", svg_path.read_text(encoding="utf-8"), flags=re.S)
        text = svg_cache[svg_path]
        dur = num(sc.get("duration"), f"scene {i} duration")
        tr = sc.get("transition") or {}
        if isinstance(tr, str):
            tr = {"type": tr}
        ttype = tr.get("type", "cut") if i > 0 else "cut"
        tdur = num(tr.get("duration", 0.6), "transition duration") if ttype != "cut" else 0.0
        if ttype in OVERLAP_TRANSITIONS:
            tdur = min(tdur, dur, scenes[-1]["duration"])
            start = prev_end - tdur
        elif ttype in DIP_TRANSITIONS or ttype == "cut":
            start = prev_end
        else:
            die(f"scene {i}: unknown transition '{ttype}'")
        base = svg_base_view(text)
        ids = svg_ids(text)
        tracks = {lid: norm_track(lid, t, default_ease) for lid, t in (sc.get("tracks") or {}).items()}
        parallax = dict(sc.get("parallax") or {})
        for lid, t in tracks.items():
            if t.get("parallax") is not None:
                parallax[lid] = t["parallax"]
        cam = norm_camera(sc.get("camera"), base, W, H, default_ease)
        cam0 = cam[0]["v"] if cam else [base[0] + base[2] / 2, base[1] + base[3] / 2, base[2], base[3]]
        switches = {g: sorted(ks, key=lambda k: k["t"]) for g, ks in (sc.get("switches") or {}).items()}
        scenes.append({
            "index": i, "name": sc.get("name", f"scene{i}"), "prefix": f"s{i}-",
            "svg": prepare_svg(text, f"s{i}-", svg_path.parent), "ids": sorted(ids),
            "start": start, "duration": dur, "end": start + dur,
            "transition": {"type": ttype, "duration": tdur, "color": tr.get("color", "#fff" if ttype == "fadewhite" else "#000"),
                           "ease": tr.get("ease", "easeInOutSine")},
            "background": sc.get("background", background), "fit": sc.get("fit", fit),
            "base": base, "cam": cam, "cam0": cam0, "tracks": tracks, "parallax": parallax,
            "stepFps": float(sc.get("stepFps", spec.get("stepFps", 0)) or 0),
            "loops": [dict(l) for l in as_list(sc.get("loops"))], "switches": switches,
            "lipsync": [], "visemes": [], "_raw": sc,
        })
        prev_end = start + dur
    total = num(spec["duration"], "duration") if "duration" in spec and not single else prev_end
    if single:
        total = scenes[0]["duration"]

    # ---- subtitles / titles / audio / lipsync: everything goes onto the global timeline ----
    subtitles, titles, clips, lips = [], [], [], []

    def collect(src: dict, offset: float, scene_idx):
        for s in as_list(src.get("subtitles")):
            if "from" in s:
                al = load_alignment((base_dir / s["from"]).resolve())
                subtitles.extend(subtitles_from_alignment(
                    al, offset + num(s.get("t", 0), "subtitle t"), s.get("speaker"),
                    int(s.get("maxChars", 42)), float(s.get("maxDur", 3.5))))
            else:
                s = dict(s)
                s["t0"], s["t1"] = num(s["t0"], "subtitle t0") + offset, num(s["t1"], "subtitle t1") + offset
                subtitles.append(s)
        for t in as_list(src.get("titles")):
            t = dict(t)
            t["t0"], t["t1"] = num(t["t0"], "title t0") + offset, num(t["t1"], "title t1") + offset
            titles.append(t)
        for a in as_list(src.get("audio")):
            a = {"file": a} if isinstance(a, str) else dict(a)
            a["t"] = num(a.get("t", a.get("start", 0)), "audio t") + offset
            clips.append(a)
        for l in as_list(src.get("lipsync")):
            l = dict(l)
            l["t"] = num(l.get("t", 0), "lipsync t") + offset
            l["_scene"] = scene_idx
            lips.append(l)

    collect(spec, 0.0, None)
    if not single:
        for sc in scenes:
            collect(sc["_raw"], sc["start"], sc["index"])

    # lip-sync: alignment -> open-mouth intervals or viseme segments, merged per mouth layer set
    # in each scene so multiple lines spoken by the same character never overwrite each other.
    vis_by_scene: list[dict[tuple, dict]] = [{} for _ in scenes]
    for l in lips:
        if "visemes" in l:
            if "alignment" not in l:
                die(f"lipsync entry with 'visemes' needs 'alignment': {l}")
            vm = resolve_visemes(l["visemes"], "lipsync.visemes")
            al = load_alignment((base_dir / l["alignment"]).resolve())
            segs = []
            for a, b, v in viseme_segments(al, l["t"], fps, l.get("lead")):
                op = round(VISEME_OPEN.get(v, 0.0), 2)
                if segs and segs[-1][2] == vm[v] and segs[-1][3] == op:
                    segs[-1][1] = b                 # e.g. 'etc' and 'I' both fall back to the E layer
                else:
                    segs.append([a, b, vm[v], op])
            ids = sorted({i for i in vm.values() if i})
            key = tuple(ids)
            for sc in scenes:
                if l["_scene"] is not None and l["_scene"] != sc["index"]:
                    continue
                if l["_scene"] is None and not any(i in sc["ids"] for i in ids):
                    continue
                local = [[round(a - sc["start"], 4), round(b - sc["start"], 4), i, op]
                         for a, b, i, op in segs if b > sc["start"] and a < sc["end"]]
                bucket = vis_by_scene[sc["index"]]
                if key not in bucket:
                    bucket[key] = {"ids": ids, "rest": vm["rest"], "segs": [],
                                   "jaw": l.get("jaw"), "jawAmp": num(l.get("jawAmp", 2.5), "lipsync.jawAmp"),
                                   "moustache": l.get("moustache"),
                                   "moustacheAmp": num(l.get("moustacheAmp", 1.2), "lipsync.moustacheAmp")}
                else:
                    if l.get("jaw") and not bucket[key].get("jaw"):
                        bucket[key]["jaw"] = l.get("jaw")
                    if l.get("moustache") and not bucket[key].get("moustache"):
                        bucket[key]["moustache"] = l.get("moustache")
                bucket[key]["segs"].extend(local)
            continue
        if "layer" not in l or "alignment" not in l:
            die(f"lipsync entry needs 'layer' and 'alignment': {l}")
        al = load_alignment((base_dir / l["alignment"]).resolve())
        iv = mouth_open_intervals(al, l["t"], fps)
        for sc in scenes:
            if l["_scene"] is not None and l["_scene"] != sc["index"]:
                continue
            if l["layer"] not in sc["ids"] and l["_scene"] is None:
                continue
            local = [[a - sc["start"], b - sc["start"]] for a, b in iv if b > sc["start"] and a < sc["end"]]
            if local or l["_scene"] == sc["index"]:
                sc["lipsync"].append({"open": l["layer"], "closed": l.get("closed"), "intervals": local})
    for sc, bucket in zip(scenes, vis_by_scene):
        for entry in bucket.values():
            entry["segs"].sort(key=lambda s: s[0])
            sc["visemes"].append(entry)

    # talk loops with "who": speak during subtitles of that speaker
    for sc in scenes:
        for lp in sc["loops"]:
            if lp.get("type") == "talk" and lp.get("who"):
                lp["intervals"] = [[s["t0"] - sc["start"], s["t1"] - sc["start"]] for s in subtitles
                                   if s.get("who") == lp["who"] or s.get("speaker") == lp["who"]]
        sc.pop("_raw", None)

    music = spec.get("music")
    if isinstance(music, str):
        music = {"file": music}
    for a in clips + ([music] if music else []):
        p = (base_dir / a["file"]).resolve()
        if not p.exists():
            die(f"audio file not found: {p}")
        a["path"] = str(p)

    # reading-time check (warn only): subtitles >= max(1.8 s, speech + 0.6 s), title cards >= 4 s
    subtitles.sort(key=lambda s: s["t0"])
    for s in subtitles:
        dur = s["t1"] - s["t0"]
        speech = s.get("_speech")
        need = max(1.8, speech + 0.6) if speech is not None else max(1.8, len(s.get("text", "")) / 15.0)
        if dur + 1e-6 < need:
            warn(f"subtitle '{s.get('text', '')[:40]}' at {s['t0']:.2f}s is on screen {dur:.2f}s; "
                 f"needs >= {need:.1f}s to be readable")
    for t in titles:
        if t["t1"] - t["t0"] < 4.0 - 1e-6 and t.get("pos", "center") == "center":
            warn(f"title card '{t.get('text', '')[:40]}' lasts {t['t1'] - t['t0']:.2f}s; title cards read best at >= 4s")

    lb = spec.get("letterbox")
    if lb is not None:
        if not isinstance(lb, dict):
            lb = {"ratio": lb}
        r = lb.get("ratio", 2.39)
        if isinstance(r, str) and ":" in r:
            a_, b_ = r.split(":", 1); r = float(a_) / float(b_)
        r = num(r, "letterbox.ratio")
        lb = {"ratio": r, "color": lb.get("color", "#000")} if r > W / H + 1e-3 else None
        if lb is None:
            warn(f"letterbox ratio {r:g} is not wider than the frame ({W}x{H}); ignored")
    fade = spec.get("fade") or {}
    return {"fps": fps, "letterbox": lb, "size": [W, H], "duration": total, "background": background,
            "defaultEase": default_ease, "scenes": scenes, "subtitles": subtitles,
            "subtitleStyle": spec.get("subtitleStyle", {}), "titles": titles,
            "fade": {"in": float(fade.get("in", 0)), "out": float(fade.get("out", 0)),
                     "color": fade.get("color", "#000")},
            "clips": clips, "music": music, "crf": int(spec.get("crf", 20)),
            "grain": float(spec.get("grain", 0)), "loudness": spec.get("loudness"),
            "interactive": spec.get("interactive")}


# ----------------------------------------------------------------------------------------
# In-page runtime (JavaScript). Pure function of t: applyFrame(t) rebuilds the whole state.
# ----------------------------------------------------------------------------------------
RUNTIME_JS = r"""
(() => {
const S = window.__SPEC__;
const [W, H] = S.size;
const ERR = [], WARN = [];

// ---------------- easing (formulas from easings.net) ----------------
const PI = Math.PI, c1 = 1.70158, c2 = c1 * 1.525, c3 = c1 + 1, c4 = (2 * PI) / 3, c5 = (2 * PI) / 4.5;
function bounceOut(x) { const n = 7.5625, d = 2.75;
  if (x < 1 / d) return n * x * x; if (x < 2 / d) return n * (x -= 1.5 / d) * x + .75;
  if (x < 2.5 / d) return n * (x -= 2.25 / d) * x + .9375; return n * (x -= 2.625 / d) * x + .984375; }
const EASE = {
  linear: x => x, step: x => (x < 1 ? 0 : 1), hold: x => (x < 1 ? 0 : 1),
  easeInQuad: x => x * x, easeOutQuad: x => 1 - (1 - x) * (1 - x),
  easeInOutQuad: x => x < .5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2,
  easeInCubic: x => x * x * x, easeOutCubic: x => 1 - Math.pow(1 - x, 3),
  easeInOutCubic: x => x < .5 ? 4 * x * x * x : 1 - Math.pow(-2 * x + 2, 3) / 2,
  easeInSine: x => 1 - Math.cos(x * PI / 2), easeOutSine: x => Math.sin(x * PI / 2),
  easeInOutSine: x => -(Math.cos(PI * x) - 1) / 2,
  easeInExpo: x => x === 0 ? 0 : Math.pow(2, 10 * x - 10), easeOutExpo: x => x === 1 ? 1 : 1 - Math.pow(2, -10 * x),
  easeInOutExpo: x => x === 0 ? 0 : x === 1 ? 1 : x < .5 ? Math.pow(2, 20 * x - 10) / 2 : (2 - Math.pow(2, -20 * x + 10)) / 2,
  easeInBack: x => c3 * x * x * x - c1 * x * x,
  easeOutBack: x => 1 + c3 * Math.pow(x - 1, 3) + c1 * Math.pow(x - 1, 2),
  easeInOutBack: x => x < .5 ? (Math.pow(2 * x, 2) * ((c2 + 1) * 2 * x - c2)) / 2
                             : (Math.pow(2 * x - 2, 2) * ((c2 + 1) * (x * 2 - 2) + c2) + 2) / 2,
  easeInElastic: x => x === 0 ? 0 : x === 1 ? 1 : -Math.pow(2, 10 * x - 10) * Math.sin((x * 10 - 10.75) * c4),
  easeOutElastic: x => x === 0 ? 0 : x === 1 ? 1 : Math.pow(2, -10 * x) * Math.sin((x * 10 - .75) * c4) + 1,
  easeInOutElastic: x => x === 0 ? 0 : x === 1 ? 1 : x < .5 ? -(Math.pow(2, 20 * x - 10) * Math.sin((20 * x - 11.125) * c5)) / 2
                                                        : (Math.pow(2, -20 * x + 10) * Math.sin((20 * x - 11.125) * c5)) / 2 + 1,
  easeOutBounce: bounceOut, easeInBounce: x => 1 - bounceOut(1 - x),
  easeInOutBounce: x => x < .5 ? (1 - bounceOut(1 - 2 * x)) / 2 : (1 + bounceOut(2 * x - 1)) / 2,
};
EASE.easeIn = EASE.easeInCubic; EASE.easeOut = EASE.easeOutCubic; EASE.easeInOut = EASE.easeInOutCubic;
EASE.ease = EASE.easeInOutCubic;
function bezier(x1, y1, x2, y2) {           // CSS cubic-bezier(x1,y1,x2,y2)
  const bx = t => 3 * x1 * t * (1 - t) ** 2 + 3 * x2 * t * t * (1 - t) + t ** 3;
  const by = t => 3 * y1 * t * (1 - t) ** 2 + 3 * y2 * t * t * (1 - t) + t ** 3;
  return x => { let lo = 0, hi = 1, t = x; for (let i = 0; i < 40; i++) { t = (lo + hi) / 2; if (bx(t) < x) lo = t; else hi = t; } return by(t); };
}
function easeFn(name) {
  if (typeof name === 'function') return name;
  if (!name) name = S.defaultEase;
  const m = /^cubic-bezier\(([^)]+)\)$/.exec(String(name).replace(/\s+/g, ''));
  if (m) { const a = m[1].split(',').map(Number); return bezier(a[0], a[1], a[2], a[3]); }
  if (!EASE[name]) { ERR.push(`unknown ease '${name}'. Known: ${Object.keys(EASE).join(', ')}, cubic-bezier(a,b,c,d)`); return EASE.linear; }
  return EASE[name];
}

// ---------------- keyframe channels ----------------
const lerp = (a, b, u) => a + (b - a) * u;
function sample(ch, t) {           // ch: [{t, v, f}] sorted. Ease of key B shapes the A->B segment.
  const n = ch.length;
  if (t <= ch[0].t) return { v: ch[0].v };
  if (t >= ch[n - 1].t) return { v: ch[n - 1].v };
  let i = 0; while (i < n - 2 && ch[i + 1].t <= t) i++;
  const a = ch[i], b = ch[i + 1];
  const u = b.t > a.t ? (t - a.t) / (b.t - a.t) : 1;
  return { a, b, e: b.f(u) };
}
function sampleNum(ch, t) { const r = sample(ch, t); return 'v' in r ? r.v : lerp(r.a.v, r.b.v, r.e); }
function sampleCam(ch, t) {        // center linear, size in log space (constant perceived zoom speed)
  const r = sample(ch, t); if ('v' in r) return r.v.slice();
  const { a, b, e } = r;
  return [lerp(a.v[0], b.v[0], e), lerp(a.v[1], b.v[1], e),
          Math.exp(lerp(Math.log(a.v[2]), Math.log(b.v[2]), e)), Math.exp(lerp(Math.log(a.v[3]), Math.log(b.v[3]), e))];
}
function hash(n) { n = (n ^ 61) ^ (n >>> 16); n = Math.imul(n, 9); n ^= n >>> 4; n = Math.imul(n, 0x27d4eb2d); n ^= n >>> 15; return (n >>> 0) / 4294967296; }
const fx = v => (Math.round(v * 10000) / 10000);

// ---------------- geometry helpers ----------------
function bboxParent(el) {         // bbox of el in its parent's coordinate system
  let b; try { b = el.getBBox(); } catch (e) { return { x: 0, y: 0, width: 0, height: 0 }; }
  const tl = el.transform && el.transform.baseVal.consolidate();
  if (!tl) return b;
  const m = tl.matrix, pts = [[b.x, b.y], [b.x + b.width, b.y], [b.x, b.y + b.height], [b.x + b.width, b.y + b.height]]
    .map(([x, y]) => [m.a * x + m.c * y + m.e, m.b * x + m.d * y + m.f]);
  const xs = pts.map(p => p[0]), ys = pts.map(p => p[1]);
  return { x: Math.min(...xs), y: Math.min(...ys), width: Math.max(...xs) - Math.min(...xs), height: Math.max(...ys) - Math.min(...ys) };
}
function localOrigin(el) {        // (0,0) of el's own coordinates, in parent coordinates
  const tl = el.transform && el.transform.baseVal.consolidate();
  return tl ? [tl.matrix.e, tl.matrix.f] : [0, 0];
}
function resolvePivot(el, spec) {
  if (spec == null) {
    const attr = el.getAttribute('data-pivot');
    if (attr) spec = attr.includes(',') && !/[a-z]/i.test(attr.replace(/%/g, '')) ? attr.split(',').map(s => s.trim()) : attr.trim();
  }
  if (spec == null) spec = el.getAttribute('transform') ? 'origin' : 'center';
  const b = bboxParent(el);
  if (typeof spec === 'string') {
    if (spec === 'origin') return localOrigin(el);
    let fxr = .5, fyr = .5;
    if (spec.includes('left')) fxr = 0; if (spec.includes('right')) fxr = 1;
    if (spec.includes('top')) fyr = 0; if (spec.includes('bottom')) fyr = 1;
    return [b.x + b.width * fxr, b.y + b.height * fyr];
  }
  return spec.map((v, i) => {
    if (typeof v === 'string' && v.endsWith('%')) return i === 0 ? b.x + b.width * parseFloat(v) / 100 : b.y + b.height * parseFloat(v) / 100;
    return Number(v);
  });
}

// ---------------- effects helpers: filters, morph, particles, letters ----------------
const NS = 'http://www.w3.org/2000/svg';
const hexRgb = h => { h = h.replace('#', ''); if (h.length === 3) h = h.split('').map(c => c + c).join('');
  return [0, 2, 4].map(i => parseInt(h.slice(i, i + 2), 16)); };
function ensureDefs(svg) { let d = svg.querySelector(':scope > defs');
  if (!d) { d = document.createElementNS(NS, 'defs'); svg.insertBefore(d, svg.firstChild); } return d; }
function mk(tag, attrs, parent) { const e = document.createElementNS(NS, tag);
  for (const [k, v] of Object.entries(attrs || {})) e.setAttribute(k, v); if (parent) parent.appendChild(e); return e; }
function buildFx(svg, L, uid) {   // one filter per layer: [boil: turbulence -> displacement] -> [blur]
  if (L.el.getAttribute('filter')) WARN.push(`layer '${L.id}': its own filter is replaced by film.py effects (boil/blur); move the filter to a parent <g>`);
  const f = mk('filter', { id: '__fx_' + uid, x: '-25%', y: '-25%', width: '150%', height: '150%', 'color-interpolation-filters': 'sRGB' }, ensureDefs(svg));
  let src = 'SourceGraphic';
  if (L.boil) {
    const b = L.boil;
    L.turb = mk('feTurbulence', { type: 'turbulence', baseFrequency: b.freq ?? 0.03, numOctaves: b.octaves ?? 1, seed: 1, result: 'boilN' }, f);
    L.disp = mk('feDisplacementMap', { in: src, in2: 'boilN', scale: b.scale ?? 2, xChannelSelector: 'R', yChannelSelector: 'G', result: 'boiled' }, f);
    src = 'boiled';
  }
  if (L.channels.blur || L.mblur) L.blurFe = mk('feGaussianBlur', { in: src, stdDeviation: 0 }, f);
  else if (src !== 'SourceGraphic') mk('feMerge', {}, f).appendChild(mk('feMergeNode', { in: src }));
  L.el.setAttribute('filter', `url(#${f.id})`);
}
let tmpSvg = null;
function samplePath(d, N) {
  if (!tmpSvg) { tmpSvg = mk('svg', { width: 0, height: 0, style: 'position:absolute;visibility:hidden' }); document.body.appendChild(tmpSvg); }
  const p = mk('path', { d }, tmpSvg), len = p.getTotalLength(), closed = /z\s*$/i.test(d.trim()), pts = [];
  for (let i = 0; i < N; i++) { const q = p.getPointAtLength(len * i / (closed ? N : N - 1)); pts.push([q.x, q.y]); }
  p.remove(); return { pts, closed };
}
function alignRing(ref, pts) {    // rotate (and maybe reverse) a closed ring so point i matches ref point i
  const N = pts.length; let best = null, bestCost = Infinity;
  for (const cand of [pts, pts.slice().reverse()]) for (let s = 0; s < N; s += 2) {
    let c = 0; for (let i = 0; i < N; i += 4) { const a = ref[i], b = cand[(i + s) % N]; c += (a[0] - b[0]) ** 2 + (a[1] - b[1]) ** 2; }
    if (c < bestCost) { bestCost = c; best = [cand, s]; }
  }
  const [cand, s] = best; return cand.map((_, i) => cand[(i + s) % N]);
}
function buildMorph(L, keys, find) {
  if (L.el.tagName.toLowerCase() !== 'path') { ERR.push(`morph: '${L.id}' must be a <path> (it is <${L.el.tagName}>)`); return null; }
  const orig = L.el.getAttribute('d'), N = 200, shapes = [];
  for (const k of keys) {
    let d = k.d;
    if (k.morph === '@self') d = orig;
    else if (k.morph) { const r = find(k.morph); if (!r) { ERR.push(`morph target '${k.morph}' not found`); return null; }
      d = r.getAttribute('d'); if (!d) { ERR.push(`morph target '${k.morph}' has no 'd' (use a <path>)`); return null; } }
    shapes.push(samplePath(d, N));
  }
  for (let i = 1; i < shapes.length; i++) if (shapes[i].closed && shapes[i - 1].closed) shapes[i].pts = alignRing(shapes[i - 1].pts, shapes[i].pts);
  return { ch: keys.map((k, i) => ({ t: k.t, v: i, f: easeFn(k.e) })), shapes };
}
function morphD(m, lt) {
  const r = sample(m.ch, lt);
  const toD = (pts, closed) => 'M' + pts.map(p => `${fx(p[0])} ${fx(p[1])}`).join('L') + (closed ? 'Z' : '');
  if ('v' in r) { const s = m.shapes[r.v]; return toD(s.pts, s.closed); }
  const A = m.shapes[r.a.v], B = m.shapes[r.b.v], e = r.e;
  return toD(A.pts.map((p, i) => [lerp(p[0], B.pts[i][0], e), lerp(p[1], B.pts[i][1], e)]), A.closed && B.closed);
}
const PARTICLE_KINDS = {
  rain:    { shape: 'line',   size: 18, speed: 900, dir: 1,  wind: 0.18, sway: 0,  color: 'rgba(220,230,255,.55)', width: 1.4 },
  snow:    { shape: 'circle', size: 3.2, speed: 70, dir: 1,  wind: 0.15, sway: 18, color: '#ffffff' },
  dust:    { shape: 'circle', size: 1.6, speed: 10, dir: 0,  wind: 0.5,  sway: 14, color: 'rgba(255,240,200,.75)', twinkle: true },
  embers:  { shape: 'circle', size: 2.2, speed: 90, dir: -1, wind: 0.1,  sway: 12, color: '#ffb347', twinkle: true },
  bubbles: { shape: 'ring',   size: 4.5, speed: 50, dir: -1, wind: 0,    sway: 6,  color: 'rgba(255,255,255,.7)' },
};
function buildParticles(g, lp, base) {
  const K = Object.assign({}, PARTICLE_KINDS[lp.kind || 'snow'] || (ERR.push(`particles: unknown kind '${lp.kind}' (rain, snow, dust, embers, bubbles)`), PARTICLE_KINDS.snow));
  for (const k of ['size', 'speed', 'wind', 'sway', 'color', 'width']) if (lp[k] != null) K[k] = lp[k];
  const [ax, ay, aw, ah] = lp.area || base, n = lp.count ?? 120, seed = (lp.seed ?? 1) * 7919, parts = [];
  for (let i = 0; i < n; i++) {
    const r = j => hash(seed + i * 31 + j), z = 0.4 + 0.6 * r(1);           // z: depth (far = small, slow, faint)
    const el = K.shape === 'line' ? mk('line', { stroke: K.color, 'stroke-width': (K.width || 1.4) * z, 'stroke-linecap': 'round' }, g)
             : mk('circle', K.shape === 'ring' ? { fill: 'none', stroke: K.color, 'stroke-width': 1 } : { fill: K.color }, g);
    parts.push({ el, x0: r(2), y0: r(3), z, sp: 0.7 + 0.6 * r(4), ph: r(5) * 6.283, per: 2.5 + 3 * r(6), tw: r(7) * 6.283 });
  }
  return { lp, K, parts, area: [ax, ay, aw, ah] };
}
function applyParticles(P, lt) {
  const { lp, K, parts, area: [ax, ay, aw, ah] } = P, env = envelope(Object.assign({ ramp: 0.6 }, lp), lt);
  const m = K.size * 4;
  for (const p of parts) {
    if (!env) { p.el.setAttribute('opacity', 0); continue; }
    const v = K.speed * p.sp * p.z, tt = lt + 1000;               // +1000 s: field is already "full" at t=0
    let y = K.dir ? ((p.y0 * (ah + 2 * m) + K.dir * v * tt) % (ah + 2 * m) + (ah + 2 * m)) % (ah + 2 * m) - m
                  : p.y0 * ah + Math.sin(tt / p.per + p.ph) * K.sway;
    let x = ((p.x0 * aw + K.wind * v * tt + (K.sway && K.dir ? Math.sin(2 * PI * tt / p.per + p.ph) * K.sway * p.z : 0)) % aw + aw) % aw;
    if (!K.dir) x = ((p.x0 * aw + K.wind * 6 * tt * p.sp + Math.cos(tt / p.per + p.ph) * K.sway) % aw + aw) % aw;
    x += ax; y += ay;
    let a = (0.45 + 0.55 * p.z) * env;
    if (K.twinkle) a *= 0.55 + 0.45 * Math.sin(lt * 3 * p.sp + p.tw);
    p.el.setAttribute('opacity', fx(a));
    if (K.shape === 'line') {
      const L2 = K.size * p.z, dx = K.wind * L2, dy = L2;
      p.el.setAttribute('x1', fx(x)); p.el.setAttribute('y1', fx(y)); p.el.setAttribute('x2', fx(x - dx)); p.el.setAttribute('y2', fx(y - dy));
    } else { p.el.setAttribute('cx', fx(x)); p.el.setAttribute('cy', fx(y)); p.el.setAttribute('r', fx(K.size * p.z)); }
  }
}
function buildLetters(el, lp) {
  const g = mk('g', {}); el.parentNode.insertBefore(g, el.nextSibling);
  for (const a of [...el.attributes]) if (!['id', 'x', 'y', 'dx', 'dy', 'text-anchor', 'opacity'].includes(a.name)) g.setAttribute(a.name, a.value);
  const text = el.textContent, n = el.getNumberOfChars(), toks = [];
  if (lp.by === 'word') { const re = /\S+/g; let m; while ((m = re.exec(text))) toks.push([m.index, m[0]]); }
  else for (let i = 0; i < text.length; i++) if (text[i].trim()) toks.push([i, text[i]]);
  const tl = el.transform && el.transform.baseVal.consolidate(), inv = tl ? tl.matrix.inverse() : null;
  const items = toks.filter(([i]) => i < n).map(([i, s]) => {
    let q = el.getStartPositionOfChar(i);
    const e2 = mk('text', { x: fx(q.x), y: fx(q.y) }, g); e2.textContent = s;
    let b; try { b = e2.getBBox(); } catch (x) { b = { x: q.x, y: q.y, width: 0, height: 0 }; }
    return { e: e2, cx: b.x + b.width / 2, cy: b.y + b.height / 2 };
  });
  el.style.display = 'none';
  return { lp, items, ease: easeFn(lp.ease || 'easeOutCubic') };
}
function applyLetters(Lt, lt) {
  const { lp, items, ease } = Lt, from = lp.from || { y: 24, opacity: 0 }, to = lp.to || from;
  const st = lp.stagger ?? 0.04, du = lp.duration ?? 0.5, t0 = lp.t0 ?? 0;
  items.forEach((it, i) => {
    let src = from, u = ease(Math.max(0, Math.min(1, (lt - t0 - i * st) / du)));   // u: 0 = from, 1 = rest
    if (lp.t1 != null && lt > lp.t1) { src = to; u = 1 - ease(Math.max(0, Math.min(1, (lt - lp.t1 - i * st) / du))); }
    const k = 1 - u, sc = lerp(src.scale ?? 1, 1, u);
    it.e.setAttribute('opacity', fx(lerp(src.opacity ?? 1, 1, u)));
    it.e.setAttribute('transform', `translate(${fx((src.x || 0) * k)} ${fx((src.y || 0) * k)}) translate(${fx(it.cx)} ${fx(it.cy)}) ` +
      `rotate(${fx((src.rotate || 0) * k)}) scale(${fx(sc)}) translate(${fx(-it.cx)} ${fx(-it.cy)})`);
  });
}

// ---------------- build scenes ----------------
const stage = document.getElementById('stage');
const scenes = S.scenes.map(sc => {
  const div = document.getElementById('scene-' + sc.index);
  const svg = div.querySelector('svg');
  svg.setAttribute('preserveAspectRatio', sc.fit === 'contain' ? 'xMidYMid meet' : sc.fit === 'stretch' ? 'none' : 'xMidYMid slice');
  if (!svg.getAttribute('viewBox')) svg.setAttribute('viewBox', sc.base.join(' '));
  const find = id => div.querySelector(`[id="${CSS.escape(sc.prefix + id)}"]`);
  const missing = new Set();
  const layers = {};
  const layer = id => {
    if (layers[id]) return layers[id];
    const el = find(id);
    if (!el) { missing.add(id); return null; }
    return layers[id] = { id, el, orig: el.getAttribute('transform') || '', origOpacity: el.hasAttribute('opacity') ? +el.getAttribute('opacity') : 1,
                          pivot: null, channels: {}, loops: [], parallax: null, geom: null, attrs: [] };
  };
  for (const [id, tr] of Object.entries(sc.tracks)) {
    const L = layer(id); if (!L) continue;
    L.pivot = resolvePivot(L.el, tr.pivot);
    for (const [prop, keys] of Object.entries(tr.channels)) L.channels[prop] = keys.map(k => ({ t: k.t, v: k.v, f: easeFn(k.e) }));
    L.attrs = Object.entries(tr.attrs || {}).map(([name, keys]) => ({ name, color: typeof keys[0].v === 'string',
      ch: keys.map(k => ({ t: k.t, v: typeof k.v === 'string' ? hexRgb(k.v) : k.v, f: easeFn(k.e) })) }));
    L.mblur = tr.motionBlur || 0; L.stepFps = tr.stepFps || 0;
    if (tr.morph && tr.morph.length) L.morph = buildMorph(L, tr.morph, find);
    if (tr.path) { const r = find(tr.path); if (!r) missing.add(tr.path);
      else if (!r.getTotalLength) ERR.push(`path '${tr.path}' is not a geometry element`);
      else L.route = { el: r, len: r.getTotalLength(), auto: tr.autoRotate, off: tr.rotateOffset || 0 }; }
    if (L.channels.draw) {
      const sel = 'path,line,polyline,polygon,circle,ellipse,rect';
      const g = L.el.matches(sel) ? [L.el] : [...L.el.querySelectorAll(sel)];
      L.geom = g.map(e => { let len = 0; try { len = e.getTotalLength(); } catch (x) {}
        const pl = parseFloat(e.getAttribute('pathLength')); if (pl > 0) len = pl;   // dash units follow pathLength
        return { e, len }; });
    }
  }
  for (const [id, p] of Object.entries(sc.parallax)) { const L = layer(id); if (L) { L.parallax = +p; if (!L.pivot) L.pivot = resolvePivot(L.el, null); } }
  const camLoops = [], particles = [], letters = [];
  for (const lp of sc.loops) {
    if (!lp.type) { ERR.push(`loop without 'type': ${JSON.stringify(lp)}`); continue; }
    if (lp.layer === '@camera') { camLoops.push(lp); continue; }
    if (lp.type === 'talk') continue;
    if (lp.type === 'particles') {
      let g = find(lp.layer || '__particles');
      if (!g) { g = mk('g', { id: sc.prefix + (lp.layer || '__particles'), 'pointer-events': 'none' });
        const under = lp.under && find(lp.under); if (under) under.parentNode.insertBefore(g, under); else svg.appendChild(g); }
      particles.push(buildParticles(g, lp, sc.base)); continue;
    }
    if (lp.type === 'letters') { const el = find(lp.layer); if (!el) { missing.add(lp.layer); continue; }
      if (!el.getStartPositionOfChar) { ERR.push(`letters: '${lp.layer}' must be a <text> element`); continue; }
      letters.push(buildLetters(el, lp)); continue; }
    if (lp.type === 'boil') { const L = layer(lp.layer); if (L) L.boil = lp; continue; }
    const L = layer(lp.layer); if (!L) continue;
    if (!L.pivot) L.pivot = resolvePivot(L.el, null);
    if (lp.type === 'blink') { const b = bboxParent(L.el); lp._c = lp.pivot ? resolvePivot(L.el, lp.pivot) : [b.x + b.width / 2, b.y + b.height / 2]; }
    L.loops.push(lp);
  }
  for (const L of Object.values(layers)) if (L.boil || L.channels.blur || L.mblur) buildFx(svg, L, (sc.prefix + L.id).replace(/[^\w-]/g, '_'));
  // switch groups: show exactly one child (replacement animation: mouths, hands, eyes...)
  const switches = [];
  const addSwitch = (gid, getShow) => {
    const g = find(gid); if (!g) { missing.add(gid); return; }
    const kids = [...g.children].filter(k => k.id);
    switches.push({ kids, getShow, prefix: sc.prefix });
  };
  for (const [gid, keys] of Object.entries(sc.switches)) {
    addSwitch(gid, lt => { let s = keys[0].show; for (const k of keys) if (k.t <= lt) s = k.show; return s; });
  }
  for (const lp of sc.loops.filter(l => l.type === 'talk')) {
    const shapes = lp.shapes || [], rate = lp.rate || 10, rest = lp.rest || shapes[shapes.length - 1];
    const iv = lp.intervals || [[lp.t0 ?? 0, lp.t1 ?? 1e9]];
    const pick = n => Math.floor(hash(n + 7) * shapes.length);
    addSwitch(lp.layer, lt => {
      if (!iv.some(([a, b]) => lt >= a && lt < b)) return rest;
      const n = Math.floor(lt * rate); let p = pick(n); if (p === pick(n - 1)) p = (p + 1) % shapes.length;
      return shapes[p];
    });
  }
  // lip-sync from alignment: open layer visible while speaking a vowel, closed otherwise.
  // Clear static opacity="0" on speech mouth layers so display toggling actually reveals them.
  const clearHiddenOpacity = e => { if (e && (e.getAttribute('opacity') === '0' || e.style.opacity === '0')) { e.removeAttribute('opacity'); e.style.opacity = ''; } };
  const lips = sc.lipsync.map(ls => {
    const o = find(ls.open); if (!o) missing.add(ls.open); else clearHiddenOpacity(o);
    const c = ls.closed ? find(ls.closed) : null; if (ls.closed && !c) missing.add(ls.closed);
    return { o, c, iv: ls.intervals };
  }).filter(l => l.o);
  const visMap = new Map();
  for (const v of (sc.visemes || [])) {
    const key = v.ids.join('|');
    if (visMap.has(key)) { visMap.get(key).segs.push(...v.segs); continue; }
    const els = {}; for (const id of v.ids) { const e = find(id); if (!e) missing.add(id); else { clearHiddenOpacity(e); els[id] = e; } }
    const jawEl = v.jaw && !layers[v.jaw] ? find(v.jaw) : null;
    const mstEl = v.moustache && !layers[v.moustache] ? find(v.moustache) : null;
    visMap.set(key, {
      els, rest: v.rest, segs: v.segs.slice(),
      jaw: jawEl ? { el: jawEl, orig: jawEl.getAttribute('transform') || '', amp: v.jawAmp ?? 2.5 } : null,
      mst: mstEl ? { el: mstEl, orig: mstEl.getAttribute('transform') || '', amp: v.moustacheAmp ?? 1.2 } : null,
    });
  }
  const visemes = [...visMap.values()];
  for (const v of visemes) v.segs.sort((a, b) => a[0] - b[0]);
  // merge lip-sync entries that drive the same layer
  const lipMap = new Map();
  for (const l of lips) { const k = l.o; if (lipMap.has(k)) lipMap.get(k).iv.push(...l.iv); else lipMap.set(k, l); }

  if (missing.size) ERR.push(`scene ${sc.index} (${sc.name}): id(s) not found in SVG: ${[...missing].join(', ')}. ` +
                             `Available ids: ${sc.ids.join(', ')}`);
  const cam = sc.cam.map(k => ({ t: k.t, v: k.v, f: easeFn(k.e) }));
  return { sc, div, svg, layers: Object.values(layers), switches, lips: [...lipMap.values()], visemes, cam, camLoops, particles, letters,
           trEase: easeFn(sc.transition.ease), anims: [] };
});
// Pre-existing SMIL / CSS animations inside the SVGs are frozen and driven by our clock.
for (const s of scenes) { try { s.svg.pauseAnimations(); } catch (e) {} }
for (const a of document.getAnimations()) {
  a.pause();
  const tgt = a.effect && a.effect.target; const div = tgt && tgt.closest && tgt.closest('.scene');
  const s = scenes.find(x => x.div === div); if (s) s.anims.push(a);
}

// ---------------- overlays: subtitles, titles, fade ----------------
const sstyle = Object.assign({ size: 0.045, color: '#fff', bg: 'rgba(0,0,0,.55)', bottom: 0.07, font: '', speakerColor: '#ffd166' }, S.subtitleStyle || {});
const subBox = document.getElementById('subs');
subBox.style.bottom = (sstyle.bottom * H) + 'px';
if (S.letterbox) {                 // cinemascope bars inside the frame; subtitles sit just above the lower bar
  const bh = Math.max(0, (H - W / S.letterbox.ratio) / 2), stage = document.getElementById('stage');
  for (const side of ['top', 'bottom']) {
    const d = document.createElement('div');
    d.style.cssText = `position:absolute;left:0;right:0;${side}:0;height:${bh}px;background:${S.letterbox.color};z-index:100048;pointer-events:none`;
    stage.appendChild(d);
  }
  subBox.style.bottom = Math.max(sstyle.bottom * H, bh + 0.02 * H) + 'px';
}
const subs = S.subtitles.map(s => {
  const d = document.createElement('div'); d.className = 'sub';
  d.style.fontSize = (sstyle.size * H) + 'px'; d.style.color = sstyle.color; d.style.background = sstyle.bg;
  if (sstyle.font) d.style.fontFamily = sstyle.font;
  if (s.speaker) { const b = document.createElement('b'); b.textContent = s.speaker + ': '; b.style.color = sstyle.speakerColor; d.appendChild(b); }
  d.appendChild(document.createTextNode(s.text)); subBox.appendChild(d); return { s, d };
});
const titles = S.titles.map(t => {
  const d = document.createElement('div'); d.className = 'title pos-' + (t.pos || 'center');
  const size = (t.size || 0.09) * (t.size > 2 ? 1 / H : 1) * H;   // size: fraction of H (or px if > 2)
  d.style.fontSize = size + 'px'; d.style.color = t.color || '#fff';
  if (t.font) d.style.fontFamily = t.font;
  if (t.bg) { d.style.background = t.bg; d.style.padding = '.2em .6em'; d.style.borderRadius = '.2em'; }
  const m = document.createElement('div'); m.textContent = t.text || ''; d.appendChild(m);
  if (t.sub) { const s2 = document.createElement('div'); s2.className = 'tsub'; s2.textContent = t.sub; d.appendChild(s2); }
  stage.appendChild(d); return { t, d };
});
const veil = document.getElementById('veil');

function fadeAlpha(t, t0, t1, d) { if (t < t0 || t > t1) return 0; if (!d) return 1; return Math.max(0, Math.min(1, (t - t0) / d, (t1 - t) / d)); }

// ---------------- per-scene frame ----------------
function applyScene(s, lt) {
  const sc = s.sc;
  // camera
  let cam = s.cam.length ? sampleCam(s.cam, lt) : sc.cam0.slice();
  for (const lp of s.camLoops) { const o = loopValue(lp, lt); cam[0] += o.x || 0; cam[1] += o.y || 0; if (o.zoom) { cam[2] /= (1 + o.zoom); cam[3] /= (1 + o.zoom); } }
  if (s.cam.length || s.camLoops.length) s.svg.setAttribute('viewBox', `${fx(cam[0] - cam[2] / 2)} ${fx(cam[1] - cam[3] / 2)} ${fx(cam[2])} ${fx(cam[3])}`);
  const c0 = sc.cam0;
  const layerT = L => { const f = L.stepFps || sc.stepFps; return f ? Math.floor(lt * f + 1e-6) / f : lt; };
  const ltReal = lt;
  for (const L of s.layers) {
    lt = layerT(L);
    const st = { x: 0, y: 0, rotate: 0, scaleX: 1, scaleY: 1, skewX: 0, skewY: 0, opacity: null, draw: null, blur: null, progress: 0 };
    for (const [p, ch] of Object.entries(L.channels)) st[p] = sampleNum(ch, lt);
    let blink = 1;
    for (const lp of L.loops) {
      if (lp.type === 'blink') { blink *= 1 - 0.92 * blinkAmount(lp, lt); continue; }
      const o = loopValue(lp, lt);
      for (const [p, v] of Object.entries(o)) st[p] = (p === 'opacity' && st.opacity == null ? 1 : st[p]) + v;
    }
    let tr = '';
    if (L.parallax != null && L.parallax !== 1) {        // multiplane: see docs (effective camera per depth)
      const p = L.parallax, k = Math.pow(cam[2] / c0[2], 1 - p);
      const cpx = c0[0] + p * (cam[0] - c0[0]), cpy = c0[1] + p * (cam[1] - c0[1]);
      tr += `translate(${fx(cam[0])} ${fx(cam[1])}) scale(${fx(k)}) translate(${fx(-cpx)} ${fx(-cpy)}) `;
    }
    const [px, py] = L.pivot || [0, 0];
    if (L.route) {                                       // motion path: pivot rides the route, optional auto-rotate
      const R = L.route, u = Math.max(0, Math.min(1, st.progress)), par = L.el.parentNode;
      let M = null; try { M = par.getCTM().inverse().multiply(R.el.getCTM()); } catch (e) {}
      const at = v => { const q = R.el.getPointAtLength(R.len * v); return M ? [M.a * q.x + M.c * q.y + M.e, M.b * q.x + M.d * q.y + M.f] : [q.x, q.y]; };
      const p0 = at(u);
      tr += `translate(${fx(p0[0] - px)} ${fx(p0[1] - py)}) `;
      if (R.auto) { const a = at(Math.max(0, u - .002)), b = at(Math.min(1, u + .002));
        tr += `translate(${fx(px)} ${fx(py)}) rotate(${fx(Math.atan2(b[1] - a[1], b[0] - a[0]) * 180 / PI + R.off)}) translate(${fx(-px)} ${fx(-py)}) `; }
    }
    if (st.x || st.y) tr += `translate(${fx(st.x)} ${fx(st.y)}) `;
    if (st.rotate || st.scaleX !== 1 || st.scaleY !== 1 || st.skewX || st.skewY) {
      tr += `translate(${fx(px)} ${fx(py)}) rotate(${fx(st.rotate)}) `;
      if (st.skewX) tr += `skewX(${fx(st.skewX)}) `; if (st.skewY) tr += `skewY(${fx(st.skewY)}) `;
      tr += `scale(${fx(st.scaleX)} ${fx(st.scaleY)}) translate(${fx(-px)} ${fx(-py)}) `;
    }
    if (blink !== 1) { const [bx, by] = L.loops.find(l => l.type === 'blink')._c; tr += `translate(${fx(bx)} ${fx(by)}) scale(1 ${fx(blink)}) translate(${fx(-bx)} ${fx(-by)}) `; }
    tr += L.orig;
    if (tr.trim()) L.el.setAttribute('transform', tr.trim()); else L.el.removeAttribute('transform');
    if (st.opacity != null) L.el.setAttribute('opacity', fx(Math.max(0, Math.min(1, st.opacity * L.origOpacity))));
    for (const A of L.attrs) {
      const r = sample(A.ch, lt); let v;
      if ('v' in r) v = r.v; else v = A.color ? r.a.v.map((c, i) => lerp(c, r.b.v[i], r.e)) : lerp(r.a.v, r.b.v, r.e);
      L.el.setAttribute(A.name, A.color ? `rgb(${v.map(c => Math.round(c)).join(',')})` : fx(v));
    }
    if (L.morph) L.el.setAttribute('d', morphD(L.morph, lt));
    if (L.blurFe) {
      let bx = Math.max(0, st.blur || 0), by = bx;
      if (L.mblur) {                                   // directional blur from per-frame velocity of x/y
        const dt = 1 / S.fps, prev = p => L.channels[p] ? sampleNum(L.channels[p], lt - dt) : 0;
        bx += Math.min(60, Math.abs(st.x - prev('x')) * L.mblur); by += Math.min(60, Math.abs(st.y - prev('y')) * L.mblur);
      }
      L.blurFe.setAttribute('stdDeviation', `${fx(bx)} ${fx(by)}`);
    }
    if (L.turb) { const b = L.boil, on = lt >= (b.t0 ?? -1e9) && lt <= (b.t1 ?? 1e9);
      L.turb.setAttribute('seed', 1 + (Math.floor(lt * (b.fps ?? 12)) % 997) + (b.seed || 0));
      L.disp.setAttribute('scale', on ? (b.scale ?? 2) : 0); }
    if (L.geom && st.draw != null) for (const g of L.geom) {
      g.e.style.strokeDasharray = `${g.len} ${g.len}`; g.e.style.strokeDashoffset = fx(g.len * (1 - Math.max(0, Math.min(1, st.draw))));
    }
  }
  lt = ltReal;
  for (const P of s.particles) applyParticles(P, lt);
  for (const Lt of s.letters) applyLetters(Lt, lt);
  for (const sw of s.switches) { const show = sw.getShow(lt); for (const k of sw.kids) k.style.display = (k.id === sw.prefix + show) ? '' : 'none'; }
  for (const v of s.visemes) {
    let id = v.rest, op = 0, prevOp = 0, u = 1;
    const segs = v.segs;
    for (let idx = 0; idx < segs.length; idx++) {
      const sg = segs[idx];
      if (lt >= sg[0] && lt < sg[1]) {
        id = sg[2]; op = sg[3] ?? (id === v.rest ? 0 : 0.6);
        prevOp = idx > 0 && segs[idx - 1][1] >= sg[0] - 1e-4 ? (segs[idx - 1][3] ?? 0) : 0;
        u = Math.max(0, Math.min(1, (lt - sg[0]) / 0.05));
        break;
      }
    }
    if (id === v.rest && segs.length) {
      let last = -1;
      for (let idx = 0; idx < segs.length; idx++) if (segs[idx][1] <= lt) last = idx;
      if (last >= 0) { prevOp = segs[last][3] ?? 0; u = Math.max(0, Math.min(1, (lt - segs[last][1]) / 0.06)); }
    }
    for (const [k, e] of Object.entries(v.els)) e.style.display = (k === id) ? '' : 'none';
    const smoothOp = prevOp + (op - prevOp) * EASE.easeOutCubic(u);
    if (v.jaw) {
      const dy = smoothOp * v.jaw.amp;
      const tr = (dy > 0.01 ? `translate(0 ${fx(dy)}) ` : '') + v.jaw.orig;
      if (tr.trim()) v.jaw.el.setAttribute('transform', tr.trim()); else v.jaw.el.removeAttribute('transform');
    }
    if (v.mst) {
      const dy = -smoothOp * v.mst.amp;
      const tr = (Math.abs(dy) > 0.01 ? `translate(0 ${fx(dy)}) ` : '') + v.mst.orig;
      if (tr.trim()) v.mst.el.setAttribute('transform', tr.trim()); else v.mst.el.removeAttribute('transform');
    }
  }
  for (const l of s.lips) {
    const on = l.iv.some(([a, b]) => lt >= a && lt < b);
    l.o.style.display = on ? '' : 'none'; if (l.c) l.c.style.display = on ? 'none' : '';
  }
  try { s.svg.setCurrentTime(Math.max(0, lt)); } catch (e) {}
  for (const a of s.anims) a.currentTime = Math.max(0, lt) * 1000;
}

function envelope(lp, lt) {       // loops ramp in/out (no pops): ramp seconds at both ends of [t0, t1]
  const t0 = lp.t0 ?? 0, t1 = lp.t1 ?? 1e9, r = lp.ramp ?? 0.3;
  if (lt < t0 || lt > t1) return 0;
  let e = r > 0 ? Math.min(1, (lt - t0) / r, (t1 - lt) / r) : 1;
  if (lp.decay) e *= Math.max(0, 1 - (lt - t0) / Math.max(1e-6, (t1 - t0)));
  return EASE.easeInOutSine(Math.max(0, e));
}
function loopValue(lp, lt) {
  const env = envelope(lp, lt); if (!env) return {};
  if (lp.type === 'oscillate' || lp.type === 'wave' || lp.type === 'sway' || lp.type === 'bob') {
    const prop = lp.prop || (lp.type === 'bob' ? 'y' : 'rotate'), per = lp.period || 1, amp = lp.amp ?? 5;
    const w = Math.sin(2 * PI * ((lt - (lp.t0 ?? 0)) / per + (lp.phase || 0)));
    return { [prop]: env * (amp * (lp.abs ? Math.abs(w) : w) + (lp.bias || 0)) };
  }
  if (lp.type === 'shake') {
    const a = (lp.amp ?? 6) * env, f = lp.freq ?? 9, t = lt;
    return { x: a * (.6 * Math.sin(2 * PI * f * t + 1.3) + .4 * Math.sin(2 * PI * f * 2.31 * t + .7)),
             y: a * (.6 * Math.sin(2 * PI * f * 1.17 * t + 2.1) + .4 * Math.sin(2 * PI * f * 2.73 * t + .2)) };
  }
  ERR.push(`unknown loop type '${lp.type}'`); lp.type = '_bad'; return {};
}
function blinkAmount(lp, lt) {     // 0 = open, 1 = closed. Fast close (40%), slower open (60%).
  const d = lp.duration ?? 0.16; let times = lp.times;
  if (!times) {
    const every = lp.every ?? 3.5, off = lp.offset ?? 0.6, jit = lp.jitter ?? 0.25;
    const k = Math.floor((lt - off) / every); times = [];
    for (let i = k - 1; i <= k + 1; i++) if (i >= 0) times.push(off + i * every + (hash(i + 101) - .5) * jit * every);
  }
  let c = 0;
  for (const tb of times) { const u = (lt - tb) / d; if (u >= 0 && u <= 1) c = Math.max(c, u < .4 ? EASE.easeOutQuad(u / .4) : 1 - EASE.easeInOutQuad((u - .4) / .6)); }
  if (lp.t0 != null && lt < lp.t0) return 0; if (lp.t1 != null && lt > lp.t1) return 0;
  return c;
}

// ---------------- global frame ----------------
window.applyFrame = function (t) {
  let veilA = 0, veilC = S.fade.color;
  const n = scenes.length;
  for (let i = 0; i < n; i++) {
    const s = scenes[i], sc = s.sc;
    const active = t >= sc.start && (t < sc.end || (i === n - 1 && t <= sc.end + 1e-6) || (i === n - 1 && t >= sc.end));
    s.div.style.opacity = ''; s.div.style.clipPath = ''; s.div.style.transform = ''; s.div.style.filter = '';
    if (!active) { s.div.style.visibility = 'hidden'; continue; }
    s.div.style.visibility = 'visible';
    applyScene(s, t - sc.start);
    const tr = sc.transition, lt = t - sc.start;
    if (tr.duration > 0 && lt < tr.duration && i > 0) {
      const p = s.trEase(Math.max(0, lt / tr.duration));
      switch (tr.type) {
        case 'crossfade': case 'dissolve': s.div.style.opacity = p; break;
        case 'wipe-left': s.div.style.clipPath = `inset(0 0 0 ${(1 - p) * 100}%)`; break;
        case 'wipe-right': s.div.style.clipPath = `inset(0 ${(1 - p) * 100}% 0 0)`; break;
        case 'wipe-up': s.div.style.clipPath = `inset(${(1 - p) * 100}% 0 0 0)`; break;
        case 'wipe-down': s.div.style.clipPath = `inset(0 0 ${(1 - p) * 100}% 0)`; break;
        case 'iris': s.div.style.clipPath = `circle(${p * 71}% at 50% 50%)`; break;
        case 'whip-left': case 'whip-right': {
          const dir = tr.type === 'whip-left' ? 1 : -1, bl = Math.sin(PI * p) * 0.06 * W;
          s.div.style.transform = `translateX(${dir * (1 - p) * 100}%)`; s.div.style.filter = `blur(${fx(bl)}px)`;
          const o = scenes[i - 1].div; o.style.transform = `translateX(${-dir * p * 100}%)`; o.style.filter = `blur(${fx(bl)}px)`; break; }
        case 'slide-left': s.div.style.transform = `translateX(${(1 - p) * 100}%)`;
          scenes[i - 1].div.style.transform = `translateX(${-p * 100}%)`; break;
        case 'slide-right': s.div.style.transform = `translateX(${-(1 - p) * 100}%)`;
          scenes[i - 1].div.style.transform = `translateX(${p * 100}%)`; break;
      }
    }
  }
  // dip-to-colour transitions (no overlap): previous scene darkens, next one brightens
  for (let i = 1; i < n; i++) {
    const tr = scenes[i].sc.transition; if (!['fade', 'fadeblack', 'dip', 'fadewhite'].includes(tr.type) || !tr.duration) continue;
    const b = scenes[i].sc.start, h = tr.duration / 2;
    if (t >= b - h && t < b + h) { const a = 1 - Math.abs(t - b) / h; if (a > veilA) { veilA = a; veilC = tr.color; } }
  }
  const F = S.fade;
  if (F.in && t < F.in) { const a = 1 - t / F.in; if (a > veilA) { veilA = a; veilC = F.color; } }
  if (F.out && t > S.duration - F.out) { const a = Math.min(1, (t - (S.duration - F.out)) / F.out); if (a > veilA) { veilA = a; veilC = F.color; } }
  veil.style.background = veilC; veil.style.opacity = veilA;
  for (const { s, d } of subs) { const a = fadeAlpha(t, s.t0, s.t1, s.fade ?? 0.12); d.style.display = a > 0 ? 'inline-block' : 'none'; d.style.opacity = a; }
  for (const { t: ti, d } of titles) {
    const fd = ti.fade ?? 0.4, a = fadeAlpha(t, ti.t0, ti.t1, fd);
    d.style.display = a > 0 ? 'block' : 'none'; d.style.opacity = a;
    const rise = (1 - EASE.easeOutCubic(Math.min(1, Math.max(0, (t - ti.t0) / Math.max(fd, 1e-6))))) * (ti.rise ?? 0.03) * H;
    d.style.setProperty('--rise', rise + 'px');
  }
  return true;
};
window.__init = { errors: ERR, warnings: WARN };
window.__filmEase = easeFn;   // shared with film3d.py's 3D runtime (same easing names)
})();
"""

PAGE_HTML = """<!DOCTYPE html><html><head><meta charset="utf-8"><style>
html,body{margin:0;padding:0;background:#000;overflow:hidden}
#stage{position:relative;width:%(W)dpx;height:%(H)dpx;overflow:hidden;background:%(BG)s;isolation:isolate;
  font-family:"Segoe UI","Noto Sans","DejaVu Sans","Helvetica Neue",Arial,sans-serif}
.scene{position:absolute;inset:0;visibility:hidden;overflow:hidden}
.scene>svg{position:absolute;inset:0;width:100%%;height:100%%;display:block}
#veil{position:absolute;inset:0;opacity:0;pointer-events:none;z-index:100050}
#subs{position:absolute;left:0;right:0;text-align:center;z-index:100040}
.sub{display:none;max-width:80%%;padding:.22em .6em;border-radius:.3em;line-height:1.3;white-space:pre-line;
  text-shadow:0 1px 2px rgba(0,0,0,.6)}
.title{position:absolute;z-index:100045;text-align:center;font-weight:700;display:none;line-height:1.15;
  text-shadow:0 2px 10px rgba(0,0,0,.55);white-space:pre-line;--rise:0px}
.title .tsub{font-size:.42em;font-weight:400;margin-top:.35em;opacity:.9}
.pos-center{left:50%%;top:50%%;transform:translate(-50%%,calc(-50%% + var(--rise)))}
.pos-top{left:50%%;top:10%%;transform:translate(-50%%,var(--rise))}
.pos-bottom{left:50%%;bottom:12%%;transform:translate(-50%%,var(--rise))}
.pos-lower-third{left:6%%;bottom:16%%;text-align:left;transform:translateY(var(--rise))}
</style></head><body><div id="stage">%(SCENES)s<div id="subs"></div><div id="veil"></div></div>
<script>window.__SPEC__ = %(SPEC)s;</script><script>%(JS)s</script></body></html>"""


def build_html(norm: dict) -> str:
    W, H = norm["size"]
    # scene z-index = index + 1 (later shots stack on earlier ones during transitions); the overlays
    # (#subs, .title, letterbox, #veil) sit at 100040+ so they stay on top in films of any length.
    scenes_html = "".join(
        f'<div class="scene" id="scene-{s["index"]}" style="background:{s["background"]};z-index:{s["index"] + 1}">{s["svg"]}</div>'
        for s in norm["scenes"]) + pooled_images_html()
    page_spec = dict(norm)
    page_spec["scenes"] = [{k: v for k, v in s.items() if k != "svg"} for s in norm["scenes"]]
    page_spec.pop("clips", None)
    page_spec.pop("music", None)
    spec_json = json.dumps(page_spec, ensure_ascii=False).replace("</", "<\\/")
    return PAGE_HTML % {"W": W, "H": H, "BG": norm["background"], "SCENES": scenes_html,
                        "SPEC": spec_json, "JS": RUNTIME_JS}


PLAYER_CSS = """<style>
html,body{background:#111;height:100%%;display:flex;align-items:center;justify-content:center}
#stage{transform-origin:center center;cursor:pointer;flex:none}
#pl-bar{position:fixed;left:0;right:0;bottom:0;display:flex;gap:10px;align-items:center;padding:8px 14px;
  background:rgba(0,0,0,.6);color:#eee;font:13px system-ui,sans-serif;z-index:100099}
#pl-bar button{background:none;border:0;color:#fff;font-size:18px;cursor:pointer;width:28px}
#pl-seek{flex:1}
#pl-big{position:fixed;inset:0;display:flex;align-items:center;justify-content:center;font-size:72px;color:#fff;
  text-shadow:0 2px 12px #000;pointer-events:none;z-index:100098}
</style>"""

PLAYER_JS = r"""
(() => {
const S = window.__SPEC__, A = window.__AUDIO__ || [], stage = document.getElementById('stage');
const [W, H] = S.size, D = S.duration;
const bar = document.createElement('div'); bar.id = 'pl-bar';
bar.innerHTML = '<button id="pl-play">▶</button><input id="pl-seek" type="range" min="0" step="0.01"><span id="pl-time"></span>';
document.body.appendChild(bar);
const big = document.createElement('div'); big.id = 'pl-big'; big.textContent = '▶'; document.body.appendChild(big);
const btn = document.getElementById('pl-play'), seek = document.getElementById('pl-seek'), lab = document.getElementById('pl-time');
seek.max = D;
const fit = () => { const k = Math.min(innerWidth / W, (innerHeight - 44) / H); stage.style.transform = `scale(${k})`; };
addEventListener('resize', fit); fit();
const tracks = A.map(a => { const e = new Audio(a.src); e.preload = 'auto'; e.volume = Math.min(1, a.volume ?? 1); e.loop = !!a.loop; return { a, e, on: false }; });
window.__audio = () => tracks.map(T => ({ src: T.a.src.split('/').pop(), on: T.on, vol: +T.e.volume.toFixed(3), at: +T.e.currentTime.toFixed(2) }));
let playing = false, t0 = 0, tp = 0;
const now = () => playing ? (performance.now() - t0) / 1000 : tp;
const fmt = s => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, '0')}`;
function syncAudio(t, force) {
  for (const T of tracks) {
    const a = T.a, end = a.duration ? a.t + a.duration : Infinity, want = playing && t >= a.t && t < end;
    if (want && (!T.on || force)) { try { T.e.currentTime = (a.from || 0) + (t - a.t); } catch (e) {} T.e.play().catch(() => {}); T.on = true; }
    else if (!want && T.on) { T.e.pause(); T.on = false; }
    const dk = a.duck;
    if (dk && dk.iv.length) {          // same ramp as the MP4 mix: 1 outside, gain inside, linear ramps
      let dip = 0; for (const [p, q] of dk.iv) dip = Math.max(dip, Math.min(1, Math.max(0, Math.min((t - p + dk.ramp) / dk.ramp, (q + dk.ramp - t) / dk.ramp))));
      T.e.volume = Math.min(1, a.volume ?? 1) * (1 - (1 - dk.gain) * dip);
    }
  }
}
function setPlaying(v) {
  if (v === playing) return; const t = now(); playing = v;
  if (v) { t0 = performance.now() - (t >= D ? 0 : t) * 1000; } else tp = t;
  btn.textContent = playing ? '❚❚' : '▶'; big.style.display = playing ? 'none' : 'flex'; syncAudio(now(), true);
}
let tick = function () {
  let t = now(); if (t >= D && playing) { setPlaying(false); tp = D; t = D; }
  applyFrame(Math.min(t, D)); seek.value = t; lab.textContent = `${fmt(t)} / ${fmt(D)}`;
  if (playing) syncAudio(t, false); requestAnimationFrame(() => tick());
};
stage.addEventListener('click', () => setPlaying(!playing)); btn.addEventListener('click', () => setPlaying(!playing));
addEventListener('keydown', e => { if (e.code === 'Space') { e.preventDefault(); setPlaying(!playing); } });
seek.addEventListener('input', () => { const v = +seek.value; if (playing) t0 = performance.now() - v * 1000; else tp = v; syncAudio(v, true); });
const P = window.__PLAYER__ || {};
if (P.scroll || S.interactive) {                       // replace the timeline player with another driver
  bar.style.display = 'none'; big.style.display = 'none'; playing = false;
  tick = function () {};                               // stop the linear player loop
}
if (P.scroll) {                                        // scroll-driven: page scroll position = film time
  document.documentElement.style.cssText = 'height:auto;overflow-y:auto'; document.body.style.cssText = `height:${Math.max(2, D * (P.pxPerSec || 300) / innerHeight + 1) * 100}vh;display:block;margin:0;background:#111;overflow:visible`;
  stage.style.position = 'fixed'; stage.style.left = '50%'; stage.style.top = '50%';
  const fit2 = () => { const k = Math.min(innerWidth / W, innerHeight / H); stage.style.transform = `translate(-50%,-50%) scale(${k})`; };
  addEventListener('resize', fit2); fit2();
  let target = 0, cur = 0;
  const loop = () => { const max = document.documentElement.scrollHeight - innerHeight;
    target = max > 0 ? scrollY / max * D : 0; cur += (target - cur) * 0.18;   // light smoothing, no overshoot
    applyFrame(Math.max(0, Math.min(D, cur))); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
} else if (S.interactive) {                            // state machine: idle loop / hover (hold, reverse) / click
  const I = S.interactive, seg = n => I[n] && [+I[n][0], +I[n][1]];
  const idle = seg('idle'), hover = seg('hover'), click = seg('click');
  let state = 'idle', t = idle ? idle[0] : 0, last = performance.now(), over = false;
  window.__player = () => ({ state, t: +t.toFixed(3) });     // for tests and page scripts
  stage.addEventListener('mouseenter', () => { over = true; if (hover && state !== 'click') { if (state !== 'hover-out') t = hover[0]; state = 'hover-in'; } });
  stage.addEventListener('mouseleave', () => { over = false; if (hover && (state === 'hover-in' || state === 'hover-hold')) state = 'hover-out'; });
  stage.addEventListener('click', () => { if (click) { state = 'click'; t = click[0]; } });
  const loop = now2 => { const dt = Math.min(0.1, (now2 - last) / 1000); last = now2;
    if (state === 'idle' && idle) { t += dt; if (t > idle[1]) t = idle[0] + (t - idle[1]) % Math.max(1e-3, idle[1] - idle[0]); }
    else if (state === 'hover-in') { t = Math.min(hover[1], t + dt); if (t >= hover[1]) state = 'hover-hold'; }
    else if (state === 'hover-out') { t -= dt; if (t <= hover[0]) { state = 'idle'; t = idle ? idle[0] : 0; } }
    else if (state === 'click') { t += dt; if (t >= click[1]) { if (over && hover) { state = 'hover-hold'; t = hover[1]; } else { state = 'idle'; t = idle ? idle[0] : 0; } } }
    applyFrame(t); requestAnimationFrame(loop); };
  requestAnimationFrame(loop);
} else requestAnimationFrame(tick);
})();
"""


def export_html(norm: dict, out: Path, with_audio: bool = True, scroll: bool = False) -> None:
    """Interactive single-file HTML player of the same film (same runtime). Audio is referenced relatively."""
    import os
    page = build_html(norm)
    audio = []
    if with_audio:
        for a, is_music in [(c, False) for c in norm["clips"]] + ([(norm["music"], True)] if norm["music"] else []):
            p = Path(a["path"])
            try:
                src = os.path.relpath(p, out.parent).replace("\\", "/")
            except ValueError:  # different drive on Windows
                src = p.as_uri()
            audio.append({"src": src, "t": float(a.get("t", 0)), "volume": float(a.get("volume", 0.35 if is_music else 1)),
                          "from": float(a.get("from", 0)), "duration": a.get("duration"),
                          "loop": bool(a.get("loop", is_music)),
                          "duck": duck_info(norm) if is_music else (duck_info(norm, a) if a.get("duck") else None)})
    if scroll or norm.get("interactive"):
        audio = []          # scroll/state-machine players are silent (audio can't follow scrubbing/reversal)
    inject = (PLAYER_CSS.replace("%%", "%") + f"<script>window.__PLAYER__ = {{\"scroll\": {str(scroll).lower()}}};</script>" +
              "<script>window.__AUDIO__ = " +
              json.dumps(audio, ensure_ascii=False).replace("</", "<\\/") + ";</script><script>" + PLAYER_JS + "</script>")
    page = page.replace("</body>", inject + "</body>")
    out.write_text(page, encoding="utf-8")
    print(f"[film] wrote {out} (interactive player; open in a browser{', audio next to it' if audio else ''})")


# ----------------------------------------------------------------------------------------
# Browser renderer
# ----------------------------------------------------------------------------------------
class Renderer:
    def __init__(self, norm: dict, scale: float = 1.0, browser: str = "auto"):
        from playwright.sync_api import sync_playwright
        self.norm = norm
        self._pw = sync_playwright().start()
        self.browser = self._launch(browser)
        W, H = norm["size"]
        self.page = self.browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
        console = self.js_errors = []   # any page JS error aborts the render (no silent bad frames)
        self.page.on("console", lambda m: console.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: console.append(str(e)))
        self.page.set_content(build_html(norm), wait_until="load", timeout=300000)
        info = self.page.evaluate("() => window.__init || null")
        if info is None:
            self.close()
            die("page runtime failed to start:\n  " + "\n  ".join(console))
        # wait for fonts and any embedded <image>s to decode -> first frame is complete
        self.page.evaluate("""async () => { await document.fonts.ready;
            await Promise.all([...document.querySelectorAll('image')].map(im => { const i = new Image();
              i.src = im.href.baseVal; return i.decode().catch(() => {}); })); }""")
        if info["errors"]:
            self.close()
            die("spec problems:\n  - " + "\n  - ".join(dict.fromkeys(info["errors"])))
        for w in info["warnings"]:
            warn(w)
        self.clip = {"x": 0, "y": 0, "width": W, "height": H}

    def _launch(self, which: str):
        ch = self._pw.chromium
        tries = {"chromium": [{}], "chrome": [{"channel": "chrome"}], "msedge": [{"channel": "msedge"}],
                 "auto": [{}, {"channel": "chrome"}, {"channel": "msedge"}]}[which]
        last = None
        for opts in tries:
            try:
                return ch.launch(**opts)
            except Exception as e:  # browser not installed -> try next
                last = e
        die(f"could not launch a Chromium browser ({last}). Run `python -m playwright install chromium` "
            f"or use --browser chrome")

    def frame(self, t: float, fmt: str = "png") -> bytes:
        try:
            self.page.evaluate("t => applyFrame(t)", t)
        except Exception as e:
            self.js_errors.append(str(e).splitlines()[0])
        if self.js_errors:
            self.close()
            die(f"JavaScript error at t={t:.3f}s:\n  " + "\n  ".join(self.js_errors))
        if fmt == "jpeg":  # ~2-3x faster to encode/pipe than PNG; q92 is visually lossless before x264
            return self.page.screenshot(type="jpeg", quality=92, clip=self.clip)
        return self.page.screenshot(type="png", clip=self.clip)

    def close(self):
        try:
            self.browser.close()
        finally:
            self._pw.stop()


# ----------------------------------------------------------------------------------------
# ffmpeg
# ----------------------------------------------------------------------------------------
def video_filter(norm: dict) -> str:
    """Video filter chain: even size, optional film grain (temporal noise), yuv420p."""
    vf = ["scale=trunc(iw/2)*2:trunc(ih/2)*2:out_range=tv:out_color_matrix=bt709"]
    if norm.get("grain"):
        vf.append(f"noise=alls={norm['grain']:g}:allf=t+u")
    vf.append("format=yuv420p")
    return ",".join(vf)


def audio_graph(norm: dict, first_input: int):
    """Inputs + filtergraph that mixes every clip at its start time (+ optional music bed)
    into [aout]. Returns (input_args, filter_string or None)."""
    D = norm["duration"]
    tracks = [(c, False) for c in norm["clips"]] + ([(norm["music"], True)] if norm["music"] else [])
    args, filters, labels = [], [], []
    music_duck = duck_volume_expr(duck_info(norm))
    for i, (c, is_music) in enumerate(tracks, start=first_input):
        if c.get("loop", is_music):
            args += ["-stream_loop", "-1"]
        if c.get("from"):
            args += ["-ss", f"{float(c['from']):g}"]
        args += ["-i", c["path"]]
        f = [f"[{i}:a]aformat=sample_rates=48000:channel_layouts=stereo",
             f"volume={float(c.get('volume', 0.35 if is_music else 1.0)):g}"]
        if c.get("duration"):
            f.append(f"atrim=0:{float(c['duration']):g}")
        if c.get("fadeIn"):
            f.append(f"afade=t=in:st=0:d={float(c['fadeIn']):g}")
        start = float(c.get("t", 0))
        if start > 0:
            f.append(f"adelay=delays={int(round(start * 1000))}:all=1")
        duck_expr = music_duck if is_music else (duck_volume_expr(duck_info(norm, c)) if c.get("duck") else None)
        if duck_expr:          # after adelay: t is film time
            f.append(f"volume=volume='{duck_expr}':eval=frame")
        fo = c.get("fadeOut", 1.5 if is_music else 0)
        if fo:  # trimmed clip: fade out at the clip's own end; otherwise towards the end of the film
            end = start + float(c["duration"]) if (c.get("duration") and not is_music) else D
            f.append(f"afade=t=out:st={max(0.0, min(end, D) - float(fo)):g}:d={float(fo):g}")
        filters.append(",".join(f) + f"[a{i}]")
        labels.append(f"[a{i}]")
    if not labels:
        return [], None
    mix = "".join(labels) + (f"amix=inputs={len(labels)}:normalize=0:duration=longest" if len(labels) > 1 else "anull")
    tail = f"apad,atrim=0:{D:g}"
    if norm.get("loudness") is not None:  # single-pass EBU R128 normalisation (e.g. -14 LUFS for web)
        tail += f",loudnorm=I={float(norm['loudness']):g}:TP=-1.5:LRA=11,aresample=48000"
    else:
        tail += ",alimiter=limit=0.95"
    filters.append(f"{mix},{tail}[aout]")
    return args, ";".join(filters)


def duck_info(norm: dict, clip: dict | None = None):
    """Ducking envelope for the music bed (clip=None) or for one ambience/effect clip that has its own
    "duck" (dB): {"gain", "ramp", "iv": merged intervals of the clips that duck others}; None when off.
    Clips with "noDuck" or their own "duck" never trigger ducking."""
    m = norm.get("music") or {}
    src = m if clip is None else clip
    if not (float(src.get("duck", 0) or 0) > 0 and norm["clips"]):
        return None
    r = max(0.02, float(src.get("duckRamp", m.get("duckRamp", 0.25))))
    iv = merge_intervals([[float(c.get("t", 0)), float(c.get("t", 0)) + clip_length(c)] for c in norm["clips"]
                          if not c.get("noDuck") and not c.get("duck")], gap=2 * r)
    if clip is not None:   # only the speech that overlaps this clip matters (keeps the ffmpeg expression short)
        a0 = float(clip.get("t", 0)); b0 = a0 + clip_length(clip) if not clip.get("loop") or clip.get("duration") else norm["duration"]
        iv = [[a, b] for a, b in iv if b + r > a0 and a - r < b0]
    return {"gain": 10 ** (-float(src["duck"]) / 20), "ramp": r, "iv": iv}   # 12 dB -> gain 0.25


def duck_volume_expr(dk) -> str | None:
    """ffmpeg volume expression (film time t): 1 outside, gain inside, linear ramps of `ramp` s around each interval."""
    if not (dk and dk["iv"]):
        return None
    g, r = dk["gain"], dk["ramp"]
    parts = [f"clip(min((t-{a - r:.3f})/{r:g},({b + r:.3f}-t)/{r:g}),0,1)" for a, b in dk["iv"]]
    dip = parts[0]
    for q in parts[1:]:
        dip = f"max({dip},{q})"
    return f"1-{1 - g:.4f}*{dip}"


_LEN_CACHE: dict = {}


def clip_length(c: dict) -> float:
    """Audible length of an audio clip (duration field, else ffprobe of the file minus 'from')."""
    if c.get("duration"):
        return float(c["duration"])
    p = c["path"]
    if p not in _LEN_CACHE:
        r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", p],
                           capture_output=True, text=True)
        try:
            _LEN_CACHE[p] = float(r.stdout.strip())
        except ValueError:
            warn(f"could not read the length of {p}; ducking assumes 3 s"); _LEN_CACHE[p] = 3.0
    return max(0.0, _LEN_CACHE[p] - float(c.get("from", 0)))


def x264_args(crf: int) -> list[str]:
    return ["-c:v", "libx264", "-preset", "medium", "-crf", str(crf), "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709"]


_FFMPEG_MAJOR = None


def graph_args(graph: str) -> list[str]:
    """["-filter_complex", graph], or read from a file when the graph is too long for a command line
    (Windows caps it at 32k chars; long films with many ducked clips get there)."""
    global _FFMPEG_MAJOR
    if len(graph) < 8000:
        return ["-filter_complex", graph]
    import re
    import tempfile
    if _FFMPEG_MAJOR is None:
        v = subprocess.run(["ffmpeg", "-hide_banner", "-version"], capture_output=True, text=True).stdout
        m = re.search(r"version n?(\d+)\.", v)
        _FFMPEG_MAJOR = int(m.group(1)) if m else 7
    fd, path = tempfile.mkstemp(suffix=".ffgraph", text=True)
    with os.fdopen(fd, "w", encoding="utf-8") as fh:
        fh.write(graph)
    return ["-/filter_complex", path] if _FFMPEG_MAJOR >= 7 else ["-filter_complex_script", path]


def pipe_cmd(norm, out: Path, nframes: int, fmt: str, crf: int, with_audio: bool) -> list[str]:
    """ffmpeg reading frames (PNG/JPEG bytes) from stdin, optionally mixing audio."""
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
           "-framerate", f"{norm['fps']:g}", "-c:v", "mjpeg" if fmt == "jpeg" else "png", "-i", "-"]
    a_args, a_graph = audio_graph(norm, 1) if with_audio else ([], None)
    cmd += a_args
    graph = f"[0:v]{video_filter(norm)}[vout]" + (";" + a_graph if a_graph else "")
    cmd += graph_args(graph) + ["-map", "[vout]"]
    if a_graph:
        cmd += ["-map", "[aout]", "-c:a", "aac", "-b:a", "160k"]
    cmd += x264_args(crf) + ["-frames:v", str(nframes), "-movflags", "+faststart", str(out)]
    return cmd


def encode_frames(norm, out: Path, frame_range, scale, browser, fmt, crf, with_audio, label="",
                  make_renderer=None):
    """Render frames [a, b) in one browser page and pipe them into ffmpeg.
    make_renderer(norm, scale, browser) -> object with frame(t, fmt) / close() (default: Renderer)."""
    a, b = frame_range
    fps = norm["fps"]
    r = (make_renderer or Renderer)(norm, scale, browser)
    proc = subprocess.Popen(pipe_cmd(norm, out, b - a, fmt, crf, with_audio), stdin=subprocess.PIPE)
    t_start = time.time()
    try:
        for k, i in enumerate(range(a, b)):
            proc.stdin.write(r.frame(i / fps, fmt))
            if k % max(1, int(fps)) == 0 or i == b - 1:
                el = time.time() - t_start
                print(f"\r[film]{label} frame {k + 1}/{b - a}  ({el:.0f}s, ~{el / (k + 1) * (b - a - k - 1):.0f}s left)",
                      end="", file=sys.stderr, flush=True)
        print(file=sys.stderr)
    except BrokenPipeError:
        pass
    finally:
        r.close()
        try:
            proc.stdin.close()
        except Exception:
            pass
    if proc.wait() != 0:
        die("ffmpeg failed (see message above)")


def render_video(norm, out: Path, scale, browser, with_audio, crf, fmt, workers, spec_path, passthru,
                 script=None, make_renderer=None):
    """script: CLI that worker children run with --_segment (default: this file)."""
    if not shutil.which("ffmpeg"):
        die("ffmpeg not found on PATH")
    fps, D = norm["fps"], norm["duration"]
    n = int(round(D * fps))
    t0 = time.time()
    if workers <= 1 or n < workers * 12:
        encode_frames(norm, out, (0, n), scale, browser, fmt, crf, with_audio, make_renderer=make_renderer)
    else:
        # Parallel: N child processes (own browser each) render frame ranges to video-only
        # segments with identical x264 settings; concat demuxer joins them without re-encoding,
        # then the audio mix is added in a final pass (video stream copied).
        # Resume: finished segments survive a failed run (workers write *.part.mp4 and rename on
        # success), so a re-run renders only the missing ranges. key.txt fingerprints the
        # normalized spec + options + frame ranges; any change discards the old segments.
        parts = out.parent / f".{out.stem}.parts"
        bounds = [round(n * k / workers) for k in range(workers + 1)]
        key = hashlib.sha1(json.dumps([norm, passthru, bounds], sort_keys=True, default=str)
                           .encode("utf-8")).hexdigest()
        kf = parts / "key.txt"
        if parts.exists() and (not kf.exists() or kf.read_text(encoding="utf-8").strip() != key):
            shutil.rmtree(parts, ignore_errors=True)
        parts.mkdir(exist_ok=True)
        kf.write_text(key, encoding="utf-8")
        procs, segs = [], []
        for k in range(workers):
            seg = parts / f"seg{k:02d}.mp4"
            segs.append(seg)
            if seg.exists() and seg.stat().st_size > 0:
                print(f"[film] reusing {seg.name} (frames {bounds[k]}-{bounds[k + 1]})", file=sys.stderr)
                continue
            tmp = seg.with_name(f"seg{k:02d}.part.mp4")
            procs.append((seg, tmp, subprocess.Popen(
                [sys.executable, str(script or Path(__file__).resolve()), str(spec_path), str(tmp),
                 "--_segment", str(bounds[k]), str(bounds[k + 1])] + passthru)))
        failed = 0
        for seg, tmp, p in procs:
            if p.wait() == 0 and tmp.exists():
                tmp.replace(seg)
            else:
                failed += 1
        if failed:
            die(f"{failed} worker(s) failed; finished segments are kept in {parts} -- "
                "re-run the same command to render only the missing parts")
        lst = parts / "list.txt"
        lst.write_text("".join(f"file '{s.as_posix()}'\n" for s in segs), encoding="utf-8")
        cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(lst)]
        a_args, a_graph = audio_graph(norm, 1) if with_audio else ([], None)
        cmd += a_args
        if a_graph:
            cmd += graph_args(a_graph) + ["-map", "0:v", "-map", "[aout]", "-c:a", "aac", "-b:a", "160k"]
        cmd += ["-c:v", "copy", "-movflags", "+faststart", str(out)]
        if subprocess.run(cmd).returncode != 0:
            die("ffmpeg concat/mux failed")
        shutil.rmtree(parts, ignore_errors=True)
    print(f"[film] wrote {out}  ({n} frames, {D:g}s @ {fps:g} fps, {out.stat().st_size / 1e6:.2f} MB, "
          f"{time.time() - t0:.0f}s)")


def check_black(out: Path, min_len: float = 1.0):
    """Warn about long (near-)black stretches -- usually a missing layer or a bad fade."""
    res = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(out), "-vf",
                          "blackdetect=d=0.5:pic_th=0.97:pix_th=0.08", "-an", "-f", "null", "-"],
                         capture_output=True, text=True, errors="replace")
    for m in re.finditer(r"black_start:([\d.]+) black_end:([\d.]+) black_duration:([\d.]+)", res.stderr):
        if float(m.group(3)) >= min_len:
            warn(f"black stretch {float(m.group(1)):.2f}s -> {float(m.group(2)):.2f}s ({float(m.group(3)):.2f}s)")


def sheet(images, labels, path: Path, cols: int = 4, tw: int = 400):
    from PIL import Image, ImageDraw, ImageFont
    th = int(images[0].height * tw / images[0].width)
    rows = math.ceil(len(images) / cols)
    out = Image.new("RGB", (cols * (tw + 8) + 8, rows * (th + 30) + 8), (24, 24, 24))
    d = ImageDraw.Draw(out)
    try:
        font = ImageFont.load_default(size=16)
    except TypeError:
        font = ImageFont.load_default()
    for i, (im, lab) in enumerate(zip(images, labels)):
        x, y = 8 + (i % cols) * (tw + 8), 8 + (i // cols) * (th + 30)
        out.paste(im.resize((tw, th), Image.LANCZOS), (x, y))
        d.text((x + 2, y + th + 5), lab, fill=(230, 230, 230), font=font)
    out.save(path)
    print(f"[film] wrote {path}")


def render_preview(norm, out: Path, scale, browser, every, gif_fps, strip, strip_step, make_renderer=None):
    """Contact sheet (one frame every `every` s), a small GIF, and optionally a strip of
    frames every `strip_step` s between strip[0] and strip[1] to check one key action."""
    from io import BytesIO
    from PIL import Image
    D, fps = norm["duration"], norm["fps"]
    grab = lambda t: Image.open(BytesIO(r.frame(t))).convert("RGB")
    r = (make_renderer or Renderer)(norm, scale, browser)
    try:
        if strip:
            a, b = strip
            ts = [a + k * strip_step for k in range(int((b - a) / strip_step + 1e-6) + 1)]
            sheet([grab(t) for t in ts], [f"t = {t:.2f}s (f{int(round(t * fps))})" for t in ts],
                  out.with_name(out.stem + ".strip.png"), cols=5, tw=300)
            return
        every = every or (1.0 if D <= 16 else 2.0)
        ts = [min(D - 1 / fps, k * every) for k in range(int(D / every) + 1)]
        sheet([grab(t) for t in ts], [f"t = {t:.2f}s (f{int(round(t * fps))})" for t in ts],
              out.with_name(out.stem + ".sheet.png"))
        if gif_fps > 0:
            gif = [grab(i / gif_fps) for i in range(max(2, int(D * gif_fps)))]
            gw = 480
            gh = int(gif[0].height * gw / gif[0].width)
            frames = [g.resize((gw, gh), Image.LANCZOS).quantize(colors=128, method=Image.Quantize.MEDIANCUT) for g in gif]
            gif_path = out.with_name(out.stem + ".preview.gif")
            frames[0].save(gif_path, save_all=True, append_images=frames[1:], duration=int(1000 / gif_fps),
                           loop=0, optimize=True)
            print(f"[film] wrote {gif_path}")
    finally:
        r.close()


# ----------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------
def main(argv=None):
    for stream in (sys.stdout, sys.stderr):  # Turkish text in messages on Windows consoles
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Render an SVG + JSON timeline spec to an MP4 film.")
    ap.add_argument("spec", help="timeline spec (JSON)")
    ap.add_argument("out", help="output .mp4 (or .png with --still; base name with --preview/--strip)")
    ap.add_argument("--preview", "--contact-sheet", action="store_true",
                    help="write <out>.sheet.png (a frame every 1-2 s, timestamped) + <out>.preview.gif")
    ap.add_argument("--every", type=float, help="contact-sheet spacing in seconds (default 1 s, 2 s if film > 16 s)")
    ap.add_argument("--gif-fps", type=float, default=8, help="GIF frame rate for --preview (0 = no GIF)")
    ap.add_argument("--strip", type=float, nargs=2, metavar=("T0", "T1"),
                    help="write <out>.strip.png: frames every --strip-step s between T0 and T1")
    ap.add_argument("--strip-step", type=float, default=0.2)
    ap.add_argument("--still", type=float, metavar="T", help="render a single frame at time T to a PNG")
    ap.add_argument("--scale", type=float, default=1.0, help="resolution multiplier (0.5 = fast draft)")
    ap.add_argument("--fps", type=float, help="override spec fps")
    ap.add_argument("--crf", type=int, help="x264 quality (lower = better/bigger, default 20)")
    ap.add_argument("--grain", type=float, help="film grain strength (ffmpeg noise, ~3-8 subtle)")
    ap.add_argument("--loudness", type=float, help="normalise audio mix to this LUFS (e.g. -14)")
    ap.add_argument("--frame-format", choices=["jpeg", "png"], default="jpeg",
                    help="screenshot format piped to ffmpeg (jpeg = faster, png = lossless)")
    ap.add_argument("--workers", type=int, default=1, help="parallel browser processes (splits frame ranges)")
    ap.add_argument("--no-audio", action="store_true", help="ignore audio/music")
    ap.add_argument("--no-check", action="store_true", help="skip the black-frame check after encoding")
    ap.add_argument("--browser", choices=["auto", "chromium", "chrome", "msedge"], default="auto")
    ap.add_argument("--dump", action="store_true", help="print the normalized spec (no rendering)")
    ap.add_argument("--html", action="store_true", help="export an interactive HTML player (out = .html) instead of MP4")
    ap.add_argument("--scroll", action="store_true", help="with --html: page scroll drives the film (scroll-driven story)")
    ap.add_argument("--_segment", type=int, nargs=2, help=argparse.SUPPRESS)  # internal (workers)
    a = ap.parse_args(argv)

    spec_path = Path(a.spec).resolve()
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(f"{spec_path.name}: invalid JSON: {e}")
    if spec.get("bpm"):
        spb, boff = 60.0 / float(spec["bpm"]), float(spec.get("beatOffset", 0))
        scenes_raw = spec.pop("scenes", None)
        spec = resolve_beats(spec, spb, boff)
        if scenes_raw is not None:   # scene times are scene-local: beats count from the scene's own start
            if boff:
                warn("beatOffset is not applied inside scenes[] (their times are scene-local); give scene "
                     "durations in beats and align the music with music.t / music.from instead")
            spec["scenes"] = resolve_beats(scenes_raw, spb, 0.0, "scenes")
    elif any(BEAT_RE.match(s) for s in re.findall(r'"(-?\d+(?:\.\d+)?b)"', json.dumps(spec))):
        die('beat times like "8b" need a top-level "bpm"')
    if a._segment:  # worker child: stay quiet about spec warnings (the parent printed them)
        WARNINGS.clear()
        sys.stderr, _err = open(__import__("os").devnull, "w"), sys.stderr
        norm = normalize(spec, spec_path.parent)
        sys.stderr = _err
    else:
        norm = normalize(spec, spec_path.parent)
    if spec.get("bpm"):
        print(f"[film] beat grid: {spec['bpm']} BPM = {60 / float(spec['bpm']):.3f} s/beat"
              + ("" if (1440 / float(spec["bpm"])).is_integer() else
                 f" (not frame-exact at 24 fps; frame-exact BPMs: 60, 72, 80, 90, 96, 120, 144)"), file=sys.stderr)
    for k in ("fps", "grain", "loudness"):
        if getattr(a, k) is not None:
            norm[k] = getattr(a, k)
    crf = a.crf or norm["crf"]
    out = Path(a.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)

    if a.dump:
        dump = json.loads(json.dumps(norm, default=str))
        for s in dump["scenes"]:
            s["svg"] = f"<{len(s['svg'])} chars>"
        print(json.dumps(dump, indent=1, ensure_ascii=False))
        return
    if a.html:
        export_html(norm, out if out.suffix.lower() == ".html" else out.with_suffix(".html"), not a.no_audio, a.scroll)
        return
    if a._segment:
        encode_frames(norm, out, tuple(a._segment), a.scale, a.browser, a.frame_format, crf, False,
                      label=f" [{out.stem}]")
        return
    if a.still is not None:
        r = Renderer(norm, a.scale, a.browser)
        try:
            out.write_bytes(r.frame(a.still))
        finally:
            r.close()
        print(f"[film] wrote {out}")
        return
    if a.preview or a.strip:
        render_preview(norm, out, a.scale, a.browser, a.every, a.gif_fps if a.preview else 0,
                       a.strip, a.strip_step)
        return
    passthru = ["--scale", str(a.scale), "--browser", a.browser, "--frame-format", a.frame_format,
                "--crf", str(crf), "--fps", str(norm["fps"]), "--grain", str(norm.get("grain") or 0)]
    render_video(norm, out, a.scale, a.browser, not a.no_audio, crf, a.frame_format, a.workers,
                 spec_path, passthru)
    if not a.no_check:
        check_black(out)
    if WARNINGS:
        print(f"[film] {len(WARNINGS)} warning(s) -- see above", file=sys.stderr)


if __name__ == "__main__":
    main()
