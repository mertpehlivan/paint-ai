# SVG Teknikleri — hareket, atmosfer ve sinema için başvuru (paint-ai)

Bu belge, paint-ai'nin elle yazdığı SVG çizimleri **filme dönüştürürken** kullanacağı teknikleri toplar: çizerek belirme, şekil dönüşümü, yol üzerinde hareket, maske açılışları, cut-out rig, kinetik tipografi, sanal kamera, line boil, gooey, alan derinliği, ışık efektleri, parçacıklar, gren; ayrıca animasyon ilkelerinin sayısal karşılıkları, sinema dilinin SVG tarifleri, performans sınırları ve "hangi motoru kullanmalı" sorusunun cevabı.

Her teknik için aynı düzen izlenir: **ne olduğu**, **ne zaman kullanılacağı** (sinematik amacı), **en küçük çalışan SVG**, **paint-ai'de nasıl canlandırılacağı** (film.py spec JSON'u ya da gerekiyorsa SVG içine gömülü SMIL), **tuzaklar / performans** ve **sayısal varsayılanlar**.

Ön bilgi: film.py spec'inin temel alanları (`tracks`, `camera`, `parallax`, `loops`, `switches`, `scenes`, `transition`, ease listesi) `docs/film-yapimi.md` §4'te anlatılır; burada tekrarlanmaz, sadece kullanılır. Üslup kartları `docs/cizim-turleri.md` Bölüm B'de, yönetmenlik kararları (plan ölçeği, açı, kurgu, renk senaryosu) `docs/yonetmenlik.md`'dedir. Bu belge onların "SVG + spec" tarafıdır.

Sayılar aksi söylenmedikçe **1920 px genişliğinde bir viewBox** içindir. Başka tuval boyutunda piksel cinsinden değerleri (blur, sarsıntı genliği, displacement) genişlikle orantılı ölçekle: `değer × (W / 1920)`.

<!-- toc -->
## İçindekiler

- [1. paint-ai hareket alanları: hızlı özet](#1-paint-ai-hareket-alanları-hızlı-özet)
- [2. Çizmeden önce plan: sahne grafiği şablonu](#2-çizmeden-önce-plan-sahne-grafiği-şablonu)
- [3. Koordinat mimarisi ve temiz geometri](#3-koordinat-mimarisi-ve-temiz-geometri)
- [4. LLM'in sık yaptığı SVG hataları ve önlemleri](#4-llmin-sık-yaptığı-svg-hataları-ve-önlemleri)
- [5. Çizerek belirme (line drawing)](#5-çizerek-belirme-line-drawing)
- [6. Şekil dönüşümü (morph)](#6-şekil-dönüşümü-morph)
- [7. Yol üzerinde hareket (motion path)](#7-yol-üzerinde-hareket-motion-path)
- [8. Maske ve clip-path ile açılışlar](#8-maske-ve-clip-path-ile-açılışlar)
- [9. Cut-out 2D rig ve pivot](#9-cut-out-2d-rig-ve-pivot)
- [10. Kinetik tipografi](#10-kinetik-tipografi)
- [11. Paralaks, sanal kamera ve sarsıntı](#11-paralaks-sanal-kamera-ve-sarsıntı)
- [12. Line boil (titreyen çizgi)](#12-line-boil-titreyen-çizgi)
- [13. Gooey (yapışkan damla)](#13-gooey-yapışkan-damla)
- [14. Alan derinliği ve rack focus](#14-alan-derinliği-ve-rack-focus)
- [15. Glow, god rays ve ışık sızıntısı](#15-glow-god-rays-ve-ışık-sızıntısı)
- [16. Atmosferik parçacıklar](#16-atmosferik-parçacıklar)
- [17. Film greni ve halftone](#17-film-greni-ve-halftone)
- [18. Hareket ilkeleri vektör koduna](#18-hareket-ilkeleri-vektör-koduna)
- [19. Sinematografiden koda: atmosfer, ışık vektörü, blend](#19-sinematografiden-koda-atmosfer-ışık-vektörü-blend)
- [20. Sinema ve animasyon teknikleri — SVG karşılıkları](#20-sinema-ve-animasyon-teknikleri--svg-karşılıkları)
- [21. Performans ve tarayıcı sınırları](#21-performans-ve-tarayıcı-sınırları)
- [22. Motor seçimi: film.py, SMIL, CSS, HTML, GSAP](#22-motor-seçimi-filmpy-smil-css-html-gsap)
- [Kaynaklar](#kaynaklar)
<!-- /toc -->

---

## 1. paint-ai hareket alanları: hızlı özet

film-yapimi §4'teki alanlara ek olarak film.py'nin sunduğu yeni alanlar şunlardır. Tablodaki adlar spec'te birebir böyle yazılır.

| Alan | Nerede | Ne yapar |
|---|---|---|
| `attr: {"<ad>": değer}` | track key'i | Track id'sindeki öğenin **herhangi bir sayısal ya da `#rrggbb` renk niteliğini** canlandırır: `stdDeviation`, `baseFrequency`, `scale` (feDisplacementMap), gradyan `stop` için `offset` / `stop-color`, `x1`/`x2`, maske/clip içindeki `circle r`, `rect width`, `textPath startOffset` (sayı olarak). |
| `blur: px` | track key'i | Katmana otomatik Gaussian blur filtresi bağlar (rack focus, alan derinliği). |
| `d: "<path>"` / `morph: "<pathId>"` | track key'i | Şekil dönüşümü. İki şekil otomatik olarak aynı nokta sayısına (200) yeniden örneklenir; nokta sayılarının eşleşmesi gerekmez. `"morph": "@self"` özgün şekle döner. |
| `progress: 0..1` + track düzeyinde `path`, `autoRotate`, `rotateOffset` | track | Katmanın pivotu verilen yolun üzerinde ilerler; `autoRotate: true` ise yolun teğetine döner. |
| `motionBlur: k` | track düzeyi | x/y hızına orantılı, eksen yönlü blur (piksel/kare × k, en fazla 60 px). |
| `stepFps: 12` | spec, plan ya da track düzeyi | Katman animasyonunu 12 fps'e kuantalar ("on twos"); kamera akıcı kalır. |
| `{"type": "boil", ...}` | `loops` | feTurbulence + feDisplacementMap ile titreyen çizgi; seed `fps` hızında değişir. |
| `{"type": "particles", ...}` | `loops` | Deterministik yağmur, kar, toz, kıvılcım, kabarcık. |
| `{"type": "letters", ...}` | `loops` | Harf ya da kelime bazında kinetik tipografi (`<text>` öğesinde). |
| `"transition": {"type": "whip-left"\|"whip-right"}` | plan | Yatay blur'lu hızlı kaydırma geçişi (whip pan). |
| `film.py spec.json out.html --html` | CLI | Aynı filmi aynı motorla oynatan, kendi içinde bütün etkileşimli HTML oynatıcı. |

**Çalışma ilkesi (unutma):** film.py her kare için `applyFrame(t)` çağırır ve sahneyi **sıfırdan** hesaplar. SVG'nin içindeki SMIL (`<animate>`, `<animateTransform>`, `<animateMotion>`) ve CSS `@keyframes` da durdurulup film saatine bağlanır. Yani elle yazılmış SMIL de kare-kesin render edilir; ama aynı niteliği hem SMIL hem track ile sürmek çakışma yaratır (bkz. §22).

**Filtre sahipliği:** `blur`, `motionBlur` ya da `boil` kullanılan katmana film.py kendi filtresini (`x/y = -25%`, `width/height = 150%`, `color-interpolation-filters="sRGB"`) bağlar ve katmanın **kendi `filter` niteliğinin yerini alır** (uyarı verir). Kendi filtren (glow, gooey, kâğıt) varsa onu bir **üst `<g>`'ye** taşı, efekti alt gruba ver.

---

## 2. Çizmeden önce plan: sahne grafiği şablonu

Claude çizerken göremez; gördüğü tek şey render sonrası PNG'dir. Bu yüzden "nereye ne gelecek" kararı `<svg>` yazılmadan önce **metin olarak** verilmelidir. Tecrübeyle en sık hata (kafadan taşan göz, gövdeden kopuk kol, ufkun figürün boynunu kesmesi) planı atlayınca çıkar.

Her sahne için aşağıdaki bloğu doldur, sonra SVG'yi bu bloğa sadık kalarak üret. Blok, proje klasöründe `SAHNE.md` ya da üretici Python dosyasının başında yorum olarak durabilir.

```yaml
sahne: s02-pazar            # dosya: s02-pazar.svg
tuval: [0, 0, 1920, 1080]   # sabit sanal tuval (viewBox)
uslup: B33 katmanlı editoryal flat
palet:                       # en fazla 7–9 renk, rolüyle
  zemin: "#f3e9d8"
  gok:   "#9cc7e0"
  uzak:  "#7a9bb5"           # gök rengine %50 karışmış
  orta:  "#3f6e74"
  ozne:  "#e2603f"           # tek vurgu
  golge: "#2b3a4a"
  isik:  "#fff3c4"
isik:
  yon: [-0.6, -0.8]          # ışığın GELDİĞİ yön (sol-üst); hareket vektörü = [0.6, 0.8]
  key: sicak, fill: soguk %30, rim: yok
ufuk_y: 720                  # 2/3 → yüksek açı hissi az, gök ağırlıklı değil
odak: [1280, 360]            # sağ-üst üçte bir kesişimi
katmanlar:                   # çizim sırası = derinlik (üstten alta = arkadan öne)
  - gok        {bbox: [0, 0, 1920, 760]}
  - uzak-tepe  {bbox: [-300, 520, 2520, 300], parallax: 0.4}
  - orta-pazar {bbox: [-200, 600, 2320, 400], parallax: 0.7}
  - golgeler
  - ali        {bbox: [1180, 430, 220, 520], pivot: [1290, 950]}
  - ali-kol    {ebeveyn: ali, pivot: omuz [1265, 560]}
  - on-tezgah  {bbox: [-100, 880, 900, 260], parallax: 1.3, blur: 3}
  - fx-isik
  - doku
hareket: ali yürür (x +600, 4 sn), kol sallar, kamera sağa pan 0.8 sn sonra
```

Kurallar:
- **Her büyük nesneye bbox** `[x, y, w, h]` ver. Bbox'lar birbirine teğet olmasın; ya belirgin örtüşsün ya da açıkça ayrılsın (cizim-turleri A1).
- **id'ler bu listede doğar.** Spec'te kullanılacak her id (`ali-kol`, `on-tezgah`) planda vardır. Sonradan "kol ayrı grup değilmiş" diye çizimi bozmak gerekmez.
- **Işık yönü bir vektördür,** sözcük değil. Gradyan açıları ve gölge ofsetleri ondan hesaplanır (§19).
- **Paralaks katmanları taşma payıyla** planlanır: bbox viewBox'ın dışına 300–400 px taşar.
- Plan, render'dan sonra **kontrol listesi** olur: PNG'de her bbox'ı tek tek doğrula (`render.py --crop x,y,w,h`).

---

## 3. Koordinat mimarisi ve temiz geometri

### 3.1 Sabit sanal tuval

Her çizim sabit bir viewBox ile başlar ve **bütün sayılar bu tuvalin biriminde** yazılır:
- Yatay film: `viewBox="0 0 1920 1080"` (16:9). Taslak hızı için `1280×720` da olur, ama bir projede tek boyut seç.
- Kare / poster / ikon: `viewBox="0 0 1000 1000"`. 1000'lik tuvalde yüzde düşünmek kolaydır (350 = %35).
- Dikey (kitap kapağı, story): `1200×1600` (3:4) ya da `1080×1920` (9:16).

viewBox, kullanıcı koordinat sistemini tanımlar; `width/height` yalnızca çıktı boyutudur. Kamera (film.py `camera`) viewBox'ı değiştirerek çalışır; çizimin kendisi hiç değişmez. Bu yüzden çizimi viewBox'tan **daha geniş** çizmek (taşma payı) kamera hareketleri için şarttır.

### 3.2 Üçler kuralı ve altın oran koordinatları

Altın oran çizgileri 0.382 ve 0.618'e düşer (1/φ² ve 1/φ). Hazır değerler:

| Tuval | Üçler x | Üçler y | Altın x | Altın y |
|---|---|---|---|---|
| 1920×1080 | 640, 1280 | 360, 720 | 733.4, 1186.6 | 412.5, 667.5 |
| 1280×720 | 426.7, 853.3 | 240, 480 | 488.9, 791.1 | 275.0, 445.0 |
| 1200×1600 | 400, 800 | 533.3, 1066.7 | 458.4, 741.6 | 611.1, 988.9 |
| 1000×1000 | 333.3, 666.7 | 333.3, 666.7 | 382.0, 618.0 | 382.0, 618.0 |

Kullanım: odak noktası bir kesişime, ufuk bir yatay çizgiye. Ufuk `y = 2H/3` → gök az, yer çok (yüksek bakış hissi); `y = H/3` → gök çok (ferahlık, alçak bakış). Kesişimlere tam oturtmak şart değil; ±%3 sapma doğaldır, ama tam merkezden (`W/2, H/2`) bilinçli değilse kaçın.

### 3.3 Her nesne kendi (0,0)'ı etrafında

En önemli tek kural: **bir nesneyi mutlak koordinatlarla değil, kendi yerel orijini etrafında çiz ve `<g transform="translate(x,y)">` ile yerleştir.**

```xml
<!-- Kötü: göz, kafanın mutlak koordinatlarına "tahminle" yazılmış -->
<circle cx="1287" cy="512" r="60"/><circle cx="1262" cy="498" r="6"/>

<!-- İyi: kafa (0,0) merkezli; göz kafaya göre -->
<g id="ali-bas" transform="translate(1287,512)">
  <circle r="60" fill="#f1c7a5"/>
  <circle cx="-22" cy="-12" r="6" fill="#2b2233"/>
  <circle cx="18"  cy="-12" r="6" fill="#2b2233"/>
</g>
```

Böylece kafayı taşımak tek sayı değiştirmek olur, göz asla kafadan taşmaz; film.py de grubun `transform`'u varsa pivotu **yerel (0,0)** kabul eder (film-yapimi §3). Uzuvlar için orijin eklemdir: kol omuzda, ön kol dirsekte, el bilekte (§9).

### 3.4 `<defs>` + `<use>` ile tekrar

Bulut, ağaç, yıldız, pencere, kalabalık gibi tekrarlananları bir kez `<defs>` içinde (ya da `<symbol>`) tanımla, `<use>` ile farklı ölçek ve açılarda çoğalt:

```xml
<defs>
  <g id="bulut">                       <!-- (0,0) merkezli, ~200 birim genişlik -->
    <path d="M-100,20 a40,40 0 0 1 30,-55 a55,55 0 0 1 100,-5 a40,40 0 0 1 70,40 Z"
          fill="currentColor"/>
  </g>
</defs>
<use href="#bulut" transform="translate(300,180) scale(1.2)" style="color:#ffffff"/>
<use href="#bulut" transform="translate(1100,140) scale(0.7) rotate(-4)" style="color:#eef3f8"/>
```

`<use>` sınırları:
- Klonun içi bir **gölge ağacıdır**: dış CSS seçicileri içeriye ulaşmaz. Klonlar yalnızca `<use>` öğesinden **miras** alır. Bu yüzden şablonda rengi sabit yazma: `fill="currentColor"` ya da hiç `fill` yazmayıp `<use fill="...">` ile miras ver. CSS özel değişkenleri (`fill: var(--renk, currentColor)`) de sınırı geçer, ama eski tarayıcılarda tutarsızlık raporları var; paint-ai'de `currentColor` yeterli.
- İki farklı renk lazımsa: biri `currentColor`, diğeri miras alınan `fill`; daha fazlası için Python'da ayrı şablon üret.
- `<use>`'un `x/y`'si transform'dan **sonra** uygulanan bir ötelemedir; karışmasın diye her şeyi tek `transform` ile ver (cizim-turleri C2).
- `<use>` klonlarına **id verme** gerekmez ama verirsen her biri ayrı canlandırılabilir (ör. `id="bulut-1"`). Şablonun içine id'li öğe koyma: her klonda aynı id çoğalır ve `url(#..)` / spec hedefi belirsizleşir.
- Parçacık gibi yüzlerce kopya için `<use>` yerine film.py `particles` döngüsü kullan (§16).

### 3.5 Primitif mi, Bézier mi?

- **Primitif önce:** daire, elips, `rect rx`, `polygon` okunur, hatasız ve kısa. Göz, tekerlek, güneş, pencere, düğme hep primitiftir.
- **`path` + Bézier:** organik siluet (yaprak, saç, kumaş, bulut kenarı, uzuv). Düğüm sayısını az tut: bir yaprak 2 kübik eğri (`M` + 2×`C`), bir yüz silueti 4–6, bir figür silueti 8–14 düğüm. Fazla düğüm = tırtıklı, "titrek" kenar ve morph/çizerek belirmede kötü sonuç.
- **`S` komutu** bir önceki `C`'nin ikinci kontrol noktasını yansıtarak **pürüzsüz (C1-sürekli) bağlantı** verir; dalga, kıvrım, kuyruk için idealdir: `M0,0 C40,-40 80,-40 120,0 S200,40 240,0`.
- **Kontrol noktası kuralı:** kontrol kolları, eğrinin kirişinin yaklaşık 1/3'ü uzunluğunda olsun; kollar eğrinin dışına doğru taşarsa ilmik (loop) oluşur.
- **Simetri:** yüz, vazo, kanat gibi simetrik şekillerin yarısını çiz, diğer yarıyı aynala: `<use href="#yarim" transform="translate(2*cx,0) scale(-1,1)"/>` ya da Python'da noktaları `x → 2·cx − x` ile ters sırada ekleyip tek kapalı yol yap (morph için tek yol daha iyidir).
- Yumuşak kapalı eğri gerekiyorsa noktaları Python'da Catmull-Rom ile Bézier'e çevir (cizim-turleri C4).

---

## 4. LLM'in sık yaptığı SVG hataları ve önlemleri

| Hata | Belirti | Önlem |
|---|---|---|
| **Uzamsal kayma** | Göz kafanın dışında, kol gövdeden kopuk, şapka havada | §3.3: her nesne kendi (0,0)'ı etrafında, ebeveyn `translate` ile. Bağlı parçalar ebeveynin **içinde** çizilir. |
| **transform-origin tuzağı** | Kol omuzdan değil tuvalin sol-üst köşesinden döner | SVG'de `rotate(a)` (0,0) etrafında döner. `rotate(a, cx, cy)` biçimini kullan ya da film.py pivotuna bırak (aşağıda). |
| **Ressam algoritmasını unutmak** | Ön plandaki ağaç figürün arkasında kalır | SVG'de z-index yok; dosyada **sonra gelen üstte** boyanır. Sıra: gök → uzak → orta → gölgeler → özne → ön plan → ışık/fx → doku → çerçeve. |
| **Kapanmamış yol** | Dolgu beklenmedik çizgiyle kapanır, stroke ucu açık | Kapalı şekiller `Z` ile biter. Stroke'lu kapalı şekilde `Z` yoksa köşede çentik oluşur. |
| **NaN / boş koordinat** | Öğe görünmez ya da render hata verir | Python'da her sayıyı `f"{v:.1f}"` ile yaz; bölme öncesi sıfır kontrolü; `math.isfinite` ile süz. |
| **Yanlış `gradientUnits`** | Gradyan beklenen yerde değil ya da tek renk | Varsayılan `objectBoundingBox` (0–1 kesirleri, kutuya göre; dar/uzun kutuda açı çarpılır). Sahne boyunca süren ışık ya da canlandırılacak `x1/x2` için `gradientUnits="userSpaceOnUse"` ve tuval koordinatları kullan. Yatay/dikey çizgi gibi **yüksekliği/genişliği sıfır** öğeye bbox gradyanı uygulanmaz. |
| **`<use>` ile id çoğalması** | `url(#x)` yanlış öğeyi bulur, spec "id bulunamadı" ya da yanlış katmanı oynatır | Şablon içinde id kullanma; klonun kendisine id ver. |
| **Font yedeği yok** | Başka makinede metin taşar ya da kutucuk olur | `font-family="'Noto Sans', 'DejaVu Sans', Arial, sans-serif"` gibi zincir; Türkçe glif (ğ, ş, İ) olan font seç. Kritik başlıkları gerekirse `path`'e çevir. |
| **Filtre bölgesi küçük** | Blur, glow ya da displacement kenarda kare gibi kesilir | `<filter>` varsayılanı `x="-10%" y="-10%" width="120%" height="120%"`'dir. Glow/blur için `-30% / 160%`, ince yatay şeritler için `filterUnits="userSpaceOnUse"` ve tuval koordinatları ver. |
| **Kimliksiz katman** | Spec'te hareket ettirilecek parça yok | Plan aşamasında id'leri sabitle (§2). |
| **Sonsuz/aşırı detay** | Dosya MB'larca, render yavaş | Sayıları 1 ondalıkla yaz; tekrarı `<use>`'a, parçacığı `particles`'a bırak. |
| **Kontur kalınlığı ölçekle büyüyor** | `scale(3)` ile büyütülen bulutun çizgisi kalınlaşır | Gerekiyorsa `vector-effect="non-scaling-stroke"`; ya da şablonu doğru boyutta çiz. |

### transform-origin: SVG ile CSS farkı

- SVG öğelerinde varsayılan `transform-origin` **`0 0`**'dır ve varsayılan `transform-box` **`view-box`**'tır: yani dönme merkezi tuvalin (en yakın viewport'un) orijinidir. HTML öğelerinde ise varsayılan `50% 50%`'dir. Bu fark, "CSS'te ortadan dönüyordu, SVG'de köşeden dönüyor" şaşkınlığının kaynağıdır.
- CSS ile SVG öğesini kendi merkezinden döndürmek için `transform-box: fill-box; transform-origin: 50% 50%;` gerekir. `fill-box` yüzdeleri öğenin geometrik sınır kutusuna göre hesaplatır. Tarihsel olarak Firefox, Chrome ve Safari yüzde değerli `transform-origin`'i SVG'de farklı yorumladı; `transform-box` desteği Firefox 55 ile geldi. Bugün üç motor da `fill-box`'ı destekler, ama **piksel cinsinden açık pivot** (`rotate(a, cx, cy)`) her yerde aynı sonucu verir.
- Nitelik olarak yazılan `transform="rotate(30, 120, 80)"` her zaman güvenlidir.

**film.py bu tuzağa düşmez,** çünkü CSS `transform-origin`'i hiç kullanmaz. Her katmanın pivotunu kendisi çözer (öncelik: spec `pivot` → SVG `data-pivot` → grubun kendi `transform`'unun yerel (0,0)'ı → sınır kutusu merkezi) ve dönüşü açık matrisle yazar: `translate(p) rotate(a) skew scale translate(−p)`. Pivot değerleri `[x, y]` (ebeveyn koordinatı), `["50%","100%"]`, `"center"`, `"bottom"`, `"top-left"`, `"origin"` vb. olabilir. Pratik kural: **uzvu eklemi (0,0)'da olacak şekilde `translate(omuzX,omuzY)` içinde çiz; başka hiçbir şey yazma.**

### Render sonrası 60 saniyelik hata taraması

1. `render.py --check`: siluet ve değer okunuyor mu?
2. Plandaki her bbox için `--crop`: nesne kutusunda mı, teğet var mı?
3. Filtreli her öğenin kenarına bak: kesik kare kenar = filtre bölgesi küçük.
4. Metin: taşma, eksik Türkçe karakter.
5. Animasyon varsa `film.py --strip`: pivotlar doğru eklemde mi?

---

## 5. Çizerek belirme (line drawing)

**Ne:** Bir çizginin kalem gibi baştan sona çizilerek ortaya çıkması. Mekanizma: `stroke-dasharray` ile çizgiyi tek bir "dash + boşluk"a çevirmek (ikisi de yol uzunluğu kadar), sonra `stroke-dashoffset`'i uzunluktan sıfıra indirmek. `pathLength="1"` niteliği yolun uzunluğunu 1 kabul ettirir; dash değerleri de bu birimde yorumlanır, böylece her yol için `dasharray="1"` ve offset `1 → 0` yeter.

**Ne zaman:** Harita rotası, imza/kaligrafi, belgeselde şema, gravür ve blueprint üslubunda nesnenin "inşa edilmesi", jenerik açılışı, düşüncenin oluşması. Duygu: yaratım, keşif, zaman içinde ilerleme.

```xml
<!-- Bağımsız SVG (SMIL): yalnızca standalone .svg teslimi için -->
<path d="M100,500 C300,200 600,800 900,400" pathLength="1"
      fill="none" stroke="#1d3557" stroke-width="6" stroke-linecap="round"
      stroke-dasharray="1" stroke-dashoffset="1">
  <animate attributeName="stroke-dashoffset" from="1" to="0" dur="2s"
           fill="freeze" calcMode="spline" keyTimes="0;1" keySplines="0.65 0 0.35 1"/>
</path>
```

**paint-ai'de:** track key'i `draw` (0–1). film.py yolun gerçek uzunluğunu `getTotalLength()` ile kendisi ölçer; bir `<g>`'ye uygulanırsa içindeki her stroke'lu şekle ayrı ayrı uygulanır.

```json
"tracks": {
  "rota":  [{"t": 0.5, "draw": 0}, {"t": 3.0, "draw": 1, "ease": "easeInOutSine"}],
  "harita-metin": [{"t": 2.6, "opacity": 0}, {"t": 3.2, "opacity": 1}]
}
```

Dolgulu bir şekil önce konturu çizilip sonra dolgusu gelsin istersen iki kardeş katman kur: `X-kontur` (`draw`) ve `X-dolgu` (`opacity`, kontur bitimine 0.2 sn kala başlar).

**Tuzaklar:**
- film.py `draw` kullanılan yollara **`pathLength` niteliği koyma**: film.py dash değerlerini gerçek uzunlukla yazar, `pathLength` bunları yeniden ölçekler ve çizgi anında tamamen görünür.
- Çizginin yönü `d`'nin yazılış yönüdür. Ters çiziliyorsa yolu ters sırada yaz.
- `stroke-linecap="round"` ise `draw=0` anında bile uçta küçük bir nokta görünür; başlangıç key'ine `opacity: 0` ekle ya da `draw` 0.001'den başlat.
- Çok parçalı (`M ... M ...`) yolda dash uzunluğu tüm alt yolların toplamıdır; parçalar sırayla çizilir. Eş zamanlı çizilmesi gerekenleri ayrı yol yap.
- Dolgulu şekilde `draw` hiçbir şey göstermez (yalnızca stroke).

**Varsayılanlar:** imza/el yazısı 1.5–3 sn `linear` ya da `easeInOutSine`; harita rotası 2–4 sn `easeInOutSine`; şema çizgileri arasında 0.1–0.2 sn kademe (stagger); kontur bitince dolgu 0.3–0.5 sn'de gelir.

---

## 6. Şekil dönüşümü (morph)

**Ne:** Bir yolun `d` değerinin başka bir şekle akarak dönüşmesi (damla → kalp, ay → kalkan, tomurcuk → çiçek, ağız şekilleri arası yumuşak geçiş).

**Neden nokta sayısı önemli:** Tarayıcı iki `d` arasında ancak komut yapısı **birebir aynıysa** (aynı sayıda ve türde komut) ara değer üretebilir; SMIL `values` ile morph bu yüzden "aynı düğüm sayısı" ister. Eşleşmeyen şekillerde ya hiç geçiş olmaz ya da şekil kendi içine katlanır. flubber gibi kütüphaneler bu sorunu iki şekli **ortak bir nokta sayısına yeniden örnekleyip** (resample) noktaları en iyi eşleşecek şekilde döndürerek çözer. film.py de aynısını yapar: her şekli yay uzunluğuna göre 200 noktaya örnekler, kapalı şekillerde başlangıç noktasını ve yönü en küçük kaymaya göre hizalar.

**Ne zaman:** Eşleşme kesmesi (§20.4), dönüşüm metaforu (tırtıl → kelebek, tohum → ağaç), logo açılışı, sıvı/duman, karakter ifadesi geçişi (yalnızca yakın planda; uzakta `switches` yeter).

```xml
<!-- SMIL ile (yalnızca düğüm yapısı aynıysa çalışır): 4 kübik eğri ↔ 4 kübik eğri -->
<path id="damla" fill="#e2603f"
      d="M0,-80 C40,-30 60,0 60,30 C60,65 30,90 0,90 C-30,90 -60,65 -60,30 C-60,0 -40,-30 0,-80 Z">
  <animate attributeName="d" dur="1.2s" fill="freeze" calcMode="spline" keyTimes="0;1"
           keySplines="0.65 0 0.35 1"
           values="M0,-80 C40,-30 60,0 60,30 C60,65 30,90 0,90 C-30,90 -60,65 -60,30 C-60,0 -40,-30 0,-80 Z;
                   M0,-30 C30,-90 90,-60 70,0 C60,35 20,60 0,90 C-20,60 -60,35 -70,0 C-90,-60 -30,-90 0,-30 Z"/>
</path>
```

**paint-ai'de:** hedef şekli `<defs>` içinde ayrı bir `<path id="kalp">` olarak çiz; track'e `morph` ya da doğrudan `d` key'i ver.

```json
"tracks": {
  "damla": [
    {"t": 1.0, "morph": "@self"},
    {"t": 2.2, "morph": "kalp", "ease": "easeInOutCubic"},
    {"t": 3.5, "morph": "kalp", "hold": 0.6},
    {"t": 4.6, "d": "M-60,-60 L60,-60 L60,60 L-60,60 Z", "ease": "easeInOutBack"}
  ]
}
```

**Tuzaklar:**
- Yalnızca `<path>` morph edilir (`circle`/`rect` değil; onları path'e çevir).
- **Tek alt yollu** şekiller kullan. Delikli ya da çok parçalı yol (`M...Z M...Z`) tek çizgiye örneklenir ve parçalar arasında çizgi çeker. Göz + yüz gibi bileşik şekilleri ayrı yollara böl, her birini ayrı morph et.
- Morph sonrası `d`, 200 noktalı bir çokgendir (`L` parçaları). Ekranda yumuşak görünür; ama yakın planda çok sivri köşeler biraz yuvarlanır.
- Açık yol ↔ kapalı yol geçişi `Z`'yi düşürür; ikisini de aynı türde tut.
- Şekillerin ağırlık merkezleri çok farklıysa morph "kayarak" olur. İkisini de aynı (0,0) etrafında çiz, konumu ebeveyn grubun `x/y` track'iyle taşı.
- Dönüşümün ortası (t = 0.5) çoğu zaman en çirkin karedir: `--still` ile ortayı kontrol et; gerekiyorsa ortaya bir ara şekil key'i ekle.

**Varsayılanlar:** 0.6–1.2 sn; `easeInOutCubic` (yumuşak), `easeOutBack` (canlı, aşmalı varış), sıvı için `easeInOutSine`. Dönüşümden sonra 0.3–0.6 sn hold.

---

## 7. Yol üzerinde hareket (motion path)

**Ne:** Bir nesnenin görünmez bir rota boyunca ilerlemesi, isteğe bağlı olarak rotanın teğetine dönmesi. SMIL'de `<animateMotion rotate="auto">` + `<mpath>`, CSS'te `offset-path` + `offset-distance` + `offset-rotate: auto`.

**Ne zaman:** Uçan kuş, kâğıt uçak, haritada gemi/kervan, düşen yaprak, arı, top atışı, kamera "fly-through" hissi veren ön plan öğesi. Düz `x/y` key'leri robotik görünür; yay ve S eğrisi canlılık verir (Arcs ilkesi).

```xml
<!-- SMIL (standalone .svg için) -->
<path id="rota" d="M100,700 C500,300 900,900 1500,350" fill="none" stroke="none"/>
<g id="ucak">
  <path d="M-30,-8 L30,0 L-30,8 L-20,0 Z" fill="#f4f1ea"/>   <!-- burnu +x yönünde -->
  <animateMotion dur="4s" rotate="auto" fill="freeze" keyPoints="0;1" keyTimes="0;1"
                 calcMode="spline" keySplines="0.37 0 0.63 1"><mpath href="#rota"/></animateMotion>
</g>
```

**paint-ai'de:** track düzeyinde `path`, key'lerde `progress`.

```json
"tracks": {
  "ucak": {
    "path": "rota", "autoRotate": true, "rotateOffset": 0,
    "keys": [
      {"t": 0.5, "progress": 0},
      {"t": 4.5, "progress": 1, "ease": "easeInOutSine"}
    ]
  }
}
```

film.py katmanın **pivotunu** rotanın üzerindeki noktaya taşır (rota başka bir koordinat sisteminde olsa bile dönüştürür). Bu yüzden nesneyi kendi (0,0)'ı etrafında `<g id="ucak" transform="translate(...)">` içinde çiz; pivot o yerel orijindir. `autoRotate` teğete göre döndürür; nesne burnu **+x (sağa)** bakacak şekilde çizilmelidir. Burnu yukarı bakıyorsa `rotateOffset: 90`, sola bakıyorsa `180`.

İlerleme hızı ease'ten gelir; rotada sabit hızla gitmek için `linear`. Rota boyunca ek salınım (kanat çırpma, yaprak savrulması) için `loops` ekle: `{"type": "oscillate", "layer": "ucak-govde", "prop": "rotate", "amp": 6, "period": 0.9}` (alt grupta, böylece rota dönüşüyle çakışmaz).

**Tuzaklar:**
- `progress` key'i track düzeyinde `path` olmadan hata verir.
- Rota yolunu görünmez yap (`stroke="none"`) ama `display:none` yapma; `getTotalLength` bazı motorlarda gizli öğede sorun çıkarabilir. `<defs>` içinde tutmak güvenlidir.
- Keskin köşeli rotada `autoRotate` anlık 90° döner; köşeleri Bézier ile yumuşat.
- CSS `offset-path` modern motorlarda geniş destekli (Safari 16+); `offset-path` içinde `url(#id)` ile SVG yolu gösterme desteği daha yenidir ve motorlar arası farklıdır. Bağımsız SVG'de SMIL `animateMotion` daha güvenilirdir; film için `progress` kullan.

**Varsayılanlar:** kuş geçişi 2–4 sn (`easeInOutSine`); düşen yaprak 3–6 sn rota + `oscillate rotate amp 15–25, period 1.2–1.8`; atılan top `easeOutQuad` yükseliş + `easeInQuad` iniş (iki yarıya ayrı key).

---

## 8. Maske ve clip-path ile açılışlar

`clipPath` sert kenarlı (ikili) kırpar; `mask` luminans/alfa ile yumuşak geçiş verir (beyaz = görünür, siyah = gizli). İkisinin de içindeki şekiller `attr` ve normal track'lerle canlandırılabilir.

### 8.1 Perde (curtain / wipe)

```xml
<defs><clipPath id="perde"><rect id="perde-rect" x="0" y="0" width="0" height="1080"/></clipPath></defs>
<g clip-path="url(#perde)"> ... açılacak sahne ... </g>
```
```json
"perde-rect": [{"t": 0, "attr": {"width": 0}}, {"t": 1.2, "attr": {"width": 1920}, "ease": "easeInOutCubic"}]
```
Ortadan iki yana açılan perde: `x` ve `width`'i birlikte canlandır (`x: 960→0`, `width: 0→1920`). Yumuşak kenar istiyorsan `mask` + yatay gradyanlı `rect` kullan.

### 8.2 Sıvı dolum (liquid fill)

```xml
<defs>
  <clipPath id="sise-ic"><path d="M-60,-150 L60,-150 L80,150 L-80,150 Z"/></clipPath>
</defs>
<g transform="translate(960,600)">
  <g clip-path="url(#sise-ic)">
    <g id="sivi">                                    <!-- yükselen gövde -->
      <path id="dalga" d="M-300,0 Q-250,-14 -200,0 T-100,0 T0,0 T100,0 T200,0 T300,0 V400 H-300 Z" fill="#3fa7d6"/>
    </g>
  </g>
  <path d="M-60,-150 L60,-150 L80,150 L-80,150 Z" fill="none" stroke="#1d3557" stroke-width="4"/>
</g>
```
```json
"tracks": {"sivi": [{"t": 0, "y": 160}, {"t": 3, "y": -120, "ease": "easeInOutSine"}]},
"loops":  [{"type": "oscillate", "layer": "dalga", "prop": "x", "amp": 50, "period": 1.6}]
```
Dalga yolu, kabın genişliğinden en az 2 periyot fazla uzun olmalı ki yatay salınımda kenar açılmasın.

### 8.3 Işık süpürmesi (light sweep / parıltı)

Metalik yazı, kılıç, cam üzerinde kayan parıltı. Gradyanı `userSpaceOnUse` tanımla ve `x1/x2`'yi canlandır:

```xml
<linearGradient id="parilti" gradientUnits="userSpaceOnUse" x1="-400" y1="0" x2="-200" y2="0">
  <stop offset="0" stop-color="#fff" stop-opacity="0"/>
  <stop offset="0.5" stop-color="#fff" stop-opacity="0.85"/>
  <stop offset="1" stop-color="#fff" stop-opacity="0"/>
</linearGradient>
<text x="960" y="560" text-anchor="middle" font-size="160" fill="#c9a24a">ALTIN</text>
<text x="960" y="560" text-anchor="middle" font-size="160" fill="url(#parilti)"
      style="mix-blend-mode:screen">ALTIN</text>
```
```json
"parilti": [{"t": 1.0, "attr": {"x1": -400, "x2": -200}},
            {"t": 1.9, "attr": {"x1": 2000, "x2": 2200}, "ease": "easeInOutSine"}]
```
Çapraz süpürme için `y1/y2`'yi de farklı ver (ör. `y1=0, y2=200`). Alternatif: stop `offset` değerlerini `attr` ile kaydırmak (her stop ayrı id ve track ister; daha zahmetli).

### 8.4 İris (açılan / kapanan daire)

```xml
<defs><mask id="iris-m"><rect x="-500" y="-500" width="2920" height="2080" fill="#000"/>
  <circle id="iris-c" cx="1180" cy="420" r="0" fill="#fff"/></mask></defs>
<g mask="url(#iris-m)"> ... sahne ... </g>
```
```json
"iris-c": [{"t": 0, "attr": {"r": 0}}, {"t": 1.0, "attr": {"r": 1400}, "ease": "easeInCubic"}]
```
Merkezi karakterin yüzüne koy. Kapanan iris için `r` büyükten 0'a (`easeInCubic`). Yarıçap, merkezden en uzak köşeye mesafeden büyük olmalı: `r ≥ hypot(max(cx, W−cx), max(cy, H−cy))`. Planlar arası standart iris için film.py `transition: "iris"` zaten var; bu tarif plan **içi** iris içindir.

**Tuzaklar:** `mask` içindeki renkler luminanstır (beyaz görünür); `clipPath` içinde `fill` önemsizdir. `clipPath` içindeki öğeler `clip-path` uygulanan öğenin koordinat sistemindedir (varsayılan `clipPathUnits="userSpaceOnUse"`); kırpılan grup `translate` edilirse clip de onunla gider. Maske/clip içindeki öğeye stroke'un katkısı yoktur (clip yalnızca geometri).

**Varsayılanlar:** perde 0.8–1.4 sn `easeInOutCubic`; sıvı dolum 2–4 sn `easeInOutSine`, dalga genliği 8–16 px; parıltı 0.6–1.0 sn, her 3–5 sn'de bir tekrar; iris 0.6–1.0 sn.

---

## 9. Cut-out 2D rig ve pivot

**Ne:** Karakteri, eklemlerden bağlı ayrı parçalar (kesik kâğıt kukla, Karagöz tasviri) olarak kurmak ve parçaları eklem noktası etrafında döndürmek. Hiyerarşi ileri kinematiktir: üst kol dönünce ön kol ve el onunla gelir.

**Hiyerarşi:**

```
govde (pivot: kalça)
├── bas (pivot: boyun)
│   ├── goz-bebek, kas, agiz (switch)
├── kol-arka (pivot: omuz)  → on-kol-arka (pivot: dirsek) → el-arka (pivot: bilek)
├── (gövde şekli burada çizilir: arka kol önce, ön kol sonra)
└── kol-on  (pivot: omuz)  → on-kol-on  (pivot: dirsek) → el-on  (pivot: bilek)
```

**SVG (her parça kendi ekleminde (0,0)):**

```xml
<g id="ali" transform="translate(960,620)">                 <!-- kalça = (0,0) -->
  <g id="ali-kol-arka" transform="translate(-18,-150)"> ... </g>
  <path d="M-40,-170 C-45,-60 -35,0 0,0 C35,0 45,-60 40,-170 Z" fill="#3f6e74"/>  <!-- gövde -->
  <g id="ali-bas" transform="translate(0,-185)">
    <circle cy="-45" r="45" fill="#f1c7a5"/>
  </g>
  <g id="ali-kol" transform="translate(22,-150)">           <!-- omuz -->
    <path d="M0,0 L0,70" stroke="#3f6e74" stroke-width="20" stroke-linecap="round"/>
    <g id="ali-onkol" transform="translate(0,70)">           <!-- dirsek -->
      <path d="M0,0 L0,62" stroke="#f1c7a5" stroke-width="16" stroke-linecap="round"/>
      <g id="ali-el" transform="translate(0,62)">            <!-- bilek -->
        <circle r="11" fill="#f1c7a5"/>
      </g>
    </g>
  </g>
</g>
```

Python'da `svgkit.pivot(gid, px, py, inner)` ve `svgkit.gopen(...)` bu kalıbı üretir.

**paint-ai'de:** pivot yazmana gerek yok; her grubun `transform`'u yerel (0,0)'ı pivot yapar. El sallama (anticipation + overshoot + follow-through):

```json
"tracks": {
  "ali-kol":   [{"t": 1.0, "rotate": 0}, {"t": 1.25, "rotate": 12, "ease": "easeOutQuad"},
                {"t": 1.7, "rotate": -150, "ease": "cubic-bezier(.34,1.56,.64,1)"}],
  "ali-onkol": [{"t": 1.08, "rotate": 0}, {"t": 1.33, "rotate": 8, "ease": "easeOutQuad"},
                {"t": 1.82, "rotate": -35, "ease": "easeOutBack"}],
  "ali-el":    [{"t": 1.15, "rotate": 0}, {"t": 1.95, "rotate": -20, "ease": "easeOutBack"}]
}
```

Alt parçaların zamanı 0.05–0.15 sn **gecikir**, genliği küçülür: bu follow-through'dur (§18).

**Tuzaklar:**
- Pivot ebeveynin koordinatındadır; iç içe grupta pivotu elle verirsen ebeveynin yerel sistemine göre ver (film-yapimi §9).
- Eklemde boşluk/kırık görünmesin diye parçaları eklemde **üst üste bindir**: üst kolun ucu ve ön kolun başı yuvarlak (`stroke-linecap="round"` ya da daire "eklem kapağı").
- Dönüşte ön kol gövdenin arkasına geçmesi gerekiyorsa sıra değişmez; bunun için ayrı poz (switch) çiz.
- CSS ile canlandırırsan `transform-box: fill-box` gerekir; film.py ile gerekmez (§4).
- Ölçek (squash) için pivot ayağın tabanı olmalı (`"pivot": "bottom"`).

**Varsayılanlar:** omuz dönüşleri 60–160°, dirsek 0–140° (tek yönlü!), baş ±15°, gövde eğilmesi ±8°. Gecikme zinciri: omuz 0 → dirsek +0.08 → bilek +0.15 sn.

---

## 10. Kinetik tipografi

**Ne:** Yazının harf ya da kelime bazında hareketle sahneye girmesi (yükselme, dönme, ölçek, sıçrama) ya da bir yol boyunca akması.

**Ne zaman:** Başlık kartı, sözler (müzik videosu), belgeselde anahtar kavram, alıntı, sosyal medya kancası (ilk 3 sn). Okunurluk her zaman önce gelir: hareket bitince yazı en az okuma süresi kadar sabit kalmalı (yonetmenlik §4.5).

### 10.1 Harf/kelime kademesi (`letters`)

```xml
<text id="baslik" x="960" y="540" text-anchor="middle" font-size="120"
      font-family="'Noto Serif', Georgia, serif" fill="#f3e9d8">Bir Zamanlar</text>
```
```json
"loops": [{
  "type": "letters", "layer": "baslik", "t0": 1.0, "t1": 5.5,
  "by": "char", "stagger": 0.04, "duration": 0.5,
  "from": {"y": 30, "opacity": 0, "scale": 0.6, "rotate": -10},
  "ease": "easeOutBack"
}]
```
film.py metni harf (ya da `"by": "word"` ile kelime) parçalarına böler, her parçayı kendi merkezinden `from` durumundan dinlenme durumuna getirir. `t1` verilirse aynı kademeyle çıkar (`"to"` verilmezse `from`'a geri döner). Toplam giriş süresi = `duration + (n−1)·stagger`; 12 harf, 0.04 kademe, 0.5 süre → 0.94 sn.

### 10.2 Yol üzerinde akan yazı (`textPath startOffset`)

```xml
<defs><path id="yazi-yolu" d="M200,700 C600,400 1300,1000 1720,600"/></defs>
<text font-size="56" fill="#fff3c4">
  <textPath id="akan" href="#yazi-yolu" startOffset="0">Rüzgâr hikâyeyi taşıdı…</textPath>
</text>
```
```json
"akan": [{"t": 0, "attr": {"startOffset": -900}}, {"t": 6, "attr": {"startOffset": 1700}, "ease": "linear"}]
```
`startOffset` sayı olarak verildiğinde kullanıcı birimidir (yüzde değil). Yazının yolun dışına taşan kısmı görünmez; giriş için negatif başla.

**Tuzaklar:** `letters` yalnızca `<text>` öğesinde çalışır (`<g>` değil). Harf aralığı fontla hesaplanır: `--still` ile font yüklendi mi kontrol et. Türkçe noktalı harfler (İ, ı) fontta yoksa yedek fonta düşer ve metrik kayar. Bir anda tek kinetik metin olsun; altyazı ile aynı anda büyük başlık okunmaz.

**Varsayılanlar:** `stagger` harf için 0.025–0.06 sn, kelime için 0.08–0.15 sn; `duration` 0.35–0.7 sn. Ease: zarif `easeOutCubic`, canlı `easeOutBack`, sert/vurucu `easeOutExpo`. `from.y` = font boyunun %20–40'ı; `rotate` ±5–15°; `scale` 0.5–0.8.

---

## 11. Paralaks, sanal kamera ve sarsıntı

**Ne:** viewBox'ı değiştirerek pan (yatay), tilt (dikey), dolly/zoom (genişlik) yapmak; katmanları farklı derinlik katsayılarıyla kaydırarak çok düzlemli (multiplane) derinlik üretmek.

**Ne zaman:** Ken Burns belgesel, mekân tanıtımı, odak değiştirme, "dünyanın içine girme". Hareket bir motivasyona bağlı olsun (yonetmenlik §3.5).

**SVG hazırlığı:** her derinlik bir kök `<g>`: `gok`, `uzak`, `orta`, `ozne`, `on`. Uzak ve ön katmanlar viewBox'tan 300–400 px taşar.

```json
"camera": [
  {"t": 0, "view": [0, 0, 1920]},
  {"t": 6, "view": [380, 120, 1400], "ease": "easeInOutSine"}
],
"parallax": {"gok": 0, "uzak": 0.35, "orta": 0.7, "ozne": 1, "on": 1.35}
```

Paralaks katsayısı rehberi: gök/güneş 0–0.1, dağ 0.2–0.4, orta plan 0.6–0.8, özne 1, ön plan 1.2–1.5. Ön plan katsayısı büyüdükçe taşma payı da büyümeli: gereken pay ≈ `|1 − p| × kamera kayması`.

**Kamera dili (yalnızca SVG tarafı):**
- *Pan:* `center` değişir, `zoom` sabit. 1920'lik tuvalde 4–8 sn'de 300–700 px rahat bir pan'dır.
- *Tilt:* `center[1]` değişir; gökten yere inen açılış (2–4 sn).
- *Dolly-in / push:* `zoom` 1 → 1.15–1.3 (8 sn). Hızlı vurgu (punch-in): 1 → 1.3, 0.2 sn, `easeOutExpo`.
- *Dolly-zoom (vertigo) taklidi:* kamera `zoom`'u artarken arka plan katmanının paralaksını 0'a yakın tut, özneye ters yönde `scale` ver (özne aynı boyda kalır, arka plan büyür).

**Kamera sarsıntısı:**
```json
"loops": [
  {"type": "shake", "layer": "@camera", "amp": 10, "freq": 9, "t0": 5.0, "t1": 5.4, "decay": true},
  {"type": "oscillate", "layer": "@camera", "prop": "x", "amp": 3, "period": 4.1},
  {"type": "oscillate", "layer": "@camera", "prop": "y", "amp": 2, "period": 3.3}
]
```
- Darbe/patlama: `amp` 8–16 px, 0.2–0.4 sn, `decay: true`.
- Ağır adım/deprem gürültüsü: `amp` 3–6, `freq` 6–8, adım anlarında kısa pencereler.
- El kamerası: iki `oscillate` (x ve y) **asal sayıya yakın, farklı periyotlarla** (4.1 ve 3.3 sn), genlik 2–4 px; tekrar fark edilmez (§20.10).
- Tek katmanı sarsmak (ör. titreyen kapı) için `layer` olarak o katmanın id'sini ver.

**Tuzaklar:** Sarsıntı kenarda boşluk açar; o planın viewBox'ı çizimin içinde en az `amp` kadar pay bırakmalı. Paralaks yalnızca kök seviyedeki (ebeveyni transform'suz) katmanlarda anlamlıdır. Zoom ve pan'ı aynı anda farklı ease'lerle yapma; tek key dizisinde ikisini birlikte ver.

---

## 12. Line boil (titreyen çizgi)

**Ne:** Elle çizilmiş animasyonda aynı karenin her seferinde yeniden çizilmesinden doğan hafif, canlı titreşim. Geleneksel olarak aynı poz 2–3 kez küçük farklarla çizilip döngüye alınır. Vektörde: `feTurbulence` gürültüsü ile `feDisplacementMap` kenarları birkaç piksel ötelenir; gürültünün `seed`'i saniyede 8–12 kez değişince çizgi "kaynar".

**Ne zaman:** Çocuk kitabı, karakalem, mum boya, suluboya, "el yapımı" his isteyen her üslup; statik bir sahnede bile canlılık (hold anlarında). Teknik/kurumsal flat üslupta kullanma.

```xml
<filter id="boil" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB">
  <feTurbulence type="turbulence" baseFrequency="0.03" numOctaves="1" seed="1" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="2.5" xChannelSelector="R" yChannelSelector="G"/>
</filter>
```

**paint-ai'de:**
```json
"loops": [
  {"type": "boil", "layer": "cizim", "scale": 2, "freq": 0.03, "fps": 12, "octaves": 1},
  {"type": "boil", "layer": "ali", "scale": 1.5, "freq": 0.04, "fps": 8, "seed": 40, "t0": 2, "t1": 9}
]
```
film.py katmana kendi filtresini bağlar ve her karede `seed = 1 + floor(t·fps) + seed_ofseti` yazar; `t0/t1` dışında `scale` 0 olur (titreşim durur). Aynı katmanda `blur` da varsa sıra: boil → blur.

**Bağımsız SVG için SMIL karşılığı** (seed yerine `baseFrequency`'yi kesikli değiştirmek tüm motorlarda daha öngörülebilir):
```xml
<feTurbulence type="turbulence" baseFrequency="0.03" numOctaves="1" result="n">
  <animate attributeName="baseFrequency" dur="0.25s" calcMode="discrete" repeatCount="indefinite"
           values="0.030;0.034;0.028"/>
</feTurbulence>
```
3 değer / 0.25 sn = 12 değişim/sn.

**Tuzaklar:**
- Kendi filtresi olan katmana boil verirsen film.py onun filtresini değiştirir; kâğıt/glow filtresini üst gruba taşı.
- Bütün sahneye tek boil vermek yerine çizgi katmanlarına ver; düz gök/zemin kaynarsa "bozuk sinyal" gibi durur.
- `scale` > 4 çizgiyi okunmaz yapar; ince (1–2 px) kontur büyük scale'de kopar.
- Boil + `stepFps: 12` birlikte çok uyumludur: hem poz hem çizgi 12 fps'te değişir (§20.11).
- feTurbulence pahalıdır; tam ekran katmanda render süresi belirgin artar (§21).

**Varsayılanlar:** `fps` 8–12 (6 = sarsak, 24 = vızıltı); `scale` 1.5–3 (ince çizgi 1–1.5, kalın mum boya 3); `freq` 0.02–0.05 (düşük = yumuşak dalga, yüksek = pürüzlü kenar); `octaves` 1–2.

---

## 13. Gooey (yapışkan damla)

**Ne:** Birbirine yaklaşan şekillerin sıvı damlaları gibi birleşip ayrılması. Tarif: önce grubun tamamını bulanıklaştır, sonra **alfa kanalının kontrastını** `feColorMatrix` ile çok artır. Bulanık kenarlarda alfa yumuşak bir eğimdir; `A' = 18·A − 7` eşiklemesi bu eğimi keskin bir kenara çevirir ve yakın şekillerin bulanık halkaları kesiştiği yerde "köprü" oluşur. Eşik `A = 7/18 ≈ 0.39` civarındadır.

**Ne zaman:** Sıvı, lav lambası, hücre bölünmesi, damla, mürekkep, büyü/enerji topları, organik geçiş (iki karakterin ruhunun birleşmesi gibi metaforlar), ebru hissi.

```xml
<filter id="goo" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">
  <feGaussianBlur in="SourceGraphic" stdDeviation="12" result="b"/>
  <feColorMatrix in="b" type="matrix" result="g"
                 values="1 0 0 0 0  0 1 0 0 0  0 0 1 0 0  0 0 0 18 -7"/>
  <feComposite in="SourceGraphic" in2="g" operator="atop"/>  <!-- iç renkleri keskin tut -->
</filter>
<g filter="url(#goo)">
  <g id="damla-a"><circle r="70" fill="#e2603f"/></g>
  <g id="damla-b" transform="translate(220,0)"><circle r="50" fill="#e2603f"/></g>
</g>
```

**paint-ai'de:** filtre **ebeveyn** grupta kalır, damlaları alt gruplarda track ile hareket ettir:
```json
"tracks": {
  "damla-b": [{"t": 0, "x": 0}, {"t": 1.5, "x": -150, "ease": "easeInOutSine"},
              {"t": 3.0, "x": 0, "ease": "easeInOutSine"}]
},
"loops": [{"type": "oscillate", "layer": "damla-a", "prop": "scaleY", "amp": 0.06, "period": 1.3}]
```

**Tuzaklar:**
- Damlalar **aynı renkte** olmalı; farklı renkler birleşme bölgesinde çamurlaşır (atop ile kenar keskin kalır ama köprünün rengi karışır).
- Matristeki `18 −7` oranı blur'a göre ayarlanır: blur büyürse eşik bölgesi genişler. Daha sert kenar `25 −10`, daha yumuşak `12 −5`.
- `stdDeviation` kullanıcı biriminde; kamera zoom'unda etki çizimle birlikte ölçeklenir (doğru davranış).
- Filtreyi damlaların kendisine değil grubuna koy; film.py `blur/boil` aynı katmana verilirse gooey filtresinin yerini alır.
- İnce çizgiler gooey içinde yok olur (alfa eşiğin altında kalır).

**Varsayılanlar:** `stdDeviation` ≈ en küçük damla yarıçapının 0.2–0.35'i (r=50 → 10–17); matris `18 −7`; damla hızları yavaş (1–2 sn yaklaşma, `easeInOutSine`).

---

## 14. Alan derinliği ve rack focus

**Ne:** Kamera merceğinin sığ alan derinliğini taklit etmek: odaktaki plan keskin, önü ve arkası bulanık. **Rack focus** odak düzleminin bir plandan diğerine kaydırılmasıdır: dikkat yönlendirmenin sinemadaki en zarif yolu.

**Ne zaman:** İki karakter arasında dikkat aktarımı, ön planda bir nesnenin (mektup, silah, fotoğraf) anlam kazanması, "fark etme" anı; ön plan siluet çerçevesinin bulanıklaştırılması (§20.2).

```xml
<filter id="dof-uzak" x="-10%" y="-10%" width="120%" height="120%">
  <feGaussianBlur stdDeviation="3"/>
</filter>
<g id="uzak" filter="url(#dof-uzak)"> ... </g>
```

**paint-ai'de (rack focus):**
```json
"tracks": {
  "on-mektup": [{"t": 2.0, "blur": 0}, {"t": 2.9, "blur": 6, "ease": "easeInOutSine"}],
  "arka-anne": [{"t": 2.0, "blur": 6}, {"t": 2.9, "blur": 0, "ease": "easeInOutSine"}]
}
```
Kendi filtre düğümünü sürmek istersen (ör. tek filtrede birden çok primitif):
```json
"uzak-blur": [{"t": 0, "attr": {"stdDeviation": 0}}, {"t": 1, "attr": {"stdDeviation": 4}}]
```
(`uzak-blur`, `<feGaussianBlur id="uzak-blur">` öğesinin id'sidir.)

**Plan bazında statik alan derinliği (1920 genişlik):** çok uzak 2–4 px, uzak 1–2 px, orta (odak) 0, ön plan 4–8 px. Odak hep tek planda; iki plan aynı anda keskinse göz kararsız kalır.

**Tuzaklar:**
- Blur kenarları filtre bölgesinde kesilir; film.py'nin otomatik filtresi `−25%/150%` bölge kullanır, büyük blur'larda bile genellikle yeter. Kendi filtrende bölgeyi genişlet.
- Blur katmanı kenarda saydamlaşır: arka plan katmanı viewBox'ın kenarına kadar çiziliyse kenarda koyu/şeffaf hale oluşur. Taşma payı (≥ 2×blur) bırak.
- Rack focus sırasında hiçbir şey hareket etmesin; tek olay odak kayması olsun.
- Animasyonlu blur pahalıdır (§21); MP4'te sadece render süresini uzatır, `--html`'de akıcılığı düşürür.

**Varsayılanlar:** rack focus 0.6–1.2 sn, `easeInOutSine`; blur 0 → 4–6 px; odak değişiminden sonra 0.5 sn hold.

---

## 15. Glow, god rays ve ışık sızıntısı

### 15.1 Glow (ışıma)

Bulanık kopyaları keskin orijinalin altına yığmak:
```xml
<filter id="glow" x="-40%" y="-40%" width="180%" height="180%" color-interpolation-filters="sRGB">
  <feGaussianBlur in="SourceGraphic" stdDeviation="4"  result="b1"/>
  <feGaussianBlur in="SourceGraphic" stdDeviation="14" result="b2"/>
  <feMerge><feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
<g filter="url(#glow)"><g id="fener-alev"> ... </g></g>
```
Nefes alan ışık: filtre düğümünü `attr` ile sür (`{"t":0,"attr":{"stdDeviation":10}}` ↔ `14`) ya da daha ucuzu, ayrı bir yumuşak hale katmanının `opacity`'sini salındır: `{"type":"oscillate","layer":"fener-hale","prop":"opacity","amp":0.12,"period":2.3}`.

### 15.2 Radial gradyan hale (filtresiz, ucuz)

```xml
<radialGradient id="hale" cx="0.5" cy="0.5" r="0.5">
  <stop offset="0" stop-color="#ffd27a" stop-opacity="0.9"/>
  <stop offset="0.35" stop-color="#ffb347" stop-opacity="0.35"/>
  <stop offset="1" stop-color="#ffb347" stop-opacity="0"/>
</radialGradient>
<circle id="fener-hale" cx="0" cy="0" r="220" fill="url(#hale)" style="mix-blend-mode:screen"/>
```
Filtre kullanmadığı için her yerde hızlıdır; animasyonlu ışıkta önce bunu dene.

### 15.3 God rays (ışık huzmeleri)

Pencere, orman tavanı, bulut arası güneş. Kaynaktan yayılan 4–9 ince dörtgen/üçgen; her biri uca doğru şeffaflaşan `linearGradient`, toplu blur ve `screen` karışımı:
```xml
<linearGradient id="huzme" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#fff6d5" stop-opacity="0.55"/>
  <stop offset="1" stop-color="#fff6d5" stop-opacity="0"/>
</linearGradient>
<filter id="huzme-blur" x="-20%" y="-10%" width="140%" height="120%"><feGaussianBlur stdDeviation="8"/></filter>
<g id="huzmeler" transform="translate(1300,0) rotate(18)" filter="url(#huzme-blur)"
   style="mix-blend-mode:screen" opacity="0.35">
  <polygon points="-20,0 20,0 140,1100 -60,1100" fill="url(#huzme)"/>
  <polygon points="60,0 85,0 300,1100 200,1100" fill="url(#huzme)"/>
  <polygon points="-90,0 -70,0 -260,1100 -330,1100" fill="url(#huzme)"/>
</g>
```
Canlandırma: `{"type":"oscillate","layer":"huzmeler","prop":"opacity","amp":0.06,"period":5.3}` + çok yavaş `rotate` (±2°, 7.1 sn). Toz parçacıklarını (§16) huzmelerin içine koy: ışıkta görünen toz, huzmeyi inandırıcı yapar.

### 15.4 Işık sızıntısı (light leak) ve rim

- *Light leak:* kadraj kenarından giren sıcak, büyük radial gradyan (`#ff8a3d` → şeffaf), `mix-blend-mode: screen`, opaklık 0.15–0.35, yavaş `x` kayması (6–10 sn). Nostalji, anı, 16 mm hissi.
- *Rim (kontra) ışık:* §20.3'te.

**Blend modları (SVG'de CSS `mix-blend-mode` ile, Chromium'da güvenilir):**
| Mod | Etki | Kullanım |
|---|---|---|
| `screen` | yalnızca aydınlatır | ışık, hale, huzme, parıltı, light leak |
| `multiply` | yalnızca karartır | gölge, renk derecelendirme (soğuk gece), kâğıt dokusu |
| `overlay` / `soft-light` | kontrastlı renk sıçraması | akşam tonu, renk birliği; `soft-light` daha yumuşak |
| `color-dodge` | yoğun parlama | büyü, kıvılcım merkezleri (az kullan, yanık görünür) |

**Tuzaklar:** Blend modları altındaki her şeyle karışır; bir grubu yalıtmak için grubu `style="isolation:isolate"` ile sar. Glow filtresinin bölgesi küçükse ışıma kare kesilir. Çok sayıda üst üste `screen` katmanı beyaza patlar: toplam opaklığı kontrol et.

**Varsayılanlar:** glow `stdDeviation` iç 3–5 + dış 10–20; hale yarıçapı kaynağın 3–6 katı; huzme opaklığı 0.2–0.35, blur 6–10, açı ışık vektörüyle aynı (§19.2).

---

## 16. Atmosferik parçacıklar

**Ne:** Yağmur, kar, toz zerreleri, kıvılcım/kor, kabarcık. Sahneye hava, sıcaklık, mevsim ve ölçek katar.

**Ne zaman:** Atmosfer kurmak (kar = sessizlik/yalnızlık, yağmur = hüzün/gerilim, toz huzmesi = zaman/nostalji, kor = savaş/tehlike, kabarcık = su altı/masal), görsel L-cut (§20.6).

**paint-ai'de:** `particles` döngüsü deterministiktir (seed'li hash): aynı kare her render'da aynıdır ve alan t=0'da zaten "dolu"dur.
```json
"loops": [
  {"type": "particles", "layer": "kar-uzak", "kind": "snow", "count": 140, "area": [-100, -50, 2120, 1180],
   "speed": 45, "size": 2.2, "wind": 0.2, "seed": 3},
  {"type": "particles", "layer": "kar-on", "kind": "snow", "count": 40, "area": [-100, -50, 2120, 1180],
   "speed": 110, "size": 5, "wind": 0.3, "seed": 7, "t0": 0, "t1": 12}
]
```
`layer`, SVG'de **önceden açılmış boş bir `<g>`** olursa parçacıklar o katman sırasında çizilir: `kar-uzak` orta planın arkasına, `kar-on` özne ile ön plan arasına. Grup yoksa film.py en üste kendi grubunu ekler. Her parçacık rastgele bir derinlik `z` alır: uzak olan küçük, yavaş ve soluktur.

Tür varsayılanları (film.py): `rain` boy 18, hız 900; `snow` 3.2 / 70; `dust` 1.6 / 10 (yerinde süzülür, parıldar); `embers` 2.2 / 90 yukarı, parıldar; `bubbles` 4.5 / 50 yukarı, halka. `size`, `speed`, `wind`, `color` ile ezilir. `t0/t1` ile etkin aralık (giriş/çıkışta 0.6 sn yumuşak rampa).

**Elle (bağımsız SVG, CSS) kademeli zamanlama:** her parçacık aynı `@keyframes`'i farklı `animation-delay` ve süreyle oynar; gecikmeler **negatif** verilirse alan başta dolu görünür:
```xml
<style>
  .t { animation: dus 6s linear infinite; }
  @keyframes dus { from { transform: translateY(-40px); } to { transform: translateY(1120px); } }
</style>
<circle class="t" cx="210" cy="0" r="3" fill="#fff" style="animation-delay:-1.3s;animation-duration:5.3s"/>
<circle class="t" cx="770" cy="0" r="2" fill="#fff" style="animation-delay:-4.1s;animation-duration:7.1s"/>
```

**Tuzaklar:** Çok fazla parçacık sahneyi griye boğar ve odağı çalar; özne çevresinde yoğunluğu azalt (`area` ile özneyi dışarıda bırakan iki alan). Kar ve toz yavaş, yağmur hızlıdır: yağmuru yavaş verirsen "çizgi yağıyor" gibi görünür. Ön plan parçacığına hafif `blur` (iki ayrı katmanda) derinlik verir. Parçacık katmanına `boil` verme.

**Varsayılanlar:** 1920 tuvalde kar 80–200 (uzak) + 20–50 (yakın); yağmur 150–300; toz huzmede 40–80; kor 30–80; rüzgâr 0.1–0.4. Uzak/yakın oranı ≈ 3:1; yakın katman 2–2.5× boy, 2× hız.

---

## 17. Film greni ve halftone

### 17.1 Gren

- **Filmde ilk tercih:** spec üst düzeyinde `"grain": 3–8` (ffmpeg zamansal gürültü; her kare farklı, render maliyeti yok). Nostaljik/16 mm hissi 6–10; temiz modern 0–3.
- **SVG içinde statik gren** (cizim-turleri C7 `gren` filtresi): baskı/kâğıt hissidir; her karede aynıdır, film boyunca "kirli lens" gibi durur. Düşük opaklık (0.05–0.12) ile kâğıt dokusu olarak kullan.
- **SVG içinde hareketli gren:** feTurbulence `seed`'i tam sayıya kırpılarak yorumlanır; `attr` ile seed'i doğrusal artırırsan saniyede belirli sayıda değişen gren elde edersin:
```xml
<filter id="gren" x="0" y="0" width="100%" height="100%">
  <feTurbulence id="gren-n" type="fractalNoise" baseFrequency="0.9" numOctaves="1" seed="1" stitchTiles="stitch"/>
  <feColorMatrix type="saturate" values="0"/>
</filter>
<rect width="1920" height="1080" filter="url(#gren)" opacity="0.07" style="mix-blend-mode:multiply"/>
```
```json
"gren-n": [{"t": 0, "attr": {"seed": 1}}, {"t": 10, "attr": {"seed": 121}, "ease": "linear"}]
```
(10 sn'de 120 değişim = 12 değişim/sn.) Tam ekran feTurbulence her kare yeniden hesaplanır; ffmpeg `grain` çok daha ucuzdur. Bu yolu yalnızca `--html` çıktısında ya da grenin kendisinin bir sahne öğesi olduğu durumda (TV karıncalanması) kullan.

### 17.2 Halftone (raster nokta)

Ton, nokta yarıçapıyla ifade edilir. En güvenilir yol Python'da ızgara: her hücrede yerel karanlığa göre `r = r_max·√karanlık` (alan karanlıkla orantılı olsun diye karekök).
```python
import math
def halftone(tone, x0, y0, w, h, step=12, angle=45, color="#1d3557"):
    """tone(x, y) -> 0 (beyaz) .. 1 (koyu). Döndürülmüş ızgarada noktalar."""
    a = math.radians(angle); ca, sa = math.cos(a), math.sin(a); out = []
    R = math.hypot(w, h)
    for i in range(int(-R/step), int(R/step)):
        for j in range(int(-R/step), int(R/step)):
            u, v = i*step, j*step
            x, y = x0 + w/2 + u*ca - v*sa, y0 + h/2 + u*sa + v*ca
            if x0 <= x <= x0+w and y0 <= y <= y0+h:
                r = 0.5*step*1.15*math.sqrt(max(0, min(1, tone(x, y))))
                if r > 0.3: out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r:.2f}"/>')
    return f'<g fill="{color}">' + ''.join(out) + '</g>'
```
Düz alan için tek `<pattern>` (cizim-turleri B15) yeter. Risograph/halftone üslup kartı: cizim-turleri B35.

**Varsayılanlar:** ızgara adımı 1920 tuvalde 8–16 px (uzaktan bakılan poster 16–24); açılar renk başına farklı (siyah 45°, camgöbeği 15°, macenta 75°, sarı 0°) ki moire azalır.

---

## 18. Hareket ilkeleri vektör koduna

film-yapimi §2 ilkeleri spec alanlarına bağlar; burada **sayısal eğriler ve formüller** verilir.

### 18.1 Eğri kütüphanesi (cubic-bezier karşılıkları)

film.py hem adlı ease'leri hem `"cubic-bezier(x1,y1,x2,y2)"` biçimini kabul eder. x değerleri 0–1 arasında kalmak zorundadır (zaman geri gidemez); **y değerleri 0–1 dışına çıkabilir**: y < 0 geri çekilme (anticipation), y > 1 hedefi aşma (overshoot) demektir. Tek bir kübik eğri bir kez aşabilir ama birden çok sekme yapamaz; sekme için `easeOutBounce` ya da ayrı key'ler kullan.

| Ad | cubic-bezier | His |
|---|---|---|
| easeInOutSine | `(.37,0,.63,1)` | nefes, süzülme, kamera |
| easeOutQuad | `(.5,1,.89,1)` | doğal yavaşlama |
| easeInQuad | `(.11,0,.5,0)` | düşmeye başlama |
| easeInOutCubic | `(.65,0,.35,1)` | varsayılan poz-poz geçişi |
| easeOutCubic | `(.33,1,.68,1)` | yerleşme |
| easeOutExpo | `(.16,1,.3,1)` | ani tepki, punch-in, hafif nesne |
| easeInExpo | `(.7,0,.84,0)` | ağır kalkış, hızlanan çöküş |
| easeOutBack | `(.34,1.56,.64,1)` | aşıp geri oturma |
| easeInBack | `(.36,0,.66,-.56)` | önce geri çekilip çıkma |
| easeInOutBack | `(.68,-.6,.32,1.6)` | hem hazırlık hem aşma (çizgi film) |

### 18.2 On iki ilke → kod

| İlke | Vektör kodu | Sayılar |
|---|---|---|
| Squash & stretch | `scale: [sx, sy]` + `pivot: "bottom"`, **sx·sy = 1** | çarpma `[1.25, 0.8]`, uçuş `[0.85, 1.18]`, hafif `[1.08, 0.93]` |
| Anticipation | ana hareketten önce ters yönde küçük key | genlik ana hareketin %10–20'si, süre 0.15–0.3 sn, `easeOutQuad`; ya da tek segmentte `easeInBack` |
| Staging | `camera` + tek hareketli katman | bir anda bir aksiyon; diğer katmanlarda sadece nefes |
| Straight ahead / pose-to-pose | key = poz; ara kareyi film.py üretir | önce ana pozlar, sonra breakdown key'i (yolun ortasında yay) |
| Follow-through / overlap | alt parçalara gecikme + daha küçük genlik + `easeOutBack` | gecikme 0.05–0.15 sn/eklem; genlik %60–80 |
| Slow in / slow out | ease seçimi | mekanik `linear`, organik `easeInOutCubic`/`Sine` |
| Arcs | uzuvlar pivottan `rotate`; serbest nesne `progress` + yay rotası | düz `x/y` yerine yay; breakdown key'i yayın tepesine |
| Secondary action | küçük `oscillate` döngüleri | nefes `scaleY amp 0.012–0.02, period 3–4 sn`; kuyruk `rotate amp 6–12` |
| Timing | 24 fps'te kare sayısı | 2 kare = darbe, 6 = hızlı, 12 = normal, 24 = yavaş/ağır |
| Exaggeration | açı ve ölçekte %20–40 fazlası | `easeOutBack`, `(.34,1.56,.64,1)` |
| Solid drawing | çizim aşaması | tek ışık vektörü, tutarlı hacim (§19) |
| Appeal | net siluet + hold | önemli pozda `hold` 0.3–0.8 sn (§20.8) |

**Hacim korumalı squash & stretch:** `sy = 1/sx`. Python yardımcı: `def ss(k): return [round(k, 3), round(1/k, 3)]` → `ss(1.2) = [1.2, 0.833]`. Uzama hareket yönünde olur: dikey düşüşte `sy > 1`, yatay fırlayışta `sx > 1`. Çapraz hareket için uzamayı hareket açısına döndür: nesneyi bir ara gruba koy, ara gruba `rotate: θ`, içine `scale`, en içe `rotate: −θ` (yalnızca sert hızlarda gerekir).

Zıplayan top (yerden 400 px, 24 fps):
```json
"top": {"pivot": "bottom", "keys": [
  {"t": 0.00, "y": -400, "scale": [0.9, 1.11]},
  {"t": 0.45, "y": 0, "scale": [0.88, 1.14], "ease": "easeInQuad"},
  {"t": 0.50, "y": 0, "scale": [1.25, 0.8], "ease": "linear"},
  {"t": 0.58, "y": -60, "scale": [0.95, 1.05], "ease": "easeOutQuad"},
  {"t": 1.00, "y": -300, "scale": [1, 1], "ease": "easeOutQuad"}
]}
```

### 18.3 Kademe (stagger) matematiği

`n` öğe (harfler, kalabalık, ağaçlar, ızgara):
- **Sabit adım:** `gecikme_i = taban + i·adım`.
- **Toplam süreye yayma:** `adım = toplam / (n − 1)` → her öğe sayısında aynı toplam süre.
- **Merkezden dışa:** `gecikme_i = taban + |i − (n−1)/2| · adım`.
- **Eğrili dağılım:** `gecikme_i = taban + toplam · E(i/(n−1))`; `E` bir ease (ör. `easeInQuad` → başta sık, sonda seyrek; dalga gibi hızlanan bir yayılım için `easeOutQuad`).
- **2D ızgara, bir noktadan dalga:** `gecikme = taban + mesafe(öğe, kaynak) / hız` (hız px/sn).

Python ile spec üretimi (kalabalık başlarının sırayla dönmesi):
```python
import json
n, taban, toplam = 9, 1.0, 0.6
ease_in = lambda u: u*u
tracks = {f"seyirci-{i}-bas": [
    {"t": round(taban + toplam*ease_in(i/(n-1)), 3), "rotate": 0},
    {"t": round(taban + toplam*ease_in(i/(n-1)) + 0.35, 3), "rotate": -18, "ease": "easeOutBack"}]
  for i in range(n)}
print(json.dumps(tracks, ensure_ascii=False, indent=1))
```

### 18.4 Tempo kalıbı: başla → doruk → tut

Tek bir aksiyonun iç zamanlaması (24 fps):
| Evre | Süre | Eğri |
|---|---|---|
| Hazırlık (anticipation) | 0.15–0.3 sn (4–7 kare) | `easeOutQuad` (geri çekilme) |
| Ana hareket | 0.2–0.5 sn (5–12 kare) | `easeInCubic` → sert / `easeInOutCubic` → yumuşak |
| Aşma ve yerleşme | 0.15–0.35 sn | `easeOutBack` ya da küçük ikinci key |
| Tutma (hold) | 0.3–0.8 sn | sabit + nefes döngüsü |

Kural: hazırlık ≤ ana hareket ≤ yerleşme + hold. Hızlı aksiyon ancak etrafında yavaş an varsa hızlı görünür.

---

## 19. Sinematografiden koda: atmosfer, ışık vektörü, blend

### 19.1 Atmosferik perspektif sayıları

Uzaklık arttıkça renk göğe yaklaşır, doygunluk ve kontrast düşer, kenar yumuşar. cizim-turleri A3'teki `at_depth` fonksiyonu (`mix(renk, GOK, 0.15 + 0.7·derinlik)`) bu tabloyla uyumludur. Başlangıç değerleri (deneyle ayarla):

| Plan | Derinlik | Göğe karışım | Doygunluk | Değer kontrastı (iç) | Blur (1920) |
|---|---|---|---|---|---|
| Ön plan | 0–0.1 | %0–15 | %100 (ya da biraz düşük, siluet ise) | %100 | 0 (çerçeve ise 2–6) |
| Orta (özne) | 0.2–0.35 | %15–30 | %80–90 | %75–90 | 0 |
| Uzak | 0.5–0.65 | %40–60 | %50–65 | %45–60 | 0.5–1.5 |
| Çok uzak / ufuk | 0.8–1 | %65–85 | %25–40 | %20–35 | 1.5–3 |

```python
import colorsys
def hx(c): return tuple(int(c[i:i+2], 16)/255 for i in (1, 3, 5))
def to_hex(r, g, b): return '#%02x%02x%02x' % tuple(round(max(0, min(1, v))*255) for v in (r, g, b))
def mix(a, b, k): A, B = hx(a), hx(b); return to_hex(*[x + (y - x)*k for x, y in zip(A, B)])
def desat(c, s):  # s: kalan doygunluk oranı 0..1
    h, l, sat = colorsys.rgb_to_hls(*hx(c)); return to_hex(*colorsys.hls_to_rgb(h, l, sat*s))
def plane(c, depth, sky="#c9d8e6"):
    return mix(desat(c, 1 - 0.7*depth), sky, 0.15 + 0.7*depth)
```
Kontrastı düşürmek: aynı plandaki en açık ve en koyu renge aynı karışımı uygulamak kontrastı da kendiliğinden daraltır. Gece sahnesinde "gök rengi" koyu laciverttir (uzak planlar **koyulaşmaz**, laciverte karışır); sisli sabahta açık gridir; şehir pusunda soluk okr.

### 19.2 Tek ışık vektörü

Bütün gradyanlar, gölgeler, huzmeler ve rim ışığı **tek bir vektörden** türetilir. `L = (lx, ly)`: ışığın **ilerlediği** yön (SVG'de y aşağı). Sol-üstten gelen ışık: `L = normalize(0.6, 0.8)`.

```python
import math
def norm(x, y): n = math.hypot(x, y); return x/n, y/n
LX, LY = norm(0.6, 0.8)                 # ışık sol-üstten sağ-alta ilerliyor

def lit_gradient(gid, light="#ffe2b0", dark="#7a4b2a"):
    """objectBoundingBox: aydınlık taraf ışığa bakan kenar."""
    x1, y1 = 0.5 - 0.5*LX, 0.5 - 0.5*LY
    x2, y2 = 0.5 + 0.5*LX, 0.5 + 0.5*LY
    return (f'<linearGradient id="{gid}" x1="{x1:.3f}" y1="{y1:.3f}" x2="{x2:.3f}" y2="{y2:.3f}">'
            f'<stop offset="0" stop-color="{light}"/><stop offset="1" stop-color="{dark}"/></linearGradient>')

def cast_shadow(h, k=0.6):
    """Nesne yüksekliği h için düşen gölge ofseti (zeminde, ışık yönünde)."""
    return LX*h*k, abs(LY)*h*k*0.35       # zemin perspektifi: dikey bileşen basık

def rim_offset(px=5):
    """Rim maskesindeki kaydırma: ışığın geldiği yönün tersine (bkz. §20.3)."""
    return LX*px, LY*px
```
- `objectBoundingBox` gradyanında açı kutunun en-boy oranıyla çarpılır; çok uzun/dar nesnelerde (direk, kılıç) `gradientUnits="userSpaceOnUse"` ile tuval koordinatında ver: `x1 = cx − LX·r`, `x2 = cx + LX·r`.
- Düşen gölge elipsi: `rx = nesne genişliği × 0.6`, `ry = rx × sin(kamera yükseklik açısı)` (göz hizası 0.1–0.15, 45° yukarıdan 0.7).
- God rays (§15.3) dönme açısı `atan2(LY, LX)`'ten gelir; huzmeler ışık yönüne paraleldir.
- Plandaki `isik.yon` (§2) bu vektörün **tersidir** (ışığın geldiği yön); karıştırma.

### 19.3 Radial gradyan + blend ile ışık

- **Sıcak ışık havuzu:** lamba altına `radialGradient` (merkez `#ffd27a` %60 → şeffaf), `screen`. Etrafını `multiply` ile `#1b2a4a` %30 kararan bir katman sar: kontrast ışığı büyütür.
- **Rim/kenar ışığı:** §20.3 maske tarifi + `screen`.
- **Light leak:** kenardan giren `#ff8a3d` → şeffaf radyal, `screen`, 0.15–0.35.
- **Renk derecelendirme (grade):** üst katman `<rect>` + `multiply` (gece/soğuk) ya da `soft-light` (sıcak akşam); `opacity` track'iyle sahne içinde değişir (yonetmenlik §7).

---

## 20. Sinema ve animasyon teknikleri — SVG karşılıkları

`docs/yonetmenlik.md` plan ölçeklerini, kamera hareketlerinin anlamını, 180°/30° kurallarını, tempo/plan süresini, J/L-cut sesini, renk senaryosunu ve ilkeleri genel düzeyde anlatır. Bu bölüm yalnızca orada olmayan **somut SVG/spec tariflerini** verir.

### 20.1 Alçak açı ve yüksek açı (2D'de)

2D'de kamera fiziksel olarak yükselemez; açıyı dört ayarla taklit edersin:

| Ayar | Göz hizası | Alçak açı (güç, tehdit) | Yüksek açı (savunmasızlık) |
|---|---|---|---|
| Ufuk çizgisi | figürün göz hizasından geçer (`≈ H/3–H/2`) | figürün diz/ayak hizasında ya da altında: `y ≥ 0.8H` | figürün başının çok üstünde ya da kadraj dışında: `y ≤ 0.2H` |
| Figürün kadrajdaki boyu | %50–70 H | %75–95 H, baş üst üçte birde, ayaklar kadraj altına yakın | %20–40 H, kadrajın alt yarısında |
| Zemin düzleminin dikey ölçeği | normal | zemin çok basık: zemin şekillerine `scaleY 0.3–0.5`, gölge elipsi `ry/rx ≈ 0.1` | zemin geniş: `scaleY 1.2–1.6`, gölge elipsi `ry/rx 0.5–0.8` |
| Dikey çizgiler | paralel | yukarı doğru birleşir: bina/sütun üst genişliği alt genişliğin %80–90'ı | aşağı doğru birleşir: üst geniş, alt dar |
| Figür kısalması | yok | bacaklar uzun, baş küçük (bacak +%10, baş −%10) | baş/omuz büyük, bacak kısa (baş +%10, bacak −%15) |
| viewBox | figür merkezli | kamera **aşağıda**: `view` y'si büyük, figürün üst kısmı kadraj tepesine yakın | kamera **yukarıda**, figürün etrafında bol zemin |

SVG'de perspektif dönüşümü yoktur; yakınsayan dikeyleri yamuk olarak çiz (Python ile köşe noktaları) ya da binayı iki yarıya bölüp sola `skewX(+a)`, sağa `skewX(−a)` uygula (a = 2–5°).

**Açıyı zamanla değiştirmek:** aynı SVG'de "tilt-up reveal": kamera aşağıdan başlar (`center` figürün ayaklarında, `zoom 1.6`), 3 sn'de yukarı ve geriye çekilir (`center` göğsüne, `zoom 1.1`). İzleyici figürü aşağıdan "keşfeder"; güç hissi verir. Gerçek açı değişimi (yüksekten alçağa) için yonetmenlik §3.2'ye göre **ayrı çizim** gerekir.

### 20.2 Yönlendirici çizgiler, negatif alan, çerçeve içinde çerçeve

- **Yönlendirici çizgiler:** yol, çit, nehir, gölge, kol, ışık huzmesi. En az ikisi odağa yönelsin. SVG'de bunları odaktan geriye doğru çiz: `M odakX,odakY L kenarX,kenarY`; çizgilerin uzantısı odağın ±%3'ü içinden geçmeli. Animasyonda: bu çizgilere `draw` ile odaktan **dışarı değil, dışarıdan odağa** doğru çizilme ver (göz çizgiyi takip eder).
- **Negatif alan:** yalnızlık, kayıp, sessizlik için kadrajın **≥ %60**'ı boş/sakin (tek renk gök, sis, düz zemin); özne alanın %5–15'i, bir üçler kesişiminde. Özne boşluğa bakıyorsa özlem, boşluğa sırtını dönmüşse kapana kısılmışlık. Kamerayla yalnızlığı büyütmek: pull-out (zoom 1.4 → 1.0, 6–8 sn, `easeInOutSine`) ve özne sabit.
- **Çerçeve içinde çerçeve:** ön plan siluet çerçevesi (kapı pervazı, kemer, dallar, pencere) kadraj kenarlarının **%15–25**'ini kaplar, sahnenin **en koyu değeri**dir (`#0a1016` gibi, özne değerinin 3–4 basamak altı), hafif bulanıktır ve paralaksı 1.2–1.4'tür:
```json
"tracks":   {"on-kemer": [{"t": 0, "blur": 3}]},
"parallax": {"on-kemer": 1.3}
```
  Kemerin iç kenarına ince bir sıcak rim (§20.3) koymak çerçeveyi sahneden ayırır.

### 20.3 Üç nokta ışık (vektörde) ve kontrast rejimleri

| Işık | Vektördeki karşılığı | Değer |
|---|---|---|
| **Key** | ana gradyan + düşen gölge; yönü §19.2 vektörü | ışık tarafı taban rengin %20–35 açığı |
| **Fill** | gölge tarafının "siyah" yerine soğuk ve açık tutulması | gölge = taban renk `mix(golge_rengi, %30–50)`; key:fill ≈ 2:1 (yumuşak) … 4:1 (dramatik) |
| **Rim (kontra)** | silüetin ışığın arkadan geldiği kenarında ince parlak hilal | 2–6 px (1920), açık ve hafif renkli (`#bfe6ff` soğuk / `#ffd59a` sıcak), `screen` |

**Rim ışığı tarifi 1 — kaydırılmış maske (en temiz):** şekli `<defs>` içinde **fill'siz** tanımla; maskede beyaz kopyadan, ışık kaynağının **tersine** kaydırılmış siyah kopyayı çıkar. Geriye ışık tarafında ince bir hilal kalır.
```xml
<defs>
  <path id="sil" d="M-40,-170 C-45,-60 -35,0 0,0 C35,0 45,-60 40,-170 C30,-200 -30,-200 -40,-170 Z"/>
  <mask id="rim-m" maskUnits="userSpaceOnUse" x="-200" y="-300" width="400" height="400">
    <use href="#sil" fill="#fff"/>
    <use href="#sil" fill="#000" transform="translate(-6,5)"/>  <!-- ışık sağ-üst arkadan → kopya sol-alta -->
  </mask>
</defs>
<g transform="translate(960,700)">
  <use href="#sil" fill="#2b3a4a"/>                                       <!-- gövde -->
  <use id="ali-rim" href="#sil" fill="#bfe6ff" mask="url(#rim-m)" style="mix-blend-mode:screen"/>
</g>
```
Kaydırma miktarı = rim kalınlığı (`rim_offset` §19.2). Rim yoğunluğunu `opacity` track'iyle sahne içinde değiştirebilirsin (ör. arkadan şimşek: 0 → 1 → 0, 0.15 sn).

**Rim tarifi 2 — içe kırpılmış kontur:** silüeti `stroke-width = 2 × rim` ve açık renkle çiz, kendisiyle `clipPath` kırp (konturun yalnızca iç yarısı görünür), sonra ışık tarafında beyaz, gölge tarafında siyah olan yönlü bir `linearGradient` maskesiyle sadece ışık tarafını bırak. Karmaşık siluetlerde (saç, kumaş) tarif 1'den daha düzgün kenar verir.

**Chiaroscuro (sıcak, Barok):** kadrajın %60–70'i değer 0–20 aralığında; ışık tek kaynaktan, sert geçişli; orta tonlar dar. Palet: `#120c08`, `#3b2416`, `#8a5a2b`, `#e0b070`, `#fbe6b8`. Key:fill ≥ 8:1; gölge tarafı neredeyse zeminle birleşir (kayıp kenar).

**Noir (yüksek kontrast, soğuk/nötr):** `#0b0b0d`, `#1c1c21`, `#3a3a40`, `#d9d4c7`, `#f5f1e6`; isteğe bağlı tek vurgu `#b3122e`. Jaluzi gölgesi: ışık yönünde eğik, eşit aralıklı koyu şeritler (`<pattern>` ya da Python döngüsü, `multiply`, opaklık 0.6–0.8). Yüzün yarısı gölgede.

**Teal–turuncu (tamamlayıcı):** gölgeler ve ortam `#0f3b4c`, `#1f6f78`, `#5fa8a8`; ten ve ışık `#f2a65a`, `#e0632b`, `#ffe0b5`. Ten turuncuyu, ortam camgöbeğini alır; özne kendiliğinden ayrışır.

**Monokrom + vurgu:** tek ton ailesi (ör. mavi `#0b1a2e`, `#1d3a5f`, `#3f6e9a`, `#8fb4d6`, `#e3eef8`) + tek anlamlı vurgu (kırmızı `#d7263d`). Yonetmenlik §7.1 "tek vurgu = tek anlam" kuralıyla birlikte kullan.

### 20.4 Eşleşme kesmesi (match cut)

Yonetmenlik §4.2 kuralı verir; SVG tarifi:
1. **Konum ve boyut eşleşmesi:** A planı bir şekille biter (dolunay), B planı benzer şekille başlar (kalkan). İkisinin **ekran konumu** `ekran_x = (x − view.x) / view.w` ve **ekran boyu** `r / view.w` aynı olacak şekilde iki planın son/ilk `camera` key'ini hesapla. Geçiş `crossfade` 0.2–0.4 sn ya da düz kesme.
```json
{"name": "ay",     "duration": 4, "camera": [{"t": 0, "center": [1300, 300], "zoom": 1.2}, {"t": 4, "center": [1300, 300], "zoom": 2.4}]},
{"name": "kalkan", "duration": 4, "svg": "kalkan.svg",
 "transition": {"type": "crossfade", "duration": 0.3},
 "camera": [{"t": 0, "center": [700, 520], "zoom": 2.4}, {"t": 4, "center": [960, 540], "zoom": 1}]}
```
   (Ay'ın merkezi A'da `(1300,300)`, kalkanınki B'de `(700,520)`; ikisi de kendi kamerasının merkezinde ve aynı zoom'da olduğundan ekranda aynı yere ve boya düşer. Bunun için iki SVG'nin viewBox genişliği aynı, iki şeklin yarıçapı da eşit çizilmelidir.)
2. **Kesme üzerinden morph:** A planının son 0.4–0.6 sn'sinde ay yolunu `morph` ile kalkan siluetine dönüştür (§6), B planı tam o siluetle açılır. Şekil dönüşümü kesmeyi "görünmez" yapar.
3. **Hareket eşleşmesi:** A'da düşen yaprağın son `y` hızı ile B'de düşen kâğıdın ilk hızı aynı olsun (aynı ease ailesi, aynı px/sn).

Kontrol: `--still` ile A'nın son ve B'nin ilk karesini al, yan yana koy; şekiller üst üste binmeli.

### 20.5 Whip pan (savrulma geçişi)

Yeni geçiş türü: eski plan yatay blur ile kadrajdan fırlar, yenisi aynı yönden girer.
```json
{"name": "pazar", "duration": 5, "transition": {"type": "whip-left", "duration": 0.35}}
```
- `whip-left`: görüntü **sola** kayar (kamera sağa savrulur); `whip-right` tersi. Yön, ekran yönü sürekliliğine uymalı (yonetmenlik §3.6): karakter sağa koşuyorsa kamera da sağa savrulur → `whip-left`.
- Blur, geçişin ortasında tepe yapar (film.py: tepe ≈ genişliğin %6'sı).
- Süre **0.25–0.45 sn**; 0.25 vurucu, 0.45 rahat. Daha uzunu kaydırma (slide) gibi okunur.
- Daha inandırıcı yapmak için A planının son 0.15 sn'sine aynı yönde hızlanan bir kamera key'i (`center` +150–300 px, `easeInExpo`), B planının ilk 0.2 sn'sine yavaşlayan bir key (`easeOutExpo`) ekle; geçiş hareketin ortasında olur.
- Sesle: geçiş anına "whoosh" efekti (`audio` klibi, `t` = geçiş başlangıcı − 0.05).

### 20.6 Görsel L-cut / J-cut

Ses J/L-cut'ı yonetmenlik §4'te; görsel karşılığı: **bir sonraki sahnenin atmosferik öğesi kesmeden önce girer** (ya da öncekinin öğesi kesmeden sonra bir süre kalır).
- Işık değişimi: B sahnesi gece ise A'nın son 1–1.5 sn'sinde üstteki `grade-soguk` katmanının `opacity`'si 0 → 0.3.
- Gölge: B'deki ağacın gölgesi A'nın son saniyesinde zemine düşmeye başlar (A SVG'sine B'nin gölge katmanını ekle, `opacity` 0 → 0.5).
- Parçacık: B karlıysa A'nın son 2 sn'sinde ön plana seyrek kar (`particles`, `count` 15–25, `t0` = A'nın süresi − 2).
- Ters yön (görsel L-cut): A'nın yağmuru B'nin ilk 1–2 sn'sinde sürer, sonra `t1` ile söner.

### 20.7 Ağırlık

| | Ağır nesne (kaya, örs, dev) | Hafif nesne (yaprak, tüy, kâğıt, çocuk) |
|---|---|---|
| Kalkış | yavaş hızlanır: `cubic-bezier(.7,0,.84,0)` ya da `(.65,0,.35,1)`, 0.6–1.5 sn; hazırlık uzun ve derin | anında tepki: `cubic-bezier(.16,1,.3,1)`, 0.15–0.4 sn; hazırlık kısa |
| Varış | **sert durur**: tam hızda gelir `cubic-bezier(.55,0,1,.45)`, aşma yok | süzülür ve aşar: `cubic-bezier(.34,1.56,.64,1)` |
| Darbe | 1–2 kare squash `[1.1, 0.91]` + `@camera` `shake` amp 8–14, **0.2–0.4 sn**, `decay` + toz parçacığı | ezilme yok ya da çok az; geri sekme 1–2 kez |
| Sonrası | uzun hold (0.5–0.8 sn), çevredeki hafif nesneler sallanır (follow-through) | uzun süzülme: `oscillate` ile `rotate`/`x` sallanması |

```json
"tracks": {
  "kaya": {"pivot": "bottom", "keys": [
    {"t": 2.0, "y": -500, "scale": [1, 1]},
    {"t": 2.55, "y": 0, "ease": "cubic-bezier(.55,0,1,.45)"},
    {"t": 2.6,  "y": 0, "scale": [1.1, 0.91], "ease": "linear"},
    {"t": 2.7,  "y": 0, "scale": [1, 1], "ease": "easeOutQuad", "hold": 0.6}]}
},
"loops": [{"type": "shake", "layer": "@camera", "amp": 12, "freq": 10, "t0": 2.55, "t1": 2.9, "decay": true}]
```

### 20.8 Önemli aksiyondan sonra tut (hold)

Önemli bir aksiyondan (karar, darbe, ifşa, jest) sonra poz **0.3–0.8 sn** tutulur ki izleyici okusun: küçük jest 0.3, duygusal an 0.6–0.8, komedi "take" 0.5 + göz kırpma. Hold'u key'e `"hold": 0.5` ile ver; donmuş görünmesin diye nefes döngüsü (`scaleY amp 0.012`) sürsün. Hold sırasında kamera da durur ya da çok yavaş itme yapar (zoom +%3).

### 20.9 Smear karesi ve hareket bulanıklığı

Çok hızlı harekette (24 fps'te kare başına 40 px'ten fazla) göz kopuk kareler görür ("strobing"). İki çözüm:

**a) `motionBlur` (otomatik):** track düzeyinde katsayı; blur = kare başına x/y yer değiştirmesi × katsayı, eksen yönlü (yatay hareket yatay blur), en fazla 60 px.
```json
"tracks": {"top": {"motionBlur": 0.6, "keys": [{"t": 1.0, "x": 0}, {"t": 1.25, "x": 900, "ease": "easeInOutCubic"}]}}
```
Katsayı 0.3–0.8. Yalnızca `x`/`y` key'lerinden gelen hızı ölçer; `rotate` ve `progress` (yol) hareketine uygulanmaz; eğik harekette x ve y bileşenleri ayrı bulanıklaşır.

**b) El yapımı smear (çizgi film tarzı):** hareketin en hızlı 1–2 karesinde nesneyi hareket yönünde uzat, sonra normale dön (24 fps'te 1 kare = 0.042 sn):
```json
"kedi": {"pivot": "center", "keys": [
  {"t": 3.000, "x": 0,   "scale": [1, 1]},
  {"t": 3.042, "x": 180, "scale": [2.2, 0.6], "ease": "linear"},
  {"t": 3.083, "x": 420, "scale": [1.6, 0.75], "ease": "linear"},
  {"t": 3.125, "x": 520, "scale": [1, 1], "ease": "easeOutBack"}]}
```
Daha dramatik smear için `switches` ile o 1–2 kareye özel çizilmiş "uzamış" bir poz (çoklu görüntü ya da hız çizgileri) göster.

### 20.10 Kesintisiz döngüler ve asenkron periyotlar

- **Kusursuz döngü** (GIF, arka plan, sosyal medya loop'u): döngü uzunluğu `T` ise her `oscillate` periyodu `T`'yi tam bölmeli (`period = T / k`, k tam sayı) ve faz sürekliliği için başlangıç ve bitiş değerleri aynı olmalı. Track key'leri `t=0` ve `t=T`'de aynı değeri almalı. Kamera hareketi varsa döngü yoktur (kamera da başa dönmeli).
- `particles` ve `boil` kesin periyodik değildir: kusursuz döngüde ya kullanma ya da döngü noktasını kısa bir `crossfade` (ilk ve son 0.3 sn) ile gizle.
- **Tekrarı gizleme (asenkron):** sürekli çalışan arka plan döngülerinde (bulut, yaprak, hale, el kamerası, kalabalık nefesi) periyotları **asal sayıya yakın ve birbirine oransız** seç: 3.7, 5.3, 7.1, 11.3 sn. "Ağustos böceği ilkesi": birkaç basit desen asal aralıklarla tekrar ederse, birleşik desen ancak periyotların çarpımı kadar sürede tekrar eder; göz düzeni yakalayamaz. Aynı türden öğelere (10 ağaç) aynı periyodu verme; `period` ±%15 ve `phase` rastgele (Python'da seed'li).

```python
import random; random.seed(4)
loops = [{"type": "oscillate", "layer": f"agac-{i}", "prop": "rotate",
          "amp": round(random.uniform(1.5, 3), 2), "period": round(random.choice([3.7, 4.3, 5.3]) * random.uniform(0.9, 1.1), 2),
          "phase": round(random.random(), 2)} for i in range(10)]
```

### 20.11 Sınırlı animasyon: 12 fps ("on twos")

Geleneksel animasyonda çizimler çoğunlukla **ikişerli** çekilir: 24 fps filmde saniyede 12 çizim, her biri 2 kare ekranda. Bu, el yapımı ve "nefes alan" bir ritim verir; anime ve stop-motion hissinin temelidir.
```json
{"fps": 24, "stepFps": 12, "scenes": [
  {"name": "s1", "duration": 6, "stepFps": 8, "tracks": {...}}]}
```
- `stepFps` spec, plan ya da track düzeyinde verilir (track > plan > spec). Katman zamanı `floor(t · stepFps) / stepFps` olarak kuantalanır; **kamera, parçacıklar ve kinetik tipografi akıcı kalır**, altyazı ve başlıklar etkilenmez.
- **Uyar:** el çizimi üsluplar (çocuk kitabı, karakalem, mum boya, sumi-e), anime/cel, kesik kâğıt/stop-motion hissi, Karagöz. `boil` ile birlikte kullan (boil `fps` = `stepFps`).
- **Uymaz:** kamera pan/zoom'u (zaten kuantalanmaz; kuantalansaydı titrerdi), altyazılar, UI/infografik/kurumsal flat, çok yavaş hareketler (yavaş harekette 12 fps adımları "takılma" gibi görünür — hız kare başına 2 px'in altındaysa ya `stepFps` verme ya da hareketi hızlandır).
- Karışık kullanım: hızlı aksiyonda 24 ("on ones"), sakin sahnede 12, stop-motion hissi için 8 (`"on threes"`).
- `motionBlur` ile `stepFps` birlikte çalışır: hız, kuantalanmış adım aralığına göre hesaplanır.

---

## 21. Performans ve tarayıcı sınırları

### 21.1 Ne ucuz, ne pahalı?

- **Ucuz: `transform` ve `opacity`.** Tarayıcı bunları çoğu zaman yeniden boyamadan, katman birleştirme (compositing) aşamasında uygular. film.py track'lerinin büyük kısmı (x, y, rotate, scale, opacity) bu sınıftadır.
- **Orta: geometri değişimi** (`d` morph, `r`, `width`, `startOffset`, gradyan `x1`): ilgili öğe yeniden rasterleştirilir; küçük öğelerde sorun değil.
- **Pahalı: animasyonlu filtreler.** Gaussian blur bir evrişimdir; maliyeti alan × yarıçapla büyür. `feTurbulence` her piksel için gürültü hesaplar ve GPU'ya aktarılması zor olduğu için motorlarda genellikle CPU'da kalır. `feDisplacementMap` her pikseli örnekler. Bu üçü tam ekran katmanda her kare değişirse render süresi katlanır.

### 21.2 Önlemler

- **Filtre bölgesini küçült:** `x/y/width/height`'i ihtiyaca göre ver; tam ekran yerine yalnızca etkilenen grubun kutusu. (film.py'nin otomatik filtresi katman kutusunun %150'sidir.)
- **Filtreyi küçük gruba uygula:** bütün sahneye değil, sadece kaynayan çizgilere, sadece parlayan feneri.
- **Düşük `stdDeviation`:** 1920 tuvalde 8 px'i aşan blur nadiren gerekir; uzak plan bulanıklığı 1–3 px.
- **`numOctaves` 1–2:** üstü gözle ayırt edilmez, maliyeti doğrusal artar.
- **Statik blur'ı önbelleğe al:** hiç değişmeyen bulanık uzak planı filtresiz, önceden yumuşatılmış çiz (radyal gradyan, yumuşak kenarlı şekil) ya da `render.py` ile PNG'ye çevirip `<image>` olarak göm (film.py yerel `<image>`'ı data URI'ye çevirir).
- **Animasyonlu blur yerine çapraz geçiş:** keskin ve bulanık iki kopya arasında `opacity` geçişi çoğu zaman yeterli ve çok daha ucuzdur.
- **Taslakta küçük çözünürlük:** `--scale 0.5` ile önizle, `--workers 2–4` ile böl; son render tam boyutta.
- **Glow için önce filtresiz hale** (§15.2) dene.

**paint-ai bağlamı:** MP4 çıktısı **çevrimdışı, kare kare** render edilir; gerçek zamanlı FPS önemsizdir, yalnızca **toplam render süresi** önemlidir. Pahalı bir filtre filmi bozmaz, sadece yavaşlatır. Ama `--html` dışa aktarımı tarayıcıda gerçek zamanlı oynar: orada animasyonlu tam ekran blur/turbulence takılmaya yol açar. HTML çıktısı hedefleniyorsa filtre bütçesi: aynı anda en fazla 1–2 animasyonlu filtre, küçük bölgede.

### 21.3 Motor uyumluluğu

| Konu | Durum |
|---|---|
| SMIL (`animate`, `animateTransform`, `animateMotion`, `set`) | Chrome, Firefox, Safari ve Chromium tabanlı Edge'de çalışır. Chrome 2015'te kullanımdan kaldırma niyetini açıkladı, 2016'da askıya aldı; bugün destekleniyor. SVG `<img>` ile gösterildiğinde de SMIL çalışır, JS çalışmaz. |
| CSS `@keyframes` (SVG içinde) | Modern motorlarda çalışır; `transform-origin` farkına dikkat (`transform-box: fill-box`). SVG-as-image (`<img>`) içinde CSS animasyonunun davranışı eski motorlarda tutarsızdı (doğrulanamadı: bugünkü tüm sürümler). |
| WAAPI (`element.animate`) | Modern motorlarda çalışır; JS gerektirir, `<img>` içinde çalışmaz. viewBox'ı doğrudan canlandıramaz. |
| CSS `offset-path` | Geniş destekli (Safari 16+); `offset-path: url(#yol)` ile SVG yoluna başvuru daha yeni ve motorlar arası farklı. |
| SVG filtreleri | Üç motorda da var; Safari'de çok büyük filtre bölgeleri ve hatalı filtre zincirleri (eksik `in2`) sorun çıkarabiliyor; `foreignObject` içindeki HTML'e filtre Safari'de uygulanmayabiliyor. paint-ai PNG ve MP4'ü **Chromium** ile render ettiği için çıktı tutarlıdır; tarayıcı farkları yalnızca bağımsız `.svg` ve `--html` teslimlerinde önem taşır. |
| `mix-blend-mode` SVG öğelerinde | Chromium'da güvenilir; izolasyon için `isolation: isolate`. |

---

## 22. Motor seçimi: film.py, SMIL, CSS, HTML, GSAP

**Kısa cevap:** paint-ai'nin ana çıktısı **MP4**'tür ve onu film.py'nin deterministik JS zaman çizelgesi üretir: her kare `applyFrame(t)` ile sıfırdan hesaplanır, ses kare-kesin hizalanır, süre sınırsızdır, her kare tek başına yeniden render edilebilir. Hareketin varsayılan yeri **spec**'tir. SMIL ve CSS yalnızca özel durumlarda, GSAP hiçbir zaman.

### 22.1 Karar tablosu

| İhtiyaç | Seçim | Neden |
|---|---|---|
| Sesli film, anlatım, lip-sync, altyazı, müzik | **film.py spec → MP4** | Ses ve görüntü aynı saatte; kare-kesin; her oynatıcıda açılır. |
| Sosyal medya, mesajlaşma, sunum | **film.py → MP4** (gerekirse ffmpeg ile GIF) | Platformlar SVG kabul etmez ya da rasterleştirir. |
| Kendi içinde küçük döngü (çark dönmesi, alev titremesi, yıldız parıltısı) **filmin içinde** | Spec `loops` (oscillate) ya da SVG'ye gömülü SMIL | Gömülü SMIL de film saatine bağlanır; tekrar eden küçük mekanizmalar için kısa ve okunur. Aynı niteliği spec ile de sürme. |
| Bağımsız animasyonlu `.svg` teslimi (web sitesine logo, ikon, banner) | **SMIL** (gerekirse CSS `@keyframes`) | JS'siz, `<img>` içinde bile çalışır, dosya küçük. film.py'ye bağımlı değildir. |
| Web sayfasına gömülecek, CSS ile temaya uyması gereken animasyon | **CSS `@keyframes`** | Sayfa stilleriyle aynı dil; `prefers-reduced-motion` ile kapatılabilir. `transform-box: fill-box` unutma. |
| Etkileşimli izleme (oynat/durdur, ileri sarma, tarayıcıda paylaşım) | **`film.py spec.json out.html --html`** | Aynı motor, aynı spec; MP4 ile birebir aynı hareket. Filtre bütçesine dikkat (§21). |
| Kullanıcı girdisine tepki veren uygulama/oyun | paint-ai kapsamı dışında | Spec bir zaman çizelgesidir, olay sistemi değildir. |
| GSAP | **Kullanılmaz** | Aşağıda. |

### 22.2 Neden GSAP yok?

- **Gereksiz:** film.py zaten bir zaman çizelgesi motorudur: key'ler, ease'ler (cubic-bezier dahil), hold, kademeli döngüler, kamera, morph, yol hareketi, harf animasyonu. GSAP'in çözdüğü sorunu ikinci kez çözmek olur.
- **Determinizm:** GSAP gerçek zamanlı `requestAnimationFrame` saatine göre çalışır; ekran görüntüsü alınan anla animasyon zamanı kayabilir. film.py'de saat bizdedir.
- **Çalışma zamanı bağımlılığı:** her filme bir JS kütüphanesi gömmek, sürüm takibi ve ağ/dosya bağımlılığı demektir; paint-ai'nin "tek SVG + tek JSON" yaklaşımını bozar.
- **Lisans:** GSAP 2025'te tamamen ücretsiz hale geldi, ama kendi "Standard No Charge" lisansıyla; bu lisans açık kaynak değildir ve görsel/kodsuz animasyon araçlarında kullanımına kısıtlar getirir. paint-ai gibi animasyon üreten bir araçta bu belirsizliğe girmeye gerek yok.

### 22.3 SMIL'i SVG'ye gömerken kurallar

- film.py gömülü SMIL'i durdurur ve `setCurrentTime(t)` ile film saatine bağlar; `begin` zamanları **plan başına göre** okunur.
- Aynı öğenin aynı niteliğini hem SMIL hem track ile sürme (ör. `<animateTransform>` + `rotate` track'i): sonuç tanımsızdır. SMIL'i iç gruba, track'i dış gruba koy.
- `repeatCount="indefinite"` güvenlidir (deterministik saat). Etkileşim tabanlı `begin="click"` filmde hiç tetiklenmez.
- Bağımsız `.svg` teslimi için `calcMode="spline"` + `keySplines` ile ease ver; `keyTimes` sayısı `values` sayısıyla aynı, `keySplines` bir eksik olmalı.

---

## Kaynaklar

**Spesifikasyon ve referans (MDN, W3C)**
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/pathLength
- https://developer.mozilla.org/en-US/docs/Web/CSS/Reference/Properties/path-length
- https://developer.mozilla.org/docs/Web/CSS/transform-box
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/transform-origin
- https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/Filters
- https://developer.mozilla.org/en-US/docs/Web/SVG/Element/filter
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/feTurbulence
- https://developer.mozilla.org/en-US/web/svg/element/fedropshadow
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/textPath
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/startOffset
- https://developer.mozilla.org/docs/Web/CSS/offset-path
- https://developer.mozilla.org/en-US/docs/Web/CSS/offset-rotation
- https://developer.mozilla.org/en-US/SVG/Tutorial/Gradients
- https://developer.mozilla.org/en-US/docs/Web/Performance/Guides/Animation_performance_and_frame_rate
- https://www.w3.org/TR/SVG2/coords.html
- https://www.w3.org/TR/SVG10/filters.html
- https://www.w3.org/tr/filter-effects/
- https://www.w3.org/TR/motion-1
- https://drafts.csswg.org/css-easing
- https://caniuse.com/svg-smil
- https://caniuse.com/css-motion-path
- https://caniuse.com/mdn-svg_elements_animatemotion_rotate

**Teknik makaleler (CSS-Tricks, Smashing, Codrops, Sara Soueidan ve diğerleri)**
- https://css-tricks.com/?p=301196 (pathLength ile çizgi çizme)
- https://jakearchibald.com/2013/animated-line-drawing-svg/
- https://stefanjudis.com/today-i-learned/pathlength-makes-makes-svg-path-animations-easier-to-manage
- https://css-tricks.com/?p=195076 (The Gooey Effect)
- https://tympanus.net/codrops/2015/03/10/creative-gooey-effects/
- https://visualcinnamon.com/2015/05/gooey-effect
- https://www.visualcinnamon.com/2016/06/glow-filter-d3-visualization/
- https://www.smashingmagazine.com/2021/09/deep-dive-wonderful-world-svg-displacement-filtering/
- https://tympanus.net/codrops/2019/02/19/svg-filter-effects-creating-texture-with-feturbulence/
- https://tympanus.net/codrops/2019/02/26/svg-filter-effects-moving-forward/
- https://frontendmasters.com/blog/grainy-gradients/
- https://frontendmasters.com/blog/?p=9094 (SVG Filters Guide)
- https://camillovisini.com/coding/simulating-hand-drawn-motion-with-svg-filters
- https://www.sarasoueidan.com/blog/svg-coordinate-systems
- https://www.sarasoueidan.com/blog/svg-transformations
- https://www.sarasoueidan.com/blog/nesting-svgs/
- https://smashingmagazine.com/2025/11/smashing-animations-part-6-svgs-css-custom-properties
- https://blog.adobe.com/en/publish/2015/02/24/extending-the-color-cascade-with-the-css-currentcolor-variable
- https://smashingmagazine.com/2026/08/timing-charts-blueprint-smil-animations/
- https://css-tricks.com/?p=242512 (viewBox animasyonu)
- https://thomaswilburn.github.io/viz-book/svg-viewbox.html
- https://github.com/veltman/flubber
- https://motion.dev/tutorials/js-svg-path-morphing
- https://jvinhit.github.io/blog/svg-23-character-rigging/
- https://docs.godotengine.org/en/3.5/tutorials/animation/cutout_animation.html
- https://docs.toonboom.com/help/harmony-24/premium/getting-started/character-building.html
- https://developer.chrome.com/blog/animated-blur/
- https://web.dev/articles/animations-overview
- https://developer.chrome.com/blog/hardware-accelerated-animations
- https://bugs.webkit.org/show_bug.cgi?id=200964
- https://bugs.webkit.org/show_bug.cgi?id=220893
- https://bugzilla.mozilla.org/show_bug.cgi?id=1209061
- https://lists.w3.org/Archives/Public/www-svg/2016Aug/0038.html (Chrome SMIL kaldırma niyetinin askıya alınması)
- https://www.sitepoint.com/the-cicada-principle-and-why-it-matters-to-web-designers
- https://lea.verou.me/2020/07/the-cicada-principle-revisited-with-css-variables/

**Animasyon ilkeleri ve hareket**
- https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation
- https://easings.net/
- https://smashingmagazine.com/2021/04/easing-functions-css-animations-transitions
- https://openclassrooms.com/en/courses/5625816-create-modern-css-animations/5794716-apply-the-12-principles-of-animation-to-the-web
- https://education.siggraph.org/static/HyperGraph/animation/character_animation/principles/squash_and_stretch.htm
- https://learn.toonboom.com/modules/animation-principles/topic/squash-and-stretch-principle
- https://en.wikipedia.org/wiki/Smear_frame
- https://www.bloopanimation.com/the-art-of-smear-frames/
- https://en.wikipedia.org/wiki/Tweening
- https://gsap.com/docs/v3/Staggers
- https://gsap.com/docs/v3/GSAP/UtilityMethods/distribute()

**Sinematografi**
- https://en.wikipedia.org/wiki/Three-point_lighting
- https://www.studiobinder.com/blog/three-point-lighting-setup/
- https://www.creativebloq.com/3d/how-to-use-key-fill-and-rim-lighting-in-3d-art
- https://en.wikipedia.org/wiki/Aerial_perspective

**Lisans**
- https://webflow.com/blog/gsap-becomes-free
- https://gsap.com/community/standard-license/
