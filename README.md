# paint-ai 🎨🎬

**Claude Code için resim çizme ve film yapma skill'i.** Claude, illüstrasyonu SVG koduyla elle çizer, PNG'ye render eder ve sonuca kendi gözüyle bakıp eleştirir, sonra düzeltir. Çizimi katmanlarından canlandırıp ElevenLabs sesleriyle istediğin sürede film (MP4) yapar; süre sınırı yok. Meshy ile 3D karakter üretip 3D film de çekebilir.

![Devşirme · 1558](examples/devsirme/devsirme.png)

> Örnek: *Devşirme · 1558*. Osmanlı minyatürü üslubunda; [SVG üreticisi](examples/devsirme/devsirme.py), [38 sn'lik film](examples/devsirme/devsirme.mp4), [tek komutluk build](examples/devsirme/build.py).

## Neler yapar?

| Yetenek | Nasıl |
|---|---|
| **Çizim** | Araştır → kompozisyon → değer/renk planı → katman katman SVG → render → eleştir → düzelt (2–4 tur) |
| **32 üslup** | Osmanlı/Pers minyatürü, İznik çinisi, ebru, ukiyo-e, sumi-e, suluboya, yağlıboya, empresyonizm, puantilizm, kübizm, art nouveau, art deco, Bauhaus, pop art, ligne claire, manga, flat vector, izometrik, piksel, low-poly, gravür, karakalem, pastel, vitray, mozaik, kolaj, çocuk kitabı, konsept sanat, Karagöz, retro afiş, synthwave… |
| **2D film (süre sınırsız)** | Katmanlı SVG + JSON zaman çizelgesi → kamera (pan/zoom/paralaks), kukla animasyonu, göz kırpma, dudak senkronu, altyazı, başlık kartları, geçişler → MP4 |
| **Ses (ElevenLabs)** | Çok karakterli diyalog/anlatım (kelime zamanlarıyla), ses efekti, müzik; kota kontrolü, dry-run |
| **3D (Meshy)** | Metinden 3D karakter → doku → rig → animasyon kütüphanesi → GLB → three.js ile kare kare film |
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

Anahtar yoksa da her şey çalışır: ses komutlarında `--dry-run` yer tutucu ses ve tahmini zamanlama üretir.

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
# SVG -> PNG
python scripts/render.py sahne.svg sahne.png --scale 2

# Ses (ElevenLabs)
python scripts/voice.py quota
python scripts/voice.py voices --language tr
python scripts/voice.py tts dialog.json --out ses          # --dry-run: anahtarsız deneme
python scripts/voice.py sfx "kılıç şakırtısı" --duration 2 --out ses/kilic.mp3
python scripts/voice.py music "hüzünlü ney taksimi" --length 30 --instrumental --out ses/muzik.mp3

# 3D (Meshy) — kredi harcayan komutlar önce maliyeti yazar, --yes ile onaylanır
python scripts/meshy.py balance
python scripts/meshy.py library --search "hip hop"
python scripts/meshy.py make "stylized sci-fi hero, red and blue armor" --out meshy-models/dancer --names "Hip Hop Dance" "Boom Dance" "Bubble Dance"
python scripts/film3d.py --list-clips meshy-models/dancer/animation_glb.glb
python scripts/film3d.py spec3d.json film3d.mp4 --preview

# Film
python scripts/film.py spec.json film.mp4 --preview        # kontakt sayfası + gif
python scripts/film.py spec.json film.mp4 --strip 8 10     # 0.2 sn'lik şerit (kritik hareket)
python scripts/film.py spec.json film.mp4                  # tam render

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
TREATMENT.md ─► dialog.json ─► voice.py (ElevenLabs) ─► spec.json ─► film.py --preview ─► film.mp4
```

## Dokümanlar

| Dosya | İçerik |
|---|---|
| [SKILL.md](SKILL.md) | Claude'un izlediği talimatlar (iş akışı, kurallar) |
| [docs/cizim-turleri.md](docs/cizim-turleri.md) | Temel ilkeler (kompozisyon, değer, renk, perspektif, figür, ışık) + 32 üslup kartı + SVG zanaatı |
| [docs/film-yapimi.md](docs/film-yapimi.md) | Animasyon ilkeleri → kod, spec formatının tamamı, kamera tarifleri, geçişler, ses |
| [docs/elevenlabs.md](docs/elevenlabs.md) | Ses: kurulum, modeller, diyalog dosyası, dudak senkronu, maliyet |
| [docs/meshy-3d.md](docs/meshy-3d.md) | 3D: Meshy ile karakter/rig/animasyon, three.js film hattı |
| [docs/lemo-opuscar-notlari.md](docs/lemo-opuscar-notlari.md) | Lemo-Opuscar'dan alınan yönetmenlik dersleri |

## Klasör yapısı

```
paint-ai/
├── SKILL.md
├── scripts/  render.py · film.py · film3d.py · voice.py · meshy.py
├── docs/     cizim-turleri.md · film-yapimi.md · elevenlabs.md · meshy-3d.md · lemo-opuscar-notlari.md
└── examples/
    ├── devsirme/   devsirme.py · devsirme.svg/png · dialog.json · build.py · spec.json · devsirme.mp4
    ├── film-demo/  scene.svg · spec.json · demo.mp4
    └── film3d-demo/ spec3d.json · demo3d.mp4
```

## Maliyet ve güvenlik

- ElevenLabs ve Meshy kredi harcar. Skill her krediyle çalışan adımdan önce **maliyeti söyler ve onay ister**; kota yetmezse durur, satın alma yapmaz.
- Anahtarlar yalnız ortam değişkeninde; `.gitignore` `.env`'i dışlar.
- Gerçek kişilerin sesini/görüntüsünü taklit etmez; tarihî konuları belgesel ölçülülükle anlatır.

## Teşekkür ve lisans

- Kod ve dokümanlar: [MIT](LICENSE).
- Film yönetmenliği akışındaki bazı fikirler [Lemo-Opuscar](https://github.com/lemomo-ai/lemo-opuscar) (LemoLab) incelenerek **kendi sözlerimizle** yeniden yazıldı. Onların metin veya kodu kopyalanmadı. Lemo-Opuscar dokümanları CC BY-NC 4.0, kodu MIT lisanslıdır.
- Ses: [ElevenLabs API](https://elevenlabs.io/docs). 3D: [Meshy API](https://docs.meshy.ai).

🤖 Generated with [Claude Code](https://claude.com/claude-code)
