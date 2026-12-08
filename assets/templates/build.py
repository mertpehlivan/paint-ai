"""{{TITLE}} — tek komutla baştan üretim.

    python build.py             # ELEVENLABS_API_KEY varsa gerçek ses, yoksa dry-run (sessiz film)
    python build.py --dry-run   # krediye dokunmadan
    python build.py --preview   # yalnız kontakt sayfası + gif (hızlı kontrol)
    python build.py --still 12  # tek kare

Adımlar: scene.py → scene.svg → poster.png → voice.py (ses + zamanlama) → spec(.3d).template.json
         içindeki '@l02', '@l02.end', '@l02+0.5', '@end' zamanlarını çöz → film.py / film3d.py.
"""
import json
import os
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SKILL = Path(r"{{SKILL_DIR}}")
SCRIPTS = SKILL / "scripts"
PY = sys.executable
MODE = "{{MODE}}"  # film | film3d


def run(*args):
    print("»", " ".join(str(a) for a in args), flush=True)
    subprocess.run([str(a) for a in args], check=True, cwd=HERE)


def has_key(name):
    if os.environ.get(name):
        return True
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                return bool(winreg.QueryValueEx(k, name)[0])
        except OSError:
            pass
    return False


ANCHOR = re.compile(r"^@(\w+?)(\.end)?([+-]\d+(?:\.\d+)?)?$")


def resolve(obj, lines, end):
    """'@l02' -> başlangıç, '@l02.end' -> bitiş, '@end' -> son satırın bitişi, '+/-sn' kaydırma."""
    if isinstance(obj, dict):
        return {k: resolve(v, lines, end) for k, v in obj.items()}
    if isinstance(obj, list):
        return [resolve(v, lines, end) for v in obj]
    if isinstance(obj, str) and obj.startswith("@"):
        m = ANCHOR.match(obj)
        if not m:
            sys.exit(f"Çözülemeyen zaman işareti: {obj}")
        name, is_end, off = m.group(1), m.group(2), float(m.group(3) or 0)
        if name == "end":
            base = end
        elif name in lines:
            base = lines[name]["t"] + (lines[name]["duration"] if is_end else 0)
        else:
            sys.exit(f"{obj}: '{name}' satırı dialog.json'da yok (var olanlar: {', '.join(lines)})")
        return round(base + off, 3)
    return obj


def main():
    dry = "--dry-run" in sys.argv or not has_key("ELEVENLABS_API_KEY")
    dflag = ["--dry-run"] if dry else []
    if dry:
        print("Ses: dry-run (yer tutucu). Gerçek ses için ELEVENLABS_API_KEY tanımla.")

    if (HERE / "scene.py").exists():
        run(PY, "scene.py")
        run(PY, SCRIPTS / "render.py", "scene.svg", "poster.png")

    lines, end, fa = {}, 0.0, {"audio": [], "lipsync": [], "subtitles": []}
    if (HERE / "dialog.json").exists():
        # TTS costs credits: re-run only when dialog.json (or dry/real mode) changed, or with --retts
        import hashlib
        stamp = HERE / "ses/.dialog-hash"
        h = hashlib.sha256((HERE / "dialog.json").read_bytes() + (b"dry" if dry else b"real")).hexdigest()
        fresh = (HERE / "ses/manifest.json").exists() and stamp.exists() and stamp.read_text().strip() == h
        if fresh and "--retts" not in sys.argv:
            print("Ses: dialog.json değişmedi, mevcut TTS kullanılıyor (yeniden üretmek için --retts).")
        else:
            run(PY, SCRIPTS / "voice.py", "tts", "dialog.json", "--out", "ses", "--start", "0.8", "--gap", "0.6", *dflag)
            stamp.write_text(h)
        man = json.loads((HERE / "ses/manifest.json").read_text(encoding="utf-8"))
        lines = {l["id"]: l for l in man["lines"]}
        end = max((l["t"] + l["duration"] for l in man["lines"]), default=0.0)
        fa = json.loads((HERE / "ses/film-audio.json").read_text(encoding="utf-8"))
    if not (HERE / "ses/muzik.mp3").exists():
        run(PY, SCRIPTS / "voice.py", "music", "{{MUSIC_PROMPT}}", "--length", str(int(end + 10)),
            "--instrumental", "--out", "ses/muzik.mp3", *dflag)

    tpl_name = "spec3d.template.json" if MODE == "film3d" else "spec.template.json"
    spec = resolve(json.loads((HERE / tpl_name).read_text(encoding="utf-8")), lines, end)
    spec.setdefault("audio", []).extend(fa["audio"])
    spec.setdefault("subtitles", []).extend(fa["subtitles"])
    if MODE != "film3d":
        spec.setdefault("lipsync", []).extend({k: v for k, v in l.items() if v is not None} for l in fa["lipsync"])
    out_spec = "spec3d.json" if MODE == "film3d" else "spec.json"
    (HERE / out_spec).write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")

    renderer = SCRIPTS / ("film3d.py" if MODE == "film3d" else "film.py")
    extra = []
    if "--preview" in sys.argv:
        extra = ["--preview", "--every", "2"]
    elif "--still" in sys.argv:
        extra = ["--still", sys.argv[sys.argv.index("--still") + 1]]
    elif dry:
        extra = ["--no-audio"]
    run(PY, renderer, out_spec, "film.mp4", *extra)
    if (HERE / "ses/film.srt").exists() and not extra[:1] == ["--preview"]:
        (HERE / "film.srt").write_text((HERE / "ses/film.srt").read_text(encoding="utf-8"), encoding="utf-8")
        print("Altyazı: film.srt")


if __name__ == "__main__":
    main()
