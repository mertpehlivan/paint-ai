"""paint-ai ortam kontrolü: neyin hazır, neyin eksik olduğunu söyler. Hiçbir şey kurmaz.

    python doctor.py          # insan okunur tablo
    python doctor.py --json   # makine okunur

Anahtarların yalnızca tanımlı olup olmadığını söyler, değerlerini asla yazdırmaz.
Windows'ta oturum açıldıktan sonra kaydedilen kullanıcı ortam değişkenlerini de (HKCU) okur.
"""
import importlib.util
import json
import os
import shutil
import subprocess
import sys

BROWSERS = [
    r"C:\Program Files\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
    r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
    r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
]
KEYS = {
    "ELEVENLABS_API_KEY": "ses: voice.py (seslendirme, efekt, müzik)",
    "MESHY_API_KEY": "3D: meshy.py (karakter, rig, animasyon; Pro plan)",
    "FREESOUND_API_KEY": "ses kütüphanesi: sounds.py --source freesound",
}


def user_env(name):
    """Değer süreçte yoksa Windows kullanıcı ortamından (registry) oku — yalnızca var/yok için."""
    if os.environ.get(name):
        return True
    if sys.platform == "win32":
        try:
            import winreg
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
                return bool(winreg.QueryValueEx(k, name)[0])
        except OSError:
            return False
    return False


def version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=20)
        return (out.stdout or out.stderr).strip().splitlines()[0][:80]
    except Exception:
        return None


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    r = []

    def add(name, ok, detail, need):
        r.append({"check": name, "ok": bool(ok), "detail": detail or "", "needed_for": need})

    add("python", sys.version_info >= (3, 10), sys.version.split()[0], "hepsi (3.10+)")
    br = next((p for p in BROWSERS if os.path.exists(p)), None) or shutil.which("chrome") or shutil.which("google-chrome") or shutil.which("msedge")
    add("chrome/edge", br, br, "render.py, film.py, film3d.py")
    ff = shutil.which("ffmpeg")
    add("ffmpeg", ff, version([ff, "-version"]) if ff else "winget install Gyan.FFmpeg · brew install ffmpeg", "film.py, film3d.py, voice.py")
    add("ffprobe", shutil.which("ffprobe"), "", "süre ölçümü")
    pw = importlib.util.find_spec("playwright") is not None
    add("playwright (python)", pw, "" if pw else "pip install playwright", "film.py, film3d.py")
    pil = importlib.util.find_spec("PIL") is not None
    add("pillow", pil, "" if pil else "pip install pillow", "kontakt sayfası, gif")
    for k, need in KEYS.items():
        add(k, user_env(k), "tanımlı" if user_env(k) else "yok (opsiyonel; --dry-run ile çalışılabilir)", need)

    if "--json" in sys.argv:
        print(json.dumps(r, ensure_ascii=False, indent=2))
        return
    core = [x for x in r if not x["check"].endswith("_KEY")]
    for x in r:
        mark = "✔" if x["ok"] else ("·" if x["check"].endswith("_KEY") else "✘")
        print(f' {mark} {x["check"]:<22} {x["detail"]:<52} {x["needed_for"]}')
    missing = [x["check"] for x in core if not x["ok"]]
    print()
    print("Hazır: çizim + 2D/3D film." if not missing else f"Eksik: {', '.join(missing)} — kurulum kullanıcıya ait; komutu söyle, kendin kurma.")
    sys.exit(1 if missing else 0)


if __name__ == "__main__":
    main()
