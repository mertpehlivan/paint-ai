"""Two-bone arm IK on a Meshy/Mixamo GLB, solved in its bind pose, written out as film3d "set" pose rotations.

No axis guessing: the bind skeleton is read from the GLB, placed exactly like film3d places it (fit -> holder
position/rotation), and the arm is aimed with matrices. film3d's set mode is  local = bind_local * Euler(rot, 'XYZ'),
so for a world-space change R of a bone whose bind world rotation is Wb:  Euler = Wb^-1 * R * Wb.

    sys.path.insert(0, SKILL_DIR + "/scripts"); from ik import Rig
    anne = Rig("anne.glb", fit=1.64, position=[x, 0, z], rot_y=70)      # same fit/position/rotation as the spec
    boy = Rig("boy.glb", fit=1.55, position=[...], rot_y=-80)
    pose, err = anne.place("Right", boy.pos("Neck") + boy.forward() * 0.075, pole=[0, -1, 0.5])
    # -> {"RightArm": [x, y, z], "RightForeArm": [...]}: film3d pose entries with "mode": "set"
Use the model with clips: [] (bind pose) or set its Shoulder bones to [0,0,0], so the solved arm starts where
the solver assumed. place() refines with forward kinematics until the palm centre is on the target.
"""
import json
import math
import struct

import numpy as np

B = "mixamorig"


def _quat_mat(q):
    x, y, z, w = q
    return np.array([[1 - 2 * (y * y + z * z), 2 * (x * y - z * w), 2 * (x * z + y * w)],
                     [2 * (x * y + z * w), 1 - 2 * (x * x + z * z), 2 * (y * z - x * w)],
                     [2 * (x * z - y * w), 2 * (y * z + x * w), 1 - 2 * (x * x + y * y)]])


def _trs(n):
    if "matrix" in n:
        return np.array(n["matrix"], float).reshape(4, 4).T
    M = np.eye(4)
    R = _quat_mat(n.get("rotation", [0, 0, 0, 1]))
    S = np.diag(n.get("scale", [1, 1, 1]))
    M[:3, :3] = R @ S
    M[:3, 3] = n.get("translation", [0, 0, 0])
    return M


def euler_xyz(R):
    """three.js Euler 'XYZ' (degrees) of a rotation matrix."""
    m13 = max(-1.0, min(1.0, R[0, 2]))
    y = math.asin(m13)
    if abs(m13) < 0.9999999:
        x = math.atan2(-R[1, 2], R[2, 2])
        z = math.atan2(-R[0, 1], R[0, 0])
    else:
        x = math.atan2(R[2, 1], R[1, 1])
        z = 0.0
    return [round(math.degrees(v), 2) for v in (x, y, z)]


def mat_xyz(e):
    x, y, z = (math.radians(v) for v in e)
    cx, sx, cy, sy, cz, sz = math.cos(x), math.sin(x), math.cos(y), math.sin(y), math.cos(z), math.sin(z)
    Rx = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Rz = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Rx @ Ry @ Rz


def _unit(v):
    v = np.asarray(v, float)
    return v / np.linalg.norm(v)


def _frame(a, b):
    """Orthonormal basis (columns) from a primary axis a and a secondary b (made perpendicular)."""
    a = _unit(a)
    b = _unit(np.asarray(b, float) - a * np.dot(a, b))
    return np.column_stack([a, b, np.cross(a, b)])


class Rig:
    def __init__(self, glb, fit=None, position=(0, 0, 0), rot_y=0.0):
        data = open(glb, "rb").read()
        n = struct.unpack("<I", data[12:16])[0]
        j = json.loads(data[20:20 + n])
        self.j = j
        nodes = j["nodes"]
        parent = {}
        for i, nd in enumerate(nodes):
            for c in nd.get("children", []):
                parent[c] = i
        self.world = {}

        def W(i):
            if i not in self.world:
                self.world[i] = (W(parent[i]) if i in parent else np.eye(4)) @ _trs(nodes[i])
            return self.world[i]
        for i in range(len(nodes)):
            W(i)
        self.idx = {nd.get("name", "").replace(":", ""): i for i, nd in enumerate(nodes)}
        # bounding box of the bind mesh (accessor min/max through the mesh node), as film3d's fit sees it
        lo, hi = np.full(3, 1e9), np.full(3, -1e9)
        G = None                             # skinned bind: bone world * inverse bind (same for every bone at rest)
        if j.get("skins"):
            sk = j["skins"][0]
            acc = j["accessors"][sk["inverseBindMatrices"]]
            bv = j["bufferViews"][acc["bufferView"]]
            off = 20 + n + 8 + bv.get("byteOffset", 0) + acc.get("byteOffset", 0)
            ibm = np.frombuffer(data[off:off + 64], dtype="<f4").reshape(4, 4).T
            G = self.world[sk["joints"][0]] @ ibm
        for i, nd in enumerate(nodes):
            if "mesh" not in nd:
                continue
            Mw = G if (G is not None and "skin" in nd) else self.world[i]
            for p in j["meshes"][nd["mesh"]]["primitives"]:
                a = j["accessors"][p["attributes"]["POSITION"]]
                for cx in (a["min"][0], a["max"][0]):
                    for cy in (a["min"][1], a["max"][1]):
                        for cz in (a["min"][2], a["max"][2]):
                            v = (Mw @ np.array([cx, cy, cz, 1.0]))[:3]
                            lo, hi = np.minimum(lo, v), np.maximum(hi, v)
        k = fit / (hi[1] - lo[1]) if fit else 1.0
        c = (lo + hi) / 2
        F = np.eye(4)
        F[:3, :3] *= k
        F[:3, 3] = [-c[0] * k, -lo[1] * k, -c[2] * k] if fit else [0, 0, 0]
        H = np.eye(4)
        H[:3, :3] = mat_xyz([0, rot_y, 0])
        H[:3, 3] = position
        self.M = H @ F                       # bind-space -> film world
        self.k = k

    def has(self, bone):
        return (B + bone) in self.idx

    def pos(self, bone):
        return (self.M @ self.world[self.idx[B + bone]] @ np.array([0, 0, 0, 1.0]))[:3]

    def rot(self, bone):
        """World rotation (unit columns) of a bone in its bind pose."""
        R = (self.M @ self.world[self.idx[B + bone]])[:3, :3]
        return R / np.linalg.norm(R, axis=0)

    def forward(self):
        """Facing direction in the world (glTF characters look along +Z of the model)."""
        return _unit(self.M[:3, :3] @ np.array([0, 0, 1.0]))

    def reach(self, side, target, pole=(0, -1, 0), palm=0.45, wrist=None):
        """Aim <side>Arm/<side>ForeArm so the palm centre lands on `target` (world xyz). `pole` is the world
        direction the elbow should point to. palm: palm centre as a fraction of wrist -> fingertip.
        wrist: optional extra Euler for <side>Hand. Returns {bone: euler} for film3d set mode."""
        S, E0, H0 = self.pos(side + "Arm"), self.pos(side + "ForeArm"), self.pos(side + "Hand")
        tip = self.pos(side + "HandMiddle4") if self.has(side + "HandMiddle4") else H0 + (H0 - E0) * 0.35
        a = np.linalg.norm(E0 - S)
        b = np.linalg.norm(H0 - E0) + palm * np.linalg.norm(tip - H0)      # forearm + hand to palm centre
        T = np.asarray(target, float)
        d = np.linalg.norm(T - S)
        d = min(d, (a + b) * 0.999)
        u = _unit(T - S)
        # elbow position: law of cosines, swung toward the pole
        ca = (a * a + d * d - b * b) / (2 * a * d)
        ang = math.acos(max(-1, min(1, ca)))
        p = _unit(np.asarray(pole, float) - u * np.dot(pole, u))
        E = S + a * (math.cos(ang) * u + math.sin(ang) * p)
        Tn = S + u * d
        # bind frames: upper-arm direction + elbow hinge (forearm bends toward the body's front)
        fwd = self.forward()
        ua0, fa0 = _unit(E0 - S), _unit(H0 - E0)
        h0 = np.cross(ua0, fwd)
        h0 = _unit(h0 if np.linalg.norm(h0) > 1e-6 else np.cross(ua0, [0, 1, 0]))
        ua1, fa1 = _unit(E - S), _unit(Tn - E)
        h1 = np.cross(ua1, fa1)
        if np.linalg.norm(h1) < 1e-6:
            h1 = np.cross(ua1, fwd)
        h1 = _unit(h1)
        # the hinge must bend the same way it would in the bind pose: flexing toward the front
        if np.dot(np.cross(ua0, _unit(fwd - ua0 * np.dot(fwd, ua0))), h0) < 0:
            h0 = -h0
        if np.dot(np.cross(ua1, fa1), h1) < 0:
            h1 = -h1
        R = _frame(ua1, h1) @ _frame(ua0, h0).T                # upper arm: bind -> new (incl. twist)
        cur = R @ fa0                                          # forearm after the upper-arm move
        ax = h1
        th = math.atan2(np.dot(np.cross(cur, fa1), ax), np.dot(cur, fa1))
        K = np.array([[0, -ax[2], ax[1]], [ax[2], 0, -ax[0]], [-ax[1], ax[0], 0]])
        Q = np.eye(3) + math.sin(th) * K + (1 - math.cos(th)) * K @ K
        Wa, Wf = self.rot(side + "Arm"), self.rot(side + "ForeArm")
        out = {side + "Arm": euler_xyz(Wa.T @ R @ Wa),
               side + "ForeArm": euler_xyz(Wf.T @ R.T @ Q @ R @ Wf)}
        if wrist is not None:
            out[side + "Hand"] = list(wrist)
        self.last = {"shoulder": S, "elbow": E, "palm": Tn, "reach": (a + b, np.linalg.norm(T - S))}
        return out

    # ------------------------------------------------------------------ forward kinematics / refinement
    def fk(self, over):
        """World position function for the skeleton with set-mode Euler overrides {bone: [x, y, z]}."""
        nodes = self.j["nodes"]
        par = {c: i for i, nd in enumerate(nodes) for c in nd.get("children", [])}
        W = {}

        def w(i):
            if i in W:
                return W[i]
            L = _trs(nodes[i]).copy()
            name = nodes[i].get("name", "").replace(":", "")[len(B):]
            if name in over:
                S = np.linalg.norm(L[:3, :3], axis=0)
                L[:3, :3] = (L[:3, :3] / S @ mat_xyz(over[name])) * S
            W[i] = (w(par[i]) if i in par else np.eye(4)) @ L
            return W[i]
        return lambda b: (self.M @ w(self.idx[B + b]) @ np.array([0, 0, 0, 1.0]))[:3]

    def palm_at(self, over, side, palm=0.45):
        P = self.fk(over)
        H = P(side + "Hand")
        return H + palm * (P(side + "HandMiddle4") - H) if self.has(side + "HandMiddle4") else H

    def place(self, side, target, pole=(0, -1, 0), palm=0.45, iters=4, keep=None):
        """reach() refined with FK so the real palm centre (not the straight-forearm estimate) hits the target.
        keep: other overrides already in effect (e.g. shoulders). Returns (pose, error_m)."""
        T = np.asarray(target, float)
        aim = T.copy()
        keep = dict(keep or {})
        for _ in range(iters):
            sol = self.reach(side, aim, pole, palm)
            err = T - self.palm_at({**keep, **sol}, side, palm)
            aim = aim + err
        return sol, float(np.linalg.norm(err))
