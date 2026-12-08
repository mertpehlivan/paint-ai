"""Rig-safe posing for Meshy/Mixamo GLB characters in film3d: two-bone arm IK, joint limits, skinned collision check.

No axis guessing: the bind skeleton is read from the GLB and placed exactly like film3d places it (fit -> holder
position/rotation). film3d's set mode is  local = bind_local * Euler(rot, 'XYZ'); for a world-space change R of a bone
whose bind world rotation is Wb that is  Euler = Wb^-1 * R * Wb.

    sys.path.insert(0, SKILL_DIR + "/scripts"); from ik import Rig
    anne = Rig("anne.glb", fit=1.64, position=[x, 0, z], rot_y=70)      # same fit/position/rotation as the spec
    boy = Rig("boy.glb", fit=1.55, position=[...], rot_y=-80)
    pose, err = anne.place("Right", boy.pos("Neck") + boy.forward() * 0.075, pole=[0, -1, 0.5])
    # -> {"RightArm": [x, y, z], "RightForeArm": [...]}: film3d pose entries with "mode": "set"
    problems = anne.check(pose, others=[(boy, {})], contact={"boy"})   # [] when the pose is safe

Rig safety (what breaks a skinned Meshy character, and what check() reports):
  * elbow bent backwards (hyper-extension) or folded past ~150 deg -> the skin at the elbow collapses
  * a bone twisted around its own axis past ~100 deg (Arm, ForeArm, Hand: Meshy rigs have no twist bones, the
    sleeve wrings like a candy wrapper)
  * arm swung more than ~130 deg from its bind direction (shoulder skin tears)
  * forearm or hand inside the character's own body (skirt, belly, thigh) or inside another character
Use the model with clips: [] (bind pose) or set its Shoulder bones to [0,0,0], so the solved arm starts where
the solver assumed. place() refines with forward kinematics until the palm centre is on the target.

CLI:  python ik.py check spec3d.json [--times t ...]    -> checks every set/add arm pose in a film3d spec
"""
import functools
import json
import math
import struct
import sys
from pathlib import Path

import numpy as np

B = "mixamorig"
ARM_CHAIN = ("Shoulder", "Arm", "ForeArm", "Hand")
LIMITS = {"elbow_max": 150.0, "elbow_back": 8.0, "twist": {"Arm": 100.0, "ForeArm": 100.0, "Hand": 80.0},
          "swing": {"Arm": 130.0, "Hand": 75.0}}


# ------------------------------------------------------------------ math
def _quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _trs(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4)
    M[:3, :3] = _quat_mat(n.get("rotation", [0, 0, 0, 1])) @ np.diag(n.get("scale", [1, 1, 1]))
    M[:3, 3] = n.get("translation", [0, 0, 0])
    return M


def euler_xyz(R):
    """three.js Euler 'XYZ' (degrees) of a rotation matrix."""
    m13 = max(-1.0, min(1.0, R[0, 2]))
    y = math.asin(m13)
    if abs(m13) < 0.9999999:
        x, z = math.atan2(-R[1, 2], R[2, 2]), math.atan2(-R[0, 1], R[0, 0])
    else:
        x, z = math.atan2(R[2, 1], R[1, 1]), 0.0
    return [round(math.degrees(v), 2) for v in (x, y, z)]


def mat_xyz(e):
    x, y, z = (math.radians(v) for v in e)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    return (np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]]) @ np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]]) @
            np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]]))


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _frame(a, b):
    a = _unit(a)
    b = _unit(np.asarray(b, float) - a * np.dot(a, b))
    return np.column_stack([a, b, np.cross(a, b)])


def _angle(a, b):
    return math.degrees(math.acos(max(-1.0, min(1.0, float(np.dot(_unit(a), _unit(b)))))))


def swing_twist(R, axis):
    """(swing deg, twist deg) of rotation R about a bone's own axis (unit, in the same frame)."""
    w = math.sqrt(max(0.0, 1 + R[0, 0] + R[1, 1] + R[2, 2])) / 2
    if w < 1e-6:
        return 180.0, 180.0
    v = np.array([R[2, 1] - R[1, 2], R[0, 2] - R[2, 0], R[1, 0] - R[0, 1]]) / (4 * w)
    tw = 2 * math.degrees(math.atan2(float(np.dot(v, axis)), w))
    tw = (tw + 180) % 360 - 180
    return _angle(axis, R @ axis), tw


# ------------------------------------------------------------------ GLB (cached per file)
def _accessor(j, data, bin0, i):
    a = j["accessors"][i]
    bv = j["bufferViews"][a["bufferView"]]
    comp = {5126: "<f4", 5125: "<u4", 5123: "<u2", 5121: "u1", 5122: "<i2", 5120: "i1"}[a["componentType"]]
    ncomp = {"SCALAR": 1, "VEC2": 2, "VEC3": 3, "VEC4": 4, "MAT4": 16}[a["type"]]
    item = np.dtype(comp).itemsize * ncomp
    stride = bv.get("byteStride", item)
    off = bin0 + bv.get("byteOffset", 0) + a.get("byteOffset", 0)
    raw = np.frombuffer(data, dtype=np.uint8, count=stride * (a["count"] - 1) + item, offset=off)
    rows = np.lib.stride_tricks.as_strided(raw, shape=(a["count"], item), strides=(stride, 1))
    out = np.ascontiguousarray(rows).view(comp).reshape(a["count"], ncomp).astype(float)
    if a.get("normalized"):
        out /= {"u1": 255.0, "<u2": 65535.0}.get(comp, 1.0)
    return out


@functools.lru_cache(maxsize=16)
def _load(glb):
    data = open(glb, "rb").read()
    n = struct.unpack("<I", data[12:16])[0]
    j = json.loads(data[20:20 + n])
    bin0 = 20 + n + 8
    nodes = j["nodes"]
    parent = {c: i for i, nd in enumerate(nodes) for c in nd.get("children", [])}
    local = [_trs(nd) for nd in nodes]
    world = {}

    def W(i):
        if i not in world:
            world[i] = (W(parent[i]) if i in parent else np.eye(4)) @ local[i]
        return world[i]
    for i in range(len(nodes)):
        W(i)
    names = [nd.get("name", "").replace(":", "") for nd in nodes]
    idx = {nm: i for i, nm in enumerate(names)}
    sk = j["skins"][0] if j.get("skins") else None
    ibm = _accessor(j, data, bin0, sk["inverseBindMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1) if sk else None
    joints = list(sk["joints"]) if sk else []
    # skinned vertices (bind mesh space) + joint influences; bbox as film3d's fit sees it
    V, J, Wt = [], [], []
    lo, hi = np.full(3, 1e9), np.full(3, -1e9)
    for i, nd in enumerate(nodes):
        if "mesh" not in nd:
            continue
        for p in j["meshes"][nd["mesh"]]["primitives"]:
            at = p["attributes"]
            pos = _accessor(j, data, bin0, at["POSITION"])
            if sk is not None and "skin" in nd and "JOINTS_0" in at:
                G = world[joints[0]] @ ibm[0]
                V.append(pos); J.append(_accessor(j, data, bin0, at["JOINTS_0"]).astype(int))
                Wt.append(_accessor(j, data, bin0, at["WEIGHTS_0"]))
            else:
                G = world[i]
            wp = (G[:3, :3] @ pos.T).T + G[:3, 3]
            lo, hi = np.minimum(lo, wp.min(0)), np.maximum(hi, wp.max(0))
    mesh = (np.vstack(V), np.vstack(J), np.vstack(Wt)) if V else None
    if mesh is not None:
        step = max(1, len(mesh[0]) // 12000)                # a light, even subsample is plenty for collisions
        mesh = tuple(m[::step] for m in mesh)
    return dict(j=j, nodes=nodes, parent=parent, local=local, world=world, names=names, idx=idx,
                joints=joints, ibm=ibm, mesh=mesh, lo=lo, hi=hi)


def _bone_part(name):
    """('Right'|'Left'|'', chain part) for a joint name."""
    n = name[len(B):] if name.startswith(B) else name
    for side in ("Right", "Left"):
        if n.startswith(side):
            rest = n[len(side):]
            if rest.startswith("Hand"):
                return side, "Hand"
            for part in ARM_CHAIN:
                if rest == part:
                    return side, part
            return side, rest
    return "", n


# ------------------------------------------------------------------ rig
class Rig:
    def __init__(self, glb, fit=None, position=(0, 0, 0), rot_y=0.0, name=None):
        self.g = g = _load(str(Path(glb).resolve()))
        self.j, self.idx, self.world = g["j"], g["idx"], g["world"]
        self.name = name or Path(glb).parent.name
        lo, hi = g["lo"], g["hi"]
        k = fit / (hi[1] - lo[1]) if fit else 1.0
        c = (lo + hi) / 2
        F = np.eye(4)
        F[:3, :3] *= k
        F[:3, 3] = [-c[0] * k, -lo[1] * k, -c[2] * k] if fit else [0, 0, 0]
        H = np.eye(4)
        H[:3, :3] = mat_xyz([0, rot_y, 0])
        H[:3, 3] = position
        self.M = H @ F                       # bind space -> film world
        self.k = k
        self.height = fit or (hi[1] - lo[1])

    # ---- bind pose queries
    def has(self, bone):
        return (B + bone) in self.idx

    def pos(self, bone):
        return (self.M @ self.world[self.idx[B + bone]] @ np.array([0, 0, 0, 1.0]))[:3]

    def rot(self, bone):
        R = (self.M @ self.world[self.idx[B + bone]])[:3, :3]
        return R / np.linalg.norm(R, axis=0)

    def forward(self):
        return _unit(self.M[:3, :3] @ np.array([0, 0, 1.0]))

    # ---- posed skeleton
    def posed(self, over, add=None):
        """World 4x4 of every node with set-mode overrides {bone: euler} (and additive ones, applied on bind)."""
        g = self.g
        add = add or {}
        W = {}

        def w(i):
            if i in W:
                return W[i]
            L = g["local"][i]
            nm = g["names"][i][len(B):]
            if nm in over or nm in add:
                L = L.copy()
                S = np.linalg.norm(L[:3, :3], axis=0)
                R = L[:3, :3] / S
                if nm in over:
                    R = R @ mat_xyz(over[nm])
                if nm in add:
                    R = R @ mat_xyz(add[nm])
                L[:3, :3] = R * S
            W[i] = (w(g["parent"][i]) if i in g["parent"] else np.eye(4)) @ L
            return W[i]
        return {i: self.M @ w(i) for i in range(len(g["nodes"]))}

    def fk(self, over, add=None):
        P = self.posed(over, add)
        return lambda b: P[self.idx[B + b]][:3, 3]

    def skin(self, over, add=None):
        """Skinned vertex positions (film world) and each vertex's dominant joint name, for this pose."""
        g = self.g
        if g["mesh"] is None:
            return np.zeros((0, 3)), []
        V, J, Wt = g["mesh"]
        P = self.posed(over, add)
        mats = np.stack([P[jn] @ g["ibm"][k] for k, jn in enumerate(g["joints"])])        # (nj, 4, 4)
        Vh = np.c_[V, np.ones(len(V))]
        out = np.zeros((len(V), 3))
        for c in range(J.shape[1]):
            m = mats[J[:, c]]                                                            # (nv, 4, 4)
            out += Wt[:, c:c + 1] * np.einsum("nij,nj->ni", m, Vh)[:, :3]
        dom = J[np.arange(len(J)), Wt.argmax(1)]
        return out, [g["names"][g["joints"][d]] for d in dom]

    def palm_at(self, over, side, palm=0.45, add=None):
        P = self.fk(over, add)
        H = P(side + "Hand")
        return H + palm * (P(side + "HandMiddle4") - H) if self.has(side + "HandMiddle4") else H

    # ---- IK
    def reach(self, side, target, pole=(0, -1, 0), palm=0.45, keep=None, add=None):
        """Aim <side>Arm/<side>ForeArm so the palm centre lands on `target` (world xyz); `pole` = world direction
        the elbow should point to. keep/add: the rest of the pose (spine bent, legs folded...) the arm hangs from.
        Returns {bone: euler} for film3d set mode."""
        base = {k: v for k, v in (keep or {}).items() if k not in (side + "Arm", side + "ForeArm")}
        PP = self.posed(base, add)
        gp = lambda bn: PP[self.idx[B + bn]][:3, 3]
        def grot(bn):
            R = PP[self.idx[B + bn]][:3, :3]
            return R / np.linalg.norm(R, axis=0)
        S, E0, H0 = gp(side + "Arm"), gp(side + "ForeArm"), gp(side + "Hand")
        tip = gp(side + "HandMiddle4") if self.has(side + "HandMiddle4") else H0 + (H0 - E0) * 0.35
        a = np.linalg.norm(E0 - S)
        b = np.linalg.norm(H0 - E0) + palm * np.linalg.norm(tip - H0)
        T = np.asarray(target, float)
        d = min(np.linalg.norm(T - S), (a + b) * 0.999)
        # never fold the elbow past the limit: keep the target at least this far from the shoulder
        dmin = math.sqrt(a * a + b * b - 2 * a * b * math.cos(math.radians(180 - LIMITS["elbow_max"] + 2)))
        d = max(d, dmin)
        u = _unit(T - S)
        ang = math.acos(max(-1, min(1, (a * a + d * d - b * b) / (2 * a * d))))
        pole = np.asarray(pole, float)
        p = _unit(pole - u * np.dot(pole, u))
        E = S + a * (math.cos(ang) * u + math.sin(ang) * p)
        Tn = S + u * d
        fwd = self.forward()
        ua0, fa0 = _unit(E0 - S), _unit(H0 - E0)
        h0 = _unit(np.cross(ua0, _unit(fwd - ua0 * np.dot(fwd, ua0))))      # bind hinge: forearm flexes forward
        ua1, fa1 = _unit(E - S), _unit(Tn - E)
        h1 = np.cross(ua1, fa1)
        h1 = _unit(h1 if np.linalg.norm(h1) > 1e-6 else np.cross(ua1, fwd))
        R = _frame(ua1, h1) @ _frame(ua0, h0).T
        cur = R @ fa0
        th = math.atan2(np.dot(np.cross(cur, fa1), h1), np.dot(cur, fa1))
        K = np.array([[0, -h1[2], h1[1]], [h1[2], 0, -h1[0]], [-h1[1], h1[0], 0]])
        Q = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
        Wa, Wf = grot(side + "Arm"), grot(side + "ForeArm")
        self.last = {"shoulder": S, "elbow": E, "palm": Tn}
        return {side + "Arm": euler_xyz(Wa.T @ R @ Wa), side + "ForeArm": euler_xyz(Wf.T @ R.T @ Q @ R @ Wf)}

    def place(self, side, target, pole=(0, -1, 0), palm=0.45, iters=4, keep=None, add=None, cross=False):
        """reach() refined with FK so the real palm centre hits the target; tries poles around the given one and
        keeps the solution with the least twist that passes the joint limits. Returns (pose, error_m)."""
        T = np.asarray(target, float)
        keep = dict(keep or {})
        pole = _unit(pole)
        best = None
        for k in range(9):                                   # the given pole, then rotated around the reach line
            u = _unit(T - self.fk(keep, add)(side + "Arm"))
            ang = [0, 20, -20, 40, -40, 60, -60, 90, -90][k]
            Kx = np.array([[0, -u[2], u[1]], [u[2], 0, -u[0]], [-u[1], u[0], 0]])
            Rp = np.eye(3) + math.sin(math.radians(ang)) * Kx + (1 - math.cos(math.radians(ang))) * Kx @ Kx
            pl = Rp @ pole
            aim = T.copy()
            for _ in range(iters):
                sol = self.reach(side, aim, pl, palm, keep, add)
                err = T - self.palm_at({**keep, **sol}, side, palm, add)
                aim = aim + err
            lim = self.limits({**keep, **sol}, add, sides=(side,), cross=cross)
            score = (len(lim) > 0, float(np.linalg.norm(err)) > 0.02, abs(ang), float(np.linalg.norm(err)))
            if best is None or score < best[0]:
                best = (score, sol, float(np.linalg.norm(err)))
        return best[1], best[2]

    def aim_hand(self, over, side, axis, direction, add=None, max_deg=70.0):
        """Wrist: the set-mode euler for <side>Hand that turns the hand's local `axis` (0 x, 1 y, 2 z; y runs along
        the fingers) to world `direction` with the smallest swing, the arm as posed in `over`. The swing is capped at
        max_deg so the wrist skin stays intact; the hand then points as close to `direction` as that allows."""
        base = {k: v for k, v in over.items() if k != side + "Hand"}
        M = self.posed(base, add)[self.idx[B + side + "Hand"]][:3, :3]
        Wh = M / np.linalg.norm(M, axis=0)
        cur, want = Wh[:, axis], _unit(direction)
        v = np.cross(cur, want)
        sn, co = np.linalg.norm(v), float(np.dot(cur, want))
        if sn < 1e-9:
            return [0.0, 0.0, 0.0]
        k = v / sn
        K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
        a = min(math.atan2(sn, co), math.radians(max_deg))      # stay inside the wrist limit
        Rw = np.eye(3) + math.sin(a) * K + (1 - math.cos(a)) * K @ K
        return euler_xyz(Wh.T @ Rw @ Wh)

    # ---- safety checks
    def right(self):
        return _unit(np.cross(self.forward(), [0, 1.0, 0]))

    def limits(self, over, add=None, sides=("Right", "Left"), cross=False):
        """Joint-limit problems of a pose (list of strings, [] = fine). cross=True allows a hand past the body's
        midline (both hands on one book, arms folded)."""
        out = []
        P = self.posed(over, add)
        g = self.g
        fwd = self.forward()
        for side in sides:
            if not self.has(side + "ForeArm"):
                continue
            S, E, H = (P[self.idx[B + side + b]][:3, 3] for b in ("Arm", "ForeArm", "Hand"))
            mid = P[self.idx[B + "Spine1"]][:3, 3]
            lat = (1 if side == "Right" else -1) * float(np.dot(H - mid, self.right()))
            el = (1 if side == "Right" else -1) * float(np.dot(E - mid, self.right()))
            if not cross and lat < -0.03 * self.height / 1.7:
                out.append(f"{side} hand crosses to the other side of the body ({lat * 100:.0f} cm past the midline)")
            ahead = float(np.dot(E - mid, fwd))                 # in front of the chest is fine (two hands on a tool)
            if el < 0.04 * self.height / 1.7 and ahead < 0.12 * self.height / 1.7:
                out.append(f"{side} elbow on/over the midline ({el * 100:.0f} cm) and inside the torso: "
                           f"the arm is through the body")
            ua, fa = E - S, H - E
            flex = _angle(ua, fa)
            # bending direction: the bind hinge carried along with the upper arm
            Ra = P[self.idx[B + side + "Arm"]][:3, :3] @ np.linalg.inv((self.M @ self.world[self.idx[B + side + "Arm"]])[:3, :3])
            ua0 = _unit(self.pos(side + "ForeArm") - self.pos(side + "Arm"))
            front = Ra @ _unit(fwd - ua0 * np.dot(fwd, ua0))
            if flex > 2 and np.dot(_unit(fa - _unit(ua) * np.dot(fa, _unit(ua))), front) < -math.sin(math.radians(LIMITS["elbow_back"])):
                out.append(f"{side} elbow bends backwards ({flex:.0f} deg)")
            if flex > LIMITS["elbow_max"]:
                out.append(f"{side} elbow folded {flex:.0f} deg (max {LIMITS['elbow_max']:.0f})")
            for part in ("Arm", "ForeArm", "Hand"):
                bn = side + part
                if bn not in over and bn not in (add or {}):
                    continue
                i = self.idx[B + bn]
                kids = [c for c in g["nodes"][i].get("children", [])]
                if not kids:
                    continue
                ax = _unit(g["local"][kids[0]][:3, 3])           # bone axis in its own frame
                R = mat_xyz(over.get(bn, [0, 0, 0])) @ mat_xyz((add or {}).get(bn, [0, 0, 0]))
                sw, tw = swing_twist(R, ax)
                if abs(tw) > LIMITS["twist"].get(part, 180):
                    out.append(f"{bn} twisted {tw:.0f} deg around itself (max {LIMITS['twist'][part]:.0f}; sleeve wrings)")
                if sw > LIMITS["swing"].get(part, 180):
                    out.append(f"{bn} swung {sw:.0f} deg from bind (max {LIMITS['swing'][part]:.0f})")
        return out

    def _arm_points(self, P, side):
        """Sample points + radii along forearm and hand (the parts that end up inside bodies)."""
        r = self.height / 1.7
        E, H = P(side + "ForeArm"), P(side + "Hand")
        tip = P(side + "HandMiddle4") if self.has(side + "HandMiddle4") else H + (H - E) * 0.35
        pts, rad = [], []
        for t in np.linspace(0.25, 1.0, 7):
            pts.append(E + (H - E) * t); rad.append(0.026 * r)
        for t in np.linspace(0.15, 0.8, 5):
            pts.append(H + (tip - H) * t); rad.append(0.016 * r)
        return np.array(pts), np.array(rad)

    def check(self, over, add=None, others=(), contact=(), depth=0.6, cross=False):
        """All problems of a pose: joint limits + forearm/hand inside own body or another character.
        others: [(Rig, overrides)]; contact: names of rigs this hand is meant to touch (allowed to graze, not sink).
        A sample point is 'inside' when more than a few body vertices lie within depth * its radius."""
        out = self.limits(over, add, cross=cross)
        P = self.fk(over, add)
        V, dom = self.skin(over, add)
        for side in ("Right", "Left"):
            if not self.has(side + "ForeArm"):
                continue
            touched = any(b.startswith(B + side) and b[len(B) + len(side):] in ("Arm", "ForeArm", "Hand") for b in
                          [B + k for k in list(over) + list(add or {})])
            if not touched:
                continue
            pts, rad = self._arm_points(P, side)
            mask = np.array([not (_bone_part(d)[0] == side and _bone_part(d)[1] in ("Arm", "ForeArm", "Hand"))
                             for d in dom])
            out += self._inside(pts, rad, V[mask], np.array(dom)[mask], f"{side} forearm/hand inside own body",
                                depth)
            for rig, ov in others:
                Vo, do = rig.skin(ov)
                # the other character's arms are wherever its clip puts them: only its torso, head and legs count
                mo = np.array([_bone_part(d)[1] not in ("Arm", "ForeArm", "Hand", "Shoulder") for d in do])
                d = depth * (0.55 if rig.name in contact else 1.0)
                out += self._inside(pts, rad, Vo[mo], np.array(do)[mo], f"{side} hand inside {rig.name}", d)
        return out

    @staticmethod
    def _inside(pts, rad, V, dom, label, depth, min_hits=6):
        if not len(V):
            return []
        d = np.linalg.norm(V[None, :, :] - pts[:, None, :], axis=2)
        hits = d < (rad[:, None] * depth)
        n = hits.sum(1)
        if n.max() < min_hits:
            return []
        k = int(n.argmax())
        names = sorted({str(x)[len(B):] for x in dom[hits[k]]})
        return [f"{label}: {int(n.max())} vertices of {', '.join(names[:4])} within {rad[k] * depth * 100:.1f} cm"]


# ------------------------------------------------------------------ spec check (film3d)
def _active(m, t):
    """Set/add overrides of a spec model at time t (entries applied in order; full weight once faded in)."""
    over, add = {}, {}
    for p in m.get("pose") or []:
        if not (p["t0"] <= t <= p["t1"]):
            continue
        if p.get("keys") or p.get("cycle"):
            continue                                        # moving poses: checked at their keys by the author
        bone = p["bone"][len(B):]
        r = list(p.get("rot", [0, 0, 0]))
        if p.get("mode") == "set":
            over[bone] = r
            add.pop(bone, None)
        else:
            add[bone] = r
    return over, add


def check_spec(spec_path, times=None, near=1.2, contact=None, cross=()):
    """Check every model whose arm is posed in set mode: limits + collisions with itself and neighbours."""
    spec_path = Path(spec_path)
    spec = json.load(open(spec_path))
    base = spec_path.parent
    rigs = {}

    def rig(m):
        if m["id"] not in rigs:
            f = m["file"] if Path(m["file"]).is_absolute() else base / m["file"]
            fit = m.get("fit")
            fit = fit.get("height") if isinstance(fit, dict) else fit
            rigs[m["id"]] = Rig(f, fit=fit, position=m.get("position", [0, 0, 0]),
                                rot_y=(m.get("rotation") or [0, 0, 0])[1], name=m["id"])
        return rigs[m["id"]]
    models = spec["models"]
    problems = []
    for m in models:
        arm = [p for p in m.get("pose") or [] if p.get("mode") == "set" and
               any(p["bone"] == B + s + b for s in ("Right", "Left") for b in ("Arm", "ForeArm", "Hand"))]
        if not arm or m.get("tracks"):
            continue
        ts = sorted({round(min(p["t1"], p["t0"] + max(p.get("fade", 0), 0.05)), 3) for p in arm}) if not times else times
        for t in ts:
            over, add = _active(m, t)
            if not over:
                continue
            show = m.get("show") or [m.get("t0", -1e9), m.get("t1", 1e9)]
            if not (show[0] <= t <= show[1]):
                continue
            me = rig(m)
            nb = []
            for o in models:
                if o is m or o.get("tracks") or not o.get("fit"):
                    continue
                sh = o.get("show") or [o.get("t0", -1e9), o.get("t1", 1e9)]
                if not (sh[0] <= t <= sh[1]):
                    continue
                if np.linalg.norm(np.subtract(o.get("position", [0, 0, 0]), m.get("position", [0, 0, 0]))) > near:
                    continue
                nb.append((rig(o), _active(o, t)[0]))
            contact_ids = set((contact or {}).get(m["id"], ()))
            for msg in me.check(over, add, nb, contact_ids, cross=m["id"] in cross):
                problems.append(f"{m['id']} @ {t:.2f}s: {msg}")
    return problems


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "check":
        ts = [float(x) for x in sys.argv[sys.argv.index("--times") + 1:]] if "--times" in sys.argv else None
        probs = check_spec(sys.argv[2], ts)
        print("\n".join(probs) if probs else "pose check: clean")
        sys.exit(1 if probs else 0)
    print(__doc__)
