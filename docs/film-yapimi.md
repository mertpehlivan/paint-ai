# Film yapımı — SVG çizimden filme (film.py)

`scripts/film.py`, adlandırılmış katmanları (`<g id="...">`) olan bir SVG'yi ve bir JSON zaman çizelgesini (spec) alıp H.264 MP4 üretir. Her kare JS'te `applyFrame(t)` ile **sıfırdan** hesaplanır: önceki kareden durum taşınmaz. Bu yüzden çıktı deterministiktir ve herhangi bir kare tek başına render edilebilir. Kareler Playwright/Chromium'da yakalanır ve doğrudan ffmpeg'e borulanır.

```
python SKILL_DIR/scripts/film.py spec.json film.mp4                 # tam render
python SKILL_DIR/scripts/film.py spec.json film --preview           # film.sheet.png + film.preview.gif
python SKILL_DIR/scripts/film.py spec.json film --strip 2.0 3.5     # film.strip.png: 0.2 sn'de bir kare
python SKILL_DIR/scripts/film.py spec.json kare.png --still 3.5     # tek kare
python SKILL_DIR/scripts/film.py spec.json film.mp4 --scale 0.5     # yarım çözünürlük taslak
python SKILL_DIR/scripts/film.py spec.json film.html --html         # etkileşimli HTML oynatıcı (aynı motor, ses yanında)
python SKILL_DIR/scripts/film.py spec.json film.html --html --scroll   # kaydırmayla oynayan sayfa (scrollytelling, sessiz)
python SKILL_DIR/scripts/qa.py spec.json --mp4 film.mp4             # tek komutla kalite kontrol listesi
```

Gerekenler: Python 3.10+, `playwright` ve bir Chromium (`python -m playwright install chromium`, ya da `--browser chrome` ile sistem Chrome'u), önizleme için Pillow, PATH'te ffmpeg.

Çalışan örnek: `examples/film-demo/`. İçinde `scene.svg`, `spec.json`, `line1.mp3` ve `line1.json` (ses ve hizalama), `music.m4a` ve `demo.mp4` var. Demo iki plandan oluşur: önce gün doğumunu gösteren geniş plan, sonra çapraz geçişle yakın plan. İçinde Ken Burns zoom, paralaks, squash/stretch zıplama, anticipation ve overshoot ile el sallama, göz kırpma, lip-sync, hizalama dosyasından altyazı, müzik ve -14 LUFS ses normalizasyonu da gösterilir.

---

<!-- toc -->
## İçindekiler

- [1. İş akışı (storyboard → shot list → spec)](#1-iş-akışı-storyboard--shot-list--spec)
- [2. Animasyonun 12 ilkesi → spec karşılıkları](#2-animasyonun-12-ilkesi--spec-karşılıkları)
- [3. SVG'yi animasyona hazırlamak](#3-svgyi-animasyona-hazırlamak)
- [4. Spec referansı (bütün alanlar)](#4-spec-referansı-bütün-alanlar)
- [5. Kamera tarifleri](#5-kamera-tarifleri)
- [6. Hareket tarifleri](#6-hareket-tarifleri)
- [7. Ses: TTS, ElevenLabs, müzik](#7-ses-tts-elevenlabs-müzik)
- [8. Kontrol ve kalite](#8-kontrol-ve-kalite)
- [9. Sorun giderme](#9-sorun-giderme)
- [10. Teknik notlar](#10-teknik-notlar)
- [Kaynaklar](#kaynaklar)
<!-- /toc -->

## 1. İş akışı (storyboard → shot list → spec)

1. **Hikâye tek cümle:** kim, ne istiyor, ne oluyor. 10–30 saniyelik bir film için 2–5 plan yeter.
2. **Storyboard / shot list:** her plan için bir satır yaz. Sütunlar: `#`, süre, plan ölçeği (geniş / orta / yakın), kamera hareketi (sabit, pan, zoom, sarsıntı), aksiyon, diyalog ya da ses, geçiş. Profesyonel shot list'lerin standart sütunları da bunlardır (sahne, plan no, konu, açıklama, ölçek, hareket).
3. **Çizim:** her hareketli parçayı ayrı `<g id>` olarak çiz (bkz. §3). Bir SVG'yi birden çok planda kullanabilirsin; kamera farklı yere bakar.
4. **Spec:** her plan `scenes[]` içinde bir girdi olur. Önce sadece kamerayı ve büyük hareketleri koy, sonra ince işleri ekle: göz kırpma, ikincil hareket, lip-sync.
5. **Kontrol:** `--preview` ile kontakt sayfasına bak (1–2 sn'de bir kare). Kritik aksiyonu `--strip t0 t1` ile 0.2 sn aralıklarla incele. Ancak ondan sonra tam render al.
6. **Ses:** diyalog satırları (`audio` + `lipsync` + `subtitles.from`) ve müzik yatağı (`music`). Web için `"loudness": -14` kullan.

---

## 2. Animasyonun 12 ilkesi → spec karşılıkları

| İlke | Kodda karşılığı |
|---|---|
| **Squash & stretch** | `scale: [sx, sy]` ile `pivot: "bottom"` birlikte. **Hacmi koru:** sx·sy ≈ 1 olsun (ör. `[1.08, 0.92]`, `[0.94, 1.08]`). Uzama hareket yönünde olmalı. |
| **Anticipation (hazırlık)** | Ana hareketten önce ters yöne küçük bir key. Kol −150°'ye kalkacaksa önce +14°'ye in (`easeOutQuad`, 0.2–0.3 sn). Zıplamadan önce çömelme: `scale [1.08, 0.9]`. |
| **Staging** | Kamera (`camera`) ve kompozisyon. Bir anda tek aksiyon olsun, diğer katmanlar sakin kalsın. |
| **Pose-to-pose** | Key'ler pozlardır, aradaki kareleri runtime üretir. Önce ana pozları koy, sonra breakdown key'lerini ekle. |
| **Follow-through & overlapping** | Ana parça durduktan sonra bağlı parçalar biraz geç durur. Aynı hareketi alt parçaya 0.05–0.15 sn gecikmeyle ve daha küçük genlikle ver. Overshoot için `easeOutBack` ya da `easeOutElastic` kullan. |
| **Slow in / slow out** | Varsayılan `easeInOutCubic`. Mekanik hareket için `linear`, düşme için `easeInQuad`, yerleşme için `easeOutCubic`. |
| **Arcs (yaylar)** | Uzuvları pivot etrafında `rotate` ile döndür; uçlar doğal olarak yay çizer. Düz çizgide `x/y` kaydırmak robotik görünür. |
| **Secondary action** | Ana aksiyonu destekleyen küçük hareketler: el sallarken başı eğmek, nefes almak (`oscillate scaleY amp 0.015`), ağacın sallanması. Dikkati ana aksiyondan çalmamalı. |
| **Timing** | 24 fps'te 6 kare = 0.25 sn hızlı ve vurgulu, 24 kare = 1 sn rahat bir harekettir. Göz kırpma ≈ 0.1–0.4 sn. |
| **Exaggeration** | Açıları ve ölçekleri gerçekte olduğundan biraz fazla ver. Overshoot'u `cubic-bezier(.34,1.56,.64,1)` ile ayarla. |
| **Solid drawing** | Çizim aşaması: hacim, ışık yönü, siluet. |
| **Appeal** | Okunur siluet, net poz ve **hold'lar**: önemli pozda `"hold": 0.5` ile bekle. Sürekli hareket yorar. |

**Easing listesi** (easings.net formülleri): `linear`, `step` / `hold` (anlık geçiş), `easeIn|Out|InOut` + `Quad|Cubic|Sine|Expo|Back|Elastic|Bounce`, kısaltmalar `easeIn`, `easeOut`, `easeInOut`, `ease` (= Cubic), ve CSS gibi `"cubic-bezier(x1,y1,x2,y2)"`.

**Önemli kural:** bir key'in `ease` alanı, **o key'e varan** segmenti şekillendirir (A→B arasını B'nin ease'i belirler, GSAP'teki `to()` mantığı).

---

**SVG içindeki SMIL ve CSS animasyonları:** `<animate>`, `<animateTransform>`, `<animateMotion>` ve CSS `@keyframes` film.py'de duraklatılır ve filmin saatiyle sürülür. Yani elle yazılmış SMIL de MP4'e kare kare doğru düşer. Küçük, kendi kendine yeten döngüler (yıldız parıltısı, dönen çark) için SMIL yazmak spec'ten kısa olabilir. Hikâye zamanlaması (sese bağlı) her zaman spec'te olsun. Çalışan örnek: `examples/efektler/`.

## 3. SVG'yi animasyona hazırlamak

- **Her hareketli parça bir `<g id="...">` olsun.** id'ler ASCII, tireli ve okunur olmalı: `kid-arm`, `yeniceri-kol`, `sky-day`. Spec'te olmayan bir id yazarsan film.py hata verir ve SVG'deki mevcut id'leri listeler.
- **Hiyerarşi = rig:** `kol > on-kol > el` gibi iç içe gruplar kur. Üst grup dönünce alt gruplar onunla birlikte döner. Karagöz tasvirleri boyun, bel, kol ve dizden mafsallıdır; cut-out (South Park tarzı) rig'ler de aynı mantıkla kalça kökünden uzuvlara dallanır.
- **Çizim sırası = derinlik:** arka kol gövdeden önce, ön kol gövdeden sonra çizilir.
- **Pivot (dönme/ölçek merkezi)** şu öncelik sırasıyla belirlenir:
  1. spec'te `tracks.<id>.pivot`
  2. SVG'de `data-pivot="x,y"` (ör. `data-pivot="1080,540"`), ya da `data-pivot="bottom"`, ya da `data-pivot="50%,100%"`
  3. grubun kendi `transform` niteliği varsa onun **yerel (0,0) noktası**. paint-ai kuralı: kolu omuz `(0,0)`'a gelecek şekilde `transform="translate(446,462)"` içinde çiz, başka bir şey yazman gerekmez.
  4. yoksa grubun sınır kutusunun merkezi.
- Pivot değer biçimleri: `[x, y]` (**ebeveyn grubun koordinatlarında**; üst gruplar transform'suzsa çizimdeki koordinatın aynısıdır), `["50%", "100%"]` (kutuya göre), `"center"`, `"top"`, `"bottom"`, `"left"`, `"right"`, `"top-left"`, `"bottom-right"` ve benzerleri, `"origin"`.
- `x`, `y` **öteleme farkıdır** (çizildiği yerden ne kadar kayacağı). Mutlak konum değildir.
- **Değiştirmeli (replacement) parçalar:** ağız şekilleri ve el pozları gibi alternatifleri aynı grubun çocukları olarak çiz, her birine id ver (`mouth > m-a, m-o, m-closed`). `switches` veya `talk` hangisinin görüneceğini seçer.
- **Lip-sync için** iki kardeş katman yeter: `kid-mouth-open` (başlangıçta `style="display:none"`) ve `kid-mouth-closed`.
- **Paralaks için** arka plan katmanlarını taşma payıyla çiz (viewBox'ın dışına 300–400 px). Kamera kayınca kenarlar açıkta kalmaz.
- Gradyan, clip ve filter id'leri sorun değil. Her plan kendi önekini alır (`s0-`, `s1-`); `url(#..)`, `href="#.."` ve `<style>` içindeki `#id`'ler otomatik güncellenir.
- Yerel `<image href="foto.png">` dosyaları data URI olarak gömülür. SVG'deki SMIL (`<animate>`) ve CSS animasyonları durdurulur ve film saatiyle karelenir, yani onlar da deterministik olur.

---

## 4. Spec referansı (bütün alanlar)

### 4.1 Üst düzey

| Alan | Varsayılan | Açıklama |
|---|---|---|
| `svg` | — | SVG yolu (spec dosyasına göre). Plan kendi `svg`'sini vermezse bu kullanılır. |
| `fps` | 24 | Kare hızı. |
| `duration` | — | Tek planlı filmde **zorunlu**. `scenes` modunda verilmezse son planın sonu alınır. |
| `size` | `[1280, 720]` | Çıktı boyutu, çift sayı olmalı. Dikey video için `[720, 1280]`, kare için `[1080, 1080]`. |
| `background` | `"#000"` | Sahnenin arkasındaki renk. |
| `fit` | `"cover"` | viewBox çıktıya nasıl otursun: `cover` (taşanı kırp), `contain` (sığdır, kenarlar boş kalır), `stretch`. |
| `defaultEase` | `"easeInOutCubic"` | `ease` verilmeyen key'ler için. |
| `camera`, `tracks`, `loops`, `switches`, `parallax` | — | Tek planlı modda doğrudan burada (bkz. §4.2–4.6). |
| `scenes` | — | Çok planlı film (bkz. §4.7). Varsa yukarıdaki beş alan planların içine yazılır. |
| `subtitles` | `[]` | Bkz. §4.8. |
| `subtitleStyle` | — | `{size: 0.045 (H'nin oranı), color: "#fff", bg: "rgba(0,0,0,.55)", bottom: 0.07, font: "", speakerColor: "#ffd166"}` |
| `titles` | `[]` | Bkz. §4.9. |
| `audio` | — | `"dosya.mp3"` (eski biçim, t=0) ya da klip listesi (§4.10). |
| `music` | — | `"muzik.mp3"` ya da `{file, volume: 0.35, fadeIn, fadeOut: 1.5, from, loop: true, t, duck, duckRamp: 0.25}` (ducking §4.10). |
| `lipsync` | `[]` | Bkz. §4.11. |
| `fade` | — | `{in: sn, out: sn, color: "#000"}`: filmin başında ve sonunda renge kararma. |
| `crf` | 20 | x264 kalitesi (18 = çok iyi, 23 = küçük dosya). |
| `grain` | 0 | Film greni (ffmpeg `noise`, zamansal). 3–8 arası hafif bir etki verir. |
| `loudness` | yok | Son ses miksini bu LUFS değerine normalize eder (ör. `-14`). Verilmezse sadece limiter uygulanır. |
| `stepFps` | 0 | Katman animasyonunu bu fps'e kuantalar (kısıtlı animasyon); kamera, parçacık ve altyazı akıcı kalır. Plan veya track düzeyinde de verilebilir. |
| `bpm` | yok | Görünmez tempo ızgarası. Verilince zaman alanlarına `"8b"` (8. vuruş) yazılabilir: `t`, `t0`, `t1`, `start`, `idle`, `hover`, `click` mutlak vuruş; `hold`, `duration`, `stagger`, `period`, `every`, `fadeIn`, `fadeOut`, `ramp` vuruş cinsinden süre. 24 fps'te kare tam düşen tempolar: 60, 72, 80, 90, 96, 120, 144 (diğerlerinde uyarı verir). |
| `beatOffset` | 0 | Izgaranın başlangıcı (sn): müziğin ilk vuruşu 0.42 sn'deyse `0.42`. |
| `interactive` | yok | `--html` oynatıcısını durum makinesine çevirir: `{"idle": [t0, t1], "hover": [t0, t1], "click": [t0, t1]}`. Boştayken `idle` aralığı döngüde, fare üstüne gelince `hover` aralığı oynar ve sonunda tutar, fare çıkınca geri sarar, tıklayınca `click` bir kez oynar. Saniye ya da `"4b"`. |
| `letterbox` | yok | Sinemaskop çubukları: `2.39`, `"2.39:1"`, `1.85` ya da `{"ratio": 2.39, "color": "#000"}`. Çubuklar karenin içine çizilir (çıktı boyutu değişmez); altyazı alt çubuğun hemen üstüne çıkar. Önemli öğeleri çubukların arasındaki alana yerleştir. |
| `comment`, `notes`, `title` | — | Serbest not alanları, yok sayılır. |

Bilinmeyen alanlar **uyarı** verir (yazım hatalarını yakalamak için).

### 4.2 `tracks`: katman key'leri

```json
"tracks": {
  "kid-arm": [ {"t": 3.0, "rotate": 0}, {"t": 3.3, "rotate": 14, "ease": "easeOutQuad"},
               {"t": 3.8, "rotate": -150, "ease": "easeOutBack", "hold": 0.4} ],
  "kid": {"pivot": "bottom", "ease": "easeInOutSine", "parallax": 1,
          "keys": [ {"t": 2.2, "scale": [1, 1]}, {"t": 2.45, "scale": [1.08, 0.9]} ]}
}
```

Bir track ya bir key listesidir ya da `{pivot, ease, parallax, keys}` nesnesidir.

**Key alanları:**

| Alan | Açıklama |
|---|---|
| `t` | Saniye, planın kendi zamanında. |
| `x`, `y` veya `translate: [x, y]` | Öteleme farkı (px). |
| `rotate` (`rotation`, `angle`) | Derece. Pozitif değer saat yönündedir. |
| `scale` | Sayı ya da `[sx, sy]`. Tek tek `scaleX` ve `scaleY` de verilebilir. |
| `skewX`, `skewY` | Derece. |
| `opacity` (`alpha`) | 0–1, SVG'deki özgün opaklıkla çarpılır. |
| `draw` | 0–1: çizgi çizilerek belirir (stroke-dash). Sadece stroke'lu şekillerde çalışır. |
| `ease` | Bu key'e varan segmentin eğrisi. |
| `hold` | Saniye. Aynı pozu `t + hold` anında tekrarlar (poz tutma). |
| `attr` | `{"<öznitelik>": değer}`: aynı id'li öğenin herhangi bir sayısal ya da `#rrggbb` renk özniteliğini canlandırır. Örnekler: `feGaussianBlur` `stdDeviation`, `feTurbulence` `baseFrequency`, gradyan `stop` `offset` / `stop-color`, maske dairesinin `r`'si, `textPath` `startOffset`. Işık taraması, maske ile açılış, sıvı dolumu ve renk geçişi bununla yapılır. |
| `blur` | px. Katmana otomatik Gauss bulanıklığı ekler: rack focus ve alan derinliği için. Örneğin ön plan 0 → 6, arka plan 3 → 0, 0.6–1.2 sn, `easeInOutSine`. |
| `d` / `morph` | Şekil dönüşümü (yalnız `<path>`). `d` bir path verisi alır. `morph` başka bir path'in id'sini alır; `"@self"` öğenin özgün şeklidir. İki şekil otomatik olarak 200 noktaya örneklenir ve hizalanır, nokta sayılarının eşleşmesi gerekmez. Hedef şekilleri `<defs>` içine koy. |
| `progress` | 0–1. Yörünge takibi: track düzeyinde `"path": "<rota id>"` gerekir. İsteğe bağlı `"autoRotate": true` ve `"rotateOffset": derece` alanları var. Katmanın pivotu rotanın üstünde ilerler. |

**Track düzeyi alanlar** (`{pivot, ease, parallax, keys, ...}` nesnesinde):

| Alan | Açıklama |
|---|---|
| `path`, `autoRotate`, `rotateOffset` | Yörünge takibi (`progress` key'leriyle birlikte). |
| `motionBlur` | 0.2–0.6. x/y hızına orantılı yönlü bulanıklık (smear). Yalnız hızlı karelerde görünür, durunca net. |
| `stepFps` | Bu katmanın animasyonunu 12 (ya da 8) fps'e kuantalar ("on twos", kısıtlı animasyon). Kamera akıcı kalır. Plan veya spec düzeyinde de verilebilir. |

Her özellik ayrı bir kanaldır: bir key'de olmayan özellik o key'den etkilenmez. İlk key'den önce ilk değer, son key'den sonra son değer geçerlidir.

### 4.3 `camera`: viewBox kamerası

Her key `t` ile birlikte şu biçimlerden birini kullanır:
- `"view": [x, y, w]` ya da `[x, y, w, h]`. `h` verilmezse çıktı oranından hesaplanır.
- `"x", "y", "w"` (ve isteğe bağlı `"h"`) ayrı alanlar olarak.
- `"center": [cx, cy]` ve `"zoom": z`. `z = 1` SVG'nin özgün viewBox genişliğidir, `z = 2` iki kat yakındır.
- `ease` ve `hold` key'lerde olduğu gibi çalışır.

Kamera merkezi doğrusal, genişlik ve yükseklik **logaritmik** interpole edilir; böylece zoom hızı algıda sabit kalır. Kamera key'i yoksa SVG'nin kendi viewBox'ı kullanılır.

### 4.4 `parallax`: çok düzlemli (multiplane) derinlik

`"parallax": {"sky": 0, "sun": 0.2, "clouds": 0.3, "hills-far": 0.6, "grass-front": 1.4}`

Değer, katmanın kameraya göre ne kadar "dünyada" olduğunu söyler:
- `1`: normal davranış.
- `0`: sonsuz uzak, kamerayla birlikte gider ve ekranda sabit kalır.
- `0–1` arası: uzak katmanlar daha yavaş kayar ve zoom'da daha az büyür.
- `>1`: ön plan, daha hızlı kayar.

Formül: katmanın gördüğü "etkin kamera" `c_p = c0 + p·(c − c0)` ve `w_p = w0·(w/w0)^p` olur. Burada `c0` ve `w0` planın ilk kamera key'idir. Bunu sağlamak için katmana `translate(c) scale((w/w0)^(1−p)) translate(−c_p)` uygulanır. Paralaks sadece kök seviyedeki (transform'suz ebeveynli) katmanlarda anlamlıdır. Paralaks değeri `tracks.<id>.parallax` olarak da verilebilir.

### 4.5 `loops`: tekrarlayan hareketler

Hepsi key'lerin **üstüne eklenir**. Hepsinde `layer` alanı vardır; isteğe bağlı olarak `t0` ve `t1` (etkin aralık), `ramp` (aralığın başında ve sonunda yumuşak giriş-çıkış, varsayılan 0.3 sn) ve `decay: true` (sona doğru sönümlenme) da verilebilir.

| `type` | Alanlar | Kullanım |
|---|---|---|
| `oscillate` (`wave`, `sway`, `bob`) | `prop` (`x`, `y`, `rotate`, `scaleX`, `scaleY`, `opacity`…; `bob` için varsayılan `y`), `amp`, `period` (sn), `phase` (0–1), `bias`, `abs` (true ise \|sin\|, zıplama için) | Sallanma, nefes, bulut, yürüyüş döngüsü. |
| `blink` | `every` (3.5), `duration` (0.16), `offset` (0.6), `jitter` (0.25, düzensizlik), `times: [..]` (elle verilen anlar), `pivot` | Gözü dikey olarak kapatır: hızlı kapanır (%40), yavaş açılır (%60). |
| `shake` | `amp` (6), `freq` (9) | Sarsıntı. `"layer": "@camera"` verilirse kamera sarsıntısı olur. |
| `talk` | `layer` (switch grubu), `shapes: [..]`, `rest`, `rate` (10/sn), ve `intervals: [[a, b], ..]` ya da `t0`/`t1` ya da `who` | Hizalama dosyası olmadan "konuşuyormuş gibi" ağız. `who`, bu konuşmacının altyazıları ekrandayken çalışır. |
| `boil` | `layer`, `scale` (2; 1.5–3 ince çizgi, 4–8 alev/su), `freq` (0.03), `fps` (12; 8–12 el çizimi hissi), `octaves` (1), `t0`/`t1` | Line boil: çizgiler kare kare titrer (feTurbulence + feDisplacementMap, tohum `fps` hızında değişir). Geniş alana uygulamak render'ı yavaşlatır; küçük gruba ver. |
| `particles` | `layer` (yoksa oluşturulur; `under: "<id>"` o katmanın altına koyar), `kind` (`rain`, `snow`, `dust`, `embers`, `bubbles`), `count` (120), `area` [x,y,w,h] (varsayılan viewBox), `speed`, `size`, `color`, `wind`, `sway`, `seed`, `t0`/`t1` | Deterministik parçacık alanı. Derinlik: uzak parçacık küçük, yavaş ve soluk. t=0'da alan zaten dolu. |
| `letters` | `layer` (bir `<text>`), `t0`, `stagger` (0.04), `duration` (0.5), `by` (`char`/`word`), `from` `{x,y,opacity,scale,rotate}`, `ease`, çıkış için `t1` + `to` | Kinetik tipografi: harf ya da kelime sırayla gelir. Özgün metin gizlenir, her parça ayrı `<text>` olur; iç `tspan` stilleri korunmaz. |

`"layer": "@camera"` ile `oscillate` de kullanılabilir: `prop` değeri `x`, `y` ya da `zoom` olur (el kamerası hissi için).

### 4.6 `switches`: değiştirmeli animasyon

`"switches": {"mouth": [{"t": 0, "show": "m-closed"}, {"t": 1.2, "show": "m-o"}]}`: grubun id'li çocuklarından sadece `show` olanı görünür, geçiş anlıktır. El pozları, göz ifadeleri ve Karagöz usulü figür değiştirme için kullanılır.

### 4.7 `scenes`: çok planlı film

```json
"scenes": [
  {"name": "genis", "duration": 6.5, "camera": [...], "tracks": {...}},
  {"name": "yakin", "duration": 4, "svg": "baska.svg",
   "transition": {"type": "crossfade", "duration": 0.8, "ease": "easeInOutSine"}, ...}
]
```

Plan alanları: `svg`, `duration` (zorunlu), `name`, `background`, `fit`, `transition`, `camera`, `tracks`, `loops`, `switches`, `parallax`, `subtitles`, `titles`, `audio`, `lipsync`. Plan içindeki zamanların hepsi **planın kendi saatine** göredir; film.py bunları genel zamana çevirir.

`transition` bu planın **girişini** tanımlar. Kısa biçim olarak sadece tür adı yazılabilir (`"transition": "fadeblack"`). Varsayılan süre 0.6 sn'dir.

| Tür | Davranış |
|---|---|
| `cut` | Kesme (varsayılan). |
| `crossfade` / `dissolve` | Örtüşmeli. Yeni plan, öncekinin son `duration` saniyesinde belirir. |
| `wipe-left` / `wipe-right` / `wipe-up` / `wipe-down` | Örtüşmeli, perde gibi silme. |
| `iris` | Örtüşmeli, merkezden açılan daire. |
| `slide-left` / `slide-right` | Örtüşmeli, eski plan itilerek çıkar. |
| `whip-left` / `whip-right` | Örtüşmeli whip pan: eski plan yatay bulanıklıkla fırlar, yenisi girer. 0.25–0.45 sn. |
| `fade` / `fadeblack` / `dip` | Örtüşmesiz. Önce siyaha kararır, sonra yeni plan açılır (her yarı `duration/2`). |
| `fadewhite` | Aynısı, beyaza (ya da `"color": "#..."`). |

Örtüşmeli geçişler toplam süreyi kısaltır: toplam = planların süreleri toplamı − geçiş süreleri. Plan zamanlarını `--dump` ile görebilirsin.

### 4.8 `subtitles`

İki biçim kullanılabilir:
- **Elle:** `{"t0": 1.0, "t1": 3.2, "text": "Günaydın!", "speaker": "Ali", "who": "Ali", "fade": 0.12}`. `speaker` metnin önüne renkli olarak yazılır. `who`, `talk` döngüsünü bu satıra bağlar. `\n` satır kırar.
- **Hizalama dosyasından:** `{"from": "line1.json", "t": 1.5, "speaker": "Yeniçeri", "maxChars": 42, "maxDur": 3.5}`. Kelimeler kısa satırlara bölünür: en fazla 42 karakter ya da 3.5 sn, 0.6 sn'den uzun duraklarda ve `.!?` işaretlerinde yeni satır başlar. Her satır en az `max(1.8 sn, konuşma süresi + 0.6 sn)` ekranda kalır, ama bir sonraki satırın başlangıcını geçmez.

### 4.9 `titles`: başlık kartları ve alt bant

`{"t0": 0.4, "t1": 4.4, "text": "Günaydın", "sub": "alt satır", "pos": "center|top|bottom|lower-third", "size": 0.09, "color": "#fff", "bg": "rgba(0,0,0,.5)", "font": "Georgia", "fade": 0.4, "rise": 0.03}`

`size` ve `rise` H'nin oranıdır (2'den büyük `size` piksel kabul edilir). Başlık belirirken hafifçe yükselir (`easeOutCubic`).

### 4.10 `audio` ve `music`

```json
"audio": [ {"file": "line1.mp3", "t": 1.5, "volume": 1.0},
           {"file": "kapi.wav", "t": 4.2, "volume": 0.8, "fadeIn": 0.05, "from": 0.3, "duration": 1.2} ],
"music": {"file": "muzik.mp3", "volume": 0.22, "fadeIn": 1, "fadeOut": 2}
```

- Klip alanları: `file`, `t` (ya da `start`; başlama anı), `volume` (1), `fadeIn`, `fadeOut` (klipte `duration` varsa klibin sonuna, yoksa filmin sonuna göre), `from` (dosyanın içinde başlangıç noktası), `duration` (kırpma), `loop`.
- `music`, varsayılan olarak döngüde çalar ve son 1.5 sn'de söner.
- **Ducking**: `"music": {"file": "muzik.mp3", "volume": 0.35, "duck": 12, "duckRamp": 0.25}`. Her `audio` klibi çalarken müzik `duck` dB kısılır; `duckRamp` saniyede iner ve geri çıkar (klipler arasında 2×ramp'tan kısa boşluk varsa müzik kısık kalır). Konuşma altında 10–15 dB iyi bir başlangıçtır. Efekt klibi müziği kısmasın: o klibe `"noDuck": true`. Sürekli ortam sesi (nehir, kalabalık, çapa) konuşmayı örtüyorsa o klibe de `"duck": 8` ver: müzik gibi konuşma boyunca 8 dB kısılır, aralarda geri gelir (bu klip kendisi kimseyi kısmaz). Klip süresi `duration` alanından ya da ffprobe ile dosyadan okunur. `--html` oynatıcısı da aynı rampayla kısar. Çok klipli uzun filmlerde ffmpeg filtre grafiği komut satırı sınırını aşarsa otomatik olarak dosyadan okunur.
- **Ses seviyesi eşitleme**: ElevenLabs sesleri birbirinden 10 dB'e kadar farklı seviyede çıkar (yumuşak anlatıcı −27 LUFS, karakter −18). `voice.py tts` her satırı `dialog.json` içindeki `"loudness"` değerine (varsayılan −17 LUFS) çeker. Eski projede: `python voice.py level ses/l*.mp3`. Kontrol: konuşma, müzik ve efektten en az 10–12 dB yukarıda olmalı.
- Hepsi ffmpeg'de `adelay` ve `amix` ile tek seferde karıştırılır, film süresine kırpılır, ardından limiter ya da `loudness` uygulanır.
- Plan içindeki `audio` için `t` planın kendi saatine göredir.

### 4.11 `lipsync`: hizalama dosyasından ağız

`{"layer": "char-mouth-open", "closed": "char-mouth-closed", "alignment": "line1.json", "t": 1.5}`

Hizalama dosyası ElevenLabs `/with-timestamps` biçimindedir: `{"characters": [...], "character_start_times_seconds": [...], "character_end_times_seconds": [...]}`. Bu nesne `"alignment"` ya da `"normalized_alignment"` altında da olabilir. İsteğe bağlı olarak bir `"words": [{"word", "start", "end"}]` listesi de bulunabilir; paint-ai'nin `scripts/voice.py` aracı ikisini de üretir.

Kural basittir: bir **ünlü** (a e ı i o ö u ü â î û ve Latin ünlüleri) seslendirilirken ağız açık, ünsüzlerde, boşluklarda ve duraklarda kapalıdır. Çok kısa açıklıklar en az 1.5 kare olacak şekilde uzatılır, kare altı boşluklar birleştirilir. Dosyada sadece `words` varsa kelime içinde yaklaşık 8 Hz ile açılıp kapanır.

Üst düzey `lipsync` (genel zaman) o katmanı içeren ve zamanı örtüşen bütün planlara uygulanır. Plan içindeki `lipsync` sadece o plana uygulanır.

**Viseme ağız seti** (açık/kapalı yerine): `{"alignment": "ses/l01.json", "t": 1.5, "visemes": {"A": "agiz-A", "E": "agiz-E", "O": "agiz-O", "MBP": "agiz-MBP", "FV": "agiz-FV", "rest": "agiz-dinlen"}}`. Her harf bir şekle eşlenir:

| Anahtar | Harfler | Ağız | Yoksa |
|---|---|---|---|
| `A` | a â | çene açık, geniş | — |
| `E` | e | yarı açık, yayvan | A |
| `I` | ı i İ | dar, dişler görünür | E |
| `O` | o ö | yuvarlak, açık | A |
| `U` | u ü | küçük yuvarlak, öne | O |
| `MBP` | m b p | dudaklar kapalı | rest |
| `FV` | f v | alt dudak üst dişte | etc |
| `L` | l | dil üst dişte | etc |
| `WQ` | w q | büzük | U |
| `etc` | diğer ünsüzler (t d n s z k g r c ç ş j h y); `ğ` önceki ünlüyü uzatır | dişler yakın, hafif açık | E |
| `rest` | sessizlik | kapalı, nötr | gizle |

En az `A` ile `rest` ver; eksik şekiller "Yoksa" sütunundaki şekle düşer. Aynı karakterin birden çok `lipsync` satırı sahne içinde otomatik birleştirilir. Ağız "ikişer karede" (12 Hz) değişir ve her pencerede örtüşme süresi + önceliğe göre en görünür şekil seçilir: anlamlı örtüşmeli dudak kapanması (M/B/P), sonra açık ünlüler (A/O/E/U/I), sonra F/V. Şekil sesten 1 kare önce gelir (`"lead": 0.042` ile değiştirilebilir), 0.12 sn'den uzun sessizlikte ağız `rest`'e döner. İsteğe bağlı `"jaw": "<sakal/çene-id>"` (`jawAmp`) ve `"moustache": "<bıyık-id>"` (`moustacheAmp`) alanları konuşma açıklığıyla çene/bıyığı yumuşakça hareket ettirir. Şekilleri aynı `<g transform="translate(ağız)">` içinde, aynı (0,0) merkezinde çiz; gizli şekillerde `opacity="0"` değil `style="display:none"` kullan (`svgkit.viseme_mouth` bunu hazır üretir).

Genel kural: ünlüleri tut, ünsüzleri hızlı geç, cümle aralarında dinlenme şekline dön.

---

## 5. Kamera tarifleri

- **Ken Burns (yavaş itme):** `[{"t": 0, "view": [0, 0, 1280, 720]}, {"t": 8, "view": [160, 90, 960], "ease": "easeInOutSine"}]`. Toplam zoom en fazla %10–30 olsun, ease yumuşak kalsın.
- **Ortaya çıkarma (reveal):** yakından başla (`zoom: 2.5`), geniş plana çekil.
- **Pan:** `center` değerini değiştir, `zoom` sabit kalsın. Yatay pan için arka plana paralaks ekle (`hills-far: 0.5`, `sky: 0`); derinlik hissi buradan gelir.
- **Odak değiştirme:** iki key arasında `center`'ı bir karakterden diğerine kaydır (`easeInOutCubic`, 0.8–1.2 sn). Ardından `hold` ekle.
- **Vurgu (punch-in):** `"ease": "easeOutExpo"` ile 0.2 sn'de `zoom` değerini 1'den 1.3'e çıkar.
- **El kamerası:** `{"type": "oscillate", "layer": "@camera", "prop": "x", "amp": 3, "period": 4.1}` ve aynısı `y` için `period 3.3` ile.
- **Sarsıntı:** `{"type": "shake", "layer": "@camera", "amp": 10, "t0": 5, "t1": 5.6, "decay": true}`.
- **Plan ölçeği dili:** geniş plan yer ve bağlamı verir, orta plan aksiyonu, yakın plan duyguyu. Aynı SVG'den kamera ile üçünü de çıkarabilirsin; aradaki geçiş `crossfade` ya da kesme olur.

---

## 6. Hareket tarifleri

**Kol sallama (anticipation + overshoot + tekrar):**
```json
"kid-arm": [{"t": 3.0, "rotate": 0}, {"t": 3.3, "rotate": 14, "ease": "easeOutQuad"},
            {"t": 3.8, "rotate": -150, "ease": "easeOutBack"}, {"t": 5.3, "rotate": -132}],
"loops": [{"type": "oscillate", "layer": "kid-arm", "prop": "rotate", "amp": 14, "period": 0.6, "t0": 5.3, "t1": 8, "ramp": 0.2}]
```

**Zıplama (squash & stretch):** çömel `[1.08, 0.9]` → havada uza `[0.94, 1.08]` ve `y: -26` → yere değince ez `[1.08, 0.92]` → `easeOutBack` ile `[1, 1]`. `pivot: "bottom"` olmalı.

**Yürüyüş döngüsü** (uyluk ve kollar pivotlarından döner): adım süresi `P` = 0.5 sn (normal), 0.35 sn (telaşlı) ya da 0.7 sn (yorgun).
```json
{"type": "oscillate", "layer": "leg-front", "prop": "rotate", "amp": 22, "period": 1.0},
{"type": "oscillate", "layer": "leg-back",  "prop": "rotate", "amp": 22, "period": 1.0, "phase": 0.5},
{"type": "oscillate", "layer": "arm-front", "prop": "rotate", "amp": 18, "period": 1.0, "phase": 0.5},
{"type": "oscillate", "layer": "body", "prop": "y", "amp": -4, "period": 1.0, "abs": true}
```
Gövdeyi de bir track ile `x` boyunca `linear` ilerlet. Dört temel poz (contact, down, passing, up) her adımda gövdenin bir kez inip kalkması demektir. `abs: true` (|sin|) aynı `period` içinde iki tepe üretir, yani her adımda bir kez yükselme olur; `amp` negatif olduğu için gövde yukarı kalkar. Ayak kayıyorsa gövde hızını adım uzunluğu ÷ adım süresi olarak ayarla.

**Göz kırpma:** `{"type": "blink", "layer": "eyes", "every": 3.5}`. İnsanlar dakikada 10–20 kez kırpar ve bir kırpma 0.1–0.4 sn sürer. Konuşurken veya bakış değişince elle bir kırpma eklemek (`times`) canlılık katar.

**Çizerek belirme:** `"line": [{"t": 0, "draw": 0}, {"t": 2, "draw": 1, "ease": "linear"}]`. Dolgulu şekiller için buna bir `opacity` key'i ekle.

**Gün doğumu:** gök için iki katman kullan (`sky-dawn` altta, `sky-day` üstte) ve `sky-day` için `opacity` değerini 0'dan 1'e götür. Güneşi `y` ile tepelerin arkasından kaldır (`easeOutSine`).

---

## 7. Ses: TTS, ElevenLabs, müzik

- **ElevenLabs:** `scripts/voice.py` her replik için bir MP3 ve bir hizalama JSON'u üretir. Spec'e her satır için üç girdi eklenir; üçünde de aynı `t` kullanılır:
  ```json
  "audio":     [{"file": "line1.mp3", "t": 1.5}],
  "lipsync":   [{"layer": "yeniceri-agiz-acik", "closed": "yeniceri-agiz-kapali", "alignment": "line1.json", "t": 1.5}],
  "subtitles": [{"from": "line1.json", "t": 1.5, "speaker": "Yeniçeri"}]
  ```
  Bir sonraki repliğin `t` değeri = önceki `t` + konuşma süresi + 0.3–0.6 sn nefes payı.
- **Çevrimdışı TTS (Windows):** PowerShell'de `System.Speech` ile WAV üretilebilir: `Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; $s.SetOutputToWaveFile("C:\tam\yol\line.wav"); $s.Speak("..."); $s.SetOutputToNull()`. Sistemde kurulu sesler genellikle sadece İngilizcedir. Hizalama dosyası olmadığında ağız için `talk` döngüsünü kullan, ya da `ffmpeg -af silencedetect` ile konuşma aralıklarını bulup `talk.intervals` alanına yaz.
- **Müzik:** konuşma varken müzik sesi 0.15–0.3 arasında olmalı. Sonda `fadeOut` 1.5–3 sn uygundur. Web ve sosyal medya için `"loudness": -14`.
- **Ses dosyası yoksa** video sessiz üretilir. `--no-audio` ile ses tamamen atlanır.

---

## 8. Kontrol ve kalite

- `--preview` (ya da `--contact-sheet`): 1 sn'de bir kare (film 16 sn'den uzunsa 2 sn), zaman damgalı ızgara, artı 8 fps bir GIF. Aralığı `--every 0.5` ile değiştirebilirsin.
- `--strip 3.0 4.2 [--strip-step 0.1]`: tek bir aksiyonu kare kare görmek için (anticipation var mı, overshoot görünüyor mu, ağız doğru anda açılıyor mu).
- `--still T`: tek kare PNG.
- **Uyarılar (render'ı durdurmaz):**
  - altyazı ekranda `max(1.8 sn, konuşma + 0.6 sn)` süresinden kısa kalıyorsa (elle yazılmış altyazıda yaklaşık 15 karakter/sn ölçüsü kullanılır)
  - ortadaki başlık kartı 4 sn'den kısaysa
  - render sonrası `blackdetect` 1 sn'den uzun siyah bir bölüm bulursa (genellikle unutulmuş bir fade ya da görünmez kalmış bir katman demektir)
  - spec'te bilinmeyen alan varsa
- **Hatalar (render'ı durdurur):** SVG'de bulunmayan id (mevcut id'ler listelenir), bilinmeyen ease ya da loop türü, sayfadaki herhangi bir JS hatası, eksik ses ya da hizalama dosyası.
- `--dump`: normalize edilmiş spec'i yazdırır (plan başlangıç zamanları, kanallar, lip-sync aralıkları).
- `qa.py spec.json [--mp4 film.mp4]`: her sahne SVG'sine `svglint`, spec doğrulama, okuma süresi, orta karede çalışma zamanı hatası, MP4 süresi ve ses yüksekliği (−14 LUFS ±1.5) kontrollerini tek listede verir (✔ / ! / ✖). Resim için `qa.py scene.svg --focus x,y,w,h`.

**Hız ve kalite seçenekleri:**
- `--scale 0.5` taslak render verir.
- `--frame-format png` kayıpsız kare kullanır; varsayılan `jpeg` (q92) yaklaşık 2–3 kat daha hızlıdır.
- `--workers N` kare aralığını N tarayıcı sürecine böler. Parçalar yeniden kodlanmadan birleştirilir, ses en sonda eklenir. Kısa filmlerde açılış maliyeti yüzünden kazanç azdır (demoda 15 sn'den 12 sn'ye indi). Bir worker düşerse biten parçalar `.<ad>.parts/` klasöründe kalır; aynı komutu yeniden çalıştırınca yalnız eksik aralıklar render edilir (spec ya da seçenekler değiştiyse eski parçalar atılır).
- `--crf` ve `--grain` spec'teki değerlerin üzerine yazar.

---

## 9. Sorun giderme

| Belirti | Çözüm |
|---|---|
| `id(s) not found in SVG` | id yazımını kontrol et. Hata mesajı SVG'deki mevcut id'leri listeler. Yorum satırları içindeki id'ler sayılmaz. |
| Parça yanlış yerden dönüyor | Pivotu açıkça ver: `"pivot": [x, y]` (ebeveyn koordinatı) ya da `data-pivot`. Grubun bir `transform` niteliği varsa varsayılan pivot onun yerel (0,0) noktasıdır. |
| İç içe grupta pivot kaymış | Alt grubun pivotu **ebeveyn grubun** koordinatlarındadır. Ebeveyni `translate(...)` içinde çizdiysen pivotu da o yerel sisteme göre ver. |
| Paralaks katmanının kenarı açıkta kalıyor | Katmanı viewBox'tan daha geniş çiz (taşma payı) ya da paralaks değerini 1'e yaklaştır. |
| Kamera sahnenin dışını gösteriyor | viewBox SVG'nin çizili alanı içinde kalsın. Alternatif olarak `background` rengini sahneye uygun seç. |
| Zoom ilerledikçe hızlanıyor ya da yavaşlıyor gibi | Genişlik zaten logaritmik interpole edilir; yine de ease'i `easeInOutSine` ya da `linear` yap. |
| Ağız hiç açılmıyor | `lipsync.t` ile `audio.t` aynı olmalı. Açık ağız katmanının id'sini ve hizalama dosyasının biçimini kontrol et. Ünlü yoksa (ör. sadece "hmm") ağız açılmaz. |
| Altyazı çok kısa uyarısı | `t1` değerini uzat ya da cümleyi böl. |
| `could not launch a Chromium browser` | `python -m playwright install chromium` çalıştır ya da `--browser chrome` / `--browser msedge` kullan. |
| `ffmpeg not found` | ffmpeg'i PATH'e ekle. |
| Renkler soluk ya da farklı | Çıktı BT.709 ve TV aralığında etiketlenir. Kayıpsız kare için `--frame-format png` dene. |
| Render yavaş | `--scale 0.5` ile taslak al, `--workers 2-4` kullan, gereksiz `filter` (blur, turbulence) katmanlarını azalt. |
| Uzun filmde (40+ plan) altyazı, başlık, letterbox ya da fade görünmüyor | Eski `film.py`'de planlar `z-index: index+1` alıyordu, kaplamalar ise sabit 40–50'deydi; 40. plandan sonra planlar kaplamaları örtüyordu. Kaplamalar artık 100000+ katmanında; `film.py`'yi güncelle. |
| Türkçe karakterler bozuk | SVG ve JSON dosyaları UTF-8 olmalı. Altyazı fontu `subtitleStyle.font` ile değiştirilebilir. |

---

## 10. Teknik notlar

**Neden SMIL, CSS animasyonu ya da GSAP değil?** Bu yaklaşımların hepsi gerçek zamanlı çalışır; ekran görüntüsü alınan an kaymaya açıktır. Playwright'ın screencast'i de tarayıcının ürettiği kare hızına bağlıdır. Burada saat bizde: her kare için `applyFrame(t)` çağrılır, ardından ekran görüntüsü alınır (puppeteer-capture benzeri "istek üzerine kare" mantığı). SVG'deki mevcut SMIL ve CSS animasyonları da `pauseAnimations()`, `setCurrentTime(t)` ve `animation.currentTime` ile bu saate bağlanır.

**Transform zinciri:** her katmana şu sıra uygulanır: `[paralaks] translate(x, y) translate(p) rotate skew scale translate(−p) [blink] özgün-transform`. Öteleme ve pivot ebeveyn koordinatlarındadır.

**Kodlama:** kareler `image2pipe` üzerinden ffmpeg'e gider, `libx264` ile `yuv420p`, BT.709, `+faststart` ayarlarıyla kodlanır ve her oynatıcıda açılır.

---

## Kaynaklar

- Animasyonun 12 ilkesi: https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation · https://cssanimation.rocks/principles/ · https://www.smashingmagazine.com/2011/09/14/the-guide-to-css-animation-principles-and-examples/ · https://openclassrooms.com/en/courses/5625816-create-modern-css-animations/5794716-apply-the-12-principles-of-animation-to-the-web
- Easing: https://web.dev/articles/the-basics-of-easing · https://easings.net/ · https://docs.rs/simple-easing/1.0.0/src/simple_easing/back.rs.html
- Squash & stretch / hacim koruma: https://education.siggraph.hosting.acm.org/static/HyperGraph/animation/character_animation/principles/squash_and_stretch.htm · https://learn.toonboom.com/modules/animation-principles/topic/squash-and-stretch-principle · https://www.joshwcomeau.com/animation/squash-and-stretch · https://www.ibm.com/design/language/animation/classic-principles
- SVG animasyon yöntemleri (SMIL / CSS / JS, transform-box): https://dev.to/alphashark/animating-svgs-without-a-library-what-actually-works-2508 · https://www.smashingmagazine.com/2025/05/smashing-animations-part-3-smil-not-dead/ · https://motion.dev/docs/svg-animation · https://www.creativebloq.com/javascript/css-js-smil-animations-21514229
- viewBox kamera: https://developer.mozilla.org/en-US/docs/Web/API/SVGSVGElement/viewBox · https://thomaswilburn.github.io/viz-book/svg-viewbox.html · https://svg.bradwoods.io/
- Cut-out rig ve pivotlar: https://docs.godotengine.org/en/stable/tutorials/animation/cutout_animation.html
- Karagöz tasvirleri ve mafsallar: https://ich.unesco.org/en/RL/karagz-turkish-shadow-theatre-00180 · https://www.atlasobscura.com/articles/istanbul-turkey-shadow-theater-puppets · https://en.wikipedia.org/wiki/Karagöz_and_Hacivat
- Ken Burns ve multiplane paralaks: https://en.wikipedia.org/wiki/Ken_Burns_effect · https://en.wikipedia.org/wiki/Multiplane_camera · https://helpx.adobe.com/be_en/animate/desktop/using/layer-depth.html · https://tvtropes.org/pmwiki/pmwiki.php/Main/KenBurnsPan
- Storyboard / shot list: https://www.studiobinder.com/blog/shot-list-template/ · https://vimeo.com/blog/post/how-to-make-a-shot-list · https://www.adorama.com/alc/how-to-shot-list
- Yürüyüş döngüsü: https://en.wikipedia.org/wiki/Walk_cycle · https://www.adobe.com/creativecloud/animation/discover/animation-walk-cycle · https://www.pluralsight.com/blog/tutorials/12-steps-walk-cycle-animation
- Lip-sync / visemeler: https://download.autodesk.com/global/docs/softimage2014/en_us/files/face_lipsync_AboutPhonemesandVisemes.htm · https://developers.meta.com/vr/documentation/unity/audio-ovrlipsync-viseme-reference/ · https://frameo.ai/en/learn/animation-mouth-chart
- Göz kırpma süresi ve sıklığı: https://en.wikipedia.org/wiki/Blink · https://pubmed.ncbi.nlm.nih.gov/18565090/
- Deterministik kare yakalama: https://github.com/alexey-pelykh/puppeteer-capture · https://playwright.dev/python/docs/api/class-screencast
- ffmpeg (pipe, yuv420p, ses ve -shortest, xfade): https://trac.ffmpeg.org/wiki/Slideshow · https://lists.ffmpeg.org/pipermail/ffmpeg-user/2015-July/027528.html · https://trac.ffmpeg.org/wiki/Xfade · https://ayosec.github.io/ffmpeg-filters-docs/8.0/Filters/Video/xfade.html
- Windows TTS: https://learn.microsoft.com/en-us/previous-versions/office/developer/speech-technologies/dd167639(v=office.14) · https://learn.microsoft.com/en-us/archive/technet-wiki/24988.creating-audio-files-using-powershell
