"""Yeni paint-ai projesi iskeleti kurar.

    python new_project.py <klasör> --type still|film|film3d --title "Başlık"
                          [--style "Osmanlı minyatürü"] [--duration "60 sn"] [--size 1280x720]
                          [--canvas 1000x1300] [--fps 24] [--music "ağır ney taksimi"]

still  : scene.py (tek resim; dış varlık kullanırsan CREDITS.md'yi kendin ekle)
film   : scene.py, dialog.json, spec.template.json, TREATMENT.md, SHOTLIST.md, CREDITS.md, build.py
film3d : dialog.json, spec3d.template.json, TREATMENT.md, SHOTLIST.md, CREDITS.md, build.py

Var olan dosyaların üstüne yazmaz.
"""
import argparse
import shutil
import sys
from pathlib import Path

SKILL = Path(__file__).resolve().parent.parent
TPL = SKILL / "assets" / "templates"
FILES = {
    "still": ["scene.py"],
    "film": ["scene.py", "dialog.json", "spec.template.json", "TREATMENT.md", "SHOTLIST.md", "CREDITS.md", "build.py"],
    "film3d": ["dialog.json", "spec3d.template.json", "TREATMENT.md", "SHOTLIST.md", "CREDITS.md", "build.py"],
}


def wh(s):
    w, h = s.lower().split("x")
    return int(w), int(h)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("folder")
    p.add_argument("--type", choices=FILES, default="film")
    p.add_argument("--title", required=True)
    p.add_argument("--style", default="(seçilecek)")
    p.add_argument("--duration", default="(kullanıcıya sor)")
    p.add_argument("--size", default="1280x720", help="çıktı videosu")
    p.add_argument("--canvas", help="SVG tuvali (varsayılan: still 1200x1600 = 3:4; 4:5 için 1200x1500, kare 1200x1200; film = --size)")
    p.add_argument("--fps", type=int, default=24)
    p.add_argument("--music", default="sakin, sinematik, enstrümantal")
    a = p.parse_args()

    ow, oh = wh(a.size)
    cw, ch = wh(a.canvas) if a.canvas else ((1200, 1600) if a.type == "still" else (ow, oh))
    view_h = round(cw * oh / ow)
    sub = {
        "TITLE": a.title, "STYLE": a.style, "DURATION": a.duration, "SIZE": f"{ow}×{oh}", "FPS": str(a.fps),
        "WIDTH": str(cw), "HEIGHT": str(ch), "WIDTH_OUT": str(ow), "HEIGHT_OUT": str(oh),
        "VIEW_H": str(view_h), "W10": str(round(cw * .1)), "H10": str(round(ch * .1)), "W80": str(round(cw * .8)),
        "VIEW_H80": str(round(view_h * .8)), "W25": str(round(cw * .25)), "H25": str(round(ch * .3)),
        "W50": str(round(cw * .5)), "VIEW_H50": str(round(view_h * .5)),
        "SKILL_DIR": str(SKILL), "MODE": "film3d" if a.type == "film3d" else "film", "MUSIC_PROMPT": a.music,
    }
    out = Path(a.folder)
    out.mkdir(parents=True, exist_ok=True)
    made = []
    for f in FILES[a.type]:
        dst = out / f
        if dst.exists():
            print(f"  atlandı (var): {dst}")
            continue
        text = (TPL / f).read_text(encoding="utf-8")
        for k, v in sub.items():
            text = text.replace("{{" + k + "}}", v)
        dst.write_text(text, encoding="utf-8")
        made.append(f)
    print(f"{out}: {', '.join(made) or 'yeni dosya yok'}")
    nxt = {
        "still": "scene.py'yi düzenle → python scene.py → render.py scene.svg scene.png --check → bak/düzelt (2–4 tur)",
        "film": "TREATMENT.md → SHOTLIST.md → scene.py + dialog.json → spec.template.json (@l02 zamanları) → python build.py --preview",
        "film3d": "TREATMENT.md → model (meshy.py veya CC0) → spec3d.template.json → python build.py --preview",
    }[a.type]
    print("Sonraki adım:", nxt)


if __name__ == "__main__":
    main()
