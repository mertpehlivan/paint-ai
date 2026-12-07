"""Devşirme filmini tek komutla baştan üretir.

    python build.py            # ELEVENLABS_API_KEY varsa gerçek ses, yoksa dry-run
    python build.py --dry-run  # her zaman krediye dokunmadan
    python build.py --preview  # yalnız kontakt sayfası + gif

Adımlar: devsirme.py (SVG) -> render.py (poster PNG) -> voice.py tts/sfx/music (ses + zamanlama)
         -> spec.json (kamera ve hareketler satır zamanlarına göre) -> film.py (MP4)
Kamera çekimleri diyalog satırlarına bağlıdır; metni değiştirirsen zamanlama kendiliğinden uyar.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPTS = HERE.parent.parent / "scripts"
PY = sys.executable


def run(*args):
    print("»", " ".join(str(a) for a in args))
    subprocess.run([str(a) for a in args], check=True, cwd=HERE)


def main():
    preview = "--preview" in sys.argv
    dry = "--dry-run" in sys.argv or not os.environ.get("ELEVENLABS_API_KEY")
    dflag = ["--dry-run"] if dry else []
    if dry:
        print("ELEVENLABS_API_KEY yok ya da --dry-run: sesler yer tutucu olacak, film sessiz render edilir.")

    run(PY, "devsirme.py")
    run(PY, SCRIPTS / "render.py", "devsirme.svg", "devsirme.png")
    run(PY, SCRIPTS / "voice.py", "tts", "dialog.json", "--out", "ses", "--start", "0.8", "--gap", "0.7", *dflag)
    if not (HERE / "ses/muzik.mp3").exists() or not dry:
        run(PY, SCRIPTS / "voice.py", "music", "ağır ve hüzünlü ney taksimi, hafif kudüm, 16. yüzyıl Osmanlı",
            "--length", "40", "--instrumental", "--out", "ses/muzik.mp3", *dflag)

    man = json.loads((HERE / "ses/manifest.json").read_text(encoding="utf-8"))
    fa = json.loads((HERE / "ses/film-audio.json").read_text(encoding="utf-8"))
    L = {l["id"]: l for l in man["lines"]}
    t2, t3, t4 = L["l02"]["t"], L["l03"]["t"], L["l04"]["t"]
    end4 = t4 + L["l04"]["duration"]
    D = round(end4 + 4.5, 2)

    spec = {
        "title": "Devşirme · 1558",
        "notes": "build.py tarafından üretildi; elle düzenleme yerine build.py'yi değiştir.",
        "svg": "devsirme.svg", "fps": 24, "crf": 24, "duration": D, "size": [1280, 720], "fit": "cover",
        "background": "#f4e9cc", "defaultEase": "easeInOut",
        "camera": [
            {"t": 0, "view": [0, 80, 1000, 562]},                    # 1. kanca: altın gök, köy, kartuş
            {"t": t2 * 0.45, "view": [40, 140, 920, 517]},
            {"t": t2 - 1.1, "view": [0, 330, 1000, 562]},            # tüm sahne
            {"t": t2 - 0.1, "view": [260, 520, 560, 315]},           # 2. yeniçeri (orta plan)
            {"t": t3 - 1.0, "view": [250, 515, 580, 326]},
            {"t": t3 - 0.1, "view": [625, 932, 320, 180]},           # 3. kâtip (yakın)
            {"t": t4 - 0.9, "view": [615, 922, 345, 194]},
            {"t": t4 + 0.1, "view": [40, 495, 640, 360]},            # 4. aile ve çocuklar
            {"t": end4 - 2.5, "view": [20, 480, 690, 388]},
            {"t": D - 0.8, "view": [0, 330, 1000, 562]},             # 5. final: açılışı yankılayan geniş plan
        ],
        "tracks": {
            "yeniceri-kol": [  # hazırlık -> işaret (aşma) -> yerine otur
                {"t": t2 + 0.05, "rotate": 0}, {"t": t2 + 0.45, "rotate": -7},
                {"t": t2 + 0.9, "rotate": 5, "ease": "easeOutBack"}, {"t": t2 + 1.3, "rotate": 0},
                {"t": t3 - 2.2, "rotate": 0}, {"t": t3 - 1.8, "rotate": -4}, {"t": t3 - 1.3, "rotate": 0},
            ],
            "katip-el": {"pivot": [-30, -160], "keys": [{"t": t3 - 0.2, "rotate": 0}, {"t": t3 + 0.2, "rotate": -4}]},
        },
        "loops": [
            {"layer": "katip-el", "type": "oscillate", "prop": "rotate", "amp": 3, "period": 0.55,
             "t0": t3 + 0.2, "t1": t4 - 0.6, "ramp": 0.3},
            {"layer": "anne", "type": "oscillate", "prop": "y", "amp": 1.5, "period": 1.3, "t0": t4 - 0.5, "t1": D},
            {"layer": "yeniceri-goz", "type": "blink", "every": 3.6, "offset": 1.2, "jitter": 0.8},
            {"layer": "yeniceri2-goz", "type": "blink", "every": 4.2, "offset": 2.0, "jitter": 1.0},
            {"layer": "cocuk1-goz", "type": "blink", "every": 3.1, "offset": 0.4, "jitter": 0.9},
            {"layer": "cocuk2-goz", "type": "blink", "every": 3.9, "offset": 1.7, "jitter": 0.9},
            {"layer": "cocuk3-goz", "type": "blink", "every": 4.4, "offset": 2.6, "jitter": 0.9},
            {"layer": "cocuk4-goz", "type": "blink", "every": 3.4, "offset": 0.9, "jitter": 0.9},
        ],
        "titles": [
            {"t0": 0.6, "t1": min(5.6, t2 - 1.2), "text": "Rumeli, 1558", "sub": "Osmanlı minyatürü üslubunda",
             "pos": "lower-third", "bg": "rgba(25,18,10,0.55)"},
            {"t0": end4 + 0.4, "t1": D, "text": "paint-ai", "sub": "SVG ile çizildi, kodla canlandırıldı",
             "pos": "center", "bg": "rgba(25,18,10,0.6)"},
        ],
        "subtitles": fa["subtitles"],
        "audio": fa["audio"],
        "lipsync": [{k: v for k, v in l.items() if v is not None} for l in fa["lipsync"]],
        "music": {"file": "ses/muzik.mp3", "volume": 0.25, "fadeIn": 1.5, "fadeOut": 2.5},
        "fade": {"in": 0.8, "out": 1.0, "color": "#000"},
    }
    (HERE / "spec.json").write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding="utf-8")

    if preview:
        run(PY, SCRIPTS / "film.py", "spec.json", "devsirme.mp4", "--preview", "--every", "2")
    else:
        run(PY, SCRIPTS / "film.py", "spec.json", "devsirme.mp4", *(["--no-audio"] if dry else []))


if __name__ == "__main__":
    main()
