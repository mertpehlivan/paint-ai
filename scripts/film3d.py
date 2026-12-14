#!/usr/bin/env python3
"""film3d.py -- GLB/GLTF characters + JSON timeline  ->  film (MP4), any length.

Deterministic 3D film renderer for the paint-ai skill (three.js in headless Chromium).

    python film3d.py spec3d.json out.mp4                 # full render (H.264, yuv420p, + audio)
    python film3d.py spec3d.json out --preview           # out.sheet.png + out.preview.gif
    python film3d.py spec3d.json out --strip 2.0 3.5     # out.strip.png (a frame every 0.2 s)
    python film3d.py spec3d.json frame.png --still 3.5   # one frame at t=3.5 s
    python film3d.py --list-clips model.glb              # animation clips / bones inside a GLB
    python film3d.py spec3d.json out.mp4 --workers 4     # parallel browsers

How it works (see docs/meshy-3d.md, sections 5 and "film3d.py referansi")
--------------------------------------------------------------------------
1. The spec is normalized in Python. Everything that is not 3D (subtitles, titles, audio,
   music, fade, grain, loudness, optional background/overlay SVG layers with their own
   camera/tracks/loops/lipsync) is handed to film.py's normalize() -- same fields, same rules.
2. One HTML page is served from a fake origin (http://paint-ai.local/) through Playwright's
   page.route, so GLB/GLTF/SVG files load over "http" without file:// CORS problems and
   without a local server. three.js is NOT vendored: the page imports a pinned version from a
   CDN through an import map (or a local three package directory with --three).
3. applyFrame(t) is a pure function of t: every AnimationAction gets action.time and its
   weight computed from the spec, then mixer.update(0); model transforms and camera come from
   keyframes; then renderer.render(). No requestAnimationFrame, no internal clocks, so any
   frame can be rendered alone (--still, --strip, --workers).
4. Frames are screenshotted (JPEG by default) and piped into ffmpeg (image2pipe -> libx264),
   with the audio mix built by film.py.

Requirements: as film.py (Python 3.9+, playwright + Chromium, Pillow for --preview, ffmpeg)
plus network access to the three.js CDN (or --three <dir>).
"""
from __future__ import annotations

import argparse
import json
import math
import mimetypes
import re
import shutil
import struct
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from urllib.parse import urlparse, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))
import film  # noqa: E402  (same folder: shared timeline / audio / ffmpeg / preview helpers)
from film import warn, die, num, as_list, expand_holds  # noqa: E402

film.LOG_TAG = "film3d"

THREE_VERSION = "0.170.0"
THREE_CDN = f"https://cdn.jsdelivr.net/npm/three@{THREE_VERSION}/"
ORIGIN = "http://paint-ai.local"

TOP_KEYS = {"fps", "duration", "size", "background", "environment", "lighting", "lights", "models",
            "camera", "style", "ground", "fog", "backgroundSvg", "overlaySvg", "subtitles",
            "subtitleStyle", "titles", "audio", "music", "lipsync", "fade", "crf", "grain", "letterbox",
            "loudness", "defaultEase", "comment", "_comment", "title", "notes"}
MATERIAL_KEYS = {"color", "emissive", "emissiveIntensity", "metalness", "roughness", "opacity", "keepMap"}


def norm_materials(mats, where):
    """{"Main": {"color": "#c0262d"}, "*": {...}} -> recolor GLB materials by name ("*" = all others)."""
    if not mats:
        return {}
    if not isinstance(mats, dict):
        die(f"{where}: expected an object {{materialName: {{color, emissive, ...}}}}")
    out = {}
    for name, ov in mats.items():
        if isinstance(ov, str):
            ov = {"color": ov}
        bad = set(ov) - MATERIAL_KEYS
        if bad:
            die(f"{where}.{name}: unknown keys {sorted(bad)} (allowed: {sorted(MATERIAL_KEYS)})")
        out[name] = ov
    return out


MODEL_KEYS = {"id", "file", "position", "rotation", "scale", "fit", "framing", "lipsync", "expressions", "blink",
              "clips", "tracks", "shading", "outline", "castShadow", "receiveShadow", "inPlace", "t0", "t1", "show",
              "materials", "pose", "attach", "bob", "comment", "_comment", "notes"}
EXPR3D_KEYS = {"preset", "morphs", "t0", "t1", "weight", "fade", "fadeIn", "fadeOut", "ease", "comment", "_comment"}
BLINK3D_KEYS = {"every", "offset", "jitter", "duration", "times", "t0", "t1", "weight", "comment", "_comment"}
POSE_KEYS = {"bone", "rot", "rotation", "t0", "t1", "fade", "fadeIn", "fadeOut", "ease", "weight", "keys", "wave", "mode",
             "cycle", "comment", "_comment"}
CLIP_KEYS = {"name", "clip", "t0", "t1", "start", "end", "from", "speed", "loop", "fade", "fadeIn",
             "fadeOut", "fadeEase", "weight", "inPlace", "comment", "_comment"}
CAMERA_KEYS = {"keys", "orbit", "shake", "fov", "lens", "near", "far", "projection", "orthoHeight", "ease", "viewFrame",
               "comment", "_comment"}
STYLE_KEYS = {"shading", "toonSteps", "toonRamp", "outline", "grain", "palette", "paletteMix",
              "toneMapping", "exposure", "saturation", "contrast", "brightness", "shadows", "bloom", "vignette",
              "comment", "_comment"}
GROUND_KEYS = {"type", "color", "radius", "size", "y", "shadow", "shadowOpacity", "shadowArea", "grid",
               "comment", "_comment"}
SVG_LAYER_EXTRA = {"blend", "opacity"}
TONE_MAPPINGS = {"none", "linear", "reinhard", "cineon", "aces", "agx", "neutral"}

# Lighting presets. Directional lights given with "dir" are placed around the scene centre at a
# distance that scales with the scene, so presets work for a 0.3 m cat and a 5 m robot alike.
ENV_PRESETS = {
    "studio": {
        "background": {"gradient": ["#3d434f", "#17191d"]}, "fog": "#22252b", "envIntensity": 0.5,
        "toneMapping": "aces", "exposure": 1.0,
        "lights": [
            {"type": "hemisphere", "color": "#ffffff", "groundColor": "#3a3a44", "intensity": 0.7},
            {"type": "directional", "color": "#fff4e8", "intensity": 2.6, "dir": [3, 6, 4], "castShadow": True},
            {"type": "directional", "color": "#dfe8ff", "intensity": 0.6, "dir": [-4, 3, 3]},
            {"type": "directional", "color": "#ffffff", "intensity": 1.8, "dir": [-2, 4, -5]},
        ]},
    "sunset": {
        "background": {"gradient": ["#2b1d3f", "#a8456b", "#f39a5b"]}, "fog": "#c86a63", "envIntensity": 0.35,
        "toneMapping": "aces", "exposure": 1.0,
        "lights": [
            {"type": "hemisphere", "color": "#ffb37a", "groundColor": "#3a2340", "intensity": 0.6},
            {"type": "directional", "color": "#ff9050", "intensity": 3.0, "dir": [5, 2.2, -1], "castShadow": True},
            {"type": "directional", "color": "#ffd0a0", "intensity": 0.5, "dir": [0, 2, 5]},
            {"type": "directional", "color": "#7d7dff", "intensity": 1.2, "dir": [-4, 3, -4]},
        ]},
    "night": {
        "background": {"gradient": ["#04060d", "#142039"]}, "fog": "#0b1222", "envIntensity": 0.15,
        "toneMapping": "aces", "exposure": 0.95,
        "lights": [
            {"type": "hemisphere", "color": "#5b6fb0", "groundColor": "#06070c", "intensity": 0.35},
            {"type": "directional", "color": "#a9c0ff", "intensity": 1.4, "dir": [-3, 6, 2], "castShadow": True},
            {"type": "directional", "color": "#5f8bff", "intensity": 2.2, "dir": [2, 3, -5]},
        ]},
    "toon": {
        "background": "#f3ead8", "fog": "#f3ead8", "envIntensity": 0.0, "toneMapping": "none", "exposure": 1.0,
        "lights": [
            {"type": "hemisphere", "color": "#ffffff", "groundColor": "#b0a898", "intensity": 1.1},
            {"type": "directional", "color": "#ffffff", "intensity": 2.2, "dir": [3, 5, 4], "castShadow": True},
        ]},
}


def log(msg: str) -> None:
    print(f"[film3d] {msg}", file=sys.stderr)


def is_url(s: str) -> bool:
    return isinstance(s, str) and s.lower().startswith(("http://", "https://"))


def check_keys(d: dict, allowed: set, where: str) -> None:
    for k in d:
        if k not in allowed:
            warn(f"{where}: unknown field '{k}' (ignored)")


def vec3(v, what, default=None):
    if v is None:
        return list(default) if default is not None else None
    if isinstance(v, (int, float)):
        return [float(v)] * 3
    if not isinstance(v, (list, tuple)) or len(v) != 3:
        die(f"{what}: expected [x, y, z], got {v!r}")
    return [num(a, what) for a in v]


def point_ref(v, what):
    """Camera target / orbit centre: [x,y,z], "modelId", "modelId:Bone" or {model, bone, offset}."""
    if v is None:
        return None
    if isinstance(v, str):
        model, _, bone = v.partition(":")
        return {"model": model, "bone": bone or None, "offset": [0.0, 0.0, 0.0]}
    if isinstance(v, dict) and "shot" in v:
        return v
    if isinstance(v, dict):
        if "model" not in v:
            die(f"{what}: reference object needs 'model': {v}")
        return {"model": v["model"], "bone": v.get("bone"), "offset": vec3(v.get("offset"), what, [0, 0, 0])}
    return vec3(v, what)


def css_background(bg) -> str:
    if bg is None:
        return "#000"
    if isinstance(bg, dict):
        if "gradient" in bg:
            stops = ", ".join(bg["gradient"])
            return f"linear-gradient({float(bg.get('angle', 180)):g}deg, {stops})"
        if "radial" in bg:
            return f"radial-gradient(ellipse at {bg.get('at', 'center')}, {', '.join(bg['radial'])})"
        die(f"background: use a colour, {{'gradient': [...]}}, {{'radial': [...]}} or 'transparent' (got {bg})")
    if isinstance(bg, list):
        return f"linear-gradient(180deg, {', '.join(bg)})"
    return str(bg)


def first_color(bg) -> str | None:
    if isinstance(bg, dict):
        cols = bg.get("gradient") or bg.get("radial") or []
        return cols[-1] if cols else None
    if isinstance(bg, list):
        return bg[-1] if bg else None
    if isinstance(bg, str) and "gradient(" not in bg and bg != "transparent":
        return bg
    return None


# ----------------------------------------------------------------------------------------
# Spec normalization
# ----------------------------------------------------------------------------------------
def norm_vec_track(keys_or_track, where: str, default_ease: str, props: dict) -> dict:
    """Keyframes -> {channel: [{t, v:[..], e}]}. props maps key names -> (channel, kind)."""
    tr = keys_or_track
    if isinstance(tr, list):
        tr = {"keys": tr}
    ease = tr.get("ease", default_ease)
    ch: dict[str, list] = {}
    for k in sorted(expand_holds(tr.get("keys", [])), key=lambda k: num(k.get("t"), f"{where} key t")):
        t = num(k["t"], f"{where} key t")
        e = k.get("ease", ease)
        for name, v in k.items():
            if name in ("t", "ease", "comment"):
                continue
            if name not in props:
                warn(f"{where}: unknown key property '{name}' (ignored; known: {', '.join(sorted(props))})")
                continue
            cname, kind = props[name]
            if kind == "vec3":
                val = vec3(v, f"{where}.{name}")
            elif kind == "scale":
                val = vec3(v, f"{where}.{name}")
            elif kind == "point":
                val = point_ref(v, f"{where}.{name}")
            elif kind == "lens":
                val = [lens_fov(num(v, f"{where}.{name}"))]
            elif kind == "rect":
                if not (isinstance(v, (list, tuple)) and len(v) == 4):
                    die(f"{where}.{name} must be [x, y, w, h]")
                val = [num(x, f"{where}.{name}") for x in v]
            else:
                val = [num(v, f"{where}.{name}")]
            ch.setdefault(cname, []).append({"t": t, "v": val, "e": e})
    return ch


MODEL_PROPS = {"position": ("position", "vec3"), "pos": ("position", "vec3"),
               "rotation": ("rotation", "vec3"), "rot": ("rotation", "vec3"),
               "scale": ("scale", "scale")}
CAMERA_PROPS = {"position": ("position", "point"), "pos": ("position", "point"),
                "target": ("target", "point"), "lookAt": ("target", "point"),
                "fov": ("fov", "num"), "lens": ("fov", "lens"), "orthoHeight": ("orthoHeight", "num"), "roll": ("roll", "num"),
                "view": ("view", "rect")}


def norm_bloom(b):
    if not b:
        return None
    if not isinstance(b, dict):
        b = {"strength": b}
    check_keys(b, {"strength", "radius", "threshold", "comment"}, "style.bloom")
    return {"strength": num(b.get("strength", 0.6), "bloom.strength"), "radius": num(b.get("radius", 0.4), "bloom.radius"),
            "threshold": num(b.get("threshold", 0.85), "bloom.threshold")}


def framing_of(v, where):
    if v not in ("auto", "body", "bust", "head"):
        die(f"{where}.framing: auto | body | bust | head (got {v!r})")
    return v


def norm_fit(f, where):
    """fit: 1.75  or  {"height": 1.75, "ground": true, "center": true}  -> normalise an AI/Meshy model."""
    if f is None or f is False:
        return None
    if not isinstance(f, dict):
        f = {"height": f}
    check_keys(f, {"height", "ground", "center", "comment"}, f"{where}.fit")
    h = f.get("height")
    return {"height": None if h is None else num(h, f"{where}.fit.height"),
            "ground": bool(f.get("ground", True)), "center": bool(f.get("center", True))}


# 3D lip-sync: viseme -> morph target weights (presets) or jaw-bone opening
LIP_PRESETS = {
    "arkit": {"A": {"jawOpen": 0.65, "mouthStretchLeft": 0.1, "mouthStretchRight": 0.1},
              "E": {"jawOpen": 0.35, "mouthSmileLeft": 0.3, "mouthSmileRight": 0.3},
              "I": {"jawOpen": 0.2, "mouthSmileLeft": 0.45, "mouthSmileRight": 0.45},
              "O": {"jawOpen": 0.45, "mouthFunnel": 0.6}, "U": {"jawOpen": 0.2, "mouthPucker": 0.8},
              # mouthClose is only valid together with jawOpen (ARKit): alone it balloons the lips
              "MBP": {"mouthPressLeft": 0.6, "mouthPressRight": 0.6, "mouthRollUpper": 0.2, "mouthRollLower": 0.2},
              "FV": {"jawOpen": 0.1, "mouthRollLower": 0.6}, "L": {"jawOpen": 0.3},
              "WQ": {"jawOpen": 0.1, "mouthPucker": 0.9}, "etc": {"jawOpen": 0.25}, "rest": {}},
    "oculus": {"A": {"viseme_aa": 1}, "E": {"viseme_E": 1}, "I": {"viseme_I": 1}, "O": {"viseme_O": 1},
               "U": {"viseme_U": 1}, "MBP": {"viseme_PP": 1}, "FV": {"viseme_FF": 1}, "L": {"viseme_nn": 1},
               "WQ": {"viseme_U": 1}, "etc": {"viseme_DD": 1}, "rest": {"viseme_sil": 1}},
}
JAW_OPEN = {"A": 1.0, "O": 0.75, "E": 0.55, "U": 0.4, "L": 0.4, "I": 0.35, "WQ": 0.3, "etc": 0.3, "FV": 0.15,
            "MBP": 0.0, "rest": 0.0}

# 3D facial expression presets (ARKit 52-blendshape naming; tolerant matcher maps _L/_R, case, prefixes).
EXPR3D_PRESETS = {
    "neutral": {},
    "smile": {"mouthSmileLeft": 0.65, "mouthSmileRight": 0.65, "cheekSquintLeft": 0.35, "cheekSquintRight": 0.35,
              "browOuterUpLeft": 0.15, "browOuterUpRight": 0.15},
    "happy": {"mouthSmileLeft": 0.85, "mouthSmileRight": 0.85, "cheekSquintLeft": 0.55, "cheekSquintRight": 0.55,
              "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3, "jawOpen": 0.16,
              "browOuterUpLeft": 0.25, "browOuterUpRight": 0.25},
    "sad": {"browInnerUp": 0.75, "mouthFrownLeft": 0.55, "mouthFrownRight": 0.55,
            "eyeSquintLeft": 0.15, "eyeSquintRight": 0.15},
    "worried": {"browInnerUp": 0.7, "browDownLeft": 0.2, "browDownRight": 0.2,
                "mouthFrownLeft": 0.35, "mouthFrownRight": 0.35, "mouthPressLeft": 0.2, "mouthPressRight": 0.2},
    "stern": {"browDownLeft": 0.55, "browDownRight": 0.55, "eyeSquintLeft": 0.25, "eyeSquintRight": 0.25,
              "mouthPressLeft": 0.45, "mouthPressRight": 0.45},
    "angry": {"browDownLeft": 0.85, "browDownRight": 0.85, "eyeSquintLeft": 0.45, "eyeSquintRight": 0.45,
              "noseSneerLeft": 0.4, "noseSneerRight": 0.4, "mouthFrownLeft": 0.4, "mouthFrownRight": 0.4,
              "mouthPressLeft": 0.35, "mouthPressRight": 0.35},
    "determined": {"browDownLeft": 0.45, "browDownRight": 0.45, "eyeSquintLeft": 0.3, "eyeSquintRight": 0.3,
                   "mouthPressLeft": 0.35, "mouthPressRight": 0.35},
    "fear": {"browInnerUp": 0.85, "eyeWideLeft": 0.75, "eyeWideRight": 0.75,
             "mouthStretchLeft": 0.4, "mouthStretchRight": 0.4, "jawOpen": 0.22},
    "surprised": {"browInnerUp": 0.85, "browOuterUpLeft": 0.75, "browOuterUpRight": 0.75,
                  "eyeWideLeft": 0.85, "eyeWideRight": 0.85, "jawOpen": 0.36},
}


def norm_expressions3d(ex, where: str, D: float) -> list:
    """Model facial expressions: [{"preset": "angry", "t0": 0, "t1": 4, "weight": 0.8, "fadeIn": 0.3}, ...]."""
    out = []
    for j, e in enumerate(as_list(ex)):
        w = f"{where}.expressions[{j}]"
        if not isinstance(e, dict):
            die(f"{w}: object {{preset|morphs, t0, t1, weight, fade}} expected")
        check_keys(e, EXPR3D_KEYS, w)
        preset = e.get("preset")
        if preset is not None and preset not in EXPR3D_PRESETS:
            die(f"{w}.preset: {' | '.join(EXPR3D_PRESETS)} (got {preset!r})")
        morphs = dict(EXPR3D_PRESETS.get(preset, {}))
        for k, v in (e.get("morphs") or {}).items():
            morphs[str(k)] = num(v, f"{w}.morphs.{k}")
        if not morphs and preset != "neutral":
            die(f"{w}: give 'preset' ({', '.join(EXPR3D_PRESETS)}) and/or 'morphs'")
        fade = e.get("fade", 0.35)
        out.append({
            "morphs": morphs,
            "t0": num(e.get("t0", 0), f"{w}.t0"),
            "t1": num(e.get("t1", D), f"{w}.t1"),
            "weight": num(e.get("weight", 1.0), f"{w}.weight"),
            "fadeIn": num(e.get("fadeIn", fade), f"{w}.fadeIn"),
            "fadeOut": num(e.get("fadeOut", fade), f"{w}.fadeOut"),
            "ease": e.get("ease", "easeInOutSine"),
        })
    return out


def norm_blink3d(bl, where: str):
    """Model automatic/timed blinking: true or {"every": 3.5, "duration": 0.16, "times": [...]}."""
    if not bl:
        return None
    if bl is True:
        bl = {}
    if not isinstance(bl, dict):
        die(f"{where}.blink: true or object expected")
    check_keys(bl, BLINK3D_KEYS, f"{where}.blink")
    out = {
        "every": num(bl.get("every", 3.4), f"{where}.blink.every"),
        "offset": num(bl.get("offset", 0.7), f"{where}.blink.offset"),
        "jitter": num(bl.get("jitter", 0.3), f"{where}.blink.jitter"),
        "duration": num(bl.get("duration", 0.16), f"{where}.blink.duration"),
        "weight": num(bl.get("weight", 1.0), f"{where}.blink.weight"),
    }
    if bl.get("times") is not None:
        out["times"] = [num(x, f"{where}.blink.times") for x in as_list(bl["times"])]
    if bl.get("t0") is not None:
        out["t0"] = num(bl["t0"], f"{where}.blink.t0")
    if bl.get("t1") is not None:
        out["t1"] = num(bl["t1"], f"{where}.blink.t1")
    return out


def norm_lipsync3d(ls, where: str, base_dir: Path, fps: float):
    """Model lipsync: {"alignment", "t", "preset": "arkit"|"oculus", "morphs": {...}} or {"jaw": "Bone", ...}."""
    out = []
    for j, l in enumerate(as_list(ls)):
        w = f"{where}.lipsync[{j}]"
        check_keys(l, {"alignment", "t", "preset", "morphs", "jaw", "jawAxis", "jawDeg", "lead", "comment"}, w)
        if "alignment" not in l:
            die(f"{w}: 'alignment' (ElevenLabs /with-timestamps JSON, e.g. ses/l01.json) is required")
        al = film.load_alignment((base_dir / l["alignment"]).resolve())
        segs = film.viseme_segments(al, num(l.get("t", 0), f"{w}.t"), fps, l.get("lead"))
        entry = {"segs": segs}
        if l.get("jaw"):
            axis = l.get("jawAxis", "x")
            if axis not in ("x", "y", "z", "-x", "-y", "-z"):
                die(f"{w}.jawAxis: x | y | z (optionally with '-')")
            entry["jaw"] = {"bone": str(l["jaw"]), "axis": axis, "deg": num(l.get("jawDeg", 18), f"{w}.jawDeg"),
                            "open": JAW_OPEN}
        else:
            preset = l.get("preset", "arkit" if not l.get("morphs") else None)
            if preset is not None and preset not in LIP_PRESETS:
                die(f"{w}.preset: {' | '.join(LIP_PRESETS)} (got {preset!r})")
            table = {k: dict(v) for k, v in LIP_PRESETS.get(preset, {}).items()}
            for k, v in (l.get("morphs") or {}).items():
                if k not in film.VISEME_KEYS:
                    die(f"{w}.morphs: unknown viseme '{k}'; use {sorted(film.VISEME_KEYS)}")
                table[k] = {str(n): num(x, f"{w}.morphs.{k}.{n}") for n, x in v.items()}
            full = {}
            for k in film.VISEME_KEYS:          # missing visemes fall back like the 2D set (I->E->A, U->O ...)
                cur = k
                while cur is not None and cur not in table:
                    cur = film.VISEME_FALLBACK[cur]
                full[k] = table.get(cur, {}) if cur is not None else {}
            entry["morphs"] = full
        out.append(entry)
    return out


def norm_pose(p, where: str, D: float) -> list:
    """Additive bone rotations on top of the clip pose: head down, look aside, hand on a shoulder."""
    out = []
    for j, e in enumerate(as_list(p)):
        w = f"{where}.pose[{j}]"
        if not isinstance(e, dict):
            die(f"{w}: object {{bone, rot, t0, t1, fade}} expected")
        check_keys(e, POSE_KEYS, w)
        if not e.get("bone"):
            die(f"{w}: 'bone' is required (see --list-clips for names, e.g. mixamorigHead)")
        fade = e.get("fade", 0.4)
        keys = []
        for k, kk in enumerate(e.get("keys") or []):      # keyframed rotation (absolute film time)
            keys.append({"t": num(kk.get("t"), f"{w}.keys[{k}].t"), "rot": vec3(kk.get("rot"), f"{w}.keys[{k}].rot", [0, 0, 0]),
                         "ease": kk.get("ease", "easeInOutSine")})
        keys.sort(key=lambda k: k["t"])
        wave = None
        if e.get("wave"):                                   # periodic motion added on top: hoeing, rocking, nodding
            wv = e["wave"]
            wave = {"amp": vec3(wv.get("amp"), f"{w}.wave.amp", [0, 0, 0]), "period": num(wv.get("period", 1.0), f"{w}.wave.period"),
                    "phase": num(wv.get("phase", 0), f"{w}.wave.phase")}
        cycle = None
        if e.get("cycle"):                                  # looping keyframes over one period: walk, run, dance steps
            cy = e["cycle"]
            per = num(cy.get("period", 1.0), f"{w}.cycle.period")
            if per <= 0:
                die(f"{w}.cycle.period must be > 0")
            ck = []
            for k, kk in enumerate(cy.get("keys") or []):
                if not isinstance(kk, (list, tuple)) or len(kk) != 2:
                    die(f"{w}.cycle.keys[{k}]: [phase 0..1, [x, y, z]] expected")
                ck.append([num(kk[0], f"{w}.cycle.keys[{k}][0]") % 1.0, vec3(kk[1], f"{w}.cycle.keys[{k}][1]", [0, 0, 0])])
            if len(ck) < 2:
                die(f"{w}.cycle.keys: at least 2 keys")
            ck.sort(key=lambda k: k[0])
            cycle = {"period": per, "phase": num(cy.get("phase", 0), f"{w}.cycle.phase"), "keys": ck}
        mode = e.get("mode", "add")
        if mode not in ("add", "set"):
            die(f"{w}.mode: 'add' (on top of the clip) or 'set' (replace the clip on this bone)")
        out.append({"bone": str(e["bone"]), "rot": vec3(e.get("rot", e.get("rotation")), f"{w}.rot", [0, 0, 0]),
                    "keys": keys, "wave": wave, "cycle": cycle, "mode": mode,
                    "t0": num(e.get("t0", 0), f"{w}.t0"), "t1": num(e.get("t1", D), f"{w}.t1"),
                    "fadeIn": num(e.get("fadeIn", fade), f"{w}.fadeIn"), "fadeOut": num(e.get("fadeOut", fade), f"{w}.fadeOut"),
                    "ease": e.get("ease", "easeInOutSine"), "weight": num(e.get("weight", 1), f"{w}.weight")})
    return out


def norm_bob(b, where: str, D: float) -> list:
    """Vertical body bob added to the model's y: [{t0, t1, amp, period, phase (0..1), fade}] (procedural walks)."""
    out = []
    for j, e in enumerate(as_list(b)):
        w = f"{where}.bob[{j}]"
        check_keys(e, {"t0", "t1", "amp", "period", "phase", "fade", "comment"}, w)
        out.append({"t0": num(e.get("t0", 0), f"{w}.t0"), "t1": num(e.get("t1", D), f"{w}.t1"), "amp": num(e.get("amp", 0.03), f"{w}.amp"),
                    "period": max(1e-3, num(e.get("period", 0.55), f"{w}.period")), "phase": num(e.get("phase", 0), f"{w}.phase"),
                    "fade": num(e.get("fade", 0.3), f"{w}.fade")})
    return out


def norm_attach(a, where: str):
    """Carry this model in another model's bone (a book in a hand): {to, bone, offset, rot}."""
    if not a:
        return None
    check_keys(a, {"to", "bone", "offset", "rot", "comment"}, f"{where}.attach")
    if not a.get("to") or not a.get("bone"):
        die(f"{where}.attach: 'to' (model id) and 'bone' are required")
    return {"to": str(a["to"]), "bone": str(a["bone"]), "offset": vec3(a.get("offset"), f"{where}.attach.offset", [0, 0, 0]),
            "rot": vec3(a.get("rot"), f"{where}.attach.rot", [0, 0, 0])}


def norm_model(m: dict, i: int, base_dir: Path, D: float, default_ease: str, files: dict, fps: float = 24.0) -> dict:
    where = f"models[{i}]"
    check_keys(m, MODEL_KEYS, where)
    mid = str(m.get("id", f"model{i}"))
    src = m.get("file")
    if not src:
        die(f"{where} ('{mid}'): 'file' (GLB/GLTF path or URL) is required")
    url = register_file(src, base_dir, files, f"{where}.file")
    clips = []
    for j, c in enumerate(as_list(m.get("clips"))):
        if isinstance(c, str):
            c = {"name": c}
        check_keys(c, CLIP_KEYS, f"{where}.clips[{j}]")
        name = c.get("name", c.get("clip"))
        if name is None:
            die(f"{where}.clips[{j}]: 'name' (animation clip name in the GLB) is required")
        fade = c.get("fade")
        clips.append({
            "name": str(name),
            "t0": num(c.get("t0", c.get("start", 0)), "clip t0"),
            "t1": num(c.get("t1", c.get("end", D)), "clip t1"),
            "from": num(c.get("from", 0), "clip from"),
            "speed": num(c.get("speed", 1), "clip speed"),
            "loop": bool(c.get("loop", True)),
            "fadeIn": num(c.get("fadeIn", fade or 0), "clip fadeIn"),
            "fadeOut": num(c.get("fadeOut", fade or 0), "clip fadeOut"),
            "fadeEase": c.get("fadeEase", "linear"),
            "weight": num(c.get("weight", 1), "clip weight"),
            "inPlace": c.get("inPlace", m.get("inPlace", False)),
        })
        if clips[-1]["t1"] <= clips[-1]["t0"]:
            die(f"{where}.clips[{j}] '{name}': t1 must be > t0")
    show = m.get("show")
    t0 = num(show[0] if show else m.get("t0", 0), "model t0")
    t1 = num(show[1] if show else m.get("t1", 1e9), "model t1")
    outline = m.get("outline")
    scale = m.get("scale", 1)
    out = {
        "id": mid, "file": str(src), "url": url,
        "position": vec3(m.get("position"), f"{where}.position", [0, 0, 0]),
        "rotation": vec3(m.get("rotation"), f"{where}.rotation", [0, 0, 0]),
        "scale": vec3(scale, f"{where}.scale"),
        "fit": norm_fit(m.get("fit"), where),
        "framing": framing_of(m.get("framing", "auto"), where),
        "lips": norm_lipsync3d(m.get("lipsync"), where, base_dir, fps),
        "expressions": norm_expressions3d(m.get("expressions"), where, D),
        "blink": norm_blink3d(m.get("blink"), where),
        "clips": clips,
        "ch": norm_vec_track(m.get("tracks") or [], f"{where}.tracks", default_ease, MODEL_PROPS),
        "shading": m.get("shading"), "outline": outline,
        "castShadow": bool(m.get("castShadow", True)), "receiveShadow": bool(m.get("receiveShadow", False)),
        "materials": norm_materials(m.get("materials"), f"{where}.materials"),
        "pose": norm_pose(m.get("pose"), where, D),
        "attach": norm_attach(m.get("attach"), where),
        "bob": norm_bob(m.get("bob"), where, D),
        "t0": t0, "t1": t1,
    }
    # coverage check: with no active clip a skinned character falls back to its bind pose
    if clips:
        fps = 24.0
        gaps, start = [], None
        lo, hi = max(0.0, t0), min(D, t1)
        n = int(math.ceil((hi - lo) * fps))
        for k in range(n + 1):
            t = min(hi, lo + k / fps)
            w = sum(1 for c in clips if c["t0"] <= t <= c["t1"])
            if w == 0 and start is None:
                start = t
            elif w and start is not None:
                gaps.append((start, t))
                start = None
        if start is not None:
            gaps.append((start, hi))
        for a, b in gaps:
            if b - a > 1.5 / fps:
                warn(f"model '{mid}': no clip covers {a:.2f}s -> {b:.2f}s (the bind / T-pose will show)")
    return out


def register_file(src: str, base_dir: Path, files: dict, what: str) -> str:
    """Map a local path or URL to a URL on the fake origin. Directories (local) and URL folders
    get a key so .gltf files can still reach their relative .bin / textures."""
    if is_url(src):
        u = urlparse(src)
        folder = src.split("?", 1)[0].rsplit("/", 1)[0]
        fname = u.path.rsplit("/", 1)[-1] or "file.glb"
        key = f"u{len(files)}"
        files[key] = {"kind": "url", "base": folder, "full": src, "name": fname}
        return f"{ORIGIN}/r/{key}/{fname}"
    p = (base_dir / src).resolve()
    if not p.exists():
        die(f"{what}: file not found: {p}")
    for key, f in files.items():
        if f["kind"] == "dir" and f["dir"] == p.parent:
            break
    else:
        key = f"d{len(files)}"
        files[key] = {"kind": "dir", "dir": p.parent}
    return f"{ORIGIN}/r/{key}/{p.name}"


def lens_fov(mm: float) -> float:
    """Focal length (mm, 36x24 full frame) -> vertical field of view in degrees."""
    if mm <= 0:
        die(f"lens must be > 0 mm (got {mm})")
    return math.degrees(2 * math.atan(24.0 / (2 * mm)))


# Shot size -> (visible height as a multiple of the subject's height, framing anchor)
SHOTS = {"establishing": (6.0, "center"), "extreme-wide": (6.0, "center"), "wide": (2.2, "center"),
         "long": (2.2, "center"), "full": (1.25, "center"), "medium-full": (0.85, "top"), "cowboy": (0.85, "top"),
         "medium": (0.62, "top"), "medium-close": (0.42, "top"), "close": (0.26, "top"), "close-up": (0.26, "top"),
         "extreme-close": (0.12, "eyes")}
ANGLES = {"eye": 0.0, "low": -15.0, "worm": -40.0, "high": 25.0, "bird": 70.0, "overhead": 89.0}


def shot_keys(keys: list, cam: dict, first_model) -> list:
    """Camera keys with "shot" -> position/target references solved in the page from the subject's box."""
    base_fov = lens_fov(num(cam["lens"], "camera.lens")) if "lens" in cam else num(cam.get("fov", 35), "camera.fov")
    out = []
    for k in keys:
        if "shot" not in k:
            out.append(k); continue
        k = dict(k)
        shot = k.pop("shot")
        if shot not in SHOTS:
            die(f"camera key shot '{shot}' unknown; use one of: {', '.join(SHOTS)}")
        subject = k.pop("subject", first_model)
        if not subject:
            die("camera key 'shot' needs a model (no models in the spec)")
        ang = k.pop("angle", "eye")
        if isinstance(ang, str):
            if ang not in ANGLES:
                die(f"camera key angle '{ang}' unknown; use {', '.join(ANGLES)} or degrees")
            ang = ANGLES[ang]
        fov = lens_fov(num(k["lens"], "lens")) if "lens" in k else num(k.get("fov", base_fov), "fov")
        span, anchor = SHOTS[shot]
        focus = k.pop("focus", None)
        if focus not in (None, "eyes", "mouth", "center"):
            die(f"camera key focus: eyes | mouth | center (got {focus!r})")
        ref = {"shot": shot, "model": str(subject), "span": span, "anchor": anchor, "focus": focus,
               "elev": num(ang, "angle"), "azimuth": num(k.pop("azimuth", 0), "azimuth"), "fov": fov}
        k.pop("lens", None)
        k["fov"] = fov                  # the framing was solved for this fov: key it explicitly
        k["roll"] = k.pop("dutch", k.get("roll", 0))     # a shot key states the full camera (no stray roll)
        k["position"] = dict(ref, role="pos")
        k.setdefault("target", dict(ref, role="tgt"))
        out.append(k)
    return out


def norm_camera(cam, D: float, default_ease: str, first_model=None, size=None) -> dict:
    if cam is None:
        cam = {}
    if isinstance(cam, list):
        cam = {"keys": cam}
    check_keys(cam, CAMERA_KEYS, "camera")
    proj = cam.get("projection", "perspective")
    if proj not in ("perspective", "orthographic"):
        die(f"camera.projection: 'perspective' or 'orthographic' (got {proj!r})")
    ch = norm_vec_track({"keys": shot_keys(cam.get("keys", []), cam, first_model), "ease": cam.get("ease", default_ease)},
                        "camera.keys", default_ease, CAMERA_PROPS)
    orbits = []
    for j, o in enumerate(as_list(cam.get("orbit"))):
        check_keys(o, {"center", "target", "radius", "radiusEnd", "height", "heightEnd", "startDeg", "endDeg",
                       "t0", "t1", "ease", "fov", "comment"}, f"camera.orbit[{j}]")
        r = o.get("radius")
        h = o.get("height")
        orbits.append({
            "center": point_ref(o.get("center"), "orbit.center"), "target": point_ref(o.get("target"), "orbit.target"),
            "radius": None if r is None else num(r, "orbit.radius"),
            "radiusEnd": num(o["radiusEnd"], "orbit.radiusEnd") if "radiusEnd" in o else None,
            "height": None if h is None else num(h, "orbit.height"),
            "heightEnd": num(o["heightEnd"], "orbit.heightEnd") if "heightEnd" in o else None,
            "startDeg": num(o.get("startDeg", 0), "orbit.startDeg"), "endDeg": num(o.get("endDeg", 90), "orbit.endDeg"),
            "t0": num(o.get("t0", 0), "orbit.t0"), "t1": num(o.get("t1", D), "orbit.t1"),
            "ease": o.get("ease", "linear"), "fov": o.get("fov")})
    shakes = []
    for j, s in enumerate(as_list(cam.get("shake"))):
        check_keys(s, {"t0", "t1", "amp", "freq", "roll", "ramp", "seed", "comment"}, f"camera.shake[{j}]")
        shakes.append({"t0": num(s.get("t0", 0), "shake.t0"), "t1": num(s.get("t1", D), "shake.t1"),
                       "amp": num(s.get("amp", 0.03), "shake.amp"), "freq": num(s.get("freq", 1.5), "shake.freq"),
                       "roll": num(s.get("roll", 0.4), "shake.roll"), "ramp": num(s.get("ramp", 0.3), "shake.ramp"),
                       "seed": num(s.get("seed", j), "shake.seed")})
    fov0 = lens_fov(num(cam["lens"], "camera.lens")) if "lens" in cam else num(cam.get("fov", 35), "camera.fov")
    vf = cam.get("viewFrame", size or [1280, 720])
    return {"projection": proj, "fov": fov0, "viewFrame": [num(vf[0], "camera.viewFrame"), num(vf[1], "camera.viewFrame")],
            "near": num(cam.get("near", 0.05), "camera.near"), "far": num(cam.get("far", 500), "camera.far"),
            "orthoHeight": None if cam.get("orthoHeight") is None else num(cam["orthoHeight"], "camera.orthoHeight"),
            "ch": ch, "orbits": orbits, "shakes": shakes}


def normalize3d(spec: dict, base_dir: Path) -> dict:
    check_keys(spec, TOP_KEYS, "spec")
    if "duration" not in spec:
        die("'duration' is required (seconds; any length)")
    D = num(spec["duration"], "duration")
    fps = num(spec.get("fps", 24), "fps")
    default_ease = spec.get("defaultEase", "easeInOutCubic")
    env_name = spec.get("environment", spec.get("lighting", "studio"))
    if env_name not in ENV_PRESETS:
        die(f"environment '{env_name}' unknown; use one of: {', '.join(ENV_PRESETS)}")
    env = ENV_PRESETS[env_name]

    style = dict(spec.get("style") or {})
    check_keys(style, STYLE_KEYS, "style")
    shading = style.get("shading", "toon" if env_name == "toon" else "standard")
    if shading not in ("standard", "toon", "flat", "unlit"):
        die(f"style.shading: standard | toon | flat (got {shading!r})")
    tone = style.get("toneMapping", "none" if shading in ("toon", "flat", "unlit") else env["toneMapping"])
    if tone not in TONE_MAPPINGS:
        die(f"style.toneMapping '{tone}' unknown; use one of: {', '.join(sorted(TONE_MAPPINGS))}")

    def outline_of(v, default_on):
        if v is None:
            v = default_on
        if isinstance(v, bool):
            v = {"visible": v}
        return {"visible": bool(v.get("visible", True)), "thickness": num(v.get("thickness", 0.004), "outline.thickness"),
                "color": v.get("color", "#1a1410"), "alpha": num(v.get("alpha", 1), "outline.alpha")}
    outline = outline_of(style.get("outline"), shading == "toon")
    steps = int(style.get("toonSteps", 3))
    ramp = style.get("toonRamp") or [round(255 * (0.35 + 0.65 * k / max(1, steps - 1))) for k in range(steps)]
    palette = style.get("palette")
    if palette is not None and (not isinstance(palette, list) or not 1 < len(palette) <= 32):
        die("style.palette: a list of 2..32 colours (hex)")
    filt = []
    for k, f in (("saturation", "saturate"), ("contrast", "contrast"), ("brightness", "brightness")):
        if style.get(k) is not None:
            filt.append(f"{f}({num(style[k], 'style.' + k):g})")

    bg = spec.get("background", env["background"])
    transparent = bg == "transparent"

    ground = spec.get("ground", {})
    if ground is False:
        ground = {"type": "none"}
    if ground is True:
        ground = {}
    check_keys(ground, GROUND_KEYS, "ground")
    gtype = ground.get("type", "solid" if ground.get("color") else "shadow")
    if gtype not in ("shadow", "solid", "none"):
        die(f"ground.type: shadow | solid | none (got {gtype!r})")
    grid = ground.get("grid", False)
    if grid is True:
        grid = {}
    if isinstance(grid, dict):
        grid = {"size": num(grid.get("size", 20), "grid.size"), "divisions": int(grid.get("divisions", 20)),
                "color": grid.get("color", "#888888"), "color2": grid.get("color2", grid.get("color", "#555555")),
                "opacity": num(grid.get("opacity", 0.5), "grid.opacity")}
    shadows = bool(style.get("shadows", ground.get("shadow", gtype != "none")))

    fog = spec.get("fog")
    if fog is True:
        fog = {}
    if isinstance(fog, dict):
        fog = {"color": fog.get("color") or first_color(bg) or env["fog"],
               "near": num(fog.get("near", 10), "fog.near"), "far": num(fog.get("far", 60), "fog.far"),
               "density": None if fog.get("density") is None else num(fog["density"], "fog.density")}
    else:
        fog = None

    lights = [dict(l) for l in env["lights"]] + [dict(l) for l in as_list(spec.get("lights"))]
    for l in lights:
        if l.get("position") is not None:
            l["position"] = vec3(l["position"], "lights.position")
        if l.get("target") is not None:
            l["target"] = vec3(l["target"], "lights.target")

    files: dict = {}
    models = [norm_model(m, i, base_dir, D, default_ease, files, fps) for i, m in enumerate(as_list(spec.get("models")))]
    ids = [m["id"] for m in models]
    if len(set(ids)) != len(ids):
        die(f"model ids must be unique: {ids}")
    camera = norm_camera(spec.get("camera"), D, default_ease, ids[0] if ids else None, spec.get("size", [1280, 720]))
    refs = [v for ch in camera["ch"].values() for k in ch for v in [k["v"]] if isinstance(v, dict)]
    refs += [o[x] for o in camera["orbits"] for x in ("center", "target") if isinstance(o[x], dict)]
    for r in refs:
        if r["model"] not in ids:
            die(f"camera refers to model '{r['model']}' but models are: {', '.join(ids) or '(none)'}")

    # ---- everything 2D goes through film.py's normalize(): same fields, same behaviour ----
    svg_layers = []
    for where in ("backgroundSvg", "overlaySvg"):
        for j, lay in enumerate(as_list(spec.get(where))):
            if isinstance(lay, str):
                lay = {"svg": lay}
            lay = dict(lay)
            extra = {k: lay.pop(k) for k in list(lay) if k in SVG_LAYER_EXTRA}
            lay.setdefault("background", "transparent")
            lay["duration"] = D
            lay["name"] = f"{where}[{j}]"
            svg_layers.append((where, lay, extra))
    film_spec = {k: spec[k] for k in ("subtitles", "subtitleStyle", "titles", "audio", "music", "lipsync",
                                      "fade", "crf", "loudness", "defaultEase", "letterbox") if k in spec}
    film_spec.update({"fps": fps, "size": spec.get("size", [1280, 720]), "duration": D,
                      "scenes": [lay for _, lay, _ in svg_layers],
                      "grain": style.get("grain", spec.get("grain", 0))})
    norm = film.normalize(film_spec, base_dir, allow_no_svg=True)
    for sc, (where, _, extra) in zip(norm["scenes"], svg_layers):
        sc["start"], sc["end"] = 0.0, D + 1e6      # layers span the whole film (not sequential shots)
        sc["_layer"] = {"where": where, "blend": extra.get("blend", "normal"),
                        "opacity": float(extra.get("opacity", 1))}
    norm["duration"] = D
    norm["background"] = "transparent" if transparent else css_background(bg)
    norm["transparent"] = transparent
    norm["files"] = files
    norm["three"] = {
        "environment": env_name, "envIntensity": float(env["envIntensity"]), "lights": lights,
        "models": models, "camera": camera, "fog": fog, "shadows": shadows,
        "ground": {"type": gtype, "color": ground.get("color", "#9a8f7e"),
                   "radius": None if ground.get("radius", ground.get("size")) is None
                   else num(ground.get("radius", ground.get("size")), "ground.radius"),
                   "y": num(ground.get("y", 0), "ground.y"),
                   "shadowOpacity": num(ground.get("shadowOpacity", 0.35), "ground.shadowOpacity"),
                   "shadowArea": None if ground.get("shadowArea") is None else num(ground["shadowArea"], "ground.shadowArea"),
                   "grid": grid or None},
        "style": {"shading": shading, "toonRamp": [int(v) for v in ramp], "outline": outline,
                  "toneMapping": tone, "exposure": num(style.get("exposure", env["exposure"]), "style.exposure"),
                  "palette": palette, "paletteMix": num(style.get("paletteMix", 1), "style.paletteMix"),
                  "bloom": norm_bloom(style.get("bloom")),
                  "vignette": num(style.get("vignette", 0), "style.vignette"),
                  "filter": " ".join(filt)},
    }
    for m in models:
        m["shading"] = m["shading"] or shading
        m["outline"] = outline_of(m["outline"], outline["visible"]) if m["outline"] is not None else outline
    if not models:
        warn("no 'models' -- rendering only background / SVG layers / titles")
    return norm


# ----------------------------------------------------------------------------------------
# In-page 3D runtime (ES module). Runs after film.py's overlay runtime (subtitles, titles,
# fade, SVG layers) and wraps its applyFrame.
# ----------------------------------------------------------------------------------------
MODULE_JS = r"""
const S = window.__SPEC__, T = S.three, [W, H] = S.size;
const D2R = Math.PI / 180, PI = Math.PI;
const easeFn = window.__filmEase;
const overlayFrame = window.applyFrame;
const clamp01 = x => Math.max(0, Math.min(1, x));
const lerp = (a, b, u) => a + (b - a) * u;
const fail = m => { throw new Error(m); };
const chan = keys => (keys || []).map(k => ({ t: k.t, v: k.v, f: easeFn(k.e) }));
function sampleV(ch, t, res) {          // ease of key B shapes the A->B segment (as in film.py)
  res = res || (v => v);
  const n = ch.length;
  if (t <= ch[0].t) return res(ch[0].v).slice();
  if (t >= ch[n - 1].t) return res(ch[n - 1].v).slice();
  let i = 0; while (i < n - 2 && ch[i + 1].t <= t) i++;
  const a = ch[i], b = ch[i + 1], u = b.t > a.t ? (t - a.t) / (b.t - a.t) : 1, e = b.f(u);
  const va = res(a.v), vb = res(b.v);
  return va.map((x, k) => x + (vb[k] - x) * e);
}
function envelope(s, t) {
  if (t < s.t0 || t > s.t1) return 0;
  const r = s.ramp; const e = r > 0 ? Math.min(1, (t - s.t0) / r, (s.t1 - t) / r) : 1;
  return -(Math.cos(PI * Math.max(0, e)) - 1) / 2;
}

async function main() {
  let THREE, GLTFLoader, DRACOLoader, MeshoptDecoder, OutlineEffect, RoomEnvironment, SkeletonUtils;
  try {
    const m = await Promise.all([import('three'), import('three/addons/loaders/GLTFLoader.js'),
      import('three/addons/loaders/DRACOLoader.js'), import('three/addons/libs/meshopt_decoder.module.js'),
      import('three/addons/effects/OutlineEffect.js'), import('three/addons/environments/RoomEnvironment.js'),
      import('three/addons/utils/SkeletonUtils.js')]);
    THREE = m[0]; GLTFLoader = m[1].GLTFLoader; DRACOLoader = m[2].DRACOLoader; MeshoptDecoder = m[3].MeshoptDecoder;
    OutlineEffect = m[4].OutlineEffect; RoomEnvironment = m[5].RoomEnvironment; SkeletonUtils = m[6];
  } catch (e) { fail(`could not load three.js from ${T.threeBase} (${e.message}). Offline? Use --three <dir of an npm 'three' package>`); }

  // ---------------- renderer ----------------
  const canvas = document.getElementById('c3d');
  let renderer;
  try { renderer = new THREE.WebGLRenderer({ canvas, antialias: true, alpha: true, preserveDrawingBuffer: true, powerPreference: 'high-performance' }); }
  catch (e) { fail('WebGL context could not be created: ' + e.message); }
  renderer.setPixelRatio(window.devicePixelRatio || 1);
  renderer.setSize(W, H, false);
  renderer.setClearColor(0x000000, 0);
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  const st = T.style;
  const TM = { none: THREE.NoToneMapping, linear: THREE.LinearToneMapping, reinhard: THREE.ReinhardToneMapping,
    cineon: THREE.CineonToneMapping, aces: THREE.ACESFilmicToneMapping, agx: THREE.AgXToneMapping, neutral: THREE.NeutralToneMapping };
  renderer.toneMapping = TM[st.toneMapping]; renderer.toneMappingExposure = st.exposure;
  const lightScale = st.toneMapping === 'none' ? st.exposure : 1;   // exposure without tone mapping = light gain
  renderer.shadowMap.enabled = T.shadows; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  if (st.filter) canvas.style.filter = st.filter;
  const gl = renderer.getContext(), dbg = gl.getExtension('WEBGL_debug_renderer_info');
  const info = { renderer: dbg ? gl.getParameter(dbg.UNMASKED_RENDERER_WEBGL) : gl.getParameter(gl.RENDERER), three: THREE.REVISION, models: [] };

  const scene = new THREE.Scene();
  if (T.fog) scene.fog = T.fog.density != null ? new THREE.FogExp2(T.fog.color, T.fog.density) : new THREE.Fog(T.fog.color, T.fog.near, T.fog.far);
  if (T.envIntensity > 0) {
    const pm = new THREE.PMREMGenerator(renderer);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    scene.environmentIntensity = T.envIntensity * lightScale; pm.dispose();
  }
  const ramp = new THREE.DataTexture(new Uint8Array(st.toonRamp), st.toonRamp.length, 1, THREE.RedFormat);
  ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.generateMipmaps = false; ramp.unpackAlignment = 1; ramp.needsUpdate = true;
  const noOutline = { visible: false };

  // ---------------- models ----------------
  const loader = new GLTFLoader();
  const draco = new DRACOLoader(); draco.setDecoderPath(T.dracoPath);
  loader.setDRACOLoader(draco); loader.setMeshoptDecoder(MeshoptDecoder);
  try {                                   // KTX2 / Basis textures (KHR_texture_basisu, e.g. ARKit face scans)
    const { KTX2Loader } = await import('three/addons/loaders/KTX2Loader.js');
    const ktx2 = new KTX2Loader().setTranscoderPath(T.threeBase + 'examples/jsm/libs/basis/').detectSupport(renderer);
    loader.setKTX2Loader(ktx2);
  } catch (e) { console.warn('KTX2Loader unavailable: ' + e.message); }
  const cache = new Map();
  const load = m => {
    if (!cache.has(m.url)) cache.set(m.url, loader.loadAsync(m.url).catch(e => fail(`model '${m.id}': could not load ${m.file}: ${(e && e.message) || e}`)));
    return cache.get(m.url);
  };
  const gltfs = await Promise.all(T.models.map(load));
  const used = new Set(), byId = {};
  function findClip(anims, name, mid) {
    const low = s => s.toLowerCase(), san = s => low(s).replace(/[^a-z0-9]+/g, '_');
    let c = anims.find(a => a.name === name) || anims.find(a => low(a.name) === low(name))
         || anims.find(a => san(a.name) === san(name)) || anims.find(a => a.name.split('|').includes(name));
    if (!c && /^#\d+$/.test(name)) c = anims[+name.slice(1)];
    if (!c) fail(`model '${mid}': no animation clip '${name}'. Clips in this file: ` +
                 (anims.map(a => `${a.name} (${a.duration.toFixed(2)}s)`).join(', ') || '(none -- not rigged/animated?)'));
    return c;
  }
  function stripRootMotion(clip, root, axes) {     // in-place: freeze the root bone's horizontal travel
    axes = typeof axes === 'string' ? axes : 'xz';
    const tracks = clip.tracks.map(tr => {
      if (!tr.name.endsWith('.position')) return tr;
      const node = root.getObjectByName(tr.name.slice(0, -9));
      if (!node || !node.isBone || (node.parent && node.parent.isBone)) return tr;
      const t2 = tr.clone(), v = t2.values, x0 = v[0], y0 = v[1], z0 = v[2];
      for (let i = 0; i < v.length; i += 3) { if (axes.includes('x')) v[i] = x0; if (axes.includes('y')) v[i + 1] = y0; if (axes.includes('z')) v[i + 2] = z0; }
      return t2;
    });
    return new THREE.AnimationClip(clip.name, clip.duration, tracks, clip.blendMode);
  }
  const models = T.models.map((m, i) => {
    const g = gltfs[i];
    const root = used.has(g) ? SkeletonUtils.clone(g.scene) : g.scene; used.add(g);
    const holder = new THREE.Group(); holder.name = 'model:' + m.id; scene.add(holder);
    if (m.fit) {                 // normalise AI/Meshy models: real height, feet on the ground, centred pivot
      const fitG = new THREE.Group(); fitG.name = 'fit:' + m.id; holder.add(fitG); fitG.add(root);
      root.updateMatrixWorld(true);
      const b = new THREE.Box3().setFromObject(root, true), sz = b.getSize(new THREE.Vector3()), c = b.getCenter(new THREE.Vector3());
      const k = m.fit.height && sz.y > 1e-6 ? m.fit.height / sz.y : 1;
      fitG.scale.setScalar(k);
      fitG.position.set(m.fit.center ? -c.x * k : 0, m.fit.ground ? -b.min.y * k : 0, m.fit.center ? -c.z * k : 0);
      info.fits = (info.fits || []).concat([`${m.id}: ${sz.toArray().map(v => v.toFixed(2)).join('x')} -> x${k.toFixed(3)}`]);
    } else holder.add(root);
    const ol = m.outline;
    const op = { thickness: ol.thickness, color: new THREE.Color(ol.color).toArray(), alpha: ol.alpha, visible: ol.visible };
    const conv = mat => {
      let n;
      const base = { name: mat.name, transparent: mat.transparent, opacity: mat.opacity, alphaTest: mat.alphaTest, side: mat.side, vertexColors: mat.vertexColors };
      if (mat.color) base.color = mat.color.clone();
      if (mat.map) base.map = mat.map;
      if (mat.alphaMap) base.alphaMap = mat.alphaMap;
      if (m.shading === 'toon') {
        const p = Object.assign({ gradientMap: ramp }, base);
        if (mat.emissive) p.emissive = mat.emissive.clone();
        if (mat.emissiveMap) p.emissiveMap = mat.emissiveMap;
        if (mat.normalMap) p.normalMap = mat.normalMap;
        n = new THREE.MeshToonMaterial(p);
      } else if (m.shading === 'flat' || m.shading === 'unlit') n = new THREE.MeshBasicMaterial(base);
      else n = mat.clone();
      const ov = (m.materials || {})[mat.name] || (m.materials || {})['*'];
      if (ov) {
        if (ov.color && n.color) { n.color.set(ov.color); if (!ov.keepMap) n.map = null; }
        if (ov.emissive && n.emissive) n.emissive.set(ov.emissive);
        if (ov.emissiveIntensity != null && 'emissiveIntensity' in n) n.emissiveIntensity = ov.emissiveIntensity;
        if (ov.metalness != null && 'metalness' in n) n.metalness = ov.metalness;
        if (ov.roughness != null && 'roughness' in n) n.roughness = ov.roughness;
        if (ov.opacity != null) { n.opacity = ov.opacity; n.transparent = ov.opacity < 1; }
        n.needsUpdate = true;
      }
      n.userData.outlineParameters = op;
      return n;
    };
    const bones = [];
    root.traverse(o => {
      if (o.isBone) bones.push(o.name);
      if (!o.isMesh) return;
      o.castShadow = m.castShadow; o.receiveShadow = m.receiveShadow;
      o.frustumCulled = false;            // skinned meshes are culled by bind-pose bounds otherwise
      o.material = Array.isArray(o.material) ? o.material.map(conv) : conv(o.material);
    });
    const mixer = new THREE.AnimationMixer(root);
    const segs = m.clips.map(c => {
      let clip = findClip(g.animations, c.name, m.id);
      clip = c.inPlace ? stripRootMotion(clip, root, c.inPlace) : clip.clone();   // one action per segment
      const action = mixer.clipAction(clip);
      action.setLoop(THREE.LoopRepeat, Infinity); action.play(); action.setEffectiveWeight(0);
      return Object.assign({}, c, { action, dur: clip.duration, fe: easeFn(c.fadeEase) });
    });
    const M = { m, root, holder, mixer, segs, bones, ch: {} };
    const normMorph = k => k.split('.').pop().toLowerCase().replace(/[^a-z0-9]/g, '').replace(/left$/, 'l').replace(/right$/, 'r');
    const allMorphs = new Map(), haveMorphs = new Set();
    root.traverse(n => { if (n.isMesh && n.morphTargetDictionary) for (const [k, idx] of Object.entries(n.morphTargetDictionary)) {
      haveMorphs.add(k); const nk = normMorph(k); (allMorphs.get(nk) || allMorphs.set(nk, []).get(nk)).push([n, idx]); } });
    const bindMorphNames = (names, ctx, required) => {
      const slots = {}, miss = [];
      for (const n of names) { const list = allMorphs.get(normMorph(n)); if (list) slots[n] = list; else miss.push(n); }
      if (required && names.size && miss.length === names.size) fail(`model '${m.id}' ${ctx}: none of the morph targets [${[...names].join(', ')}] exist. ` +
        `Morph targets in the model: ${[...haveMorphs].join(', ') || '(none)'}`);
      if (miss.length) info.warnings = (info.warnings || []).concat([`model '${m.id}' ${ctx}: morph targets not in model (ignored): ${miss.join(', ')}`]);
      return slots;
    };
    const drivenMorphs = new Map();
    const trackDriven = slots => { for (const list of Object.values(slots)) for (const pair of list) drivenMorphs.set(pair[0].uuid + ':' + pair[1], pair); };
    M.lips = m.lips.map(L => {                    // bind morph names / jaw bone once
      const o = { L };
      if (L.jaw) {
        o.bone = root.getObjectByName(L.jaw.bone);
        if (!o.bone) fail(`model '${m.id}' lipsync: no bone '${L.jaw.bone}'. Bones: ${bones.join(', ') || '(none)'}`);
        o.base = o.bone.quaternion.clone();
        const ax = L.jaw.axis.replace('-', ''); o.axis = new THREE.Vector3(ax === 'x' ? 1 : 0, ax === 'y' ? 1 : 0, ax === 'z' ? 1 : 0);
        o.sign = L.jaw.axis.startsWith('-') ? -1 : 1;
      } else {
        const names = new Set(); for (const v of Object.values(L.morphs)) for (const n of Object.keys(v)) names.add(n);
        o.slots = bindMorphNames(names, 'lipsync', true);
        trackDriven(o.slots);
      }
      return o;
    });
    M.exprs = (m.expressions || []).map(E => {
      const slots = bindMorphNames(new Set(Object.keys(E.morphs)), 'expressions', false);
      trackDriven(slots);
      return { E, slots, fe: easeFn(E.ease) };
    });
    M.blink = m.blink ? { B: m.blink, slots: bindMorphNames(new Set(['eyeBlinkLeft', 'eyeBlinkRight']), 'blink', false) } : null;
    if (M.blink) trackDriven(M.blink.slots);
    M.drivenMorphs = [...drivenMorphs.values()];
    M.pose = (m.pose || []).map(P => {            // additive bone rotations (pose overrides)
      const bone = root.getObjectByName(P.bone);
      if (!bone) fail(`model '${m.id}' pose: no bone '${P.bone}'. Bones: ${bones.join(', ') || '(none)'}`);
      return { P, bone, base: bone.quaternion.clone(), fe: easeFn(P.ease), ke: (P.keys || []).map(k => easeFn(k.ease)) };
    });
    for (const [k, v] of Object.entries(m.ch)) M.ch[k] = chan(v);
    byId[m.id] = M;
    info.models.push({ id: m.id, clips: g.animations.map(a => [a.name, +a.duration.toFixed(3)]), bones: bones.length });
    return M;
  });

  function applyModel(M, t) {
    const m = M.m, h = M.holder;
    h.position.fromArray(M.ch.position ? sampleV(M.ch.position, t) : m.position);
    for (const b of (m.bob || [])) {               // procedural walk bob (up at mid-stance, down at each contact)
      if (t < b.t0 || t > b.t1) continue;
      const f = b.fade > 0 ? Math.min(clamp01((t - b.t0) / b.fade), clamp01((b.t1 - t) / b.fade)) : 1;
      h.position.y += f * b.amp * Math.sin(2 * PI * ((t - b.t0) / b.period + b.phase));
    }
    const r = M.ch.rotation ? sampleV(M.ch.rotation, t) : m.rotation;
    h.rotation.set(r[0] * D2R, r[1] * D2R, r[2] * D2R);
    h.scale.fromArray(M.ch.scale ? sampleV(M.ch.scale, t) : m.scale);
    h.visible = t >= m.t0 && t <= m.t1;
    for (const sg of M.segs) {
      let w = 0;
      if (t >= sg.t0 && t <= sg.t1) {
        w = sg.weight;
        if (sg.fadeIn > 0) w *= sg.fe(clamp01((t - sg.t0) / sg.fadeIn));
        if (sg.fadeOut > 0) w *= sg.fe(clamp01((sg.t1 - t) / sg.fadeOut));
        let ct = sg.from + (t - sg.t0) * sg.speed;
        const d = sg.dur;
        if (d <= 0) ct = 0;
        else if (sg.loop) ct = ((ct % d) + d) % d;
        else ct = Math.min(Math.max(ct, 0), d * (1 - 1e-6));    // hold the last pose (LoopRepeat would wrap at d)
        sg.action.time = ct;
      }
      sg.action.enabled = true;
      sg.action.setEffectiveWeight(w);
    }
    for (const o of M.lips) if (o.bone) o.bone.quaternion.copy(o.base);    // jaw: start from the bind pose
    for (const o of M.pose) o.bone.quaternion.copy(o.base);                 // pose bones too (no accumulation)
    M.mixer.update(0);       // evaluate every action at the .time set above -- no internal clock
    for (const [mesh, idx] of (M.drivenMorphs || [])) mesh.morphTargetInfluences[idx] = 0;
    // Merge lip-sync across all lines so earlier lines are never overwritten by later lines at rest.
    const lipWeights = new Map(), jawBest = new Map();
    let speechActivity = 0;
    for (const o of M.lips) {                      // lip-sync on top of the clip pose (~60 ms blend between shapes)
      const segs = o.L.segs; let cur = 'rest', prev = 'rest', u = 1;
      for (let i = 0; i < segs.length; i++) if (t >= segs[i][0] && t < segs[i][1]) {
        cur = segs[i][2]; prev = i > 0 && segs[i - 1][1] >= segs[i][0] - 1e-6 ? segs[i - 1][2] : 'rest';
        u = clamp01((t - segs[i][0]) / 0.06); break; }
      if (cur === 'rest' && segs.length) {         // closing after the last shape / in long gaps
        let j = -1; for (let i = 0; i < segs.length; i++) if (segs[i][1] <= t) j = i;
        if (j >= 0 && segs[j][2] !== 'rest') { prev = segs[j][2]; u = clamp01((t - segs[j][1]) / 0.06); }
      }
      if (cur !== 'rest') speechActivity = 1;
      else if (prev !== 'rest') speechActivity = Math.max(speechActivity, 1 - u);
      if (o.bone) {
        const op = o.L.jaw.open, a = (op[prev] ?? 0) + ((op[cur] ?? 0) - (op[prev] ?? 0)) * u;
        const prevJ = jawBest.get(o.bone);
        if (!prevJ || a > prevJ.a) jawBest.set(o.bone, { o, a });
      } else {
        const A = o.L.morphs[prev] || {}, B = o.L.morphs[cur] || {};
        for (const [n, list] of Object.entries(o.slots)) {
          const w = (A[n] ?? 0) + ((B[n] ?? 0) - (A[n] ?? 0)) * u;
          for (const [mesh, idx] of list) {
            const k = mesh.uuid + ':' + idx;
            const prevW = lipWeights.get(k);
            if (!prevW || w > prevW.w) lipWeights.set(k, { mesh, idx, w });
          }
        }
      }
    }
    for (const { o, a } of jawBest.values()) {
      o.bone.quaternion.multiply(new THREE.Quaternion().setFromAxisAngle(o.axis, o.sign * a * o.L.jaw.deg * D2R));
    }
    for (const { mesh, idx, w } of lipWeights.values()) mesh.morphTargetInfluences[idx] = w;
    // Additive facial expressions (attenuate conflicting jaw/press morphs slightly during speech so lip-sync stays clear)
    for (const o of (M.exprs || [])) {
      const E = o.E; if (t < E.t0 || t > E.t1) continue;
      let ew = E.weight;
      if (E.fadeIn > 0) ew *= o.fe(clamp01((t - E.t0) / E.fadeIn));
      if (E.fadeOut > 0) ew *= o.fe(clamp01((E.t1 - t) / E.fadeOut));
      if (ew <= 0) continue;
      for (const [n, list] of Object.entries(o.slots)) {
        const nl = n.toLowerCase();
        const damp = speechActivity > 0 && (nl.includes('jawopen') || nl.includes('mouthpress') || nl.includes('mouthclose')) ? (1 - 0.65 * speechActivity) : 1;
        const add = (E.morphs[n] ?? 0) * ew * damp;
        for (const [mesh, idx] of list) mesh.morphTargetInfluences[idx] = clamp01((mesh.morphTargetInfluences[idx] || 0) + add);
      }
    }
    // Automatic or timed eye blinking (fast close 40%, slower open 60%)
    if (M.blink) {
      const B = M.blink.B, d = B.duration || 0.16;
      if ((B.t0 == null || t >= B.t0) && (B.t1 == null || t <= B.t1)) {
        let times = B.times;
        if (!times) {
          const ev = B.every || 3.4, off = B.offset ?? 0.7, jit = B.jitter ?? 0.3, k0 = Math.floor((t - off) / ev);
          times = [];
          for (let i = k0 - 1; i <= k0 + 1; i++) if (i >= 0) {
            const h_ = Math.abs(Math.sin(i * 127.1 + 311.7) * 43758.5453) % 1;
            times.push(off + i * ev + (h_ - 0.5) * jit * ev);
          }
        }
        let c = 0;
        const blClose = easeFn('easeOutQuad'), blOpen = easeFn('easeInOutQuad');
        for (const tb of times) {
          const u = (t - tb) / d;
          if (u >= 0 && u <= 1) c = Math.max(c, u < 0.4 ? blClose(u / 0.4) : 1 - blOpen((u - 0.4) / 0.6));
        }
        if (c > 0) for (const list of Object.values(M.blink.slots))
          for (const [mesh, idx] of list) mesh.morphTargetInfluences[idx] = clamp01((mesh.morphTargetInfluences[idx] || 0) + c * (B.weight ?? 1));
      }
    }
    for (const o of M.pose) {                      // pose overrides on top of clip + lip-sync, in bone space
      const P = o.P; if (t < P.t0 || t > P.t1) continue;
      let w = P.weight;
      if (P.fadeIn > 0) w *= o.fe(clamp01((t - P.t0) / P.fadeIn));
      if (P.fadeOut > 0) w *= o.fe(clamp01((P.t1 - t) / P.fadeOut));
      if (w <= 0) continue;
      let r = P.rot;
      if (P.keys && P.keys.length) {               // keyframed bone animation
        const K = P.keys; let i = 0;
        if (t <= K[0].t) r = K[0].rot; else if (t >= K[K.length - 1].t) r = K[K.length - 1].rot;
        else { while (K[i + 1].t < t) i++; const u = o.ke[i + 1]((t - K[i].t) / Math.max(1e-6, K[i + 1].t - K[i].t));
               r = K[i].rot.map((x, j) => x + (K[i + 1].rot[j] - x) * u); }
      }
      if (P.cycle) {                              // looping keys, Catmull-Rom through the wrapped neighbours
        const C = P.cycle, K = C.keys, n = K.length;
        const ph = (((t - P.t0) / C.period + C.phase) % 1 + 1) % 1;
        let i = n - 1; for (let k = 0; k < n; k++) if (K[k][0] <= ph) i = k;
        const j = (i + 1) % n, h = (i - 1 + n) % n, l = (j + 1) % n;
        const p0 = K[i][0], p1 = K[j][0] + (j <= i ? 1 : 0), u = (ph + (ph < p0 ? 1 : 0) - p0) / Math.max(1e-6, p1 - p0);
        const cr = (a, b, c, d) => 0.5 * ((2 * b) + (-a + c) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (-a + 3 * b - 3 * c + d) * u * u * u);
        r = r.map((x, q) => x + cr(K[h][1][q], K[i][1][q], K[j][1][q], K[l][1][q]));
      }
      if (P.wave) { const s = Math.sin(2 * PI * (t - P.t0) / P.wave.period + P.wave.phase * D2R); r = r.map((x, j) => x + P.wave.amp[j] * s); }
      if (P.mode === 'set') {                       // replace the clip on this bone: bind pose * rot, blended by w
        const q = o.base.clone().multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(r[0] * D2R, r[1] * D2R, r[2] * D2R)));
        o.bone.quaternion.slerp(q, Math.min(1, w));
      } else o.bone.quaternion.multiply(new THREE.Quaternion().setFromEuler(
        new THREE.Euler(r[0] * w * D2R, r[1] * w * D2R, r[2] * w * D2R)));
    }
  }

  // ---------------- scene bounds (auto camera, light distance, shadow box) ----------------
  for (const M of models) applyModel(M, 0);
  scene.updateMatrixWorld(true);
  const box = new THREE.Box3();
  for (const M of models) {
    const b = new THREE.Box3().setFromObject(M.holder, true);
    M.centerLocal = M.holder.worldToLocal(b.getCenter(new THREE.Vector3()));
    M.height = b.max.y - b.min.y; M.width = Math.max(b.max.x - b.min.x, b.max.z - b.min.z); M.widthX = b.max.x - b.min.x;
    M.framing = M.m.framing;
    if (M.framing === 'auto') {      // rigged with legs/hips -> body; unrigged and roughly as deep/wide as tall -> head
      const dims = [b.max.x - b.min.x, M.height, b.max.z - b.min.z], mn = Math.min(...dims), mx = Math.max(...dims);
      M.framing = M.bones.some(n => /hips|pelvis|spine|thigh|leg/i.test(n)) ? 'body' : (mn / mx > 0.55 ? 'head' : 'body');
      info.framing = (info.framing || []).concat([`${M.m.id}: ${M.framing} (auto; set models[].framing to override)`]);
    }
    const im = info.models.find(x => x.id === M.m.id); im.size = b.getSize(new THREE.Vector3()).toArray().map(v => +v.toFixed(3));
    box.union(b);
    for (const k of (M.m.ch.position || [])) {    // include where the model walks to
      const d = new THREE.Vector3().fromArray(k.v).sub(M.holder.position);
      box.union(b.clone().translate(d));
    }
  }
  if (box.isEmpty()) box.set(new THREE.Vector3(-1, 0, -1), new THREE.Vector3(1, 2, 1));
  const size = box.getSize(new THREE.Vector3()), center = box.getCenter(new THREE.Vector3());
  const radius = Math.max(0.5, size.length() / 2);
  info.bounds = { min: box.min.toArray().map(v => +v.toFixed(3)), max: box.max.toArray().map(v => +v.toFixed(3)) };
  const C = T.camera;
  const mainBox = models.length ? new THREE.Box3().setFromObject(models[0].holder, true) : box;
  const mSize = mainBox.getSize(new THREE.Vector3()), mCenter = mainBox.getCenter(new THREE.Vector3());
  const autoTarget = [mCenter.x, mainBox.min.y + mSize.y * 0.55, mCenter.z];
  const autoDist = (Math.max(mSize.y, mSize.x * H / W) / 2) / Math.tan(C.fov * D2R / 2) * 1.5;
  const autoPos = [autoTarget[0], autoTarget[1] + mSize.y * 0.12, autoTarget[2] + autoDist];

  // ---------------- lights ----------------
  for (const L of T.lights) {
    const I = L.intensity * lightScale;
    let l;
    switch (L.type) {
      case 'hemisphere': l = new THREE.HemisphereLight(L.color, L.groundColor || '#444444', I); break;
      case 'ambient': l = new THREE.AmbientLight(L.color, I); break;
      case 'directional': l = new THREE.DirectionalLight(L.color, I); break;
      case 'point': l = new THREE.PointLight(L.color, I, L.distance || 0, L.decay ?? 2); break;
      case 'spot': l = new THREE.SpotLight(L.color, I, L.distance || 0, (L.angle ?? 30) * D2R, L.penumbra ?? 0.3, L.decay ?? 2); break;
      default: fail(`lights: unknown type '${L.type}' (hemisphere, ambient, directional, point, spot)`);
    }
    if (L.dir) {
      l.position.copy(center).add(new THREE.Vector3().fromArray(L.dir).normalize().multiplyScalar(Math.max(10, radius * 4)));
      if (l.target) l.target.position.copy(center);
    } else if (L.position) l.position.fromArray(L.position);
    if (l.target) { if (L.target) l.target.position.fromArray(L.target); scene.add(l.target); }
    if (L.castShadow && T.shadows && l.shadow) {
      l.castShadow = true;
      l.shadow.mapSize.set(2048, 2048);
      l.shadow.bias = -0.0004; l.shadow.normalBias = 0.02 * radius / 2;
      const sc = l.shadow.camera, a = T.ground.shadowArea || radius * 1.4;
      if (sc.isOrthographicCamera) { sc.left = -a; sc.right = a; sc.top = a; sc.bottom = -a; }
      sc.near = 0.1; sc.far = Math.max(50, radius * 12); sc.updateProjectionMatrix();
    }
    scene.add(l);
  }

  // ---------------- ground / grid ----------------
  const G = T.ground;
  if (G.type !== 'none') {
    const R = G.radius || Math.max(20, radius * 8);
    let mat;
    if (G.type === 'shadow') mat = new THREE.ShadowMaterial({ opacity: G.shadowOpacity });
    else if (st.shading === 'toon') mat = new THREE.MeshToonMaterial({ color: G.color, gradientMap: ramp });
    else if (st.shading === 'flat' || st.shading === 'unlit') mat = new THREE.MeshBasicMaterial({ color: G.color });
    else mat = new THREE.MeshStandardMaterial({ color: G.color, roughness: 1, metalness: 0 });
    mat.userData.outlineParameters = noOutline;
    const ground = new THREE.Mesh(new THREE.CircleGeometry(R, 128), mat);
    ground.rotation.x = -PI / 2; ground.position.y = G.y; ground.receiveShadow = true;
    scene.add(ground);
  }
  if (G.grid) {
    const g = new THREE.GridHelper(G.grid.size, G.grid.divisions, G.grid.color, G.grid.color2);
    g.position.y = G.y + 0.002; g.material.transparent = true; g.material.opacity = G.grid.opacity;
    g.material.userData.outlineParameters = noOutline;
    scene.add(g);
  }

  // ---------------- camera ----------------
  const persp = C.projection !== 'orthographic';
  const camera = persp ? new THREE.PerspectiveCamera(C.fov, W / H, C.near, C.far) : new THREE.OrthographicCamera(-1, 1, 1, -1, C.near, C.far);
  const camCh = {}; for (const [k, v] of Object.entries(C.ch)) camCh[k] = chan(v);
  const orbits = C.orbits.map(o => Object.assign({}, o, { f: easeFn(o.ease) }));
  const tmp = new THREE.Vector3();
  // head / bust subjects: [visible height x subject height, target height as a fraction from the bottom]
  const SHOT_TABLES = {
    head: { establishing: [8, .5], 'extreme-wide': [8, .5], wide: [3, .5], long: [3, .5], full: [1.4, .5],
            'medium-full': [1.25, .5], cowboy: [1.25, .5], medium: [1.1, .5], 'medium-close': [.85, .47],
            close: [.62, .42], 'close-up': [.62, .42], 'extreme-close': [.34, .51] },
    bust: { establishing: [8, .5], 'extreme-wide': [8, .5], wide: [3, .5], long: [3, .5], full: [1.3, .5],
            'medium-full': [1.15, .5], cowboy: [1.15, .5], medium: [1, .52], 'medium-close': [.8, .6],
            close: [.55, .72], 'close-up': [.55, .72], 'extreme-close': [.2, .8] } };
  const FOCUS = { head: { eyes: .51, mouth: .17, center: .5 }, bust: { eyes: .8, mouth: .66, center: .5 },
                  body: { eyes: .935, mouth: .9, center: .5 } };
  function resolveShot(v) {    // auto-framing from the subject's box: span, headroom, distance, angle
    const M = byId[v.model]; M.holder.localToWorld(tmp.copy(M.centerLocal));
    const h = M.height, cy = tmp.y, top = cy + h / 2, bot = cy - h / 2, cx = tmp.x, cz = tmp.z;
    const tab = SHOT_TABLES[M.framing];
    let span, ty;
    if (tab) {
      const [k, yf] = tab[v.shot]; span = k * h;
      if (k >= 1) span = Math.max(span, M.widthX * 1.15 * H / W);
      ty = bot + (v.focus ? FOCUS[M.framing][v.focus] : yf) * h;
    } else {
      span = v.span * h;
      if (v.anchor === 'center') span = Math.max(span, M.width * 1.25 * H / W);
      ty = v.focus ? bot + FOCUS.body[v.focus] * h
         : v.anchor === 'center' ? cy : v.anchor === 'eyes' ? top - 0.065 * h : top + 0.08 * span - span / 2;
    }
    const hEff = S.letterbox ? Math.min(H, W / S.letterbox.ratio) : H;      // frame inside the cinemascope bars
    const d = (span / 2) / Math.tan(v.fov * D2R / 2) * (H / hEff), el = v.elev * D2R, az = M.holder.rotation.y + v.azimuth * D2R;
    if (v.role === 'tgt') return [cx, ty, cz];
    const y = Math.max(T.ground.y + 0.05, ty + d * Math.sin(el));
    return [cx + d * Math.sin(az) * Math.cos(el), y, cz + d * Math.cos(az) * Math.cos(el)];
  }
  function resolvePoint(v) {
    if (Array.isArray(v)) return v;
    if (v.shot) return resolveShot(v);
    const M = byId[v.model];
    if (v.bone) {
      const b = M.root.getObjectByName(v.bone);
      if (!b) fail(`camera: model '${v.model}' has no bone/node '${v.bone}'. Bones: ${M.bones.join(', ') || '(none)'}`);
      b.getWorldPosition(tmp);
    } else M.holder.localToWorld(tmp.copy(M.centerLocal));
    return [tmp.x + v.offset[0], tmp.y + v.offset[1], tmp.z + v.offset[2]];
  }
  const autoOrtho = mSize.y * 1.6;
  function applyCamera(t) {
    let pos = camCh.position ? sampleV(camCh.position, t, resolvePoint) : null;
    let tgt = camCh.target ? sampleV(camCh.target, t, resolvePoint) : null;
    let fov = camCh.fov ? sampleV(camCh.fov, t)[0] : C.fov;
    const oh = camCh.orthoHeight ? sampleV(camCh.orthoHeight, t)[0] : (C.orthoHeight || autoOrtho);
    let roll = camCh.roll ? sampleV(camCh.roll, t)[0] : 0;
    let ob = null;
    for (const o of orbits) if (t >= o.t0 && t <= o.t1) ob = o;
    if (!ob && !camCh.position && orbits.length) { ob = orbits[0]; for (const o of orbits) if (o.t1 <= t) ob = o; }
    if (ob) {
      const e = ob.f(clamp01((t - ob.t0) / Math.max(1e-6, ob.t1 - ob.t0)));
      const c = ob.center ? resolvePoint(ob.center) : autoTarget;
      const r0 = ob.radius ?? autoDist, h0 = ob.height ?? mSize.y * 0.12;
      const th = lerp(ob.startDeg, ob.endDeg, e) * D2R, R = lerp(r0, ob.radiusEnd ?? r0, e), h = lerp(h0, ob.heightEnd ?? h0, e);
      pos = [c[0] + R * Math.sin(th), c[1] + h, c[2] + R * Math.cos(th)];
      tgt = ob.target ? resolvePoint(ob.target) : c;
      if (ob.fov != null) fov = ob.fov;
    }
    pos = pos || autoPos; tgt = tgt || autoTarget;
    let sx = 0, sy = 0, sr = 0;
    for (const s of C.shakes) {
      const env = envelope(s, t); if (!env) continue;
      const f = s.freq, a = s.amp * env, ph = s.seed * 1.618;
      sx += a * (.6 * Math.sin(2 * PI * f * t + 1.3 + ph) + .4 * Math.sin(2 * PI * f * 2.31 * t + .7 + ph));
      sy += a * (.6 * Math.sin(2 * PI * f * 1.17 * t + 2.1 + ph) + .4 * Math.sin(2 * PI * f * 2.73 * t + .2 + ph));
      sr += s.roll * env * Math.sin(2 * PI * f * 0.83 * t + .5 + ph);
    }
    camera.position.fromArray(pos); camera.up.set(0, 1, 0);
    camera.lookAt(tmp.fromArray(tgt));
    if (roll + sr) camera.rotateZ((roll + sr) * D2R);
    if (sx || sy) { camera.translateX(sx); camera.translateY(sy); }
    if (persp) camera.fov = fov;
    if (persp && camCh.view) {   // lens shift: show this sub-rectangle of the full frame (matches a cropped photo plate)
      const v = sampleV(camCh.view, t), [vw, vh] = C.viewFrame;
      camera.setViewOffset(vw, vh, v[0], v[1], v[2], v[3]);
    }
    else { const hh = oh / 2, hw = hh * W / H; camera.left = -hw; camera.right = hw; camera.top = hh; camera.bottom = -hh; }
    camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  }
  // validate camera references once (clear error instead of a NaN camera)
  for (const ch of Object.values(C.ch)) for (const k of ch) if (!Array.isArray(k.v)) resolvePoint(k.v);
  for (const o of C.orbits) { if (o.center && !Array.isArray(o.center)) resolvePoint(o.center); if (o.target && !Array.isArray(o.target)) resolvePoint(o.target); }

  // ---------------- draw: optional outline + optional palette post pass ----------------
  const outline = new OutlineEffect(renderer, { defaultThickness: st.outline.thickness,
    defaultColor: new THREE.Color(st.outline.color).toArray(), defaultAlpha: st.outline.alpha, defaultKeepAlive: true });
  const anyOutline = models.some(M => M.m.outline.visible);
  const draw = () => anyOutline ? outline.render(scene, camera) : renderer.render(scene, camera);
  let post = null;
  if (st.palette) {
    const dpr = renderer.getPixelRatio();
    const rt = new THREE.WebGLRenderTarget(Math.round(W * dpr), Math.round(H * dpr), { type: THREE.HalfFloatType, samples: 4 });
    const pal = st.palette.map(c => { const k = new THREE.Color(); k.setStyle(c, THREE.NoColorSpace); return new THREE.Vector3(k.r, k.g, k.b); });
    while (pal.length < 32) pal.push(pal[pal.length - 1]);
    const mat = new THREE.ShaderMaterial({
      uniforms: { tSrc: { value: rt.texture }, pal: { value: pal }, nPal: { value: st.palette.length }, mixAmt: { value: st.paletteMix } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
      fragmentShader: `uniform sampler2D tSrc; uniform vec3 pal[32]; uniform int nPal; uniform float mixAmt; varying vec2 vUv;
        void main(){ vec4 c = texture2D(tSrc, vUv); gl_FragColor = c;
          #include <tonemapping_fragment>
          #include <colorspace_fragment>
          vec3 col = gl_FragColor.a > 0.0 ? gl_FragColor.rgb / gl_FragColor.a : gl_FragColor.rgb;
          float best = 1e9; vec3 q = col;
          for (int i = 0; i < 32; i++) { if (i >= nPal) break; vec3 d = (col - pal[i]) * vec3(0.30, 0.59, 0.11); float e = dot(d, d);
            if (e < best) { best = e; q = pal[i]; } }
          gl_FragColor.rgb = mix(col, q, mixAmt) * gl_FragColor.a; }`,
      depthTest: false, depthWrite: false, blending: THREE.NoBlending });
    const quad = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), mat); quad.frustumCulled = false;
    const ps = new THREE.Scene(); ps.add(quad);
    post = { rt, ps, cam: new THREE.Camera() };
  }

  // ---------------- optional post chain: bloom + vignette (EffectComposer; tone mapping in OutputPass) ----------------
  let composer = null;
  if ((st.bloom || st.vignette > 0) && st.palette) fail('style.bloom / style.vignette cannot be combined with style.palette');
  else if (st.bloom || st.vignette > 0) {
    let EC, PassM, UB, SP, OP;
    try {
      [EC, PassM, UB, SP, OP] = await Promise.all([import('three/addons/postprocessing/EffectComposer.js'),
        import('three/addons/postprocessing/Pass.js'), import('three/addons/postprocessing/UnrealBloomPass.js'),
        import('three/addons/postprocessing/ShaderPass.js'), import('three/addons/postprocessing/OutputPass.js')]);
    } catch (e) { fail('could not load three.js post-processing addons: ' + e.message); }
    const dpr = renderer.getPixelRatio();
    composer = new EC.EffectComposer(renderer, new THREE.WebGLRenderTarget(Math.round(W * dpr), Math.round(H * dpr),
      { type: THREE.HalfFloatType, samples: 4 }));
    class DrawPass extends PassM.Pass {       // the normal draw (with outline) into the composer's buffer
      constructor() { super(); this.needsSwap = false; }
      render(r, writeBuffer, readBuffer) { r.setRenderTarget(this.renderToScreen ? null : readBuffer); r.clear(); draw(); }
    }
    composer.addPass(new DrawPass());
    if (st.bloom) {
      // UnrealBloomPass writes alpha = 1 everywhere, which would hide the CSS/SVG background behind the canvas:
      // keep the pre-bloom alpha and restore it afterwards (glow over empty areas becomes partly opaque).
      const saved = new THREE.WebGLRenderTarget(Math.round(W * dpr), Math.round(H * dpr), { type: THREE.HalfFloatType });
      const copyQ = new PassM.FullScreenQuad(new THREE.ShaderMaterial({ uniforms: { t: { value: null } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = vec4(position.xy, 0., 1.); }',
        fragmentShader: 'uniform sampler2D t; varying vec2 vUv; void main(){ gl_FragColor = texture2D(t, vUv); }',
        depthTest: false, depthWrite: false, blending: THREE.NoBlending }));
      class SavePass extends PassM.Pass {
        constructor() { super(); this.needsSwap = false; }
        render(r, writeBuffer, readBuffer) { copyQ.material.uniforms.t.value = readBuffer.texture; r.setRenderTarget(saved); copyQ.render(r); }
      }
      composer.addPass(new SavePass());
      composer.addPass(new UB.UnrealBloomPass(new THREE.Vector2(W, H), st.bloom.strength, st.bloom.radius, st.bloom.threshold));
      const restore = new SP.ShaderPass({ uniforms: { tDiffuse: { value: null }, tSaved: { value: null } },
        vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
        fragmentShader: `uniform sampler2D tDiffuse, tSaved; varying vec2 vUv;
          void main(){ vec4 c = texture2D(tDiffuse, vUv); float a0 = texture2D(tSaved, vUv).a;
            gl_FragColor = vec4(c.rgb, clamp(max(a0, max(c.r, max(c.g, c.b))), 0., 1.)); }` });
      restore.uniforms.tSaved.value = saved.texture;    // after construction: ShaderPass clones uniform values
      composer.addPass(restore);
    }
    composer.addPass(new OP.OutputPass());
    if (st.vignette > 0) composer.addPass(new SP.ShaderPass({
      uniforms: { tDiffuse: { value: null }, amt: { value: st.vignette } },
      vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
      fragmentShader: `uniform sampler2D tDiffuse; uniform float amt; varying vec2 vUv;
        void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - 0.5; float v = smoothstep(0.8, 0.2, length(d * vec2(1.0, 0.85)) * 1.25);
          gl_FragColor = vec4(c.rgb * mix(1.0, v, amt), c.a); }` }));
  }

  const _ap = new THREE.Vector3(), _aq = new THREE.Quaternion(), _as = new THREE.Vector3();
  function applyAttach(M) {                         // props ride in a bone of another model (scale of the bone ignored)
    const A = M.m.attach, P = byId[A.to];
    if (!P) fail(`model '${M.m.id}' attach: no model '${A.to}'`);
    if (!M.abone) { M.abone = P.root.getObjectByName(A.bone); if (!M.abone) fail(`model '${M.m.id}' attach: '${A.to}' has no bone '${A.bone}'`); }
    P.holder.updateMatrixWorld(true);
    M.abone.matrixWorld.decompose(_ap, _aq, _as);
    M.holder.position.copy(new THREE.Vector3().fromArray(A.offset).applyQuaternion(_aq).add(_ap));
    M.holder.quaternion.copy(_aq).multiply(new THREE.Quaternion().setFromEuler(new THREE.Euler(A.rot[0] * D2R, A.rot[1] * D2R, A.rot[2] * D2R)));
    M.holder.visible = M.holder.visible && P.holder.visible;
  }
  function frame3d(t) {
    for (const M of models) applyModel(M, t);
    for (const M of models) if (M.m.attach) applyAttach(M);
    scene.updateMatrixWorld(true);
    applyCamera(t);
    if (composer) composer.render();
    else if (post) {
      renderer.setRenderTarget(post.rt); renderer.clear(); draw();
      renderer.setRenderTarget(null); renderer.clear(); renderer.render(post.ps, post.cam);
    } else draw();
  }
  frame3d(0);                                   // compiles shaders, uploads textures
  window.applyFrame = t => { frame3d(t); overlayFrame(t); return true; };
  window.__info3d = info;
}
main().then(() => {
  const errs = (window.__init && window.__init.errors) || [];
  if (errs.length) window.__fail3d = 'spec problems:\n  - ' + [...new Set(errs)].join('\n  - ');
  else window.__ready3d = true;
}).catch(e => { window.__fail3d = (e && e.message) || String(e); });
"""

EXTRA_CSS = """<style>
#c3d{position:absolute;left:0;top:0;width:100%;height:100%;z-index:5;display:block}
.svglayer{position:absolute;inset:0}
%s</style>"""


def build_page(norm: dict, three_base: str) -> str:
    W, H = norm["size"]
    bg_layers, fg_layers = [], []
    for s in norm["scenes"]:
        lay = s["_layer"]
        div = (f'<div class="svglayer" style="z-index:{1 if lay["where"] == "backgroundSvg" else 10};'
               f'opacity:{lay["opacity"]:g};mix-blend-mode:{lay["blend"]}">'
               f'<div class="scene" id="scene-{s["index"]}" style="background:{s["background"]}">{s["svg"]}</div></div>')
        (bg_layers if lay["where"] == "backgroundSvg" else fg_layers).append(div)
    imports = {"imports": {"three": three_base + "build/three.module.js", "three/addons/": three_base + "examples/jsm/"}}
    transparent_css = "html,body,#stage{background:transparent!important}" if norm["transparent"] else ""
    body = (EXTRA_CSS.replace("%s", transparent_css) + "".join(bg_layers) + '<canvas id="c3d"></canvas>' + "".join(fg_layers)
            + f'<script type="importmap">{json.dumps(imports)}</script>'
            + f'<script type="module">{MODULE_JS}</script>')
    page_spec = {k: v for k, v in norm.items() if k not in ("clips", "music", "files")}
    page_spec["scenes"] = [{k: v for k, v in s.items() if k not in ("svg", "_layer")} for s in norm["scenes"]]
    page_spec["three"] = dict(norm["three"], threeBase=three_base,
                              dracoPath=three_base + "examples/jsm/libs/draco/gltf/")
    spec_json = json.dumps(page_spec, ensure_ascii=False).replace("</", "<\\/")
    return film.PAGE_HTML % {"W": W, "H": H, "BG": norm["background"], "SCENES": body,
                             "SPEC": spec_json, "JS": film.RUNTIME_JS}


# ----------------------------------------------------------------------------------------
# Browser renderer (WebGL)
# ----------------------------------------------------------------------------------------
GL_FLAGS = {
    "default": [],
    "gpu": ["--ignore-gpu-blocklist", "--enable-gpu", "--use-angle=default"],
    "swiftshader": ["--use-angle=swiftshader", "--enable-unsafe-swiftshader", "--ignore-gpu-blocklist"],
}
PROBE_JS = """() => { const c = document.createElement('canvas'); const g = c.getContext('webgl2') || c.getContext('webgl');
  if (!g) return null; const e = g.getExtension('WEBGL_debug_renderer_info');
  return e ? g.getParameter(e.UNMASKED_RENDERER_WEBGL) : g.getParameter(g.RENDERER); }"""


class Renderer3D:
    def __init__(self, norm: dict, scale: float = 1.0, browser: str = "auto", gl: str = "auto",
                 three: str | None = None, timeout: float = 180, quiet: bool = False):
        from playwright.sync_api import sync_playwright
        self.norm = norm
        self.transparent = norm["transparent"]
        self._pw = sync_playwright().start()
        self._remote_cache: dict[str, bytes] = {}
        self.three_dir = None
        if three and not is_url(three):
            self.three_dir = Path(three).resolve()
            if not (self.three_dir / "build" / "three.module.js").exists():
                self.close()
                die(f"--three {three}: expected an npm 'three' package folder (with build/three.module.js)")
            three_base = f"{ORIGIN}/three/"
        else:
            three_base = (three.rstrip("/") + "/") if three else THREE_CDN
        self.browser, self.gl_mode, gl_name = self._launch(browser, gl)
        W, H = norm["size"]
        self.page = self.browser.new_page(viewport={"width": W, "height": H}, device_scale_factor=scale)
        errs = self.js_errors = []
        self.page.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
        self.page.on("pageerror", lambda e: errs.append(str(e)))
        html = build_page(norm, three_base)
        self.page.route(f"{ORIGIN}/**", lambda route: self._serve(route, html))
        self.page.goto(f"{ORIGIN}/index.html", wait_until="load")
        try:
            self.page.wait_for_function("() => window.__ready3d === true || !!window.__fail3d",
                                        timeout=timeout * 1000, polling=200)
        except Exception:
            self.close()
            die(f"3D scene not ready after {timeout:g}s (slow download?). Page messages:\n  " + "\n  ".join(errs[-8:]))
        failed = self.page.evaluate("() => window.__fail3d")
        if failed:
            self.close()
            extra = [e for e in errs if "Failed to load resource" in e or "import" in e.lower()]
            die(f"{failed}" + ("\n  " + "\n  ".join(extra[-5:]) if extra else ""))
        self.js_errors.clear()
        self.info = self.page.evaluate("() => window.__info3d")
        self.info["mode"] = f"{self.gl_mode} ({gl_name})"
        if not quiet:
            log(f"WebGL: {self.info['renderer']} | three r{self.info['three']} | launch mode: {self.gl_mode}")
            for m in self.info["models"]:
                clips = ", ".join(f"{n} ({d:g}s)" for n, d in m["clips"]) or "none"
                log(f"model '{m['id']}': size {m['size']} | {m['bones']} bones | clips: {clips}")
            for f in self.info.get("fits") or []:
                log(f"fit {f}")
            for f in self.info.get("framing") or []:
                log(f"framing {f}")
            for w in self.info.get("warnings") or []:
                warn(w)
        W, H = norm["size"]
        self.clip = {"x": 0, "y": 0, "width": W, "height": H}

    # -- browser launch with WebGL probing: default flags first, then SwiftShader --
    def _launch(self, which: str, gl: str):
        ch = self._pw.chromium
        tries = {"chromium": [{}], "chrome": [{"channel": "chrome"}], "msedge": [{"channel": "msedge"}],
                 "auto": [{}, {"channel": "chrome"}, {"channel": "msedge"}]}[which]
        modes = ["default", "swiftshader"] if gl == "auto" else [gl]
        last = None
        for mode in modes:
            for opts in tries:
                try:
                    b = ch.launch(args=GL_FLAGS[mode], **opts)
                except Exception as e:
                    last = e
                    continue
                pg = b.new_page()
                name = pg.evaluate(PROBE_JS)
                pg.close()
                if name:
                    return b, mode, name
                last = f"no WebGL with flags {GL_FLAGS[mode]}"
                b.close()
                break   # same flags on another channel will not help; try next mode
        self.close()
        die(f"could not get a WebGL context in headless Chromium ({last}). Try --gl swiftshader, "
            f"--browser chrome, or `python -m playwright install chromium`")

    def _serve(self, route, html: str):
        u = urlparse(route.request.url)
        path = unquote(u.path)
        hdr = {"Access-Control-Allow-Origin": "*", "Cache-Control": "no-store"}
        if path in ("/", "/index.html"):
            return route.fulfill(status=200, body=html, content_type="text/html; charset=utf-8", headers=hdr)
        if path == "/favicon.ico":
            return route.fulfill(status=204, body=b"", headers=hdr)
        if path.startswith("/three/") and self.three_dir:
            p = (self.three_dir / path[len("/three/"):]).resolve()
            if self.three_dir in p.parents and p.is_file():
                return route.fulfill(status=200, body=p.read_bytes(), headers=hdr,
                                     content_type="text/javascript" if p.suffix == ".js" else
                                     (mimetypes.guess_type(p.name)[0] or "application/octet-stream"))
            return route.fulfill(status=404, body=f"not found: {path}", headers=hdr)
        m = re.match(r"^/r/([ud]\d+)/(.+)$", path)
        f = self.norm["files"].get(m.group(1)) if m else None
        if not f:
            return route.fulfill(status=404, body=f"not found: {path}", headers=hdr)
        rest = m.group(2)
        ctype = {"glb": "model/gltf-binary", "gltf": "model/gltf+json", "bin": "application/octet-stream"}.get(
            rest.rsplit(".", 1)[-1].lower()) or mimetypes.guess_type(rest)[0] or "application/octet-stream"
        if f["kind"] == "dir":
            p = (f["dir"] / rest).resolve()
            if f["dir"] not in p.parents or not p.is_file():
                return route.fulfill(status=404, body=f"not found: {p}", headers=hdr)
            return route.fulfill(status=200, body=p.read_bytes(), content_type=ctype, headers=hdr)
        real = f["full"] if rest == f["name"] else f"{f['base']}/{rest}"
        if real not in self._remote_cache:
            try:
                resp = route.fetch(url=real, timeout=120000)
            except Exception as e:
                return route.fulfill(status=502, body=f"download failed: {real}: {e}", headers=hdr)
            if resp.status != 200:
                return route.fulfill(status=resp.status, body=f"download failed: HTTP {resp.status} for {real}", headers=hdr)
            self._remote_cache[real] = resp.body()
        return route.fulfill(status=200, body=self._remote_cache[real], content_type=ctype, headers=hdr)

    def frame(self, t: float, fmt: str = "png") -> bytes:
        try:
            self.page.evaluate("t => applyFrame(t)", t)
        except Exception as e:
            self.js_errors.append(str(e).splitlines()[0])
        if self.js_errors:
            self.close()
            die(f"JavaScript error at t={t:.3f}s:\n  " + "\n  ".join(self.js_errors))
        if self.transparent:
            return self.page.screenshot(type="png", clip=self.clip, omit_background=True)
        if fmt == "jpeg":
            return self.page.screenshot(type="jpeg", quality=92, clip=self.clip)
        return self.page.screenshot(type="png", clip=self.clip)

    def close(self):
        try:
            if getattr(self, "browser", None):
                self.browser.close()
        except Exception:
            pass
        finally:
            self._pw.stop()


# ----------------------------------------------------------------------------------------
# Alpha video (background "transparent" + .webm / .mov)
# ----------------------------------------------------------------------------------------
def render_alpha(norm, out: Path, make_renderer, crf: int, with_audio: bool):
    fps, D = norm["fps"], norm["duration"]
    n = int(round(D * fps))
    ext = out.suffix.lower()
    if ext == ".webm":
        vargs = ["-c:v", "libvpx-vp9", "-pix_fmt", "yuva420p", "-b:v", "0", "-crf", str(min(63, crf + 10)), "-row-mt", "1"]
        aargs = ["-c:a", "libopus", "-b:a", "160k"]
    else:
        vargs = ["-c:v", "prores_ks", "-profile:v", "4444", "-pix_fmt", "yuva444p10le"]
        aargs = ["-c:a", "aac", "-b:a", "160k"]
    if norm.get("grain"):
        warn("grain is ignored for transparent (alpha) output")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", "-f", "image2pipe",
           "-framerate", f"{fps:g}", "-c:v", "png", "-i", "-"]
    a_args, a_graph = film.audio_graph(norm, 1) if with_audio else ([], None)
    cmd += a_args + ["-map", "0:v"]
    if a_graph:
        cmd += film.graph_args(a_graph) + ["-map", "[aout]"] + aargs
    cmd += vargs + ["-frames:v", str(n), str(out)]
    r = make_renderer(norm, None, None)
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    t0 = time.time()
    try:
        for i in range(n):
            proc.stdin.write(r.frame(i / fps, "png"))
            if i % max(1, int(fps)) == 0 or i == n - 1:
                print(f"\r[film3d] frame {i + 1}/{n}  ({time.time() - t0:.0f}s)", end="", file=sys.stderr, flush=True)
        print(file=sys.stderr)
    finally:
        r.close()
        proc.stdin.close()
    if proc.wait() != 0:
        die("ffmpeg failed (see message above)")
    print(f"[film3d] wrote {out}  ({n} frames, with alpha, {out.stat().st_size / 1e6:.2f} MB)")


# ----------------------------------------------------------------------------------------
# --list-clips: read animation names/durations straight from the GLB/GLTF JSON
# ----------------------------------------------------------------------------------------
def read_gltf_json(src: str) -> dict:
    if is_url(src):
        req = urllib.request.Request(src, headers={"User-Agent": "paint-ai-film3d"})
        with urllib.request.urlopen(req, timeout=120) as r:
            data = r.read()
    else:
        p = Path(src)
        if not p.exists():
            die(f"file not found: {p}")
        data = p.read_bytes()
    if data[:4] == b"glTF":
        length = struct.unpack_from("<I", data, 12)[0]
        if data[16:20] != b"JSON":
            die("GLB: first chunk is not JSON")
        return json.loads(data[20:20 + length].decode("utf-8"))
    try:
        return json.loads(data.decode("utf-8"))
    except Exception:
        die(f"{src}: not a GLB or GLTF file")


def three_node_name(name: str) -> str:
    """three.js PropertyBinding.sanitizeNodeName: whitespace -> _, drop [ ] . : /"""
    return re.sub(r"[\[\]\.:/]", "", re.sub(r"\s", "_", name))


def list_clips(src: str) -> None:
    g = read_gltf_json(src)
    acc = g.get("accessors", [])
    anims = g.get("animations", [])
    print(f"{src}")
    print(f"  meshes: {len(g.get('meshes', []))}, nodes: {len(g.get('nodes', []))}, skins: {len(g.get('skins', []))}")
    mats = [m.get("name") or f"#{i}" for i, m in enumerate(g.get("materials", []))]
    if mats:
        print(f"  materials ({len(mats)}): {', '.join(mats)}  [recolor with models[].materials]")
    if not anims:
        print("  animation clips: none (not animated -- for Meshy: rig + Animation task first)")
    else:
        print(f"  animation clips ({len(anims)}):  [name for spec 'clips[].name']  duration  channels")
        for i, a in enumerate(anims):
            dur = 0.0
            for s in a.get("samplers", []):
                mx = acc[s["input"]].get("max") if s.get("input") is not None and s["input"] < len(acc) else None
                if mx:
                    dur = max(dur, float(mx[0]))
            paths = sorted({c.get("target", {}).get("path", "?") for c in a.get("channels", [])})
            print(f"    #{i:<3} {a.get('name', f'animation_{i}'):<36} {dur:7.3f}s  {len(a.get('channels', []))} ({', '.join(paths)})")
    nodes = g.get("nodes", [])
    morph = sum(1 for m in g.get("meshes", []) for p in m.get("primitives", []) if p.get("targets"))
    if morph:
        print(f"  morph targets: yes ({morph} primitive(s)) -- could drive a mouth/face")
    for k, sk in enumerate(g.get("skins", [])):
        names = [three_node_name(nodes[j].get("name", f"joint{j}")) for j in sk.get("joints", [])]
        print(f"  skin #{k}: {len(names)} joints (three.js names, usable as camera target 'model:Bone'):")
        print("    " + ", ".join(names))


# ----------------------------------------------------------------------------------------
# CLI
# ----------------------------------------------------------------------------------------
def main(argv=None):
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    ap = argparse.ArgumentParser(description="Render a 3D (GLB/GLTF + JSON timeline) spec to an MP4 film.")
    ap.add_argument("spec", nargs="?", help="3D timeline spec (JSON)")
    ap.add_argument("out", nargs="?", help="output .mp4 (.webm/.mov for transparent background; .png with --still; "
                                           "base name with --preview/--strip)")
    ap.add_argument("--list-clips", metavar="MODEL", help="print animation clips, durations and bone names of a GLB/GLTF (path or URL)")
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
    ap.add_argument("--gl", choices=["auto", "default", "gpu", "swiftshader"], default="auto",
                    help="WebGL backend: auto = Chromium default, then SwiftShader (CPU) if no WebGL")
    ap.add_argument("--three", metavar="URL_OR_DIR",
                    help=f"three.js package base (default {THREE_CDN}); a local npm 'three' folder works offline")
    ap.add_argument("--timeout", type=float, default=180, help="seconds to wait for three.js + models to load")
    ap.add_argument("--dump", action="store_true", help="print the normalized spec (no rendering)")
    ap.add_argument("--_segment", type=int, nargs=2, help=argparse.SUPPRESS)  # internal (workers)
    a = ap.parse_args(argv)

    if a.list_clips:
        list_clips(a.list_clips)
        return
    if not a.spec or not a.out:
        ap.error("spec and out are required (or use --list-clips MODEL)")
    spec_path = Path(a.spec).resolve()
    try:
        spec = json.loads(spec_path.read_text(encoding="utf-8"))
    except json.JSONDecodeError as e:
        die(f"{spec_path.name}: invalid JSON: {e}")
    except FileNotFoundError:
        die(f"spec not found: {spec_path}")
    if a._segment:  # worker child: stay quiet about spec warnings (the parent printed them)
        film.WARNINGS.clear()
        sys.stderr, _err = open(__import__("os").devnull, "w"), sys.stderr
        norm = normalize3d(spec, spec_path.parent)
        sys.stderr = _err
    else:
        norm = normalize3d(spec, spec_path.parent)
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

    state = {"gl": a.gl, "first": True}

    def make_renderer(nrm, scale, browser):
        r = Renderer3D(nrm, scale if scale is not None else a.scale, browser or a.browser, state["gl"], a.three,
                       a.timeout, quiet=bool(a._segment) or not state["first"])
        state["gl"], state["first"] = r.gl_mode, False   # children reuse the mode that worked
        return r

    if a._segment:
        film.encode_frames(norm, out, tuple(a._segment), a.scale, a.browser, a.frame_format, crf, False,
                           label=f" [{out.stem}]", make_renderer=make_renderer)
        return
    if a.still is not None:
        r = make_renderer(norm, a.scale, a.browser)
        try:
            out.write_bytes(r.frame(a.still, "png"))
        finally:
            r.close()
        print(f"[film3d] wrote {out}")
        return
    if a.preview or a.strip:
        film.render_preview(norm, out, a.scale, a.browser, a.every, a.gif_fps if a.preview else 0,
                            a.strip, a.strip_step, make_renderer=make_renderer)
        return
    if not shutil.which("ffmpeg"):
        die("ffmpeg not found on PATH")
    if norm["transparent"] and out.suffix.lower() in (".webm", ".mov"):
        if a.workers > 1:
            warn("--workers is ignored for transparent (alpha) output")
        render_alpha(norm, out, make_renderer, crf, not a.no_audio)
    else:
        if norm["transparent"]:
            warn("background 'transparent' needs a .webm or .mov output for alpha; the MP4 is composited on black")
        workers = a.workers
        if workers > 1:   # resolve the WebGL mode once so every worker uses the same backend
            r = make_renderer(norm, a.scale, a.browser)
            r.close()
        passthru = ["--scale", str(a.scale), "--browser", a.browser, "--frame-format", a.frame_format,
                    "--crf", str(crf), "--fps", str(norm["fps"]), "--grain", str(norm.get("grain") or 0),
                    "--gl", state["gl"], "--timeout", str(a.timeout)] + (["--three", a.three] if a.three else [])
        film.render_video(norm, out, a.scale, a.browser, not a.no_audio, crf, a.frame_format, workers,
                          spec_path, passthru, script=Path(__file__).resolve(), make_renderer=make_renderer)
        if not a.no_check:
            film.check_black(out)
    if film.WARNINGS:
        print(f"[film3d] {len(film.WARNINGS)} warning(s) -- see above", file=sys.stderr)


if __name__ == "__main__":
    main()
