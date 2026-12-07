# Lemo-Opuscar notları (paint-ai için)

Kaynak: **Lemo-Opuscar by Lemomo (LemoLab)** — <https://github.com/lemomo-ai/lemo-opuscar>
(galeri: <https://lemomo-ai.github.io/lemo-opuscar/>). İnceleme tarihi: 2026-12-07; `main` ve `directory` dalları.

> Bu belge projenin **fikirlerini kendi cümlelerimizle** özetler. Lemo-Opuscar'ın Markdown dokümanları
> CC BY-NC 4.0 lisanslıdır; metinlerini paint-ai'ye kopyalamıyoruz (ayrıntı: "Lisans ve atıf" bölümü).
> Depodaki hiçbir kod çalıştırılmadı; yalnızca okundu.

---

<!-- toc -->
## İçindekiler

- [1. Proje nedir?](#1-proje-nedir)
- [2. Mimari ve dosya yapısı (`main`)](#2-mimari-ve-dosya-yapısı-main)
- [3. İş akışı (adım adım)](#3-iş-akışı-adım-adım)
- [4. Teknik hat: "resim zamanın fonksiyonudur"](#4-teknik-hat-resim-zamanın-fonksiyonudur)
- [5. Yönetmenlik kuralları (DIRECTOR.md'den damıtılmış)](#5-yönetmenlik-kuralları-directormdden-damıtılmış)
- [6. Stil promptu şablonu (11 bölüm)](#6-stil-promptu-şablonu-11-bölüm)
- [7. Çizim stillerinden SVG'ye taşınabilecek teknikler](#7-çizim-stillerinden-svgye-taşınabilecek-teknikler)
- [8. Öz-eleştiri / kalite kontrol döngüsü](#8-öz-eleştiri--kalite-kontrol-döngüsü)
- [9. Kullanıcının kendi stili akışı (MY-STYLES)](#9-kullanıcının-kendi-stili-akışı-my-styles)
- [10. Dallar arasındaki fark](#10-dallar-arasındaki-fark)
- [11. Lisans ve atıf](#11-lisans-ve-atıf)
- [12. paint-ai'ye eklenecekler](#12-paint-aiye-eklenecekler)
- [13. Alınmayacak / bize uymayanlar](#13-alınmayacak--bize-uymayanlar)
<!-- /toc -->

## 1. Proje nedir?

- Claude Code için bir **"kodla film yapma" stil kütüphanesi + skill/plugin**. 15 kategoride **99 film stili** var
  (suluboya, impasto yağlıboya, çocuk kitabı pastel boya, tek çizgi, kentsel eskiz, mürekkep, ukiyo-e, gravür,
  blueprint, piksel RPG, 3D minyatür, uydu brifingi, veri haritası vb.).
- Her stil = bir **stil promptu** (`styles/<slug>/STYLE.md`) + **kodla yapılmış bir demo film** (`DEMO.md` + `demo/`).
  Video modeli, stok görüntü yok: her kare bir web sayfasında Canvas 2D / WebGL / three.js ile çiziliyor,
  headless Chrome (Playwright) ile kare kare yakalanıyor, ffmpeg ile MP4'e dönüştürülüyor.
- Kullanıcı bir stil ve **kendi konusunu** söylüyor ("watercolor stilinde ailemizin kahve çiftliği hakkında 45 sn'lik film,
  sıcak kadın anlatıcı"); ajan yönetmen gibi davranıp tretman yazıyor, kareleri çiziyor, özgün müzik/efekt üretiyor,
  TTS anlatım yapıyor, miksliyor ve MP4 + poster + SRT + kaynak kodu teslim ediyor.
- Ayrıca kullanıcının bir stili **kendine uyarlaması** veya **boş sayfadan yeni stil yaratması** için ayrı bir akış var
  (`MY-STYLES.md`); kalıcı stiller `~/lemo-my-styles/` altında saklanıyor.
- Popüler bir depo (~26 bin yıldız), Claude Opus 5.5 ile ayarlanmış; README "effort: high" öneriyor.
  Bir filmin 30–60 dakika ve ciddi token harcadığını açıkça söylüyor.

## 2. Mimari ve dosya yapısı (`main`)

| Yol | Görevi |
|---|---|
| `AGENTS.md` (CLAUDE.md bunu `@` ile içe alıyor) | Ajan için giriş noktası: istek türüne göre hangi dokümana gidileceği, başlangıç soruları, iş akışı |
| `DIRECTOR.md` | Yönetmenlik yöntemi: brief, benchmark, hikâye, tretman, görünümü kanıtlama, ses, ritim, kamera, performans, sık hatalar, teslim öncesi kontrol, telif kırmızı çizgileri |
| `TECHNIQUE.md` | Teknik hat: "resim zamanın fonksiyonudur" sözleşmesi, tek zaman çizelgesi, ses/müzik/miks, inceleme döngüsü, 3D ve karakter rig notları, varlık/kredi kuralları |
| `MY-STYLES.md` | Kullanıcının kendi stilini planlama/yazma/kanıtlama/saklama akışı |
| `MAINTAINING.md` | Kütüphaneye stil ekleme (sadece sahibi), kalite kapıları, yayın, `directory` dalının üretimi |
| `styles/_template/STYLE.md` | 11 bölümlük stil promptu şablonu (aşağıda) |
| `styles/<slug>/` | `STYLE.md`, `DEMO.md`, `style.json` (metadata), `demo/` (kaynak, `build.sh`, `CREDITS`), poster, SRT |
| `core/render/` | `still.mjs` (inceleme kareleri), `video.mjs` (paralel kare yakalama), `events.mjs`, `readcheck.mjs` (okuma süresi kontrolü), `sheet.py` (kontakt sayfası), `srt.py`, `mux.sh` (ses+görüntü, loudnorm) |
| `core/lib.js` | Tohumlu rastgele (`mulberry`), `hash`, `vnoise`, easing'ler (`ss`, `eio`, `eo`, `ei`, `back`, `spring`), monoton kübik keyframe (`monotone`, `track`), zarf `env` |
| `core/tts/` | Kokoro (offline, İngilizce), edge-tts (online, Çince), `asr_check.py` (faster-whisper ile seslendirmeyi geri yazıya çevirip doğrulama) |
| `core/audio/` | `sfx.py` (prosedürel foley), `sampler.py` (ücretsiz örnek kütüphanelerinden enstrüman), `pluck.py` (Karplus–Strong telli çalgı) |
| `core/image/gen_image.py` | ✦ işaretli 3 stil için kullanıcının kendi görüntü üreticisi (Codex CLI) — diğer stiller hiç kullanmıyor |
| `plugin/skills/lemo-opuscar/SKILL.md` | İnce bir skill: `setup.sh` ile kütüphaneyi `~/lemo-opuscar`'a klonlar/günceller, sonra ajanı `AGENTS.md`'ye yönlendirir |
| `styleboard/` | Galeri sitesinin üreticisi (bizi ilgilendirmiyor) |

Bağımlılıklar: Node 20+, ffmpeg 7+ (6.x loudnorm'da ses süresini yanlış raporluyor), Python 3.11+ (numpy, scipy,
soundfile, soxr, pillow), `playwright-core` + headless Chromium, 3D için `three`. Ses katmanı isteğe bağlı kademeler
halinde kuruluyor (çekirdek ~350 MB, ses +0.55 GB, müzik +140 MB, örnek kütüphaneleri 70–400 MB).

## 3. İş akışı (adım adım)

1. **Başlangıç.** Kullanıcının kayıtlı kendi stilleri varsa önce onlara bak. Kullanıcı hiçbir şey yazmadan skill'i
   başlattıysa önce dil sorulur, sonra tek soruyla "giriş yolları" sunulur (kütüphane stiliyle film / stili uyarla /
   sıfırdan stil / kendi stilimle film).
2. **Stil bulma.** İsim (İngilizce/Çince) ya da klasör adıyla eşleştir; net değilse en yakın 2–3'ü göster.
   Stil seçilmemişse konuya uygun 2–3 öner, tam listeyi mesajda göster, galeri linkini ver, ismi yazmasını iste.
3. **Brief — tek tur soru.** Tek mesajda: ajanın kendi karar veremeyeceği konu bilgileri (gerçekler, şart olan isim/logo),
   kullanıcının kendi malzemesi (ses kaydı, müzik, foto, logo, font), film dili, storyboard isteyip istemediği
   (varsayılan: hayır), makinede eksik sistem araçları. **Cevaptan sonra bir daha soru sorulmaz**; boşluklar makul
   varsayılanlarla doldurulur, brief birkaç satırda özetlenip işe başlanır.
4. **Tretman önce, demo sonra.** `TREATMENT.md` yazılır: 3 aday yapı + seçim gerekçesi, logline ve kurgu
   (kurulum → dönüm → son), benchmark (öğrenilecek / alınmayacak), çekim listesi (kadraj, açı, kamera hareketi, süre,
   **neden**), saniye saniye beat sheet, cue map (tempo, ölçü ızgarası, her kesme/aksiyon/altyazının düştüğü vuruş),
   ses tasarım tablosu, altyazı/başlık tasarımı. Stilin demo filmi **ancak bundan sonra** ve sadece teknik öğrenmek için
   açılır — hikâyesi, çekimleri, zaman çizelgesi asla kopyalanmaz.
5. **Görünümü kanıtla.** Karakter varsa model sheet (dönüş, 3–4 ifade, 2–3 poz, palet) + 2 stil karesi; yoksa filmden
   3 stil karesi (biri "imza" çekimi). **Gerçek çizim koduyla** render edilip `STYLE.md`'ye karşı kontrol edilir.
6. **Storyboard (yalnızca istenirse).** 6–9 kilit çekim tek sayfada (çekim no, kadraj, süre, replik), onay beklenir.
   İstenmediyse durulmaz.
7. **Üretim.** Ses → ses kontrolü → müzik (paralel) → animasyon → miks → render.
8. **Öz-kontrol ve teslim.** İnceleme döngüsü (aşağıda), **tek düzeltme turu**, sonra teslim:
   `<ad>.mp4`, `poster.jpg`, `.srt`, `TREATMENT.md`, `CREDITS`, tek komutluk `build.sh` ile kaynak.

## 4. Teknik hat: "resim zamanın fonksiyonudur"

Her film, şunları dışa açan bir `index.html`:

- `window.DUR` — saniye cinsinden süre
- `window.render(t)` — t anındaki kareyi **deterministik** çizer
- `window.READY = true` — fontlar ve görseller yüklenince
- `window.EV = [{t, type, …}]` — (opsiyonel) ses/cue olayları; mikser bunları okuyup efektleri tam karesine koyar
- `window.TEXTS(t)` — (opsiyonel) o an ekrandaki tüm metinler ve kutuları; okuma süresi kontrolü için

Güvenilirlik kuralları (bizim için de geçerli):

- `Date.now()` yok, tohumsuz `Math.random()` yok, bir önceki kareden taşınan durum yok → **her kare tek başına,
  herhangi bir sırada, herhangi bir worker'da** render edilebilir. Prosedürel şekiller sabit tohumla üretilir;
  `render(t)` içinde rastgele bir şey üretilecekse mutlaka sabit tohumla sarılır, yoksa paralel worker'lar farklı çizer.
- Kamera ve takip eden efektler (iris, zoom, spot ışık) **tek bir dünya→ekran fonksiyonundan** geçer; ekran koordinatı
  elle yazılmaz.
- "İkişerli" (12 fps) animasyon gereken stillerde bile **kamera ve ışık her karede yumuşak** kalır; kademeli kamera
  takılma gibi görünür.
- Bitmiş nesneler sprite olarak önbelleğe alınır; sadece o an "boyanan" şey vuruş vuruş çizilir.

Yakalama (`core/render/video.mjs`, MIT): süreyi N worker'a böl, her worker kendi tarayıcısını açar,
`render(f/FPS)` çağırır, **JPEG ekran görüntüsünü** (kalite 95) doğrudan `ffmpeg -f image2pipe -c:v mjpeg -i -`
borusuna yazar (libx264, CRF 14); en sonda segmentler `concat -c copy` ile kayıpsız birleştirilir. Hızın üç sırrı:
JPEG ekran görüntüsü, worker başına bir tarayıcı, **film grenini sayfada değil ffmpeg'de eklemek** (sayfada çizilen
gren her kareyi sıkıştırılamaz ve yavaş yapar). Ayrıca: sayfa hatası/yüklenemeyen script'te render'ı anında durdur,
`READY` 20 sn gelmezse ipucu bas, kayıp WebGL bağlamını yakala (boş kare üretmektense başarısız ol), çıktı dosyasına
kilit koy, yarım dosya bırakma.

Mastering (`mux.sh`): iki geçişli `loudnorm` ile **−14 LUFS**, true-peak ≤ −1 dBTP, opsiyonel gren, ölçülen
loudness'ı yazdırır; sessiz/eksik/bozuk sesi reddeder.

**Tek zaman çizelgesi** (`timeline.js` → JSON): bölümler, tempo, vuruşlar, "hit" noktaları tek dosyada; müzik,
mikser, altyazı ve kontroller aynı sayıları okur. Bir script her görsel vuruşun müzik cue'suna kaç ms uzak düştüğünü
ölçer (hedef 0 ms).

## 5. Yönetmenlik kuralları (DIRECTOR.md'den damıtılmış)

- Değerlendirme sırası: **ses, ritim, kamera, yönetmenlik**; güzel kareler sadece başlangıç.
- Varsayılanlar: 30–60 sn, 1920×1080, 24 fps, kullanıcının dilinde ses + gömülü altyazı + `.srt`, −14 LUFS.
- **Benchmark**: yazmaya başlamadan bu stil *ve bu konu* için 1–2 referans eser seç; "neyi öğren" (kompozisyon, tempo,
  kamera dili, renk mantığı) ve "neyi alma" (karakter, tasarım, melodi, belirli çekim, logo, font) listesi yaz.
- **Hikâye**: tek özne, tek amaç, tek dönüm. İlk 3 saniyede kanca. Başa yankılanan son (kitap ayracı, ölçek ifşası,
  ikinci denemede doğru yapma). **Tek bir "doğal hamle"** — sadece bu malzemenin yapabileceği bir an (katlanan kâğıdın
  geçişe dönmesi, mürekkebin yeni sahneye yayılması) — duygusal zirveye konur. Fazlalığı kes: küçük resimde okunan
  tek şaka, okunamayan üç şakadan iyidir.
- **İlk akla gelen fikir genelde stilin klişesidir**: 3 aday yapı yaz, açılış/kapanış imgesini konudan türet.
- **Ses filmin yarısı**: görünen her eylemin sesi var (malzemesine uygun: kâğıt, ahşap, metal, mürekkep, cam);
  üç katman (ambiyans, foley, müzik); dönüm/zirve öncesi **en az iki gerçek sessizlik**, sessizlikten sonraki ilk ses
  filmin en önemli seslerinden biri; en az iki kez J-cut/L-cut ile sesli geçiş; jenerik "piyano + yaylı" yok.
- **Ritim**: önce müzik ızgarası; tempoyu değiştir (hızlı/yavaş, bir belirgin ivmelenme, bir "nefes" anı); her vuruşta
  kesme yapma.
- **Okuma süresi kuralları**: altyazı ≥ 1.8 sn ve ≥ konuşma + 0.6 sn; animasyonla gelen metin bittikten sonra
  yaklaşık (harf ÷ 15 + 1.5) sn tutulur; başlık kartı ≥ 4 sn. Hız istiyorsan ekrandaki kelimeyi azalt, okuma bitmeden kesme.
- **Kamera**: en az 4 farklı kamera hareketi ve gerçek kadraj değişimi (2D'de de: push, pull, parallax, odak kaydırma,
  çerçeve içinde çerçeve); akılda kalacak **tek imza çekimi**; geçişler **malzemenin kendisinden** (sayfa çevirme,
  büyüyen oyma çizgi, yayılan mürekkep) ve tutarlı bir dil olarak — varsayılan fade/hard cut'tan kaçın. Kilit anlarda
  özne kadraj yüksekliğinin en az 1/3'ü.
- **Performans**: her anlamlı harekette hazırlık–eylem–takip; pozlar keyframe + easing ile karışır, `if` ile poz
  değiştirilmez (bilinçli tek karelik komik "pop" hariç); tutulan eşya iki avucun arasında; yuvarlanan nesne
  mesafe ÷ yarıçap kadar döner; kilit eylemler 0.2 sn aralıklarla büyütülmüş karelerle kontrol edilir; ifadeler son
  boyutta kontrol edilir — "endişeli" ile "kızgın" arasında sadece kaş yönü fark eder.
- **En sık görülen hatalar**: özne çok küçük/uzak/kenara yapışık; okunamayacak kadar karanlık ya da aynı renk üstüne
  aynı renk; altyazının özneyi örtmesi; çok hızlı geçen şaka/başarısızlık; geçişlerde boş kare; kamera hareket ettikten
  sonra özneyi takip etmeyen zamanlı efekt.
- **"Demonun aynısı olmasın" testi**: yapı, açılış, imza çekimi, kamera yolu, müzik şekli, son — altıdan en az dördü
  demodan farklı olmalı.
- **Telif kırmızı çizgileri**: referanslar sadece dilbilgisi öğretir; karakter, tasarım, melodi, çekim, logo, yazı
  tipi tasarımı kopyalanmaz; kullanıcı hakkı olduğunu söylemedikçe gerçek marka/eser/logo yerine kurgusal karşılık çizilir.

## 6. Stil promptu şablonu (11 bölüm)

Her `STYLE.md` sadece **her filmde değişmeyen** şeyleri tutar (6–11 KB); hikâye, beat tablosu, BPM, demo paleti,
bitiş kartı `DEMO.md`'ye gider. Bölümler sabit numaralı:

1. **Öz ve ne olmadığı** — tek bakışta stili tanıtan 3–5 özellik + karıştırıldığı stillerle sınır ("suluboya değil,
   çünkü…").
2. **Malzeme ve render** — fiziksel ortam ve kodun onu nasıl taklit ettiği (katmanlar, blend modları, gürültü);
   hangi efekt dünyaya sabit, hangisi ekran uzayında.
3. **Renk mantığı** — palet değil kurallar: kaç ton, nötr zemin ne, vurgu neye ayrılmış, neye asla renk verilmez;
   en fazla bir örnek palet.
4. **Yazı ve altyazı** — lisanssız fontlar, roller, boyut aralıkları, altyazının stil dünyasına nasıl ait olduğu.
5. **Hareket kalitesi** — fps ve kademelendirme, easing aileleri, ağırlık, titreme, nesnelerin beliriş/kayboluşu,
   **neyin asla hareket etmediği**.
6. **Kamera dili** — rota değil kelime dağarcığı: Hareket | Ne ifade eder | Neye hizmet edebilir tablosu.
   İzinli/yasak geçişler.
7. **Ses paleti** — enstrümanlar, foley malzemeleri, ambiyans, sessizliğin kullanımı, miks karakteri.
8. **Doğal hamleler** — sadece bu ortamın yapabileceği anlar menüsü; her biri için "şuna uyar: …" ile demodan
   uzak 3+ örnek.
9. **Ortamın tuzakları** — ortamdan kaynaklanan hatalar ve çözümleri.
10. **Motor** — `demo/` içindeki yeniden kullanılabilir tarifler, ana fonksiyonlar, demoda olmayan bir şeyi çizen
    minimal örnek.
11. **Varyasyon alanı** — her filmde ajanın karar verdikleri + demodan uzak 3 yapı, 3 açılış, 3 son.

## 7. Çizim stillerinden SVG'ye taşınabilecek teknikler

Lemo-Opuscar çoğunlukla Canvas 2D/WebGL kullanıyor; aşağıda her tekniğin **SVG karşılığını** da not ettim.

### Suluboya (watercolor)
- Kâğıt her şeyin altında ve aynı zamanda **silgi**: kâğıt renginde sis bantları nesneleri "siler".
- **Vektör kontur yok**; her şey tek tek fırça vuruşu: değişken genişlikli şerit (profil: başta kalın/incelen, yaprak
  şişkinliği, düz, uç, gövde) + ±%22 gürültülü genişlik + yarı opak gövde + 3–9 ince **kıl izi** (rastgele kesikli,
  erken biten → "kuru fırça beyazı").
- **Yıkama**: aynı poligon 3 geçişte, köşeleri titretilmiş, her biri 1/3 opaklıkta → geçişlerin uyuşmadığı kenarlar
  koyulaşır (pigment birikmiş kenar).
- Saf beyaz boyanmaz; ışık = boyanmamış kâğıt. Koyuluk = daha çok geçiş, üstüne koyu pigment değil. Sahne başına
  3–5 ton + mürekkep; tekrar eden tek bir öğeye ayrılmış **tek vurgu rengi**. Harita/veri rampaları 4–6 banda
  kuantalanırsa boya gibi, sürekli rampa yazılım gibi görünür.
- Nesneler **yapıdan detaya** kendini boyar (gövde → dallar → yapraklar). Sallanma sadece nesne bittikten sonra
  (küçük yatay skew, iki sinüs toplamı).
- Tuzaklar: kadraj dışına yeterince uzamayan yıkama şeritleri; tuval kenarında biten yarı saydam yıkamanın sert dikişi
  (kadrajın altına uzat, kâğıda gradyanla erit).
- **SVG karşılığı**: vuruşu `stroke` yerine **doldurulmuş poligon** olarak üret (merkez çizgi + normal yönünde değişken
  yarı genişlik); kıl izleri ince `path` + `stroke-dasharray` (tohumlu düzensiz desen); yıkama için aynı `path`'i 3 kez,
  her seferinde tohumlu titreşimle ve `opacity≈.2`, `mix-blend-mode:multiply`; kenar düzensizliği için
  `feTurbulence` + `feDisplacementMap` (küçük `scale`).

### Impasto yağlıboya
- **Önce değer planı**: sahneyi en az 3 değerli düz illüstrasyon olarak tasarla, sonra vuruşa çevir; 480 px genişlikte
  okunmuyorsa hiçbir fırça işi kurtarmaz.
- Vuruş boyutu önem ve derinliğe göre (gökte iri, yüz/kenarda ince); **vuruşlar şekil grupları arasında taşmaz** →
  siluet net kalır. Altına bulanık ince "alt boya" konur ki tuval kontur gibi görünmesin.
- Yansımalar (ıslak zemin, cam, su) dikdörtgen değil, ışığın altında kırık kısa yatay leke yığınları.
- Her karede yeniden tohumlanan vuruşlar "kaynar" → vuruş başına sabit tohum. Gren + sıkıştırma bıçak kenarlarını
  yer → gren yok, süpersample, yüksek bitrate.

### Çocuk kitabı (pastel boya + suluboya)
- Balmumu kâğıdın **diş tepelerine** tutunur; basınç ne kadar dişe ulaştığını belirler (hafif = benekli, ağır = dolu).
- Boyama: zikzak tarama, görünür boşluk, her geçişte farklı basınç, **konturdan birkaç px taşma**; büyük alanlara
  daha açık çapraz tarama.
- Karakterler: yetişkinin çocuk taklidi — yuvarlak kafa (~2.5 baş boy), nokta göz + beyaz parlama, pembe yanak,
  tüp kollar, eldiven eller; **çocuk perspektifi** (insanlar kapıdan büyük).
- Her kare yeni bir çizim gibi hafif **"kaynayan" çizgi** — ama kâğıt dokusu sayfaya sabit, ekrana değil.
- **SVG karşılığı**: dişli doku için `feTurbulence` eşiklenmiş maske (`feComponentTransfer` ile basınca göre eşik);
  kaynama için `feTurbulence seed` değerini kare grubuna göre değiştir (ör. her 2 karede bir, deterministik).

### Tek çizgi (one-line)
- Tüm film **tek kesintisiz çizgi**; kalem hiç kalkmaz. Bölümler SVG path dizgileri olarak yazılır, yay uzunluğuna
  göre örneklenir, teğet-sürekli bağlayıcılarla birleştirilir, zaman eğriliğe göre ağırlıklandırılır.
- **Tersine tasarım**: önce son resmi çiz, sonra bölümlere ayır; her bölüm yakın planda kendi sahnesi, uzakta son resmin
  bir parçası olsun. Son resmin her bölgesi **bir kez** çizilir; bağlayıcılar resmin doğal çizgilerine düşmeli,
  yoksa kırışık/sakal gibi okunur. Topolojiyi Euler yolu gibi planla; üzerinden geri geçmek görünmez ve serbesttir.
- Mürekkep genişliği hıza bağlı basınç: hızlı = ince, yavaş = kalın; durulan yerde damla şeklinde (yuvarlak değil —
  yuvarlak ben gibi okunur) leke.
- Uzaklaşırken çizgi incelip kurşun kalem eskizine dönmesin → ekran uzayında **minimum çizgi kalınlığı**.
- Kalem hiç çizilmez; sadece yumuşak gölgesi ve küçük temas noktası.
- **SVG karşılığı**: `pathLength="1"` + `stroke-dasharray="1"` + `stroke-dashoffset = 1 − ilerleme` ile çizilme;
  ayrıntılı kontrol için tarayıcıda `getTotalLength()` / `getPointAtLength()` ile örnekle.

### Kentsel eskiz (kalem + suluboya)
- İki katman **ayrı kalır**: ince, neredeyse sabit kalınlıkta sepya mürekkep (köşelerde birkaç px taşar, uzun
  çizgilerin üçte biri–yarısında küçük boşluk, ima eder, tarif etmez) + üstte **1–3 px kaydırılmış** saydam suluboya
  (bazen taşar, beyaz "rezervler" bırakır, kenarları kurumuş koyu).
- Sayfa kenardan kenara boyanmaz; resim yaprak büyüklüğünde lekelere ve beyaz deliklere dağılarak biter, el yazısına
  pay bırakır.
- Gölge tarafı soğuk mor-gri ile ~%45 karışım; uzak bloklar pus rengiyle ~%50.
- Renk "varış alanı": her pikselin rengin ona ulaştığı bir zamanı var; ıslak ön cephe, pürüzlü kenar.

### Mürekkep (sumi-e / ink wash)
- **Beş mürekkep tonu** tablosu (yanık ~.96, koyu ~.82, ağır ~.60, açık ~.34, berrak ~.16 opaklık) ve her birinin kullanımı.
- "Yüklü vuruş": kıllar bir tarafta daha koyu → vuruş kendi konturunu taşır, vektör gibi görünmez.
- Su = boş kâğıt; figürler bir soluk gövde lekesi + iki yüklü vuruş.
- Kaligrafi: font sadece **iskelet**; merkez çizgisi vuruş sırasıyla izlenir.
- Tuzak: paralel yarı saydam vuruşlar "org boruları" gibi görünür → bir taban kütle + iki yüklü vuruş.

### Renkli kalem bilim illüstrasyonu
- Dört kalem katmanı sırayla: yan uçla yumuşak dolgu → nesneyi takip eden kısa paralel tarama yamaları → gölgede
  soğuk çapraz tarama → en koyu aksanlar.
- Tuzaklar: ekrana sabit tarama (nesneler "camın altından" kayıyor gibi), her kare yeniden rastgele tarama (titreme),
  bir saniyeden uzun "bekleyen" boş kâğıt (hata gibi okunur), çok etiket/ok (çalışma kâğıdına döner: çekim başına tek etiket),
  geniş planda 1.5 px'den ince çizgiler titrer.

### Çöp adam anlatımı
- Uzuv = tek eğri, eklem **kontrol noktası** (eğri eklemden geçmez, ona doğru büküler); düz parçalı uzuvlar kırık sopa gibi.
- Baş, boynun etrafında döner; yay ile ötelenirse boyundan kopar.
- Figür başına tek çizgi kalınlığı; sahnede boyuta göre √ ile ölçekle.
- Tek vurgu rengi tek anlam taşır; ikinci vurgu kuralı bozar.
- "Slayt" tuzağı: başlık barları, ortalanmış yığılı metin → sunuma döner; kenar boşluğunu koru, kamerayı hareket ettir.
  Ekran başına tek fikir.

### Plotter / çizim makinesi
- Vuruşlar **veri**: mm cinsinden, çizim sırasıyla, kalem etiketli polyline listesi; gerçekçi hız (kalem aşağı
  60–125 mm/s, yukarı 200–300 mm/s). Hızlandırılmış "uçan kalem" animasyon gibi okunur → gerçek hızda tut, aralar arasında atla.
- Mürekkep asla saf siyah değil, multiply; iki kez geçilen çizgi daha koyu.
- **SVG karşılığı**: paint-ai sahnesindeki path'leri çizim sırasına diz, her birine hıza göre süre ver, kalem kaldırma
  süresini (ör. 0.08 sn) ve boşta gezinme süresini ekle → doğal "elle çiziliyor" ritmi.

### Karakter rig notları (genel)
- Omuz dönüş sırası: önce abdüksiyon, sonra fleksiyon (tersi kaldırılmış kolları X yapar).
- Kol kalkınca omuz kuşağı yükselsin/öne gelsin; kolun gövdeyle örtüşen kısmına kontur çizme — kukla dikişi gibi görünür.

## 8. Öz-eleştiri / kalite kontrol döngüsü

- **Kontakt sayfası**: her 1–2 sn'de bir kare, ızgara halinde tek görsel; en az iki tam geçiş.
- **0.2 sn şeritler**: her kilit eylem (el değiştirme, düşme, çarpma) için büyütülmüş kare dizisi.
- Son dosyada: `ffmpeg -af ebur128` (loudness), `blackdetect` (boş kareler), ses varsa whisper ile yeniden yazıya çevirme.
- **Bir kez tam hızda, sesli izle.**
- **Okuma süresi otomatik kontrolü** (`readcheck`): sayfa `TEXTS(t)` ile ekrandaki her metni ve kutusunu bildirir;
  her metin tamamen kadrajda ve değişmeden en az `CJK÷4.5 + diğer÷15 + 1.5` sn (min 1.5) kalmalı; kadraja hiç tam
  girmeyen metin hata; okunması amaçlanmayan metin `pass: true`. Daktilo efektinde bile **tam metin** bildirilir.
- **Tek düzeltme turu**: incelemenin bulduğu her şey tek turda düzeltilir, bir kez daha kontrol edilir; daha büyük
  kalan sorunlar teslimde tek satırla söylenir. Teslimden sonra kullanıcı notları = yeni tur, sadece istenen değişir.
- Stil karesi küçük resim boyutunda okunuyor mu? (impasto: 480 px testi; tek çizgi: tüm yolu tek seferde son ölçekte
  render et).

## 9. Kullanıcının kendi stili akışı (MY-STYLES)

- Ya kütüphane stilini uyarla ya boş sayfadan başla (en yakın stili "teknik taban" seç, en fazla iki stilden hamle ödünç al).
- **Tek mesajda tek soru**, 2–3 seçenek, önerilen ilk ve "(Önerilen)" etiketli, her biri tek satır etkisiyle; son seçenek
  "serbest sohbet". En fazla ~10 soru. "Sen karar ver" denirse önerilenleri listeleyip devam.
- Değişiklik grupları: **güvenle değişir** (palet, yazı, hareket temposu, ses, doğal hamleler) / **karakterini değiştirir**
  (malzeme-render, renk mantığının kendisi, kamera dili) / **değişemez** (öz, motor — bu artık başka bir stildir).
- Belirsiz istekleri seçeneğe çevir: "daha premium" ≈ daha az renk, güçlü açık-koyu kontrast, yavaş hareket, çok boşluk,
  hafif yazı; "daha canlı" ≈ parlak vurgu, vuruşta kesme, zıplayan easing; "daha sakin" ≈ yavaş tempo, uzun tutma;
  "markamız gibi" ≈ marka rengi zemin değil **vurgu**, başlıkta marka fontu, logo açılış ve kapanışta.
- Tur başına en fazla 5 değişiklik; imza hamlesinden en fazla birini değiştir.
- Kanıt: tek stil karesi; uyarlamada **taban solda, yeni sağda** yan yana karşılaştırma. İki turda tutmazsa daha yakın
  taban öner. Sonra 15–30 sn demo, onay, `~/lemo-my-styles/<slug>/` altına `style.json`, `STYLE.md`, `CHANGES.md`
  (bölüm | taban | şimdi | neden), `DEMO.md`, `demo/`, stil karesi ile kaydet; `README.md` dizininde bir satır.

## 10. Dallar arasındaki fark

| | `main` | `directory` |
|---|---|---|
| Amaç | Tam kütüphane + galeri + demo kaynakları; plugin marketplace kaynağı (`.claude-plugin/marketplace.json` → `./plugin`) | Claude plugin dizini için **kendi kendine yeten** yetim (orphan) dal, sürüm 2.0.1 |
| Boyut | ~4.670 dosya, demo filmlerin kaynakları, galeri üreticisi | ~480 dosya: rehberler, 99 `STYLE.md`/`DEMO.md`/`style.json`, `core/`, `tools/`; demo kaynakları, posterler, Poly Haven modelleri yok |
| SKILL.md | `setup.sh` kütüphaneyi GitHub'dan `~/lemo-opuscar`'a **klonlar/günceller** | Kütüphane `skills/lemo-opuscar/library/` içinde gömülü; `setup.sh` onu `~/.lemo-opuscar`'a **kopyalar** — "talimat için hiçbir şey indirilmez" |
| Çince anlatım | edge-tts varsayılan | Kokoro (offline) varsayılan; edge-tts metni Microsoft'a gönderdiği için **kullanıcı onayıyla** |
| Ek | — | `SECURITY.md`, "ne indirir" tablosu ve gizlilik bölümü olan README, demo kaynağı olmadığı için Edit & Documentary stillerinde malzemeyi ajan kendisi bulur |

`directory` dalı `tools/directory.py` ile `main`'den üretiliyor (rehberlere küçük düzenlemeler uygulanarak).
Klonda doğrulandı: `main` 151 commit (son: 26 Kasım 2026), `directory` 14 commit ve `main` ile ortak atası yok
(yetim dal; `.edition` = `2.0.1-2c9bf44d83e0`). Rehber farkları küçük: yol adları (`tools/setup.sh`), demo kaynağı
olmadığına dair notlar, edge-tts onayı ve `MAINTAINING.md` satırının çıkarılması.
Bizim için ders: **skill'in talimatlarını çalışma anında internetten çekme**, her şeyi pakete göm; neyin, nereden,
ne zaman indirildiğini ve hangi verinin dış servise gittiğini README'de tablo halinde yaz.

## 11. Lisans ve atıf

Lemo-Opuscar karma lisanslı (`LICENSE` + makine okunur `REUSE.toml`), telif 23 Kasım 2026'dan beri
SecondFirst Pty Ltd (LemoLab) adına:

- **Dokümanlar** (tüm `*.md`: rehberler, her `STYLE.md`/`DEMO.md`, skill Markdown'ı, görüntü üretim promptları):
  **CC BY-NC 4.0** (ticari olmayan). Ek izin: film yapan kişi/ekip bunları kendi filmleri için okuyabilir, izleyebilir,
  uyarlayabilir ve teslim ettiği proje dosyalarına koyabilir; ama **başkalarıyla paylaşmak, satmak veya ticari bir ürün/
  hizmete (ücretli olsun olmasın) koymak** kapsam dışı → ticari lisans gerekir.
- **Kod** (`core/`, `tools/`, `styleboard/`, `plugin/`, demo kodları): **MIT**.
- **Demo filmler, posterler, kareler**: CC BY 4.0 (üçüncü taraf materyal kendi lisansında).
- **Clawd** karakteri (Anthropic'in) ve üçüncü taraf marka/arayüzler hiçbir lisans kapsamında değil.
- Onların araçlarıyla yapılan filmler kullanıcınındır; atıf gerekmez.

**paint-ai için sonuç:**

1. `STYLE.md`/`DIRECTOR.md`/`TECHNIQUE.md` metinlerini **kopyalama veya çevirip yapıştırma** (çeviri de uyarlamadır;
   paint-ai açık kaynak ve yeniden dağıtılıyor → NC şartı ve paylaşım kısıtı sorun olur). **Fikirleri/yöntemleri** kendi
   cümlelerimizle yazmak serbest (fikirler telifle korunmaz) — bu belge ve aşağıdaki talimatlar bu şekilde yazıldı.
   İyi niyet gereği yine de kaynak gösteriyoruz.
2. Kodlarından bir şey alırsak (ör. `core/lib.js` easing/`monotone`, `readcheck.mjs` mantığı, `video.mjs` worker/pipe
   düzeni) **MIT bildirimini** koru: dosya başına "Adapted from Lemo-Opuscar (MIT), Copyright (c) 2026 SecondFirst Pty Ltd,
   trading as LemoLab, https://github.com/lemomo-ai/lemo-opuscar" satırı ve `LICENSES/` ya da `THIRD_PARTY_NOTICES` içine
   MIT metni.
3. Önerilen atıf satırı (README'ye): "Film iş akışı fikirlerinin bir kısmı Lemo-Opuscar by Lemomo (LemoLab)
   — https://github.com/lemomo-ai/lemo-opuscar — projesinden esinlenmiştir; metinler bize aittir."
4. Clawd, demo filmlerdeki karakterler ve demo görselleri paint-ai örneklerine konmamalı.

---

## 12. paint-ai'ye eklenecekler

Her madde doğrudan SKILL.md'ye veya `docs/film-yapimi.md` / `docs/cizim-turleri.md`'ye eklenebilecek bir talimat
olarak yazıldı. Öncelik sırasına göre. **Not:** liste ilk sürümde yazıldı; maddelerin çoğu artık SKILL.md, `film.py`
ve `qa.py`'de var (ör. B.5 `--preview`/`--strip`, B.7 `stepFps`, G ses hattı). Kayıt olarak duruyor.

### A. Film iş akışı (SKILL.md §3B ve film-yapimi.md)

1. **Tek tur soru kuralı.** Film isteğinde, kendi karar veremeyeceğin her şeyi (konu gerçekleri, şart olan isimler,
   kullanıcının kendi sesi/müziği/fotoğrafı, dil, storyboard isteyip istemediği, eksik araçlar) **tek mesajda** sor;
   cevaptan sonra bir daha soru sorma, kalan boşlukları makul varsayılanla doldur, brief'i 3–4 satırda özetle ve başla.
2. **Varsayılanları yaz.** Film süresi: kullanıcı belirler, paint-ai üst sınır koymaz (Lemo 15–30 sn varsayılan kullanıyor; biz süreyi soruyoruz, krediyle çalışan adımların maliyetini önceden söylüyoruz), 1920×1080 (dikey isterse 1080×1920),
   24 fps, kullanıcının dilinde altyazı + `.srt`, ses varsa −14 LUFS.
3. **Önce `TREATMENT.md`.** Çizmeye başlamadan proje klasörüne yaz: 3 aday yapı + seçim gerekçesi; tek cümle logline;
   kurulum → dönüm → son; 1–2 benchmark eser ("öğren / alma" listesiyle); her çekim için kadraj, açı, kamera hareketi,
   süre ve **neden**; saniye saniye beat sheet; (müzik varsa) cue map.
4. **Hikâye kuralları.** Tek özne, tek amaç, tek dönüm; ilk 3 saniyede kanca; başa yankılanan son; küçük resimde
   okunmayan gag'i çıkar. İlk akla gelen fikri üslubun klişesi say, en az bir alternatif düşün.
5. **Tek "doğal hamle".** Her filmde yalnızca bu üslubun yapabileceği bir an planla (mürekkebin yayılıp sahneyi
   değiştirmesi, minyatür çerçevesinin açılması, ukiyo-e dalgasının geçişe dönüşmesi) ve duygusal zirveye koy.
6. **Kamera kuralları.** En az 3–4 farklı kamera hareketi (viewBox ile push/pull/pan/tilt + katman parallax'ı) ve gerçek
   kadraj değişimi; tek bir imza çekimi; kilit anlarda özne kadraj yüksekliğinin ≥ 1/3'ü; geçişleri üslubun malzemesinden
   yap (sayfa çevirme, mürekkep yayılması, sis/kâğıtla silme), varsayılan fade'i son çare say.
7. **Tempo değişsin.** Hızlı/yavaş dönüşümlü, en az bir ivmelenme veya yavaşlama, bir "nefes" (uzun tutuş). Tek düze
   hızdaki film başarısızdır.
8. **Okuma süresi kuralı.** Altyazı ≥ max(1.8 sn, konuşma + 0.6 sn); animasyonla gelen metin bittikten sonra
   (harf ÷ 15 + 1.5) sn tutulur; başlık kartı ≥ 4 sn. spec.json'daki her metin için bunu otomatik doğrula (aşağıda B.4).
9. **Performans.** Her anlamlı harekete hazırlık–eylem–takip; pozları keyframe + easing ile karıştır, aniden değiştirme;
   eşya iki elin arasında; yuvarlanan nesne mesafe ÷ yarıçap kadar döner; ifadeleri son boyutta kontrol et (kaş yönü!).
10. **"Demo tekrarı" testi.** Bir örnek/şablon filmden yola çıktıysan yapı, açılış, imza çekimi, kamera yolu, müzik şekli,
    son — altısından en az dördü farklı olsun.
11. **Teslim paketi.** Proje klasöründe: `<ad>.mp4`, `poster.jpg` (en güçlü kare), `.srt` (altyazı gömülüyse
    `subtitles_<dil>.srt` adıyla — oynatıcı aynı adlı srt'yi üstüne bindirip çift gösterir), `TREATMENT.md`, `CREDITS`
    (her üçüncü taraf font/ses/görsel + lisansı), SVG/üretici kaynakları ve tek komutluk `build` betiği. Kullanıcıya
    klasörün yerini ve CREDITS'in ne içerdiğini söyle.

### B. Render hattı (scripts/film.py)

1. **Deterministik kare sözleşmesi.** Film sayfası `window.DUR`, `window.render(t)` ve `window.READY` sunsun; her kare
   yalnızca `t`'nin fonksiyonu olsun. `Date.now()`, tohumsuz rastgele, kareden kareye taşınan durum yasak. CSS/SMIL
   animasyonu kullanılacaksa yakalamadan önce `svg.pauseAnimations(); svg.setCurrentTime(t)` ve
   `document.getAnimations().forEach(a => { a.pause(); a.currentTime = t*1000 })` ile zamanı sabitle.
2. **Hızlı yakalama.** Kareleri PNG dosyalarına yazmak yerine Playwright'tan **JPEG (q≈95) ekran görüntüsü** alıp doğrudan
   `ffmpeg -f image2pipe -c:v mjpeg -framerate FPS -i - -c:v libx264 -crf 14-18 -pix_fmt yuv420p` borusuna yaz; uzun
   filmlerde süreyi 2–4 worker'a böl (her worker kendi tarayıcısı ve segmenti), sonunda `-f concat -c copy` ile birleştir.
3. **Gren ffmpeg'de.** Kâğıt/film grenini sayfada her karede çizme (dosya şişer, yakalama yavaşlar); gerekiyorsa
   ffmpeg `noise` filtresiyle ekle. Piksel ve düz vektör üsluplarında hiç ekleme. Statik kâğıt dokusunu ise bir kez
   rasterleştirip `<image>` olarak kullan.
4. **Otomatik kontroller.** film.py'ye: (a) sayfa hatası / eksik dosyada render'ı durdur (yarım MP4 bırakma);
   (b) `READY` gelmezse açıklayıcı hata; (c) `ffmpeg blackdetect` ile boş kare kontrolü; (d) spec'teki her metin için
   okuma süresi kontrolü (metin kutusu tamamen kadrajda mı, yeterince uzun mu); (e) ses varsa `ebur128` ile loudness ölçümü.
5. **Kontakt sayfası + 0.2 sn şeritler.** `film.py --preview` yanında `--sheet` seçeneği: her 1–2 sn'den bir kare ızgarada
   tek PNG; ayrıca belirtilen kilit eylem aralığı için 0.2 sn'lik büyütülmüş şerit. Bunları Read ile açıp incele.
6. **Tek kamera fonksiyonu.** Spec'teki zoom/iris/spot efektleri, altyazı güvenli alanı ve "takip eden" her şey aynı
   viewBox→ekran dönüşümünden geçsin; ekran koordinatını elle yazma.
7. **İkişerli animasyon seçeneği.** Kâğıt kesme, pastel, piksel gibi üsluplarda karakter hareketini 12 fps'e kademele,
   ama kamera (viewBox) her karede yumuşak aksın.

### C. Çizim kalitesi (SKILL.md §3A ve cizim-turleri.md)

1. **Değer planı önce.** Karmaşık sahnede önce 3 değerli düz bir "değer taslağı" render et; **480 px genişlikte** okunmuyorsa
   detaya geçme. Her eleştiri turunda küçük boyut testini tekrarla.
2. **Kontur yerine vuruş (boyalı üsluplar).** Suluboya, sumi-e, pastel gibi üsluplarda `stroke` yerine merkez çizgiden
   üretilen **doldurulmuş, değişken genişlikli şerit** kullan (profil: incelen/şişen/düz/uç); üstüne tohumlu
   `stroke-dasharray`'li 3–9 ince kıl izi koy (kuru fırça beyazı).
3. **Yıkama tekniği.** Suluboya alanını aynı şekli 3 kez, her seferinde tohumlu küçük köşe titreşimiyle ve ~1/3 opaklıkla
   `multiply` modunda çiz → kenarlar kendiliğinden koyulaşır. Yarı saydam yıkamaları kadraj kenarında bitirme, kâğıda
   gradyanla erit.
4. **Kâğıt beyazdır.** Boyalı üsluplarda saf beyaz boyama; ışık boyanmamış kâğıttır. Koyuluğu daha çok geçişle üret.
   Sahne başına 3–5 ton + mürekkep, **tek vurgu rengi** tek anlamla (tekrar eden tek öğeye ayrılmış).
5. **Mürekkep ton skalası.** Sumi-e için 5 opaklık kademesi tanımla (~.96 / .82 / .60 / .34 / .16) ve her birinin
   kullanımını ata (en keskin çizgi, kontur, ikincil çizgi, kütle, uzak dağ/sis).
6. **Kalem + yıkama ayrı katman.** Kentsel eskiz / kalem-suluboya üslubunda rengi çizgiden 1–3 px kaydır, yer yer taşır,
   beyaz rezervler bırak; sayfayı kenardan kenara boyama, resmi lekelere dağılarak bitir.
7. **Tek çizgi üslubu.** Son resmi önce tasarla, sonra bölümlere ayır; bağlayıcıları resmin doğal çizgilerine yerleştir;
   her bölgeyi bir kez çiz; durma noktasındaki mürekkep lekesi damla şeklinde olsun; uzaklaşırken minimum çizgi kalınlığını
   koru.
8. **Uzuv eğrisi.** Çöp adam/basit figürlerde uzvu tek bezier eğrisi yap, eklemi kontrol noktası olarak kullan; başı
   boyun etrafında döndür, ötelemeyle sallama.
9. **Tuzak listesi.** Her üslup bölümüne "ortamın tuzakları" alt başlığı ekle (ör. ekrana sabit tarama, her karede değişen
   rastgele doku → titreme, 1.5 px altı çizgilerin geniş planda kaybolması, aynı renk üstüne aynı renk, bir saniyeden uzun
   boş bekleyen kâğıt).
10. **Doku dünyaya sabit.** Kâğıt/tarama dokusu kamera hareket edince sahneyle birlikte kaysın (`<g>` içinde, viewBox'a
    bağlı), ekrana sabit kalmasın; "kaynayan çizgi" istiyorsan bunu bilinçli ve deterministik yap (seed'i kare grubuna bağla).

### D. Üslup dokümantasyonu (cizim-turleri.md yapısı)

1. **Sabit bölümlü üslup kartı.** Her üslubu aynı başlıklarla yaz: Öz ve ne olmadığı · Malzeme ve render · Renk mantığı ·
   Yazı/altyazı · Hareket kalitesi · Kamera dili (Hareket | Ne ifade eder | Neye hizmet eder) · Ses paleti · Doğal hamleler ·
   Tuzaklar · SVG tarifi/motor · Varyasyon alanı (3 yapı, 3 açılış, 3 son). Kartta hikâye/demo içeriği olmasın.
2. **"Ne olmadığı" satırı.** Her üslup için karıştırılabileceği 2–3 üslubu ve aradaki çizgiyi yaz (ör. "suluboya ≠ sumi-e:
   renkli, kaligrafik jest yok").
3. **Renk = kurallar, palet değil.** Kaç ton, nötr zemin, vurgunun neye ayrıldığı, neye asla renk verilmeyeceği; en fazla
   bir örnek palet, "örnek" diye işaretli.

### E. Kullanıcının kendi üslubu (yeni özellik önerisi)

1. Kullanıcı bir üslubu değiştirmek ya da sıfırdan üslup yaratmak isterse: en yakın mevcut üslubu taban seç; tek mesajda
   tek soru, 2–3 seçenek (önerilen ilk), en fazla ~10 soru; değişiklikleri "güvenle değişir / karakterini değiştirir /
   değişemez" diye sınıflandır; tur başına en fazla 5 değişiklik.
2. Kanıtı **yan yana** göster: aynı sahne, solda taban üslup, sağda yeni üslup.
3. Onaylanan üslubu `~/paint-ai-stiller/<slug>/` altına (`STYLE.md`, `CHANGES.md`, örnek SVG/PNG) kaydet ve bir
   `README.md` dizinine satır ekle; sonraki oturumlarda kullanıcı üslup adını söylediğinde önce oraya bak.
4. Belirsiz istekleri seçeneğe çevir ("daha premium" → daha az renk, güçlü kontrast, çok boşluk, hafif yazı;
   "markamız gibi" → marka rengi vurgu olarak, zemin değil).

### F. Varlıklar, gerçekler, telif

1. Sadece CC0 / CC BY / OFL / kamu malı varlık kullan; her birini `CREDITS`'e kaynak + lisansla yaz. Fontları Google Fonts'tan
   indirip projeye göm, render sırasında uzaktan link verme; Türkçe karakter (ğ, ş, ı, İ) kapsamını kontrol et.
2. Gerçeklere dayanan filmlerde (tarih, bilim) `FACTS.md` tut: her iddia + kaynak URL + alıntı.
3. Referans eserlerden yalnızca dilbilgisi öğren; karakter, tasarım, melodi, çekim, logo kopyalama. Kullanıcı hakkı
   olduğunu söylemedikçe gerçek markalar yerine kurgusal karşılıklar çiz.

### G. Ses (film.py'de var: `audio`, `music`, `duck`, `loudness`)

1. Görünen her eyleme malzemesine uygun ses; ambiyans + foley + müzik üç katmanı; zirveden önce en az bir gerçek sessizlik;
   en az bir J-cut/L-cut; jenerik piyano+yaylı yerine üslubun enstrümanları (minyatür için ney/kanun/ud, ukiyo-e için
   shamisen/koto vb.).
2. Efektleri spec'teki olay zamanlarından (`EV`) üret ki her ses tam karesine otursun; müzik ve görüntü aynı zaman
   çizelgesini okusun.
3. TTS kullanılırsa: sayıları TTS metninde yazıyla, altyazıda rakamla yaz; her repliği speech-to-text ile geri doğrula;
   sesi önce sıkıştır, sonra RMS ile müziğin ~10 dB üstüne dengele; ffmpeg iki geçişli `loudnorm` ile −14 LUFS'a master et.

## 13. Alınmayacak / bize uymayanlar

- Çok kademeli ağır bağımlılık kurulumu (Kokoro, faster-whisper, örnek kütüphaneleri): paint-ai hafif kalmalı.
  three.js kurulmaz, film3d onu CDN'den yükler; ses ElevenLabs ya da `--dry-run` ile gelir.
- Codex CLI ile görüntü üretimi (✦ stiller): paint-ai'nin özü elle SVG yazmak.
- Çince'ye özgü font alt kümeleme, edge-tts; harita sınırlarıyla ilgili siyasi kurallar (DIRECTOR §13) — paint-ai'nin
  kapsamı dışında. Genel ders olarak: harita çiziliyorsa tartışmalı sınırları kadraj dışında tut veya çizme, veri kaynağını
  CREDITS'e yaz.
- Galeri sitesi, release/publish araçları, "LemoLab imzası yok" grep kontrolü.
