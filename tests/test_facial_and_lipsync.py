"""Unit tests for paint-ai facial expressions and lip-sync improvements.

Run: pytest tests/test_facial_and_lipsync.py
"""
from __future__ import annotations

import json
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import figkit
import film
import film3d
import paintkit
import stagekit
import svgkit
import voice


def _char_alignment(text: str, char_dur: float = 0.08):
    chars, starts, ends = [], [], []
    t = 0.0
    for ch in text:
        chars.append(ch)
        starts.append(round(t, 4))
        t += char_dur
        ends.append(round(t, 4))
    return {"chars": list(zip(chars, starts, ends)), "words": []}


def test_turkish_viseme_mapping_and_hold():
    # Capital Turkish İ must map to I (not None due to Python's 'i\u0307' lowercasing)
    assert film.viseme_of("İ") == "I"
    assert film.viseme_of("I") == "I"
    assert film.viseme_of("ö") == "O"
    assert film.viseme_of("Ö") == "O"
    assert film.viseme_of("ü") == "U"
    assert film.viseme_of("ğ") == "_hold"
    assert film.viseme_of("y") == "etc"

    # 'yağmur' -> 'ğ' should lengthen 'a' (A), not snap to 'etc'
    al = _char_alignment("yağmur", char_dur=0.09)
    segs = film.viseme_segments(al, offset=0.0, fps=24.0)
    vis_list = [v for _, _, v in segs]
    assert "A" in vis_list
    assert "MBP" in vis_list
    assert "U" in vis_list

    # 'İstanbul' -> starts with I, contains A, MBP, U
    al2 = _char_alignment("İstanbul", char_dur=0.09)
    segs2 = film.viseme_segments(al2, offset=0.0, fps=24.0)
    vis2 = [v for _, _, v in segs2]
    assert vis2[0] == "I"
    assert "A" in vis2 and "MBP" in vis2 and "U" in vis2


def test_multiline_visemes_merged_in_film(tmp_path):
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 400">'
        + svgkit.viseme_mouth("hero", 200, 200)
        + "</svg>"
    )
    (tmp_path / "scene.svg").write_text(svg, encoding="utf-8")
    for idx, txt in ((1, "Baba"), (2, "Öyle")):
        al = voice.fake_alignment(txt)
        (tmp_path / f"l0{idx}.json").write_text(json.dumps({"alignment": al}), encoding="utf-8")

    spec = {
        "svg": "scene.svg",
        "duration": 6.0,
        "lipsync": [
            {"alignment": "l01.json", "t": 0.5,
             "visemes": {k: f"hero-agiz-{k}" for k in ("A", "E", "O", "MBP", "FV", "rest")}},
            {"alignment": "l02.json", "t": 3.0,
             "visemes": {k: f"hero-agiz-{k}" for k in ("A", "E", "O", "MBP", "FV", "rest")}},
        ],
    }
    norm = film.normalize(spec, tmp_path)
    sc = norm["scenes"][0]
    # Both lines for the same mouth must merge into ONE viseme entry so line 2 cannot erase line 1!
    assert len(sc["visemes"]) == 1
    segs = sc["visemes"][0]["segs"]
    assert any(0.3 <= a <= 1.2 for a, _, _, _ in segs)
    assert any(2.8 <= a <= 3.8 for a, _, _, _ in segs)


def test_figkit_dynamic_expressions_valid_xml_no_duplicate_ids():
    D = paintkit.Defs("t_")
    fig_svg = figkit.figure(D, "baba", 400, 900, 500, "man", beard=True, expr="worried", exprs="core")
    por_svg = figkit.portrait(D, "pB", 960, 1080, 1.0, "man", beard=True, expr="worried", exprs="core")
    doc_svg = paintkit.doc(D, fig_svg + por_svg)
    ET.fromstring(doc_svg)  # valid XML

    ids = re.findall(r'\bid="([^"]+)"', doc_svg)
    assert len(ids) == len(set(ids)), "Duplicate SVG IDs detected!"

    # Check dynamic expression switch targets exist on both figure and portrait
    for prefix in ("baba", "pB"):
        assert f"{prefix}-kas-l-sw" in ids
        assert f"{prefix}-kas-r-sw" in ids
        assert f"{prefix}-kas-l-angry" in ids
        assert f"{prefix}-kapak" in ids
        assert f"{prefix}-kapak-smile" in ids
        assert f"{prefix}-agiz-rest-angry" in ids
        assert f"{prefix}-biyik" in ids
        assert f"{prefix}-sakal" in ids
    assert "pB-mimik" in ids and "pB-mimik-angry" in ids


def test_stagekit_expr_look_brow_and_horse_rider(tmp_path):
    ses = tmp_path / "ses"
    ses.mkdir()
    al1 = voice.fake_alignment("İstanbul'da yağmur başlıyor.")
    al2 = voice.fake_alignment("Öyleyse yola çıkalım.")
    for lid, al in (("l01", al1), ("l02", al2)):
        w = voice.words_from_alignment(al)
        dur = al["character_end_times_seconds"][-1] + 0.1
        (ses / f"{lid}.json").write_text(json.dumps({"alignment": al, "words": w, "duration": dur}), encoding="utf-8")
    (ses / "manifest.json").write_text(json.dumps({
        "total": 8.0,
        "lines": [
            {"id": "l01", "speaker": "Baba", "text": "İstanbul'da yağmur başlıyor.", "file": "l01.mp3", "t": 0.5, "duration": 2.6},
            {"id": "l02", "speaker": "Baba", "text": "Öyleyse yola çıkalım.", "file": "l02.mp3", "t": 4.0, "duration": 2.2},
        ],
    }), encoding="utf-8")

    stagekit.setup(tmp_path)
    S = stagekit.cu("cu_baba", None, None, "pB", "man", beard=True, expr="worried", exprs="core")
    S.add(stagekit.horse_rider(S.D, "at1", 200, 900))  # regression: used to crash with ModuleNotFoundError: figs
    sh = stagekit.cut(0, "cu_baba", stagekit.V(960, 540, 1920))
    sh.expr("pB", 3.5, "angry").expr("pB", 6.2, "smile").look("pB", 1.0, 0.5, -0.3).brow("pB", 2.0, -0.4, tilt=8)
    stagekit.speaks("l01", "pB")
    stagekit.speaks("l02", "pB")
    spec = stagekit.build("Test")

    sc = spec["scenes"][0]
    assert "switches" in sc
    assert "pB-kas-l-sw" in sc["switches"]
    assert "pB-kapak" in sc["switches"]
    assert "pB-mimik" in sc["switches"]
    assert "pB-agiz-rest" in sc["switches"]
    assert any(ls.get("moustache") == "pB-biyik" for ls in spec["lipsync"])
    assert any(ls.get("jaw") == "pB-sakal" for ls in spec["lipsync"])
    assert spec["loudness"] == -14


def test_film3d_expressions_blink_and_multiline_lipsync(tmp_path):
    al = voice.fake_alignment("Merhaba dünya")
    (tmp_path / "l01.json").write_text(json.dumps({"alignment": al}), encoding="utf-8")
    (tmp_path / "l02.json").write_text(json.dumps({"alignment": al}), encoding="utf-8")
    spec = {
        "duration": 6.0,
        "models": [{
            "id": "face",
            "file": "https://example.com/face.glb",
            "lipsync": [
                {"alignment": "l01.json", "t": 0.5, "preset": "arkit"},
                {"alignment": "l02.json", "t": 3.0, "preset": "arkit"},
            ],
            "expressions": [
                {"preset": "angry", "t0": 0.0, "t1": 3.0, "weight": 0.8},
                {"preset": "smile", "t0": 2.8, "t1": 6.0},
            ],
            "blink": True,
        }],
    }
    norm = film3d.normalize(spec, tmp_path)
    m = norm["models"][0]
    assert len(m["lips"]) == 2
    assert len(m["expressions"]) == 2
    assert "browDownLeft" in m["expressions"][0]["morphs"]
    assert "mouthSmileLeft" in m["expressions"][1]["morphs"]
    assert m["blink"]["every"] == 3.4


def test_voice_srt_cues_long_token_no_crash():
    words = [{"word": "A" * 60, "start": 0.0, "end": 2.0}]
    cues = voice.srt_cues(words, 0.0)
    assert len(cues) == 1
    assert cues[0][2] == "A" * 60
