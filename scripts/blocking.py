#!/usr/bin/env python3
"""blocking.py — staging / pacing check for film.py specs (2D films).

Looks at every shot the way an assistant director would and reports what reads as amateur:

  HEADCUT   a frame edge (or letterbox bar) slices through a character's head/face
  NECKCUT   head out of frame while the body is in (decapitated framing)
  DEPTH     a nearer character (feet lower on screen) is drawn BEHIND a farther one it overlaps
  FACE      a character's face is covered by another character's body
  CROWD     two characters overlap heavily at the same depth (look glued together)
  LINEUP    4+ characters on one horizontal line, same size, evenly spaced (school-photo staging)
  STATIC    camera and every character stand still for longer than --max-hold seconds
  LONG      a shot is longer than --max-shot seconds
  MUTE      a lip-synced line is heard while its speaker is on screen for less than half of it
            (the audience hears talking and sees no mouth move: cut to the talker, keep reaction shots short)
  + pacing summary: shot count, average/median shot length, % of screen time with motion

Characters are found by the attribute data-actor on their root <g>, which must be placed as
<g id="..." data-actor="1" transform="translate(x,y) scale(s)">, feet at the local origin, drawn upward.
Optional data-box="x0 y0 x1 y1" (local units, default "-16 -112 16 0" = paint-ai figure kit with
100 units = standing height) and data-head="0.14" (fraction of the box height that is the head).

    python blocking.py spec.json                 # report
    python blocking.py spec.json --step 0.25 --max-hold 3.5 --max-shot 7
    python blocking.py spec.json --json out.json # machine-readable

Exit code 1 if any error-level finding (HEADCUT, NECKCUT, DEPTH, FACE) is reported.
Animation is sampled from film.py's normalised spec (film.py --dump): camera keys and the x / y / scale /
opacity channels of each actor track. Loops (sway, breathe) are ignored; parent-group motion is ignored.
"""
import argparse
import json
import math
import re
import statistics
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent

EASE = {
    "linear": lambda u: u,
    "easeInSine": lambda u: 1 - math.cos(u * math.pi / 2),
    "easeOutSine": lambda u: math.sin(u * math.pi / 2),
    "easeInOutSine": lambda u: -(math.cos(math.pi * u) - 1) / 2,
    "easeInCubic": lambda u: u ** 3,
    "easeOutCubic": lambda u: 1 - (1 - u) ** 3,
    "easeInOutCubic": lambda u: 4 * u ** 3 if u < 0.5 else 1 - (-2 * u + 2) ** 3 / 2,
    "easeInQuad": lambda u: u * u,
    "easeOutQuad": lambda u: 1 - (1 - u) ** 2,
    "easeInOutQuad": lambda u: 2 * u * u if u < 0.5 else 1 - (-2 * u + 2) ** 2 / 2,
}


def ease(name, u):
    return EASE.get(name or "easeInOutSine", EASE["easeInOutSine"])(max(0.0, min(1.0, u)))


def sample(keys, t, default=0.0, log=False):
    if not keys:
        return default
    if t <= keys[0]["t"]:
        return keys[0]["v"]
    for a, b in zip(keys, keys[1:]):
        if t <= b["t"]:
            u = ease(b.get("e"), (t - a["t"]) / max(1e-9, b["t"] - a["t"]))
            va, vb = a["v"], b["v"]
            if isinstance(va, list):
                return [lerp(x, y, u, log and i >= 2) for i, (x, y) in enumerate(zip(va, vb))]
            return lerp(va, vb, u, log)
    return keys[-1]["v"]


def lerp(a, b, u, log=False):
    if log and a > 0 and b > 0:
        return math.exp(math.log(a) + (math.log(b) - math.log(a)) * u)
    return a + (b - a) * u


ACTOR_RE = re.compile(r"<g\b([^>]*\bdata-actor=\"[^\"]*\"[^>]*)>")


def attr(s, name):
    m = re.search(rf'\b{name}="([^"]*)"', s)
    return m.group(1) if m else None


def parse_actors(svg):
    out = []
    for order, m in enumerate(ACTOR_RE.finditer(svg)):
        a = m.group(1)
        aid = attr(a, "id")
        tr = attr(a, "transform") or ""
        mt = re.search(r"translate\(\s*([-\d.e]+)[ ,]+([-\d.e]+)\s*\)", tr)
        ms = re.search(r"scale\(\s*([-\d.e]+)(?:[ ,]+([-\d.e]+))?\s*\)", tr)
        if not aid or not mt:
            continue
        sx = float(ms.group(1)) if ms else 1.0
        sy = float(ms.group(2)) if ms and ms.group(2) else abs(sx)
        box = [float(v) for v in (attr(a, "data-box") or "-16 -112 16 0").split()]
        op = attr(a, "opacity")
        out.append({"id": aid, "x": float(mt.group(1)), "y": float(mt.group(2)), "sx": abs(sx), "sy": sy,
                    "box": box, "head": float(attr(a, "data-head") or 0.14), "order": order,
                    "op": float(op) if op not in (None, "") else 1.0, "pos": m.start()})
    return out


def rect_inter(a, b):
    w = min(a[2], b[2]) - max(a[0], b[0])
    h = min(a[3], b[3]) - max(a[1], b[1])
    return max(0.0, w) * max(0.0, h)


def area(r):
    return max(0.0, r[2] - r[0]) * max(0.0, r[3] - r[1])


def raw_loops(rs):
    return rs.get("loops") or []


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("spec")
    ap.add_argument("--step", type=float, default=0.25)
    ap.add_argument("--max-hold", type=float, default=3.5, help="longest acceptable fully static stretch (s)")
    ap.add_argument("--max-shot", type=float, default=8.0, help="longest acceptable shot (s)")
    ap.add_argument("--json", help="write findings to this file")
    ap.add_argument("--quiet", action="store_true", help="only the summary + error-level findings")
    args = ap.parse_args()

    spec_path = Path(args.spec).resolve()
    raw = json.loads(spec_path.read_text(encoding="utf8"))
    dump = subprocess.run([sys.executable, str(HERE / "film.py"), str(spec_path), "x.mp4", "--dump"],
                          capture_output=True, text=True, encoding="utf8")
    if dump.returncode:
        sys.exit("film.py --dump failed:\n" + dump.stderr[-2000:])
    norm = json.loads(dump.stdout)
    W, H = norm["size"]
    lb = (norm.get("letterbox") or {}).get("ratio") if isinstance(norm.get("letterbox"), dict) else norm.get("letterbox")
    raw_scenes = raw.get("scenes") or [raw]
    findings = []
    svg_cache = {}
    shot_lens, moving_time, total_time = [], 0.0, 0.0

    def add(kind, sc, t, msg, ids=()):
        findings.append({"kind": kind, "scene": sc["name"], "t": round(sc["start"] + t, 2), "msg": msg, "ids": list(ids)})

    for sc, rs in zip(norm["scenes"], raw_scenes):
        dur = sc["duration"]
        shot_lens.append(dur)
        if dur > args.max_shot:
            add("LONG", sc, 0, f"shot lasts {dur:.1f}s (> {args.max_shot}s): split it or give it a strong internal move")
        svgp = (spec_path.parent / rs["svg"]).resolve() if rs.get("svg") else None
        if svgp not in svg_cache:
            svg_cache[svgp] = parse_actors(svgp.read_text(encoding="utf8")) if svgp and svgp.exists() else []
        actors = svg_cache[svgp]
        tracks = sc.get("tracks", {})
        cam = sc.get("cam") or []
        reported = set()
        # acting = keyed changes on any part (head turn, arm, gaze, brow, fade) + clearly visible loops (gestures, fire)
        acting = []
        for lid, tr in tracks.items():
            for prop, keys in (tr.get("channels") or {}).items():
                for k0, k1 in zip(keys, keys[1:]):
                    if k0.get("v") != k1.get("v"):
                        acting.append((k0["t"], k1["t"]))
        for lp in sc.get("loops") or raw_loops(rs):
            if lp.get("layer") == "@camera":
                continue
            amp = abs(float(lp.get("amp", 0) or 0))
            prop = lp.get("prop", "")
            big = (prop == "rotate" and amp >= 5) or (prop.startswith("scale") and amp >= 0.05) or                   (prop in ("x", "y") and amp >= 6) or (prop == "opacity" and amp >= 0.1) or lp.get("type") in ("particles", "talk", "shake")
            if big:
                acting.append((float(lp.get("t0", 0) or 0), float(lp.get("t1", dur) or dur)))
        last_sig, still_since = None, 0.0
        t = 0.0
        prev_view, prev_pos = None, {}
        while t <= dur + 1e-6:
            v = sample(cam, t, sc.get("cam0") or sc.get("base"), log=True)
            cx, cy, vw, vh = v                       # film.py --dump: camera keys are [cx, cy, w, h]
            vx, vy = cx - vw / 2, cy - vh / 2
            band_h = min(vh, vw / lb) if lb else vh
            top, bot = vy + (vh - band_h) / 2, vy + (vh + band_h) / 2
            frame = (vx, top, vx + vw, bot)
            vis = []
            for a in actors:
                ch = (tracks.get(a["id"]) or {}).get("channels", {})
                dx = sample(ch.get("x"), t, 0.0)
                dy = sample(ch.get("y"), t, 0.0)
                s = sample(ch.get("scale"), t, 1.0)
                if isinstance(s, list):
                    s = s[1]
                op = sample(ch.get("opacity"), t, 1.0) * a["op"]
                if op < 0.1:
                    continue
                fx, fy = a["x"] + dx, a["y"] + dy
                x0, y0, x1, y1 = a["box"]
                r = (fx + x0 * a["sx"] * s, fy + y0 * a["sy"] * s, fx + x1 * a["sx"] * s, fy + y1 * a["sy"] * s)
                if rect_inter(r, frame) <= 0:
                    continue
                hh = (r[3] - r[1]) * a["head"]
                head = (r[0] + (r[2] - r[0]) * 0.25, r[1], r[2] - (r[2] - r[0]) * 0.25, r[1] + hh)
                vis.append(dict(a, r=r, head=head, feet=fy, px_h=(r[3] - r[1]) / vh * H))
            # framing
            for a in vis:
                if a["px_h"] < 40:                 # extras in the distance: framing doesn't matter
                    continue
                hd = a["head"]
                inside = rect_inter(hd, frame) / max(1e-9, area(hd))
                body = (a["r"][0], hd[3], a["r"][2], a["r"][3])
                body_in = rect_inter(body, frame) / max(1e-9, area(body))
                key = None
                if 0.15 < inside < 0.9 and (hd[1] < frame[1] or hd[3] > frame[3]):
                    key = ("HEADCUT", a["id"])
                    msg = f"{a['id']}: frame edge cuts through the head ({inside:.0%} of head visible)"
                elif inside <= 0.15 and body_in > 0.35 and hd[3] <= frame[1] + 2:
                    key = ("NECKCUT", a["id"])
                    msg = f"{a['id']}: head above the frame while the body is in shot (raise the camera or frame tighter on purpose)"
                if key and key not in reported:
                    reported.add(key)
                    add(key[0], sc, t, msg, [a["id"]])
            # overlaps
            for i, a in enumerate(vis):
                for b in vis[i + 1:]:
                    inter = rect_inter(a["r"], b["r"])
                    if inter <= 0:
                        continue
                    near, far = (a, b) if a["feet"] > b["feet"] else (b, a)
                    depth_gap = abs(a["feet"] - b["feet"]) / max(1.0, max(a["r"][3] - a["r"][1], b["r"][3] - b["r"][1]))
                    if near["order"] < far["order"] and depth_gap > 0.02:
                        k = ("DEPTH", near["id"], far["id"])
                        if k not in reported:
                            reported.add(k)
                            add("DEPTH", sc, t, f"{near['id']} is nearer (feet lower) but drawn behind {far['id']}", [near["id"], far["id"]])
                    cover = rect_inter(far["head"], near["r"]) / max(1e-9, area(far["head"]))
                    if cover > 0.5 and far["px_h"] > 60:
                        k = ("FACE", far["id"], near["id"])
                        if k not in reported:
                            reported.add(k)
                            add("FACE", sc, t, f"{far['id']}'s face is {cover:.0%} hidden behind {near['id']}", [far["id"], near["id"]])
                    if depth_gap < 0.03 and inter / max(1e-9, min(area(a["r"]), area(b["r"]))) > 0.35:
                        k = ("CROWD", *sorted((a["id"], b["id"])))
                        if k not in reported:
                            reported.add(k)
                            add("CROWD", sc, t, f"{a['id']} and {b['id']} overlap at the same depth (glued together)", [a["id"], b["id"]])
            # lineup: >=4 visible, same feet line (±1.5% of frame h), similar size, near-even spacing
            big = [a for a in vis if a["px_h"] > 60]
            big.sort(key=lambda a: a["feet"])
            for i in range(len(big)):
                row = [b for b in big if abs(b["feet"] - big[i]["feet"]) < vh * 0.015
                       and abs(b["px_h"] - big[i]["px_h"]) / big[i]["px_h"] < 0.12]
                if len(row) >= 4:
                    xs = sorted((b["r"][0] + b["r"][2]) / 2 for b in row)
                    gaps = [q - p for p, q in zip(xs, xs[1:])]
                    if gaps and statistics.pstdev(gaps) / max(1e-9, statistics.mean(gaps)) < 0.35:
                        k = ("LINEUP", round(big[i]["feet"]))
                        if k not in reported:
                            reported.add(k)
                            add("LINEUP", sc, t, f"{len(row)} characters stand on one line, same size, evenly spaced "
                                f"({', '.join(b['id'] for b in row[:6])}…): stagger depth, vary spacing/poses", [b["id"] for b in row])
                    break
            # motion
            pos = {a["id"]: (a["r"][0], a["r"][1], a["r"][2]) for a in vis}
            moving = any(a0 - 1e-6 <= t <= a1 + 1e-6 for a0, a1 in acting)
            if prev_view is not None:
                if max(abs(p - q) for p, q in zip(v, prev_view)) > vw * 0.002:
                    moving = True
                for k2, p in pos.items():
                    q = prev_pos.get(k2)
                    if q and max(abs(p[i] - q[i]) for i in range(3)) > vw * 0.002:
                        moving = True
                total_time += args.step
                moving_time += args.step if moving else 0
                if moving:
                    still_since = t
                elif t - still_since > args.max_hold and ("STATIC", sc["name"]) not in reported:
                    reported.add(("STATIC", sc["name"]))
                    add("STATIC", sc, still_since, f"nothing moves for >{args.max_hold}s from {sc['start'] + still_since:.1f}s "
                        f"(camera and characters frozen): add a drift, a gesture, a turn of the head, or cut")
            prev_view, prev_pos = v, pos
            t += args.step

    # ---- MUTE: every lip-synced line should mostly be seen being spoken (inside camera frame & visible)
    svg_text = {}
    lines = {}                                  # one line may move several mouths (portrait + figure): group them
    for ls in raw.get("lipsync") or []:
        if not ls.get("alignment"):
            continue
        g = lines.setdefault((ls["alignment"], round(float(ls.get("t", 0)), 2)), {"alignment": ls["alignment"], "t": ls.get("t", 0), "ids": set()})
        g["ids"] |= set((ls.get("visemes") or {}).values()) or {ls.get("layer")}
    for ls in lines.values():
        ids = ls["ids"] - {None}
        ap_ = spec_path.parent / ls["alignment"]
        if not ids or not ap_.exists():
            continue
        al = json.loads(ap_.read_text(encoding="utf8"))
        words = al.get("words") or []
        t0 = float(ls.get("t", 0))
        d = float(al.get("duration") or (words[-1]["end"] if words else 0))
        if d <= 0.3:
            continue
        spk_ids = {i.split("-agiz")[0] for i in ids}
        seen, where = 0.0, None
        for sc, rs in zip(norm["scenes"], raw_scenes):
            a, b = max(t0, sc["start"]), min(t0 + d, sc["start"] + sc["duration"])
            if b <= a or not rs.get("svg"):
                continue
            svgp = (spec_path.parent / rs["svg"]).resolve()
            if svgp not in svg_text:
                svg_text[svgp] = svgp.read_text(encoding="utf8") if svgp.exists() else ""
            if not any(f'id="{i}"' in svg_text[svgp] for i in ids):
                if where is None:
                    where = sc
                continue
            # If the speaker is a data-actor in this scene, check actual camera frame + opacity visibility
            matched = [act for act in svg_cache.get(svgp, []) if act["id"] in spk_ids]
            if not matched:
                seen += b - a
                continue
            tracks = sc.get("tracks", {})
            cam = sc.get("cam") or []
            st = a - sc["start"]
            et = b - sc["start"]
            vis_dur = 0.0
            cur_t = st
            while cur_t < et - 1e-6:
                dt = min(args.step, et - cur_t)
                tm = cur_t + dt * 0.5
                v = sample(cam, tm, sc.get("cam0") or sc.get("base"), log=True)
                cx, cy, vw, vh = v
                vx, vy = cx - vw / 2, cy - vh / 2
                band_h = min(vh, vw / lb) if lb else vh
                fr = (vx, vy + (vh - band_h) / 2, vx + vw, vy + (vh + band_h) / 2)
                on_cam = False
                for act in matched:
                    ch = (tracks.get(act["id"]) or {}).get("channels", {})
                    op = sample(ch.get("opacity"), tm, 1.0) * act["op"]
                    if op < 0.1:
                        continue
                    dx = sample(ch.get("x"), tm, 0.0)
                    dy = sample(ch.get("y"), tm, 0.0)
                    s_ = sample(ch.get("scale"), tm, 1.0)
                    if isinstance(s_, list):
                        s_ = s_[1]
                    fx, fy = act["x"] + dx, act["y"] + dy
                    x0, y0, x1, y1 = act["box"]
                    r = (fx + x0 * act["sx"] * s_, fy + y0 * act["sy"] * s_, fx + x1 * act["sx"] * s_, fy + y1 * act["sy"] * s_)
                    hh = (r[3] - r[1]) * act["head"]
                    head = (r[0] + (r[2] - r[0]) * 0.2, r[1], r[2] - (r[2] - r[0]) * 0.2, r[1] + hh)
                    if rect_inter(head, fr) > 0:
                        on_cam = True
                        break
                if on_cam:
                    vis_dur += dt
                cur_t += dt
            seen += vis_dur
            if vis_dur < (b - a) * 0.5 and where is None:
                where = sc
        if seen < 0.5 * d and where is not None:
            spk = "/".join(sorted(spk_ids))
            add("MUTE", where, t0 - where["start"],
                f"'{spk}' speaks {d:.1f}s ({ap_.name}) but is on screen only {seen / d:.0%} of it: cut to the talker")

    errors = [f for f in findings if f["kind"] in ("HEADCUT", "NECKCUT", "DEPTH", "FACE")]
    order = ["HEADCUT", "NECKCUT", "DEPTH", "FACE", "MUTE", "CROWD", "LINEUP", "STATIC", "LONG"]
    findings.sort(key=lambda f: (order.index(f["kind"]), f["t"]))
    for f in findings:
        if args.quiet and f not in errors:
            continue
        print(f"{f['kind']:8} {f['t']:7.2f}s  [{f['scene']}]  {f['msg']}")
    n = len(shot_lens)
    print(f"\n{n} shots · avg {statistics.mean(shot_lens):.1f}s · median {statistics.median(shot_lens):.1f}s · "
          f"longest {max(shot_lens):.1f}s · motion on screen {moving_time / max(1e-9, total_time):.0%} of the time")
    counts = {k: sum(f["kind"] == k for f in findings) for k in order}
    print("  ".join(f"{k}:{v}" for k, v in counts.items() if v) or "no findings")
    if args.json:
        Path(args.json).write_text(json.dumps({"findings": findings, "shots": shot_lens}, ensure_ascii=False, indent=1), encoding="utf8")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
