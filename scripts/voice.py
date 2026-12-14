"""ElevenLabs ses araçları — paint-ai filmleri için seslendirme, efekt ve müzik.

API anahtarı: ELEVENLABS_API_KEY ortam değişkeni (asla dosyaya/commit'e yazma).
Yalnızca standart kütüphane + ffmpeg (dry-run için) kullanır.

Komutlar:
  python voice.py quota
  python voice.py voices [--search ahmet] [--language tr] [--page-size 30]
  python voice.py tts dialog.json --out ses/ [--dry-run] [--gap 0.4] [--start 0.5]
  python voice.py sfx "kılıç şakırtısı, metal" --duration 2.5 --out ses/kilic.mp3 [--dry-run]
  python voice.py music "Osmanlı mehter marşı, davul ve zurna, ağır tempo" --length 30 --out ses/muzik.mp3 [--instrumental] [--dry-run]
  python voice.py level ses/l*.mp3 [--target -17]      # var olan satırları aynı ses seviyesine çek (yerinde)

dialog.json:
{
  "model": "eleven_multilingual_v2",          # Türkçe destekli: eleven_v3, eleven_v4, eleven_multilingual_v2, eleven_flash_v2_5
  "voices": {"Anlatıcı": "<voice_id>", "Yeniçeri": "<voice_id>"},
  "settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.0, "speed": 1.0},
  "loudness": -17,                             # her satır bu LUFS'a çekilir (sesler arası 10 dB fark olabiliyor); null = kapalı
  "lines": [
    {"id": "l01", "speaker": "Anlatıcı", "text": "1558 yılı, Rumeli'de bir köy...", "pause_after": 0.6},
    {"id": "l02", "speaker": "Yeniçeri", "text": "Bu dört çocuk deftere yazılsın.", "mouth": "yeniceri-agiz",
     "settings": {"stability": 0.35}}
  ]
}

tts çıktısı (--out klasörüne):
  l01.mp3, l01.json  (alignment + words + duration)
  manifest.json      (satırlar, süreler, yerleşim zamanları)
  film-audio.json    (film.py spec'ine yapıştırılacak "audio", "lipsync", "subtitles" blokları)
                     Satırda "mouth"/"mouth_closed" -> açık/kapalı ağız; "visemes": {"A": id, ...} ya da
                     "visemes": "kahraman-agiz" (kahraman-agiz-A/-E/-O/-MBP/-FV/-rest) -> viseme ağız seti
"""
import argparse
import base64
import json
import os
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

API = "https://api.elevenlabs.io"
DEFAULT_TTS_MODEL = "eleven_multilingual_v2"
DEFAULT_SFX_MODEL = "eleven_text_to_sound_v3"
DEFAULT_MUSIC_MODEL = "music_v2_5"
CHARS_PER_SEC = 12.5  # dry-run konuşma hızı tahmini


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


def api_key():
    k = env_key("ELEVENLABS_API_KEY")
    if not k:
        sys.exit("ELEVENLABS_API_KEY tanımlı değil. Anahtarı ortam değişkenine koy ya da --dry-run kullan.")
    return k


def request(method, path, body=None, query=None, raw=False):
    url = API + path + ("?" + urllib.parse.urlencode(query, doseq=True) if query else "")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method)
    req.add_header("xi-api-key", api_key())
    if data is not None:
        req.add_header("Content-Type", "application/json")
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            payload = r.read()
    except urllib.error.HTTPError as e:
        detail = e.read().decode(errors="replace")[:600]
        sys.exit(f"ElevenLabs HTTP {e.code} {path}: {detail}")
    return payload if raw else json.loads(payload)


# --- Yardımcılar ------------------------------------------------------------
def words_from_alignment(al):
    words, cur, start, end = [], "", None, None
    for ch, s, e in zip(al["characters"], al["character_start_times_seconds"], al["character_end_times_seconds"]):
        if ch.isspace():
            if cur:
                words.append({"word": cur, "start": round(start, 3), "end": round(end, 3)})
            cur, start = "", None
            continue
        if start is None:
            start = s
        cur += ch
        end = e
    if cur:
        words.append({"word": cur, "start": round(start, 3), "end": round(end, 3)})
    return words


def srt_time(s):
    ms = int(round(s * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def srt_cues(words, t0, max_chars=84, min_dur=1.8):
    """Kelime zamanlarından ≤84 karakterlik (2×42) altyazı parçaları üretir."""
    cues, cur = [], []
    for w in words:
        if cur and len(" ".join(x["word"] for x in cur + [w])) > max_chars:
            cues.append(cur)
            cur = []
        cur.append(w)
        if w["word"][-1:] in ".!?…" and len(" ".join(x["word"] for x in cur)) > 20:
            cues.append(cur)
            cur = []
    if cur:
        cues.append(cur)
    out = []
    for c in cues:
        text = " ".join(x["word"] for x in c)
        if len(text) > 42:  # iki satıra böl, ortaya en yakın boşluktan
            spaces = [i for i, ch in enumerate(text) if ch == " "]
            if spaces:
                mid = min(spaces, key=lambda i: abs(i - len(text) / 2))
                text = text[:mid] + "\n" + text[mid + 1:]
        out.append([t0 + c[0]["start"], t0 + c[-1]["end"], text])
    for i, cue in enumerate(out):  # okuma süresi: en az 1.8 sn (sonraki parçaya çarpmadan)
        limit = out[i + 1][0] - 0.05 if i + 1 < len(out) else cue[0] + 99
        cue[1] = min(max(cue[1] + 0.6, cue[0] + min_dur), limit)
    return out


def fake_alignment(text):
    chars, starts, ends, t = [], [], [], 0.05
    for ch in text:
        d = (0.5 / CHARS_PER_SEC) if ch.isspace() else (1.0 / CHARS_PER_SEC)
        if ch in ",;:":
            d += 0.18
        if ch in ".!?…":
            d += 0.55
        chars.append(ch)
        starts.append(round(t, 3))
        t += d
        ends.append(round(t, 3))
    return {"characters": chars, "character_start_times_seconds": starts, "character_end_times_seconds": ends}


def ffmpeg():
    p = shutil.which("ffmpeg")
    if not p:
        sys.exit("ffmpeg bulunamadı (dry-run ve süre ölçümü için gerekli)")
    return p


def silent_mp3(path, seconds, tone=None):
    src = f"sine=frequency={tone}:duration={seconds}" if tone else f"anullsrc=r=44100:cl=mono"
    cmd = [ffmpeg(), "-y", "-loglevel", "error", "-f", "lavfi", "-i", src, "-t", f"{seconds:.3f}",
           "-q:a", "6", str(path)]
    if tone:
        cmd[-1:-1] = ["-af", "volume=0.05"]
    subprocess.run(cmd, check=True)


def level_audio(path, target=-17.0):
    """Loudness-normalise one speech file in place (EBU R128 + true-peak limit); timing is unchanged.
    ElevenLabs voices come out up to ~10 dB apart (a soft narrator vs. a loud character), which buries
    quiet voices under music even with ducking."""
    path = Path(path)
    tmp = path.with_name(path.stem + ".lvl" + path.suffix)
    subprocess.run([ffmpeg(), "-y", "-loglevel", "error", "-i", str(path), "-af",
                    f"loudnorm=I={float(target):g}:TP=-1.5:LRA=7,aresample=44100", "-c:a", "libmp3lame", "-q:a", "2",
                    str(tmp)], check=True)
    os.replace(tmp, path)


def media_duration(path):
    probe = shutil.which("ffprobe")
    if not probe:
        return None
    r = subprocess.run([probe, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def remaining_chars():
    sub = request("GET", "/v1/user/subscription")
    return sub.get("character_limit", 0) - sub.get("character_count", 0), sub


# --- Komutlar ---------------------------------------------------------------
def cmd_level(a):
    for f in a.files:
        level_audio(f, a.target)
        print(f"{f}: {a.target:g} LUFS")


def cmd_quota(a):
    rem, sub = remaining_chars()
    print(json.dumps({"tier": sub.get("tier"), "used": sub.get("character_count"),
                      "limit": sub.get("character_limit"), "remaining": rem,
                      "reset_unix": sub.get("next_character_count_reset_unix")}, ensure_ascii=False, indent=2))


def cmd_voices(a):
    q = {"page_size": a.page_size}
    if a.search:
        q["search"] = a.search
    if a.language:
        q["language"] = a.language
    res = request("GET", "/v2/voices", query=q)
    for v in res.get("voices", []):
        langs = ",".join(sorted({l.get("language", "") for l in v.get("verified_languages") or []}))
        lab = v.get("labels") or {}
        print(f'{v["voice_id"]}  {v.get("name", ""):<24} {lab.get("gender", ""):<7} {lab.get("age", ""):<12} '
              f'{lab.get("accent", ""):<12} [{langs}]')
    if res.get("has_more"):
        print(f"... daha fazla var (toplam {res.get('total_count')}), --search ile daralt")


def cmd_tts(a):
    spec = json.loads(Path(a.dialog).read_text(encoding="utf-8"))
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    lines = spec["lines"]
    model = spec.get("model", DEFAULT_TTS_MODEL)
    base_settings = spec.get("settings", {})
    total_chars = sum(len(l["text"]) for l in lines)

    if not a.dry_run:
        rem, _ = remaining_chars()
        if total_chars > rem:
            sys.exit(f"Kota yetmiyor: gereken {total_chars} karakter, kalan {rem}. Durdum — kredi satın alma, kullanıcıya bildir.")
        print(f"{total_chars} karakter harcanacak (kalan {rem}).")

    t = a.start
    manifest, audio, lipsync, subs, cues = [], [], [], [], []
    for i, line in enumerate(lines):
        lid = line.get("id", f"l{i + 1:02d}")
        mp3, js = out / f"{lid}.mp3", out / f"{lid}.json"
        if a.dry_run:
            al = fake_alignment(line["text"])
            dur = al["character_end_times_seconds"][-1] + 0.15
            silent_mp3(mp3, dur, tone=220 + 40 * (i % 4))
        else:
            voice_id = spec["voices"][line["speaker"]]
            body = {"text": line["text"], "model_id": line.get("model", model),
                    "voice_settings": {**base_settings, **line.get("settings", {})}}
            if i > 0 and lines[i - 1].get("speaker") == line.get("speaker"):
                body["previous_text"] = lines[i - 1]["text"]
            if i + 1 < len(lines) and lines[i + 1].get("speaker") == line.get("speaker"):
                body["next_text"] = lines[i + 1]["text"]
            res = request("POST", f"/v1/text-to-speech/{voice_id}/with-timestamps", body=body,
                          query={"output_format": "mp3_44100_128"})
            mp3.write_bytes(base64.b64decode(res["audio_base64"]))
            if spec.get("loudness", -17) is not None:
                level_audio(mp3, spec.get("loudness", -17))
            al = res.get("alignment") or res.get("normalized_alignment")
            dur = media_duration(mp3) or (al["character_end_times_seconds"][-1] + 0.1)
        words = words_from_alignment(al)
        sub_text = line.get("subtitle") or line["text"]
        js.write_text(json.dumps({"text": line["text"], "subtitle": sub_text, "speaker": line.get("speaker"),
                                  "duration": round(dur, 3), "alignment": al, "words": words},
                                 ensure_ascii=False, indent=1), encoding="utf-8")
        manifest.append({"id": lid, "speaker": line.get("speaker"), "text": line["text"],
                         "file": mp3.name, "t": round(t, 3), "duration": round(dur, 3)})
        audio.append({"file": str(mp3.as_posix()), "t": round(t, 3), "volume": 1.0})
        vis = line.get("visemes")
        if isinstance(vis, str):      # "visemes": "kahraman-agiz" -> kahraman-agiz-A, -E, -O, -MBP, -FV, -rest
            vis = {k: f"{vis}-{k}" for k in ("A", "E", "O", "MBP", "FV", "rest")}
        if vis:
            lipsync.append({"visemes": vis, "alignment": str(js.as_posix()), "t": round(t, 3)})
        elif line.get("mouth"):
            lipsync.append({"layer": line["mouth"], "closed": line.get("mouth_closed"),
                            "alignment": str(js.as_posix()), "t": round(t, 3)})
        if line.get("subtitle"):
            subs.append({"t0": round(t, 3), "t1": round(t + max(1.8, dur + 0.6), 3),
                         "text": sub_text, "speaker": line.get("speaker")})
            cues.append([t, t + max(1.8, dur + 0.6), sub_text])
        else:
            subs.append({"from": str(js.as_posix()), "t": round(t, 3), "speaker": line.get("speaker")})
            cues.extend(srt_cues(words, t))
        print(f"{lid}: {dur:5.2f} sn @ {t:6.2f}  {line.get('speaker', '')}: {line['text'][:50]}")
        t += dur + line.get("pause_after", a.gap)

    (out / "manifest.json").write_text(json.dumps({"total": round(t, 3), "lines": manifest}, ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "film-audio.json").write_text(json.dumps({"audio": audio, "lipsync": lipsync, "subtitles": subs},
                                                    ensure_ascii=False, indent=2), encoding="utf-8")
    (out / "film.srt").write_text("\n".join(f"{i}\n{srt_time(a)} --> {srt_time(b)}\n{txt}\n"
                                            for i, (a, b, txt) in enumerate(cues, 1)), encoding="utf-8")
    print(f"Toplam ~{t:.2f} sn. {out / 'film-audio.json'} içeriğini film spec'ine ekle. Altyazı: {out / 'film.srt'}")


def cmd_sfx(a):
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    if a.dry_run:
        silent_mp3(out, a.duration or 2.0, tone=880)
    else:
        body = {"text": a.prompt, "model_id": a.model, "prompt_influence": a.influence, "loop": a.loop}
        if a.duration:
            body["duration_seconds"] = max(0.5, min(30.0, a.duration))
        out.write_bytes(request("POST", "/v1/sound-generation", body=body,
                                query={"output_format": "mp3_44100_128"}, raw=True))
    print(out)


MUSIC_MAX = 600.0  # API: tek istekte en fazla 600 sn; daha uzun müzik parçalara bölünür
XFADE = 4.0        # parçalar arası çapraz geçiş (sn)


def cmd_music(a):
    out = Path(a.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    length = max(3.0, a.length)
    if a.dry_run:
        silent_mp3(out, length, tone=110)
        print(out)
        return
    if length <= MUSIC_MAX:
        body = {"prompt": a.prompt, "music_length_ms": int(length * 1000),
                "model_id": a.model, "force_instrumental": a.instrumental}
        out.write_bytes(request("POST", "/v1/music", body=body, raw=True))
        print(out)
        return
    # Uzun müzik: n parça üret, ffmpeg acrossfade ile birleştir (süre sınırı yok).
    n = 1
    while (length + XFADE * (n - 1)) / n > MUSIC_MAX:
        n += 1
    seg = (length + XFADE * (n - 1)) / n
    parts = []
    for i in range(n):
        prompt = f"{a.prompt} (bölüm {i + 1}/{n}, aynı tema ve tempo devam ediyor)"
        body = {"prompt": prompt, "music_length_ms": int(seg * 1000),
                "model_id": a.model, "force_instrumental": a.instrumental}
        part = out.with_name(f"{out.stem}.part{i + 1}{out.suffix}")
        part.write_bytes(request("POST", "/v1/music", body=body, raw=True))
        parts.append(part)
        print(f"parça {i + 1}/{n}: {seg:.0f} sn")
    cmd = [ffmpeg(), "-y", "-loglevel", "error"]
    for p_ in parts:
        cmd += ["-i", str(p_)]
    chain, last = [], "[0:a]"
    for i in range(1, n):
        lab = f"[x{i}]"
        chain.append(f"{last}[{i}:a]acrossfade=d={XFADE}:c1=tri:c2=tri{lab}")
        last = lab
    cmd += ["-filter_complex", ";".join(chain), "-map", last, "-q:a", "2", str(out)]
    subprocess.run(cmd, check=True)
    for p_ in parts:
        p_.unlink()
    print(out)


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    sp.add_parser("quota").set_defaults(fn=cmd_quota)
    v = sp.add_parser("voices")
    v.add_argument("--search")
    v.add_argument("--language")
    v.add_argument("--page-size", type=int, default=30)
    v.set_defaults(fn=cmd_voices)
    t = sp.add_parser("tts")
    t.add_argument("dialog")
    t.add_argument("--out", default="ses")
    t.add_argument("--gap", type=float, default=0.4, help="satırlar arası varsayılan boşluk (sn)")
    t.add_argument("--start", type=float, default=0.5, help="ilk satırın film içindeki başlangıcı (sn)")
    t.add_argument("--dry-run", action="store_true", help="API çağırmadan sessiz mp3 + tahmini zamanlama üret")
    t.set_defaults(fn=cmd_tts)
    s = sp.add_parser("sfx")
    s.add_argument("prompt")
    s.add_argument("--out", required=True)
    s.add_argument("--duration", type=float)
    s.add_argument("--influence", type=float, default=0.3)
    s.add_argument("--loop", action="store_true")
    s.add_argument("--model", default=DEFAULT_SFX_MODEL)
    s.add_argument("--dry-run", action="store_true")
    s.set_defaults(fn=cmd_sfx)
    m = sp.add_parser("music")
    m.add_argument("prompt")
    m.add_argument("--out", required=True)
    m.add_argument("--length", type=float, default=30, help="saniye (3+, sınır yok; 600 üstü otomatik parçalı)")
    m.add_argument("--instrumental", action="store_true")
    m.add_argument("--model", default=DEFAULT_MUSIC_MODEL)
    m.add_argument("--dry-run", action="store_true")
    m.set_defaults(fn=cmd_music)
    lv = sp.add_parser("level", help="konuşma dosyalarını yerinde aynı LUFS seviyesine çek")
    lv.add_argument("files", nargs="+")
    lv.add_argument("--target", type=float, default=-17.0)
    lv.set_defaults(fn=cmd_level)
    a = p.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
