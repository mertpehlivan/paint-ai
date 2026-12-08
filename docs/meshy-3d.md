# Meshy ile 3D film: metinden riglenmiş karaktere, karakterden MP4'e

Bu belge paint-ai'ye eklenecek "3D film" modülünün başvuru kaynağıdır. Meshy'de karakter üretilir, riglenir ve kütüphaneden hazır animasyonlar uygulanır. Çıkan GLB, headless Chromium'da three.js ile kare kare render edilir. Ardından mevcut `film.py` hattında olduğu gibi kareler ffmpeg'e borulanır ve ElevenLabs sesiyle birleştirilir.

> Bilgiler 7 Aralık 2026'da docs.meshy.ai (API v2) ve meshy.ai sayfalarından okundu. Meshy fiyatları ve parametreleri sık değişiyor. İşe başlamadan önce [Pricing](https://docs.meshy.ai/api/pricing) ve ilgili endpoint sayfasına tekrar bak.

---

<!-- toc -->
## İçindekiler

- [1. Meshy nedir](#1-meshy-nedir)
- [2. Kurulum](#2-kurulum)
  - [2.1 Kullanıcının verdiği kurulum sayfası ne yapıyor?](#21-kullanıcının-verdiği-kurulum-sayfası-ne-yapıyor)
  - [2.2 API anahtarı ve ortam değişkeni](#22-api-anahtarı-ve-ortam-değişkeni)
  - [2.3 Diğer kurulum yolları (bilgi için)](#23-diğer-kurulum-yolları-bilgi-için)
  - [2.4 Claude için zorunlu onay kuralları](#24-claude-için-zorunlu-onay-kuralları)
- [3. API / MCP referansı](#3-api--mcp-referansı)
  - [3.1 Uç listesi](#31-uç-listesi)
  - [3.2 Kredi maliyetleri](#32-kredi-maliyetleri)
  - [3.3 Text to 3D parametreleri (v2, tek çağrı)](#33-text-to-3d-parametreleri-v2-tek-çağrı)
  - [3.4 Image to 3D](#34-image-to-3d)
  - [3.5 Retexture](#35-retexture)
  - [3.6 Remesh](#36-remesh)
  - [3.7 Rigging](#37-rigging)
  - [3.8 Animasyon kütüphanesi ve Animation](#38-animasyon-kütüphanesi-ve-animation)
  - [3.9 Görev yaşam döngüsü, takip ve indirme](#39-görev-yaşam-döngüsü-takip-ve-indirme)
  - [3.10 Rate limit ve hatalar](#310-rate-limit-ve-hatalar)
  - [3.11 MCP araçları ve CLI komutları](#311-mcp-araçları-ve-cli-komutları)
- [4. Karakter iş akışı](#4-karakter-iş-akışı)
- [5. 3D film hattı](#5-3d-film-hattı)
  - [5.1 Mimari](#51-mimari)
  - [5.2 Headless Chromium'da WebGL](#52-headless-chromiumda-webgl)
  - [5.3 Deterministik animasyon](#53-deterministik-animasyon)
  - [5.4 Kamera ve ışık reçeteleri](#54-kamera-ve-ışık-reçeteleri)
  - [5.5 paint-ai 2D stilleriyle eşleştirme](#55-paint-ai-2d-stilleriyle-eşleştirme)
  - [5.6 Kare yakalama ve ffmpeg](#56-kare-yakalama-ve-ffmpeg)
  - [5.7 ElevenLabs sesi ve lip-sync sınırları](#57-elevenlabs-sesi-ve-lip-sync-sınırları)
  - [5.8 Alternatif: Blender CLI](#58-alternatif-blender-cli)
- [6. Sorun giderme](#6-sorun-giderme)
- [7. Kaynaklar](#7-kaynaklar)
- [8. film3d.py referansı](#8-film3dpy-referansı)
  - [8.1 Mimari notları (§5'ten farklar)](#81-mimari-notları-5ten-farklar)
  - [8.2 CLI seçenekleri](#82-cli-seçenekleri)
  - [8.3 Üst düzey alanlar](#83-üst-düzey-alanlar)
  - [8.4 `models[]`, `clips[]` ve model `tracks`](#84-models-clips-ve-model-tracks)
  - [8.5 `camera`](#85-camera)
  - [8.6 Ortam ön ayarları ve `lights`](#86-ortam-ön-ayarları-ve-lights)
  - [8.7 `style`](#87-style)
  - [8.8 `ground` ve `fog`](#88-ground-ve-fog)
  - [8.9 `backgroundSvg` ve `overlaySvg`: 2D minyatür ile 3D karakteri karıştırma](#89-backgroundsvg-ve-overlaysvg-2d-minyatür-ile-3d-karakteri-karıştırma)
  - [8.10 Meshy çıktısıyla örnek](#810-meshy-çıktısıyla-örnek)
  - [8.11 Sınırlar](#811-sınırlar)
  - [8.12 Sorun giderme (film3d.py)](#812-sorun-giderme-film3dpy)
  - [8.13 Fotoğraf plakası üstüne 3D karakter](#813-fotoğraf-plakası-üstüne-3d-karakter-sabit-kamera-düzeni)
<!-- /toc -->

## 1. Meshy nedir

Meshy (meshy.ai) metinden ya da görselden 3D model üreten bir servistir. REST API, CLI, MCP sunucusu ve web uygulamasıyla kullanılır. Film modülü için önemli yetenekleri şunlar:

- **Text to 3D / Image to 3D / Multi-Image to 3D:** dokulu ya da dokusuz mesh üretir. `pose_mode` parametresiyle karakter A-pose veya T-pose'da üretilebilir; rig için bu poz şart sayılır.
- **Retexture:** var olan modele metin ya da görselle yeni doku giydirir. Stil eşleştirmede işe yarar.
- **Remesh:** topolojiyi ve poligon sayısını değiştirir.
- **Rigging:** biped (insansı) ya da quadruped (dört ayaklı) iskelet ekler. Her rig işiyle birlikte yürüme ve koşma klipleri de gelir.
- **Animation:** hazır animasyon kütüphanesinden (`action_id`) klip uygular. Tek istekte en fazla 10 klip tek dosyada birleştirilebilir.
- **Text to Motion / Video to Motion:** metinden ya da videodan yeni hareket klibi üretir ve riglenmiş karaktere uygular.

**Plan şartı:** API ve CLI ile bir şey üretmek **Pro veya üstü** ücretli plan ister. Free planda görev oluşturma isteği `402` döner (`plan_upgrade_required`, CLI çıkış kodu 9).

| Plan | Aylık kredi | API | Eşzamanlı görev |
|---|---|---|---|
| Free | 100 | Yok | 1 |
| Starter | 250 | Yok | 5 |
| Pro | 1.000 | Var | 10 |
| Premium | 3.000 | Var | 30 |
| Studio | 5.500 (paylaşımlı) | Var | 60 |
| Enterprise | Özel | Var | 100+ |

Free planda ayrıca ayda 10 asset ve 10 Meshy 6 Lite indirme sınırı var. Remesh ve Text to Image da kapalı; çıktılar CC BY 4.0 lisanslı. Test anahtarı yok: paylaşımlı test-mode API anahtarı 16 Eylül 2026'da kaldırıldı. Kredi harcamadan denemenin tek yolu web'deki Playground ve CLI'daki `--dry-run`.

---

## 2. Kurulum

### 2.1 Kullanıcının verdiği kurulum sayfası ne yapıyor?

Adres: `https://www.meshy.ai/api/mcp/install?workflow=move&variant=dance&agent=claude-code`

URL'de "mcp" geçse de bu sayfa **MCP sunucusu kurmuyor**. Kurduğu şeyler: **Meshy CLI (`meshy-cli`, npm)** ve **Meshy ajan skill'leri** (`meshy-dev/meshy-3d-agent`). `workflow=move&variant=dance` parametreleri, okunduğu haliyle sayfa içeriğini değiştirmiyor. Dans ya da animasyona özel bir adım yok; tarif edilen genel CLI ve skill kurulumu.

Sayfanın ajana yaptırmak istedikleri (çalıştırılmadı, sadece okundu):

1. **Ön koşul:** Node.js **22.12+** ve npm. Kontrol: `node --version` ve `npm --version`. Sürüm eskiyse ajan Node kurmaz, kullanıcıdan nodejs.org'dan LTS kurmasını ister.
2. **CLI:**
   ```bash
   meshy --version
   npm install -g meshy-cli@0.8
   ```
   0.8.6 veya daha yeni bir 0.8.x kuruluysa dokunulmaz. 0.9 veya üstü kuruluysa düşürülmez; bunun yerine şu biçim kullanılır:
   ```bash
   npm exec --yes --package=meshy-cli@0.8.6 -- meshy …
   ```
   Global kurulum reddedilirse de aynı `npm exec` biçimi kullanılır.
3. **Skill'ler (Claude Code için):**
   ```bash
   npx -y skills add meshy-dev/meshy-3d-agent --skill meshy-3d-generation --skill meshy-3d-printing -g -y
   ```
   Ajanı açıkça seçmek için `-a claude-code` eklenebilir. `-g` bayrağı skill'leri **global** ajan skill dizinine yazar; kesin yolu `skills` aracı belirler, büyük olasılıkla `~/.claude/skills/` (doğrulanmadı).
4. **Oturum açma (tarayıcıda cihaz kodu; API anahtarı istenmez):**
   ```bash
   meshy auth status --format json --no-update-check
   meshy auth login --device --format json --no-update-check
   ```
   CLI `Enter code XXXX-XXXX at https://www.meshy.ai/device` satırını basar. Kullanıcı bağlantıyı açıp kodu girer ve onaylar. Kodun süresi 10 dakikadır.
5. **Doğrulama:**
   ```bash
   meshy auth status --format json --no-update-check
   meshy balance --format json --no-update-check
   ```
   Bu adım kredi harcamaz. Skill'ler oturum başında yükleniyorsa yeni oturum açmak gerekir.

**Dokunulan dosya ve yerler:** global npm paketi (`meshy` komutu), global skill dizini ve CLI kimlik dosyası `~/.config/meshy/credentials.v2.json`. Bu dosya şifrelidir; Windows'ta anahtar DPAPI'de tutulur. `MESHY_CONFIG_DIR` dizini değiştirir, `MESHY_KEYRING=file` anahtarı dosyaya yazdırır. Sayfa `.mcp.json`, `~/.claude.json` ya da `settings.json` dosyalarına **dokunmuyor**.

Sayfanın ajana koyduğu kurallar: API anahtarı isteme, `sudo` kullanma, Pro plan şartını oturum açmadan önce söyle, plan yükseltme önerme, giriş kodunu olduğu gibi ilet.

### 2.2 API anahtarı ve ortam değişkeni

- **Ortam değişkeni:** `MESHY_API_KEY`. Meshy'nin bütün kod örnekleri, CLI ve yerel MCP sunucusu bu adı kullanıyor. CLI'da kimlik bilgisi öncelik sırası şöyle: `--api-key` > `MESHY_API_KEY` > `--api-key-file` > kayıtlı oturum.
- **Başlık:** `Authorization: Bearer msy_...`. `Bearer` öneki zorunlu; örnek anahtarlar `msy_` ile başlıyor.
- **Anahtar oluşturma:** https://www.meshy.ai/developers/keys. Anahtara aylık kredi limiti konabilir. Anahtar yalnızca oluşturulduğu anda gösterilir.
- paint-ai'de anahtar ElevenLabs'teki gibi ortam değişkeninden okunmalı; koda ya da spec'e yazılmamalı. MCP için ayrı bir anahtar açmak iyi olur, gerekince tek başına iptal edilebilir.

### 2.3 Diğer kurulum yolları (bilgi için)

| Yol | Komut (Claude Code, Windows) | Kimlik |
|---|---|---|
| Uzak MCP | `claude mcp add -s user --transport http meshy https://mcp.meshy.ai/mcp` ve ardından `/mcp` > meshy > Authenticate | OAuth, ya da `--header "Authorization: Bearer msy_..."` |
| Yerel MCP | `claude mcp add -s user meshy --env MESHY_API_KEY=msy_... "--" cmd /c npx -y @meshy-ai/meshy-mcp-server` | `MESHY_API_KEY` |
| Doğrudan REST | Kurulum gerekmez: Python `urllib`/`requests` ile `https://api.meshy.ai/openapi/v2/...` | `MESHY_API_KEY` |

Uzak ve yerel MCP ikisi de `meshy` adını kullanır; aynı anda yalnızca biri kurulu olabilir. Yerel MCP için Node 18+ gerekir.

**paint-ai'de:** `scripts/meshy.py`, `scripts/voice.py` gibi standart kütüphaneyle doğrudan REST çağırır. Global npm paketi ya da MCP kurmak gerekmez. CLI ve MCP, kullanıcı tercih ederse diye alternatif olarak kalır.

### 2.4 Claude için zorunlu onay kuralları

- **Kurmadan önce sor.** `npm install -g`, `npx skills add`, `claude mcp add` ya da Node kurulumu kullanıcının açık onayı olmadan çalıştırılmaz. Hangi paketin kurulacağı ve hangi dosyaya yazılacağı söylenir.
- **Kredi harcayan her adımdan önce sor ve maliyeti söyle.** Örnek: *"Text to 3D (meshy-7.5 + meshy-7 2K doku, A-pose) 30 kredi tutacak. Bakiyen 412. Devam edeyim mi?"* Bir onay yalnızca o adımı kapsar. Rig, animasyon ve yeniden üretim için ayrı ayrı sorulur.
- **Ücretsiz işlemler onaysız yapılabilir:** `GET /openapi/v2/balance`, `GET /openapi/v2/animations/library`, görev sorgulama (`GET /tasks/...`), indirme ve `meshy make --dry-run`. Görev sorgulama ücretsizdir ama rate limit'e sayılır.
- Ücreti görev nesnesindeki `consumed_credits` alanından raporla. `FAILED` görevin kredisi iade edilir. `PENDING` durumdaki görev silinirse kredi iade edilir; `IN_PROGRESS` görev silinemez.
- Zaman aşımında ya da sonucu belirsiz bir istekte (CLI çıkış kodu 8 veya 10) **yeniden oluşturma isteği gönderme.** Önce `GET /openapi/v2/tasks?type=...` ile görevin oluşup oluşmadığını kontrol et.
- Meshy hesabında plan yükseltme ya da kredi paketi satın alma işlemini Claude yapmaz.

---

## 3. API / MCP referansı

**Taban adres:** `https://api.meshy.ai`. Bütün v2 uçları `/openapi/v2/` altında. İstekler `Content-Type: application/json` ile gönderilir.

> **v1 ve v2:** v1 uçlarına 15 Ocak 2027'den sonra yeni özellik gelmeyecek ve bunlar 15 Mart 2027'de kapanacak. Text to 3D'nin `mode: preview/refine` akışı da aynı tarihte kapanıyor. Yeni kod **v2** ve **tek çağrılı Text to 3D** (`should_texture`) kullanmalı. v2'de sonuçlar `output` altında gelir; v1'de `result` altındaydı.

### 3.1 Uç listesi

| İşlem | Uç | Not |
|---|---|---|
| Text to 3D | `POST /openapi/v2/text-to-3d` | Tek çağrı ya da eski preview/refine |
| Image to 3D | `POST /openapi/v2/image-to-3d` | `image_url` (URL veya data URI) ya da `input_task_id` |
| Multi-Image to 3D | `POST /openapi/v2/multi-image-to-3d` | 2–4 görsel |
| Retexture | `POST /openapi/v2/retexture` | |
| Remesh | `POST /openapi/v2/remesh` | |
| Convert / Resize / UV Unwrap / Model Edit | `POST /openapi/v2/convert`, `/resize`, `/uv-unwrap`, `/model-edit` | |
| Rigging Check | `POST /openapi/v2/rigging/check` | Rig'lenebilirlik ön kontrolü |
| Rigging | `POST /openapi/v2/rigging` | |
| Animation | `POST /openapi/v2/animations` | |
| Animasyon kütüphanesi | `GET /openapi/v2/animations/library` | Ücretsiz |
| Text to Motion | `POST /openapi/v2/text-to-motion` | |
| Video to Motion | `POST /openapi/v2/video-to-motion` | |
| Text to Image / Image to Image | `POST /openapi/v2/text-to-image`, `/image-to-image` | |
| Görev oku | `GET /openapi/v2/tasks/{id}` | Tüm görev türleri için ortak |
| Görev listele | `GET /openapi/v2/tasks?type=rig` vb. | |
| Görev akışı (SSE) | `GET /openapi/v2/tasks/{id}/stream` | Yaklaşık 21 dakikada kapanır |
| Görev sil | `DELETE /openapi/v2/tasks/{id}` | `PENDING` ise kredi iade edilir |
| Bakiye | `GET /openapi/v2/balance` | Ücretsiz |

### 3.2 Kredi maliyetleri

| İşlem | Kredi |
|---|---|
| Text/Image to 3D, meshy-7.5 / 7.1 / 6, **yalnız mesh** | 20 |
| aynı, **mesh + 2K veya 4K doku** (meshy-7 doku) | 30 |
| aynı, mesh + 8K doku | 35 |
| Text/Image to 3D, meshy-6-lite / t2 / t2.5, yalnız mesh / 2K-4K / 8K | 5 / 15 / 20 |
| Text/Image to 3D, meshy-t3-preview, yalnız mesh / 2K-4K / 8K | 10 / 20 / 25 |
| Ultra geometri ek ücreti (`geometry_resolution: 2k/4k`, yalnız 7.5 / 7.1) | +5 |
| Low-poly ek ücreti (`add_low_poly`, yalnız 7.5) | +10 |
| **Eski preview** (= yalnız mesh fiyatı) | 20 (meshy-7.5) |
| **Eski refine** (tek çağrı fiyatı ile preview arasındaki fark) | 10 (2K/4K), 15 (8K) |
| Retexture | 10 (2K/4K), 15 (8K) |
| Remesh / UV Unwrap | 5 / 5 |
| Convert / Resize | 1 / 1 |
| Model Edit | 20 |
| **Rigging Check** | 1 |
| **Rigging** (yürüme ve koşma klibi dahil) | 5 |
| **Animation** | **Aksiyon başına 3**; istek başına en fazla 10 aksiyon (30 kredi) |
| Text to Motion | prime 10, swift 3 |
| Video to Motion | Saniye başına 5 (2–60 sn) |
| Text/Image to Image | 3–12, modele göre |
| Bakiye, kütüphane, görev sorgulama | 0 |

Dokümana göre tek çağrının maliyeti, preview ile refine toplamına eşittir. Refine satırı bu kuraldan hesaplandı. Fiyat tablosunda refine ayrı bir satır olarak geçmiyor.

### 3.3 Text to 3D parametreleri (v2, tek çağrı)

| Parametre | Değerler / varsayılan | Not |
|---|---|---|
| `prompt` | En fazla 800 karakter, zorunlu | |
| `should_texture` | `true` | `false` yalnız mesh üretir; sonra Retexture ile doku verilebilir |
| `ai_model` | `latest` (= meshy-7.5), `meshy-7.5`, `meshy-7.1`, `meshy-6`, `meshy-6-lite`; Smart Topology: `meshy-t2.5`, `meshy-t2`, `meshy-t3-preview` | `meshy-7` geometri modeli olarak 31 Aralık 2026'da kalkıyor |
| `texture_model` | `meshy-7` (PBR, metin, 8K'ya kadar), `meshy-n1` (yalnız referans görsel, 2K), `meshy-6-lite` (2K) | Dokulu tek çağrıda **zorunlu** |
| `texture_prompt` / `texture_image_url` | Biri ya da hiçbiri | İkisi birlikte gönderilirse `400` |
| `pose_mode` | `a-pose` / `t-pose` / boş | **Rig için gerekli.** Eski `is_a_t_pose` yerine geçti |
| `topology` | `triangle` / `quad` | t3-preview varsayılanı quad. Standart modellerde yalnız remesh sırasında etkili |
| `target_polycount` | Remesh: 100–300.000 (varsayılan 30.000). t2.5: 100–30.000 (15.000). t2: 100–15.000 (4.000). t3 quad: 100–15.000 quad (7.500) | |
| `should_remesh` | 6-lite'ta `true`, diğerlerinde `false` | Rig sınırı yüzünden karakterlerde `true` ver |
| `decimation_mode` | 1 ultra, 2 high, 3 medium, 4 low | Verilirse `target_polycount` yok sayılır |
| `geometry_resolution` | `standard`, `2k`, `4k` | 2k/4k +5 kredi |
| `enable_pbr` | `false` | Metallic, roughness ve normal haritaları |
| `texture_resolution` | `2k`, `4k`, `8k` | |
| `target_formats` | Varsayılan `["glb","obj","fbx","stl","usdz"]`; `3mf` de seçilebilir | Image to 3D'de varsayılan yalnız `["glb"]` |
| `auto_size`, `origin_at` | `false`, `bottom` | Gerçek boy tahmini |
| `add_low_poly`, `low_poly_detail` | | +10 kredi |
| `alpha_thumbnail`, `thumbnail_resolution` | `false`, 512 | |
| `moderation` | `false` | |

**Moderasyon ve çocuk karakterler:** prompt'ta yaş ve beden bir arada geçerse ("11-year-old boy, slim child body") istek NSFW yanlış pozitifiyle reddedilebilir. Reddedilen istek kredi harcamaz. Çocuğu kıyafet ve rolüyle tarif et: "young Balkan shepherd boy in traditional 16th century peasant costume: white linen tunic, brown wool vest...". Boyu `fit` (ör. 1.40) belirler.

**`art_style` artık yok.** 22 Ocak 2026'dan beri kabul ediliyor ama yok sayılıyor; yalnızca Meshy 4 ve 5'te işe yarıyordu. Stil `prompt` ve `texture_prompt` içinde tarif edilmeli ya da Retexture ile verilmeli.

**Eski preview → refine akışı (15 Mart 2027'ye kadar):** önce `{"mode":"preview","prompt":...,"pose_mode":"a-pose",...}` gönderilir ve `SUCCEEDED` beklenir. Sonra `{"mode":"refine","preview_task_id":ID,"texture_prompt":...}` gönderilir. Refine'da doku modeli `texture_model` ile değil `ai_model` ile seçilir. Aynı preview farklı doku prompt'larıyla birden çok kez refine edilebilir. Mesh'i görmeden dokuya kredi harcamak istemiyorsan modern karşılığı şu: `should_texture:false` (20 kredi) ile mesh'e bak, beğenirsen Retexture yap (10 kredi).

### 3.4 Image to 3D

Text to 3D ile aynı model, doku, poz, remesh ve format parametrelerini alır. Ek olarak şunlar var: `image_url` (JPG/PNG/WebP, ≤20 MB, her kenar ≥32 px) ya da `input_task_id` (bir Text to Image görevi), `image_enhancement` (varsayılan `true`), `auto_polycount` (t2.5/t3), `multi_view_thumbnails` ve `save_pre_remeshed_model`. Varsayılan çıktı formatı yalnız GLB. paint-ai bağlantısı: SVG'den PNG'ye render edilmiş bir karakter çizimini A-pose'da hazırlayıp Image to 3D'ye vermek, 2D ve 3D görünümü birbirine en çok yaklaştıran yol.

### 3.5 Retexture

Girdi `input_task_id` ya da `model_url` olur (GLB/glTF/OBJ/FBX/STL; URL ile ≤400 MB, data URI ile ≤100 MB). Doku kaynağı **tam olarak biri** olmalı: `texture_prompt` (≤800 karakter), `texture_image_url` ya da `multiview_image_urls` (1–4). Diğer parametreler: `texture_model` zorunlu (`meshy-7` / `meshy-n1` / `meshy-6-lite`), `uv_mode` (`auto` / `preserve` / `regenerate`), `enable_pbr`, `texture_resolution` ve `target_formats` (varsayılan `["glb"]`). **Dikkat:** sonuç tek ve ortalanmış bir mesh olarak döner, **rig ve animasyon silinir.** Bu yüzden önce retexture, sonra rig yapılmalı.

### 3.6 Remesh

Girdi `input_task_id` ya da `model_url` olur. Parametreler: `topology` (`triangle` / `quad`), `target_polycount` (100–300.000, varsayılan 30.000), `decimation_mode` ve `target_formats` (`glb`, `obj`, `fbx`, `stl`, `usdz`, `blend`, `3mf`). meshy-t3-preview görevleri kabul edilmez (`400`). Retexture'daki gibi rig, animasyon ve morph target'lar silinir.

### 3.7 Rigging

`POST /openapi/v2/rigging`

| Parametre | Değerler | Not |
|---|---|---|
| `input_task_id` veya `model_url` | Biri zorunlu | `model_url` GLB olmalı; karakter **+Z yönüne bakmalı** (glTF ileri yönü) |
| `animation_type` | `biped` (varsayılan), `quadruped` | |
| `height_meters` | Sayı | Modeli bu boya ölçekler |
| `skeleton_template` | `mixamo` (varsayılan), `meshyrig`, `ue5_mannequin`, `unity_humanoid`, `blender_rigify_basic_human`, `maya_human_ik`, `max_biped`, `cc5_hd_neutral_base`, `daz_genesis9` | Yalnız biped |
| `include_fingers` | `false` | Parmak kemikleri; ücreti değiştirmez |

**Girdi şartları:** bir tane insansı karakter olmalı, **T-pose ya da A-pose'da**, kollar ve bacaklar gövdeden ayrık, kaide yok, önden bakıyor. En fazla **380.000 üçgen** (bir quad 2 sayılır); `should_remesh:true` ve `target_polycount` ≤300.000 ile bu sınırın altında kalınır. Meshy'nin kendi skill'i daha temkinli bir sınır önerir: 300.000 yüz. Uygun olmayan model görevi `model_not_riggable` hatasıyla düşürür ve kredi iade edilir.

**Çıktı (`output`):** `rigged_character_glb_url` ve `rigged_character_fbx_url`. `basic_animations` altında: `walking_glb_url`, `walking_fbx_url`, `walking_armature_glb_url`, `running_glb_url`, `running_fbx_url`, `running_armature_glb_url`. Klip adları `Walking` ve `Running`. Rig görevinin dosyaları `expires_at` zamanında silinir; bu süreden sonra Animation isteği `404` döner. Animasyonları **3 gün içinde** üret.

**Rigging Check** (`POST /openapi/v2/rigging/check`, 1 kredi): `input_task_id` alır. `output` alanları: `riggable`, `animation_type` (`biped` / `quadruped` / `other`), `animatable`, `reasons[]`. 5 kredilik rig'i boşa harcamamak için ucuz bir ön kontrol.

### 3.8 Animasyon kütüphanesi ve Animation

**Arama (ücretsiz):**
```
GET /openapi/v2/animations/library?search=dance
GET /openapi/v2/animations/library?category=Dancing
GET /openapi/v2/animations/library?category=DailyActions&sub_category=Interacting
GET /openapi/v2/animations/library?action_ids=28,92
```
`search` hem `name` hem `key` içinde, büyük/küçük harf duyarsız arar. Kategoriler: `DailyActions`, `WalkAndRun`, `Fighting`, `BodyMovements`, `Dancing`; quadruped animasyonlarda kategori hayvan adıdır (`dog`, `horse`). Yanıt sayfalanmamış bir dizi döner ve her öğede `action_id`, `name`, `key`, `category`, `sub_category`, `preview_url` (GIF) ve `rig_type` (`biped` / `quadruped`) bulunur. Örnekler: 28 = Big Wave Hello, 290 = Wave One Hand, 92 = Double Combo Attack. **ID'leri ezberden yazma, her seferinde kütüphaneden çek;** ID'lerde boşluklar var ve emekliye ayrılan aksiyonlar listeden düşüyor.

**Uygulama:** `POST /openapi/v2/animations`
```json
{ "rig_task_id": "RIG_ID", "action_id": 28 }
{ "rig_task_id": "RIG_ID", "action_ids": [0, 28, 92], "post_process": {"operation_type": "change_fps", "fps": 30} }
{ "rig_task_id": "RIG_ID", "motion_task_id": "TEXT_TO_MOTION_ID" }
```
- `action_id`, `action_ids` ve `motion_task_id` alanlarından **tam olarak biri** gönderilir.
- `action_ids` en fazla 10 benzersiz ID alır. Klipler **tek dosyada** ve gönderilen sırayla durur. Her klip `key` ile adlandırılır (`Big_Wave_Hello`); harf, rakam ve `_` dışındaki karakterler `_` olur, rakamla başlayan adların önüne `_` eklenir.
- `rig_type` rig ile uyuşmazsa `400` döner. Bazı aksiyonlar bazı biped rig'lerde `This animation is no longer available` hatası verir.
- `post_process.operation_type`: `change_fps` (24/25/30/60), `fbx2usdz` ya da `extract_armature`.
- **Çıktı:** `animation_glb_url` (`action_ids` ile tüm klipler içinde), `animation_fbx_url`, `processed_animation_fps_fbx_url`, `processed_usdz_url` ve `processed_armature_fbx_url`.

**Text to Motion:** `prompt` (≤400 karakter, Türkçe de yazılabilir), `duration` (2–10 sn, 0,5 adımla), `mode` (`prime` FBX üretir ve 10 kredi; `swift` BVH üretir ve 3 kredi). Çıktı: `motion_url`, `motion_format` ve `duration_ms`. Karaktere `motion_task_id` ile uygulanır. Yalnız biped rig'lerde çalışır ve 3 gün içinde kullanılmalıdır.

**Video to Motion:** `video_url` (MP4/MOV/AVI ≤200 MB, 2–60 sn, 24–120 fps). Saniye başına 5 kredi.

### 3.9 Görev yaşam döngüsü, takip ve indirme

- Oluşturma isteği `202` döner. Yanıtta görev nesnesi ile birlikte `Location: /openapi/v2/tasks/{id}` ve `Retry-After` başlıkları gelir.
- Durumlar: `PENDING` → `IN_PROGRESS` → `SUCCEEDED` | `FAILED`. `CANCELED` de son durum sayılmalı. Görev nesnesinin alanları: `id`, `type`, `status`, `progress`, `preceding_tasks`, `consumed_credits`, `task_error`, `input`, `output` ve `expires_at`.
- **Takip:** `GET /openapi/v2/tasks/{id}` çağrısını `Retry-After` kadar bekleyerek tekrarla; başlık yoksa 5 sn bekle. Alternatifler: SSE ile `GET .../stream` ya da webhook.
- **İndirme bağlantıları** `assets.meshy.ai` üzerinde imzalıdır (`?Expires=…&Signature=…`) ve **3 gün** sonra (`expires_at`) geçersiz olur. Text to 3D'de `expires_at` her zaman `null` döner ama dosyalar yine 3 günde silinir. `SUCCEEDED` olur olmaz indirip yerelde sakla. Süresi dolmuş bir URL'yi tekrar `model_url` olarak gönderme (`input_download_failed`); görev yaşıyorsa `input_task_id` kullan. Uzak MCP ile üretilen modeller bu 3 günlük kuralın dışında: web uygulamasında görünür ve orada saklanır.
- **Formatlar:** `glb`, `fbx`, `obj` (+`mtl`), `usdz`, `stl`, `3mf`; Remesh'te ayrıca `blend`. GLB, STL, USDZ ve 3MF quad'ları üçgene böler; quad saklamak için OBJ ya da FBX iste. three.js için **GLB** en uygunu.

### 3.10 Rate limit ve hatalar

| Plan | İstek/sn | Eşzamanlı görev |
|---|---|---|
| Pro | 20 | 10 |
| Premium | 20 | 30 |
| Studio | 20 | 60 (eski planlarda 20) |
| Ultra | 20 | 100 |
| Enterprise | 100 | 100+ |

Rate limit tablosunda Ultra adlı bir plan var; fiyat sayfasında ise yok. Sınır aşıldığında `429` / `rate_limited` döner ve `code` alanı şunlardan biri olur: `rate_limit_exceeded` (`Retry-After` kadar bekle), `pending_task_limit_reached` (bir görevin bitmesini bekle) veya `concurrent_task_limit_reached`. Yanıt başlıkları: `X-RateLimit-Limit`, `X-RateLimit-Remaining`, `X-RateLimit-Reset`. Diğer hatalar: `401` geçersiz anahtar; `402` kredi yetersiz, kredi limiti dolmuş ya da Free plan; `403` moderasyon; `404` `input_task_expired` / `task_not_found`. Dallanmayı `message` metnine göre değil, `code` alanına göre yap.

### 3.11 MCP araçları ve CLI komutları

**Uzak MCP** (`https://mcp.meshy.ai/mcp`) araçları:

| Araç | Ne yapar |
|---|---|
| `get_balance` | Kredi ve kalan indirme hakkı. Ücretsiz |
| `get_task` | Görev ilerlemesi ve sonuç bağlantıları |
| `list_tasks` | Web uygulamasında ve bu sunucuda üretilmiş modeller ve görseller |
| `list_animations` | Animasyon kütüphanesi. Ücretsiz, salt okunur |
| `text_to_3d_preview` | Metinden 3D modelin preview aşaması |
| `text_to_3d_refine` | Metinden 3D modelin refine aşaması |
| `image_to_3d` | Tek görselden 3D model |
| `multi_image_to_3d` | 2–4 görselden 3D model |
| `texture_model` | Retexture |
| `remesh_model` | Remesh |
| `rig_model` | Rig, yürüme ve koşma klibiyle birlikte |
| `animate_model` | Riglenmiş karaktere animasyon uygular |
| `text_to_motion` | Metinden hareket klibi |
| `text_to_image` | Metinden görsel |
| `image_to_image` | Görselden görsel |
| `create_upload` | Yerel dosya yükler. Görsel ≤20 MB, model ≤100 MiB; günde 100 dosya ve 2 GB |
| `download_model` | GLB, FBX, OBJ, USDZ veya STL'ye dönüştürüp indirme bağlantısı verir |

Uzak MCP'de olmayanlar: resize, UV unwrap, görev iptali ve silme, Creative Lab, 3D baskı. Aynı `request_id` ile 30 gün içinde yapılan tekrar isteği ücret almadan özgün görevi döndürür.

**Yerel MCP** (`@meshy-ai/meshy-mcp-server`) araçları:

| Araç | Ne yapar |
|---|---|
| `meshy_text_to_3d` | Metinden dokusuz preview mesh |
| `meshy_text_to_3d_refine` | Preview mesh'e doku ekler |
| `meshy_image_to_3d` | Tek görselden 3D model |
| `meshy_multi_image_to_3d` | Aynı nesnenin birden çok görselinden 3D model |
| `meshy_remesh` | Topoloji ve poligon sayısı değiştirir |
| `meshy_retexture` | Modele yeni doku verir |
| `meshy_rig` | İnsansı karaktere iskelet ekler |
| `meshy_convert` | Başka dosya formatına dönüştürür |
| `meshy_resize` | Gerçek boyuta ölçekler |
| `meshy_uv_unwrap` | Yeni UV yerleşimi üretir |
| `meshy_animate` | Riglenmiş karaktere animasyon uygular |
| `meshy_list_animations` | Hazır animasyon ID'lerini listeler. Ücretsiz |
| `meshy_text_to_motion` | Metinden animasyon |
| `meshy_text_to_image` | Metinden görsel |
| `meshy_image_to_image` | Referans görselden görsel |
| `meshy_creative_lab` | Fotoğraftan Creative Lab ürünü |
| `meshy_send_to_slicer` | Bilgisayardaki slicer'ı bulup modeli açar. API çağırmaz |
| `meshy_analyze_printability` | FDM baskıya uygunluk kontrolü. Ücretsiz |
| `meshy_repair_printability` | Modeli FDM baskı için onarır |
| `meshy_process_multicolor` | Dokulu modeli çok renkli 3MF'e çevirir |
| `meshy_auto_split` | Modeli ayrı basılabilir parçalara böler |
| `meshy_get_task_status` | Görev durumu ve indirme URL'leri |
| `meshy_list_tasks` | Son görevler; türe ya da duruma göre süzülebilir |
| `meshy_list_models` | Bitmiş 3D modeller (varsayılan Image to 3D) |
| `meshy_download_model` | Bitmiş modeli `meshy_output` dizinine ya da verilen yola kaydeder |
| `meshy_cancel_task` | Kuyruktaki görevi iade karşılığı iptal eder ya da bitmiş görevi siler |
| `meshy_check_balance` | Kalan kredi. Ücretsiz |
| `meshy_list_usage` | Takım API görevleri ve kredileri (Studio ve Enterprise) |

**CLI (`meshy-cli` 0.8.x):** genel biçim `meshy <resource> <verb>`; fiiller `create`, `get`, `list`, `wait`, `stream` ve `delete`. Animasyon için ilgili komutlar:
```bash
meshy make "a knight in A-pose" --dry-run            # maliyeti gösterir, harcamaz
meshy rigging create --input-task-id ID --height-meters 1.7 --async --format json --no-update-check
meshy animation-catalog list --search dance --format json --no-update-check
meshy animate create --rig-task-id RIG_ID --action-ids 12,34,56 --async --format json --no-update-check
meshy text-to-motion create --prompt "..." --mode prime --duration 3 --async --format json --no-update-check
meshy download --resource animate --task-id ID --asset result.animation_glb_url --output out.glb --format json --no-update-check
meshy balance --format json --no-update-check
meshy api GET /balance
```
Çıkış kodları: 0 başarılı, 2 argüman hatası, 3 kimlik, 4 `400`/`422`, 5 `404`, 6 `429`, 7 ağ, 8 bekleme zaman aşımı (görev sürüyor), 9 `402` kredi ya da plan, 10 sonuç belirsiz (yeniden göndermeden önce `list` ile kontrol et).

---

## 4. Karakter iş akışı

Adım başına maliyet aşağıda. Her ücretli adımdan önce kullanıcıya sorulur.

```
0. GET /balance                                    0 kredi   (bakiye ve plan kontrolü)
1. Karakter üret (A-pose, remesh, doku)           30 kredi
   POST /openapi/v2/text-to-3d
   { "prompt": "stylized young janissary, full body, A-pose, arms away from body,
                no base, facing front, simple clothing, clearly separated fingers",
     "ai_model": "meshy-7.5", "should_texture": true, "texture_model": "meshy-7",
     "texture_prompt": "flat cel-shaded colors, bold readable shapes, no baked lighting",
     "pose_mode": "a-pose", "should_remesh": true, "target_polycount": 30000,
     "target_formats": ["glb"] }
   Daha ucuz varyant: should_texture:false (20) → bak → Retexture (10). Toplam yine 30.
   Eski yol: mode:preview (20) → mode:refine (10).
2. (İsteğe bağlı) POST /rigging/check               1 kredi   (riggable / reasons)
3. (İsteğe bağlı) Retexture ile stil düzeltmesi    10 kredi   ← RIG'DEN ÖNCE yapılmalı
4. POST /rigging { input_task_id, height_meters }   5 kredi   (+ Walking/Running bedava)
5. GET /animations/library?search=...|category=...  0 kredi   (ID'leri ve GIF önizlemeleri kullanıcıya göster)
6. POST /animations { rig_task_id, action_ids:[...] } 3 × aksiyon sayısı
   Kütüphanede yoksa: POST /text-to-motion (prime 10 / swift 3) → animations { motion_task_id } (+3)
7. GET /tasks/{id} → output.animation_glb_url / animation_fbx_url → hemen indir
```

**Örnek bütçe:** tek karakter, 3 sahnede 4 aksiyon (idle, konuşma jesti, el sallama, dans) için 30 + 1 + 5 + 4×3 = **48 kredi**. Pro plandaki 1.000 kredinin yaklaşık %5'i.

**İpuçları:**
- Prompt'a "A-pose, full body, arms away from body, no base/pedestal, facing front" ekle. Rigging Check'in kurallarıyla birebir örtüşüyor.
- Animasyon kütüphanesindeki klipleri **ayrı ayrı istemek yerine tek `action_ids` isteğinde** topla: tek dosya, tek indirme, aynı maliyet.
- Bir film için gereken klipleri baştan shot list'ten çıkar (bkz. `docs/film-yapimi.md` §1). Rig'in 3 günlük süresi dolarsa animasyon eklemek için yeniden rig gerekir (+5).
- Dosya düzeni (`meshy.py --out <klasör>`): `model/model_glb.glb`, `rig/rigged_character_glb.glb`, `animation_glb.glb`. Görev id'leri, harcanan kredi ve dosyalar `meshy-state.json`'da tutulur; `meshy.py task <id>` görev JSON'unu (`consumed_credits`, `input`) yeniden getirir.
- İki karakter aynı sahnedeyse her biri ayrı rig ve ayrı animasyon görevidir. three.js'te ayrı ayrı yüklenir.
- Dört ayaklılar için `animation_type:"quadruped"` kullanılır ve kütüphaneden `rig_type:"quadruped"` klipler seçilir.

### 4.1 Önce topluluk galerisi (CC0, kredisiz model)

Kredi harcamadan önce meshy.ai keşfet galerisinde ara (ottoman, janissary, peasant, villager, medieval, priest...). CC0 modeller ücretsizdir; lisansı ve yazarı `CREDITS.md`'ye yaz. Galeri modelleri genelde milyonlarca üçgenlidir ve rigsizdir:

```
blender -b -P scripts/decimate.py -- indirilen.glb hafif.glb --faces 30000 --tex 2048   # birleştir + sadeleştir + doku küçült
python scripts/meshy.py rig --out <klasör> --model-file hafif.glb --height 1.75 --yes    # 5 kredi; dosya data URI olarak gider
cp <klasör>/rig/basic_animations.walking_glb.glb <klasör>/animation_glb.glb               # rig + ücretsiz "Walking" klibi
```

Rig'li GLB'de klip yoktur. Ayakta durma için IK pozu (kollar yanlarda), yürüme için Meshy'nin bedava `Walking` klibi ya da aşağıdaki IK yürüyüşü kullanılır. Heykel pozunda gelen model (ör. elinde tüfek) yalnız hareketsiz figüran olur.

### 4.2 Yürüme kliplerinde düz diz

Meshy'nin `Casual_Walk`, `Walking`, `Walking_Woman` klipleri dizi çok az büker; ekranda bacaklar düz sallanıyor gibi görünür. Yürüyen her parçaya klip yerine IK yürüyüş döngüsü (kalça–diz–ayak anahtarları, IK kol salınımı, gövde inip kalkması) bindir. Döngü periyodu modelin yoldaki gerçek hızından hesaplanır, böylece ayak kaymaz. Bir eşya tutan kollar IK'ya uymazsa yalnız bacak döngüsünü kullan, kolları klipte bırak. Koşu klipleri (`Run_02`) dizi yeterince büker.

---

## 5. 3D film hattı

### 5.1 Mimari

`film.py` ile aynı ilke geçerli: **her kare `applyFrame(t)` ile sıfırdan hesaplanır.** Bu yüzden çıktı deterministiktir ve herhangi bir kare tek başına render edilebilir.

```
spec3d.json ──► Python (Playwright) ──► Chromium sayfası (three.js)
                    │                      applyFrame(t): mixer zamanı, kamera, ışık → renderer.render
                    │◄── PNG/JPEG baytları ─┘
                    └──► ffmpeg (image2pipe → libx264 yuv420p) + ElevenLabs sesleri + müzik → MP4
```

Ek kurulum gerekmez. Playwright ve Chromium, `film.py` için zaten kurulu. three.js repoya konmaz: sayfa sabit sürümü (`0.170.0`) jsDelivr CDN'inden import eder, ilk render internet ister. Çevrimdışı çalışmak için npm'den indirilmiş bir `three` paketinin klasörünü `--three <klasör>` ile ver (indirme kullanıcıya sorulur).

**Yerel dosya servisi:** Chromium, `file://` üzerinden ES modül import'unu ve `fetch`'i engeller. HTTP sunucusu açmak yerine Playwright'ın `page.route("http://paint.local/**", handler)` özelliğiyle GLB, doku ve JS dosyaları diskten servis edilir. Böylece ne port ne de ayrı bir süreç gerekir.

### 5.2 Headless Chromium'da WebGL

```python
browser = p.chromium.launch(args=[
    "--use-angle=swiftshader",        # CPU yazılım rasterizer: her makinede aynı piksel
    "--enable-unsafe-swiftshader",    # Chrome 130+ uyarısı; 139+ ile bu bayrak olmadan WebGL açılmayabilir
    "--ignore-gpu-blocklist",
])
page = browser.new_page(viewport={"width": 1920, "height": 1080}, device_scale_factor=1)
```
- Önce bayraksız dene. Sayfada `WEBGL_debug_renderer_info` ile renderer adını logla: "SwiftShader" mı, "ANGLE (… Direct3D11 …)" mı?
- **SwiftShader** yavaştır ama deterministiktir ve CI için uygundur. 1080p'de basit bir sahne kare başına yaklaşık 0,1–1 sn sürer. Taslak için `--scale 0.5` kullan.
- **GPU** (Windows'ta `--use-angle=d3d11`, gerekirse `--enable-gpu`) hızlıdır ama sürücüye göre küçük piksel farkları olabilir.
- WebGL context oluşmazsa `canvas.getContext('webgl2')` `null` döner. Bayrakları kontrol et; sistem Chrome'u (`channel="chrome"`) da denenebilir.
- `new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: true })`. `preserveDrawingBuffer: true` olmazsa render'dan sonraki ekran görüntüsü boş çıkabilir. Bir alternatif, `render()`'dan hemen sonra aynı JS çağrısı içinde `canvas.toDataURL()` almak.
- `renderer.setPixelRatio(1)` ve sabit `setSize(W, H)` kullan. Renk yönetimi için `renderer.outputColorSpace = THREE.SRGBColorSpace` ver; ton eşleme toon stilde `NoToneMapping`, gerçekçi stilde `ACESFilmicToneMapping`.

### 5.3 Deterministik animasyon

```js
import * as THREE from 'three';
import { GLTFLoader } from 'three/addons/loaders/GLTFLoader.js';

const gltf = await new GLTFLoader().loadAsync('http://paint.local/meshy/hero-anim.glb');
const root = gltf.scene; scene.add(root);
const mixer = new THREE.AnimationMixer(root);
// action_ids ile gelen GLB'de her klip ayrı: gltf.animations[i].name === 'Big_Wave_Hello' vb.
const clip = (name) => THREE.AnimationClip.findByName(gltf.animations, name);
const actions = Object.fromEntries(gltf.animations.map(c => [c.name, mixer.clipAction(c)]));
Object.values(actions).forEach(a => { a.play(); a.setEffectiveWeight(0); });
await renderer.compile(scene, camera);           // shader'ları önceden derle
window.__ready = true;

// spec: [{clip:'Idle', start:0, end:3}, {clip:'Big_Wave_Hello', start:2.6, end:5, fade:0.4}, ...]
window.applyFrame = (t) => {
  for (const a of Object.values(actions)) a.setEffectiveWeight(0);
  for (const seg of SPEC.anim) {
    if (t < seg.start || t > seg.end + (seg.fade||0)) continue;
    const a = actions[seg.clip], d = a.getClip().duration;
    const local = (t - seg.start) * (seg.speed || 1);
    a.time = seg.loop === false ? Math.min(local, d) : local % d;   // zamanı elle ver
    const fi = seg.fade ? Math.min(1, (t - seg.start) / seg.fade) : 1;
    const fo = seg.fade ? Math.min(1, Math.max(0, (seg.end + seg.fade - t) / seg.fade)) : 1;
    a.setEffectiveWeight(Math.min(fi, fo));
  }
  mixer.update(0);                 // delta 0: aksiyonların mevcut .time değerinde değerlendir
  applyCamera(t); applyLights(t);
  renderer.render(scene, camera);  // ya da outlineEffect.render(scene, camera)
};
```
- **Tek klipte** `mixer.setTime(t)` yeterli. Bu çağrı bütün aksiyonların zamanını sıfırlar ve `update(t)` yapar.
- **Birden çok klip ve geçiş** olduğunda yukarıdaki gibi her aksiyonun `.time` değerini ve ağırlığını elle hesapla, sonra `mixer.update(0)` çağır. `crossFadeTo` ve `fadeIn` mikserin iç saatine bağlıdır; kareler sırasız render edildiğinde (`--still`, `--strip`) bozulur. Bunları kullanma.
- Karakteri sahnede yürütmek için Meshy yürüme klibinin yerinde mi (in-place) yoksa kök hareketli mi (root motion) olduğunu kontrol et (Hips `position` track'i). Yerindeyse `root.position`'u spec'teki key'lerle, `film.py`'deki easing fonksiyonlarını kullanarak taşı.
- Klon gerekiyorsa (aynı karakterden iki tane) `SkeletonUtils.clone(root)` kullan. Düz `clone()` skinned mesh'i bozar.
- Sayfa yüklenince `await page.wait_for_function("window.__ready === true")` ile dokuların ve shader'ların hazır olmasını bekle. Sonra her kare için `page.evaluate("t => applyFrame(t)", t)` ve ekran görüntüsü.

### 5.4 Kamera ve ışık reçeteleri

Kamera spec'i `film.py`'deki gibi key listesi olsun: `{"t":0,"pos":[x,y,z],"target":[x,y,z],"fov":35,"ease":"easeInOutCubic"}`. Her karede interpolasyon yapılır, ardından `camera.position.set(...)`, `camera.lookAt(target)` ve `camera.updateProjectionMatrix()` çağrılır.

| Plan | Reçete |
|---|---|
| Geniş plan | fov 35–45, kamera göz hizasında (karakter boyu × 0,9), mesafe ≈ boy × 3 |
| Orta plan (bel üstü) | fov 30, hedef göğüs, mesafe ≈ boy × 1,3 |
| Yakın plan | fov 20–25 (tele, yüz bozulmasın), hedef `Head` kemiğinin dünya konumu; her karede `bone.getWorldPosition()` ile takip edilir |
| Dolly / truck | pos key'leri arasında `easeInOutSine` |
| Orbit (dans için) | `pos = target + R·[sin θ(t), h, cos θ(t)]`, θ doğrusal; 10 sn'de 90–180° |
| Kamera sarsıntısı | Sabit tohumlu (seeded) gürültü. `Math.random` kullanma, determinizmi bozar |
| Ortografik | `OrthographicCamera`. Minyatür, Karagöz ve izometrik stiller için |

**Işık:** üç nokta. Key `DirectionalLight` 45° yandan ve yukarıdan, şiddet 2–3. Fill `HemisphereLight` (gök/yer rengi), 0,4–0,8. Rim, arkadan gelen bir `DirectionalLight`, 1,5–3; toon stilde kontur hissini artırır. Gölge için `renderer.shadowMap.enabled = true` ve `PCFSoftShadowMap` ver; zemin bir `ShadowMaterial` düzlemi olur ve gölge şeffaf arka plana düşer. Meshy 7 dokularında `remove_lighting` zaten aydınlatmayı temizler; sahnenin ışığı modeli yeniden aydınlatır.

### 5.5 paint-ai 2D stilleriyle eşleştirme

Stil iki yerden gelir: (1) Meshy dokusu (`texture_prompt` veya Retexture ile) ve (2) three.js materyali ile son işlem. Materyal değişimi sahne yüklenince bir kez yapılır:

```js
const ramp = new THREE.DataTexture(new Uint8Array([70, 160, 255]), 3, 1, THREE.RedFormat);
ramp.minFilter = ramp.magFilter = THREE.NearestFilter; ramp.generateMipmaps = false; ramp.needsUpdate = true;
root.traverse(o => { if (o.isMesh) o.material = new THREE.MeshToonMaterial({
  map: o.material.map, color: o.material.color, gradientMap: ramp }); });
// Kontur: OutlineEffect (inverted hull). SkinnedMesh'i destekler.
import { OutlineEffect } from 'three/addons/effects/OutlineEffect.js';
const outline = new OutlineEffect(renderer, { defaultThickness: 0.004, defaultColor: [0.08, 0.06, 0.05] });
```

| paint-ai stili (`cizim-turleri.md`) | 3D karşılığı |
|---|---|
| B17 Manga / anime cel | `MeshToonMaterial` + 2–3 tonlu rampa + `OutlineEffect`. Doku prompt'u: "flat anime colors, no baked shading" |
| B16 Ligne claire | 2 tonlu rampa ya da `MeshBasicMaterial`, düz siyah kontur, gölge kapalı, yumuşak düz renkli arka plan |
| B1 / B2 Minyatür | Ortografik ve yüksek açılı kamera, gölge yok, toon 2 ton, altın/koyu kontur. Retexture: "Ottoman miniature gouache, flat pigments, gold details" |
| B30 Karagöz / siluet | `MeshBasicMaterial({color: 0x000000})`, yandan ortografik kamera, arka planda aydınlık perde (SVG) |
| B21 Low-poly | Smart Topology (`meshy-t2`, `target_polycount` 2.000–5.000) + `flatShading: true` |
| B20 Piksel art | 320×180 gibi düşük çözünürlükte render, sonra ffmpeg'de `scale=1920:1080:flags=neighbor`; isteğe bağlı palet kısma (`palettegen` / `paletteuse`) |
| B7 Suluboya / B23 Karakalem | Toon + kağıt dokusu bindirme. Canvas'ın üstüne CSS `mix-blend-mode: multiply` ile SVG kağıt filtresi (C7) koy; aynı sayfada olduğu için bedava |
| B29 Sinematik | `MeshStandardMaterial` (Meshy PBR, `enable_pbr: true`), ACES ton eşleme, `RoomEnvironment` ile IBL |

**2D ve 3D'yi karıştırma:** renderer `alpha: true` ile kurulur ve `setClearColor(0x000000, 0)` verilir. Böylece 3D canvas, `film.py`'nin SVG sahnesinin **üstüne** konabilir: arka plan ve ön plan SVG katmanları olur, karakter 3D olur. Paralaks ve Ken Burns SVG tarafında kalır. 3D kameranın hareketi SVG kamerasıyla uyumlu tutulmalı.

### 5.6 Kare yakalama ve ffmpeg

`film.py`'deki `pipe_cmd` ve `audio_graph` aynen kullanılabilir. Tek fark kare kaynağı:
```python
for i in range(nframes):
    t = i / fps
    page.evaluate("t => applyFrame(t)", t)
    png = page.locator("canvas").screenshot(type="png")   # ya da evaluate ile toDataURL
    ff.stdin.write(png)
```
ffmpeg tarafı aynı: `-f image2pipe -framerate 24 -i - … -c:v libx264 -pix_fmt yuv420p -crf 18`. Önizleme için `--preview` (kontakt sayfası) ve `--strip` modlarını 3D'ye de taşı; yalnızca istenen `t` değerleri render edilir, bu da determinizm sayesinde mümkün.

### 5.7 ElevenLabs sesi ve lip-sync sınırları

- `scripts/voice.py` MP3 ve kelime zamanları üretir (bkz. `docs/elevenlabs.md`). Ses ve müzik, `film.py`'deki gibi ffmpeg'de karıştırılır ve `"loudness": -14` ile normalize edilir.
- **Sınır:** Meshy rig'i **gövde iskeletidir.** Dokümanda yüz rig'i, çene kemiği ya da konuşma blendshape'leri (viseme) geçmiyor. Remesh ve Retexture morph target'ları da siler. Yani gerçek ağız hareketli lip-sync **kutudan çıkmaz.**
- **Uygulanabilir çözümler:**
  1. **Plan seçimi:** konuşma sırasında geniş veya orta plan, ya da karakter arkası dönük. Konuşmayı kütüphanedeki jest klipleri taşır (`search=talk`, `search=gesture`, `category=DailyActions`). Ses süresine göre klip hızı (`speed`) ayarlanır.
  2. **2D ağız decal'i:** kafa kemiğine (adını `root.traverse` ile logla; GLTFLoader `:` gibi karakterleri adlardan siler, ör. `mixamorig:Head` → `mixamorigHead`) bir `Plane` mesh eklenir. Hizalama dosyasından açık ve kapalı ağız dokusu seçilir; `film.py`'nin `mouth_open_intervals` mantığı aynen kullanılır. Toon ve ligne claire stillerinde iyi görünür.
  3. **Çene ve kafa ritmi:** `Head` kemiğine ses zarfından (RMS) türetilmiş küçük bir ek rotasyon eklenir (`mixer.update`'ten sonra `bone.rotation.x += k·rms(t)`).
  4. **Ağır yol:** Blender'da shape key eklemek ya da harici bir yüz animasyon aracı. Modülün "ağır kurulum yok" hedefinin dışında kalır.
- Text to Motion prompt'u diyalog jestini tarif edebilir ("explains something with both hands, then nods"). Süresi 2–10 sn; replik süresine yakın seçilir.

### 5.8 Alternatif: Blender CLI

Blender (Windows taşınabilir zip, ~400 MB) kurulumu kabul edilirse:
```bash
blender -b -P render_glb.py -- hero-anim.glb out/frame_#### 24
```
`render_glb.py` şunları yapar: `bpy.ops.import_scene.gltf(filepath=...)`, kamera ve ışık kurar, `scene.render.engine = 'BLENDER_EEVEE_NEXT'` (4.2+; daha eski sürümlerde `'BLENDER_EEVEE'`), toon için Shader to RGB + ColorRamp, kontur için Freestyle ya da Grease Pencil Line Art kullanır, sonra `bpy.ops.render.render(animation=True)` ile PNG dizisi üretir; ardından ffmpeg. Artıları: gerçek gölge ve AO, Freestyle konturu, shape key ile lip-sync imkânı. Eksileri: büyük kurulum, render başına Blender açılışı ve Python API'sinin sürüme bağlı değişmesi. Meshy Remesh, `target_formats` içinde `blend` de üretebilir.

---

## 6. Sorun giderme

| Belirti | Neden / çözüm |
|---|---|
| `402 plan_upgrade_required` / CLI çıkış 9 | Free planda API kapalı ya da kredi bitti. Kullanıcıya söyle; Claude plan veya kredi satın almaz |
| `401` | `MESHY_API_KEY` eksik ya da yanlış; `Bearer ` öneki unutulmuş |
| `429 rate_limit_exceeded` | `Retry-After` kadar bekle. `pending_task_limit_reached` dönerse görev bitene kadar yeni görev açma (Pro: 10 eşzamanlı) |
| Rig görevi `model_not_riggable` | Poz A veya T değil, kollar gövdeye yapışık, kaide var, birden çok figür var ya da +Z'ye bakmıyor. Önce Rigging Check (1 kredi) yap. Kredi iade edilir |
| Rig `400` üçgen sınırı | >380.000 üçgen. `should_remesh:true`, `target_polycount` ≤ 30.000–300.000 ya da Remesh (5 kredi) |
| Animasyon `404 input_task_expired` | Rig 3 günü geçti. Yeniden rig gerekir (5 kredi) |
| `400 rig_type` uyuşmazlığı | Biped rig'e quadruped klip ya da tersi verilmiş. Kütüphanede `rig_type` alanına bak |
| `This animation is no longer available` | O aksiyon bu rig'de çalışmıyor; kütüphaneden başka bir ID seç |
| Retexture veya Remesh sonrası rig kayboldu | Beklenen davranış; bu işlemler rig'i siler. Sıra: doku → rig → animasyon |
| İndirme URL'si `403` / süresi dolmuş | İmzalı URL 3 günde geçersiz olur. `GET /tasks/{id}` aynı URL'yi döndürür; dosya silinmişse yeniden üretmek gerekir. Hep hemen indir |
| Text to 3D `400` `texture_model` | v2 tek çağrıda dokulu istek `texture_model` ister. `texture_prompt` ve `texture_image_url` birlikte gönderilemez |
| `art_style` etkisiz | Kaldırıldı. Stili prompt'ta ya da Retexture ile ver |
| Headless'ta siyah veya boş kare | `preserveDrawingBuffer: true` ver; `__ready` beklenmeden çekilmiş olabilir; WebGL context `null` ise bayrakları kontrol et (`--use-angle=swiftshader --enable-unsafe-swiftshader`) |
| `file://` CORS / modül yüklenmiyor | `page.route` ile sahte `http://paint.local/` kökünden servis et |
| Karakter T-pose'da donuk duruyor | Aksiyon `play()` edilmemiş, ağırlığı 0 kalmış ya da klip adı yanlış. `gltf.animations.map(c => c.name)` ile logla |
| Kareler sırasız render edilince farklı çıkıyor | `crossFadeTo`, `fadeIn` ya da `Math.random` kullanılmış. Zamanı ve ağırlığı elle hesapla, sabit tohumlu gürültü kullan |
| Karakter sahnede kayıyor veya ayaklar zemine gömülü | Klip in-place mi, root motion mı, kontrol et. `height_meters` ve `auto_size` ile ölçek; zemin `y = 0` |
| Skinned mesh klonda bozuk | `SkeletonUtils.clone` kullan |
| Yerel MCP Windows'ta açılmıyor | `cmd /c npx …` biçimi gerekir; Node 18+ |
| CLI `EEXIST` | `meshy-cli` ile `@meshy-ai/cli` birlikte kurulu; birini kaldır (kullanıcı onayıyla) |

---

## 7. Kaynaklar

- Kurulum sayfası (yalnız okundu): https://www.meshy.ai/api/mcp/install?workflow=move&variant=dance&agent=claude-code
- API v2 ana sayfa: https://docs.meshy.ai/api/v2 · dizin: https://docs.meshy.ai/llms.txt · OpenAPI: https://docs.meshy.ai/api/v2/openapi.yaml
- Text to 3D: https://docs.meshy.ai/api/v2/text-to-3d
- Image to 3D: https://docs.meshy.ai/api/v2/image-to-3d
- Retexture: https://docs.meshy.ai/api/v2/retexture
- Remesh: https://docs.meshy.ai/api/v2/remesh
- Rigging: https://docs.meshy.ai/api/v2/rigging · Rigging Check: https://docs.meshy.ai/api/v2/rigging-check
- Animation: https://docs.meshy.ai/api/v2/animation · Animasyon kütüphanesi: https://docs.meshy.ai/api/animation-library
- Text to Motion: https://docs.meshy.ai/api/v2/text-to-motion · Video to Motion: https://docs.meshy.ai/api/v2/video-to-motion
- Tasks: https://docs.meshy.ai/api/v2/tasks · Asset retention: https://docs.meshy.ai/api/v2/asset-retention
- Rate limits: https://docs.meshy.ai/api/v2/rate-limits · Errors: https://docs.meshy.ai/api/v2/errors
- Pricing: https://docs.meshy.ai/api/pricing · Plan fiyatları: https://www.meshy.ai/pricing
- Deprecations: https://docs.meshy.ai/api/deprecations · v2'ye geçiş: https://docs.meshy.ai/api/migrate-to-v2
- Authentication: https://docs.meshy.ai/api/authentication · API anahtarları: https://www.meshy.ai/developers/keys
- CLI: https://docs.meshy.ai/api/cli
- Uzak MCP: https://docs.meshy.ai/api/remote-mcp · Yerel MCP: https://docs.meshy.ai/api/local-mcp
- Meshy ajan skill'leri: https://github.com/meshy-dev/meshy-3d-agent (ör. `skills/meshy-3d-generation/references/animation.md`)
- SwiftShader ve WebGL: https://chromium.googlesource.com/chromium/src/+/da170c2267b2201954efe1c8fa5d2d89ab09f7bf/docs/gpu/swiftshader.md · https://groups.google.com/a/chromium.org/g/blink-dev/c/yhFguWS_3pM · https://discourse.threejs.org/t/swiftshader-is-going-away-what-to-do/76140
- three.js belgeleri: https://threejs.org/docs/ (AnimationMixer, GLTFLoader, MeshToonMaterial, OutlineEffect, SkeletonUtils)

---

## 8. film3d.py referansı

`scripts/film3d.py`, §5'te tarif edilen 3D film hattının çalışan hâlidir. Bir ya da daha çok GLB/GLTF karakteri (Meshy çıktısı ya da herhangi bir riglenmiş model) ve bir JSON zaman çizelgesini (`spec3d.json`) alır, H.264 MP4 üretir. Sahne three.js ile headless Chromium'da çizilir. Her kare `applyFrame(t)` ile **sıfırdan** hesaplanır. Her `AnimationAction` için `action.time` ve ağırlık elle verilir, ardından `mixer.update(0)` çağrılır; model dönüşümleri ve kamera key'lerden gelir, sonra `renderer.render()` çalışır. `requestAnimationFrame` yoktur, iç saat yoktur. Aynı kare iki kez render edilince piksel piksel aynı çıkar ve kareler sırasız render edilebilir (`--still`, `--strip`, `--workers`).

Altyazı, başlık, ses, müzik, `fade`, `grain`, `loudness` ve SVG katmanları `film.py`'nin kodu üzerinden çalışır. Alanlar ve kurallar `docs/film-yapimi.md` §4 ile aynıdır.

```
python SKILL_DIR/scripts/film3d.py spec3d.json film.mp4                  # tam render
python SKILL_DIR/scripts/film3d.py spec3d.json film --preview            # film.sheet.png + film.preview.gif
python SKILL_DIR/scripts/film3d.py spec3d.json film --strip 2.6 3.8 --strip-step 0.1   # geçişi incele
python SKILL_DIR/scripts/film3d.py spec3d.json kare.png --still 4.0      # tek kare
python SKILL_DIR/scripts/film3d.py spec3d.json film.mp4 --workers 4      # paralel tarayıcılar
python SKILL_DIR/scripts/film3d.py --list-clips meshy/kahraman/anim.glb  # GLB içindeki klipler ve kemikler
```

Çalışan örnek: `examples/film3d-demo/`. `spec3d.json` dosyası three.js örneklerindeki RobotExpressive modelini (CC0) render sırasında `https://threejs.org/...` adresinden yükler. Robot Idle → Wave → Dance → Walking kliplerini 0,5 sn'lik çapraz geçişlerle oynar, dönüp yürüyerek çıkar. Kamera yörüngede döner. Stil toon ve konturludur; başlık, iki altyazı ve -14 LUFS müzik yatağı vardır. Çıktı `demo3d.mp4` (12 sn, 1280×720, yaklaşık 1,3 MB). 4 worker ile SwiftShader'da yaklaşık 20 sn'de render edilir.

### 8.1 Mimari notları (§5'ten farklar)

- **three.js repoya konmaz ve npm ile kurulmaz.** Sayfa, import map ile sabit bir sürümü CDN'den yükler: `https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js` ve `.../examples/jsm/` (GLTFLoader, DRACOLoader, meshopt, OutlineEffect, RoomEnvironment, SkeletonUtils). Bu yüzden render sırasında ağ gerekir. Çevrimdışı çalışmak için `--three <klasör>` ile bir npm `three` paketinin açılmış klasörü verilebilir (`build/three.module.js` içermeli). Sonuç CDN'den yüklenenle piksel piksel aynıdır.
- **Yerel dosyalar** sahte `http://paint-ai.local/` kökünden Playwright `page.route` ile servis edilir. Bu yüzden `file://` CORS sorunu yoktur ve port açılmaz. `.gltf` dosyasının göreli `.bin` ve doku yolları da çalışır. `http(s)` URL'leri de aynı kökten vekil (proxy) üzerinden indirilir ve süreç içinde önbelleğe alınır. Meshy'nin imzalı `assets.meshy.ai` URL'leri doğrudan verilebilir, ama 3 günde geçersiz olurlar (§3.9). Dosyayı indirip yerel yol vermek daha güvenlidir.
- **WebGL:** önce Chromium varsayılan bayraklarla açılır ve sayfada bir WebGL bağlamı denenir. Bağlam yoksa `--use-angle=swiftshader --enable-unsafe-swiftshader` ile yeniden denenir. Kullanılan renderer adı loglanır, ör. `ANGLE (Google, Vulkan 1.3.0 (SwiftShader Device ...))`. `--gl swiftshader|gpu|default` ile mod sabitlenebilir. `--workers` kullanıldığında bütün worker'lar ana sürecin bulduğu modu kullanır, çünkü farklı modlar küçük piksel farkları verebilir.
- **Yükleme:** three.js, bütün modeller, dokular ve shader'lar hazır olmadan kare 0 çekilmez (`window.__ready3d`). Bir model yüklenemezse, klip adı bulunamazsa, kemik adı yanlışsa, bir easing adı bilinmiyorsa ya da sayfada bir JS hatası olursa render **açık bir mesajla durur**. Mesaj mevcut klip ve kemik adlarını da listeler. Varsayılan bekleme süresi 180 sn'dir (`--timeout`).
- **Katman sırası** (arkadan öne): `#stage` arka planı (renk ya da gradyan) → `backgroundSvg` → 3D canvas (şeffaf) → `overlaySvg` → altyazı → başlık → fade perdesi.

### 8.2 CLI seçenekleri

| Seçenek | Açıklama |
|---|---|
| `spec out` | Spec JSON ve çıktı. Çıktı `.mp4` olur; şeffaf arka planda `.webm` (VP9 + alfa) ya da `.mov` (ProRes 4444) da olabilir. `--still` ile `.png`, `--preview` ve `--strip` ile taban adı verilir. |
| `--list-clips MODEL` | GLB/GLTF (yol ya da URL) içindeki animasyon kliplerini, sürelerini, kanal türlerini, morph target olup olmadığını ve kemik adlarını three.js'in kullandığı biçimde yazar. Spec gerekmez. |
| `--preview` | `<out>.sheet.png` (1–2 sn'de bir kare, zaman damgalı) ve `<out>.preview.gif`. `--every`, `--gif-fps` (0 = GIF yok). |
| `--strip T0 T1` | `<out>.strip.png`: T0–T1 arasında `--strip-step` (0,2 sn) aralıkla kareler. Klip geçişlerini incelemek için. |
| `--still T` | Tek kare PNG. Şeffaf arka planda alfa kanallı olur. |
| `--scale` | Çözünürlük çarpanı (0,5 hızlı taslak). |
| `--fps`, `--crf`, `--grain`, `--loudness` | Spec'teki değerleri ezer (film.py ile aynı). |
| `--frame-format jpeg\|png` | ffmpeg'e borulanan kare biçimi (varsayılan jpeg, daha hızlı). |
| `--workers N` | N paralel tarayıcı. Her biri kare aralığını ayrı segmente kodlar; segmentler yeniden kodlanmadan birleştirilir, ses en sonda eklenir. |
| `--no-audio`, `--no-check` | Sesi yok say / siyah kare kontrolünü atla. |
| `--browser auto\|chromium\|chrome\|msedge` | Tarayıcı seçimi (film.py ile aynı). |
| `--gl auto\|default\|gpu\|swiftshader` | WebGL arka ucu. `auto`: varsayılan, olmazsa SwiftShader. |
| `--three URL_VEYA_KLASÖR` | three.js paket kökü (varsayılan `https://cdn.jsdelivr.net/npm/three@0.170.0/`). |
| `--timeout SN` | three.js ve modellerin yüklenmesi için bekleme süresi (180). |
| `--dump` | Normalize edilmiş spec'i yazdırır, render etmez. |

### 8.3 Üst düzey alanlar

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `fps` | 24 | Kare hızı. |
| `duration` | — | **Zorunlu.** Saniye cinsinden film süresi; üst sınır yok. |
| `size` | `[1280, 720]` | Çift sayılar. |
| `background` | ortam ön ayarının arka planı | `"#203040"` (renk), `{"gradient": ["#üst", "#alt", ...], "angle": 180}`, `{"radial": [...], "at": "center"}`, CSS gradyan dizesi ya da `"transparent"`. Şeffaf arka planla `.webm`/`.mov` alfa videosu ya da alfa PNG elde edilir. MP4'te alfa yoktur; o durumda görüntü siyah üzerine konur ve uyarı verilir. |
| `environment` (eş: `lighting`) | `"studio"` | Işık ön ayarı: `studio`, `sunset`, `night`, `toon` (bkz. §8.6). |
| `lights` | — | Ön ayara **eklenen** ışıklar (bkz. §8.6). |
| `models` | `[]` | Bkz. §8.4. |
| `camera` | otomatik | Bkz. §8.5. Verilmezse kamera ilk modeli önden kadraja alır. |
| `style` | — | Bkz. §8.7. |
| `ground` | `{"type": "shadow"}` | Bkz. §8.8. `false` zemin yok demektir. |
| `fog` | yok | Bkz. §8.8. |
| `backgroundSvg`, `overlaySvg` | — | 3D'nin arkasına ve önüne konan paint-ai SVG katmanları (bkz. §8.9). |
| `subtitles`, `subtitleStyle`, `titles`, `audio`, `music`, `lipsync`, `fade`, `crf`, `grain`, `loudness`, `defaultEase` | — | `film.py` ile **birebir aynı** (`docs/film-yapimi.md` §4.1, §4.8–4.11). üst düzey `lipsync` SVG katmanlarındaki ağızları sürer; 3D yüz için model içindeki `lipsync` kullanılır (§8.4). `grain`, `style.grain` olarak da yazılabilir. |
| `letterbox` | yok | Sinemaskop çubukları: `2.39`, `"2.39:1"` ya da `{"ratio": 2.39, "color": "#000"}`. Çubuklar karenin içine çizilir, altyazı alt çubuğun hemen üstüne çıkar, `shot` kadrajları çubukların arasındaki alana göre hesaplanır. |
| `comment`, `notes`, `title` | — | Serbest not alanları. |

Bilinmeyen alanlar, film.py'de olduğu gibi **uyarı** verir.

### 8.4 `models[]`, `clips[]` ve model `tracks`

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `id` | `model0`… | Benzersiz ad. Kamera hedeflerinde kullanılır. |
| `file` | — | GLB/GLTF yolu (spec dosyasına göre) ya da `http(s)` URL. Aynı dosya birden çok modelde kullanılırsa bir kez yüklenir ve `SkeletonUtils.clone` ile kopyalanır. |
| `position`, `rotation`, `scale` | `[0,0,0]`, `[0,0,0]`, `1` | Dünya konumu, derece cinsinden Euler XYZ dönüşü, sayı ya da `[x,y,z]` ölçek. glTF karakterleri +Z'ye bakar; kamera +Z tarafındaysa karakter kameraya bakar. |
| `lipsync` | yok | 3D yüz dudak senkronu (morph target ya da çene kemiği): `{"alignment": "ses/l01.json", "t": 1.5, "preset": "arkit"}` (ARKit adları: `jawOpen`, `mouthFunnel`, `mouthPucker`...), `"preset": "oculus"` (`viseme_aa`, `viseme_PP`...), kendi eşlemen `"morphs": {"A": {"Surprised": 1}, "O": {...}}` (preset'in üstüne yazar; eksik viseme'ler 2D setteki gibi geri düşer) ya da morph yoksa çene/kafa kemiği: `{"alignment": ..., "jaw": "Jaw", "jawAxis": "x", "jawDeg": 18}` (açıklık A 1, O 0.75, E 0.55, I 0.35, MBP 0). Zamanlama 2D ile aynıdır (ikişer kare, öncelik, 1 kare önden); şekiller arası ~60 ms karışır ve klibin pozunun üstüne eklenir. Modelde hiçbir morph adı yoksa hata, modeldeki morph adlarını listeler. Morph adları esnek eşlenir: büyük/küçük harf, `mouthSmileLeft` = `mouthSmile_L` = `mouthSmileL`, `blendShape1.jawOpen` gibi önekler. KTX2/Basis sıkıştırmalı dokular (ARKit yüz taramaları) yüklenir. Gerçek ARKit yüzüyle (three.js `facecap.glb`) denendi: `examples/film3d-demo/spec3d-arkit.json`. Kendi eşlemende M/B/P için `mouthClose` kullanma: ARKit'te o şekil yalnız `jawOpen` ile birlikte geçerlidir, çene kapalıyken dudakları şişirir; `mouthPress` + az `mouthRoll` kullan. |
| `framing` | `auto` | Otomatik kadraj tablosu: `body` (tam boy), `bust`, `head`. `auto` kemiksiz, küp kutulu modeli kafa sayar; bkz. §8.5. |
| `fit` | yok | Meshy ve diğer yapay zekâ modellerini normalize eder: `1.75` (metre cinsinden hedef boy) ya da `{"height": 1.75, "ground": true, "center": true}`. Model bağlama pozundaki kutusuna göre ölçeklenir, ayakları y=0'a oturur, pivotu x/z'de ortalanır. Rastgele ölçek ve kayık pivotla gelen modellerde ilk iş budur. Gerçek boylar: insan 1.7–1.8, çocuk 1.1–1.3, kedi 0.25–0.3, at 1.6 (omuz), araba 1.5. `scale` bunun üstüne çarpılır. Sonuç günlükte `fit robot: 3.10x4.46x2.69 -> x0.403` olarak yazılır. |
| `clips` | `[]` | Animasyon segmentleri (aşağıda). Klip adı yerine dizge de yazılabilir: `"clips": ["Idle"]` (tüm film boyunca döngü). |
| `tracks` | — | Key listesi: `{"t", "position"/"pos", "rotation"/"rot", "scale", "ease", "hold"}`. Kurallar film.py ile aynıdır: her özellik ayrı kanaldır ve bir key'in `ease` değeri o key'e varan segmenti şekillendirir. Easing adları film.py'deki gibidir (`docs/film-yapimi.md` §2). |
| `inPlace` | `false` | `true` (ya da `"xz"`, `"xyz"`) verilirse kök kemiğin yatay yer değiştirmesi (root motion) dondurulur. Karakter yerinde yürür, yolu `tracks.position` belirler. Klip bazında da verilebilir. |
| `shading` | `style.shading` | Model bazında `standard`, `toon` ya da `flat`. |
| `outline` | `style.outline` | Model bazında `true`/`false` ya da `{thickness, color, alpha}`. |
| `castShadow`, `receiveShadow` | `true`, `false` | Gölge ayarları. |
| `materials` | `{}` | GLB materyallerini adla yeniden boyar: `{"Main": {"color": "#d42a35", "emissive": "#2a0004"}, "*": "#888"}`. Alanlar: `color`, `emissive`, `emissiveIntensity`, `metalness`, `roughness`, `opacity`, `keepMap` (doku haritasını koru; varsayılan `color` verilince doku kaldırılır). Materyal adları `--list-clips` çıktısında. `"*"` adı geçmeyen tüm materyaller. |
| `bob` | — | Modelin y konumuna sinüs zıplaması: `[{"t0": 2, "t1": 9, "amp": 0.02, "period": 0.55, "phase": 0, "fade": 0.3}]`. Klipsiz yürüyüşte her adımda gövdenin inip kalkması (yürüme ≈ 0.018 × boy/1.8, koşu ≈ 0.045; period = adım süresi). |
| `show` (ya da `t0`/`t1`) | tüm film | `[t0, t1]`: model yalnız bu aralıkta görünür. |
| `pose` | — | Kemik dönüşleri (kemik uzayında, derece): `[{"bone": "mixamorigHead", "rot": [25, 0, 0], "t0": 12, "t1": 18, "fade": 0.8, "ease": "easeInOutSine", "weight": 1}]`. Yüz kemiği olmayan Meshy karakterinde duygu bedenle verilir: baş eğme (x +20–30), başka yöne bakma (y ±25), omuz düşürme. `fade` (ya da `fadeIn`/`fadeOut`) giriş-çıkış süresidir. Kemik adları `--list-clips` çıktısında. Ek alanlar: `keys` (zamanla değişen dönüş: `[{"t": 12, "rot": [0,0,0]}, {"t": 13, "rot": [40,0,0], "ease": "easeOutSine"}]`, `rot` yerine geçer), `wave` (`{"amp": [14,0,0], "period": 1.7, "phase": 0}`: `rot`'un üstüne sinüs salınımı; kazma, kürek, sallanma döngüsü), `mode` (`"add"` varsayılan: klibin üstüne eklenir; `"set"`: kemik bağlama pozu · `rot` olur ve klibi o kemikte ezer; oturma, diz çökme gibi klibin bacakları hiç tutmaması gereken pozlar için); kollar için her zaman `"set"` kullan, bkz. §8.13), `cycle` (`{"period": 1.1, "phase": 0, "keys": [[0, [-25,0,0]], [0.55, [14,0,0]], ...]}`: faz 0–1 arası key'ler, Catmull-Rom ile döngüsel; yürüme, koşma gibi tekrar eden hareketi klipsiz kurmak için; `rot`'un üstüne eklenir). Klip kütüphanesinde sahneye uyan hareket yoksa (oturmak, kazma sallamak, kitap okumak, yaka düzeltmek) klip yerine bunlarla poz kur: bkz. §8.13. |
| `attach` | — | Prop'u (kitap, çapa, defter) başka bir modelin kemiğine bağlar: `{"to": "papaz-3", "bone": "mixamorigLeftHand", "offset": [0, 0.08, 0.05], "rot": [0, 0, 90]}`. `offset` ve `rot` kemik uzayında (metre, derece). Kemiğin ölçeği yok sayılır, prop kendi boyunda kalır. Prop'un `show` aralığı sahibinin aralığına eşit olmalı. |

**`clips[]` segmenti:**

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `name` (eş: `clip`) | — | GLB'deki klip adı. Önce tam eşleşme aranır, sonra büyük/küçük harf duyarsız eşleşme, sonra alt çizgi ve boşluk farkını yok sayan eşleşme, sonra `Armature\|Walking` biçimindeki adların `\|` ile ayrılmış parçaları. `"#3"` klibi sırasıyla seçer. Bulunamazsa dosyadaki klipler listelenir. |
| `t0`, `t1` (eş: `start`, `end`) | `0`, film sonu | Segmentin film zamanındaki aralığı. Ağırlık bu aralığın dışında 0'dır. |
| `from` | `0` | Klibin içindeki başlangıç noktası (sn). |
| `speed` | `1` | Hız çarpanı. Klip zamanı `from + (t − t0) · speed` olur. |
| `loop` | `true` | `false` olursa klip son pozunda durur (`t1`'e kadar tutar). |
| `fadeIn`, `fadeOut` (ya da ikisi birden `fade`) | `0` | Ağırlık, `[t0, t0+fadeIn]` aralığında 0'dan 1'e çıkar, `[t1−fadeOut, t1]` aralığında 1'den 0'a iner. **Çapraz geçiş:** A klibinin `t1`'i ile B klibinin `t0`'ı arasında `fade` kadar örtüşme bırak (A: `t1: 3.4, fadeOut: 0.5`; B: `t0: 2.9, fadeIn: 0.5`). Doğrusal ağırlıkların toplamı 1 olur. |
| `fadeEase` | `"linear"` | Fade eğrisi (easing adı). |
| `weight` | `1` | Tepe ağırlık. Örtüşen klipler three.js'te ağırlıklarına göre ortalanır. |
| `inPlace` | modelin değeri | Bkz. yukarı. |

Bir modelin klipleri olduğu hâlde hiçbir klibin kapsamadığı bir aralık varsa uyarı verilir, çünkü o anda bind/T-pose görünür.

### 8.5 `camera`

Liste olarak yazılırsa key listesidir. Nesne olarak yazılırsa:

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `keys` | — | `{"t", "position"/"pos", "target"/"lookAt", "fov", "lens", "roll", "orthoHeight", "ease", "hold"}`. Her özellik ayrı kanaldır; `ease` key'e varan segmenti şekillendirir. Bir kanalın ilk key'inden önceki zamanlarda o key'in değeri geçerlidir: `fov`/`roll`'u yalnız sondaki bir key'de verirsen baştan beri uygulanır. Key'de `shot` da kullanılabilir (aşağıda). |
| `fov` | 35 | Dikey görüş açısı (perspektif). |
| `lens` | — | `fov` yerine odak uzaklığı (mm, 36×24 tam kare): fov = 2·atan(24 / 2f). 24 mm geniş ve dramatik, 35 mm anlatı, 50 mm doğal, 85 mm portre ve yakın plan, 135 mm sıkıştırılmış arka plan. Key içinde de yazılabilir (`"lens": 85`). |
| `projection` | `"perspective"` | `"orthographic"`: minyatür, Karagöz ve izometrik görünüm. Kadrajın dünya birimindeki yüksekliği `orthoHeight` ile verilir; key'lerle canlandırılabilir. |
| `near`, `far` | 0,05, 500 | Kırpma düzlemleri. |
| `orbit` | — | Nesne ya da liste: `{"center", "radius", "radiusEnd", "height", "heightEnd", "startDeg", "endDeg", "t0", "t1", "ease": "linear", "target", "fov"}`. Kamera konumu `center + [R·sin θ, h, R·cos θ]` formülüyle bulunur. θ=0 kamerayı +Z'ye, yani karakterin önüne koyar. `center` verilmezse ilk modelin gövde ortası kullanılır, `radius` verilmezse model kadraja sığacak şekilde hesaplanır. Orbit, aralığı içinde key'leri ezer. Hiç key yoksa aralığın dışında en yakın orbitin uç pozunda kalır. `radiusEnd` ile yaklaşma (dolly), `heightEnd` ile vinç hareketi eklenir. |
| `shake` | — | Nesne ya da liste: `{"t0", "t1", "amp": 0.03, "freq": 1.5, "roll": 0.4, "ramp": 0.3, "seed"}`. Sabit formüllü sinüs toplamıdır, `Math.random` kullanılmaz; deterministiktir. `amp` dünya birimiyle verilir, `roll` dereceyle. |
| `viewFrame` + key'de `view` | — | Lens kaydırma (three.js `setViewOffset`): `"viewFrame": [1920, 1080]` tam kareyi tanımlar, key'deki `"view": [x, y, w, h]` o karenin hangi dikdörtgeninin ekrana geleceğini söyler; key'ler arasında doğrusal karışır. Kamera yerinden ve açısından oynamadan kırpma, pan ve zoom yapar. Fotoğraf plakası üstünde ayakların zemine yapışık kalmasının yolu budur: bkz. §8.13. |

**Otomatik kadraj (`shot`):** konum yazmak yerine plan ölçeği ver: `{"t": 4, "shot": "medium", "subject": "robot", "angle": "low", "azimuth": 30, "lens": 50, "dutch": 0}`. Kamera öznenin kutusundan hesaplanır ve özne yürürse onu izler.
- `shot`: `establishing` (görünen yükseklik = 6 × özne boyu), `wide` (2.2×), `full` (1.25×, baştan ayağa), `medium-full`/`cowboy` (0.85×, dizden yukarı), `medium` (0.62×, belden yukarı), `medium-close` (0.42×, göğüsten yukarı), `close` (0.26×, baş ve omuz), `extreme-close` (0.12×, gözler). `establishing`, `wide`, `full` özneyi ortalar; diğerleri başın üstünde %8 boşluk bırakır.
- Mesafe: d = (görünen yükseklik / 2) / tan(fov / 2). Dikey karede özne genişliği de sığdırılır; `letterbox` varsa hesap çubukların arasındaki alana göre yapılır.
- `angle`: `eye` 0°, `low` −15° (kahraman, güç), `worm` −40°, `high` +25° (küçültme, yalnızlık), `bird` +70°, `overhead` 89° ya da sayı (derece). Kamera zeminin altına inmez.
- `azimuth`: modelin önüne göre derece (0 = tam önden, 30–45 = üç çeyrek, 90 = profil); modelin `rotation` y değeri hesaba katılır. `dutch`: roll (derece). `subject` verilmezse ilk model.
- Ölçekler tam boy bir özneye göredir; kafa ve büst modelleri kendi tablosunu kullanır:
- **Kafa ve büst modelleri (`framing`):** model alanı `framing`: `auto` (varsayılan), `body`, `bust`, `head`. `auto`'da kalça/omurga/bacak kemiği olan model `body`; kemiksiz ve kutusu kabaca küp olan (en kısa kenar ≥ 0,55 × en uzun) model `head` sayılır; sonuç logda `framing <id>: head (auto)` diye yazar. Büst (göğüsten yukarı heykel, kemiksiz büst taraması) kendiliğinden algılanmaz, `"framing": "bust"` yaz. `head` tablosu (görünen yükseklik × kafa boyu): `establishing` 8, `wide` 3, `full` 1,4 (kafa ortada, payla), `medium-full` 1,25, `medium` 1,1, `medium-close` 0,85, `close` 0,62 (alın kesilir, gözden çeneye), `extreme-close` 0,34 (gözler). `bust` tablosu: `full` 1,3, `medium` 1,0, `medium-close` 0,8, `close` 0,55 (yüz), `extreme-close` 0,2 (gözler).
- **`focus`:** shot key'inde bakılacak bölge: `eyes`, `mouth` ya da `center`. Konuşan yüzde `{"shot": "close", "focus": "mouth"}` dudak senkronunu ortalar. Oranlar kutudan tahmin edilir (kafada göz %51, ağız %17 yükseklik); gerçek değer modele göre kayarsa `target: "yuz:Head"` gibi kemik ya da açık `[x,y,z]` ver.
- Shot key'i kameranın tamamını belirtir: kendi `fov`'unu ve `roll`'unu (dutch yoksa 0) açıkça yazar. Plan değiştirmek için iki shot key'i arasına kısa bir aralık koy (kesme için 0.05 sn, kamera hareketi için 1–3 sn).

**Hedef ve merkez referansları:** `[x,y,z]`; `"robot"` (modelin o anki gövde ortası); `"robot:Head"` (kemiğin o anki dünya konumu; yakın planda baş takibi); ya da `{"model": "robot", "bone": "Head", "offset": [0, 0.1, 0]}`. Kemik adları `--list-clips` çıktısında ya da hata mesajında listelenir. GLTFLoader adlardaki `: . / [ ]` karakterlerini siler; örneğin `mixamorig:Head` `mixamorigHead` olur. Aynı adı taşıyan iki düğümden ikincisine `_1` eklenir.

### 8.6 Ortam ön ayarları ve `lights`

| `environment` | Arka plan | Işıklar | IBL (RoomEnvironment) | Ton eşleme |
|---|---|---|---|---|
| `studio` | gri-lacivert gradyan | hemisfer 0,7 + key 2,6 (gölgeli) + fill 0,6 + rim 1,8 | 0,5 | ACES |
| `sunset` | mor → pembe → turuncu gradyan | sıcak hemisfer + alçak turuncu key 3,0 (gölgeli) + mavi rim | 0,35 | ACES |
| `night` | koyu lacivert gradyan | soğuk hemisfer 0,35 + ay ışığı 1,4 (gölgeli) + mavi rim 2,2 | 0,15 | ACES, pozlama 0,95 |
| `toon` | kâğıt rengi `#f3ead8` | hemisfer 1,1 + key 2,2 (gölgeli) | yok | yok (`none`) |

Ön ayar ışıklarının yönü `dir` ile verilir. Bu ışıklar sahne merkezinin etrafına, sahne boyutuyla ölçeklenen bir mesafeye konur; böylece 30 cm'lik bir kedi de 5 m'lik bir robot da aynı ön ayarla aydınlanır. Gölge kutusu da sahneye (yürüme yolu dahil) göre ayarlanır. **Ek ışık:** `{"type": "directional|point|spot|hemisphere|ambient", "color", "intensity", "position" ya da "dir", "target", "castShadow", "groundColor", "distance", "decay", "angle", "penumbra"}`. Yalnız ilk gölgeli ışık gölge düşürür.

### 8.7 `style`

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `shading` | `standard` (`toon` ortamında `toon`) | `standard`: GLB'nin kendi PBR materyalleri. `toon`: `MeshToonMaterial` ile rampa (doku, renk ve normal map korunur). `flat` / `unlit`: `MeshBasicMaterial`, ışıksız düz renk (ligne claire, Karagöz silueti). |
| `toonSteps` / `toonRamp` | 3 / — | Toon ton sayısı ya da elle verilen rampa (0–255 değerleri, ör. `[70, 160, 255]`). |
| `outline` | toon'da `true`, diğerlerinde `false` | `true`/`false` ya da `{"thickness": 0.004, "color": "#1a1410", "alpha": 1}`. OutlineEffect (inverted hull) kullanılır ve skinned mesh'lerde de çalışır. Zemin ve ızgara kontur almaz. |
| `toneMapping` | ortama göre (toon/flat'te `none`) | `none`, `linear`, `reinhard`, `cineon`, `aces`, `agx`, `neutral`. |
| `exposure` | ortama göre | Ton eşleme pozlaması. `none` ile ışık kazancı gibi çalışır. |
| `palette` | — | 2–32 renklik liste. Son görüntü bu paletteki en yakın renge indirgenir (post-process shader). Minyatür ve poster gibi kısıtlı palet stilleri için kullanılır. `paletteMix` (0–1, varsayılan 1) etkinin gücünü ayarlar. |
| `saturation`, `contrast`, `brightness` | — | 3D canvas'a CSS filtresi olarak uygulanır (1 = değişmez). |
| `grain` | 0 | ffmpeg film greni (film.py ile aynı). |
| `shadows` | zemin varsa `true` | Gölgeleri tamamen kapatmak için `false`. |
| `bloom` | yok | Parlak alanlardan ışık taşması (UnrealBloomPass): sayı (güç) ya da `{"strength": 0.6, "radius": 0.4, "threshold": 0.85}`. Neon, ateş, büyü, gün batımı için 0.2–0.6. Eşiği düşürmek bütün sahneyi sütlü yapar; 0.8 altına inme. Arka plan ve SVG katmanları korunur. |
| `vignette` | 0 | Köşe karartma (0–1). 0.3–0.6 bakışı merkeze toplar. `bloom` ve `vignette`, `palette` ile birlikte kullanılamaz. |

### 8.8 `ground` ve `fog`

- `ground`: `{"type": "shadow|solid|none", "color", "radius", "y": 0, "shadowOpacity": 0.35, "shadowArea", "grid"}`. `shadow` yalnız gölgeyi çizen şeffaf bir gölge yakalayıcıdır (`ShadowMaterial`). Gradyan arka planda, SVG arka planında ve şeffaf çıktıda karakteri yere oturtur. `color` verilirse varsayılan tip `solid` olur. Bu durumda zemin toon stilde toon, diğer stillerde mat bir disk olur. `radius` verilmezse sahnenin 8 katı alınır. Disk kenarını gizlemek için sis kullanılır. `grid`: `true` ya da `{"size": 20, "divisions": 20, "color", "color2", "opacity": 0.5}`.
- `fog`: `{"color", "near": 10, "far": 60}` (doğrusal) ya da `{"color", "density": 0.03}` (üstel). `color` verilmezse arka plan renginin son tonu kullanılır. Sis arka planı değil, sahnedeki nesneleri etkiler.

### 8.9 `backgroundSvg` ve `overlaySvg`: 2D minyatür ile 3D karakteri karıştırma

Her biri bir SVG yolu (`"arka.svg"`), bir nesne ya da nesne listesi olabilir. Nesne bir film.py planı gibi yazılır: `{"svg", "camera", "tracks", "loops", "switches", "parallax", "fit", "lipsync", "subtitles", "audio"}` ve ek olarak `"opacity"` ile `"blend"` (CSS `mix-blend-mode`, ör. kâğıt dokusu için `multiply`). Katman bütün film boyunca görünür. Zamanı filmin saatidir. SVG içindeki katmanlar film.py'deki gibi canlandırılır: Ken Burns, paralaks, göz kırpma, `lipsync` ile ağız. 3D canvas şeffaftır, bu yüzden karakter SVG manzaranın içinde durur. `ground: {"type": "shadow"}` ile gölgesi SVG zemine düşer. 3D kameranın hareketiyle SVG kamerasının hareketini uyumlu tut (ör. ikisinde de yavaş bir yaklaşma). Ufuk çizgisi ile 3D kameranın yüksekliğinin birbirine yakın olmasına dikkat et.

```json
"backgroundSvg": {"svg": "../film-demo/scene.svg", "camera": [{"t": 0, "view": [0,0,1280,720]}, {"t": 6, "view": [100,80,1000]}]},
"overlaySvg": {"svg": "kagit-doku.svg", "blend": "multiply", "opacity": 0.8},
"ground": {"type": "shadow"}
```

**Fotoğraf plakası + 3D karakter (gerçekçi arka plan).** Arka plan bir fotoğraf ya da üretilmiş görsel olabilir: SVG'de `<g id="p-koy"><image href="../plates/koy.jpg" width="1920" height="1080"/></g>`. Göreli `href` render'da gömülür. Birden çok plakayı aynı SVG'de grup olarak tut, `tracks` ile opaklıklarını değiştirerek kes ya da çapraz geçiş yap. Grubun SVG'deki özgün opaklığı key ile **çarpılır**, bu yüzden SVG'de `opacity="0"` yazma; ilk key'i 0 ver. Uyum kuralları:
- Plakanın göz hizası ufuk çizgisini (px) not et. 3D kamerayı ona göre eğ: kadraj merkezi ile ufuk arasındaki fark `pitch = atan(fark/(h/2) · 12/lens)` verir. Yatay kamera ufku kadraj ortasına koyar.
- Lens ile plaka zoom'unu bağla: tam genişlik plaka 24 mm sayılırsa, L mm'lik çekimde SVG görünümü `1920·24/L` genişliğindedir. Push-in'de ikisi birlikte değişir; pan'de plaka `tan(Δyaw)/tan(hfov/2) · w/2` kadar kayar.
- Yüksekten çekilmiş manzarada (vadi, şehir silueti) karakterleri uzağa koyma: ufka yakın durur, "havada" görünür. Ya 3D kamerayı yükselt (4–6 m) ya da karakterleri ön plandaki zemine al.
- `ground: {"type": "shadow"}` ile gölge fotoğrafın zeminine düşer; gece ve ikindi için `overlaySvg` içinde `blend: "multiply"` ile tam kare renk perdesi (ör. `#3a4f86`, opaklık 0.9) hem plakayı hem karakteri birlikte boyar.
- Yerel ışık (ateş, fener) gereken seti dünyada ayrı bir yere koy (ör. x=12) ve `distance` sınırlı bir `point` ışığı oraya yerleştir; diğer sahneler etkilenmez.
- Meshy idle kliplerinin bazıları gerinme ya da kol açma içerir. Kalabalıkta kullanmadan önce `--strip 0 12 --strip-step 0.5` ile bak.
- GPU varsa `--gl gpu` SwiftShader'dan çok daha hızlıdır; bunu render logundaki `WebGL:` satırından kontrol et.

### 8.10 Meshy çıktısıyla örnek

Senaryo: §4'teki iş akışıyla bir yeniçeri üretildi, riglendi ve animasyon görevine `action_ids` ile üç aksiyon verildi. **ID'leri ve key'leri her seferinde kütüphaneden çek** (§3.8). Burada kullanılan `Big_Wave_Hello` (28) dokümandaki örnektir. Diğer klip adlarını `--list-clips` çıktısından al.

1. `animation_glb_url` hemen indirilir, ör. `meshy-models/yeniceri/animation_glb.glb`; görev id'leri ve harcanan kredi aynı klasördeki `meshy-state.json`'a yazılır. Rigging'in bedava `walking_glb_url` dosyası da indirilebilir. Bu ayrı bir dosyadır ve içindeki klibin adı `Walking`'dir.
2. Klip adlarına bakılır (örnek çıktı):
   ```
   python SKILL_DIR/scripts/film3d.py --list-clips meshy-models/yeniceri/animation_glb.glb
     animation clips (3):
       #0   Idle ...            #1   Big_Wave_Hello ...            #2   Walking ...
     skin #0: 24 joints ...: Hips, Spine, ..., Head, ...
   ```
   Klipler `action_ids` sırasıyla dizilir ve `key` ile adlandırılır. Harf, rakam ve `_` dışındaki karakterler `_` olur.
3. Spec (`yeniceri/spec3d.json`). Seslendirme `scripts/voice.py` ile üretilir (`l01.mp3` + `l01.json`). Altyazı hizalama dosyasından gelir. Konuşma sırasında el sallama klibi oynar ve kamera orta plana yaklaşıp başı takip eder:
   ```json
   {
     "fps": 24, "duration": 14, "size": [1280, 720],
     "environment": "sunset",
     "style": {"shading": "toon", "toonSteps": 3, "outline": {"thickness": 0.004, "color": "#2a1a10"},
               "palette": ["#1d1a2b", "#5b2a3a", "#b8452f", "#e0a24a", "#f3e3c3", "#2f5d62"], "paletteMix": 0.6},
     "backgroundSvg": {"svg": "meydan.svg", "camera": [{"t": 0, "view": [0,0,1280,720]}, {"t": 14, "view": [80,60,1100]}]},
     "ground": {"type": "shadow", "shadowOpacity": 0.4},
     "models": [{
       "id": "yeniceri", "file": "../meshy-models/yeniceri/animation_glb.glb", "inPlace": true,
       "rotation": [0, 20, 0],
       "clips": [
         {"name": "Idle",           "t0": 0,   "t1": 4.4},
         {"name": "Big_Wave_Hello", "t0": 3.9, "t1": 8.6, "fadeIn": 0.5, "fadeOut": 0.5},
         {"name": "Idle",           "t0": 8.1, "t1": 9.6, "fadeIn": 0.5, "fadeOut": 0.5},
         {"name": "Walking",        "t0": 9.1, "t1": 14,  "fadeIn": 0.5}
       ],
       "tracks": [
         {"t": 9.1, "rotation": [0, 20, 0]}, {"t": 9.8, "rotation": [0, 90, 0], "ease": "easeInOutSine"},
         {"t": 9.4, "position": [0, 0, 0]},  {"t": 14,  "position": [4.2, 0, 0], "ease": "linear"}
       ]
     }],
     "camera": {
       "fov": 35,
       "keys": [
         {"t": 0,   "position": [0.5, 1.4, 6.5], "target": "yeniceri", "fov": 35},
         {"t": 4,   "position": [0.3, 1.6, 2.8], "target": "yeniceri:Head", "fov": 28, "ease": "easeInOutSine"},
         {"t": 8.6, "position": [0.3, 1.6, 2.8], "target": "yeniceri:Head", "fov": 28},
         {"t": 10,  "position": [-1.5, 1.5, 7], "target": [1.5, 1.0, 0], "fov": 35, "ease": "easeInOutCubic"}
       ],
       "shake": {"t0": 9.1, "t1": 14, "amp": 0.01, "freq": 1.2}
     },
     "audio": [{"file": "ses/l01.mp3", "t": 4.2}],
     "subtitles": [{"from": "ses/l01.json", "t": 4.2, "speaker": "Yeniçeri"}],
     "music": {"file": "ses/muzik.mp3", "volume": 0.22},
     "titles": [{"t0": 0.4, "t1": 4.4, "text": "Meydanda", "sub": "paint-ai × Meshy", "pos": "top"}],
     "fade": {"in": 0.6, "out": 1.0}, "loudness": -14, "crf": 22
   }
   ```
4. Kontrol: önce `--preview`, sonra çapraz geçişleri `--strip 3.6 4.6 --strip-step 0.1` ve `--strip 8.8 10.2` ile incele (ayak kayması, T-pose sıçraması, klibin yanlış yerden başlaması). Gerekirse `from`, `speed` ve `fade` ayarlanır. Ardından `--workers 4` ile tam render alınır.
5. Yürüme klibi root motion içeriyorsa (karakter kendi kendine ilerliyorsa) ya `inPlace: true` ile dondurulur ve yol `tracks.position` ile verilir, ya da `inPlace` kapalı bırakılıp `tracks` ile yalnız yön verilir. Ayak kaymasını önlemek için `tracks.position` hızı (m/sn), adım uzunluğunun klip süresine bölümüne yakın olmalıdır; `--strip` ile kontrol edilir.

### 8.11 Sınırlar

- **3D dudak senkronu yalnız morph target ya da çene kemiği olan modelde:** Meshy rig'i yüz kemiği ya da viseme içermez (§5.7); orada plan seçimi, jest klipleri ya da 2D `overlaySvg` ağız kullanılır. Üst düzey `lipsync` SVG katmanlarındaki 2D ağızları, model içindeki `lipsync` ise 3D yüzü sürer (§8.4).
- **Ağ gerekir:** three.js CDN'den yüklenir (çevrimdışı için `--three <klasör>`). URL modeller her render'da (her worker için ayrı) yeniden indirilir.
- **Piksel tutarlılığı aynı makine ve aynı mod içindir.** Aynı spec, aynı tarayıcı ve aynı `--gl` modu ile kareler birebir aynıdır. GPU, SwiftShader ve farklı Chromium sürümleri arasında küçük piksel farkları olabilir.
- Gölge, tek bir yönlü ışığın PCF-soft gölgesidir; AO, yansıma, DoF ve hareket bulanıklığı yoktur (bloom ve vinyet `style` ile var). Ağır sinematik görünüm için §5.8 (Blender) kullanılır.
- Morph target'lı klipler (ör. RobotExpressive yüz ifadeleri) oynar. Morph ağırlıkları spec'ten yalnız model `lipsync` ile sürülür (genel morph track'i yok).
- Şeffaf arka plan yalnız `.webm`, `.mov` ve `--still` PNG'de alfa verir. `--workers` alfa çıktıda kullanılmaz ve `grain` uygulanmaz.
- Çok ağır sahnelerde (yüz binlerce üçgen, 1080p, SwiftShader) kare başına süre saniyeleri bulabilir. `--scale 0.5` ve `--workers` kullan; GPU varsa `--gl gpu` dene.

### 8.12 Sorun giderme (film3d.py)

| Belirti | Neden / çözüm |
|---|---|
| `could not load three.js from …` | Ağ yok ya da sürüm yanlış. İnterneti kontrol et ya da `--three <npm three klasörü>` ver. |
| `could not get a WebGL context` | `--gl swiftshader` dene ya da `--browser chrome`. |
| `model 'x': no animation clip 'Y'. Clips in this file: …` | Klip adını listedeki gibi yaz (`--list-clips`). Liste boşsa model riglenmemiş ya da animasyon görevi yapılmamış. |
| `camera: model 'x' has no bone/node 'Head'` | Hata mesajındaki kemik listesinden doğru adı seç (`mixamorig:Head` → `mixamorigHead`). |
| `no clip covers a → b s` uyarısı | O aralıkta karakter T-pose'a düşer. Bir sonraki klibin `t0`'ını öne al ya da `fade` ile örtüştür. |
| Karakter kaymış, ayaklar zemine gömülü ya da havada | `position[1]` ve `scale` değerlerini ayarla; Meshy'de `height_meters` kullan. `--still` çıktısında loglanan `size` değerine bak. |
| Karakter kameraya sırtını dönüyor | glTF'de ön yön +Z'dir. `rotation: [0, 180, 0]` ya da orbit `startDeg` değerini ayarla. |
| SVG arka planın üstünde zemin ızgarası ya da disk kenarı görünüyor | SVG arka planla `ground: {"type": "shadow"}` kullan, `grid` kapalı kalsın. |

### 8.13 Fotoğraf plakası üstüne 3D karakter (sabit kamera düzeni)

Arka plan bir fotoğraf ya da yapay zekâ görseliyse (`backgroundSvg` içinde `<image>`), 3D kamerayı her çekimde serbestçe oynatmak karakterleri havada bırakır, boylarını tutarsız yapar ve yürüyüşü resmin dışına taşır: fotoğrafın kendi kamerası sabittir, 3D kamera da öyle olmalı. Kural seti:

1. **Plakayı kalibre et.** Her plaka için ölç ve bir tabloya yaz:
   - `HORIZON`: göz hizasındaki ufuk çizgisi (plaka px, y). Kapı, pencere ve çatı çizgilerinin kaçış noktasından bulunur.
   - `CAM_H`: fotoğraf kamerasının zeminden yüksekliği (m). Bilinen bir yükseklikle sınanır: 2 m'lik kapının üstü ufkun ne kadar altında ya da üstünde?
   - `WALK`: karakterlerin basabileceği zemin poligonu (plaka px). Alt kenarı kadrajın altına uzat (ör. y=4000): ön plan kadrajın altında da devam eder.
   - `OCCL`: arkasında kimsenin durmaması gereken nesneler (kuyu, çit, tezgâh): `(x0, x1, taban_y)`.
   Poligonu plakanın üstüne yarı saydam boyayıp Read ile bak; yürünemez yere taşan köşe bırakma.
2. **Kamerayı sabitle.** Kamera `(RIG_X, CAM_H, 0)` noktasında, `(RIG_X, CAM_H, −10)` noktasına düz bakar, lens 24 mm. Tam genişlikte plakanın odak uzaklığı piksel cinsinden F = 1080 olur (1920×1080, 24 mm). Farklı plakalar dünyada ayrı yerlere konabilir (`RIG_X`): bir sahnenin ateş ışığı diğerine değmez.
3. **Piksel ↔ zemin dönüşümü.** Plakada (u, v) pikselindeki zemin noktası:
   `z = −F · CAM_H / (v − HORIZON)`, `x = RIG_X + (u − 960) · (−z) / F`. Tersi: `v = HORIZON + F · CAM_H / (−z)`, `u = 960 + F · (x − RIG_X) / (−z)`. Karakterleri **plaka pikseliyle** yerleştir (`P(u, v)`): ayak, fotoğrafta tam istediğin taşa basar. Kamera yüksekliği sabit olduğu için boy da kendiliğinden doğru çıkar.
4. **Çekim = kırpma dikdörtgeni.** Bir çekim yalnız plakanın bir dikdörtgenini seçer: merkez (cx, cy) ve lens (genişlik = 1920 · 24 / lens). Aynı dikdörtgen iki katmana birden verilir: 2D plaka kamerasına `viewBox` olarak, 3D kameraya `view` olarak (`"viewFrame": [1920, 1080]`; y'ye `HORIZON − 540` farkı eklenir, çünkü 3D kamera ufku karenin ortasına koyar). Pan ve zoom iki katmanda aynı key'lerle canlanır. Ters açı (karşı çekim) yok: plakanın arkası çekilmemiştir. Ters açı gerekiyorsa ayrı plaka üret.
5. **Yürüyüş yolu.** Yolu dünya poligonu olarak yaz, karakteri sabit hızda yay uzunluğu boyunca yürüt (yürüme 0.9–1.3 m/s, koşu 2.5–4); yön `atan2(dx, dz)`, köşelerde ±0.35 sn'lik dönüş. Yürüyüş klibi varsa `inPlace: true`. Konvoy için aynı yolu `gap` metre aralıkla paylaştır; yolun ucundan önce ve sonra uzatılmış doğru kullanılır, kimse yolun ucunda yığılmaz.
6. **Denetleyici (render'dan önce).** Spec'i yazan betik her 0.25 sn'de her karakterin ayağını plakaya izdüşürsün; ayak görünür kadrajdaysa (kırpma ±70 px, letterbox bandı içinde) `WALK` içinde olmalı ve bir `OCCL` nesnesinin arkasında olmamalı. Ayrıca hareket eden her karakterin o aralıkta yürüyüş/koşu klibi olmalı ve hız gerçekçi aralıkta kalmalı. Sorun varsa betik durur; render'a yalnız temiz spec gider.
7. **Kontrol kareleri.** Her sahneden 1–2 kare (`--still`), 2'li ızgara halinde. Bak: ayak zeminde mi, gölge ayağın altında mı, baş kırpılıyor mu (kamera 1.6–1.8 m'de ve karakter 1.9 m ise yakından geçerken başı ufkun üstüne çıkar; yolu geri çek ya da kırpmayı yükselt).

**Klip yetmezse poz kur.** Meshy animasyon kütüphanesi sınırlıdır: köylü çapa sallamaz, papaz kitap okumaz, çocuk ateş başında oturmaz. Uymayan klip komik durur. Bir bekleme klibi (Idle) + `pose` ile hareket kurulur.

**Kol açısını elle yazma; `scripts/ik.py` ile çöz.** Meshy rig'lerinde kemik eksenleri göründüğü gibi değildir. Bu projede "kollar aşağı" diye yazılan `Arm [−60, 0, 40]` sağ eli kalçanın arkasından sol tarafa götürdü: kollar çaprazlandı, etek ve ceket bunu kısmen sakladı, kol gövdeye girdi. Bir açıdan doğru görünen elle bulunmuş açı, öbür açıdan gövdeye girer. Kurallar:

1. **Her kol pozu bir hedeftir:** "avuç dizin üstünde", "avuç kitabın kenarında", "kol yanda sarkık (avuç omzun ~0.97 kol boyu altında, 7 cm dışarıda)", "avuç karşıdakinin yakasında". `ik.py` her modelin kendi bağlama iskeletini GLB'den okur, film3d'nin `fit`/`position`/`rotation` dönüşümüyle aynı yere koyar, iki kemikli IK ile avuç merkezini hedefe oturtur (ileri kinematikle düzelterek, ±1 cm) ve film3d `"set"` Euler'larını döndürür. Eğilmiş gövde ve katlanmış bacak üstünde de çalışır (`keep`/`add`).
2. **Modelin sıfırı bağlama pozudur.** Çözülen kol, omzun bağlama pozunda olduğunu varsayar: omuzları `[0,0,0]` set et ya da modeli `clips: []` ile kullan. Bir klip bütün gövdeyi döndürüyorsa (Idle'da bir anlığına arkasını dönen karakter) klibi bırak, duruşu da IK ile kur.
3. **Rig güvenliği (`Rig.limits`, `Rig.check`):** dirsek ters bükülmesin, 150°'den fazla katlanmasın; Arm/ForeArm kendi ekseninde 100°'den, el bileği 75°'ten fazla dönmesin (Meshy rig'inde burulma kemiği yok, kol yeni gibi burulur); kol bağlama yönünden 130°'den fazla açılmasın; el orta çizgiyi geçmesin (iki elle tek alet ya da öndeki birine uzanma gibi bilinçli durumlarda `cross=True`); dirsek gövdenin içinden geçmesin; önkol ve el, deforme edilmiş (skinned) gövdenin ya da yakındaki karakterin içine girmesin. `place()` bu sınırları geçen çözümü seçmez; geçemiyorsa hata verir. Bilek (`aim_hand`) en fazla 70° döndürülür.
4. **Build'de denetle:** spec'i yazan betik sonunda `check_spec(spec3d.json, contact={id: {değdiği id}}, cross={...})` çağırsın; sorun varsa render'a gitmesin, tıpkı yürüyüş denetleyicisi gibi. `python scripts/ik.py check spec3d.json` aynı denetimi elle çalıştırır.
5. **Simetri ve yön önce ölçülür:** yeni bir modelde sol-sağ kemik farkını, yüzün +Z'ye bakıp bakmadığını ve gövde eğikliğini `ik._load` ile kontrol et. Meshy modellerinde ölçülen: yön sapması 0°, sol-sağ ≤4 cm, gövde 1–3° öne eğik. Sorun simetride değil, elle yazılan açıdadır.
6. **Alet tutan eller:** prop'u bir ele bağla (`attach`), o elin bileğini `aim_hand` ile alet yönüne çevir, öbür elin hedefini aletin sapı üstünde hesapla (prop'un ekseni boyunca). Hareket iki IK pozu arasında `cycle` ile gider (çapa: kalkış ↔ toprağa vuruş).

Bacak ve gövde için ölçülmüş `"set"`/`"add"` değerleri (FK ile doğrulandı): yere oturma UpLeg [−95, 0, ±8], Leg [115, 0, 0], Foot [−20, 0, 0], Spine +18 (`add`), model `0.40 × boy` aşağı. Klipsiz yürüyüşte bacaklar `cycle` ile: (faz, UpLeg X, Leg X, Foot X) = (0, −25, 4, −12) (0.12, −18, 16, 2) (0.30, −2, 6, 4) (0.45, 12, 10, 8) (0.55, 14, 35, 22) (0.68, −8, 60, 8) (0.80, −24, 40, −6) (0.92, −28, 10, −12); sol bacak faz +0.5; `bob` ile adım başına zıplama; kol salınımını da IK hedefleri arasında `cycle` ile kur.

Sonucu lab'da üç açıdan (film kamerası, üstten, arkadan) kontrol et. Basit prop'lar (kitap, defter, sap + bıçak) betikle kutu GLB olarak üretilebilir; kredi harcamaz.
