# paint-ai 🎨🎬

**Claude Code için resim çizme ve film yapma skill'i.** Claude, illüstrasyonu SVG koduyla elle çizer, PNG'ye render eder ve sonuca kendi gözüyle bakıp eleştirir, sonra düzeltir. Çizimi katmanlarından canlandırıp ElevenLabs sesleriyle istediğin sürede film (MP4) yapar; süre sınırı yok. Meshy ile 3D karakter üretip 3D film de çekebilir.

![Devşirme · 1558](examples/devsirme/devsirme.png)

> Örnek: *Devşirme · 1558*. Osmanlı minyatürü üslubunda; [SVG üreticisi](examples/devsirme/devsirme.py), [38 sn'lik film](examples/devsirme/devsirme.mp4), [tek komutluk build](examples/devsirme/build.py).

## Neler yapar?

| Yetenek | Nasıl |
|---|---|
| **Çizim** | Araştır → kompozisyon → değer/renk planı → katman katman SVG → render → eleştir → düzelt (2–4 tur) |
| **35 üslup** | Osmanlı/Pers minyatürü, İznik çinisi, ebru, ukiyo-e, sumi-e, suluboya, yağlıboya, empresyonizm, puantilizm, kübizm, art nouveau, art deco, Bauhaus, pop art, ligne claire, manga, flat vector, izometrik, piksel, low-poly, gravür, karakalem, pastel, vitray, mozaik, kolaj, çocuk kitabı, konsept sanat, Karagöz, retro afiş, synthwave… |
| **2D film (süre sınırsız)** | Katmanlı SVG + JSON zaman çizelgesi → kamera (pan/zoom/paralaks), kukla animasyonu, göz kırpma, viseme dudak senkronu, morph, parçacık, line boil, motion blur, whip pan, sinemaskop letterbox, altyazı, başlık kartları, geçişler → MP4; etkileşimli/kaydırmalı HTML |
| **Ses (ElevenLabs)** | Çok karakterli diyalog/anlatım (karakter zamanlarıyla), ses efekti, müzik; konuşma altında müzik kısma (ducking), −14 LUFS; kota kontrolü, dry-run |
| **3D (Meshy)** | Metinden 3D karakter → doku → rig → animasyon kütüphanesi → GLB → three.js ile kare kare film; model normalizasyonu (`fit`), lens (mm), plan ölçeğiyle otomatik kadraj, toon/outline, bloom, vinyet |
| **Yönetmenlik** | Tek tur soru, `TREATMENT.md`, çekim listesi, okuma süresi kontrolü, kontakt sayfası, teslim paketi |

## Kurulum

### 1. Skill'i yükle

Windows (PowerShell):

```powershell
git clone https://github.com/mertpehlivan/paint-ai.git "$env:USERPROFILE\.claude\skills\paint-ai"
```

macOS / Linux:

```bash
git clone https://github.com/mertpehlivan/paint-ai.git ~/.claude/skills/paint-ai
```

Claude Code skill'i otomatik bulur. Güncellemek için klasörde `git pull`.

### 2. Gereksinimler

| Araç | Ne için | Kurulum |
|---|---|---|
| Python 3.10+ | tüm scriptler | python.org |
| Google Chrome veya Microsoft Edge | SVG → PNG/kare render | zaten varsa yeter |
| ffmpeg | MP4, ses miksi | `winget install Gyan.FFmpeg` · `brew install ffmpeg` |
| Playwright (Python) | film kareleri | `pip install playwright` (sistem Chrome'u kullanır; gerekirse `python -m playwright install chromium`) |
| Pillow | kontakt sayfası/gif | `pip install pillow` |

### 3. (Opsiyonel) API anahtarları

Anahtarları **ortam değişkeninde** tut, asla repo'ya yazma:

```powershell
[Environment]::SetEnvironmentVariable("ELEVENLABS_API_KEY", "<anahtar>", "User")
[Environment]::SetEnvironmentVariable("MESHY_API_KEY", "<anahtar>", "User")
```

`FREESOUND_API_KEY` (isteğe bağlı) Freesound aramasını açar; Openverse ve Wikimedia anahtar istemez.

Anahtar yoksa da her şey çalışır: ses komutlarında `--dry-run` yer tutucu ses ve tahmini zamanlama üretir, 3D'de ücretsiz CC0 modeller kullanılır.

Kurulumu kontrol et:

```powershell
python scripts/doctor.py
```

## Kullanım

Claude Code'da düz Türkçe (ya da İngilizce) iste; skill kendiliğinden devreye girer:

```
Osmanlı minyatürü üslubunda, Kanuni'nin Belgrad seferinden bir sahne çiz.
Bu sahneyi 30 saniyelik bir filme çevir; anlatıcı ve yeniçeri konuşsun.
Ukiyo-e tarzında Boğaz'da dalgalar ve bir kayık çiz.
Suluboya üslubunda, sabah İstanbul sokağı; dikey poster.
Meshy ile kırmızı-mavi zırhlı bir kahraman yap, dans ettir, 3 dakikalık 3D film çek.
```

Doğrudan `/paint-ai` yazarak da çağırabilirsin.

### Scriptleri elle çalıştırmak

```powershell
# Yeni proje iskeleti (TREATMENT, SHOTLIST, scene.py, dialog.json, spec şablonu, build.py)
python scripts/new_project.py filmim --type film --title "Kayıp Kalem" --duration "90 sn"

# SVG yapısal tarama: kopuk parça, teğet, yinelenen id, NaN, kadraj, filtre bölgesi
python scripts/svglint.py sahne.svg

# SVG -> PNG (+ --check: gri ton / 3 değer / küçük resim öz-eleştiri sayfası)
python scripts/render.py sahne.svg sahne.png --scale 2 --check

# Teslimden önce tek komutla kalite kontrol (✔ geçti · ! bak · ✖ düzelt)
python scripts/qa.py sahne.svg --focus 380,560,300,500
python scripts/qa.py spec.json --mp4 film.mp4

# Web'e hazır SVG: id izolasyonu, erişilebilirlik (title/desc/role), ondalık bütçesi, font denetimi
python scripts/svgexport.py sahne.svg sahne.web.svg --title "Gece kayığı" --reduced-motion

# Ses (ElevenLabs)
python scripts/voice.py quota
python scripts/voice.py voices --language tr
python scripts/voice.py tts dialog.json --out ses          # --dry-run: anahtarsız deneme; ses/film.srt de yazılır
python scripts/voice.py sfx "kılıç şakırtısı" --duration 2 --out ses/kilic.mp3
python scripts/voice.py music "hüzünlü ney taksimi" --length 30 --instrumental --out ses/muzik.mp3

# Açık lisanslı ses efekti / müzik (indirme CREDITS'e kaydedilir)
python scripts/sounds.py search "rain on roof" --type sfx --license commercial
python scripts/sounds.py get openverse:<id> --out ses/yagmur.mp3
python scripts/sounds.py add-local ses/whoosh.mp3 --source pixabay --url <sayfa> --title "Whoosh"

# 3D (Meshy) — kredi harcayan komutlar önce maliyeti yazar, --yes ile onaylanır
python scripts/meshy.py balance
python scripts/meshy.py library --search "hip hop"
python scripts/meshy.py make "stylized sci-fi hero, red and blue armor" --out meshy-models/dancer --names "Hip Hop Dance" "Boom Dance" "Bubble Dance"
python scripts/film3d.py --list-clips meshy-models/dancer/animation_glb.glb
python scripts/film3d.py spec3d.json film3d.mp4 --preview
python scripts/film3d.py examples/film3d-demo/spec3d-kadraj.json kadraj --strip 1 11 --strip-step 2   # plan ölçekleri

# Film
python scripts/film.py spec.json film.mp4 --preview        # kontakt sayfası + gif
python scripts/film.py spec.json film.mp4 --strip 8 10     # 0.2 sn'lik şerit (kritik hareket)
python scripts/film.py spec.json film.mp4                  # tam render
python scripts/film.py spec.json film.html --html          # etkileşimli HTML oynatıcı
python scripts/film.py spec.json film.html --html --scroll # kaydırmayla oynayan sayfa

# Örneği baştan üret
cd examples/devsirme
python build.py            # anahtar varsa sesli, yoksa sessiz
```

## İş akışı (özet)

```
brief + araştırma ─► kompozisyon/değer planı ─► Python üretici → SVG ─► render.py → PNG
        ▲                                                                   │
        └──────────── eleştir: anatomi · okunabilirlik · katman · değer ◄───┘
                                         │ (film istenirse)
new_project.py ─► TREATMENT.md ─► SHOTLIST.md ─► dialog.json ─► voice.py (ses + zamanlar)
   ─► spec.template.json (@l02 gibi sese bağlı zamanlar) ─► build.py --preview ─► tek düzeltme ─► film.mp4 + .srt
```

Skill'in kendisini geliştirmek için: [assets/prompts/skill-gelistirme.md](assets/prompts/skill-gelistirme.md) (skill mimarı + film yönetmeni yöntemiyle teşhis → yeniden inşa → doğrulama). Test senaryoları `evals/` klasöründe.

## Dokümanlar

| Dosya | İçerik |
|---|---|
| [SKILL.md](SKILL.md) | Claude'un izlediği talimatlar (iş akışı, kurallar) |
| [docs/cizim-turleri.md](docs/cizim-turleri.md) | Temel ilkeler (kompozisyon, değer, renk, perspektif, figür, ışık) + 35 üslup kartı + SVG zanaatı |
| [docs/yonetmenlik.md](docs/yonetmenlik.md) | Sinema dili: çekim boyutları, kamera hareketi, ışık-renk senaryosu, tempo, kurgu, ses tasarımı |
| [docs/svg-teknikleri.md](docs/svg-teknikleri.md) | SVG çizim ve animasyon teknikleri: morph, yörünge, maske, line boil, parçacık, rack focus, kinetik yazı; LLM SVG hataları; motor seçimi |
| [docs/uretim-ve-qa.md](docs/uretim-ve-qa.md) | Mikro dramaturji ve BPM, web'e teslim (id izolasyonu, erişilebilirlik, font güvenliği, kontrast), etkileşimli oynatıcı, QA döngüsü |
| [docs/film-yapimi.md](docs/film-yapimi.md) | Animasyon ilkeleri → kod, spec formatının tamamı, kamera tarifleri, geçişler, ses |
| [docs/elevenlabs.md](docs/elevenlabs.md) | Ses: kurulum, modeller, diyalog dosyası, dudak senkronu, maliyet |
| [docs/ses-kutuphaneleri.md](docs/ses-kutuphaneleri.md) | Açık ses efekti ve müzik platformları (Pixabay, Freesound, Openverse...), lisanslar, atıf |
| [docs/3d-ve-ses-hatti.md](docs/3d-ve-ses-hatti.md) | 3D motor seçimi, model normalizasyonu, lens ve otomatik kadraj, ışık/post, hibrit 2D+3D, önce ses, viseme dudak senkronu, ElevenLabs ayarları, miksaj ve ducking, ffmpeg şablonları |
| [docs/meshy-3d.md](docs/meshy-3d.md) | 3D: Meshy ile karakter/rig/animasyon, three.js film hattı |
| [docs/lemo-opuscar-notlari.md](docs/lemo-opuscar-notlari.md) | Lemo-Opuscar'dan alınan yönetmenlik dersleri |

## Klasör yapısı

```
paint-ai/
├── SKILL.md
├── scripts/  doctor.py · new_project.py · svglint.py · svgkit.py · render.py · qa.py · svgexport.py · film.py · film3d.py · voice.py · sounds.py · meshy.py
├── docs/     cizim-turleri.md · yonetmenlik.md · svg-teknikleri.md · uretim-ve-qa.md · 3d-ve-ses-hatti.md · film-yapimi.md · elevenlabs.md · ses-kutuphaneleri.md · meshy-3d.md · lemo-opuscar-notlari.md
├── assets/   templates/ (proje iskeleti) · prompts/skill-gelistirme.md
├── evals/    test senaryoları
└── examples/
    ├── devsirme/   devsirme.py · devsirme.svg/png · dialog.json · build.py · spec.json · devsirme.mp4
    ├── film-demo/  scene.svg · spec.json · demo.mp4
    ├── film3d-demo/ spec3d.json · demo3d.mp4 · spec3d-kadraj.json (otomatik kadraj) · spec3d-arkit.json (ARKit yüz dudak senkronu)
    ├── efektler/   gece.svg · ates.svg · spec.json · efekt.mp4 · efekt.html · efekt-scroll.html (efekt vitrini)
    ├── viseme/     yuz.svg · spec.json · viseme.mp4 (viseme ağız + ducking + letterbox)
    └── hero-dance/ spec3d.json · hero.mp4 (ücretsiz CC0 model, 3D dans)
```

## Maliyet ve güvenlik

- ElevenLabs ve Meshy kredi harcar. Skill her krediyle çalışan adımdan önce **maliyeti söyler ve onay ister**; kota yetmezse durur, satın alma yapmaz.
- Anahtarlar yalnız ortam değişkeninde; `.gitignore` `.env`'i dışlar.
- Hazır ses dosyaları kullanıcı onayıyla indirilir; varsayılan lisans süzgeci yalnız ticari kullanıma izin verenleri (CC0, CC BY, CC BY-SA) geçirir ve her dosya `CREDITS.md`'ye yazılır.
- Gerçek kişilerin sesini/görüntüsünü taklit etmez; tarihî konuları belgesel ölçülülükle anlatır.

## Teşekkür ve lisans

- Kod ve dokümanlar: [MIT](LICENSE).
- Film yönetmenliği akışındaki bazı fikirler [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) (LemoLab) incelenerek **kendi sözlerimizle** yeniden yazıldı. Onların metin veya kodu kopyalanmadı. Lemo-Opuscar dokümanları CC BY-NC 4.0, kodu MIT lisanslıdır.
- Ses: [ElevenLabs API](https://elevenlabs.io/docs). 3D: [Meshy API](https://docs.meshy.ai).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
