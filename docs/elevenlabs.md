# ElevenLabs ile ses: seslendirme, diyalog, efekt, müzik

paint-ai filmleri sesi `scripts/voice.py` ile üretir. Script yalnızca Python standart kütüphanesini kullanır; ElevenLabs REST API'sine doğrudan istek atar.

## Kurulum

1. ElevenLabs hesabından API anahtarı al (Profile → API Keys).
2. Anahtarı **ortam değişkenine** koy, asla bir dosyaya, spec'e ya da commit'e yazma:

```powershell
[Environment]::SetEnvironmentVariable("ELEVENLABS_API_KEY", "<anahtar>", "User")
```

(Yeni terminal aç.) macOS/Linux: `export ELEVENLABS_API_KEY=...` satırını `~/.zshrc` / `~/.bashrc`'ye ekle.

3. Kotayı kontrol et:

```powershell
python scripts/voice.py quota
```

> **Kural (Claude için):** her `tts` çağrısından önce script kalan karakter kotasını kontrol eder; yetmezse durur. Claude bu durumda kullanıcıya bildirir; kredi/abonelik satın almaz, başka hesaba geçmez.

## Ses seçimi

```powershell
python scripts/voice.py voices --language tr
python scripts/voice.py voices --search "old man"
```

Çıktı: `voice_id  ad  cinsiyet  yaş  aksan  [diller]`. Karakter başına bir ses seç; `dialog.json` içindeki `voices` sözlüğüne yaz.

Karakter → ses eşlemesi için ipuçları:
- **Anlatıcı**: sakin, orta yaş, düşük `style`, `stability` 0.5–0.6.
- **Otoriter karakter** (komutan, yeniçeri ağası): derin ses, `stability` 0.3–0.4 (daha canlı vurgu).
- **Çocuk/genç**: hafif, yüksek tonlu sesler; ElevenLabs gerçek çocuk sesi sunmayabilir, genç yetişkin sesi + `speed` 1.05.
- Aynı filmde iki karakter aynı sesi kullanmasın.

## Modeller (Aralık 2026)

| Model | Türkçe | Not |
|---|---|---|
| `eleven_multilingual_v2` | ✔ | Varsayılan, kararlı, 10k karakter/istek |
| `eleven_v3` | ✔ | Daha ifadeli, 5k karakter/istek |
| `eleven_v4` / `eleven_v4_turbo` | ✔ | En yeni; turbo düşük gecikme, audio tag desteği |
| `eleven_flash_v2_5` | ✔ | Hızlı/ucuz, taslak için ideal |
| `eleven_text_to_sound_v3` | — | Ses efekti (varsayılan) |
| `music_v2_5` | — | Müzik (varsayılan; `music_v1` 2027-01-31'de kalkıyor) |

Taslakta `eleven_flash_v2_5`, final kayıtta `eleven_multilingual_v2` veya `eleven_v3` kullanmak kotayı korur.

### Düzgün Türkçe anlatım (klon sesle uzun belgesel)

İlk uzun bölümde ("Osmanlı'da Bir Gün", 39 satır, ~7.400 karakter) öğrenilenler:

- **Ses:** Klon ses Türkçede aksanlı kalabiliyor; `voice.py voices --language tr` ile doğal Türkçe (verified_languages'da `tr`) bir anlatıcı sesi seçmek daha temiz sonuç verir.
- **Model:** Türkçe anlatımda `eleven_multilingual_v2` kullan. Aksan ve vurgu en tutarlı model budur; `flash` yalnız taslak içindir.
- **Bağlam dikişi:** `voice.py tts` her satıra `previous_text` / `next_text` gönderir. Satırları ayrı ayrı üretmek tonlamayı kırar; bir cümleyi iki satıra bölmeyin, her satır tam cümle(ler) olsun.
- **Sayıları yazıyla yaz:** "1634" gibi rakamlar İngilizce ya da yanlış okunabilir. Metne "bin altı yüz otuz dört" yaz. Roma rakamı da öyle: "IV. Murad" değil "Dördüncü Murad". Kısaltma (vb., yy.) kullanma.
- **Ayarlar:** `stability` 0.5, `similarity_boost` 0.8, `style` 0.2, `speed` 1.0, `use_speaker_boost` true. 0.45'in altındaki stability uzun metinde aksan kaymasına yol açabilir.
- **Maliyet:** multilingual v2 karakter başına ~1 kredi. Başlamadan önce toplam karakteri say (`sum(len(text))`), kullanıcıya söyle, onay al.
- **Ağ:** Bulut oturumları `api.elevenlabs.io`'ya ve ses kütüphanelerine (Openverse, Wikimedia) erişemeyebilir. O durumda `voice.py` / `sounds.py` adımlarını kullanıcının bilgisayarında çalıştır (Remote Control), çıkan `ses/` klasörünü render ortamına geri al. Anahtar yalnız o sürecin ortam değişkeninde dursun.

## Diyalog dosyası (`dialog.json`)

```json
{
  "model": "eleven_multilingual_v2",
  "voices": {"Anlatıcı": "<voice_id>", "Yeniçeri": "<voice_id>"},
  "settings": {"stability": 0.5, "similarity_boost": 0.75, "style": 0.1, "speed": 0.95},
  "lines": [
    {"id": "l01", "speaker": "Anlatıcı", "text": "Bin beş yüz elli sekiz...", "pause_after": 0.8},
    {"id": "l02", "speaker": "Yeniçeri", "text": "Bu dört oğlan deftere yazılsın.",
     "mouth": "yeniceri-agiz", "mouth_closed": "yeniceri-agiz-kapali",
     "settings": {"stability": 0.35}}
  ]
}
```

| Alan | Anlamı |
|---|---|
| `model` | TTS modeli (satır bazında `line.model` ile ezilebilir) |
| `voices` | konuşmacı adı → `voice_id` |
| `settings` | `stability`, `similarity_boost`, `style`, `speed`, `use_speaker_boost` |
| `lines[].id` | dosya adı (`l01.mp3`, `l01.json`) |
| `lines[].speaker` | `voices` içindeki ad; altyazıda da görünür |
| `lines[].text` | söylenecek metin. Sayıları yazıyla yaz ("bin beş yüz elli sekiz"), kısaltma kullanma |
| `lines[].subtitle` | (isteğe bağlı) ekranda ve `.srt`'de görünecek metin — ör. `text`'te `"bin altı yüz otuz dört"`, `subtitle`'da `"1634"` |
| `lines[].pause_after` | bu satırdan sonra sessizlik (sn), varsayılan `--gap` |
| `lines[].mouth` | SVG'de açık ağız katmanının id'si → dudak senkronu |
| `lines[].mouth_closed` | kapalı ağız katmanı (opsiyonel) |
| `lines[].visemes` | `mouth` yerine viseme ağız seti: `{"A": id, "E": id, "O": id, "MBP": id, "FV": id, "rest": id}` ya da önek `"kahraman-agiz"` (→ `kahraman-agiz-A`, `-E`, `-O`, `-MBP`, `-FV`, `-rest`). Kurallar: `docs/film-yapimi.md` §4.11 |
| `lines[].settings` | satıra özel ses ayarı |

Süreklilik için script her satıra `previous_text` / `next_text` gönderir; tonlama cümleler arasında doğal akar.

## Üretim

```powershell
python scripts/voice.py tts dialog.json --out ses --start 0.5 --gap 0.4
```

Çıktılar:
- `ses/l01.mp3` … ses dosyaları
- `ses/l01.json` … `alignment` (karakter başına başlangıç/bitiş sn), `words` (kelime zamanları), `duration`
- `ses/manifest.json` … her satırın film içindeki başlangıcı (`t`) ve süresi
- `ses/film-audio.json` … `film.py` spec'ine eklenecek hazır `audio`, `lipsync`, `subtitles` blokları
- `ses/film.srt` … teslim için altyazı dosyası

Satırlar art arda yerleştirilir: `t(n+1) = t(n) + süre(n) + pause_after`. Filmin toplam süresini `manifest.json` → `total`'dan al, kamera ve karakter hareketlerini bu zamanlara göre yaz.

### Efekt ve müzik

```powershell
python scripts/voice.py sfx "uzaktan mehter davulu, açık hava" --duration 3 --out ses/davul.mp3
python scripts/voice.py music "ağır, hüzünlü ney taksimi, 16. yüzyıl" --length 30 --instrumental --out ses/muzik.mp3
```

- `sfx`: 0.5–30 sn; `--loop` döngüsel ortam sesi (rüzgâr, kalabalık) üretir; `--influence` (0–1) istemin ne kadar harfiyen uygulanacağı.
- `music`: 3 sn'den itibaren her uzunluk (API tek istekte en fazla 600 sn üretir; daha uzunsa `voice.py` parçalara bölüp çapraz geçişle birleştirir); `--instrumental` sözsüz garanti eder. Müzik filmde konuşmanın altında `volume` 0.2–0.35 civarında kalmalı.

### Anahtarsız deneme (`--dry-run`)

`tts`, `sfx` ve `music` `--dry-run` alır: API çağrılmaz, ffmpeg ile kısa ton/sessiz MP3 ve tahmini zamanlama (~14 karakter/sn) üretilir. Hikâye ritmini, kamera zamanlamasını ve dudak senkronunu krediye dokunmadan test etmek için önce dry-run ile filmi kur, sonra gerçek seslerle tekrar üret (zamanlar biraz değişir; `film-audio.json`'ı yeniden yapıştır).

## Filme bağlama

`ses/film-audio.json` içeriğini spec'e ekle, müziği ve efektleri elle ekle:

```json
{
  "svg": "devsirme.svg",
  "audio": [
    {"file": "ses/l01.mp3", "t": 0.5},
    {"file": "ses/davul.mp3", "t": 0.0, "volume": 0.6}
  ],
  "music": {"file": "ses/muzik.mp3", "volume": 0.25, "fadeOut": 2.0},
  "lipsync": [{"layer": "yeniceri-agiz", "closed": "yeniceri-agiz-kapali", "alignment": "ses/l02.json", "t": 7.76}],
  "subtitles": [{"from": "ses/l02.json", "t": 7.76, "speaker": "Yeniçeri"}]
}
```

Format ayrıntıları: [film-yapimi.md](film-yapimi.md).

## Dudak senkronu için SVG hazırlığı

Tercih edilen yol **6 şekilli viseme setidir** (`svgkit.viseme_mouth(cid, cx, cy)` veya `figkit.figure` / `figkit.portrait`):
- `<g id="X-agiz">` içinde `X-agiz-rest` (görünür) ve `X-agiz-A`, `-E`, `-O`, `-MBP`, `-FV` (`style="display:none"` ile gizli; **`opacity="0"` kullanma**).
- `dialog.json` satırında `"visemes": "X-agiz"` yazmak yeterlidir.

Uzak planlarda basit iki katmanlı ağız (`X-agiz` açık, `X-agiz-kapali` kapalı) da kullanılabilir; açık ağızı gizlemek için `opacity="0"` yerine `style="display:none"` kullan (`film.py` eski `opacity="0"` dosyalarını da otomatik temizler). `film.py`, Türkçe büyük/küçük harf (`İ`/`ı`), `ö→O` ve `ğ` uzatma kurallarıyla her karakterin birden çok repliğini çakışmadan tek zaman çizelgesinde sürer.

## Güvenlik ve maliyet
- Anahtar yalnız `ELEVENLABS_API_KEY` ortam değişkeninde; repo'ya `.env` koyma (`.gitignore` bunu engeller).
- Uzun filmde önce `quota`, sonra `--dry-run`, en son gerçek üretim.
- Gerçek kişilerin sesini taklit etme (ses klonlama yalnızca izinli kendi sesin için).

Kaynaklar: [Create speech with timing](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps) · [Sound effects](https://elevenlabs.io/docs/api-reference/text-to-sound-effects/convert) · [Compose music](https://elevenlabs.io/docs/api-reference/music/compose) · [List voices](https://elevenlabs.io/docs/api-reference/voices/search) · [Models](https://elevenlabs.io/docs/models)
