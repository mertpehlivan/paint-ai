"""Açık lisanslı ses efekti / müzik arama + indirme + atıf (CREDITS) aracı — paint-ai filmleri için.

Yalnızca standart kütüphane (Python 3.10+) ve dönüştürme için ffmpeg kullanır.
Ayrıntılı rehber: docs/ses-kutuphaneleri.md

Kaynaklar (API'li):
  openverse  api.openverse.org      anahtar gerekmez (anonim: 20 sonuç/sayfa, ~100 istek/dk, 1000/gün)
                                    isteğe bağlı OPENVERSE_TOKEN (Bearer) ile daha yüksek limit
  wikimedia  commons.wikimedia.org  anahtar gerekmez; User-Agent'a iletişim için SOUNDS_CONTACT
                                    (e-posta ya da URL) koyun (Wikimedia UA politikası)
  freesound  freesound.org/apiv2    FREESOUND_API_KEY gerekir (token auth). Yalnız HQ önizleme
                                    (mp3 ~128 kbps) indirilir; orijinal dosya OAuth2 ister.
  ccmixter   ccmixter.org/api/query anahtar gerekmez (müzik/remiks; çoğu CC 3.0)
API'si olmayanlar (Pixabay, Mixkit, Kenney, Sonniss, Incompetech, YouTube Audio Library, ...):
  dosyayı siteden kendiniz indirin, sonra `add-local` ile CREDITS kaydını yazdırın.

Komutlar:
  python sounds.py search "rain on roof" [--type sfx|music] [--source openverse,wikimedia,freesound,ccmixter]
                          [--license commercial|by|cc0|all] [--min-dur 2] [--max-dur 30] [--limit 20]
                          [--json] [--dry-run]
  python sounds.py get openverse:<uuid> --out ses/yagmur.mp3 [--mod "kırpıldı 0-8 sn"] [--allow-nc] [--dry-run]
  python sounds.py get wikimedia:<pageid> --out ses/ney.mp3
  python sounds.py get freesound:<id> --out ses/kapi.mp3
  python sounds.py add-local ses/whoosh.mp3 --source pixabay --url <sayfa-url> --title "Whoosh" --creator "Ad"
  python sounds.py credits [ses/]          # YouTube açıklaması için atıf bloğu
  python sounds.py licenses                # bilinen lisans kodları

Varsayılan filtre: yalnız ticari kullanıma izin veren lisanslar (CC0, PDM/PD, CC BY, CC BY-SA, ...).
`get` NC / ND / Sampling+ lisanslarını --allow-nc olmadan, tanınmayan lisansları hiçbir zaman indirmez.
Her `get`/`add-local`, çıktı dosyasının klasöründeki credits.json'a kayıt ekler ve CREDITS.md'yi yeniden yazar.
"""
from __future__ import annotations

import argparse
import datetime as _dt
import html
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

VERSION = "1.0"
OPENVERSE = "https://api.openverse.org/v1/audio/"
COMMONS = "https://commons.wikimedia.org/w/api.php"
FREESOUND = "https://freesound.org/apiv2/"
CCMIXTER = "https://ccmixter.org/api/query"
ALL_SOURCES = ("openverse", "wikimedia", "freesound", "ccmixter")

# --------------------------------------------------------------------------- licences

CC_NAMES = {"by": "CC BY", "by-sa": "CC BY-SA", "by-nd": "CC BY-ND", "by-nc": "CC BY-NC",
            "by-nc-sa": "CC BY-NC-SA", "by-nc-nd": "CC BY-NC-ND",
            "sampling+": "CC Sampling+", "nc-sampling+": "CC NC-Sampling+"}

# commercial: True / False / "limited" (allowed with conditions, see note)
CUSTOM = {
    "cc0": dict(name="CC0 1.0", url="https://creativecommons.org/publicdomain/zero/1.0/",
                commercial=True, attribution=False),
    "pdm": dict(name="Public Domain Mark 1.0", url="https://creativecommons.org/publicdomain/mark/1.0/",
                commercial=True, attribution=False,
                note="Kamu malı işareti: hak durumu ülkeye göre değişebilir; kayıt tarihini kontrol edin."),
    "pd": dict(name="Public domain", url="https://commons.wikimedia.org/wiki/Commons:Copyright_tags",
               commercial=True, attribution=False,
               note="Kamu malı iddiası kaynağın beyanıdır; beste ≠ kayıt, ülkeye göre farklı olabilir."),
    "gfdl": dict(name="GNU FDL", url="https://www.gnu.org/licenses/fdl-1.3.html", commercial=True,
                 attribution=True, share_alike=True,
                 note="GFDL tam lisans metninin eserle birlikte verilmesini ister; filmde pratik değil."),
    "fal": dict(name="Free Art License 1.3", url="https://artlibre.org/licence/lal/en/", commercial=True,
                attribution=True, share_alike=True),
    "pixabay": dict(name="Pixabay Content License", url="https://pixabay.com/service/license-summary/",
                    commercial=True, attribution=False,
                    template='"{title}" by {creator} via Pixabay ({page})',
                    note="Tek başına (değiştirilmeden) satış/dağıtım yasak; kalkan simgeli parçalar "
                         "Content ID'ye kayıtlı -> sayfadan sertifika indirin; sayfa URL'sini saklayın."),
    "mixkit-sfx": dict(name="Mixkit Sound Effects Free License", url="https://mixkit.co/license/#sfxFree",
                       commercial=True, attribution=False,
                       note="Ses dosyasını tek başına/stok olarak dağıtmak ve Content ID'ye kaydetmek yasak."),
    "mixkit-music": dict(name="Mixkit Stock Music Free License", url="https://mixkit.co/license/#musicFree",
                         commercial="limited", attribution=False,
                         note="YouTube/sosyal medya/reklam olur; TV-radyo yayını, oyun, CD/DVD olmaz; remiks yasak."),
    "sonniss-gdc": dict(name="Sonniss #GameAudioGDC Bundle License",
                        url="https://sonniss.com/gdc-bundle-license", commercial=True, attribution=False,
                        note="Ses efekti olarak yeniden dağıtım ve AI/ML eğitimi yasak."),
    "zapsplat-basic": dict(name="Zapsplat Standard License (ücretsiz üye)",
                           url="https://www.zapsplat.com/license-type/standard-license/",
                           commercial=True, attribution=True, template="Sound from Zapsplat.com",
                           note="Ücretsiz üyelikte atıf zorunlu; Gold'da gerekmez."),
    "youtube-al": dict(name="YouTube Audio Library license",
                       url="https://support.google.com/youtube/answer/3376882",
                       commercial="limited", attribution=False,
                       note="YouTube içinde güvenli (Content ID yok); YouTube dışı kullanım belirsiz. "
                            "CC BY parçalar için --license by kullanın."),
    "bensound-free": dict(name="Bensound Free License with Attribution", url="https://www.bensound.com/licensing",
                          commercial="limited", attribution=True,
                          template="{code_or_default}",
                          note="İndirme penceresindeki metni aynen yapıştırın; her video için ayrı kod."),
    "uppbeat-free": dict(name="Uppbeat Free licence", url="https://uppbeat.io/user-agreement",
                         commercial="limited", attribution=True, template="{code_or_default}",
                         note="Kredi kodu tek parça + tek video için geçerli; yalnız kendi kanalınız."),
    "freetouse": dict(name="Free To Use License", url="https://freetouse.com/license",
                      commercial="limited", attribution=True,
                      template="Music from Free To Use / Source: https://freetouse.com/music / {title} by {creator}",
                      note="Kişisel içerik (monetize dahil) serbest; marka/sponsorlu içerik ücretli plan ister. "
                           "AI eğitimi yasak."),
}
SOURCE_DEFAULT_LICENSE = {"pixabay": "pixabay", "kenney": "cc0", "sonniss": "sonniss-gdc",
                          "incompetech": "by", "zapsplat": "zapsplat-basic", "youtube": "youtube-al",
                          "bensound": "bensound-free", "uppbeat": "uppbeat-free", "freetouse": "freetouse"}


def license_info(code: str | None, version: str | None = None, url: str | None = None,
                 raw: str | None = None) -> dict:
    """Canonical licence record with flags used for filtering and refusing."""
    code = (code or "unknown").lower()
    version = (version or "").strip() or None
    if code in CC_NAMES:
        nc = "nc" in code.split("-") or code == "nc-sampling+"
        info = dict(name=CC_NAMES[code] + (f" {version}" if version else ""),
                    url=url or (f"https://creativecommons.org/licenses/{code}/{version}/" if version
                                else f"https://creativecommons.org/licenses/{code}/"),
                    commercial=not nc and not code.startswith("sampling"), attribution=True,
                    share_alike=code.endswith("-sa"), no_derivatives=code.endswith("-nd"),
                    non_commercial=nc, sampling=code.endswith("sampling+"))
    elif code in CUSTOM:
        c = CUSTOM[code]
        info = dict(name=c["name"], url=url or c["url"], commercial=c["commercial"],
                    attribution=c["attribution"], share_alike=c.get("share_alike", False),
                    no_derivatives=False, non_commercial=False, sampling=False)
        if c.get("note"):
            info["note"] = c["note"]
    else:
        info = dict(name=f"bilinmiyor ({raw})" if raw else "bilinmiyor", url=url, commercial=False,
                    attribution=True, share_alike=False, no_derivatives=False, non_commercial=False,
                    sampling=False)
    info.update(code=code, version=version)
    if raw:
        info["raw"] = raw
    return info


_CC_URL = re.compile(r"creativecommons\.org/(licenses|publicdomain)/([a-z+\-]+)(?:/(\d(?:\.\d)?))?", re.I)
_CC_TXT = re.compile(r"\bcc[\s_-]*(by(?:[\s_-]*(?:nc|sa|nd))*)(?:[\s_-]*(\d\.\d))?", re.I)


def parse_license(*candidates: str | None, version: str | None = None) -> tuple[str, str | None]:
    """Map licence URLs / API codes / free text (Openverse, Freesound, Commons, ccMixter) to a code."""
    for raw in candidates:
        if not raw:
            continue
        s = str(raw).strip()
        low = s.lower()
        m = _CC_URL.search(low)
        if m:
            kind, part, ver = m.groups()
            if kind == "publicdomain":
                return ("cc0" if part == "zero" else "pdm"), ver
            return part.strip("-"), ver or version
        if low in CC_NAMES or low in CUSTOM:
            return low, version
        fs = {"creative commons 0": "cc0", "attribution": "by", "attribution noncommercial": "by-nc",
              "sampling+": "sampling+", "noncommercial sampling+": "nc-sampling+"}
        if low in fs:
            return fs[low], version
        if low in ("cc-zero", "cc0 1.0", "cc0-1.0") or low.startswith("cc0") or "cc-zero" in low:
            return "cc0", "1.0"
        if low in ("pd", "public domain") or low.startswith("pd-") or "public domain" in low:
            return ("pdm" if "mark" in low else "pd"), None
        if "gfdl" in low or "gnu free documentation" in low:
            return "gfdl", None
        if low.startswith("fal") or "free art licen" in low or "art libre" in low:
            return "fal", None
        m = _CC_TXT.search(low)
        if m:
            parts = re.split(r"[\s_-]+", m.group(1))
            order = [p for p in ("by", "nc", "sa", "nd") if p in parts]
            return "-".join(order), m.group(2) or version
        cm = {"by": "by", "sa": "by-sa", "nc": "by-nc", "nod": "by-nd", "byncsa": "by-nc-sa",
              "byncnd": "by-nc-nd", "splus": "sampling+", "ncsplus": "nc-sampling+"}
        if low in cm:
            return cm[low], version
    return "unknown", None


def allowed_by_filter(lic: dict, flt: str) -> bool:
    if flt == "all":
        return True
    if lic["code"] == "unknown":
        return False
    if flt == "cc0":
        return lic["code"] in ("cc0", "pdm", "pd")
    if flt == "by":  # commercial, no ShareAlike, no NoDerivatives
        return lic["commercial"] is True and not lic["share_alike"] and not lic["no_derivatives"]
    # commercial (default): commercial use + modifications allowed (film sync = adaptation)
    return bool(lic["commercial"]) and not lic["no_derivatives"]


# --------------------------------------------------------------------------- http

def user_agent() -> str:
    contact = os.environ.get("SOUNDS_CONTACT", "").strip() or "contact: set SOUNDS_CONTACT"
    return (f"paint-ai-sounds/{VERSION} ({contact}; open-source paint-ai skill) "
            f"Python-urllib/{sys.version_info.major}.{sys.version_info.minor}")


def redact(url: str) -> str:
    return re.sub(r"(token=)[^&]+", r"\1<FREESOUND_API_KEY>", url)


def http_json(url: str, headers: dict | None = None, retries: int = 2):
    h = {"User-Agent": user_agent(), "Accept": "application/json"}
    h.update(headers or {})
    for attempt in range(retries + 1):
        req = urllib.request.Request(url, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:300]
            if e.code == 429 and attempt < retries:
                wait = min(float(e.headers.get("Retry-After") or 5 * (attempt + 1)), 20)
                warn(f"429 (hız limiti) — {wait:.0f} sn bekleniyor: {redact(url)[:80]}")
                time.sleep(wait)
                continue
            raise RuntimeError(f"HTTP {e.code} {redact(url)}\n{body}") from None
        except urllib.error.URLError as e:
            raise RuntimeError(f"bağlantı hatası {redact(url)}: {e.reason}") from None


def warn(msg: str) -> None:
    print(f"[uyarı] {msg}", file=sys.stderr)


def die(msg: str, code: int = 1):
    print(f"[hata] {msg}", file=sys.stderr)
    sys.exit(code)


def strip_html(s: str | None) -> str:
    if not s:
        return ""
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s))).strip()


# --------------------------------------------------------------------------- result model

def make_item(source, id_, title, creator, duration, lic, page_url, preview_url, download_url,
              creator_url=None, filetype=None, extra_notes=None, attribution_hint=None) -> dict:
    return dict(source=source, id=str(id_), ref=f"{source}:{id_}", title=title or "(başlıksız)",
                creator=creator or "", creator_url=creator_url, duration=duration, license=lic,
                page_url=page_url, preview_url=preview_url, download_url=download_url,
                filetype=filetype, notes=list(extra_notes or []), attribution_hint=attribution_hint)


# ---- Openverse

OV_LENGTHS = (("shortest", 0, 30), ("short", 30, 120), ("medium", 120, 600), ("long", 600, 1e9))


def openverse_params(query, type_, flt, page, page_size, min_dur=None, max_dur=None):
    p = {"q": query, "page": page, "page_size": page_size}
    if min_dur is not None or max_dur is not None:  # server-side buckets; exact filter is client-side
        lo, hi = min_dur or 0, max_dur if max_dur is not None else 1e9
        p["length"] = ",".join(n for n, a, b in OV_LENGTHS if a <= hi and b >= lo)
    if flt == "cc0":
        p["license"] = "cc0,pdm"
    elif flt == "by":
        p["license"] = "cc0,pdm,by"
    elif flt == "commercial":
        p["license_type"] = "commercial,modification"
    if type_ == "music":
        p["category"] = "music"
    elif type_ == "sfx":  # freesound items carry no category; jamendo is music
        p["source"] = "freesound,wikimedia_audio"
    return p


def openverse_headers():
    tok = os.environ.get("OPENVERSE_TOKEN", "").strip()
    return {"Authorization": f"Bearer {tok}"} if tok else {}


def openverse_item(r: dict) -> dict:
    code, ver = parse_license(r.get("license_url"), r.get("license"), version=r.get("license_version"))
    lic = license_info(code, ver or r.get("license_version"), r.get("license_url"), raw=r.get("license"))
    dur = r.get("duration")
    notes = []
    if r.get("source") == "freesound":
        notes.append("Openverse'in Freesound kayıtlarında 'url' HQ önizleme mp3'tür (orijinal OAuth2 ister).")
    return make_item("openverse", r.get("id"), r.get("title"), r.get("creator"),
                     dur / 1000.0 if isinstance(dur, (int, float)) else None, lic,
                     r.get("foreign_landing_url"), r.get("url"), r.get("url"),
                     creator_url=r.get("creator_url"), filetype=r.get("filetype"), extra_notes=notes,
                     attribution_hint=r.get("attribution"))


def search_openverse(query, type_, flt, limit, min_dur, max_dur, dry):
    dur_filter = min_dur is not None or max_dur is not None
    page_size = 20 if dur_filter else min(20, max(1, limit))  # anonymous max is 20
    pages = min(3, math.ceil(limit / page_size) + (1 if dur_filter else 0))
    items = []
    for page in range(1, pages + 1):
        url = OPENVERSE + "?" + urllib.parse.urlencode(
            openverse_params(query, type_, flt, page, page_size, min_dur, max_dur))
        if dry:
            print(f"GET {url}")
            continue
        d = http_json(url, openverse_headers())
        items += [openverse_item(r) for r in d.get("results", [])]
        if page >= (d.get("page_count") or 1):
            break
    return items


def get_openverse(id_):
    url = f"{OPENVERSE}{urllib.parse.quote(id_)}/"
    return url, (lambda: openverse_item(http_json(url, openverse_headers())))


# ---- Wikimedia Commons

COMMONS_META = "LicenseShortName|LicenseUrl|Artist|AttributionRequired|UsageTerms|Credit|ObjectName|License"


def commons_params(**kw):
    p = {"action": "query", "format": "json", "formatversion": "2", "prop": "imageinfo|videoinfo",
         "iiprop": "url|extmetadata|mime|size|mediatype", "viprop": "derivatives",
         "iiextmetadatafilter": COMMONS_META}
    p.update(kw)
    return p


def commons_item(pg: dict) -> dict | None:
    ii = (pg.get("imageinfo") or [{}])[0]
    if ii.get("mediatype") != "AUDIO" and not str(ii.get("mime", "")).startswith("audio/"):
        return None
    md = {k: (v or {}).get("value") for k, v in (ii.get("extmetadata") or {}).items()}
    lurl = md.get("LicenseUrl")
    code, ver = parse_license(lurl, md.get("License"), md.get("LicenseShortName"), md.get("UsageTerms"))
    lic = license_info(code, ver, lurl, raw=md.get("LicenseShortName") or md.get("License"))
    if (code in ("pd", "pdm", "cc0") and md.get("LicenseShortName")
            and md["LicenseShortName"].strip().lower() not in lic["name"].lower()):
        lic["name"] = f"{lic['name']} ({md['LicenseShortName']})"
    title = strip_html(md.get("ObjectName")) or re.sub(r"^File:|\.[a-z0-9]+$", "", pg.get("title", ""))
    creator = strip_html(md.get("Artist")) or strip_html(md.get("Credit"))
    derivs = (pg.get("videoinfo") or [{}])[0].get("derivatives") or []
    mp3 = next((d["src"] for d in derivs if d.get("transcodekey") == "mp3"), None)
    preview = mp3 or next((d["src"] for d in derivs if "ogg" in d.get("type", "")), None) or ii.get("url")
    original = (ii.get("url") or "").split("?")[0]
    ext = original.rsplit(".", 1)[-1].lower() if "." in original else None
    notes = []
    if lic.get("share_alike"):
        notes.append("ShareAlike: müzikle senkronlanan film 'uyarlama' sayılır -> film de BY-SA olmalı.")
    return make_item("wikimedia", pg.get("pageid"), title, creator, ii.get("duration"), lic,
                     ii.get("descriptionurl"), preview, original, filetype=ext, extra_notes=notes)


def search_wikimedia(query, type_, flt, limit, dur_filter, dry):
    want = min(50, limit * (3 if (dur_filter or flt != "all") else 1) + 5)
    url = COMMONS + "?" + urllib.parse.urlencode(commons_params(
        generator="search", gsrsearch=f"filetype:audio {query}", gsrnamespace="6", gsrlimit=str(want)))
    if dry:
        print(f"GET {url}")
        return []
    d = http_json(url)
    pages = sorted((d.get("query") or {}).get("pages", []), key=lambda p: p.get("index", 0))
    return [it for it in (commons_item(p) for p in pages) if it]


def get_wikimedia(id_):
    key = "pageids" if id_.isdigit() else "titles"
    val = id_ if id_.isdigit() else (id_ if id_.startswith("File:") else f"File:{id_}")
    url = COMMONS + "?" + urllib.parse.urlencode(commons_params(**{key: val}))

    def fetch():
        pages = (http_json(url).get("query") or {}).get("pages", [])
        it = commons_item(pages[0]) if pages and not pages[0].get("missing") else None
        if not it:
            die(f"Commons'ta ses dosyası bulunamadı: {id_}")
        return it
    return url, fetch


# ---- Freesound

FS_FIELDS = "id,name,username,license,duration,previews,url,type,tags,gen_ai_preference"


def freesound_key(dry: bool) -> str | None:
    k = os.environ.get("FREESOUND_API_KEY", "").strip()
    if not k and not dry:
        return None
    return k or "<FREESOUND_API_KEY>"


def freesound_filter(type_, flt, min_dur, max_dur):
    parts = []
    if flt == "cc0":
        parts.append('license:"Creative Commons 0"')
    elif flt in ("by", "commercial"):
        parts.append('license:("Creative Commons 0" OR "Attribution")')
    if min_dur is not None or max_dur is not None:
        lo = f"{min_dur:g}" if min_dur is not None else "*"
        hi = f"{max_dur:g}" if max_dur is not None else "*"
        parts.append(f"duration:[{lo} TO {hi}]")
    if type_ == "music":
        parts.append("tag:music")
    return " ".join(parts)


def freesound_item(r: dict) -> dict:
    code, ver = parse_license(r.get("license"))
    lic = license_info(code, ver, raw=r.get("license"))
    pv = r.get("previews") or {}
    preview = pv.get("preview-hq-mp3") or pv.get("preview-hq-ogg") or pv.get("preview-lq-mp3")
    notes = ["Orijinal dosya OAuth2 gerektirir; bu araç HQ önizlemeyi indirir."]
    if r.get("gen_ai_preference") and r["gen_ai_preference"] != "no-additional-preferences":
        notes.append(f"Yükleyicinin AI tercihi: {r['gen_ai_preference']}")
    if ver is None and code in CC_NAMES:
        notes.append("Lisans sürümü API'de yok; sayfadan kontrol edin (3.0 ya da 4.0).")
    user = r.get("username") or ""
    return make_item("freesound", r.get("id"), r.get("name"), user, r.get("duration"), lic,
                     r.get("url"), preview, preview,
                     creator_url=f"https://freesound.org/people/{user}/" if user else None,
                     filetype="mp3" if preview and preview.endswith(".mp3") else "ogg", extra_notes=notes)


def search_freesound(query, type_, flt, limit, min_dur, max_dur, dry):
    key = freesound_key(dry)
    if not key:
        warn("freesound atlandı: FREESOUND_API_KEY tanımlı değil (https://freesound.org/apiv2/apply)")
        return []
    p = {"query": query, "fields": FS_FIELDS, "page_size": str(min(150, max(1, limit))), "sort": "score"}
    f = freesound_filter(type_, flt, min_dur, max_dur)
    if f:
        p["filter"] = f
    url = FREESOUND + "search/?" + urllib.parse.urlencode(p)
    if dry:
        print(f"GET {url}\n    Authorization: Token <FREESOUND_API_KEY>")
        return []
    hdr = {"Authorization": f"Token {key}"}
    try:
        d = http_json(url, hdr)
    except RuntimeError as e:  # older deployments: /search/text/
        if "HTTP 404" not in str(e):
            raise
        d = http_json(url.replace("/search/?", "/search/text/?"), hdr)
    return [freesound_item(r) for r in d.get("results", [])]


def get_freesound(id_, dry):
    key = freesound_key(dry)
    if not key:
        die("FREESOUND_API_KEY tanımlı değil (https://freesound.org/apiv2/apply)")
    url = f"{FREESOUND}sounds/{urllib.parse.quote(id_)}/?" + urllib.parse.urlencode({"fields": FS_FIELDS})

    def fetch():
        if key.startswith("<"):
            print("[dry-run] FREESOUND_API_KEY yok: meta veri alınmadı (istek yukarıda, başlık: "
                  "'Authorization: Token <FREESOUND_API_KEY>'). İndirme HQ önizlemeden yapılır.")
            sys.exit(0)
        return freesound_item(http_json(url, {"Authorization": f"Token {key}"}))
    return url, fetch


# ---- ccMixter

def parse_ps(ps: str | None) -> float | None:
    if not ps:
        return None
    try:
        parts = [float(x) for x in ps.split(":")]
    except ValueError:
        return None
    sec = 0.0
    for x in parts:
        sec = sec * 60 + x
    return sec


def ccmixter_item(r: dict) -> dict:
    code, ver = parse_license(r.get("license_url"), r.get("license_name"))
    lic = license_info(code, ver, r.get("license_url"), raw=r.get("license_name"))
    files = r.get("files") or []
    f = next((x for x in files if (x.get("file_format_info") or {}).get("default-ext") == "mp3"),
             files[0] if files else {})
    info = f.get("file_format_info") or {}
    feat = (r.get("upload_extra") or {}).get("featuring")
    creator = (r.get("user_real_name") or r.get("user_name") or "") + (f" feat. {feat}" if feat else "")
    return make_item("ccmixter", r.get("upload_id"), r.get("upload_name"), creator, parse_ps(info.get("ps")),
                     lic, r.get("file_page_url"), f.get("download_url"), f.get("download_url"),
                     creator_url=r.get("artist_page_url"), filetype=info.get("default-ext"))


def search_ccmixter(query, type_, flt, limit, dur_filter, dry):
    lics = {"cc0": ["pd"], "by": ["by", "pd"], "commercial": ["by", "sa", "pd"], "all": [None]}[flt]
    items, seen = [], set()
    for lic in lics:
        p = {"f": "json", "search": query, "search_type": "all", "sort": "rank",
             "limit": str(min(50, limit * (2 if dur_filter else 1)))}
        if lic:
            p["lic"] = lic
        url = CCMIXTER + "?" + urllib.parse.urlencode(p)
        if dry:
            print(f"GET {url}")
            continue
        for r in http_json(url) or []:
            if r.get("upload_id") not in seen:
                seen.add(r.get("upload_id"))
                items.append(ccmixter_item(r))
    return items


def get_ccmixter(id_):
    url = CCMIXTER + "?" + urllib.parse.urlencode({"f": "json", "ids": id_})

    def fetch():
        d = http_json(url) or []
        if not d:
            die(f"ccMixter'de bulunamadı: {id_}")
        return ccmixter_item(d[0])
    return url, fetch


# --------------------------------------------------------------------------- search command

def fmt_dur(s):
    if s is None:
        return "?"
    s = float(s)
    return f"{int(s // 60)}:{s % 60:04.1f}" if s >= 60 else f"{s:.1f}s"


def yesno(v):
    return {True: "evet", False: "HAYIR", "limited": "sınırlı"}.get(v, str(v))


def cut(s, n):
    s = (s or "").replace("\n", " ")
    return s if len(s) <= n else s[: n - 1] + "…"


def cmd_search(a):
    sources = [s.strip() for s in a.source.split(",") if s.strip()] if a.source else None
    if not sources:
        sources = ["openverse", "wikimedia"]
        if os.environ.get("FREESOUND_API_KEY"):
            sources.append("freesound")
        if a.type == "music":
            sources.append("ccmixter")
    bad = [s for s in sources if s not in ALL_SOURCES]
    if bad:
        die(f"bilinmeyen kaynak: {bad} (geçerli: {', '.join(ALL_SOURCES)}; Pixabay için add-local)")
    dur_filter = a.min_dur is not None or a.max_dur is not None
    results, errors = [], []
    for s in sources:
        try:
            if s == "openverse":
                got = search_openverse(a.query, a.type, a.license, a.limit, a.min_dur, a.max_dur, a.dry_run)
            elif s == "wikimedia":
                got = search_wikimedia(a.query, a.type, a.license, a.limit, dur_filter, a.dry_run)
            elif s == "freesound":
                got = search_freesound(a.query, a.type, a.license, a.limit, a.min_dur, a.max_dur, a.dry_run)
            else:
                got = search_ccmixter(a.query, a.type, a.license, a.limit, dur_filter, a.dry_run)
        except RuntimeError as e:
            errors.append(f"{s}: {e}")
            continue
        kept = []
        for it in got:
            d = it["duration"]
            if a.min_dur is not None and (d is None or d < a.min_dur):
                continue
            if a.max_dur is not None and (d is None or d > a.max_dur):
                continue
            if not allowed_by_filter(it["license"], a.license):
                continue
            kept.append(it)
        results += kept[: a.limit]
    for e in errors:
        warn(e)
    if a.dry_run:
        return
    if a.json:
        print(json.dumps(results, ensure_ascii=False, indent=1))
        return
    if not results:
        print("Sonuç yok. Daha genel/İngilizce bir sorgu, --license all ya da başka --source deneyin.")
        return
    print(f"{'#':>3}  {'KAYNAK:ID':<26} {'BAŞLIK':<34} {'YARATICI':<18} {'SÜRE':>7}  "
          f"{'LİSANS':<16} {'TİCARİ':<7} {'ATIF':<5}")
    for i, it in enumerate(results, 1):
        lic = it["license"]
        ref = it["ref"] if len(it["ref"]) <= 26 else it["ref"][:25] + "…"
        flag = " SA!" if lic.get("share_alike") else (" NC!" if lic.get("non_commercial") else "")
        print(f"{i:>3}  {ref:<26} {cut(it['title'], 34):<34} {cut(it['creator'], 18):<18} "
              f"{fmt_dur(it['duration']):>7}  {cut(lic['name'], 16):<16} {yesno(lic['commercial']):<7} "
              f"{'evet' if lic['attribution'] else 'hayır':<5}{flag}")
        print(f"     id:      {it['ref']}")
        print(f"     sayfa:   {it['page_url']}")
        print(f"     önizle:  {it['preview_url']}")
    print("\nİndirmek için: python sounds.py get <KAYNAK:ID> --out ses/dosya.mp3   (önce --dry-run ile bakın)")
    if any(r["license"].get("share_alike") for r in results):
        print("SA! = ShareAlike: filmle senkronlanınca film de aynı lisansla paylaşılmalı. "
              "Kaçınmak için --license by.")


# --------------------------------------------------------------------------- credits

def slug(s: str) -> str:
    s = re.sub(r"[^\w\-]+", "-", s.lower(), flags=re.UNICODE).strip("-")
    return s[:60] or "ses"


def attribution_text(it: dict, code: str | None = None) -> str:
    lic = it["license"]
    c = CUSTOM.get(lic["code"], {})
    title, creator, page = it["title"], it.get("creator") or "bilinmeyen", it.get("page_url") or ""
    if it["source"] == "incompetech":
        return (f'"{title}" Kevin MacLeod (incompetech.com) / Licensed under Creative Commons: '
                f'By Attribution 4.0 / https://creativecommons.org/licenses/by/4.0/')
    if c.get("template"):
        t = c["template"]
        if "{code_or_default}" in t:
            return code or f'"{title}" by {creator} — {lic["name"]} ({page}) [indirme penceresindeki metni yapıştırın]'
        return t.format(title=title, creator=creator, page=page)
    who = f"{creator} ({it['creator_url']})" if it.get("creator_url") else creator
    src = {"openverse": "", "wikimedia": " via Wikimedia Commons", "freesound": " via Freesound",
           "ccmixter": " via ccMixter"}.get(it["source"], f" via {it['source']}")
    mods = it.get("modifications") or []
    mod_txt = f" — Changes: {'; '.join(mods)}" if mods and lic["attribution"] else ""
    lic_txt = f"{lic['name']} ({lic['url']})" if lic.get("url") else lic["name"]
    return f'"{title}" by {who}{src} — {page} — {lic_txt}{mod_txt}'


def credits_paths(out: Path) -> tuple[Path, Path]:
    d = out.parent if out.suffix else out
    return d / "credits.json", d / "CREDITS.md"


def load_credits(path: Path) -> dict:
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            die(f"{path} okunamadı (bozuk JSON) — elle düzeltin")
    return {"generated_by": "paint-ai scripts/sounds.py", "items": []}


def render_credits_md(data: dict) -> str:
    items = data.get("items", [])
    lines = ["# Ses atıfları (CREDITS)", "",
             "Bu dosya `scripts/sounds.py` tarafından credits.json'dan üretilir; elle düzenlemeyin.", "",
             "## YouTube / video açıklaması için", "", "```"]
    lines += [f"{i['attribution_text']}" for i in items] or ["(boş)"]
    lines += ["```", "", "## Ayrıntı", "",
              "| Dosya | Başlık | Yaratıcı | Kaynak | Lisans | Ticari | Atıf | Değişiklik |",
              "|---|---|---|---|---|---|---|---|"]
    for i in items:
        lic = i["license"]
        lic_cell = f"[{lic['name']}]({lic['url']})" if lic.get("url") else lic["name"]
        cells = [f"`{i['file']}`", i["title"], i.get("creator") or "—", f"[{i['source']}]({i.get('page_url')})",
                 lic_cell, yesno(lic["commercial"]), "evet" if lic["attribution"] else "hayır",
                 "; ".join(i.get("modifications") or []) or "—"]
        lines.append("| " + " | ".join(str(c).replace("|", "/") for c in cells) + " |")
    notes = [(i["file"], n) for i in items for n in (i.get("notes") or [])]
    if notes:
        lines += ["", "## Notlar", ""] + [f"- `{f}`: {n}" for f, n in notes]
    return "\n".join(lines) + "\n"


def write_credits(out: Path, entry: dict, dry: bool) -> None:
    jpath, mpath = credits_paths(out)
    data = load_credits(jpath)
    data["items"] = [i for i in data["items"] if i.get("file") != entry["file"]] + [entry]
    md = render_credits_md(data)
    if dry:
        print(f"\n[dry-run] {jpath} içine eklenecek kayıt:")
        print(json.dumps(entry, ensure_ascii=False, indent=1))
        print(f"\n[dry-run] {mpath} atıf satırı:\n  {entry['attribution_text']}")
        return
    jpath.parent.mkdir(parents=True, exist_ok=True)
    jpath.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    mpath.write_text(md, encoding="utf-8")
    print(f"atıf yazıldı: {jpath} + {mpath.name}")


def build_entry(it: dict, out: Path, mods: list[str], code: str | None = None) -> dict:
    jpath, _ = credits_paths(out)
    try:
        rel = out.resolve().relative_to(jpath.parent.resolve()).as_posix()
    except ValueError:
        rel = out.name
    e = dict(file=rel, ref=it["ref"], source=it["source"], title=it["title"], creator=it.get("creator"),
             creator_url=it.get("creator_url"), page_url=it.get("page_url"),
             download_url=it.get("download_url"), license=it["license"], modifications=mods,
             notes=list(dict.fromkeys(it.get("notes", []) + ([it["license"]["note"]]
                                                              if it["license"].get("note") else []))),
             retrieved=_dt.date.today().isoformat())
    if code:
        e["license_code"] = code
    if it.get("attribution_hint"):
        e["source_attribution"] = it["attribution_hint"]
    e["attribution_text"] = attribution_text({**it, "modifications": mods}, code)
    return e


def check_license(lic: dict, allow_nc: bool) -> None:
    if lic["code"] == "unknown":
        die(f"lisans tanınmadı ({lic.get('raw')}). Sayfayı elle kontrol edin; uygunsa dosyayı kendiniz "
            f"indirip `add-local --license <kod>` ile kaydedin.")
    bad = []
    if lic.get("non_commercial"):
        bad.append("NC (ticari kullanım yasak — monetize YouTube dahil)")
    if lic.get("no_derivatives"):
        bad.append("ND (değişiklik yasak — filmle senkronlamak uyarlama sayılır)")
    if (lic.get("sampling") or lic["commercial"] is False) and not lic.get("non_commercial"):
        bad.append(f"{lic['name']} (ticari kullanıma kapalı/kısıtlı)")
    if bad and not allow_nc:
        die("lisans reddedildi: " + "; ".join(bad) + ". Ticari olmayan bir proje için --allow-nc.")
    for b in bad:
        warn(f"--allow-nc ile devam: {b}")
    if lic.get("share_alike"):
        warn("ShareAlike: bu sesi kullanan film aynı (BY-SA) lisansla paylaşılmalı.")
    if lic.get("note"):
        warn(lic["note"])


# --------------------------------------------------------------------------- get / add-local

def ffmpeg_cmd(src: Path, dst: Path) -> list[str]:
    codec = {".mp3": ["-c:a", "libmp3lame", "-q:a", "2"], ".wav": ["-c:a", "pcm_s16le"],
             ".ogg": ["-c:a", "libvorbis", "-q:a", "6"], ".m4a": ["-c:a", "aac", "-b:a", "192k"],
             ".flac": ["-c:a", "flac"]}.get(dst.suffix.lower())
    if not codec:
        die(f"desteklenmeyen çıktı uzantısı: {dst.suffix} (mp3, wav, ogg, m4a, flac)")
    return ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-vn", *codec, str(dst)]


def src_ext(url: str, filetype: str | None) -> str:
    path = urllib.parse.urlparse(url).path
    ext = Path(path).suffix.lower()
    return ext if ext else (f".{filetype}" if filetype else ".bin")


def download(url: str, dst: Path) -> None:
    req = urllib.request.Request(url, headers={"User-Agent": user_agent()})
    with urllib.request.urlopen(req, timeout=120) as r, open(dst, "wb") as f:
        shutil.copyfileobj(r, f, 1 << 16)


def resolve_out(out: str | None, it: dict) -> Path:
    if not out:
        return Path("ses") / f"{slug(it['title'])}.mp3"
    p = Path(out)
    if out.endswith(("/", "\\")) or p.is_dir():
        return p / f"{slug(it['title'])}.mp3"
    return p


def cmd_get(a):
    if ":" not in a.ref:
        die("biçim: <kaynak>:<id>, ör. openverse:6b072076-... veya wikimedia:81069393")
    source, id_ = a.ref.split(":", 1)
    if source == "openverse":
        url, fetch = get_openverse(id_)
    elif source == "wikimedia":
        url, fetch = get_wikimedia(id_)
    elif source == "freesound":
        url, fetch = get_freesound(id_, a.dry_run)
    elif source == "ccmixter":
        url, fetch = get_ccmixter(id_)
    else:
        die(f"get desteklemiyor: {source}. API'siz siteler (pixabay vb.) için add-local kullanın.")
    print(f"meta veri: GET {redact(url)}")
    it = fetch()
    check_license(it["license"], a.allow_nc)
    if not it.get("download_url"):
        die("indirme adresi yok")
    out = resolve_out(a.out, it)
    ext = src_ext(it["download_url"], it.get("filetype"))
    mods = list(a.mod or [])
    convert = ext != out.suffix.lower()
    if convert:  # credit text is public -> English
        mods.insert(0, f"converted {ext.lstrip('.')} to {out.suffix.lstrip('.')}")
    if it["source"] == "freesound" or "freesound.org/previews" in it["download_url"]:
        it["notes"].insert(0, "Dosya Freesound HQ önizlemesi (mp3 ~128 kbps), orijinal değil.")
    entry = build_entry(it, out, mods)
    print(f"\n{it['ref']}  \"{it['title']}\" — {it.get('creator')}  [{it['license']['name']}]")
    print(f"indir:  GET {it['download_url']}")
    tmp_hint = out.with_suffix(out.suffix + ".part" + ext)
    if convert:
        print("dönüştür: " + " ".join(ffmpeg_cmd(tmp_hint, out)))
    print(f"çıktı:  {out}")
    if a.dry_run:
        write_credits(out, entry, dry=True)
        print("\n[dry-run] indirme yapılmadı.")
        print_film_snippet(out, it)
        return
    out.parent.mkdir(parents=True, exist_ok=True)
    if convert and not shutil.which("ffmpeg"):
        die("ffmpeg bulunamadı (dönüştürme için gerekli)")
    with tempfile.TemporaryDirectory(dir=out.parent) as td:
        tmp = Path(td) / f"src{ext}"
        download(it["download_url"], tmp)
        if convert:
            r = subprocess.run(ffmpeg_cmd(tmp, out), capture_output=True, text=True)
            if r.returncode != 0:
                die(f"ffmpeg hatası: {r.stderr.strip()[:400]}")
        else:
            shutil.move(str(tmp), out)
    print(f"indirildi: {out} ({out.stat().st_size // 1024} KB)")
    write_credits(out, entry, dry=False)
    print_film_snippet(out, it)


def print_film_snippet(out: Path, it: dict) -> None:
    rel = out.as_posix()
    print("\nfilm.py spec'ine (yol spec dosyasına göre):")
    print(f'  efekt: "audio": [{{"file": "{rel}", "t": 0.0, "volume": 1.0, "fadeOut": 0.3}}]')
    print(f'  müzik: "music": {{"file": "{rel}", "volume": 0.3, "fadeIn": 1.0, "fadeOut": 2.0, "loop": true}}')


def cmd_add_local(a):
    f = Path(a.file)
    if not f.exists() and not a.dry_run:
        die(f"dosya yok: {f}")
    code_ = (a.license or SOURCE_DEFAULT_LICENSE.get(a.source.lower()) or "").lower()
    if not code_:
        die(f"--license gerekli ({a.source} için varsayılan yok). Bkz. `python sounds.py licenses`")
    code, ver = parse_license(code_, version=a.license_version)
    if a.source.lower() == "incompetech":
        ver = ver or "4.0"
    if code in CC_NAMES and not ver:
        ver = a.license_version or "4.0"
        warn(f"lisans sürümü verilmedi; {ver} varsayıldı (--license-version ile düzeltin)")
    lic = license_info(code, ver, a.license_url, raw=code_)
    check_license(lic, a.allow_nc)
    creator = a.creator or {"incompetech": "Kevin MacLeod", "kenney": "Kenney (www.kenney.nl)"}.get(
        a.source.lower(), "")
    if lic["attribution"] and not creator:
        die("bu lisans atıf istiyor: --creator gerekli")
    it = make_item(a.source.lower(), a.id or slug(a.title), a.title, creator, None, lic, a.url, None, a.url)
    out = Path(a.out) if a.out else f
    mods = list(a.mod or [])
    if a.out and f.suffix.lower() != out.suffix.lower():
        mods.insert(0, f"converted {f.suffix.lstrip('.')} to {out.suffix.lstrip('.')}")
    entry = build_entry(it, out, mods, a.code)
    if a.out and Path(a.out).resolve() != f.resolve():
        cmd = ffmpeg_cmd(f, out)
        print("dönüştür: " + " ".join(cmd))
        if not a.dry_run:
            out.parent.mkdir(parents=True, exist_ok=True)
            r = subprocess.run(cmd, capture_output=True, text=True)
            if r.returncode != 0:
                die(f"ffmpeg hatası: {r.stderr.strip()[:400]}")
    write_credits(out, entry, dry=a.dry_run)
    print_film_snippet(out, it)


def cmd_credits(a):
    p = Path(a.dir)
    jpath = p if p.suffix == ".json" else p / "credits.json"
    if not jpath.exists():
        die(f"{jpath} yok")
    data = load_credits(jpath)
    for i in data.get("items", []):
        print(i["attribution_text"])
    if a.rewrite_md:
        (jpath.parent / "CREDITS.md").write_text(render_credits_md(data), encoding="utf-8")


def cmd_licenses(_a):
    print(f"{'KOD':<15} {'AD':<40} {'TİCARİ':<8} {'ATIF':<6} NOT")
    rows = [(k, license_info(k, "4.0" if k in CC_NAMES and "sampling" not in k else
                             ("1.0" if "sampling" in k else None))) for k in list(CC_NAMES) + list(CUSTOM)]
    for k, lic in rows:
        flags = " ".join(x for x, f in (("SA", lic["share_alike"]), ("ND", lic["no_derivatives"]),
                                        ("NC", lic["non_commercial"])) if f)
        print(f"{k:<15} {cut(lic['name'], 40):<40} {yesno(lic['commercial']):<8} "
              f"{'evet' if lic['attribution'] else 'hayır':<6} {flags} {lic.get('note', '')}")
    print("\nadd-local --source varsayılanları: " +
          ", ".join(f"{s}->{c}" for s, c in SOURCE_DEFAULT_LICENSE.items()))


# --------------------------------------------------------------------------- main

def main(argv=None):
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass
    p = argparse.ArgumentParser(description="Açık lisanslı ses arama/indirme + atıf (paint-ai)",
                                formatter_class=argparse.RawDescriptionHelpFormatter, epilog=__doc__)
    sp = p.add_subparsers(dest="cmd", required=True)

    s = sp.add_parser("search", help="ses/müzik ara")
    s.add_argument("query")
    s.add_argument("--type", choices=["sfx", "music"])
    s.add_argument("--source", help=f"virgülle: {','.join(ALL_SOURCES)} (varsayılan: openverse,wikimedia"
                                    f" + anahtar varsa freesound + müzikte ccmixter)")
    s.add_argument("--license", default="commercial", choices=["commercial", "by", "cc0", "all"],
                   help="commercial: ticari+değişiklik serbest (varsayılan); by: SA'sız; cc0: kamu malı; all: hepsi")
    s.add_argument("--min-dur", type=float)
    s.add_argument("--max-dur", type=float)
    s.add_argument("--limit", type=int, default=20, help="kaynak başına en çok sonuç (varsayılan 20)")
    s.add_argument("--json", action="store_true")
    s.add_argument("--dry-run", "--print-url", dest="dry_run", action="store_true",
                   help="istek URL'lerini yazdır, ağa çıkma")
    s.set_defaults(fn=cmd_search)

    g = sp.add_parser("get", help="indir (+ffmpeg dönüştür) ve CREDITS'e yaz")
    g.add_argument("ref", help="kaynak:id (search çıktısındaki)")
    g.add_argument("--out", help="ör. ses/yagmur.mp3 (uzantı biçimi belirler; varsayılan ses/<başlık>.mp3)")
    g.add_argument("--mod", action="append", help="yaptığınız değişiklik (tekrarlanabilir), ör. 'kırpıldı'")
    g.add_argument("--allow-nc", action="store_true", help="NC/ND/Sampling+ lisanslara izin ver (ticari olmayan iş)")
    g.add_argument("--dry-run", action="store_true", help="meta veriyi al, indirme; kaydı ekrana yaz")
    g.set_defaults(fn=cmd_get)

    l = sp.add_parser("add-local", help="elle indirilen dosya için CREDITS kaydı (Pixabay, Mixkit, ...)")
    l.add_argument("file")
    l.add_argument("--source", required=True, help="pixabay, mixkit, kenney, sonniss, incompetech, zapsplat, "
                                                   "youtube, bensound, uppbeat, freetouse, archive, ...")
    l.add_argument("--url", required=True, help="parçanın sayfa adresi")
    l.add_argument("--title", required=True)
    l.add_argument("--creator")
    l.add_argument("--license", help="lisans kodu (bkz. licenses) ya da CC URL'si")
    l.add_argument("--license-version")
    l.add_argument("--license-url")
    l.add_argument("--id", help="kaynaktaki kimlik (isteğe bağlı)")
    l.add_argument("--code", help="Bensound/Uppbeat gibi sitelerin verdiği atıf/lisans metni ya da kodu")
    l.add_argument("--mod", action="append")
    l.add_argument("--out", help="dönüştürülmüş kopya (ör. ses/x.mp3)")
    l.add_argument("--allow-nc", action="store_true")
    l.add_argument("--dry-run", action="store_true")
    l.set_defaults(fn=cmd_add_local)

    c = sp.add_parser("credits", help="credits.json'dan atıf satırlarını yazdır")
    c.add_argument("dir", nargs="?", default="ses")
    c.add_argument("--rewrite-md", action="store_true", help="CREDITS.md'yi yeniden üret")
    c.set_defaults(fn=cmd_credits)

    sp.add_parser("licenses", help="bilinen lisans kodları").set_defaults(fn=cmd_licenses)

    a = p.parse_args(argv)
    if getattr(a, "limit", 1) < 1:
        die("--limit >= 1 olmalı")
    try:
        a.fn(a)
    except RuntimeError as e:
        die(str(e))


if __name__ == "__main__":
    main()
