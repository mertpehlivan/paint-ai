"""Meshy 3D araçları — paint-ai 3D filmleri için karakter, doku, rig, animasyon.

Anahtar: MESHY_API_KEY ortam değişkeni (Pro plan veya üstü; ücretsiz planda API yok).
Yalnızca Python standart kütüphanesi. REST API v2: https://api.meshy.ai/openapi/v2

KURAL: Kredi harcayan her komut önce maliyeti yazar ve durur. Kullanıcı onay verdikten sonra
aynı komut --yes ile tekrar çalıştırılır. Ücretsiz komutlar (balance, library, task, download)
onaysız çalışır.

Komutlar:
  python meshy.py balance
  python meshy.py library --search dance            # animasyonları ada göre bul (ücretsiz)
  python meshy.py library --category Dancing
  python meshy.py character "stylized sci-fi hero, red and blue armor" --out meshy-models/hero [--yes]
        # text-to-3d, A-pose, dokulu, remesh 30k  -> 30 kredi
  python meshy.py rigcheck --out meshy-models/hero [--yes]          # 1 kredi
  python meshy.py rig --out meshy-models/hero --height 1.8 [--yes]  # 5 kredi (Walking/Running dahil)
  python meshy.py animate --out meshy-models/hero --names "Hip Hop Dance" "Boom Dance" "Bubble Dance" [--yes]
        # adları kütüphaneden ID'ye çevirir (tahmin yok), tek GLB/FBX'te birleştirir -> 3 kredi/klip
  python meshy.py make "..." --out meshy-models/dancer --names "Hip Hop Dance" "Boom Dance" [--yes]
        # hepsi bir arada: toplam maliyeti gösterir, --yes ile uçtan uca çalışır
  python meshy.py task <task_id> [--kind text-to-3d|rigging|animations|...] [--download DIR]

Her klasörde meshy-state.json tutulur (görev id'leri, harcanan kredi, dosyalar).
İndirme bağlantıları 3 gün geçerlidir; script görev biter bitmez indirir.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.meshy.ai/openapi/v2"
COST = {"text-to-3d": 30, "text-to-3d-mesh": 20, "rigging/check": 1, "rigging": 5, "animation": 3}
A_POSE_HINT = "full body, single character, A-pose, arms held away from the body, legs apart, facing front, no base, no pedestal"


# --- HTTP -------------------------------------------------------------------

def env_key(name):
    """Ortam değişkeni; Windows'ta oturumdan sonra kaydedilmişse kullanıcı ortamından (HKCU) da okur."""
    v = os.environ.get(name)
    if not v and sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                v = winreg.QueryValueEx(k, name)[0]
        except OSError:
            v = None
    return v or None


def key():
    k = env_key("MESHY_API_KEY")
    if not k:
        sys.exit("MESHY_API_KEY tanımlı değil (meshy.ai/developers/keys, Pro plan gerekir).")
    return k


def call(method, path, body=None, query=None, missing_ok=False):
    url = API + path + ("?" + urllib.parse.urlencode(query, doseq=True) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("Authorization", f"Bearer {key()}")
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return json.loads(r.read() or b"null"), dict(r.headers)
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:800]
        if e.code == 404 and missing_ok:
            return None, {}
        if e.code == 402:
            sys.exit(f"Meshy 402: kredi/plan yetersiz. Durdum — satın alma yapma, kullanıcıya bildir. {detail}")
        sys.exit(f"Meshy HTTP {e.code} {path}: {detail}")


def task_id_of(resp):
    if isinstance(resp, dict):
        return resp.get("result") or resp.get("id") or (resp.get("task") or {}).get("id")
    return resp


def wait(kind, tid, label=""):
    last = -1
    while True:
        t, h = call("GET", f"/{kind}/{tid}", missing_ok=True)
        if t is None:      # v2 has no per-kind GET for some tasks (rigging/check): read it through /tasks/{id}
            t, h = call("GET", f"/tasks/{tid}")
        st, pr = t.get("status"), t.get("progress", 0)
        if pr != last:
            print(f"  {label or kind} {tid}: {st} %{pr}", flush=True)
            last = pr
        if st == "SUCCEEDED":
            return t
        if st in ("FAILED", "CANCELED", "EXPIRED"):
            err = t.get("task_error") or {}
            sys.exit(f"{label or kind} görevi {st}: {err.get('message', err)}")
        time.sleep(float(h.get("Retry-After", 5) or 5))


def urls_in(obj, prefix=""):
    """output içindeki tüm indirme bağlantılarını (anahtar_yolu, url) olarak döndür."""
    out = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            out += urls_in(v, f"{prefix}{k}." if prefix or k not in ("output", "result") else "")
    elif isinstance(obj, str) and obj.startswith("http"):
        out.append((prefix.rstrip("."), obj))
    return out


def download(task, folder, only=None):
    folder.mkdir(parents=True, exist_ok=True)
    files = []
    src = task.get("output") or task.get("result") or {k: v for k, v in task.items() if k.endswith("_urls") or k.endswith("_url")}
    for name, url in urls_in(src):
        if only and not any(o in name for o in only):
            continue
        ext = Path(urllib.parse.urlparse(url).path).suffix or ".bin"
        fn = folder / (re.sub(r"[^A-Za-z0-9_.-]+", "_", name.replace("_url", "").replace("model_urls.", "model_")) + ext)
        with urllib.request.urlopen(url, timeout=600) as r:
            fn.write_bytes(r.read())
        files.append(fn.name)
        print(f"  indirildi: {fn}")
    return files


# --- Durum ------------------------------------------------------------------
def load_state(out):
    p = Path(out) / "meshy-state.json"
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {"tasks": {}, "credits": 0, "files": []}


def save_state(out, st):
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "meshy-state.json").write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")


def gate(a, cost, what):
    print(f"MALİYET: {what} → {cost} kredi.")
    if not a.yes:
        print("Onay gerekli: kullanıcıya maliyeti söyle, onay alınca aynı komutu --yes ile çalıştır.")
        sys.exit(3)


# --- Kütüphane --------------------------------------------------------------
def library(search=None, category=None):
    q = {}
    if search:
        q["search"] = search
    if category:
        q["category"] = category
    res, _ = call("GET", "/animations/library", query=q)
    return res if isinstance(res, list) else res.get("result") or res.get("items") or []


def resolve_names(names, rig_type="biped"):
    """Animasyon adlarını kütüphaneden tam eşleşmeyle ID'ye çevir. Tahmin etmez."""
    ids, report = [], []
    for n in names:
        cands = [x for x in library(search=n) if x.get("rig_type", "biped") == rig_type]
        norm = lambda s: re.sub(r"[^a-z0-9]", "", (s or "").lower())
        exact = [x for x in cands if norm(x.get("name")) == norm(n) or norm(x.get("key")) == norm(n)]
        if len(exact) == 1:
            ids.append(exact[0]["action_id"])
            report.append(f'  "{n}" → #{exact[0]["action_id"]} {exact[0].get("name")} ({exact[0].get("key")})')
            continue
        opts = "\n".join(f'    #{x["action_id"]} {x.get("name")} [{x.get("category")}/{x.get("sub_category")}]'
                         for x in (exact or cands)[:15]) or "    (sonuç yok)"
        sys.exit(f'"{n}" için {"birden çok" if exact else "tam"} eşleşme {"var" if exact else "yok"}. Adaylar:\n{opts}\n'
                 f"Doğru adı/ID'yi kullanıcıyla netleştir (--ids ile ID verilebilir).")
    print("\n".join(report))
    return ids


# --- Komutlar ---------------------------------------------------------------
def cmd_balance(a):
    res, _ = call("GET", "/balance")
    print(json.dumps(res, ensure_ascii=False, indent=2))


def cmd_library(a):
    items = library(a.search, a.category)
    for x in items:
        print(f'#{x.get("action_id"):<5} {x.get("name", ""):<34} {x.get("key", ""):<34} '
              f'{x.get("category", "")}/{x.get("sub_category", "")}  {x.get("rig_type", "")}')
    print(f"{len(items)} sonuç")


def do_character(a, st):
    if st["tasks"].get("text-to-3d") and getattr(a, "resume", False):
        print(f"model zaten var ({st['tasks']['text-to-3d']}), atlandı")
        return st["tasks"]["text-to-3d"]
    textured = not a.mesh_only
    gate(a, COST["text-to-3d"] if textured else COST["text-to-3d-mesh"], "Text to 3D (A-pose, remesh)" + (" + doku" if textured else ""))
    prompt = f"{a.prompt}, {A_POSE_HINT}"[:800]
    body = {"prompt": prompt, "ai_model": a.model, "should_texture": textured, "pose_mode": a.pose,
            "should_remesh": True, "target_polycount": a.polycount, "target_formats": ["glb", "fbx"]}
    if textured:
        body["texture_model"] = "meshy-7"
        if a.texture_prompt:
            body["texture_prompt"] = a.texture_prompt[:800]
        if a.pbr:
            body["enable_pbr"] = True
    res, _ = call("POST", "/text-to-3d", body)
    tid = task_id_of(res)
    print(f"text-to-3d görevi: {tid}")
    t = wait("text-to-3d", tid, "model")
    st["tasks"]["text-to-3d"] = tid
    st["credits"] += t.get("consumed_credits") or 0
    st["files"] += download(t, Path(a.out) / "model", only=("glb", "fbx", "thumbnail", "texture"))
    save_state(a.out, st)
    return tid


def do_rigcheck(a, st):
    tid = a.input_task or st["tasks"].get("text-to-3d") or sys.exit("Önce character çalıştır ya da --input-task ver.")
    cid = st["tasks"].get("rigging/check") if getattr(a, "resume", False) else None
    if not cid:
        gate(a, COST["rigging/check"], "Rigging Check")
        res, _ = call("POST", "/rigging/check", {"input_task_id": tid})
        cid = task_id_of(res)
        st["tasks"]["rigging/check"] = cid
        save_state(a.out, st)
    t = wait("rigging/check", cid, "rig kontrol")
    out = t.get("output") or {}
    st["credits"] += t.get("consumed_credits") or 0
    save_state(a.out, st)
    print(json.dumps(out, ensure_ascii=False, indent=2))
    if out.get("riggable") is False:
        sys.exit("Model rig'lenemez: " + "; ".join(out.get("reasons") or []))


def do_rig(a, st):
    if st["tasks"].get("rigging") and getattr(a, "resume", False):
        print(f"rig zaten var ({st['tasks']['rigging']}), atlandı")
        return st["tasks"]["rigging"]
    tid = a.input_task or st["tasks"].get("text-to-3d")
    body = {"animation_type": a.animation_type}
    if getattr(a, "model_file", None):          # local GLB (e.g. a lightened community model) as a data URI
        import base64
        raw = Path(a.model_file).read_bytes()
        body["model_url"] = "data:model/gltf-binary;base64," + base64.b64encode(raw).decode()
    elif a.model_url:
        body["model_url"] = a.model_url
    elif tid:
        body["input_task_id"] = tid
    else:
        sys.exit("Önce character çalıştır ya da --input-task / --model-url ver.")
    if a.height:
        body["height_meters"] = a.height
    gate(a, COST["rigging"], "Rigging (+ Walking/Running klipleri)")
    res, _ = call("POST", "/rigging", body)
    rid = task_id_of(res)
    t = wait("rigging", rid, "rig")
    st["tasks"]["rigging"] = rid
    st["credits"] += t.get("consumed_credits") or 0
    st["files"] += download(t, Path(a.out) / "rig", only=("glb", "fbx"))
    save_state(a.out, st)
    return rid


def do_animate(a, st):
    rid = a.rig_task or st["tasks"].get("rigging") or sys.exit("Önce rig çalıştır ya da --rig-task ver.")
    ids = list(a.ids or []) or resolve_names(a.names or [], a.animation_type)
    if not ids:
        if getattr(a, "resume", False):         # make without clips: rig only (hand-made animation)
            print("Klip istenmedi: animasyon adımı atlandı.")
            return
        sys.exit("--names veya --ids gerekli.")
    if len(ids) > 10:
        sys.exit("Tek istekte en fazla 10 klip; listeyi böl.")
    gate(a, COST["animation"] * len(ids), f"Animation × {len(ids)} klip (tek dosyada)")
    body = {"rig_task_id": rid, "action_ids": ids}
    if a.fps:
        body["post_process"] = {"operation_type": "change_fps", "fps": a.fps}
    res, _ = call("POST", "/animations", body)
    aid = task_id_of(res)
    t = wait("animations", aid, "animasyon")
    st["tasks"]["animations"] = aid
    st["credits"] += t.get("consumed_credits") or 0
    st["files"] += download(t, Path(a.out), only=("glb", "fbx", "usdz"))
    st["clips"] = ids
    save_state(a.out, st)
    print("Klip adlarını görmek için: python film3d.py --list-clips <glb>")


def cmd_character(a):
    do_character(a, load_state(a.out))


def cmd_rigcheck(a):
    do_rigcheck(a, load_state(a.out))


def cmd_rig(a):
    do_rig(a, load_state(a.out))


def cmd_animate(a):
    do_animate(a, load_state(a.out))


def cmd_make(a):
    n = len(a.ids or a.names or [])
    st = load_state(a.out)
    a.resume = True        # re-running make continues where it stopped; finished (paid) steps are skipped
    done = st["tasks"]
    total = (0 if done.get("text-to-3d") else COST["text-to-3d"]) + (0 if done.get("rigging/check") else COST["rigging/check"])         + (0 if done.get("rigging") else COST["rigging"]) + COST["animation"] * n
    if not a.ids and a.names:
        resolve_names(a.names, a.animation_type)  # ücretsiz: adlar önceden doğrulanır
    print(f"Plan: kalan adımlar + {n} klip × 3 = {total} kredi (biten adımlar ücretsiz atlanır)")
    gate(a, total, "Tüm hat (character → rigcheck → rig → animate; biten adımlar atlanır)")
    a.input_task = None
    a.rig_task = None
    a.model_url = None
    a.model_file = None
    do_character(a, st)
    do_rigcheck(a, st)
    do_rig(a, st)
    do_animate(a, st)
    print(f"Bitti. Harcanan kredi: {st['credits']}. Dosyalar: {a.out}")


def cmd_task(a):
    t, _ = call("GET", f"/{a.kind}/{a.task_id}")
    print(json.dumps({k: v for k, v in t.items() if k != "output"}, ensure_ascii=False, indent=2))
    if a.download:
        download(t, Path(a.download))


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("balance").set_defaults(fn=cmd_balance)
    lib = sp.add_parser("library")
    lib.add_argument("--search")
    lib.add_argument("--category")
    lib.set_defaults(fn=cmd_library)

    def common(x, prompt=False, anim=False):
        x.add_argument("--out", required=True, help="çıktı klasörü (ör. meshy-models/dancer)")
        x.add_argument("--yes", action="store_true", help="kullanıcı maliyeti onayladı")
        x.add_argument("--animation-type", default="biped", choices=["biped", "quadruped"])
        if prompt:
            x.add_argument("prompt")
            x.add_argument("--texture-prompt")
            x.add_argument("--model", default="latest")
            x.add_argument("--pose", default="a-pose", choices=["a-pose", "t-pose"])
            x.add_argument("--polycount", type=int, default=30000)
            x.add_argument("--mesh-only", action="store_true")
            x.add_argument("--pbr", action="store_true")
        if anim:
            x.add_argument("--names", nargs="+", help='kütüphanedeki adlar, ör. "Hip Hop Dance"')
            x.add_argument("--ids", nargs="+", type=int)
            x.add_argument("--fps", type=int, choices=[24, 25, 30, 60])

    c = sp.add_parser("character"); common(c, prompt=True); c.set_defaults(fn=cmd_character)
    rc = sp.add_parser("rigcheck"); common(rc); rc.add_argument("--input-task"); rc.set_defaults(fn=cmd_rigcheck)
    r = sp.add_parser("rig"); common(r)
    r.add_argument("--input-task"); r.add_argument("--model-url"); r.add_argument("--model-file"); r.add_argument("--height", type=float)
    r.set_defaults(fn=cmd_rig)
    an = sp.add_parser("animate"); common(an, anim=True); an.add_argument("--rig-task"); an.set_defaults(fn=cmd_animate)
    mk = sp.add_parser("make"); common(mk, prompt=True, anim=True); mk.add_argument("--height", type=float)
    mk.set_defaults(fn=cmd_make)
    tk = sp.add_parser("task"); tk.add_argument("task_id")
    tk.add_argument("--kind", default="text-to-3d"); tk.add_argument("--download")
    tk.set_defaults(fn=cmd_task)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
