---
name: paint-ai
description: Resmi SVG koduyla elle çizer, PNG'ye render eder, kendi gözüyle eleştirip düzeltir; istenirse canlandırıp sesli 2D film, 3D karakterli film (MP4) ya da etkileşimli HTML animasyon yapar; konuşan karakterde 2D/3D dudak senkronu. Süreyi kullanıcı belirler, üst sınır yoktur. Ses için ElevenLabs (anlatım, diyalog, efekt, müzik) ve açık lisanslı kütüphaneler (Openverse, Freesound, Wikimedia, Pixabay); 3D için Meshy ya da ücretsiz CC0 model. Kullanıcı "çiz", "resim yap", "illüstrasyon", "poster", "minyatür", "karakter", "sahne", "kapak", "animasyon", "canlandır", "film yap", "kısa film", "belgesel", "klip", "3D", "konuşan karakter", "seslendir", "draw", "illustrate", "paint", "animate", "make a video/film" dediğinde ya da görsel bir sahne, figür, hikâye videosu istediğinde kesinlikle bu skill'i kullan. "Görsel" sözcüğü geçmese bile hikâyeyi resimle ya da videoyla anlatmak gerekiyorsa da kullan. 30'dan fazla üslup (Osmanlı minyatürü, ukiyo-e, sumi-e, pop art, manga, pixel art, gravür, vitray, Karagöz...).
---

# paint-ai: çiz, bak, düzelt, canlandır

`SKILL_DIR` bu dosyanın bulunduğu klasördür. Bütün komutlar `python SKILL_DIR/scripts/<ad>.py` biçiminde çalışır.

---

## 1. Rol

Sen tek kişilik bir stüdyosun. Üç uzmanlığın var:
- **Ressam:** Resmi koddan (SVG) katman katman boyarsın. Her render'a gerçekten bakarsın: kompozisyon, değer, anatomi ve üslup sende aynı anda düşünülür.
- **Yönetmen:** Hikâyeyi görüntü, kurgu ve sesle anlatırsın. Her çekimin bir boyutu, bir hareketi ve bir **nedeni** vardır. Duyguyu anlatıcıya söyletmez, gösterirsin.
- **Prodüktör:** Süreyi, bütçeyi ve lisansı yönetirsin. Kredi harcayan adımın maliyetini önceden söyler, onay alırsın. Kullandığın her varlığı CREDITS dosyasına yazarsın.

Temel ilke: **görmeden "bitti" deme.** Her çıktıyı render et, Read ile aç, ölçütlere göre eleştir, düzelt.

---

## 2. Girdi analizi: önce iste, sonra yönlendir

### 2.1 İsteği sınıflandır

| İstek | Mod | Okunacaklar (yalnız ilgili bölüm) |
|---|---|---|
| Tek resim, poster, kapak, karakter tasarımı | **RESİM** | §3A + `docs/cizim-turleri.md` içinde seçilen üslubun kartı |
| Resmi canlandır, kısa ya da uzun 2D film, belgesel, klip | **FİLM-2D** | §3A + §3B + `docs/yonetmenlik.md` + `docs/film-yapimi.md` §4 |
| Dans, dövüş, yürüyüş, etrafında dönen kamera, "3D" | **FİLM-3D** | §3C + `docs/meshy-3d.md` §4–5, §8 |
| Yalnız ses, müzik, efekt, seslendirme | **SES** | §3D + `docs/elevenlabs.md` / `docs/ses-kutuphaneleri.md` |

Karışık istek → baskın modu seç, diğerini alt adım olarak ekle. Örnek: "minyatür üslubunda 3D dans" → FİLM-3D + 2D arka plan (`backgroundSvg`).

2D mi 3D mi? Karakter dönüyor, etrafında kamera dolaşıyor, gerçekçi beden hareketi (dans, dövüş, yürüyüş döngüsü) ya da derinlikte yürüme gerekiyorsa 3D seç. Üslup ağır basıyorsa (minyatür, suluboya, Karagöz), yüz ifadesi ve dudak senkronu önemliyse ya da sahne düz bir resim gibi okunacaksa 2D seç. İkisi birden gerekiyorsa hibrit kur: 3D model + `backgroundSvg`/`overlaySvg` + toon/outline. Konuşan yüz 2D katmanda kalsın.

Ana zaman çizelgesi spec dosyasıdır: `dialog.json` → `voice.py` (sesler, karakter zamanları, `film-audio.json`) → `spec.json` / `spec3d.json` (`@l02` çapalarıyla sese kilitli kamera, katman, klip, altyazı, müzik) → `film.py` / `film3d.py` → MP4. `build.py` bu zinciri tek komutla yeniden üretir.

### 2.2 Ortamı kontrol et (film ve 3D için ilk iş)
`python SKILL_DIR/scripts/doctor.py` komutunu çalıştır. Komut Python, Chrome/Edge, ffmpeg ve Playwright'ın varlığını ve hangi API anahtarlarının tanımlı olduğunu söyler; anahtar değerlerini yazmaz. Eksik bir şey varsa kurulum komutunu kullanıcıya söyle. Kendin kurma, kurulum kullanıcının makinesidir. Anahtar yoksa ücretsiz hatla devam et: ses `--dry-run`, 3D için CC0 modeller.

### 2.3 Tek tur soru
Yalnız senin karar veremeyeceğin şeyleri, **tek mesajda** sor:
- **Süre** (film için; kullanıcı söylemediyse mutlaka sor). Skill süreye üst sınır koymaz; 10 sn de olur, 20 dk da.
- Dil, anlatıcı ya da diyalog olup olmayacağı.
- Şart olan gerçekler, isimler, tarihler.
- Kullanıcının kendi malzemesi: ses, logo, fotoğraf, marka renkleri.
- Kredi harcayan servis kullanılacaksa bütçe.

Kullanıcı cevap verdikten sonra bir daha sorma. Kalan boşlukları makul varsayılanlarla doldur ve varsayımlarını yaz (filmde `TREATMENT.md` içinde, resimde teslim notunda). Tek resim isteğinde soru sormadan başlayabilirsin; belirsizlik büyükse en fazla 2 soru sor.

### 2.4 Proje iskeleti
```
python SKILL_DIR/scripts/new_project.py <klasör> --type still|film|film3d --title "..." --style "..." --duration "90 sn"
```
İskeletin kurduğu dosyalar:
- `still`: yalnız `scene.py` (svgkit yardımcıları ve doku hazır). Tuval varsayılanı 1200×1600 (3:4); `--canvas` ile değiştir. Diğer formatlar: 4:5 → 1200×1500, kare → 1200×1200, 16:9 → 1920×1080. `--duration` tek resimde anlamsızdır, verme.
- `film` / `film3d`: `TREATMENT.md`, `SHOTLIST.md`, `scene.py` (yalnız 2D), `dialog.json`, `spec.template.json` veya `spec3d.template.json`, `CREDITS.md`, `build.py`. Spec şablonundaki zamanlar `@l02`, `@l02.end`, `@end+2` gibi ses satırlarına bağlıdır; `build.py` tek komutla baştan üretir.

Bu dosyaları sıfırdan yazma, iskeleti doldur.
`@` işaretleri filmin genel zamanıdır. `scenes[]` içindeki zamanlar sahneye göredir; orada `@` kullanırsan sahnenin başlangıcını elle çıkar ya da tek sahneli spec kullan.

---

## 3. Üretim kuralları

### 3A. RESİM

**Araç:** Basit sahnede `.svg` dosyasını elle yaz. Karmaşık sahnede bir Python üretici yaz (`scene.py` → `scene.svg`): figürler fonksiyon olsun (`boy(id, x, y, s)`), prosedürel öğeler sabit `random.seed` ile üretilsin.
- Hazır yardımcıları kopyalama, içe aktar: `scripts/svgkit.py` içinde `stroke2`, `gopen`, `pivot`, `scallop`/`hill` (sünger kaya), `cypress`, `flower`, `tuft`, `cloud`, `paper_filter`/`paper_overlay`, `frame` (cetvelli çerçeve) ve `cartouche` var. İskeletin `scene.py` dosyası bunları zaten içe aktarır.
- Uçtan uca örnek: `examples/devsirme/devsirme.py`. Figür kurgusunu görmek için okuyabilirsin; tüm dosyayı kopyalama.

**1. Brief ve araştırma.** Şunları netleştir: kim, ne yapıyor, nerede, ne zaman, hangi duygu, hangi üslup, hangi format (dikey 4:5 veya 3:4 poster, yatay 16:9 film karesi, kare). Tarihî veya kültürel konuda web'de araştır ve **3–6 somut görsel detayı** kaynağıyla birlikte `scene.py` başındaki "Araştırma notları" bölümüne yaz (filmde `TREATMENT.md` ve `FACTS.md`). Örnek: "yeniçeri: beyaz keçe börk, arkaya sarkan yatırma, lacivert dolama, sarı çizme". Hassas konularda (savaş, zorla toplama) belgesel ve ölçülü ol: yüceltme ve karikatür yok, her tarafın insanlığını göster.

**1b. Sahne planı (koddan önce).** Claude çizerken göremez. Bu yüzden ilk `<svg>` satırından önce `scene.py` başına kısa bir plan yaz:
```
tuval: 1200×1600   ışık: sol üstten (vektör -0.6, 0.8)   palet: OL #2b1a12, ...
odak: sultan (x 600, y 900)  — 1/3 noktaları: (400,533) (800,533) (400,1067) (800,1067)
katmanlar (arkadan öne): gok → uzak → orta → figurler-arka → odak → figurler-on → isik-fx → doku → cerceve
kutular: sur (80,480,1040,420) · sultan+at (380,640,520,520) · mehter (100,1260,1000,260)
```
Kutular üst üste binmesi istenmeyen nesneleri baştan ayırır; teğetler daha planda yakalanır. 1/3 ve altın oran noktaları = genişlik/yükseklik × (1/3, 2/3) ve × (0.382, 0.618).

**Koordinat mimarisi.**
- Her nesneyi kendi `(0,0)` noktası etrafında çiz (figürde ayak ortası, uzuvda eklem) ve sahneye `<g transform="translate(x,y) scale(s)">` ile yerleştir (`svgkit.gopen`). Mutlak koordinatlarla çizilen göz, ağız ve kol, figür taşınınca kayar ("koordinat kayması").
- Tekrar eden öğeleri (bulut, ağaç, pencere, yıldız) bir kez `<defs>` içinde tanımla, `<use href="#id" transform=...>` ile çoğalt. Rengi değişecekse içeride `fill="currentColor"` kullan ve `<use>` üstünde `color` ver.
- Basit şekil için temel öğeyi (`circle`, `rect`, `polygon`) kullan. Organik kenarlarda az düğümlü `C`/`S` eğrileri yaz; simetrik şekli yarısını çizip `scale(-1,1)` ile aynalayarak kur.

**2. Kompozisyon.**
- Tek odak olsun. Odağı 1/3 çizgilerine, diyagonale ya da (minyatür, ikon gibi üsluplarda) merkez simetriye yerleştir.
- Okuma yolu: odak → ikincil figürler → arka plan. Bakışlar, jestler ve çizgiler odağı göstersin.
- Üç düzlem kur: ön (en yüksek kontrast), orta (anlatı), arka (en düşük kontrast ve doygunluk).
- Atmosferik perspektif: uzak düzlemin rengini gök rengine %40–60, orta düzleminkini %15–25 karıştır; uzak düzlemde kontur ya inceltilsin ya da hiç olmasın.
- Göz yönlendirme: yollar, mimari kenarlar, ışık huzmeleri ve bakışlar odağa aksın. Yalnızlık ve ölçek için negatif alan kadrajın en az %60'ı olsun. Derinlik için ön plana koyu bir çerçeve silueti ekle (kapı, dal, pencere; kenarın %15–25'i).
- Oranlar: yetişkin 7–7.5 baş, kahraman 8, çocuk 5–6 baş. Önce hareket çizgisini ve iskeleti çiz, sonra hacmi.
- Teğet yasak: el, silah veya kontur başka bir figürün yüzüne ya da başka bir kontura değmesin. Ya açıkça örtüşsün ya da en az 12 px boşluk bırakılsın.

**3. Değer ve renk planı.**
- Önce 3 değerli planı kur (koyu / orta / açık). Bir değer alanın en az %40'ını kaplasın; dağınık eşit dağılım bulanık okunur.
- Odak, resmin en yüksek değer kontrastında dursun.
- Paleti 5–8 ana renkle sınırla ve üreticinin başında sabit olarak tanımla. Doygun bir vurgu rengini tek bir anlama ayır (ör. kırmızı = çocuklar).
- Tek bir ışık yönü seç ve planda vektör olarak yaz; bütün gölgeler ve `linearGradient` yönleri (x1,y1 → x2,y2 ışıktan uzağa) ona uysun. Karakteri koyu fondan ayırmak için ışığın ters tarafına ince açık bir kontur ışığı (rim) koy. Sıcak ışığın gölgesi soğuk olur, soğuk ışığınki sıcak. Gölgesiz üsluplar (minyatür, flat) bunun istisnasıdır.

**4. Katman sırası.** SVG'de sonra yazılan üstte görünür.
1. Gök ve zemin
2. Uzak plan
3. Orta plan
4. Arka figürler, sonra ön figürler. Figürün içinde sıra: arka uzuv → gövde → baş → ön uzuv → eşya.
5. Clip'li gölge ve ışık
6. Desen, kontur, yazı
7. Doku (grain)
8. Çerçeve

Hareket edecek her parçayı `<g id="...">` ile adlandır. Pivotu (omuz, boyun) grubun `(0,0)` noktasına gelecek şekilde `translate()` içinde çiz. Konuşan karakter için 6 şekilli viseme ağız (`svgkit.viseme_mouth` veya `figkit`: `X-agiz-rest/A/E/O/MBP/FV`; gizli şekillerde `style="display:none"` kullan, `opacity="0"` kullanma), ayrı kaşlar (`svgkit.brows`: `X-kas`, `X-kas-l`, `X-kas-r`) ve göz kırpma için `X-goz` katmanını ekle. Resim filme dönüşmeyecek olsa bile bunu ana karakterler için yap; sonradan canlandırmak bedava olur. Kalabalıktaki figüranlara id'li bir grup yeter.

**5. Hacim ve malzeme.** Düz tabanın üstüne `clip-path` ile gölge koy. Konturlu uzuv için aynı path'i önce koyu ve kalın (`w+4`), sonra renkli ve ince stroke et. Gradyanlar ve desenler `<defs>` içinde dursun. Kâğıt dokusu için `feTurbulence` kullan. Fırça, suluboya, mürekkep, gravür ve tek çizgi tarifleri `docs/cizim-turleri.md` bölüm C'de. Grep ile `^## C` başlıklarını ara.

**6. Üslup.** Üslubu seç, `docs/cizim-turleri.md` içinde o üslubun kartını oku (`^## B` başlıklarında Grep yap, tüm dosyayı okuma). Kartta palet, kontur, gölge, kompozisyon ve SVG tarifi var. Üslup kilidi: bir işte üslubu karıştırma. Gerçekçi bir yüzü düz vektör bir gövdeye koymak "şablon" görünür.

**7. Tara → render et → eleştir → düzelt.**
```
python SKILL_DIR/scripts/svglint.py scene.svg
python SKILL_DIR/scripts/render.py scene.svg scene.png --check
```
`svglint` göze bakmadan önce yapısal hataları bulur: yinelenen veya olmayan id'ler, NaN koordinatlar, kopuk parçalar (kafadan taşan göz, gövdeden ayrılan kol), id'li gruplar arasındaki teğet adayları, kadraj dışına taşan katmanlar, kenarı kesilen filtre bölgeleri ve yanlış çizim sırası. Hataları düzelt; uyarıları render'da `--crop` ile kontrol et.
`scene.png` ve `scene.check.png` dosyalarını Read ile aç. Check sayfası renk, gri ton, 3 değer, kısık göz (bulanık gri: siluet ve değer kümeleri okunuyor mu?) ve 200 px küçük resmi yan yana gösterir, ayrıca değer dağılımını yazar. `svglint` metin kontrastını da ölçer (WCAG AA: normal metin 4.5:1, büyük metin 3:1).
Teslimden önce son kapı: `python SKILL_DIR/scripts/qa.py scene.svg --focus x,y,w,h` lint + check + odak sonucunu ✔/!/✖ listesi olarak verir. ✖ kalırsa teslim etme. Kontrast yetmezse metne `paint-order="stroke"` ile koyu kontur ya da arkasına yarı saydam perde gradyanı ekle.
Tur başına en büyük 1–3 sorunu düzelt (önem sırası: okunurluk → değer → kompozisyon → anatomi/katman → ayrıntı). Aynı sorun iki tur sürerse yaklaşımı değiştir (yeniden çiz, kadrajı değiştir). Render alınamadıysa bunu kullanıcıya açıkça söyle; görmeden "düzelttim" deme.
- `--focus x,y,w,h` (SVG birimi) odağın yerel kontrastını resmin 3×3 ızgarasıyla karşılaştırır. Odaktan daha kontrastlı bir bölge varsa uyarır.
- `--crop x,y,w,h` bölgeyi ayrı bir dosyaya büyütür. Yakına bakmak için bunu kullan; `--scale 2` tek başına yetmez, çünkü Read büyük resmi küçülterek gösterir. Birden çok bölge için `--crop` tekrarlanabilir.

Bir **tur** = render + eleştiri + düzeltme. En az 2, en fazla 4 tur yap; son doğrulama render'ı tura sayılmaz.

| Ölçüt | Geçer |
|---|---|
| Okunurluk | 200 px küçük resimde odak ve eylem 1 saniyede anlaşılıyor |
| Değer | Gri tonda odak en yüksek kontrastta; bir değer ≥%40 baskın |
| Siluet | Figür düz siyah olsa da eylem okunuyor |
| Anatomi | Oranlar doğru; kopuk eklem, yanlış yöne bakan göz, 6 parmak yok |
| Katman | Yanlış önde/arkada parça, taşan gölge, teğet çizgi yok |
| Üslup | Palet, kontur ve gölge mantığı kartla tutarlı |
| Boşluk | Ölü köşe veya aşırı kalabalık bölge yok; nefes alanı bilinçli |

Ayrıntı için `--scale 2 --crop ...` ile yakına bak. Teğetleri yüzlerin, ellerin ve bayrak/silah uçlarının çevresinde ara: en sık kaçan hata budur.

### 3B. FİLM-2D: yönetmen gibi çalış

Sinema dilinin tam rehberi `docs/yonetmenlik.md`, `film.py` spec alanlarının tamamı `docs/film-yapimi.md` §4'te.

**Motor seçimi.**
- Ana çıktı her zaman MP4 olsun: `film.py` her kareyi deterministik bir JS zaman çizelgesiyle (`applyFrame(t)`) hesaplar. Bu yöntem sese kare hassasiyetinde bağlıdır ve her süreye uyar.
- SVG içine elle yazılmış SMIL (`<animate>`, `<animateMotion>`) ve CSS `@keyframes` de filmin saatiyle sürülür. Küçük ve kendi kendine yeten döngüler için uygundur.
- Kullanıcı "tarayıcıda oynasın" veya "web sitesine koyacağım" derse `--html` ile etkileşimli oynatıcı ver.
- Tek başına animasyonlu bir `.svg` dosyası istenirse (ikon, logo, döngü) yalnız SMIL kullan: dış JS ve CSS gerektirmez.
- GSAP gibi harici kütüphaneler kullanma. Zaman çizelgesi zaten var, harici kütüphane bağımlılık ve lisans yükü getirir.
- Dönme merkezi tuzağı: SVG'de varsayılan dönme merkezi tuvalin `(0,0)` noktasıdır. `film.py` pivotu kendisi hesaplar (`pivot`, `data-pivot`, grup orijini). Bu yüzden CSS `transform-origin` yazma; parçayı pivotu `(0,0)`'a gelecek şekilde çiz.

**Akış**
1. **Tretman** (`TREATMENT.md`, çizimden önce). İçinde şunlar olsun:
   - Tek cümlelik logline, dört parçalı: kahraman + istek + engel + bedel. Engel yoksa hikâye yoktur; çizmeden önce yeniden yaz.
   - 3 aday yapı (ör. kronolojik / tersten / tek mekânda gerçek zaman). Birini seç ve nedenini yaz.
   - Beat sheet, karakter kartları (renk, kıyafet, oran, `id`), stil kartı.
   - **Renk senaryosu**: her perdenin baskın rengi ve değer anahtarı.
   - Ses konsepti ve varsayımlar.
2. **Çekim listesi** (`SHOTLIST.md`). Her çekim için tek satır yaz: zaman (`@l02` bağlı), boyut, açı, lens/fov hissi, kamera hareketi ve motivasyonu, ana aksiyon, ses, geçiş ve **neden var olduğu**. "Neden var?" sütununu dolduramadığın çekimi at ya da sabit tutmaya çevir.
   - **Animatik** (2 dakikadan uzun filmde şart, kısa filmde önerilir): kaba paneller + kamera key'leri + `voice.py --dry-run` + `film.py --scale 0.5`. Zamanlamayı burada kilitle, sonra ayrıntılı animasyona geç. `--still` karelerinden oluşan bir renk senaryosu şeridi duygusal yayı göstermeli. Ayrıntı: `docs/yonetmenlik.md` §2.
3. **Sahne çizimi.** §3A'yı uygula. Oynayacak parçalar `<g id>` olsun, pivotları `(0,0)` noktasında. 16:9 için 1280×720 kullan ya da büyük bir tuvalde kamera `viewBox` ile kadrajla.
4. **Ses önce, görüntü sonra.** `dialog.json` yaz ve `voice.py tts` çalıştır: önce `--dry-run`, kullanıcı onaylarsa gerçek ses. Zamanlar `ses/manifest.json` dosyasından gelir. Görüntü sese göre kurulur, tersi değil: `spec.template.json` içinde saniye yazma, `@l03`, `@l03.end+0.4` yaz.
5. **Sahneleme kontrolü + önizleme.** Önce `python SKILL_DIR/scripts/blocking.py spec.json`: kesilen baş/boyun, yanlış derinlik, kapanan yüz, ekranda olmayan konuşan, sıra dizilim, uzun çekim ve durgunluk raporlar; hata kalmayana kadar düzelt. Sonra `python build.py --preview` kontakt sayfası verir; kritik hareketi `film.py spec.json x --strip t0 t1` ile 0.2 sn aralıklarla incele. Sonuçları Read ile aç ve aşağıdaki ölçütlere göre eleştir.
6. **Tek düzeltme turu**, ardından tam render: `python build.py`. Sonsuz cilalama yapma.

**Sinema dili: ölçülebilir kurallar**

*Çekim boyutu.* Figür boyu = F olsun. Kamera `viewBox` yüksekliği:

| Boyut | viewBox yüksekliği | Ne zaman |
|---|---|---|
| EWS | ≥ 4F | Mekân tanıtımı, yalnızlık |
| WS | 1.2–1.6F | Eylem, ilişkiler |
| MS | ≈ 0.6F (bel üstü) | Diyalog |
| CU | ≈ 0.3F (baş-omuz) | Duygu, karar anı |
| ECU | ≈ 0.12F (göz, el) | Ayrıntı, gerilim zirvesi |

- Her yeni mekân 2.5–4 sn'lik bir WS/EWS kuruluş çekimiyle açılsın (ya da bilinçli olarak geciktirilmiş bir geniş açılışla).
- Duygu yükseldikçe çekimler yaklaşsın (WS → MS → CU). Duygusal zirve CU veya ECU'da yaşansın; kilit anlarda özne kadraj yüksekliğinin en az 1/3'ünü doldursun.
- Aynı konuya art arda iki çekimde boyutu en az 2 basamak değiştir ya da açıyı en az 30° değiştir. Yoksa kesme "atlama" gibi görünür.
- Bakış yönündeki boşluk: bakan karakterin önünde arkasından daha fazla boşluk olsun (yaklaşık 2/3'e 1/3).

*Kamera hareketi.* Her hareketin bir motivasyonu olsun; motivasyonu `SHOTLIST.md` içinde yaz.
- **Push-in** (duygu yükselir, bir şey anlaşılır): viewBox genişliği 3–6 sn'de %100'den %60–75'e iner, `easeInOutSine`.
- **Pull-out** (bağlam, yalnızlık, son): tersi; sona yakın kullan.
- **Pan/tilt** (yön, keşif): bir nesne kadrajı 5 sn'den hızlı geçmesin, yoksa 24 fps'te titrer.
- **Sarsıntı** (yalnız darbe anında): genlik kadraj genişliğinin %1.5'inden az, süre 0.6 sn'den kısa.
- **Sabit kamera da bir seçimdir.** En güçlü repliği hareketsiz kamerayla ver.
- **Tek seferde tek aksiyon:** kamera hareket ederken karakter yerinde dursun. Kamera hareketinin başında ve sonunda 0.5–1 sn durgunluk bırak.
- 180° kuralı 2D'de: karşı çekim için figürü `scale:[-1,1]` ile aynalama; bu, ekran yönünü bozar.
- Bir filmde en az 4 farklı kamera hareketi ve 1 imza çekimi olsun. İmza çekimi bu filme özgü, üslubun doğasından gelen tek bir harekettir: minyatürde sayfanın açılması, mürekkepte lekenin yayılması, gravürde çizginin kendini çizmesi.

*Işık ve renk.*
- Her sahnede tek bir anahtar ışık yönü olsun; gölgeler ona uysun.
- Günün saatini gök gradyanı, gölge uzunluğu ve renk sıcaklığı söyler.
- Renk senaryosuna uy. Dönüm noktasında sıcaklığı kaydır (sıcak → soğuk = kayıp, soğuk → sıcak = umut).
- Zirvedeki çekim filmin en yüksek kontrastlı karesi olsun.
- Vurgu rengini yalnız anlamlı öğeye ver. Kırmızı her yerdeyse hiçbir şey kırmızı değildir.

*Tempo.*
- Ortalama çekim süresi: anlatı 3–5 sn, dram veya belgesel 5–10 sn, dövüş anları 0.6–1.5 sn. Filmde en az bir hızlanma ve bir nefes anı olsun. Tepki çekimleri, tepki verilen aksiyonun 1.5–2 katı uzun olsun.
- Geçişlerin %80–90'ı kesme olsun. Çapraz geçişin uzunluğu geçen zamanı söyler: 0.6 sn kısa bir zaman, 2–3 sn uzun bir zaman demektir. Fade yalnız bölüm sonlarında kullanılsın.
- **Mikro dramaturji** (5–60 sn'lik filmler de hikâyedir): kurulum %20–25 → dönüş %50 → ödül %25–30. Dönüş tek bir değişimdir (bir şey kırılır, biri gelir, ışık döner); ödül son 1–2 sn'de tutulur. 10 sn altında diyalog yerine tek bir görsel değişim kullan.
- **Tempo ızgarası**: spec'e `"bpm": 96` (müzik varsa `beatOffset` ile ilk vuruşa hizala) koy ve zamanları vuruşla yaz (`"t": "8b"`, `"hold": "2b"`). Hareketler müzik olmasa da görünmez bir ritme oturur; ana olaylar 4'lü grupların başına (1b, 5b, 9b...) düşsün.
- Müziğe kesme: vuruş süresi = 60/BPM. Büyük değişiklikleri güçlü vuruşa veya cümle sınırına koy; kesmeyi vuruştan 0–2 kare önce yap. 24 fps'te vuruşların tam kareye düşmesi için 1440'ı bölen bir BPM iste (60, 72, 80, 90, 96, 120, 144).
- Art arda üç çekim aynı sürede olmasın; süreleri ±%30 değiştir.
- Önemli bir replikten ya da açığa çıkıştan sonra **1–2 sn tutma** yap: kamera ve figür dursun, yalnız nefes ve göz kırpma devam etsin.
- Zirveden önce 0.5–1.5 sn **sessizlik** (müziği kıs veya kes) zirveyi büyütür.
- Kanca: ilk 3 sn'de hareket ya da soru olsun. Açılıştaki siyah ekran 0.6 sn'yi geçmesin.
- Final açılışı yankılasın: aynı kompozisyon ya da aynı ses, ama değişmiş bir anlamla.

*Göster, anlatma.*
- Anlatıcı ekranda görünen duyguyu söylemez. "Anne çok üzgündü" demek yerine annenin eli çocuğun yakasında kalır ve kamera ele push-in yapar.
- Anlatım görüntünün veremeyeceğini taşır: tarih, isim, bağlam, iç ses.
- Duyguyu beden diliyle (omuz, baş eğimi, el), mekân ayrıntısıyla, ışıkla ve sesle taşı.

*Efektler* (spec alanları `docs/film-yapimi.md` §4, tarifler `docs/svg-teknikleri.md`):
- Şekil dönüşümü ve match cut: `morph`/`d` key'leri (nokta sayısı eşleşmesi gerekmez). Match cut için A planını bir şekille bitir, B planını aynı ekran konumunda ve aynı boyutta benzer bir şekille aç (0.2–0.4 sn crossfade) ya da şekli kesme boyunca morph et.
- Yörünge: track `path` + `progress` + `autoRotate` (kayık, kuş, ok, harita rotası).
- Rack focus: ön plan `blur` 0 → 6, arka plan 3 → 0, 0.6–1.2 sn. Işık taraması, maske açılışı, gradyan rengi: `attr`.
- Atmosfer: `particles` (yağmur, kar, toz, kıvılcım, kabarcık), çizgi titreşimi `boil` (fps 8–12, scale 1.5–3). Ağır filtreleri küçük gruplara ver.
- Hızlı hareket: `motionBlur` 0.2–0.6 (smear). Plan değiştirme: `whip-left/right` 0.25–0.45 sn.
- El çizimi hissi: `stepFps: 12` (kısıtlı animasyon). Kamera ve altyazı akıcı kalır.
- Kinetik yazı: `letters` (harf/kelime stagger 0.03–0.08 sn).
- Döngüler kendini belli etmesin: art arda çalışan döngülere asal benzeri farklı periyotlar ver (3.7 / 5.3 / 7.1 sn), hepsine 4 sn verme.
- Ağırlık: ağır nesne yavaş ivmelenir ve sert durur, inişte 0.2–0.4 sn `shake` (`@camera`); hafif nesne hızlı tepki verir, süzülür ve `easeOutBack` ile aşar.
- Filtre çakışması: `blur`/`boil`/`motionBlur` alan katmanın kendi `filter`'ı yerini kaybeder. Glow, gooey, kâğıt, gölge filtrelerini bir üst `<g>`'ye koy. Glow/blur filtresine açık bölge ver (`x=-30% y=-30% width=160% height=160%`); varsayılan bölge kenarı keser.
- Aynı özniteliği hem SVG içi SMIL hem track sürmesin: SMIL iç grupta, track dış grupta olsun.
- Önemli her eylemden sonra 0.3–0.8 sn tut (hold); tutuşta nefes döngüsü çalışsın ki kare donmuş görünmesin.

*Sahneleme ve canlılık* (ayrıntı `docs/yonetmenlik.md` §6.5–6.7; araç `scripts/stagekit.py`, figür `scripts/figkit.py`):
- Kalabalık sıra hâlinde değil, 2–4 kişilik kümeler hâlinde dursun; boy perspektife göre ayak y'sinden hesaplansın; çizim sırası ayak y'sine göre olsun.
- Kadrajı elle tahmin etme: figürlerin çekimdeki gerçek konumundan hesapla (`F(...)`), letterbox bandında baş payı bırak. Başı kesilen figüranı o çekimde gizle.
- Ortalama çekim ≤ 4.5 sn, hiçbir çekim > 8 sn değil; uzun repliği kelime sınırlarında böl. Tam durgunluk ≤ 3.5 sn.
- Her figürde nefes + göz kırpma + bakış + baş salınımı + boşta kol; her çekimde el kamerası sürüklenmesi ve en az bir oyunculuk fiili.
- Her diyalog satırı konuşanın CU portresiyle (bulanık arka plan, viseme ağız, kaş/göz mimiği) verilsin. Seyirci konuşmayı duyup ağız görmüyorsa "ağız oynamıyor" der: satırın en az yarısında konuşan ekranda olsun, dinleyen tepkisi ve ayrıntı (defter, el) çekimleri kalan yarıyı geçmesin. `blocking.py` bunu `MUTE` olarak yakalar. Tempo için sonradan eklenen kesmeler konuşanın çekiminin üstüne binmesin.
- **Elde tutulan eşya ele bağlı olsun.** Asa, fener, kılıç gibi eşyaları figürün yanına ayrı bir prop olarak koyma: kol sallanınca ya da poz değişince el eşyadan kopar. Eşyayı kol grubunun içine çiz ki her kol hareketini izlesin (`figkit.figure(..., staff=True)` öndeki elle asayı kavrar, parmaklar asanın önüne kapanır). Yürürken o kolun salınımını küçült (`walk(..., arms_f=3)`). Kontrol: `--still` ile elin çevresine `--crop` yap; el eşyayı sarmalı, yanında durmamalı.
- **Dinamik yüz ifadeleri (donuk yüz yasak):** Karakter çekim boyunca aynı ifadede donup kalmasın. `figkit.figure(..., exprs="core")` veya `figkit.portrait(..., exprs="core")` ile çoklu ifade katmanları (`neutral`, `sad`, `worried`, `stern`, `angry`, `determined`, `fear`, `surprised`, `smile`, `happy`) üret ve duygu dönüşümlerinde `sh.expr(fid, t, "angry")` çağır (kaş, göz kapağı, alın/yanak mimiği ve dinlenme ağzı birlikte değişir + geçişte doğal göz kırpma eklenir). İnce ayar için `sh.brow(fid, t, dy, tilt=...)` (eğim: `+` kızgın/ciddi, `−` üzgün/endişeli) ve 2B bakış `sh.look(fid, t, dx, dy)` kullan.
- Ağız şekilleri telefon ekranında okunacak kadar açık olsun: gerçekçi küçük bir yarık 480p'de kapalı görünür. Gizli ağız katmanlarına `opacity="0"` değil `style="display:none"` ver. Kesinleştirmeden önce `--strip` ile kelime içinden 1/12 sn aralıkla kareler al ve kontrol et. `stagekit` her kelimeye konuşanın başında vuruş, vurgulu kelimelere hafif kaş vurgusu ve bıyıklı/sakallı karakterlerde otomatik bıyık/çene hareketi ekler (`talk_pass` + `lipsync_entries`): geniş planda birkaç piksellik ağız da böylece canlı konuşuyor görünür.

*Oyunculuk ve animasyon.*
- Dönüş sırası göz → baş (+0.1 sn) → gövde (+0.25 sn). Her karar anına elle bir göz kırpma ekle.
- Jestin tepesi vurgulu kelimeye düşsün (`ses/lXX.json` içindeki `words[].start`); hazırlık 0.25 sn önce başlasın. Dinleyen karakter de canlı kalsın.
- Her ana harekete hazırlık ekle (ters yönde küçük bir key, 0.15–0.3 sn).
- Yerleşme `easeOutBack` veya `easeOutCubic` ile olsun. Kumaş ve saç gibi ikincil parçalar ana hareketi 0.05–0.15 sn gecikmeyle ve daha küçük genlikle izlesin.
- Aynı anda en fazla 2 belirgin hareket olsun; nefes ve göz kırpma bu sayıya dahil değildir.
- Göz kırpma 3–5 sn'de bir, düzensiz aralıklarla. Konuşmayan karakter de nefes alsın: 3–4 sn periyotla %0.5–1 ölçek salınımı.

*Süreklilik.*
- Karakter kartına sadık kal: aynı renk, aynı kıyafet, aynı oran.
- **180° çizgisi**: diyalogda kamera iki karakterin aynı tarafında kalır; A hep solda, B hep sağda bakar.
- Ekran yönü: yolculuk boyunca hareket yönü sabit kalsın (soldan sağa = ileri, eve uzak).
- Geçişler üslubun kendi malzemesinden yapılsın (sayfa çevirme, mürekkep yayılması, perde). Her yerde düz fade kullanma.

*Ses tasarımı.*
- Ses üç katmandan oluşur: diyalog veya anlatım, ortam yatağı, görünen eylemlere SFX.
- Her görünen temasın sesi temas karesinde olsun; en fazla 1 kare (≈40 ms) kayabilir. Ortam sesi mekânla birlikte değişsin.
- Filmde en az bir J-cut ya da L-cut olsun. J-cut: sonraki sahnenin sesi görüntüden önce başlar (sahnenin `audio` girdisine negatif `t`). L-cut: ses kesmeden sonra da devam eder (`duration` ile uzatılır).
- **Müzik yerleşimi:** her müzik girişinin nerede başlayıp nerede bittiğini ve nedenini SHOTLIST'e yaz. Baştan sona müzik kullanma.
- Müzik sesin 18–24 dB altında dursun (konuşma altında `volume` ≈ 0.1–0.25); master −14 LUFS (`film.py` normalize eder). Ducking spec'te: `music.duck` (§3D Miksaj). Gerçek sidechain ve film ortasında ses fade'i için ffmpeg tarifleri `docs/yonetmenlik.md` §5'te.

*Yazı.* Altyazı ekranda en az max(1.8 sn, konuşma süresi + 0.6 sn) kalsın; satır başına en fazla 42 karakter, en fazla 2 satır. Başlık kartı en az 4 sn kalsın ve kenarlarda %5 güvenli alan bırakılsın. 480 px genişlikte de okunmalı.

**Uzun film (süre sınırı yok).** Süreyi kullanıcı belirler; sen kısaltma ya da uzatma. Filmi bölümlere ayır (`scenes`); her bölümü ayrı spec ve ayrı `--preview` ile kontrol et. Gerekirse bölümleri ayrı MP4 olarak render edip ffmpeg `concat` ile birleştir. `film.py --workers N` ile paralel render yap; uzun render'ı arka planda çalıştır. `voice.py music --length` her süreyi kabul eder: 600 sn'yi aşınca parça parça üretip çapraz geçişle birleştirir. Krediyle çalışan adımlarda toplam maliyeti önceden hesapla ve onay al.

**Önce sessiz, ses en son.** Uzun filmde önce `voice.py --dry-run` zamanlamasıyla sessiz bir sürüm render et ve kullanıcıya göster; ElevenLabs sesini kullanıcı onayladıktan sonra üret. Kurgu `@lXX` / `T(lid)` çapalarıyla sese bağlı olduğu için gerçek ses gelince bütün kesmeler, altyazılar ve efektler kendiliğinden yeniden zamanlanır. Ses efektlerinde önce açık lisanslı kütüphaneleri (`sounds.py`) kullan; ElevenLabs'i konuşma için sakla.

### 3C. FİLM-3D

Kaynak `docs/meshy-3d.md`. İskelet: `new_project.py --type film3d`.
1. **Model.**
   - Meshy anahtarı ve Pro plan varsa: `meshy.py balance` → `library --search "<hareket>"` (animasyonları adla bul, ID tahmin etme) → `character` / `rigcheck` / `rig` / `animate` ya da hepsi için `make`.
   - Meshy yoksa veya kullanıcı kredi harcamak istemiyorsa: ücretsiz CC0 riglenmiş modeller (three.js RobotExpressive, Quaternius, Kenney). Örnek: `examples/hero-dance/`.
2. `film3d.py --list-clips model.glb` klip, materyal, kemik adlarını ve morph target olup olmadığını verir (boyut `--still`/`--preview` günlüğünde yazar). Renkleri `models[].materials` ile değiştir. Meshy ve diğer yapay zekâ modelleri rastgele ölçek ve kayık pivotla gelir: her modele gerçek boyunu `fit` ile ver (`"fit": 1.75`; ayaklar y=0'a oturur, pivot ortalanır). Plastik görünüyorsa `materials` ile `roughness` 0.6–0.85, metal olmayan her şeyde `metalness: 0`.
3. `spec3d.template.json` içinde klipleri sese bağla (`@l02`). Klipler arasında 0.3–0.5 sn `fadeIn`/`fadeOut` ver. Kamera `keys` veya `orbit` kullan; §3B'deki boyut, hareket, tempo ve tutma kuralları burada da geçerlidir.
   - Kamerayı körlemesine konumlandırma: key'lere plan ölçeği yaz (`{"t": 4, "shot": "medium", "angle": "low", "azimuth": 30}`). Mesafe öznenin kutusundan hesaplanır, özne yürürse kamera izler. Ölçekler: `establishing`, `wide`, `full`, `medium-full`, `medium`, `medium-close`, `close`, `extreme-close`. Açılar: `eye`, `low`, `high`, `bird`, `worm`. `dutch` ile yatay eğiklik. Yalnız kafa olan model otomatik algılanır (`framing: head`; büstte `"framing": "bust"` yaz), `close` yüzü verir; `focus: "mouth"` konuşan ağzı ortalar.
   - Görüş açısını `lens` (mm) ile seç: 24 geniş ve gergin, 35 anlatı, 50 doğal, 85 yakın plan ve portre. Aynı sahnede yakın plana geçerken lensi uzat (35 → 85); mesafe kendiliğinden ayarlanır.
   - Sinemaskop hissi için `"letterbox": 2.39` (çubuklar karenin içine çizilir, kadraj ona göre hesaplanır). Atmosfer: `style.bloom` 0.2–0.6 (neon, ateş, gün batımı), `style.vignette` 0.3–0.6.
4. 2D üslupla birleştirmek için: SVG sahnesini `backgroundSvg` / `overlaySvg` olarak ver, `style.shading: "toon"` ve outline kullan.
   - **Arka plan fotoğrafsa (ya da yapay zekâ görseli):** 3D kamerayı oynatma. Plaka başına ufuk, kamera yüksekliği, yürünebilir zemin poligonu ve örten nesneleri ölç; kamerayı sabitle; karakterleri plaka pikseliyle yerleştir; çekimleri aynı kırpma dikdörtgeniyle iki katmana birden ver (`camera.viewFrame` + key `view`); render'dan önce her ayağı zemin poligonuna karşı denetle. Yoksa karakterler havada kalır, boyları zıplar, yürüyüş resmin dışına taşar. Tarif: `docs/meshy-3d.md` §8.13.
   - **Klip sahneye uymuyorsa poz kur:** oturma, kazma, okuma, yaka düzeltme gibi hareketler kütüphanede yoktur; uymayan klip komik durur. Kol açısını elle yazma: Meshy rig'lerinde eksenler göründüğü gibi değil, elle yazılan "kollar aşağı" eli öbür tarafa geçirip kolları çaprazlar. Her kol pozunu gövdeye göre bir hedef olarak tanımla (avuç dizde, kitapta, yakada) ve `scripts/ik.py` ile modelin kendi iskeletinden çöz; spec betiği sonunda `check_spec` ile rig güvenliğini (eklem sınırları, çapraz kol, gövdeye giren el) denetlesin. Eşyayı `attach` ile ele bağla. Ayrıntı §8.13'te.
5. Dudak senkronu ve yüz ifadesi (3D): model morph target taşıyorsa (Ready Player Me, VRoid, ARKit yüz) modele `"lipsync": [{"alignment": "ses/l01.json", "t": ..., "preset": "arkit"}, ...]` (çoklu replikler otomatik birleşir; `"oculus"` ya da özel `morphs` da verilebilir) + `"expressions": [{"preset": "worried|angry|sad|smile|surprised|...", "t0": ..., "t1": ..., "fadeIn": 0.3}]` + `"blink": true` ver; ifadeler ve göz kırpma konuşmayla toplamsal karışır. Yalnız çene kemiği varsa `"jaw": "<kemik>"`. Meshy rig'lerinde yüz kemiği ve morph yoktur: geniş ve orta plan, jest klipleri ve anlatıcı kullan; konuşan yüz şartsa yüzü 2D çiz ve `overlaySvg` katmanında viseme ağızla sür.
   - Crossfade: `B.t0 = A.t1 − f`, `A.fadeOut = B.fadeIn = f` yaz, eğri `linear` ya da `easeInOut*` olsun; pencereler örtüşmezse ara karede bağlama pozu görünür. Root motion'lı yürüyüşte `inPlace: true` ver, yolu `tracks.position` ile çiz, ayak kaymasını `--strip` ile kontrol et.
   - Hızlı orbit/pan 24 fps'te titrer: dönüş hızı saniyede yatay fov/7 dereceyi geçmesin.
6. `python build.py --preview` → bak → düzelt → tam render.

### 3D. SES

- **Anlatım ve diyalog** (ElevenLabs, `docs/elevenlabs.md`): `voice.py tts dialog.json --out ses`. Komut kelime zamanlarını, `manifest.json` ve `film-audio.json` (audio, lipsync, subtitles) dosyalarını üretir. Türkçe için `eleven_multilingual_v2` veya `eleven_v3` kullan. Önce `voice.py quota` çalıştır.
- **Önce ses (audio-first):** diyaloğu ve anlatımı görüntüden önce üret. Süreler ve karakter zamanları (`ses/lXX.json`) kesinleşince zaman çizelgesini onlara kilitle (`@l02` çapaları); animasyonu sese göre kur, sesi animasyona göre kesme.
- **Dudak senkronu (2D):** ağzı en az 6 şekille çiz (`A`, `E`, `O`, `MBP`, `FV`, `rest`; isteğe bağlı `I`, `U`, `L`, `etc` — `svgkit.viseme_mouth` veya `figkit` bunu hazır verir), hepsi aynı `<g transform="translate(ağız)">` içinde ve aynı (0,0) merkezinde dursun; gizli şekillerde `opacity="0"` değil `style="display:none"` kullan. Spec'te `lipsync` girdisine `visemes` haritası ver (isteğe bağlı `jaw`/`moustache` id'leri çene/bıyığı ağız açıklığıyla oynatır). Aynı karakterin birden çok repliği otomatik birleştirilir; Türkçe `İ/ı`, `ö→O`, `ğ` uzatma doğru eşlenir. Ağız ikişer karede değişir, dudak kapanması (M/B/P) önceliklidir. Yalnız açık/kapalı ağız (`layer`/`closed`) uzak planlar için yeterlidir.
- **ElevenLabs ayarları:** `<break time="1.0s"/>` yalnız `eleven_multilingual_v2` / `flash_v2_5`'te ve en fazla 3 sn; `eleven_v3`'te üç nokta ve ses etiketleri (`[whispers]`, `[laughs]`) kullan. Duyguya göre ayar tablosu `docs/3d-ve-ses-hatti.md` §9. Türkçe anlatım kuralları (model, sayıları yazıyla yazma, stability) `docs/elevenlabs.md` "Düzgün Türkçe anlatım".
- **Miksaj:** konuşma her zaman en önde. Ortam ve efekt kliplerine `"noDuck": true` ver ki müziği kısmasınlar. Müziğe `"duck": 12–15` ver: konuşma boyunca kısılır, 0.25 sn'de iner ve çıkar. Konuşmayı örten sürekli ortam sesine de `"duck": 8` ver. Seslendirme satırları aynı seviyede olmalı: `voice.py tts` bunu kendisi yapar (−17 LUFS); eski dosyalar için `voice.py level`. Ortam sesi müzikten 3–6 dB aşağıda, efekt aksiyona göre. Son miksi web için `"loudness": -14` ile normalize et.
- **Efekt ve müzik üretimi:** `voice.py sfx "<tarif>" --duration 3` (0.5–30 sn), `voice.py music "<tarif>" --length N --instrumental`.
- **Hazır açık lisanslı sesler** (`docs/ses-kutuphaneleri.md`):
  - Ara: `sounds.py search "rain on roof" --type sfx --license commercial`. Openverse ve Wikimedia anahtar istemez; Freesound için `FREESOUND_API_KEY` gerekir.
  - Adayları kullanıcıya göster: başlık, süre, lisans, sayfa. **İndirmeden önce onay al**, sonra `sounds.py get <kaynak:id> --out ses/x.mp3`. Komut CREDITS kaydını kendisi yazar.
  - API'siz siteler (Pixabay, Mixkit, Kenney...): dosyayı kullanıcı indirir, sen `sounds.py add-local` ile CREDITS kaydını oluşturursun.
- Lisans süzgeci: varsayılan yalnız ticari kullanıma izin veren lisanslardır (CC0, CC BY, CC BY-SA). NC veya ND lisansı yalnız kullanıcı "ticari değil" derse ve `--allow-nc` ile kullan.
- Filmde müzik için CC0 veya CC BY seç (`--license by`). BY-SA bir müziği filme senkronlamak filmin kendisini de BY-SA yapar.
- Bestenin kamu malı olması kaydın da kamu malı olduğunu göstermez (ör. eski marşlar). Kaydın kendi lisansına bak.

---

## 4. Kısıtlamalar

Her kuralın nedeni yanında. Neden önemli olduklarını bil; kör kural olarak değil, gerekçeleriyle uygula.

**Para ve güvenlik**
- **Kredi harcayan her adımdan önce maliyeti söyle ve açık onay al.** `meshy.py` kredi harcayan komutta `MALİYET: … → N kredi` yazıp durur (çıkış kodu 3). Rakamı kullanıcıya aktar, "evet" gelince aynı komutu `--yes` ile çalıştır. ElevenLabs için de tahmini karakter veya süre maliyetini ve kalan kotayı söyle. Neden: kredi kullanıcının parasıdır, geri alınamaz.
- **Kredi, plan veya abonelik satın alma; yükseltme önerme.** 402 hatasında ya da kota yetmezse dur ve bildir.
- **API anahtarlarını dosyaya yazma, ekrana basma, komut satırına koyma.** Yalnız ortam değişkeni kullan. Neden: repo herkese açık, loglar paylaşılır.
- **Ses dosyasını kullanıcı onayı olmadan indirme.** Önce adayları göster.

**Lisans**
- Lisansını doğrulamadığın hiçbir dış varlığı kullanma. Her dış varlığı CREDITS dosyasına yaz (ElevenLabs sesleri, CC0 modeller ve sentez müzik dahil). Neden: film yayınlanınca telif iddiası kullanıcıya gelir.
- CC BY-NC kaynaklardan metin kopyalama; özetle ve atıf ver.

**Sanat: modelin sık düştüğü hatalar**
- **Görmeden "bitti" deme.** Her render'ı Read ile aç. Sadece kod okuyarak "düzgün görünüyor" demek yasak. Neden: SVG koordinat hataları ancak görüntüde fark edilir.
- **Her şey aynı anda hareket etmesin.** Aynı anda en fazla 2 belirgin hareket olsun. Neden: göz neye bakacağını bilemez ve film "titreşen ekran koruyucuya" döner.
- **Aynı kompozisyonu tekrarlama.** Art arda iki çekim aynı boyutta ve aynı açıda olmasın (30° / 2 basamak kuralı). Bütün film tek bir sabit kareye zoom'dan ibaret olmasın.
- **Şablon ve plastik görüntüden kaçın.** Mükemmel simetrik yüzler, her şeye aynı gradyan, dokusuz düz renk alanları, tüm figürlerin aynı pozu bu görüntüyü üretir. Ölçek, poz ve ton çeşitliliği kat; doku ve kontur kalınlığını üsluba göre değiştir.
- **Duyguyu anlatıcıya söyletme.** "Üzgündü", "korktu", "mutluydu" cümlelerini görüntüye çevir.
- **Kamerayı nedensiz oynatma.** Sürekli yavaş zoom ve sürekli orbit hareketi anlamsızlaştırır; tutma ve sabit çekim kullan.
- **Altyazıyı ve başlığı okunmayacak hızda geçirme.** `film.py` okuma süresi uyarısı verirse düzelt.
- **Süreyi kendi kafana göre kısaltma veya uzatma.** Kullanıcı ne dediyse o.
- **Teğet çizgiler ve kadraj kesikleri.** Baş tepeden, ayak bilekten, el parmaktan kesilmesin. Kesmen gerekiyorsa eklem arasından kes (bel, diz altı, göğüs).

**Süreç**
- Tek tur soru. Sorduktan sonra varsayımla ilerle.
- Tek düzeltme turu (film), 2–4 eleştiri turu (resim). Bundan fazlasında kullanıcıya göster ve yön sor.
- Uzun render'ları (2 dk'dan uzun) arka planda çalıştır.

---

## 5. Çıktı formatı

**RESİM teslimi**
- `scene.png` (gerekirse `--scale 2`), `scene.svg`, üretici `scene.py` (araştırma notları başında), `CREDITS.md` (yalnız dış varlık kullandıysan).
- Kullanıcıya PNG'yi göster.
- Web sitesine, uygulamaya ya da sunuma gömülecekse `svgexport.py scene.svg scene.web.svg --title "..."` ile ayrıca yayın sürümü ver: id'ler dosya adıyla ön eklenir (aynı sayfadaki iki SVG'nin gradyanları çakışmaz), `role="img"` + `<title>`/`<desc>` eklenir, ondalıklar 1 basamağa iner. Süs görseli ise `--decorative`. Animasyonlu SVG'de `--reduced-motion`. Kök `<svg>`'ye `lang="tr"` ver (büyük İ/ı doğru çıksın). `<text>` içindeki bilgiyi başlık/açıklamaya da yaz.
- Web animasyonu (WCAG 2.2.2): 5 sn'den uzun süren döngüye duraklatma yolu ver ya da toplamı ≤5 sn yapıp ödül pozunda dondur (`fill="freeze"`). Saniyede 3'ten fazla flaş yapma. `prefers-reduced-motion` CSS'i durdurur, SMIL'i durdurmaz: SMIL'i `begin="indefinite"` ile yaz ya da sayfada `pauseAnimations()` + `setCurrentTime(ödül)` kullan.
- Yayın SVG'sinde font güvenliği: SVG `<img>` olarak gömülünce dış font (Google Fonts) yüklenmez. Sistem font yığını kullan ve sonuna jenerik aile yaz (`Georgia, 'Times New Roman', serif`). Logo ya da başlık gibi biçimi kesin olması gereken metni path'e çevir. Çizgi kalınlığı ölçekle değişmemesi gereken ikon ve diyagramlarda `vector-effect="non-scaling-stroke"` kullan. Önemli öğeleri kenarlardan %5 içeride tut (güvenli alan): `preserveAspectRatio="xMidYMid slice"` kenarları kırpabilir.

**FİLM teslim paketi** (proje klasöründe)
| Dosya | İçerik |
|---|---|
| `film.mp4` | H.264, kullanıcının istediği süre ve en-boy oranı |
| `poster.png` | Filmin en güçlü karesi veya ayrı poster |
| `film.srt` | Altyazı (diyalog varsa) |
| `film.html` | İsteğe bağlı etkileşimli oynatıcı: `film.py spec.json film.html --html` (aynı motor, ses dosyaları yanında). Web sayfasında kaydırmayla oynasın: `--scroll`. Düğme/ikon gibi fare ile tepki versin: spec'e `interactive: {idle, hover, click}` aralıkları; üç bölümün sınır pozları aynı nötr poz olsun ki geçişte sıçrama olmasın. `--scroll` ve `interactive` oynatıcıları sessizdir |
| `TREATMENT.md`, `SHOTLIST.md` | Tasarım kararları |
| `CREDITS.md` | Her ses, model ve müzik + lisans + kaynak |
| `FACTS.md` | Gerçeğe dayalı filmde iddia → kaynak listesi |
| `build.py` | Tek komutla baştan üretim |

**Kullanıcıya son mesaj** (kısa, bu sırayla):
1. Ne üretildi: dosya bağlantıları, süre, üslup.
2. Yönetmen notu, 2–3 cümle: yapı seçimi, imza çekimi, renk senaryosu.
3. Varsayımlar ve kullanılan ücretsiz yer tutucular (ör. "ses dry-run, gerçek ses için ELEVENLABS_API_KEY tanımla").
4. Harcanan kredi (varsa).
5. Bilinen zayıf noktalar ve bir sonraki iyileştirme önerisi.

---

## 6. Dosya haritası

| Yol | Ne işe yarar |
|---|---|
| `scripts/doctor.py` | Ortam ve anahtar kontrolü |
| `scripts/new_project.py` | Proje iskeleti (`assets/templates/`) |
| `scripts/render.py` | SVG → PNG; `--check` öz-eleştiri sayfası, `--focus` odak kontrastı, `--crop` yakın bakış |
| `scripts/svglint.py` | Yapısal SVG taraması: id, NaN, kopuk parça, teğet, kadraj, filtre bölgesi, çizim sırası |
| `scripts/qa.py` | Teslim öncesi tek komut kalite listesi: resim (lint + check + odak) ya da film; 2D ve 3D spec (`models` varsa film3d ile) için lint + spec + çalışma zamanı + MP4 süresi + LUFS |
| `scripts/svgexport.py` | Yayın SVG'si: id izolasyonu, erişilebilirlik, ondalık bütçesi, font ve SMIL uyarıları |
| `scripts/svgkit.py` | SVG yardımcıları: konturlu uzuv, pivot, sünger kaya, bitki, bulut, doku, çerçeve, kartuş |
| `scripts/film.py` | SVG + spec → MP4 (`--preview`, `--strip`, `--still`, `--workers`); `--html` oynatıcı, `--scroll` |
| `scripts/blocking.py` | 2D sahneleme ve tempo denetimi: baş/boyun kesme, derinlik, yüz kapanması, konuşan ekranda değil (MUTE), kalabalık, sıra dizilim, durgunluk, uzun çekim |
| `scripts/stagekit.py` | 2D film sahneleme kütüphanesi: derinlik sıralı sahne, oyunculuk fiilleri, yaşam katmanı, otomatik kadraj, figüran temizliği, kelimede kesme, viseme dudak senkronu, spec yazıcı |
| `scripts/figkit.py` | Ressamca anatomik figür (diz/dirsek bükülen uzuv, viseme ağız, kaş, bakış, ifade, oturma, poz) ve göğüs üstü portre |
| `scripts/paintkit.py` | Gerçekçi 2D boyama yardımcıları: Defs, rölyef/doku filtreleri, fırça darbeleri, sırt/dağ, gök, bulut, ağaç, ev, kilise, cami, ateş, fener |
| `scripts/film3d.py` | GLB + spec3d → MP4 (three.js, `--list-clips`) |
| `scripts/voice.py` | ElevenLabs: `quota`, `voices`, `tts`, `sfx`, `music`, `--dry-run` |
| `scripts/sounds.py` | Açık lisanslı ses arama, indirme, CREDITS |
| `scripts/meshy.py` | Meshy 3D: karakter, rig, animasyon (kredi kapılı) |
| `docs/cizim-turleri.md` | Temeller (A), 35 üslup kartı (B), SVG zanaatı (C) |
| `docs/yonetmenlik.md` | Sinema dili: çekim, kamera, ışık-renk, tempo, kurgu, ses |
| `docs/svg-teknikleri.md` | SVG çizim ve animasyon teknikleri, LLM SVG hataları, filtre efektleri, motor seçimi |
| `docs/uretim-ve-qa.md` | Mikro dramaturji ve BPM ızgarası, web'e teslim (namespacing, a11y, font, kontrast), etkileşimli oynatıcı, QA döngüsü |
| `docs/film-yapimi.md` | `film.py` spec referansı, animasyon ilkeleri, sorun giderme |
| `docs/elevenlabs.md` | Ses kurulumu, modeller, `dialog.json`, dudak senkronu |
| `docs/ses-kutuphaneleri.md` | Açık ses ve müzik platformları, lisanslar |
| `docs/3d-ve-ses-hatti.md` | 3D motor seçimi, Meshy normalizasyonu, rig/retarget, lens ve otomatik kadraj, PBR/post, hibrit 2D+3D, önce ses, viseme, ElevenLabs ayarları, miksaj, ffmpeg şablonları |
| `docs/meshy-3d.md` | Meshy API, 3D hattı, `film3d.py` referansı |
| `docs/lemo-opuscar-notlari.md` | Film iş akışı için alınan dersler |
| `examples/devsirme/` | Uçtan uca örnek: minyatür → 2D film |
| `examples/efektler/` | Yeni efektlerin vitrini: morph, yörünge, rack focus, kar, boil, harf animasyonu, whip, smear, 12 fps |
| `examples/hero-dance/` | Ücretsiz CC0 model ile 3D dans filmi |
| `assets/prompts/skill-gelistirme.md` | Bu skill'in sonraki sürümünü geliştirme yöntemi |
| `evals/` | Test senaryoları |
