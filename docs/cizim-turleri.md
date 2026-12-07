# Çizim Türleri ve Temelleri — paint-ai Başvuru Belgesi

Bu belge, SVG kodunu elle yazıp PNG'ye render ederek resim yapan bir yapay zekâ (Claude) için hazırlanmış ana başvuru kaynağıdır. Üç bölümden oluşur:

- **A. Temeller** — her resimde geçerli olan kompozisyon, değer, renk, perspektif, figür, ışık, kenar, doku ve hikâye kuralları. Hepsi "SVG'de bunu nasıl yaparım" sorusuna bağlanmıştır.
- **B. Üslup Kataloğu** — 35 üslubun kökeni, görsel imzası, paleti (hex), çizgi/gölge yaklaşımı, kompozisyon alışkanlıkları ve SVG'de yeniden üretim teknikleri.
- **C. SVG Zanaati** — katman düzeni, `<symbol>`/`<use>`, Python ile prosedürel üretim, Bézier yumuşatma, kontur hilesi, clip-path gölgeleme, kâğıt/grenli dokular ve render sonrası öz-eleştiri listesi.

Belgede verilen hex kodları, tarihî pigmentlerin ve tipik örneklerin **yaklaşık** dijital karşılıklarıdır; birebir müze ölçümü değildir. Oranlar ve "kurallar" ise başlangıç noktasıdır: önce kuralı uygula, sonra bilinçli olarak boz.

<!-- toc -->
## İçindekiler

  - [0. Önerilen çalışma akışı](#0-önerilen-çalışma-akışı)
- [BÖLÜM A — TEMELLER](#bölüm-a--temeller)
  - [A1. Kompozisyon](#a1-kompozisyon)
  - [A2. Değer yapısı (açık–koyu planı)](#a2-değer-yapısı-açıkkoyu-planı)
  - [A3. Renk teorisi](#a3-renk-teorisi)
  - [A4. Perspektif](#a4-perspektif)
  - [A5. Figür çizimi](#a5-figür-çizimi)
  - [A6. Işık ve gölge](#a6-işık-ve-gölge)
  - [A7. Kenarlar: sert, yumuşak, kayıp](#a7-kenarlar-sert-yumuşak-kayıp)
  - [A8. Doku ve desen](#a8-doku-ve-desen)
  - [A9. Tek karede hikâye anlatımı](#a9-tek-karede-hikâye-anlatımı)
- [BÖLÜM B — ÜSLUP KATALOĞU](#bölüm-b--üslup-kataloğu)
  - [B1. Osmanlı minyatürü (nakış)](#b1-osmanlı-minyatürü-nakış)
  - [B2. İran (Pers) minyatürü](#b2-iran-pers-minyatürü)
  - [B3. Osmanlı çinisi (İznik)](#b3-osmanlı-çinisi-iznik)
  - [B4. Ebru (Türk kâğıt marmorlaması)](#b4-ebru-türk-kâğıt-marmorlaması)
  - [B5. Japon ukiyo-e (ahşap baskı)](#b5-japon-ukiyo-e-ahşap-baskı)
  - [B6. Mürekkep yıkama (Çin shuimohua / Japon sumi-e)](#b6-mürekkep-yıkama-çin-shuimohua--japon-sumi-e)
  - [B7. Suluboya](#b7-suluboya)
  - [B8. Yağlıboya ve impasto](#b8-yağlıboya-ve-impasto)
  - [B9. Empresyonizm](#b9-empresyonizm)
  - [B10. Puantilizm (Neo-empresyonizm, divizyonizm)](#b10-puantilizm-neo-empresyonizm-divizyonizm)
  - [B11. Kübizm](#b11-kübizm)
  - [B12. Art Nouveau](#b12-art-nouveau)
  - [B13. Art Deco](#b13-art-deco)
  - [B14. Bauhaus / geometrik modernizm](#b14-bauhaus--geometrik-modernizm)
  - [B15. Pop art](#b15-pop-art)
  - [B16. Çizgi roman / bande dessinée (ligne claire)](#b16-çizgi-roman--bande-dessinée-ligne-claire)
  - [B17. Manga / anime cel shading](#b17-manga--anime-cel-shading)
  - [B18. Flat vector / kurumsal illüstrasyon (Corporate Memphis dahil)](#b18-flat-vector--kurumsal-illüstrasyon-corporate-memphis-dahil)
  - [B19. İzometrik illüstrasyon](#b19-izometrik-illüstrasyon)
  - [B20. Piksel art](#b20-piksel-art)
  - [B21. Low-poly](#b21-low-poly)
  - [B22. Gravür / çizgi işçiliği (hatching, engraving)](#b22-gravür--çizgi-işçiliği-hatching-engraving)
  - [B23. Karakalem / kömür eskiz](#b23-karakalem--kömür-eskiz)
  - [B24. Pastel / mum boya (crayon)](#b24-pastel--mum-boya-crayon)
  - [B25. Vitray (stained glass)](#b25-vitray-stained-glass)
  - [B26. Mozaik](#b26-mozaik)
  - [B27. Kâğıt kesme / kolaj](#b27-kâğıt-kesme--kolaj)
  - [B28. Çocuk kitabı illüstrasyonu](#b28-çocuk-kitabı-illüstrasyonu)
  - [B29. Sinematik konsept sanat / matte painting](#b29-sinematik-konsept-sanat--matte-painting)
  - [B30. Siluet ve gölge oyunu (Karagöz)](#b30-siluet-ve-gölge-oyunu-karagöz)
  - [B31. Retro afiş / propaganda afişi](#b31-retro-afiş--propaganda-afişi)
  - [B32. Vaporwave / synthwave](#b32-vaporwave--synthwave)
  - [B33. Katmanlı editoryal flat (gradyanlı açıklayıcı illüstrasyon)](#b33-katmanlı-editoryal-flat-gradyanlı-açıklayıcı-illüstrasyon)
  - [B34. Monoline çizgi sanatı ve blueprint](#b34-monoline-çizgi-sanatı-ve-blueprint)
  - [B35. Risograph / halftone grenli retro baskı](#b35-risograph--halftone-grenli-retro-baskı)
- [BÖLÜM C — SVG ZANAATİ](#bölüm-c--svg-zanaati)
  - [C1. Katman düzeni](#c1-katman-düzeni)
  - [C2. Yeniden kullanım: `<symbol>`, `<use>`, `<pattern>`](#c2-yeniden-kullanım-symbol-use-pattern)
  - [C3. Python ile prosedürel üretim](#c3-python-ile-prosedürel-üretim)
  - [C4. Bézier ile yol yumuşatma ve değişken kalınlıklı darbe](#c4-bézier-ile-yol-yumuşatma-ve-değişken-kalınlıklı-darbe)
  - [C5. "Koyu geniş + renkli dar" kontur hilesi](#c5-koyu-geniş--renkli-dar-kontur-hilesi)
  - [C6. clip-path ile gölgeleme](#c6-clip-path-ile-gölgeleme)
  - [C7. Kâğıt, gren ve doku filtreleri](#c7-kâğıt-gren-ve-doku-filtreleri)
  - [C8. Render sonrası öz-eleştiri listesi](#c8-render-sonrası-öz-eleştiri-listesi)
- [Kaynaklar](#kaynaklar)
<!-- /toc -->

## 0. Önerilen çalışma akışı

1. **Brief'i çöz:** Konu, duygu, hedef üslup, en-boy oranı. Tek cümlelik "bu resim neyi anlatıyor?" cevabı yaz.
2. **Üslup kartını seç (Bölüm B):** Paleti, kontur kalınlığını, gölge türünü ve perspektif sistemini o kart belirler. Kartın dışına çıkan her karar bilinçli olmalı.
3. **Küçük taslak (thumbnail):** 200×N piksellik, 2–3 değerli bir notan SVG'si yaz; sadece büyük kütleler. Render et, bak. Kompozisyon burada çözülür, detayda değil.
4. **Palet sabitle:** Python sabitleri olarak 5–9 renk tanımla (koyu kontur, kâğıt/zemin, 2–3 ana renk, 1 vurgu, her ana rengin gölge tonu).
5. **Katman katman üret:** arka plan → uzak plan → orta plan → figürler → ön plan → efektler → çerçeve/yazı (bkz. C1).
6. **Render et ve eleştir:** C8'deki listeyi uygula; en büyük 3 sorunu düzelt, tekrar render et. 2–4 tur normaldir.

---

# BÖLÜM A — TEMELLER

## A1. Kompozisyon

Kompozisyon, izleyicinin gözünü nereye, hangi sırayla ve ne kadar süre götüreceğinin planıdır. SVG'de her şeyin koordinatı açıkça yazıldığı için kompozisyon kılavuzlarını **sayı olarak** hesaplayıp kullanmak çok kolaydır.

### Üçler kuralı
Tuvali yatay ve dikey olarak üçe böl. Odak noktasını dört kesişimden birine, ufuk çizgisini 1/3 veya 2/3 yüksekliğe koy. Merkez simetrisi bilinçli bir tercih değilse (ikon, portre, minyatürde padişah) odak noktasını tam ortaya koyma.

```python
W, H = 1600, 1000
thirds_x = [W/3, 2*W/3]          # 533, 1067
thirds_y = [H/3, 2*H/3]          # 333, 667
focus = (thirds_x[1], thirds_y[0])  # sağ-üst kesişim
horizon_y = thirds_y[1]          # alçak ufuk: gökyüzü ağırlıklı, ferah
```

### Altın oran ve dinamik simetri
Altın oran (φ ≈ 1.618) bölmesi, üçler kuralının biraz daha merkeze yakın versiyonudur: çizgiler 0.382 ve 0.618 konumlarına düşer. Literatürde altın oranın "sihirli" estetik gücü tartışmalıdır; pratikte değeri, tuval geometrisine dayalı bir yapı (armatür) sunmasıdır. **Barok diyagonal** (sol-alttan sağ-üste) yükselen, dinamik bir his verir; tersi ("sinister" diyagonal) düşüş ve gerilim hissettirir. Dinamik simetri armatüründe ana diyagonal çizilir, karşı köşelerden ona dik "reciprocal" çizgiler indirilir; kesişimler güçlü odak noktalarıdır.

```python
phi = (1 + 5**0.5) / 2
gx = [W/phi**2, W/phi]   # ~0.382W, ~0.618W
# Ana diyagonal (0,H)->(W,0); (0,0) köşesinden ona dik çizginin ayağı:
# diyagonal yönü d=(W,-H)/|.|; ayak = proj((0,0)-(0,H)) + (0,H)
```

### Yönlendirici çizgiler (leading lines)
Yol, nehir, çit, kol, bakış yönü, kumaş kıvrımı, ışık huzmesi — hepsi gözü odağa taşımalıdır. Kural: **ana çizgilerin en az ikisi odak noktasına doğru akmalı**, hiçbiri gözü çerçevenin dışına, özellikle köşelere götürmemeli. Figürlerin bakışları da çizgidir: karakter sağa bakıyorsa önünde (sağında) boşluk bırak.

### Odak noktası — "kontrast yığını"
Odakta aynı anda şunlar bulunmalıdır: en yüksek değer kontrastı (en açık ile en koyu yan yana), en sert kenar, en doygun renk, en fazla detay, insan yüzü/eli varsa onlar. Bunların hepsi başka bir yere dağılırsa resim "her yere bakan" ve hiçbir yere bakmayan bir görüntüye dönüşür. Tek bir ana odak, en fazla 1–2 ikincil odak.

### Çerçeveleme
Kapı, pencere, kemer, ağaç dalları, mağara ağzı veya ön plan figürleri ile odağı çerçevele. SVG'de çerçeve ön planın en koyu ve en az detaylı katmanı olur; odağa doğru açılan bir "pencere" gibi davranır. Minyatür ve çini gibi geleneksel üsluplarda bordür ve cetvel çizgileri de çerçevedir.

### Negatif alan
Boş alan, dolu alan kadar tasarlanır. Sumi-e'de boş kâğıt suyu, sisi ya da gökyüzünü temsil eder. Kural: resmin en az %25–40'ı "sakin" (düşük detaylı) alan olmalı. Kalabalık sahnede bile bakışın dinleneceği bir yer bırak.

### Derinlik planları
Sahneyi en az üç plana ayır: **ön plan** (koyu, büyük, kenarları kırpılmış, az detay), **orta plan** (hikâyenin geçtiği yer, en net), **arka plan** (açık, düşük kontrast, soğuk). Planlar birbirini kısmen örtmeli (overlap) — örtüşme, perspektiften bile güçlü bir derinlik ipucudur. SVG'de her plan bir `<g id="plan-on">` grubu olur.

### Şekil çeşitliliği ve teğetler
- **Büyük–orta–küçük:** Kütleleri eşit boyutta yapma; 1 büyük, 2–3 orta, çok sayıda küçük.
- **Ritim:** Tekrar eden öğelerde aralığı ve boyutu hafifçe değiştir (Python'da `random.uniform(0.8,1.2)`).
- **Teğetlerden kaçın:** İki şeklin kenarının birbirine tam değmesi (dağ sırtının figürün başına teğet olması, bir dalın çerçeve kenarına değmesi) gözü takıldırır. Ya belirgin üst üste bindir ya da açıkça ayır.
- **Tek sayılar:** 3, 5, 7 öğe gruplaması çift sayılardan daha doğal görünür.

## A2. Değer yapısı (açık–koyu planı)

Renk dikkat çeker ama okunabilirliği **değer** taşır. Renksiz (gri tonlamalı) haliyle okunmayan resim renkle de okunmaz.

### Notan
Japonca "açık-koyu" anlamındaki notan, Arthur Wesley Dow'un 1899 tarihli *Composition* kitabıyla Batı sanat eğitimine girmiştir. Resmi yalnızca siyah ve beyaz kütlelere indirgemektir. **2 değerli notan** çoğu zaman yeterlidir; sahnede çok orta ton varsa **3 değerli** plana geç.

### 2–3–5 değer planları
| Plan | Kullanım | Örnek gri hex'ler |
|---|---|---|
| 2 değer | Siluet ve kütle okuması | `#1a1a1a`, `#e8e8e8` |
| 3 değer | Çoğu illüstrasyon için temel plan | `#222`, `#808080`, `#dcdcdc` |
| 5 değer | Işık–gölge ayrımı + ara tonlar | `#1c1c1c`, `#4a4a4a`, `#7a7a7a`, `#adadad`, `#e2e2e2` |

**Kurallar:**
- **Işık ailesi / gölge ailesi:** Işık alan yüzeylerin en koyusu, gölgedeki yüzeylerin en açığından daha açık olmalı. Yansıyan ışık (reflected light) bu kuralı asla bozmamalı.
- **Değer bütçesi:** Örneğin %60 orta, %30 koyu, %10 açık. Eşit dağılım (%33/%33/%33) dağınık görünür.
- **En açık ile en koyu odakta buluşur.**
- **Kısık göz testi:** Render ettiğin PNG'yi küçült ve bulanıklaştır (veya C8'deki gri tonlama filtresiyle bak); 3–4 büyük kütle okunmalı.

```xml
<!-- Değer kontrolü: tüm resmi gri tonlamaya çeviren filtre -->
<filter id="gri"><feColorMatrix type="saturate" values="0"/></filter>
<!-- Kontrol için kök <g filter="url(#gri)"> içine sar, render et, sonra kaldır -->
```

## A3. Renk teorisi

### Armoniler
- **Tamamlayıcı (complementary):** Renk çarkında karşılıklı (kırmızı–yeşil, mavi–turuncu). En yüksek gerilim; birini baskın, diğerini vurgu yap.
- **Komşu (analogous):** Yan yana 3 renk (mavi, mavi-yeşil, yeşil). Doğal, huzurlu; kontrastı değerle sağla.
- **Üçlü (triadic):** 120° aralıklı üç renk. Canlı ama dengelemesi zor; biri baskın, ikisi desatüre olmalı.
- **Ayrık tamamlayıcı (split-complementary):** Ana renk + tamamlayıcısının iki komşusu. Tamamlayıcıdan daha yumuşak gerilim.
- **60-30-10:** Baskın renk %60, ikincil %30, vurgu %10. İç mimari/web kökenli bir kural ama resimde de iyi bir başlangıç.

### Sıcak–soğuk
- **Işık sıcaksa gölge soğuk, ışık soğuksa gölge sıcak** (güneş/akşam: sıcak ışık + mavi-mor gölge; bulutlu gün/ay ışığı: soğuk ışık + sıcakça gölge).
- Sıcak renkler öne çıkar, soğuk renkler geri çekilir: arka plana mavi-gri, ön plana toprak/kırmızı tonlar.

### Doygunluk kontrolü
- Doygunluk bir bütçedir: en doygun renk odakta, az miktarda olmalı. Resmin çoğu orta-düşük doygunlukta olunca küçük bir saf renk "parlar".
- Gölgeyi sadece koyulaştırma: **hue'yu komşu renge kaydır**, doygunluğu hafif artır, değeri düşür. Sıcak renk gölgede daha sıcak-koyu (sarı → turuncu-kahve), soğuk renk daha soğuk-koyu (mavi → lacivert-mor).
- Saf siyah (#000) ve saf beyaz (#fff) neredeyse hiç kullanma; kontur için renkli koyu (`#2b1a12` gibi kahverengi-siyah) kullan.

```python
import colorsys
def hex2rgb(h): h=h.lstrip('#'); return tuple(int(h[i:i+2],16)/255 for i in (0,2,4))
def rgb2hex(r,g,b): return '#%02x%02x%02x' % tuple(round(max(0,min(1,c))*255) for c in (r,g,b))
def shade(hexc, dv=-0.18, dh=-0.03, ds=0.08):
    """Gölge tonu: değeri düşür, hue'yu kaydır (sıcak renklerde - , soğuklarda +), doygunluğu artır."""
    h,l,s = colorsys.rgb_to_hls(*hex2rgb(hexc))
    return rgb2hex(*colorsys.hls_to_rgb((h+dh)%1, max(0,l+dv), min(1,s+ds)))
def mix(a, b, t):
    A,B = hex2rgb(a), hex2rgb(b)
    return rgb2hex(*[x+(y-x)*t for x,y in zip(A,B)])
```

### Sınırlı paletler
Az renk = otomatik armoni. Örnekler:
- **Zorn paleti** (sarı okr, kadmiyum kırmızı, fildişi siyahı, beyaz): `#c99b4c`, `#b5352b`, `#262322`, `#f5f2ea`. Karışımlarla şaşırtıcı geniş ten tonları; siyah, mavi rolünü üstlenir.
- **Üç renk + nötr:** Bir sıcak, bir soğuk, bir toprak + kâğıt rengi.
- **Tek renk (monokrom) + vurgu:** Gri-mavi bir sahne + tek kırmızı öğe.
Python'da her renk sabitinin gölge (`shade`) ve ışık versiyonlarını türet; yeni renk uydurma.

### Atmosfer (hava) perspektifi
Uzaklaştıkça: kontrast düşer, iç detayın kontrastı da düşer, doygunluk azalır, renk atmosferin rengine (genelde gök mavisi; şehir pusunda soluk okr/kahve) kayar, değer açılır, kenarlar yumuşar. Bunun fiziksel nedeni kısa dalga boylarının (mavi-mor) daha fazla saçılmasıdır (Rayleigh saçılması).

```python
SKY = '#c9d8e6'
def at_depth(color, depth):   # depth: 0 (ön) .. 1 (ufuk)
    return mix(color, SKY, 0.15 + 0.7*depth)   # ön planı bile biraz havaya kat
layers = [at_depth('#3e5a3a', d) for d in (0.0, 0.3, 0.55, 0.8)]
```

## A4. Perspektif

### Temel kavramlar
- **Ufuk çizgisi = göz hizası.** Tüm yatay paralel çizgiler ufuk üzerindeki kaçış noktalarında buluşur. Ayakta duran insanların başları göz hizası yakınında hizalanır (izleyici de ayaktaysa); bu, figür boyutlarını tutarlı yapmanın en hızlı yoludur.
- **Tek nokta:** Bir yüz izleyiciye paralel; derinlik çizgileri tek bir kaçış noktasına. Koridor, yol, iç mekân. Simetri ve durağanlık.
- **İki nokta:** Nesnenin köşesi izleyiciye dönük; iki kaçış noktası ufukta, genelde tuvalin dışında. Kaçış noktalarını birbirine çok yakın koyarsan bozulma (distortion) olur; aralarındaki mesafe tuval genişliğinin en az 1.5–2 katı olsun.
- **Üç nokta:** Üçüncü kaçış noktası dikeyde (yukarıda: kurbağa bakışı, kahramanlık/tehdit; aşağıda: kuş bakışı, baş dönmesi).

```python
def toward(p, vp, t):
    """p noktasından kaçış noktasına doğru t oranında ilerle (0..1)."""
    return (p[0] + (vp[0]-p[0])*t, p[1] + (vp[1]-p[1])*t)
VP_L, VP_R = (-800, 420), (2400, 420)   # iki nokta, ufuk y=420, tuval dışı
corner_top, corner_bot = (700, 250), (700, 760)
# Sol duvarın uzak kenarı: köşe çizgilerini VP_L'ye doğru aynı t ile kaydır
far_top, far_bot = toward(corner_top, VP_L, 0.25), toward(corner_bot, VP_L, 0.25)
```
*Uyarı:* Aynı `t` iki uçta kullanıldığında uzak kenar dikey kalır — bu doğru, çünkü dikey kenarlar iki noktalı perspektifte dikey kalır.

### İzometrik ve dimetrik
- **Gerçek izometri:** Üç eksen arasında 120°, yatay eksenler yatayla 30° açı yapar; tüm eksenlerde ölçek eşittir.
- **Piksel/oyun "izometrisi" aslında dimetriktir:** 2:1 piksel oranı (iki yatay, bir dikey adım) ≈ 26.565°; temiz pikseller verir.
- SVG'de düz çizilmiş bir kareyi izometrik yüzeye `transform` matrisiyle yatır:

```xml
<!-- Üst yüz: yerel x -> (cos30, sin30), yerel y -> (-cos30, sin30) -->
<g transform="translate(500,300) matrix(0.866 0.5 -0.866 0.5 0 0)">
  <rect width="100" height="100" fill="#8ecae6"/></g>
<!-- Sol yüz (yatayı sağ-aşağı akan): yerel x -> (0.866,0.5), y dikey aşağı -->
<g transform="translate(413.4,350) matrix(0.866 0.5 0 1 0 0)">
  <rect width="100" height="100" fill="#5fa8d3"/></g>
<!-- Sağ yüz (yatayı sağ-yukarı akan): yerel x -> (0.866,-0.5) -->
<g transform="translate(500,400) matrix(0.866 -0.5 0 1 0 0)">
  <rect width="100" height="100" fill="#3c7ea6"/></g>
```
2:1 dimetrik için `0.866/0.5` yerine `0.894/0.447` kullan (veya doğrudan 2:1 eğimle çiz). İzometrik paralel çizgiler **asla birleşmez**; uzaktaki nesne küçülmez.

### Ters ve düz perspektif (minyatür, ikona)
Bizans ve Ortodoks ikonalarında **ters perspektif**: uzaktaki öğeler daha büyük, çizgiler izleyiciye doğru açılır; kaçış noktaları resmin "önünde" gibidir. Bu kavramın adı aslında 19.–20. yüzyıl yazarlarına (ör. Florensky) aittir; ikon ressamlarının matematiksel bir sistem kullandığına dair kanıt yoktur.

Osmanlı ve İran minyatüründe sistem **çok bakışlı düz uzam**dır:
- **Uzaklık = yukarılık:** Uzaktaki figür küçülmez, sadece resimde daha yukarı yerleştirilir. Zemin kuş bakışı bir halı gibi dikilir.
- **Binalar cepheden (elevation)**, avlu ve halılar tepeden, havuzlar tepeden, figürler yandan/3/4 görünür — hepsi aynı resimde.
- **Önem = boyut (hiyerarşik ölçek):** Padişah, hükümdar veya kahraman diğerlerinden büyük olabilir.
- **Gölge yok** (ne form ne düşen gölge); hacim çizgi ve renkle ima edilir.
SVG'de bu çok kolaydır: perspektif hesabı yok; her öğeyi kendi "ideal" görünüşüyle çiz ve y-konumunu derinliğe göre ayarla. Ufuk genellikle çok yüksekte ya da hiç yoktur (altın veya lapis gök bandı).

## A5. Figür çizimi

### Baş birimi oranları
| Tip | Boy (baş) | Not |
|---|---|---|
| Bebek (1 yaş) | ~4 | Baş çok büyük, bacaklar kısa |
| Küçük çocuk (3–5) | ~5 | Göbek vücudun ortasına yakın |
| Çocuk (6–10) | ~6–6.5 | |
| Ergen | ~7 | |
| Gerçekçi yetişkin | ~7.5 | |
| İdealize yetişkin | 8 | Akademik standart (Loomis) |
| Kahramanca | 8.5–9 | Süper kahraman, tanrı figürü |
| Chibi / sevimli | 2–3 | Baş = gövde |
| Moda çizimi | 9–10 | Bacaklar uzatılır |

**8 baş yetişkin işaretleri (yukarıdan):** 1 = çene, 2 = göğüs ucu, 3 = göbek, 4 = kasık (vücudun ortası), 5 = uyluk ortası, 6 = diz altı, 7 = baldır altı, 8 = taban. Erkekte omuz genişliği ~2 baş, kalça ~1.5 baş; kadında omuz ~1.75, kalça ~1.75–2. Kollar sarkık: dirsek bel/göbek hizasında, bilek kasıkta, parmak uçları uyluk ortasında. Bunu Python'da sabitle:

```python
def body_marks(top_y, head, heads=8):
    return {k: top_y + head*v for k,v in
            dict(chin=1, chest=2, navel=3, crotch=4, midthigh=5, knee=6, shin=7, foot=8).items()}
```
Çocuklarda işaretleri `heads/8` oranında değil, bacakları kısaltarak ölçekle: baş birimi büyür, kasık 4. birimin altına değil, toplam boyun ortasının biraz altına düşer.

### Hareket çizgisi (line of action) ve jest
- Önce **tek bir eğri** çiz: C, S ya da düz I. Bütün gövde bu eğriye uyar. Hareket çizgisi düz ve dikey olan figür cansız görünür.
- **Jest önce, anatomi sonra:** Baş (oval), göğüs kafesi (yumurta), pelvis (kutu/kova) üç kütledir; aralarındaki açılar ("açı, açı, açı") pozun karakterini taşır.
- SVG'de iskeleti Python'da açılarla kur (eklem zinciri, `math.cos/sin`), sonra kütleleri ve konturları bu iskeletin üstüne yerleştir. Bu, aynı karakteri farklı pozlarda çizmeyi de kolaylaştırır.

### Contrapposto
Ağırlık bir bacakta: o taraftaki kalça **yükselir**, aynı taraftaki omuz **alçalır**. Omuz çizgisi ile kalça çizgisi zıt yönlere eğilir, omurga S çizer. Ağırlık taşıyan bacağın ayağı, boyun çukurundan inen çekül hattının altına gelir — yoksa figür devrilecek gibi görünür. Serbest bacak dizden bükülür.

### Eller
- El boyu ≈ çeneden saç çizgisine kadar (yüz boyu). Avuç ve parmaklar yaklaşık eşit uzunlukta.
- Önce "eldiven" (mitten) kütlesi; parmak eklemleri **yaylar** üzerinde dizilir, düz çizgide değil. Başparmak avucun yan-altından çıkar.
- SVG'de eller en çok hata yapılan yerdir: parmak sayısını kontrol et, mümkünse eli sade bir pozla (yumruk, tutma, kumaş içinde) çiz. Minyatür ve çocuk kitabı üslubunda eli basitleştirmek üslubun gereğidir.

### Yüz (Loomis temelli)
- Gözler başın **dikey ortasında** (çocukta daha aşağıda: kafatası büyük).
- Gözler arası = bir göz genişliği; yüz genişliği ≈ 5 göz.
- Burun altı: kaş ile çene arasının ortası. Ağız: burun altı ile çene arasının üst üçte biri.
- Kulaklar: kaş hizası ile burun altı arasında.
- 3/4 görünümde orta çizgi kıvrılır; uzak göz daha dar, uzak yanak konturu burnu kısmen keser.

### Yüz ifadeleri (Ekman'ın 6 temel duygusu)
Kaşlar ifadenin yarısıdır; küçük bir açı değişikliği anlamı değiştirir.

| Duygu | Kaşlar | Gözler | Ağız |
|---|---|---|---|
| Mutluluk | Gevşek, hafif kalkık | Alt kapak kalkar, göz kıstırılır | Köşeler yukarı-dışa-geri |
| Üzüntü | İç uçlar yukarı (ters V) | Üst kapak düşer | Köşeler aşağı, alt dudak öne |
| Öfke | İç uçlar aşağı ve birbirine yakın | Sabit bakış, açık | Sıkılı dudak veya kare açık ağız |
| Korku | Kalkık ve birbirine çekilmiş, düz | Ak görünür, geniş | Yatay gerilmiş açık ağız |
| Şaşkınlık | Yüksek ve kavisli | Çok açık | Gevşek, oval açık |
| Tiksinti | Aşağı | Kısılmış | Üst dudak kalkar, burun kırışır |

```python
def brow(cx, cy, w, inner_dy, outer_dy, side):  # side=-1 sol, +1 sağ
    x_in, x_out = cx - side*w*0.1, cx + side*w*0.9
    return f'M{x_in},{cy+inner_dy} Q{(x_in+x_out)/2},{cy-4} {x_out},{cy+outer_dy}'
# Üzüntü: inner_dy=-6, outer_dy=+3 ; Öfke: inner_dy=+6, outer_dy=-4
```

## A6. Işık ve gölge

### Tek ana ışık kararı
Her resim için önce **ışık yönünü** yaz (ör. "sol-üstten, 45°, sıcak öğleden sonra"). Tüm gölgeler, vurgu noktaları ve düşen gölgeler bu tek karara uymalı. Yapay zekâ çizimlerinde en sık hata: her nesneye ayrı yönden ışık.

### Gölgenin anatomisi
- **Işıklı yüz:** Işığa dönük düzlemler; ışığa en dik bakan yer en açık.
- **Parlama (highlight):** Parlak yüzeylerde, ışık kaynağının yansıması; küçük, sert kenarlı.
- **Terminatör:** Işık ile gölgenin buluştuğu sınır. Sert ışıkta keskin, yumuşak ışıkta geniş bir geçiş.
- **Çekirdek gölge (core shadow):** Terminatörün hemen gölge tarafındaki en koyu bant (yansıyan ışık oraya ulaşamaz).
- **Form gölgesi:** Işıktan uzaklaşan düzlemlerin tümü.
- **Yansıyan ışık:** Çevre yüzeylerden sekip gölge tarafını hafifçe aydınlatan ışık. **Daima ışık ailesinden koyu kalmalı.** Rengini sektiği yüzeyden alır (yeşil çimden yeşilimsi).
- **Düşen gölge (cast shadow):** Nesnenin başka bir yüzeye attığı gölge. Temas noktasına yakın keskin ve koyu, uzaklaştıkça yumuşak ve açık. Yönü ışığın tersi.
- **Temas (occlusion) gölgesi:** Nesnenin yüzeye değdiği yerdeki en koyu ince çizgi; nesneyi "yere oturtur".

### Kenar ışığı (rim light)
Arkadan gelen ışık, figürün konturunda ince parlak bir şerit oluşturur; figürü koyu arka plandan ayırır. SVG'de: aynı kontur yolunu ince, açık renkli stroke olarak çiz ve figürün `clipPath`'iyle kırp, ışığın geldiği yönde biraz kaydır.

### Ortam perdelemesi (ambient occlusion) — SVG'de
Köşeler, kıvrımlar ve temas bölgeleri koyulaşır. Nesnenin altına bulanık, koyu, yarı saydam bir elips koy:

```xml
<filter id="ao" x="-50%" y="-50%" width="200%" height="200%">
  <feGaussianBlur stdDeviation="6"/></filter>
<ellipse cx="400" cy="712" rx="90" ry="14" fill="#1b1410" opacity="0.45" filter="url(#ao)"/>
<ellipse cx="400" cy="710" rx="60" ry="5"  fill="#1b1410" opacity="0.7"/> <!-- temas -->
```

### Hacim gradyanları
- **Küre:** `radialGradient` odağını (fx, fy) ışığa doğru kaydır; son durakta koyu ton, sondan bir önceki durakta yansıyan ışık için hafif açılma.
- **Silindir:** Eksene dik `linearGradient`; durak dizisi: gölge kenarı – çekirdek gölge – terminatör – ışık – parlama – ışık – yansıyan ışık.

```xml
<radialGradient id="kure" cx="0.5" cy="0.5" r="0.5" fx="0.35" fy="0.3">
  <stop offset="0"    stop-color="#fff4dc"/>  <!-- parlama -->
  <stop offset="0.25" stop-color="#e2a35a"/>  <!-- ışık -->
  <stop offset="0.7"  stop-color="#8a4b22"/>  <!-- çekirdek gölge -->
  <stop offset="0.9"  stop-color="#5e3016"/>
  <stop offset="1"    stop-color="#7a4a2c"/>  <!-- yansıyan ışık -->
</radialGradient>
```

## A7. Kenarlar: sert, yumuşak, kayıp

- **Sert kenar:** Göz önce sert kenarlara gider → odakta kullan.
- **Yumuşak kenar:** Yuvarlak formların dönüşü, uzak nesneler, ikincil alanlar.
- **Kayıp kenar:** İki komşu şeklin değeri o kadar yakın ki sınır kaybolur (gölgedeki saç ile koyu arka plan). İzleyicinin zihni boşluğu tamamlar; resme nefes aldırır.
- Kenarlar görecelidir: "Her şey yumuşaksa hiçbir şey öne çıkmaz." Kenarlar odak yaratmada destekleyicidir; asıl işi değer ve kompozisyon yapar.

SVG'de:
```xml
<filter id="yumusak"><feGaussianBlur stdDeviation="2.5"/></filter>   <!-- uzak plan -->
<!-- Kayıp kenar: şekli, kaybolacağı yöne doğru şeffaflaşan bir maske ile çiz -->
<linearGradient id="kayip" x1="0" x2="1"><stop offset="0.6" stop-color="#fff"/>
  <stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
<mask id="kayipMask"><rect x="0" y="0" width="1600" height="1000" fill="url(#kayip)"/></mask>
```
Sumi-e, suluboya, karakalem ve matte painting kenar çeşitliliğine dayanır; ligne claire, vitray, pop art ve flat vector bilinçli olarak tek tip sert kenar kullanır — burada "kayıp kenar" yerine **renk/değer benzerliği** ile derinlik verilir.

## A8. Doku ve desen

- **Doku formu takip eder:** Tarama çizgileri, fırça izleri, ağaç kabuğu çizgileri yüzeyin eğrisi boyunca akar. Düz yatay doku hacmi yok eder.
- **Yoğunluk gradyanı:** Doku ışıkta seyrek, gölgede yoğun; odakta detaylı, kenarlarda ima edilmiş ("ima et, her yaprağı çizme").
- **Desen ölçeği uzaklıkla küçülür** ve kontrastı düşer.
- **Tekdüzelikten kaç:** Prosedürel desenlerde boyut, açı ve renkte ±%10–20 rastgelelik; ama aynı `seed` ile tekrarlanabilir.
- **Kumaş desenleri** (minyatürde kaftan, çini motifleri) kıvrımlarda kırılmamalı ama gölge tarafında koyulaşmalıdır: `<pattern>` ile doldur, üstüne gölge şeklini `clipPath` içinde yarı saydam koyu renkle bas.

```xml
<pattern id="kaftan" width="40" height="40" patternUnits="userSpaceOnUse" patternTransform="rotate(8)">
  <rect width="40" height="40" fill="#b8232b"/>
  <circle cx="20" cy="20" r="7" fill="#e6c66a"/>          <!-- çintemani topu -->
  <circle cx="10" cy="10" r="3" fill="#e6c66a"/><circle cx="30" cy="10" r="3" fill="#e6c66a"/>
</pattern>
```

## A9. Tek karede hikâye anlatımı

1. **Doğru anı seç:** Doruk anından hemen **önceki** veya hemen **sonraki** an daha çok şey anlatır (kılıç kalkmışken, kapı açılırken). İzleyici "sonra ne olacak?" diye düşünmeli.
2. **Kim, ne, nerede tek bakışta:** Ana karakter siluetten tanınmalı; mekân 1–2 belirgin işaretle (kubbe, minare, gemi direği) kurulmalı.
3. **Bakış çizgileri:** Karakterlerin bakışları birbirine veya olaya yönelir; izleyici bakışları takip eder.
4. **Neden–sonuç ipuçları:** Yerde kırık çanak, devrilmiş kova, ayak izleri, yarım kalmış yemek — çevresel anlatım.
5. **Ölçek ve hiyerarşi:** Önemli olan büyük, açık, merkezde veya üçler noktasında; kalabalık bir "koro" gibi ona yönelir.
6. **Kontrastla duygu:** Gerilim için diyagonaller ve sert kenarlar; huzur için yataylar ve yumuşak geçişler; hüzün için düşük doygunluk ve soğuk ışık.
7. **Beden dili:** Kollar açık/kapalı, eğik omuzlar, ağırlık merkezi. Yüzler küçükse ifadeyi beden taşır.
8. **Siluet testi:** Figürleri siyaha boyadığında da ne yaptıkları anlaşılmalı. Kolları gövdenin önüne değil yanına/dışına çıkararak pozu okunur kıl.

---

# BÖLÜM B — ÜSLUP KATALOĞU

Her kart aynı şablonu izler: **Köken · Görsel imza · Palet · Çizgi · Gölgeleme · Kompozisyon · SVG'de**. Paletlerde ilk renk genellikle kontur/en koyu, sonuncusu zemin/kâğıttır.

**Hızlı seçim tablosu**

| İstek | Önerilen kart |
|---|---|
| Tarihî Osmanlı sahnesi | B1 Osmanlı minyatürü (+ B3 çini bordür) |
| Masalsı Doğu, şiirsel | B2 İran minyatürü |
| Dekoratif yüzey, kapak, desen | B3 Çini, B4 Ebru, B12 Art Nouveau, B13 Art Deco |
| Doğa, sakinlik, boşluk | B6 Sumi-e, B5 Ukiyo-e, B7 Suluboya |
| Kahraman, aksiyon | B16 Çizgi roman, B17 Anime, B29 Konsept sanat |
| Uygulama/web görseli | B18 Flat vector, B19 İzometrik, B21 Low-poly |
| Oyun / nostalji | B20 Piksel art, B32 Synthwave |
| Gerçekçi çizim hissi | B22 Gravür, B23 Karakalem, B24 Pastel |
| Çocuklar için | B28 Çocuk kitabı, B27 Kâğıt kesme |
| Afiş, mesaj | B31 Retro afiş, B15 Pop art, B14 Bauhaus |

---

## B1. Osmanlı minyatürü (nakış)

- **Köken:** 15. yüzyıl sonundan itibaren saray nakkaşhanesinde kitap resmi olarak gelişti; 1520'lerde *Selimnâme* ile klasik üslubu oturdu. Safevî/İran etkisi güçlüdür ama Osmanlı minyatürü daha belgeseldir: tarih (şehnâme, sûrnâme), sefer, tören, şehir topografyası. **Matrakçı Nasuh** insansız topografik şehir/liman resimlerini (birden çok bakış noktasını tek resimde birleştirerek) yaptı; **Nakkaş Osman** 16. yy ortasının klasik dilini ve padişah portre kalıplarını kurdu; **Levnî** (18. yy, Lale Devri) Batı etkili, daha doğalcı tekil figürler ve kadın portreleriyle ayrışır.
- **Görsel imza:** Düz, gölgesiz renk alanları; altın veya lapis gök; kuş bakışı zemin ile cepheden binaların aynı karede olması; "sünger"/pamuk biçimli kayalıklar; selvi, çiçekli erik/badem ağaçları; kalabalık ama düzenli figür dizileri; kumaşlarda ince desen; yazı panelleri ve cetvel çizgili bordür. Yüzler standart 3/4 kalıbında; ifade bedenle verilir. Gölgesizlik ve boşluk kullanımı Karagöz estetiğiyle de ilişkilendirilir.
- **Palet:** kontur `#2b1a12`, lapis `#22408f`, koyu lapis `#162b63`, kırmızı (zencefre) `#b8232b`, koyu kırmızı `#7d141a`, altın `#c99a2e`, açık altın `#e6c66a`, yeşil `#2f6b3a`, çimen `#b3bd7a`, pembe `#e3a59b`, mor `#6b4c7a`, ten `#f0cda4`, beyaz `#f7f3ea`, kâğıt `#f4e9cc`. Sık gereken ekler: at beyazı `#fbf8f0` (sur/taş zemine karşı ayrışsın diye taşı bir ton koyu tut, ör. `#d8bd92`), taş `#e6d3ae` / koyu taş `#c9b089`, tuğla `#a8543a`. Kaynaklarda en sık geçen renkler parlak kırmızı, yeşil ve mavilerdir; sıcak tonlarla yan yana kullanılır.
- **Çizgi:** İnce (1–2 px @1000 px genişlik), kahverengi-siyah, eşit kalınlıklı kontur; kumaş kıvrımlarında ince iç çizgiler. Altın alanların kenarı koyu ince çizgiyle tahrir edilir.
- **Gölgeleme:** Yok. Hacim yalnızca kayalıklarda ve kumaşta aynı rengin açık/koyu tonlarıyla, iç içe küçülen katmanlarla ima edilir.
- **Kompozisyon:** Yüksek ya da hiç olmayan ufuk; dikey istif (uzak = yukarıda); simetrik veya hiyerarşik merkez (padişah); figür grupları diyagonal/yay dizilerle; olay sahnesi çerçevenin dışına taşabilir (bordürü kesen bir bayrak, ağaç). Sayfa kenarında çok çizgili cetvel + iç bordür.
- **SVG'de:**
  - Tüm renkler düz `fill`; gradyan yalnızca altında çok hafif (iki ton altın).
  - **Sünger kayalık:** Kontrol poligonunun her kenarını parçalara bölüp dışa doğru `Q` kavisleriyle tırtıklı kontur üret; aynı poligonu %78 ve %50 küçültüp açık/koyu iç katmanlar ekle (hazır: `scripts/svgkit.py` → `scallop`, `hill`).
  - **Selvi:** İki simetrik `Q` eğrisiyle damla; ortadan ince açık yeşil damar.
  - **Kaftan desenleri:** `<pattern>` (çintemani, hatayi); bkz. A8.
  - **Kontur:** "Koyu kalın + renkli ince" çift stroke hilesi (C5) kollar, bacaklar, mızraklar için.
  - **Bordür:** 3–5 iç içe `rect`: altın şerit, ince siyah cetvel, renkli şerit (hazır: `svgkit.frame`, başlık için `svgkit.cartouche`).
  - Kâğıt dokusu (C7) düşük opaklıkla en üste.

```xml
<g id="bordur" fill="none">
  <rect x="60" y="60" width="880" height="1180" stroke="#c99a2e" stroke-width="10"/>
  <rect x="52" y="52" width="896" height="1196" stroke="#2b1a12" stroke-width="1.2"/>
  <rect x="68" y="68" width="864" height="1164" stroke="#2b1a12" stroke-width="1.2"/>
  <rect x="74" y="74" width="852" height="1152" stroke="#22408f" stroke-width="3"/>
</g>
```

## B2. İran (Pers) minyatürü

- **Köken:** İlhanlı döneminde (13.–14. yy) Çin etkisiyle şekillenir; Timurlu Herat ve Safevî Tebriz okullarında doruğa ulaşır. **Behzad** (Herat ~1480–1505, sonra Tebriz kütüphane yöneticisi) figürlere bireysellik, gerçekçi jest ve geniş boş alanlar etrafında kurulan kompozisyonlar getirdi. Her okulun kendine özgü palet ve figür oranı vardır; ortak noktalar 3/4 yüzler ve sığ derinliktir.
- **Görsel imza:** Saf, parlak, mücevher gibi renkler (en çarpıcı özelliği); Osmanlı'ya göre daha lirik ve süslü. Pastel tonlu (pembe, lila, turkuaz) alev/süngertaşı kayalıklar; Çin bulut bantları; çiçeklerle dolu zemin; çini kaplı detaylı mimari; ince, uzun, zarif figürler; figürler ve dallar sık sık çerçeve dışına taşar.
- **Palet:** kontur `#2a1d16`, lapis `#24459a`, turkuaz `#3fa7a3`, safran `#e3a72f`, gül `#d9767a`, lila `#9c8bc2`, yaprak yeşili `#6e9a3a`, altın `#d4af37`, kayalık pembesi `#e8b7b0`, kayalık lilası `#b9a6d6`, krem `#f6efd9`.
- **Çizgi:** Çok ince, zarif, sürekli; kontur rengi çoğu zaman figür renginin koyusu.
- **Gölgeleme:** Neredeyse yok; kayalıklarda pastel kademelenme.
- **Kompozisyon:** Çok yüksek ufuk (üstte altın gök şeridi), dikey istif, çok sayıda figür; boşluk bile çiçeklerle bezeli; sayfa içinde yazı kartuşları.
- **SVG'de:** B1 araçlarına ek olarak:
  - **Bulut bandı:** Uçları spiral, kıvrımlı şerit — Catmull-Rom ile yumuşatılmış yol (C4), dolgusuz, `stroke-width` 5–7, beyaz/altın.
  - **Çiçekli zemin:** Python ile minimum mesafeli rastgele noktalar (basit Poisson: her yeni nokta diğerlerinden en az `d` uzakta olana dek tekrar dene), her noktaya 5 yapraklı çiçek `<use>`.
  - **Taşma:** Önce bordürü, sonra taşan figür/ağaç grubunu çiz.
  - Kayalıkları pastel sırayla katmanla: dıştan içe `#b9a6d6 → #e8b7b0 → #f6efd9`.

## B3. Osmanlı çinisi (İznik)

- **Köken:** 15. yy sonundan itibaren İznik'te, Çin mavi-beyazından esinlenen seramik. Önce kobalt mavisi; ~1520'den sonra bakır oksitli turkuaz; ~1560'tan itibaren demir oksitli, dokunulduğunda hissedilen kabarık **bolü (domates) kırmızısı** ve zümrüt yeşili. Klasik dönem örnekleri Süleymaniye, Rüstem Paşa ve Sultanahmet camileridir. Saray nakkaşı **Şahkulu**'na bağlanan **saz üslubu**: kıvrık, sivri, tüy gibi saz yaprakları ve hayalî çiçekler.
- **Görsel imza:** Beyaz astar zemin üzerinde net konturlu motifler: lale, karanfil, sümbül, gül, hatayî (stilize lotus palmet), rumi, saz yaprağı, Çin bulut bandı. Simetri ve sonsuz tekrar (4 karo = 1 motif); sırın camsı parlaklığı.
- **Palet:** kontur `#1b1b1b`, kobalt `#1e3e8c`, açık kobalt `#3d63b8`, turkuaz `#2ba6a4`, bolü kırmızı `#b8312f`, zümrüt `#2e7d4f`, beyaz zemin `#f7f4ec`. Ters varyant: koyu kobalt zemin üzerine beyaz/turkuaz motif.
- **Çizgi:** İnce, sabit, siyah veya koyu yeşil-siyah; tüm motifleri çevreler.
- **Gölgeleme:** Yok; düz renk. Sır parlaklığı için çok hafif radyal ışıma.
- **Kompozisyon:** Dikey eksende ayna simetrisi, karo ızgarası, bordür + ana alan; kıvrık dallar (helezon) motifleri birbirine bağlar.
- **SVG'de:**
  - Motifin yarısını (veya çeyreğini) Python'da nokta listesi olarak üret, **matematiksel olarak aynala** (`x -> 2*cx - x`) ve ayrı `path`'ler yaz. `<use>` + `scale(-1,1)` de olur ama dönüşüm sırası kolayca karışır; Python aynalama daha güvenlidir.
  - Saz yaprağı: iki asimetrik kübik Bézier'den oluşan kıvrık bıçak; kenarında küçük dişler; ortasında ikinci renkte iç yaprak.
  - Kırmızı kabarıklık: kırmızı şeklin üstüne aynı yolu 1 px yukarı kaydırıp `stroke="#e86b5f" stroke-width="1" opacity="0.6"`.
  - Sır parlaklığı: karo üstüne beyaz→şeffaf `radialGradient`, `opacity="0.15"`.
  - Derz: 2 px açık gri çizgi; her karonun renklerinde ±%3 değişim (her karo ayrı fırından çıkmış gibi).

```python
def mirror_x(pts, cx): return [(2*cx - x, y) for x, y in reversed(pts)]
half = [(300,100),(340,160),(330,240),(300,300)]      # sağ yarım kontur (üstten alta)
full = half + mirror_x(half, 300)[1:-1]               # tam simetrik kapalı kontur
```

## B4. Ebru (Türk kâğıt marmorlaması)

- **Köken:** Orta Asya kökenli kabul edilir; Osmanlı'da 16. yy başından itibaren kitap kapları ve hat kenarlarında kullanıldı; UNESCO Somut Olmayan Kültürel Miras listesindedir. Kitre ile koyulaştırılmış su üzerine, öd ile yayılan toprak boyalar serpilir; desen kâğıda alınır.
- **Türler:** **Battal** — temel tür; serpilen boyaların yüzeyde yan yana açılan lekeleri. **Gelgit** — bizle ileri-geri çekilen zikzak. **Taraklı** — gelgit üzerine tarakla taranmış düzenli dalgalar (şal deseni). **Bülbül yuvası** — spiral hareketler. **Çiçekli** — damla ve bizle lale, karanfil, papatya. Hareketler ölçülü olmalı; fazlası renkleri çamurlaştırır.
- **Palet:** çivit `#2e3a6e`, okr `#c8963e`, gül kökü `#b5485a`, toprak yeşili `#5e7d5a`, is siyahı `#2b2a28`, krem zemin `#efe6d2`.
- **Çizgi:** Kontur yok; renk sınırları ödün etkisiyle ince açık hale ile ayrılır.
- **Gölgeleme:** Yok.
- **Kompozisyon:** Yüzeyi tamamen kaplayan desen; çiçekli ebruda merkezde tek çiçek + battal zemin.
- **SVG'de (matematiksel marmorlama):** Aubrey Jaffer ve Shufang Lu'nun formülleri ebru için birebirdir. Her damla bir daire poligonu (ör. 120 nokta) olarak başlar; **yeni damla mevcut tüm noktaları radyal iter**: `P' = C + (P−C)·sqrt(1 + r²/|P−C|²)`. **Biz/tarak çekişi** her noktayı çizgiye uzaklığına göre kaydırır: `P' = P + z·u^d·M` (z: en büyük kayma, u: kıvrım keskinliği, d: çizgiye dik uzaklık). Paralel çizgilerin kaymaları toplanabilir; bu taraklı deseni hızlandırır.

```python
import math, random
def drop(polys, c, r, n=120):
    cx, cy = c
    for poly in polys:
        for i, (x, y) in enumerate(poly):
            dx, dy = x - cx, y - cy; d2 = dx*dx + dy*dy or 1e-9
            k = math.sqrt(1 + r*r/d2)
            poly[i] = (cx + dx*k, cy + dy*k)
    polys.append([(cx + r*math.cos(2*math.pi*i/n), cy + r*math.sin(2*math.pi*i/n)) for i in range(n)])

def tine(polys, B, M, z=60, c=18):
    """B'den geçen, M (birim vektör) yönlü çizgi boyunca biz çekişi."""
    N = (-M[1], M[0])
    for poly in polys:
        for i, (x, y) in enumerate(poly):
            d = abs((x - B[0])*N[0] + (y - B[1])*N[1])
            s = z * 0.5 ** (d / c)          # u^d ; c = yarılanma mesafesi
            poly[i] = (x + M[0]*s, y + M[1]*s)

def resample(poly, maxlen=4):
    out = []
    for a, b in zip(poly, poly[1:] + poly[:1]):
        n = max(1, int(math.dist(a, b) / maxlen))
        out += [(a[0] + (b[0]-a[0])*t/n, a[1] + (b[1]-a[1])*t/n) for t in range(n)]
    return out
# Battal: 40–80 drop (renkler sırayla). Gelgit: y boyunca 20 px aralıklı, yönü dönüşümlü tine.
# Taraklı: gelgitten sonra dik yönde sık (8–12 px) tine, z küçük. Her tine'dan önce resample!
```
Damlaları eklendiği sırayla çiz (ilk damla en altta). Her şekle `stroke="#f4ecd8" stroke-width="0.8"` ile öd halesi ekle.

## B5. Japon ukiyo-e (ahşap baskı)

- **Köken:** Edo dönemi (17.–19. yy) "yüzen dünya" baskıları; 1765'ten sonra çok renkli nishiki-e. Hokusai, Hiroshige, Utamaro. 19. yy'da **Prusya mavisi** gökyüzü ve suda çivitin yerini büyük ölçüde aldı (aizuri-e). Hokusai'nin *Büyük Dalga*'sında Prusya mavisi ile çivit karışımı koyu kontur bantları olarak basıldı. Batı'da Japonizmi, empresyonistleri ve Art Nouveau'yu etkiledi; ligne claire'in de kaynaklarından sayılır.
- **Görsel imza:** Kararlı anahtar-kalıp (key block) konturları; düz renk alanları; **bokashi** — nemli kalıba elle sürülen renk geçişi (gökyüzü üst bandında yatay "ichimonji bokashi"); dramatik kırpma, ön planda dev öğe (dalga, dal, köprü ayağı); stilize dalga köpüğü ("pençe" uçları); yağmur için ince paralel çizgiler; kâğıt ve ahşap damar dokusu; kartuşlu yazı.
- **Palet:** sumi `#2a2522`, Prusya mavisi `#1f3a6b`, çivit `#2c3e5a`, açık mavi `#7fa6c9`, beni kırmızı `#c53d43`, okr sarı `#d9a441`, soluk yeşil `#8fa87a`, ten `#f1dcc0`, kâğıt `#ede3cc`.
- **Çizgi:** Uniform ince-orta (1.5–2.5 px), siyah veya koyu mavi.
- **Gölgeleme:** Yok; derinlik bokashi ve renk katmanlarıyla.
- **Kompozisyon:** Asimetri, diyagonal, büyük boşluk; uzak öğe (Fuji) küçük ve sakin, ön plan dev ve hareketli; öğeler çerçeveyle kesilir.
- **SVG'de:**
```xml
<linearGradient id="bokashi" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0"    stop-color="#1f3a6b"/>
  <stop offset="0.28" stop-color="#1f3a6b" stop-opacity="0.85"/>
  <stop offset="0.45" stop-color="#7fa6c9" stop-opacity="0"/>
</linearGradient>
<filter id="ahsap" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.004 0.18" numOctaves="2" seed="7"/>
  <feColorMatrix type="matrix" values="0 0 0 0 0.35  0 0 0 0 0.28  0 0 0 0 0.2  0 0 0 0.12 0"/>
  <feComposite in2="SourceGraphic" operator="in"/>
</filter>
```
  - Gökyüzü: önce düz kâğıt rengi `rect`, üstüne `fill="url(#bokashi)"` ikinci `rect`.
  - Ahşap damarı: renk alanını aynı şekille ve `filter="url(#ahsap)"` ile tekrar bas (yatay çizgisel gürültü, `baseFrequency` x'te çok düşük, y'de yüksek).
  - **Kayık baskı:** Renk katmanlarını 1–2 px kaydır, kontur katmanını kaydırma.
  - Dalga köpüğü: ana dalga eğrisinin ucundan, normaline göre dizilmiş küçük kanca yolları (Python döngüsü).

## B6. Mürekkep yıkama (Çin shuimohua / Japon sumi-e)

- **Köken:** Tang Çin'inde gelişti; Zen Budizmiyle 14. yy'da Japonya'ya geçti. Fırça, mürekkep, kâğıt, hokka: "dört hazine". Başlangıç konuları "dört beyefendi": bambu, orkide, erik çiçeği, krizantem.
- **Görsel imza:** Tek renkli (mürekkebin sayısız gri tonu); ton, mürekkep çubuğunun ne kadar ezildiği ve tek fırça darbesi içindeki mürekkep yükü/baskı ile değişir; her darbe tek seferde, düzeltilemez; amaç görünüşü değil "ruhu" yakalamak; **yohaku** (boş alan) sisi, suyu, gökyüzünü temsil eder; kuru fırça pürüzü; ıslak yayılma; kırmızı mühür.
- **Palet:** koyu mürekkep `#141414`, orta `#3a3a3a`, açık `#777777`, çok açık `#b5b5b5`, kâğıt `#f3eee2`, mühür `#b22222`. Hafif renkli varyant: soluk okr `#d8c49a`, indigo `#4a5a72`.
- **Çizgi:** Kontur değil **fırça darbesi**: başı basınçlı-kalın, sonu incelen; kalınlık değişkenliği her şeydir.
- **Gölgeleme:** Mürekkep yoğunluğuyla; uzak dağlar açık gri, etekleri sise karışır.
- **Kompozisyon:** Asimetrik, %50+ boşluk, dikey rulo formatı, öğeler köşeden içeri girer.
- **SVG'de:**
  - Fırça darbesini **stroke değil dolu şekil** olarak çiz: omurga eğrisi boyunca genişliği değişen poligon (C4 `tapered_stroke`).
  - Darbe içi ton: darbe yönünde `linearGradient` (`#141414` → `#555` → `#141414`).
```xml
<filter id="kurufirca" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="0.9 0.06" numOctaves="2" seed="3" result="n"/>
  <feColorMatrix in="n" type="matrix" result="m"
    values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -3 2.1"/>
  <feComposite in="SourceGraphic" in2="m" operator="in"/>
</filter>
<filter id="islak" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency="0.05" numOctaves="3" result="n"/>
  <feDisplacementMap in="SourceGraphic" in2="n" scale="5" xChannelSelector="R" yChannelSelector="G" result="d"/>
  <feGaussianBlur in="d" stdDeviation="0.8"/>
</filter>
```
  - `kurufirca`: gürültünün alfa kanalını ters çevirip eşikleyerek darbe içinde fırça yönünde (yatay uzamış) boşluklar açar. Darbe dikeyse `baseFrequency`'yi `"0.06 0.9"` yap.
  - Sisli dağ: dağ yolunu dikey gradyanlı bir `mask` ile aşağı doğru şeffaflaştır.
  - Mühür: küçük `rect` `#b22222`, içinde beyaz kalın çizgilerle basit glif; sağ-alt köşe.

## B7. Suluboya

- **Köken:** Çok eski (Mısır, Doğu Asya); Avrupa'da Dürer'in doğa etütleri ve 18.–19. yy İngiliz manzaracıları (Turner) ile bağımsız sanat oldu. Bugün çocuk kitabı ve editoryal illüstrasyonun en yaygın görünümlerinden biri.
- **Görsel imza:** Saydamlık — kâğıdın beyazı ışıktır (beyaz boya yok); **ıslak üstüne ıslak** yumuşak, birbirine karışan kenarlar; kuru kâğıtta jilet gibi keskin kenarlar; kuruyan lekenin kenarında **koyulaşma**; **çiçeklenme** (farklı hızda kuruyan alanlarda dalgalı sert kenarlı lekeler); **granülasyon** (pigmentin kâğıt dokusuna çökmesi); **glaze** — tamamen kuruyan katmanın üstüne saydam yeni katman.
- **Palet:** ultramarin `#4a6fb5`, seruleum `#5ba3c9`, kadmiyum sarı `#f2c14e`, ham siena `#d39a5b`, yanık siena `#a45a3a`, alizarin `#c2504b`, sap yeşili `#7fa36b`, Payne grisi `#3f4a55`, kâğıt `#fbf8f1`.
- **Çizgi:** İsteğe bağlı ince mürekkep/kalem konturu (çocuk kitabı, botanik); çoğunlukla yok.
- **Gölgeleme:** Açıktan koyuya katmanlar; gölge tarafına tek bir mor-mavi glaze.
- **Kompozisyon:** Beyaz kâğıdı ışık ve nefes alanı olarak bırak; odakta sert kenar, kenarlarda kaybolan yıkamalar (vinyet).
- **SVG'de:**
```xml
<filter id="sulu" x="-10%" y="-10%" width="120%" height="120%">
  <feTurbulence type="fractalNoise" baseFrequency="0.018" numOctaves="4" seed="11" result="buyuk"/>
  <feDisplacementMap in="SourceGraphic" in2="buyuk" scale="14" xChannelSelector="R" yChannelSelector="G" result="kenar"/>
  <feGaussianBlur in="kenar" stdDeviation="0.6" result="yumusak"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.7" numOctaves="2" seed="2" result="gren"/>
  <feColorMatrix in="gren" type="matrix" result="grenA"
    values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -0.9 1.25"/>
  <feComposite in="yumusak" in2="grenA" operator="in"/>
</filter>
```
  - Her yıkama: `fill-opacity="0.55"` ile doldur + aynı yolu **koyu kenar** için `fill="none" stroke=<koyu ton> stroke-width="1.5" stroke-opacity="0.45"` ile tekrar; ikisi aynı `<g filter="url(#sulu)">` içinde.
  - Glaze: saydam katmanları üst üste bindir; renderer destekliyorsa `style="mix-blend-mode:multiply"`, yoksa `fill-opacity` 0.35–0.5.
  - Her yıkamaya farklı `seed` ver; aynı seed tüm lekeleri aynı biçimde büker.
  - Islak-üstüne-ıslak: iki rengi aynı şekil içinde `linearGradient` ile geçişle, üstüne `sulu` filtresi.

## B8. Yağlıboya ve impasto

- **Köken:** 15. yy Flaman ressamları (van Eyck) ile yaygınlaştı; Rembrandt'ın kalın ışıkları, Van Gogh'un yoğun impastosu. Opak ve yavaş kuruduğu için katmanlama, harmanlama ve kalın doku mümkündür.
- **Görsel imza:** Opak katmanlar; koyudan açığa çalışma (en açıklar en kalın); formu takip eden görünür fırça izleri; impastoda boyanın kabartısı ve küçük gölgesi; klasik yağlıboyada yumuşak geçişler ve sıcak altboya.
- **Palet:** fildişi siyah `#262322`, yanık umbra `#5a3d2b`, okr `#c99b4c`, kadmiyum kırmızı `#b5352b`, Napoli sarısı `#f0d58c`, ultramarin `#2f4a8a`, toprak yeşili `#6b7a52`, kurşun beyazı `#f5f2ea`. Van Gogh tarzı: krom sarı `#f2c230`, kobalt `#2a4ea0`, veronez yeşili `#3fa27a`.
- **Çizgi:** Kontur yok; kenarları renk alanlarının buluşması kurar.
- **Gölgeleme:** Tam ton aralığı; ince, saydam koyular + kalın, opak açıklar; chiaroscuro.
- **Kompozisyon:** Klasik piramit/diyagonal; ışıkla odak.
- **SVG'de:**
  - **Fırça darbesi üreteci:** Python ile binlerce kısa, yuvarlak uçlu, hafif kıvrık darbe; renk bölgenin temel renginden ±HSL sapma; yön form akışına göre (küre için teğet, gökyüzü için yatay/girdap).

```python
def brush_strokes(region_fn, base_hex, n, angle_fn, L=(10, 22), w=(3, 6)):
    out = []
    for _ in range(n):
        x, y = region_fn()                               # bölge içinde rastgele nokta
        a = angle_fn(x, y) + random.gauss(0, 0.2)
        l, ww = random.uniform(*L), random.uniform(*w)
        c = shade(base_hex, dv=random.uniform(-0.08, 0.08), dh=random.uniform(-0.02, 0.02), ds=0)
        dx, dy = math.cos(a)*l/2, math.sin(a)*l/2
        b = random.uniform(-0.35, 0.35)                  # kavis
        qx, qy = x - dy*b, y + dx*b
        out.append(f'<path d="M{x-dx:.1f},{y-dy:.1f} Q{qx:.1f},{qy:.1f} {x+dx:.1f},{y+dy:.1f}" '
                   f'stroke="{c}" stroke-width="{ww:.1f}" stroke-linecap="round" fill="none"/>')
    return out
```
  - **Impasto kabartısı:**
```xml
<filter id="impasto" x="-5%" y="-5%" width="110%" height="110%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="1.2" result="h"/>
  <feSpecularLighting in="h" surfaceScale="4" specularConstant="0.7" specularExponent="16"
                      lighting-color="#ffffff" result="sp">
    <feDistantLight azimuth="225" elevation="40"/></feSpecularLighting>
  <feComposite in="sp" in2="SourceAlpha" operator="in" result="sp2"/>
  <feComposite in="SourceGraphic" in2="sp2" operator="arithmetic" k1="0" k2="1" k3="0.5" k4="0"/>
</filter>
```
  - Kabartı yalnızca alfa kenarlarında oluşur: darbeleri tek dev gruba değil, **katmanlara** (her biri 50–200 darbe, kendi filtresiyle) böl; yoksa üst üste binen darbeler tek düz alfa kütlesine döner.
  - Tuval dokusu: `feTurbulence baseFrequency="0.35"` + `feDiffuseLighting`, %10–15 opaklık.

## B9. Empresyonizm

- **Köken:** 1870'ler Fransa: Monet, Renoir, Pissarro, Sisley, Morisot. Açık havada anlık ışığı yakalama; adını Monet'nin *Impression, soleil levant* tablosundan alır.
- **Görsel imza:** Kısa, ayrı, görünür darbeler ("kırık renk"), karışmamış saf renkler yan yana; **renkli gölgeler** — gölgede gri/siyah yerine, yakındaki ışıklı alanın baskın renginin tamamlayıcısı (çoğunlukla mavi-mor); siyah yasağı (Manet istisna); günün saati ve hava belirleyici; detay yerine genel ışık izlenimi.
- **Palet:** kobalt `#3b5ba5`, ultramarin-mor `#6e5ba7`, viridyan `#2e8b6e`, kadmiyum sarı `#f2c230`, kadmiyum turuncu `#e8873a`, alizarin `#b23a48`, açık gök `#a9c6e8`, krem-beyaz `#f7f1e1`. **Siyah yok**; en koyu ton koyu mor-mavi `#2c2f5a`.
- **Çizgi:** Yok.
- **Gölgeleme:** Değer farkı küçük, sıcaklık farkı büyük: ışık sıcak sarı-turuncu, gölge soğuk mor-mavi.
- **Kompozisyon:** Gündelik anlar, fotoğraf gibi kırpma, su yansımaları.
- **SVG'de:** B8'deki `brush_strokes`, ama darbeler daha kısa (6–14 px) ve renk seçimi **üç aileden**: bölge başına %70 ana renk varyasyonu, %20 komşu renk, %10 tamamlayıcı. Önce düz bir alt renk (boşluk kalmasın), sonra 3 darbe katmanı (büyük → küçük). Su yansıması: darbeleri y ekseninde aynala, yatayda uzat, `opacity="0.7"`, arasına yatay açık çizgiler.

## B10. Puantilizm (Neo-empresyonizm, divizyonizm)

- **Köken:** Georges Seurat ve Paul Signac, 1880'ler; Chevreul'ün eşzamanlı kontrast teorisine (1839) dayanır. Signac "divizyonizm" terimini tercih etmiş, "puantilizm"in eşanlamlı kullanılmasını reddetmiştir. Manifesto eseri: *La Grande Jatte*.
- **Görsel imza:** Saf renkli küçük noktalar yan yana, karışım izleyicinin gözünde (optik karışım beyaza doğru gider → daha parlak); tamamlayıcı noktalar titreşim verir; durağan, heykelsi, profil figürler; sıklıkla noktalı bordür.
- **Palet:** kırmızı `#e63b2e`, turuncu `#ff8c42`, sarı `#f5c518`, yeşil `#27ae60`, mavi `#2e86c1`, mor `#8e44ad`, beyaz `#fbf7ee`. Her bölge 2–4 rengin oransal karışımı.
- **Çizgi:** Yok; konturlar nokta yoğunluğu ve renk değişimiyle.
- **Gölgeleme:** Gölgede soğuk ve tamamlayıcı nokta oranı artar.
- **Kompozisyon:** Yatay-dikey düzen, sakin ritim.
- **SVG'de:**
```python
def pointillize(sample, W, H, step=7, r=(2.2, 3.4)):
    """sample(x, y) -> [(hex, agirlik), ...]  o noktadaki renk tarifi"""
    out = []
    for gy in range(0, H, step):
        for gx in range(0, W, step):
            x, y = gx + random.uniform(-2.5, 2.5), gy + random.uniform(-2.5, 2.5)
            cols, ws = zip(*sample(x, y))
            c = random.choices(cols, weights=ws)[0]
            out.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{random.uniform(*r):.1f}" fill="{c}"/>')
    return out
```
  1000×700 için `step=7` ≈ 14 000 daire: dosya büyür ama render sorunsuz. Önce açık bir zemin rengi koy ki aralar beyaz delik olmasın. `sample` fonksiyonunu bölge maskeleriyle (ör. `y < horizon` → gök tarifi) yaz.

## B11. Kübizm

- **Köken:** Picasso ve Braque, ~1907–1914, Cézanne'dan yola çıkarak. **Analitik kübizm** (~1910–12): nesneyi bakış açısı bakış açısı parçalayan, katmanlı, açılı düzlemler; kahve-gri sınırlı palet. **Sentetik kübizm** (~1912–14): daha basit, düz, renkli şekiller; gazete ve desenli kâğıtla kolaj; okunabilir nesneler.
- **Görsel imza:** Fasetler; aynı yüzde profil ve cephe; derinliğin yüzeye ezilmesi; gitar, şişe, keman, nota kâğıdı, harf parçaları; "passage" (fasetin bir kenarının zemine karışması).
- **Palet (analitik):** `#3e3a33`, `#6b5b45`, `#8a7f6a`, `#a08c6a`, `#c9b99a`, `#e3d8bf`. **Sentetik ek:** `#c8553d`, `#2f5d8a`, `#e0c34a`, `#3f6b4a`, gazete `#e9e3d3`.
- **Çizgi:** Kısa düz çizgiler ve açılar; yer yer kalın, tamamlanmamış kontur parçaları.
- **Gölgeleme:** Her fasette küçük gradyan; ışık yönü kasıtlı tutarsız.
- **Kompozisyon:** Merkezde yoğun, kenara doğru seyrelen faset kümesi.
- **SVG'de:** Nesne siluetini poligon olarak tanımla; rastgele 8–15 doğruyla böl; her parçaya palette komşu iki ton arası rastgele açılı `linearGradient`; bazı parçaları 5–15 px kaydır/döndür; bazı kenarları stroke'suz bırak (passage). Sentetik için gazete dokusu = gri kısa çizgilerden `<pattern>` + düz renkli büyük kesik kâğıt şekilleri (B27 gölgesiyle).

```python
def split_poly(poly, p, n):
    """poly'yi p'den geçen, n normalli doğruyla ikiye böl."""
    side = lambda q: (q[0]-p[0])*n[0] + (q[1]-p[1])*n[1]
    A, B = [], []
    for i in range(len(poly)):
        a, b = poly[i], poly[(i+1) % len(poly)]
        sa, sb = side(a), side(b)
        (A if sa >= 0 else B).append(a)
        if sa * sb < 0:
            t = sa / (sa - sb); q = (a[0]+(b[0]-a[0])*t, a[1]+(b[1]-a[1])*t)
            A.append(q); B.append(q)
    return [x for x in (A, B) if len(x) >= 3]
```

## B12. Art Nouveau

- **Köken:** ~1890–1910, Avrupa çapında (Jugendstil, Secession). Alfons Mucha'nın afişleri, Aubrey Beardsley, Hector Guimard, Victor Horta. Japon baskılarından ve Haeckel'in deniz canlısı/bitki çizimlerinden beslenir.
- **Görsel imza:** **Kamçı çizgisi:** bitki sapı veya saç teli gibi, hız kazanıp kendi üstüne kıvrılan uzun asimetrik eğri; çiçekler, sarmaşıklar, tavus tüyleri; uzun saçlı idealize kadın figürleri; başın arkasında hale/daire (Mucha); dekoratif çerçeve ve el yazısı tadında tipografi; saç ve drapeler tek uzun eğri, sağlam koyu kontur içinde.
- **Palet:** kontur `#3b2f2a`, adaçayı `#9caf88`, okr `#c9a44c`, tozlu gül `#d7a1a0`, zeytin `#6b7043`, tavus mavisi `#2e6f73`, altın `#c8a24a`, krem `#f1e7d0`.
- **Çizgi:** Akışkan, **değişken kalınlık** (dış kontur kalın, iç detay ince).
- **Gölgeleme:** Minimal; düz alanlar, yüzde hafif ton.
- **Kompozisyon:** Dikey uzun format, merkezde figür, figürü saran hale/kemer, alt ve üstte yazı bantları, kenarlarda bitkisel bordür; simetrik çerçeve + asimetrik figür.
- **SVG'de:**
  - Kamçı çizgisi: 3–4 kontrol noktalı kübik Bézier; son segmentte ani geri dönüş (son kontrol noktası geriye). Kalınlık için `tapered_stroke` (C4).
  - Hale: `circle` + iç içe ince halkalar + halkada tekrar eden motif (`<use transform="rotate(i*360/n cx cy)">`).
  - Saç: 10–20 paralel kamçı eğrisi, her biri birkaç px kaydırılmış, uçları spiral.
  - Konturu dolgulardan sonra en üstte çiz.

## B13. Art Deco

- **Köken:** Adını 1925 Paris Uluslararası Dekoratif Sanatlar Sergisi'nden alır; 1920–30'lar. Makine çağı, lüks, hız. A. M. Cassandre'nin afişleri (*Normandie*, 1935) grafik kimliğini belirledi; kübizm, Art Nouveau ve sürrealizmden beslendi.
- **Görsel imza:** Geometri ve simetri; güneş ışınları, zikzak, istiflenmiş şevronlar, basamaklı (ziggurat) formlar, yelpazeler, tekrar eden üçgenler; paralel ince "hız çizgileri"; aerodinamik biçimler; metalik altın/krom; yüksek kontrast; uzun, eşit kalınlıklı geometrik büyük harfler.
- **Palet:** siyah `#111111`, altın `#c9a227`, açık altın `#f3d98b`, fildişi `#f2ead3`, zümrüt `#1f5e4e`, koyu petrol `#0f4c5c`, mercan `#e07a5f`, gümüş `#bfc5cc`.
- **Çizgi:** Cetvel-pergel keskinliği, eşit kalınlık; dekorda ince altın çizgiler.
- **Gölgeleme:** Düz alanlar + metalik gradyanlar; Cassandre tarzında yumuşak havabrush geçişleri.
- **Kompozisyon:** Merkezî simetri, güçlü dikeyler, alçak bakış açısıyla anıtsal nesneler (gemi, tren, gökdelen), ışınsal yayılım.
- **SVG'de:**
```xml
<linearGradient id="altin" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#8c6a1c"/><stop offset="0.35" stop-color="#f3d98b"/>
  <stop offset="0.5" stop-color="#b8902f"/><stop offset="0.7" stop-color="#fff1b8"/>
  <stop offset="1" stop-color="#8c6a1c"/></linearGradient>
```
```python
def sunburst(cx, cy, R, n=24, c1='#c9a227', c2='#111111'):
    s = []
    for i in range(n):
        a0, a1 = 2*math.pi*i/n, 2*math.pi*(i+1)/n
        s.append(f'<path d="M{cx},{cy} L{cx+R*math.cos(a0):.1f},{cy+R*math.sin(a0):.1f} '
                 f'L{cx+R*math.cos(a1):.1f},{cy+R*math.sin(a1):.1f}Z" fill="{c1 if i % 2 else c2}"/>')
    return s
```
  - Metalik görünüm için keskin durak geçişleri (açık–koyu–açık) şart; yumuşak iki durak "plastik" görünür.
  - Basamaklı form: daralan `rect` dizisi; şevron: `polyline` + `stroke-linejoin="miter"`.

## B14. Bauhaus / geometrik modernizm

- **Köken:** Bauhaus okulu (Weimar 1919, Dessau 1925, Berlin; 1933'te kapandı); güzel sanat ile işlevsel tasarımı birleştirme. Kandinsky'nin 1923 anketi: üçgen = sarı, kare = kırmızı, daire = mavi (kişisel, çağrışımsal bir teori; evrensel kural değil). Klee, Moholy-Nagy, Herbert Bayer.
- **Görsel imza:** Temel geometrik formlar (daire, kare, üçgen, yarım ve çeyrek daire); ana renkler + siyah-beyaz; asimetrik ama dengeli yerleşim; ızgara; sans-serif tipografi; süs yok; örtüşen şekiller.
- **Palet:** kırmızı `#d62828`, sarı `#f4c20d`, mavi `#1d4e89`, siyah `#111111`, gri `#8d8d8d`, kırık beyaz `#f2efe6`.
- **Çizgi:** Kalın siyah yapısal çubuklar veya hiç kontur.
- **Gölgeleme:** Yok.
- **Kompozisyon:** Görünmez ızgara (ör. 12 sütun), büyük-küçük kontrastı, diyagonal veya ortogonal eksen, bol beyaz alan.
- **SVG'de:** Doğrudan primitifler: `circle`, `rect`, `polygon`; yarım daire `d="M x,y A r,r 0 0 1 x+2r,y Z"`. Tüm koordinatları Python'da ızgaraya yasla (`round(x/g)*g`). Örtüşme: `mix-blend-mode:multiply` (destek yoksa kesişimi `clipPath` ile ayrıca koyu renkle çiz). Tipografi: `font-family="Helvetica, Arial, sans-serif" font-weight="700"`, büyük harf.

## B15. Pop art

- **Köken:** 1950'ler İngiltere, 1960'lar ABD: Lichtenstein, Warhol, Hamilton. Tüketim kültürü, çizgi roman ve reklam imgeleri. Lichtenstein, Benjamin Day'in 1879'da geliştirdiği baskı rasteri **Ben-Day noktalarını** elle/şablonla büyüterek taklit etti.
- **Görsel imza:** Kalın siyah konturlar; az karışımlı düz ana renkler; Ben-Day noktalı ten ve gölge alanları; konuşma balonları; yakın plan dramatik yüzler; Warhol'da ızgarada farklı renklerde tekrar ve ipek baskı kaymaları.
- **Palet:** siyah `#111111`, kırmızı `#e4252c`, sarı `#ffd400`, mavi `#0072bc`, pembe nokta `#f7a1a1`, beyaz `#ffffff`. Warhol varyantı: `#ff4fa3`, `#00c2d1`, `#ffe600`, `#ff7a00`.
- **Çizgi:** Kalın (4–8 px @1000), siyah, uçları sivrilen.
- **Gölgeleme:** Nokta rasteri veya düz "spot black"; gradyan yok.
- **Kompozisyon:** Sıkı kırpma, yüz kadrajı doldurur, diyagonal; metin balonu kompozisyonun parçası.
- **SVG'de:**
```xml
<pattern id="benday" width="12" height="12" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <rect width="12" height="12" fill="#ffffff"/>
  <circle cx="6" cy="6" r="3.2" fill="#f7a1a1"/></pattern>
```
  - Ton = nokta yarıçapı: 3 ton için 3 pattern (r = 1.8 / 3.2 / 4.6). Geçişli raster gerekiyorsa Python ile ızgarada her noktanın yarıçapını konuma göre hesapla (halftone).
  - Konuşma balonu: `ellipse` + kuyruk `path`, kalın siyah stroke, kalın büyük harf.
  - Warhol ızgarası: `<symbol>` içinde `fill="currentColor"`, her `<use style="color:#ff4fa3">` farklı renk.

## B16. Çizgi roman / bande dessinée (ligne claire)

- **Köken:** ABD çizgi romanı (1930'lardan; kalem + mürekkep + düz renk, Jack Kirby dinamizmi) ve Fransız-Belçika bande dessinée. **Ligne claire** (net çizgi): Hergé'nin *Tenten*'de geliştirdiği, adını Joost Swarte'ın 1977'de koyduğu üslup; Brüksel okulu (E. P. Jacobs, Bob de Moor, Jacques Martin); 1980'lerde Yves Chaland. Doğu Asya baskı ve hat sanatından da etkilenmiştir.
- **Görsel imza (ligne claire):** **Tek kalınlıkta**, sürekli siyah kontur (figür ve arka plan aynı ağırlıkta); düz renk blokları; çok az gölge, tarama yok; karikatürize yüzler + gerçekçi, detaylı arka planlar; okunaklılık her şeyin üstünde.
- **Görsel imza (Amerikan):** Değişken çizgi kalınlığı, büyük "spot black" kütleleri, tarama/çapraz tarama, dinamik perspektif ve kısaltmalar, hız çizgileri.
- **Palet (ligne claire):** kontur `#1a1a1a`, mavi `#2e6db4`, gök `#a9d3ee`, kırmızı `#d23c2f`, bej `#f1d7a6`, yeşil `#6fa35a`, sarı `#f2c94c`, ten `#f6cfa8`. **Amerikan klasik:** `#1a1a1a`, `#d7262e`, `#1f5fae`, `#f7d117`, `#3a9a4a`, `#f2b8a0`.
- **Çizgi:** Ligne claire 2–2.5 px sabit, `stroke-linejoin="round"`; Amerikan 1–6 px değişken.
- **Gölgeleme:** Ligne claire: yok veya tek düz gölge tonu; Amerikan: spot black + tarama + düz gölge rengi.
- **Kompozisyon:** Panel düzeni; panel arası boşluk (gutter) 10–20 px; okuma soldan sağa, yukarıdan aşağı (manga sağdan sola); her panelde tek eylem; açılış paneli geniş "establishing shot".
- **SVG'de:**
  - Ligne claire: tüm şekillere aynı `stroke-width`; dolgu ve kontur tek geçişte; gölge eklenecekse yalnızca düşen gölgeler, düz koyu tonla.
  - Amerikan: kontur için `tapered_stroke` dolu şekiller; spot black'ler ayrı siyah şekiller; tarama için B22 desenleri.
  - Paneller: her panel `<g clip-path="url(#panelN)">` + 3 px siyah `rect` çerçeve.
  - Onomatope: kalın harf, ofsetli kontur (C5), hafif `rotate`.

## B17. Manga / anime cel shading

- **Köken:** Selüloit (cel) animasyonu: karakterler saydam asetat üzerine düz renklerle boyanırdı; gölge de ayrı bir düz renkti. Manga siyah-beyaz baskıda screentone (hazır nokta/çizgi rasteri) kullanır. Bugünkü dijital anime illüstrasyonu bu iki geleneğin birleşimidir.
- **Görsel imza:** İnce temiz lineart; büyük, detaylı, parlak gözler (iris gradyanı + 2 beyaz parıltı); küçük burun (çoğu zaman tek çizgi/gölge), küçük ağız; saç büyük kütleler hâlinde sivri tutamlar; **sert kenarlı gölgeler** (ışık–orta ton–gölge arasında yumuşak geçiş yok); saçta "melek halkası" parlama bandı; gökyüzü ve arka plan daha ressamca, karakter düz.
- **Palet:** lineart `#2b2233` (saf siyah yerine koyu mor-kahve), ten `#fbe3d3`, ten gölgesi `#e8b4a6` (pembeye kaydırılmış), ikinci gölge `#d4928a`, saç `#3a4a7a`, saç gölgesi `#26305a`, saç parlaması `#8fa3d9`, göz `#4f8fd6`, gök `#6ec1f0`, bulut `#ffffff`.
- **Çizgi:** Dış kontur 2–3 px, iç detay 1–1.5 px; çizgi ucu incelir. Saç uçlarında ve kıyafet kıvrımlarında çizgi kırılır. Bazı stillerde lineart, bölgenin koyu tonuyla renklendirilir ("renkli lineart").
- **Gölgeleme:** **1–2 sert gölge tonu.** Gölge rengini sadece koyulaştırma: hue'yu komşu renge kaydır, doygunluğu artır, değeri düşür (ten → pembe-turuncu, mavi saç → mor-lacivert). Göz üstü (kaş/kirpik altı), çene altı, boyun ve saçın alnı gölgelediği bant neredeyse her zaman gölgededir.
- **Kompozisyon:** Karakter odaklı, sıklıkla alçak açı, rüzgârda saç/kumaş, arka planda parlak gök ve büyük kümülüs bulutları; aksiyonda hız çizgileri.
- **SVG'de:**
  - **clip-path gölgeleme (C6):** Önce temel şekil (ör. yüz), sonra gölge şekli **aynı yüz yolu ile kırpılmış** olarak — gölge kenarı ne kadar serbest çizilirse çizilsin taşmaz.
```xml
<clipPath id="yuzClip"><path id="yuz" d="M..."/></clipPath>
<use href="#yuz" fill="#fbe3d3"/>
<g clip-path="url(#yuzClip)">
  <path d="M... (sağ yanak + çene altı gölge şekli)" fill="#e8b4a6"/>
  <path d="M... (saçın alına düşen gölgesi, sivri dişli)" fill="#e8b4a6"/>
</g>
<use href="#yuz" fill="none" stroke="#2b2233" stroke-width="2.5"/>
```
  - Göz: `ellipse` iris + `linearGradient` (üst koyu → alt açık) + göz bebeği + 2 beyaz `ellipse` parıltı (biri büyük, biri küçük, ışık yönünde) + üst kirpik kalın siyah yay.
  - Saç parlaması: saç kütlesine kırpılmış, zikzak kenarlı açık bant.
  - Sert kenarı korumak için gölgelerde `filter` kullanma.

## B18. Flat vector / kurumsal illüstrasyon (Corporate Memphis dahil)

- **Köken:** Vektör yazılımlarının yaygınlaşması ve yüzyıl ortası modern illüstrasyona nostalji; 2017'de Facebook'un BUCK ile geliştirdiği *Alegria* sistemiyle "Corporate Memphis" olarak teknoloji şirketlerine yayıldı (adını 1980'lerin Memphis Group'undan alır). Daha geniş "flat design" ise 2010'ların UI tasarımıyla (iOS 7, Material) yaygınlaştı.
- **Görsel imza:** Düz renk alanları, geometrik öğeler; kontur yok veya çok az; basit gradyan ya da hiç; Corporate Memphis'te orantısız uzun kollar-bacaklar, küçük başlar, ifadesiz yüzler, gerçek dışı ten renkleri (mavi, mor), canlı paletler; bitkiler, bloblar, noktalı/dalgalı dekoratif şekiller; bol beyaz alan.
- **Palet:** koyu `#2f2e41`, ikincil koyu `#3f3d56`, mor `#6c63ff`, pembe `#ff6584`, sarı `#f9a826`, turkuaz `#00bfa6`, açık gri `#e6e6e6`, zemin `#ffffff`.
- **Çizgi:** Yok (şekil kenarları renk değişimiyle) veya 2 px tek renk.
- **Gölgeleme:** Tek bir koyu ton şekli (sert kenar) veya yarı saydam siyah (`opacity 0.1–0.2`); düşen gölge = basık elips.
- **Kompozisyon:** Merkezde bir "sahne" (karakter + nesne + bitki), etrafında blob arka plan, tamamen boş kenarlar; izometrik varyantı da yaygındır.
- **SVG'de:**
  - Tamamen primitifler + basit `path`; her şey 8 px ızgaraya yaslı.
  - Blob arka plan: daire etrafında 6–8 nokta, yarıçapı ±%20 rastgele, Catmull-Rom ile kapalı yumuşak eğri (C4).
  - Gölge: aynı şeklin yarısını kaplayan koyu ton, şekle `clipPath` ile kırpılmış.
  - Figür: baş daire, gövde yamuk, uzuvlar kalın `stroke-linecap="round"` çizgiler — "uzun bacak" etkisi için bacak uzunluğu ≈ 4–5 baş.

## B19. İzometrik illüstrasyon

- **Köken:** Teknik çizim ve mimari aksonometriden; 1980'ler–90'lar video oyunlarında (piksel 2:1 dimetrik) popülerleşti; bugün SaaS ve infografiklerde yaygın.
- **Görsel imza:** Kaçış noktası yok; paralel çizgiler paralel kalır; tüm nesneler aynı ölçekte; küp tabanlı modüler sahneler ("diorama", kesit oda, şehir bloğu); her yüz için sabit üç ton (üst en açık).
- **Palet (tek renk ailesi, üç yüz):** üst `#8ecae6`, sol `#5fa8d3`, sağ `#3c7ea6`; vurgu `#ffb703` / `#fb8500`; zemin `#eef4f8`; kontur (varsa) `#1d3557`.
- **Çizgi:** Genelde yok; varsa ince ve tek renk; iç kenarlar daha açık çizgi.
- **Gölgeleme:** **Yüz başına sabit ton** (ışık sol-üst kabulü: üst açık, sol orta, sağ koyu). Düşen gölge de izometrik ızgaraya oturan paralelkenar.
- **Kompozisyon:** Elmas biçimli zemin plakası, merkezî; öğeler ızgaraya oturur; okuma sol-üstten sağ-alta.
- **SVG'de:**
  - A4'teki üç `matrix` ile yüzleri düz `rect`/`path` olarak çizip yatır, veya Python'da izometrik projeksiyon fonksiyonu kullan:
```python
import math
C, S = math.cos(math.radians(30)), math.sin(math.radians(30))
def iso(x, y, z, ox=500, oy=300, u=40):
    """Dünya (x sağ-ön, y sol-ön, z yukarı) -> ekran."""
    return (ox + (x - y)*C*u, oy + (x + y)*S*u - z*u)
def box(x, y, z, w, d, h, top, left, right):
    P = lambda a, b, c: '%.1f,%.1f' % iso(a, b, c)
    t = f'<polygon points="{P(x,y,z+h)} {P(x+w,y,z+h)} {P(x+w,y+d,z+h)} {P(x,y+d,z+h)}" fill="{top}"/>'
    l = f'<polygon points="{P(x,y+d,z)} {P(x+w,y+d,z)} {P(x+w,y+d,z+h)} {P(x,y+d,z+h)}" fill="{left}"/>'
    r = f'<polygon points="{P(x+w,y,z)} {P(x+w,y+d,z)} {P(x+w,y+d,z+h)} {P(x+w,y,z+h)}" fill="{right}"/>'
    return t + l + r
```
  - **Çizim sırası (painter's algorithm):** Kutuları `x + y + z` toplamına göre küçükten büyüğe sırala (arkadan öne).
  - 2:1 piksel görünümü için `S = 0.5, C = 1.0` kullan (`atan(0.5)` ≈ 26.565°).
  - **Yüz dönüşümleri (gerçek 30° izometri, birim uzunluk korunur)** — A4'teki matrislerin okunur yazımı; içine düz çizilmiş her şey (`rect`, pencere, `<text>`) o yüze yatar:
```xml
<g transform="translate(cx,cy) scale(1.22474 0.70711) rotate(45)"> ... üst yüz ... </g>   <!-- = matrix(0.866 0.5 -0.866 0.5 0 0) -->
<g transform="translate(x,y) skewY(30) scale(0.86603 1)"> ... sol yüz ... </g>          <!-- = matrix(0.866 0.5 0 1 0 0) -->
<g transform="translate(x,y) skewY(-30) scale(0.86603 1)"> ... sağ yüz ... </g>         <!-- = matrix(0.866 -0.5 0 1 0 0) -->
```
    Yüzdeki yazı/levha: `<text>`'i ilgili yüz grubunun içine düz yaz; tabela, pencere ve logo kendiliğinden perspektife girer.
  - **İzometrik ızgara deseni** (birim u = 40): yatay adım `2·u·cos30 = 69.28`, dikey adım `2·u·sin30 = 40`:
```xml
<pattern id="izo" width="69.28" height="40" patternUnits="userSpaceOnUse">
  <path d="M0,20 L34.64,0 L69.28,20 L34.64,40 Z" fill="none" stroke="#c9dbe8" stroke-width="0.8"/></pattern>
```
  - **Düşen gölge:** nesnenin taban çokgenini ışık yönünde (ör. dünya `+x`) kaydırılmış izometrik paralelkenar olarak çiz; `fill` zeminin %15 koyusu, sert kenar (üslupta blur yok).
  - **Filmde izometrik hareket:** dünya eksenleri boyunca d birim ilerleme ekranda şöyle yazılır (`iso()` ile aynı eksenler): dünya `+x` → track `x: +0.866·d, y: +0.5·d`; dünya `+y` → `x: −0.866·d, y: +0.5·d`; yukarı `+z` → `y: −d`. Hareket eden nesnenin çizim sırası (x+y+z) değişiyorsa ön/arka geçişi için `switches` ile iki kopya (arkada/önde) arasında geçiş yap. Kamera izometride zoom yerine pan sever; paralaks kullanma (izometri sonsuz uzaklıktan bakar, tüm katmanlar `1`).

## B20. Piksel art

- **Köken:** 1970–90'lar donanım kısıtları (düşük çözünürlük, 4–256 renk); bugün bilinçli bir estetik tercih. Palet çoğu zaman çizime başlamadan seçilir ve değerine göre sıralı **renk rampaları** hâlinde düzenlenir.
- **Görsel imza:** Görünür kare pikseller; sınırlı palet; elle yerleştirilmiş anti-aliasing; **dithering** (iki rengin dama tahtası deseniyle ara ton taklidi — en çok gökyüzü gibi büyük gradyanlarda; önce rampaya bir ton eklemek yetiyor mu, bak); temiz çizgiler ("jaggies" yok: 1-2-3 gibi düzenli piksel adımları); **seçici kontur (sel-out)**: konturun ışık tarafı daha açık renkte.
- **Palet (PICO-8, 16 renk):** `#000000`, `#1d2b53`, `#7e2553`, `#008751`, `#ab5236`, `#5f574f`, `#c2c3c7`, `#fff1e8`, `#ff004d`, `#ffa300`, `#ffec27`, `#00e436`, `#29adff`, `#83769c`, `#ff77a8`, `#ffccaa`.
- **Çizgi:** 1 piksel; çapraz çizgilerde düzenli adım (1:1, 2:1, 3:1); düzensiz adım ("2-1-3-1") pürüzlü görünür.
- **Gölgeleme:** Rampada 2–4 ton, sert geçiş; **"yastık gölgeleme"den** (gölgenin konturu her yönden eşit takip etmesi, ışık yönünün olmaması) kaçın.
- **Kompozisyon:** Küçük tuval (16×16 ikon, 32×32 karakter, 320×180 sahne), net siluet, karakter boyutu okunurluğu belirler.
- **SVG'de:** Mantıksal ızgarada çiz, `rect` olarak dök, büyütmeyi `viewBox` ile yap:
```python
SPRITE = """
..1111..
.122221.
12233221
12333321
.123321.
..1221..
...11...
"""
PAL = {'1': '#1d2b53', '2': '#29adff', '3': '#c2c3c7'}
rows = [r for r in SPRITE.strip().splitlines()]
rects = [f'<rect x="{x}" y="{y}" width="1" height="1" fill="{PAL[ch]}"/>'
         for y, row in enumerate(rows) for x, ch in enumerate(row) if ch in PAL]
svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {len(rows[0])} {len(rows)}" '
       f'width="{len(rows[0])*40}" height="{len(rows)*40}" shape-rendering="crispEdges">'
       + ''.join(rects) + '</svg>')
```
  - `shape-rendering="crispEdges"` şart; kesirli koordinat kullanma.
  - Aynı renkteki yatay pikselleri tek `rect`'te birleştirerek dosyayı küçült (run-length).
  - Dithering: `if (x + y) % 2 == 0: renk A else renk B`.

## B21. Low-poly

- **Köken:** Erken 3D oyunların (1990'lar) düşük poligon modelleri; 2010'larda illüstrasyon ve duvar kâğıdı estetiği olarak döndü.
- **Görsel imza:** Görünür üçgen fasetler, her üçgen tek düz renk; konuda yoğun küçük üçgenler, arka planda büyük üçgenler; renk geçişleri fasetlerle "basamaklı"; kristal/kâğıt katlama hissi.
- **Palet:** Bir gradyan ailesinden örneklenir; örn. gün batımı `#2b2d42` → `#5c4d7d` → `#b5739d` → `#f2a65a` → `#ffd6a5`; dağ/orman `#1b3a4b` → `#3e6259` → `#7fa37a` → `#d8e2c4`.
- **Çizgi:** Yok (veya ince, üçgen renginden biraz açık kenar).
- **Gölgeleme:** Her üçgenin rengi = taban renk × (ışık · üçgen normali). 2D'de sahte normal için yükseklik fonksiyonu kullan.
- **Kompozisyon:** Basit siluetler (dağ, tilki, kristal), merkezde konu, sade gradyan zemin.
- **SVG'de (bağımlılıksız):** Titreşimli ızgara + her dörtgeni iki üçgene böl; renk = konuma göre gradyan + ışık.
```python
def lowpoly(W, H, cell=60, jitter=0.35, color_at=None, seed=5):
    random.seed(seed)
    nx, ny = W//cell + 2, H//cell + 2
    P = [[(i*cell + random.uniform(-jitter, jitter)*cell*(0 < i < nx-1),
           j*cell + random.uniform(-jitter, jitter)*cell*(0 < j < ny-1))
          for i in range(nx)] for j in range(ny)]
    out = []
    for j in range(ny-1):
        for i in range(nx-1):
            a, b, c, d = P[j][i], P[j][i+1], P[j+1][i+1], P[j+1][i]
            tris = [(a, b, c), (a, c, d)] if (i + j) % 2 else [(a, b, d), (b, c, d)]
            for t in tris:
                cx, cy = sum(p[0] for p in t)/3, sum(p[1] for p in t)/3
                pts = ' '.join('%.1f,%.1f' % p for p in t)
                col = color_at(cx, cy)
                out.append(f'<polygon points="{pts}" fill="{col}" stroke="{col}" stroke-width="0.6"/>')
    return out
```
  - Aynı renkte ince `stroke` üçgenler arası anti-aliasing çatlaklarını (ince beyaz çizgiler) kapatır.
  - Konu için yoğunluğu artır: konu bölgesinde `cell` yarıya iner (ayrı bir ızgara ile o bölgeyi `clipPath` içinde çiz). `scipy` varsa `scipy.spatial.Delaunay` ile gerçek Delaunay üçgenlemesi daha iyi açılar verir.

## B22. Gravür / çizgi işçiliği (hatching, engraving)

- **Köken:** 15. yy Alman bakır gravürü: Schongauer, Dürer (çapraz taramayı mükemmelleştirdiği kabul edilir); Marcantonio'nun düzenli ızgaraları; 16. yy sonu Goltzius ve Haarlem okulunun **şişen çizgi** (swelling line) sistemi. 19. yy kitap illüstrasyonu ve banknot/para gravürü, bugünkü "vintage" etiket ve kartvizit estetiği.
- **Görsel imza:** Ton tamamen çizgi yoğunluğu ve kalınlığıyla; **çizgiler formu sarar** (silindirde yay, kürede kavis); şişen çizgi: iki ucu incelen, ortası kalınlaşan tek hamle; çapraz tarama baklava ağları; noktalama (stipple) yumuşak geçişlerde; kâğıdın beyazı en açık ton.
- **Palet:** mürekkep `#1a1a1a` veya sepya `#3b2a1e`, kâğıt `#f2eee3`; banknot tarzı yeşil `#2f4f3a` veya mavi-siyah `#1f2a44`.
- **Çizgi:** Kontur genelde ana öğe; gölge çizgileri konturla tek bütün; ışık tarafında çizgiler incelip kaybolur.
- **Gölgeleme (ton merdiveni):** 1) boş kâğıt, 2) ince tek yönlü paralel çizgi, 3) kalın tek yönlü, 4) + ikinci yön (çapraz, 30–45° fark — küçük açı farkı moiré yapar, kaçın), 5) + üçüncü yön veya kalın çizgiler arasına noktalar.
- **Kompozisyon:** Klasik; çerçeve içinde vinyet, alt kısımda yazı/künye.
- **SVG'de:**
```xml
<pattern id="t1" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <line x1="0" y1="0" x2="0" y2="6" stroke="#1a1a1a" stroke-width="0.8"/></pattern>
<pattern id="t2" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
  <line x1="0" y1="0" x2="0" y2="6" stroke="#1a1a1a" stroke-width="1.8"/></pattern>
<pattern id="t3" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(-45)">
  <line x1="0" y1="0" x2="0" y2="6" stroke="#1a1a1a" stroke-width="1.4"/></pattern>
<!-- Ton 4: aynı bölgeyi önce t2, sonra t3 ile iki kez doldur -->
```
  - Düz desenler "mekanik" görünür. Daha iyisi: **forma uyan tarama**. Python'da nesne için bir eğri ailesi tanımla (ör. silindirde eksene dik yaylar), her çizgiyi `tapered_stroke` ile kalınlığı yerel tona göre değişen dolu şekil olarak çiz, tüm grubu nesnenin `clipPath`'iyle kırp.
```python
def tone_at(x, y):                 # 0 = beyaz, 1 = siyah ; ör. ışık sol-üstten küre
    dx, dy = (x - cx)/R, (y - cy)/R
    nz = max(0.0, 1 - dx*dx - dy*dy) ** 0.5
    lam = max(0.0, -0.5*dx - 0.5*dy + 0.7*nz)
    return 1 - lam
# Her tarama çizgisini 20 parçaya böl; parça kalınlığı = 0.2 + 2.2 * tone_at(orta nokta)
```
  - Noktalama (stipple): rastgele noktalar, kabul olasılığı = ton (reddetme örneklemesi), `r=0.8`.

## B23. Karakalem / kömür eskiz

- **Köken:** Kömür, mağara resimlerinden beri en eski çizim aracıdır; Rönesans'ta hazırlık çizimi ve kartonlarda kullanıldı. Kurşun kalem (grafit) 16. yy'dan sonra. **Söğüt (vine) kömürü** yumuşak, kolay silinir, eskize uygun; **sıkıştırılmış kömür** çok koyu, zor silinir.
- **Görsel imza:** Görünür kâğıt dokusu (gren); parmak/stump ile yumuşatılmış geçişler; hamur silgiyle çekilmiş ışıklar (çıkarıcı çizim); hızlı, tekrarlı arayış çizgileri (yapı çizgileri bırakılır); kenarlarda kayıp çizgiler; tonlu kâğıtta beyaz tebeşir vurgular.
- **Palet:** kömür `#1e1e1e`, koyu gri `#3c3c3c`, orta `#6e6e6e`, açık `#a8a8a8`, kâğıt `#f5f3ee`; tonlu kâğıt varyantı: kâğıt `#c9bfae`, kömür `#2a2622`, sanguine (kırmızı tebeşir) `#a0522d`, beyaz tebeşir `#f4f1ea`.
- **Çizgi:** Değişken basınç: bükülme noktalarında koyu, düz kısımlarda açık; birden fazla, hafif kaymış çizgi.
- **Gölgeleme:** Paralel tarama (genelde sağ elli çapraz yön) + harmanlanmış alanlar; büyük gölge kütleleri tek ton.
- **Kompozisyon:** Konu kâğıdın ortasında, kenarlara doğru çizim "bitmez" (vinyet), çok boş alan.
- **SVG'de:**
```xml
<filter id="komur" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="1.1" numOctaves="2" seed="9" result="n"/>
  <feColorMatrix in="n" type="matrix" result="gren"
    values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.2 1.55"/>
  <feComposite in="SourceGraphic" in2="gren" operator="in" result="g"/>
  <feGaussianBlur in="g" stdDeviation="0.35"/>
</filter>
<filter id="harman"><feGaussianBlur stdDeviation="4"/></filter>
```
  - Çizgiler: her kontur 2–3 kez, 1–2 px rastgele kaymayla ve farklı opaklıkta (0.35–0.8) çizilir.
  - Harmanlanmış gölge: gölge şekli `filter="url(#harman)"` + `opacity 0.5`, üstüne `komur` filtreli tarama.
  - Silgi ışıkları: koyu alan çiz, sonra `mask` içinde beyaz zemin üzerine siyah "silgi darbeleri" ile delik aç.
  - Tonlu kâğıt: kâğıt rengi orta ton olur; sadece koyuları kömürle, ışıkları beyaz tebeşir (aynı gren filtresi) ile çiz.

## B24. Pastel / mum boya (crayon)

- **Köken:** Kuru pastel 18. yy portrecilerinde (Rosalba Carriera, La Tour), sonra Degas; yağlı pastel 20. yy. Mum boya çocuk resminin ve çocuk kitabı illüstrasyonunun tanıdık dokusu.
- **Görsel imza:** Renkli tonlu kâğıt; kâğıt dokusunun tepelerine tutunan, çukurları boş bırakan kırık darbeler; yan yana, harmanlanmadan veya parmakla harmanlanmış renkler; opak ve parlak vurgular; görünür yönlü taramalar (Degas).
- **Palet:** toz pembe `#f7cac9`, gök mavisi `#92a8d1`, açık sarı `#f6e3a1`, nane `#b5d8a6`, şeftali `#f4b393`, lila `#c3aed6`, koyu vurgu `#4a4e69`; kâğıt `#e8dccb` veya koyu kâğıt `#3d3b4f`.
- **Çizgi:** Kalın, pürüzlü, kırık kenarlı; mum boyada dalgalı titrek kontur.
- **Gölgeleme:** Renk katmanlarıyla (gölgeye tamamlayıcı veya soğuk renk tarama); koyu kâğıtta açıkların yerleştirilmesi.
- **Kompozisyon:** Yumuşak, samimi; çocuk kitabında bol boşluk.
- **SVG'de:**
```xml
<filter id="pastel" x="-5%" y="-5%" width="110%" height="110%">
  <feTurbulence type="fractalNoise" baseFrequency="0.9 0.35" numOctaves="2" seed="4" result="n"/>
  <feColorMatrix in="n" type="matrix" result="m"
    values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 -2.6 1.75"/>
  <feComposite in="SourceGraphic" in2="m" operator="in" result="k"/>
  <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="2" seed="8" result="w"/>
  <feDisplacementMap in="k" in2="w" scale="3" xChannelSelector="R" yChannelSelector="G"/>
</filter>
```
  - Alanı tek dolgu yerine **çok sayıda kalın, paralel, hafif açılı darbe** (`stroke-width 8–14`, `stroke-linecap round`) ile doldur; grubu bölge `clipPath`'iyle kırp ve `pastel` filtresini uygula.
  - Mum boya için `stroke-width` 3–5, darbeler zikzak (ileri-geri tek path), ve kontur hafif titrek (`feDisplacementMap scale="2"`).

## B25. Vitray (stained glass)

- **Köken:** Orta Çağ Gotik katedralleri (Chartres, Sainte-Chapelle); Art Nouveau'da Tiffany; Osmanlı camilerinde alçı içine renkli cam (revzen/kündekâri pencereler) farklı bir gelenektir. Tasarım tam ölçekli "karton" üzerinde yapılır; kurşun çizgiler (lead came) camların kesileceği konturlardır.
- **Görsel imza:** Kalın koyu kurşun çizgilerle bölünmüş, içten ışıyan doygun renkli cam parçaları; kurşun çizgileri gizlenmez, tasarımın parçasıdır; yüz ve el detayları cam üzerine boyanmış koyu "grisaille" çizgileri; cam içinde hafif yoğunluk değişimi, kabarcık, dalgalanma.
- **Palet:** kurşun `#1c1c1c`, yakut `#9b1b30`, kobalt `#1f3a93`, zümrüt `#1e7b4a`, kehribar `#e0a526`, menekşe `#5b3a8c`, gök camı `#7fb3d5`, opal beyaz `#e9e4d8`.
- **Çizgi:** Kurşun 5–10 px (@1000), uniform, `stroke-linejoin="round"`; kurşunlar T ve Y kavşaklarla birleşir, keskin iç köşelerden kaçınılır (cam kırılır).
- **Gölgeleme:** Her camda merkezden kenara doğru hafif koyulaşma (veya tersi, ışık arkadan); figürlerde grisaille tarama.
- **Kompozisyon:** Sivri kemer veya gül pencere (radyal simetri) çerçevesi; merkezde figür, çevrede bordür parçaları; parçalar çok küçük ya da çok ince-uzun olmamalı.
- **SVG'de:**
```xml
<radialGradient id="camKirmizi" cx="0.45" cy="0.4" r="0.7">
  <stop offset="0" stop-color="#d2384f"/><stop offset="0.7" stop-color="#9b1b30"/>
  <stop offset="1" stop-color="#6a0f1f"/></radialGradient>
<filter id="isima" x="-20%" y="-20%" width="140%" height="140%">
  <feGaussianBlur in="SourceGraphic" stdDeviation="6" result="b"/>
  <feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
```
  - Önce tüm cam parçalarını (`gradientUnits` varsayılan `objectBoundingBox` olduğundan her parça kendi gradyanını alır), en son **tüm parçaların konturlarını tek bir kurşun katmanında** (`fill="none" stroke="#1c1c1c" stroke-width="7"`) çiz.
  - Cam dokusu: parçaların üstüne düşük opaklıklı `feTurbulence baseFrequency="0.02"` lekesi.
  - Parçalama: alanı Python'da `split_poly` (B11) ile rastgele kes veya Voronoi kullan; parçaları birbirinden 0 boşlukla bitiştir — kurşun çizgisi zaten dikişi örter.

## B26. Mozaik

- **Köken:** Helenistik ve Roma taban mozaikleri, Bizans duvar mozaikleri (altın zemin), İslam dünyasında Emevî mozaikleri. **Opus tessellatum:** ~4 mm'den büyük, birörnek taşlar, geniş alanlar. **Opus vermiculatum:** ~4 mm ve altı küçük taşlar, "solucan gibi" dalgalı sıralar, konturları ve figür detayını izler. **Andamento:** taş sıralarının akış yönü; düz sıralar sakinlik, dalgalı sıralar enerji verir.
- **Görsel imza:** Küçük, hafif düzensiz kare taşlar (tessera) ve aralarındaki derz; taş sıraları formun konturunu izler (figürün etrafında 1–3 sıra "halo", sonra zemin düz sıralar); taş renkleri sınırlı ama her taşta küçük ton farkı; Bizans'ta altın cam taşların açılı yerleştirilmesiyle ışıltı.
- **Palet (Roma):** terrakota `#b5523b`, okr `#c99a4e`, krem `#e9dfc9`, siyah `#2a2623`, mavi-yeşil cam `#2f6f73`, gri `#8a8580`; Bizans altını `#d4a537`, lacivert `#1e2f6b`; derz `#cfc6b4`.
- **Çizgi:** Kontur, koyu taş sırasıyla.
- **Gölgeleme:** Taş renk kademeleriyle (3–4 ton), keskin basamaklar.
- **Kompozisyon:** Merkezde figürlü panel (emblema), etrafında geometrik bordür (meander, guilloche örgü).
- **SVG'de:**
```python
def tesserae_along(path_pts, offset_steps, size=9, gap=1.5, color_fn=None):
    """path_pts: konturu örnekleyen nokta listesi; her offset için bir sıra taş."""
    out = []
    for k in offset_steps:                     # ör. [0, 1, 2] -> içe doğru 3 sıra
        acc = 0.0
        for (x0, y0), (x1, y1) in zip(path_pts, path_pts[1:]):
            seg = math.dist((x0, y0), (x1, y1)); ang = math.atan2(y1 - y0, x1 - x0)
            nx, ny = -math.sin(ang), math.cos(ang)
            while acc < seg:
                t = acc / seg
                x = x0 + (x1 - x0)*t + nx*k*(size + gap)
                y = y0 + (y1 - y0)*t + ny*k*(size + gap)
                s = size * random.uniform(0.85, 1.1)
                out.append(f'<rect x="{-s/2:.1f}" y="{-s/2:.1f}" width="{s:.1f}" height="{s:.1f}" '
                           f'fill="{color_fn(x, y)}" transform="translate({x:.1f},{y:.1f}) '
                           f'rotate({math.degrees(ang) + random.uniform(-6, 6):.1f})"/>')
                acc += size + gap
            acc -= seg
    return out
```
  - Önce derz rengiyle tüm alanı doldur; figür konturu boyunca `tesserae_along`; kalan zemini düz ızgara (opus tessellatum) ile ama figür maskesinin dışında kalanlar.
  - Her taşa `shade(base, dv=uniform(-0.05,0.05))` ile ton farkı.

## B27. Kâğıt kesme / kolaj

- **Köken:** Çin kâğıt kesme sanatı (jianzhi), Polonya wycinanki, Japon kirie; Matisse'in geç dönem guaj boyalı kesik kâğıtları (papiers découpés); kübistlerin kolajları; Eric Carle'ın boyalı kâğıt kolaj kitapları; günümüzün katmanlı gölge kutusu (shadow box) illüstrasyonları.
- **Görsel imza:** Düz renkli, kenarları kesik/yırtık şekiller; **katmanlar arası küçük düşen gölgeler** (derinlik); kâğıt dokusu, bazen boyalı kâğıt fırça izleri; basitleştirilmiş, organik siluetler; katmanlı versiyonda arkaya doğru açılan renkler.
- **Palet (katmanlı):** `#0d3b66`, `#1f5f8b`, `#faf0ca`, `#f4d35e`, `#ee964b`, `#f95738`; Matisse tarzı: ultramarin `#1d3fbb`, limon `#f5d000`, mercan `#f05a3c`, yeşil `#2f9e5b`, beyaz zemin.
- **Çizgi:** Yok.
- **Gölgeleme:** Her katmanın altında yumuşak, kısa ofsetli düşen gölge; şekil içinde ton yok (Eric Carle tarzında doku var).
- **Kompozisyon:** Katmanlar arka plandan öne (gök → uzak tepe → yakın tepe → figür → ön çimen); her katman bir öncekini kısmen örter; çerçeve kutusu.
- **SVG'de:**
```xml
<filter id="kagitGolge" x="-10%" y="-10%" width="130%" height="130%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="3"/>
  <feOffset dx="2" dy="4" result="g"/>
  <feComponentTransfer in="g" result="g2"><feFuncA type="linear" slope="0.45"/></feComponentTransfer>
  <feMerge><feMergeNode in="g2"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
```
  - Her katman ayrı `<g filter="url(#kagitGolge)">`. Yırtık kenar: yola küçük displacement (`feDisplacementMap scale="4"` yüksek frekans). Kâğıt lifi: C7 dokusu her katmana çok düşük opaklıkla, `clipPath` ile.
  - Eric Carle tarzı boyalı kâğıt: önce şekil içine B8 fırça darbeleri, sonra şekille kırp.
  - **`feDropShadow` ile katmanlı kesik kâğıt (shadow box):** tek primitifli, daha kısa filtre. Derinlik arttıkça gölge büyür; her katman `k` (0 = en arka) için ayrı filtre üret:
```python
def paper_shadow(k):
    return (f'<filter id="kg{k}" x="-15%" y="-15%" width="140%" height="140%" color-interpolation-filters="sRGB">'
            f'<feDropShadow dx="{1+0.8*k:.1f}" dy="{2+1.6*k:.1f}" stdDeviation="{1.5+1.2*k:.1f}" '
            f'flood-color="#2a1d14" flood-opacity="{0.22+0.03*k:.2f}"/></filter>')
```
    Varsayılanlar (1920 genişlik): en arka katman `dy 2, stdDeviation 1.5`, en ön `dy 8–10, stdDeviation 6–7`; gölge rengi saf siyah değil, kâğıdın koyu kahvesi/laciverti; opaklık 0.2–0.4. `color-interpolation-filters="sRGB"` ver (varsayılan linearRGB gölgeyi beklenenden açık gösterir). Ofset yönü tek ışık vektöründen gelir (svg-teknikleri §19.2).
  - **Filmde:** katmanlara paralaks (`0.2, 0.45, 0.7, 1, 1.25`) ve yavaş pan; "pop-up kitap" açılışı için katmanlar arkadan öne 0.12 sn kademeyle `y: +60 → 0`, `easeOutBack`. Gölge filtresi bulunan katmana `blur` verme (film.py filtreyi değiştirir); gölgeyi dış `<g>`'ye, hareketi iç `<g>`'ye koy. Kâğıt "stop-motion" hissi için `stepFps: 12`.

## B28. Çocuk kitabı illüstrasyonu

- **Köken:** 19. yy'da Randolph Caldecott, Walter Crane; 20. yy'da Beatrix Potter (suluboya), Maurice Sendak, Eric Carle; bugün dijital ve karma teknik.
- **Görsel imza:** Yuvarlak, basit, sevimli şekiller; büyük başlar ve gözler (çocuk oranları, A5); yumuşak, sıcak paletler; okunaklı siluetler; doku (suluboya, guaj, mum boya, kâğıt); duygular abartılı ve net; hayvanların insansı davranması; arka planlar sade, metin için boşluklu.
- **Palet:** bal `#f2c57c`, kurabiye `#ddae7e`, adaçayı `#7fb685`, orman `#426a5a`, mercan `#ef6f6c`, gök `#8ecae6`, krem kâğıt `#fcefd9`, kontur (varsa) `#4a3b33`.
- **Çizgi:** Hafif titrek, sıcak koyu kahve, değişken; veya hiç (şekil + doku).
- **Gölgeleme:** Basit; tek gölge tonu veya suluboya glaze; yanaklarda pembe allık daireleri.
- **Kompozisyon:** Çift sayfa (spread) düşünülür: **cilt yerine (gutter) yüz ve önemli öğe koyma**; metin için sakin, düşük kontrastlı alan bırak; karakterin bakış/hareket yönü sayfayı çevirme yönüne (sağa) baksın — sayfa çevirme anı en güçlü "sürpriz" aracıdır; spot illüstrasyonlarda bol beyaz alan.
- **SVG'de:**
  - Karakterler daire/elips/yuvarlatılmış dikdörtgen kombinasyonu (`rx`); 2.5–4 baş oranı.
  - Kontur titrekliği: `feTurbulence baseFrequency="0.03"` + `feDisplacementMap scale="2.5"`.
  - Doku: B7 suluboya veya B24 mum boya filtresi; tüm sahne `rough-paper` (C7) üstünde.
  - Metin alanı: kompozisyonda boş bir dikdörtgen planla (ör. üst 1/4), gerekirse `<text>` ile yer tutucu, `font-family="Georgia, serif"`.

## B29. Sinematik konsept sanat / matte painting

- **Köken:** Sinemada cam üzerine boyanan arka planlar (matte painting, 1900'lerden itibaren); dijital çağda film/oyun konsept sanatı. Amaç: atmosfer, ölçek, ışık ve "dünya"yı tek karede satmak.
- **Görsel imza:** Dramatik ışık (altın saat, ışık huzmeleri, kontra ışık); belirgin atmosfer perspektifi ve sis katmanları; devasa ölçek (küçük insan figürüyle karşılaştırma); geniş sinemaskop format (2.39:1 veya 16:9); sınırlı, sinematik renk derecelendirmesi (teal–turuncu, monokrom + vurgu); ön planda koyu siluet çerçeveleme.
- **Palet (teal–turuncu):** koyu petrol `#0f3b4c`, petrol `#2a6f7f`, sis `#9db8c0`, ışık turuncu `#f2a65a`, sıcak vurgu `#ffe0b5`, siluet `#0a1a22`. Soğuk gece: `#0b1320`, `#1c2e4a`, `#3f5f8a`, ay ışığı `#cfe3ff`, sıcak pencere `#ffb35c`.
- **Çizgi:** Yok; boyalı kütleler, kayıp kenarlar.
- **Gölgeleme:** Tam, ama **planlara göre gruplanmış değerler**: ön plan en koyu (siluet), orta plan orta, arka plan açık ve düşük kontrast; odak (ör. aydınlık kale) en yüksek kontrast.
- **Kompozisyon:** Üç plan (ön–orta–arka) net ayrık; yönlendirici çizgiler (vadi, yol, nehir) odağa; ufuk genelde alçak (ölçek hissi); odak üçler noktasında.
- **SVG'de:**
```python
def ridge(y0, amp, W, seed, octaves=4, step=8):
    random.seed(seed); pts = []
    phases = [random.uniform(0, 6.28) for _ in range(octaves)]
    for x in range(0, W + step, step):
        y = y0 + sum(amp/(2**o) * math.sin(x*0.004*(2**o) + phases[o]) for o in range(octaves))
        pts.append((x, y))
    return 'M0,%d ' % H + ' '.join('L%.1f,%.1f' % p for p in pts) + ' L%d,%d Z' % (W, H)
for k, d in enumerate([0.85, 0.6, 0.35, 0.0]):          # arkadan öne
    svg += f'<path d="{ridge(420 + k*90, 70 - k*8, W, seed=k)}" fill="{at_depth("#22313a", d)}"/>'
    svg += f'<rect x="0" y="{460 + k*90}" width="{W}" height="140" fill="url(#sis)" opacity="0.5"/>'
```
  - Sis şeridi: dikey `linearGradient` (şeffaf → sis rengi → şeffaf) her sırtın eteğinde.
  - Işık huzmeleri: odaktan çıkan ince üçgenler, `linearGradient` ile uca doğru şeffaflaşan, `feGaussianBlur stdDeviation="8"`, `opacity 0.25`.
  - Ölçek figürü: 10–20 px boyunda tek siluet insan; sahneyi anında büyütür.
  - Uzak planlara `feGaussianBlur` 1–2 px (alan derinliği), ön plana asla.

## B30. Siluet ve gölge oyunu (Karagöz)

- **Köken:** Karagöz-Hacivat gölge oyunu 16. yy'dan itibaren Osmanlı'da yaygınlaştı (UNESCO listesinde). Figürler (**tasvir**) deve veya sığır derisinden, cam gibi saydamlaşana dek inceltilerek ("cam deri") yapılır; ~32–40 cm; konturlar ve detaylar çini mürekkebiyle çizilip bitkisel boyalarla boyanır; eklemler iple bağlanır; sopa ile perdeye (ayna) tutulur ve arkadan kandil/lamba ile aydınlatılır. Batı'da siluet portre (18. yy) ve Lotte Reiniger'in kesik kâğıt animasyonları ayrı bir siluet geleneğidir.
- **Görsel imza (Karagöz):** Beyaz-krem perde üzerinde **renkli saydam** figürler; koyu kontur ve delikli (zımbalı) süslemeler ışık geçirir; profilden görünen figürler, iri tek göz; eklem noktalarında (kol, bel, diz) görünür pim; perdenin ortası sıcak ışıkla parlak, kenarları kararır; "göstermelik" (perde açılış süsü) motifleri.
- **Görsel imza (siluet):** Tek düz koyu değer; okunurluk yalnızca dış hatla; arkadan aydınlık gök gradyanı; kenar ışığı.
- **Palet (Karagöz):** kontur `#3b2a1e`, kırmızı `#c8402f`, yeşil `#2f6e4a`, mavi `#2b4c8c`, sarı `#e3b23c`, mor `#6a3d7a`, perde merkezi `#f7e3b0`, perde kenarı `#c9a66b`. **Siluet:** `#141414` + gök `#f3a65a` → `#7b4b94`.
- **Çizgi:** Karagöz: kalın koyu kontur (deri kesim çizgisi), iç detay ince. Siluet: çizgi yok.
- **Gölgeleme:** Yok; ışık perdeden geçer. Figür kenarında hafif yayılma (perdede bulanıklık).
- **Kompozisyon:** Perde dikdörtgeni, figürler profil ve karşı karşıya, alt kenara yakın (sopa aşağıda); büyük boşluk.
- **SVG'de:**
```xml
<radialGradient id="perde" cx="0.5" cy="0.45" r="0.65">
  <stop offset="0" stop-color="#f7e3b0"/><stop offset="0.7" stop-color="#e6c88a"/>
  <stop offset="1" stop-color="#c9a66b"/></radialGradient>
<filter id="perdeYayilma"><feGaussianBlur stdDeviation="0.7"/></filter>
```
  - Figür parçaları (baş-gövde, kol, bacaklar) ayrı `<g transform="rotate(a, pimX, pimY)">`; pim = küçük koyu daire.
  - Renkli alanlar `fill-opacity="0.8"` (perde ışığı geçsin); kontur `stroke-width 3`.
  - **Delikli süsleme:** figür içinde perde renginde küçük daireler/yarım aylar dizisi (Python döngüsü) — "ışık geçiren delik".
  - Tüm figür grubuna `perdeYayilma`; en üste perde kenarlarını karartan vinyet (`radialGradient` şeffaf → `#3b2a1e` %60).
  - Siluet tarzında: tek renk dolgu + C5 hilesinin tersi — arkaya aynı şeklin `feMorphology dilate` + blur'lu açık sürümü (kenar ışığı).

## B31. Retro afiş / propaganda afişi

- **Köken:** Üç ana kol: **Rus Konstrüktivizmi** (1917–1930'lar; Rodchenko, El Lissitzky — *Kızıl Kama ile Beyazları Yen*, 1919: beyaz daireyi delen kırmızı üçgen; Klutsis ile siyasi fotomontaj), **WPA afişleri** (ABD 1930'lar; 1938–41 Ulusal Park ipek baskı afişleri; her renk ayrı şablon), **seyahat ve savaş afişleri** (1920–50'ler; kalın tipografi, idealize figürler).
- **Görsel imza:** Az sayıda düz renk (ipek baskıda genelde 4–9 renk, harmanlama yok); güçlü diyagonaller ve geometrik bloklar (konstrüktivist); alçak açıdan kahramanlaştırılmış figürler; manzaranın gök-ufuk-ön plan katmanlarına sadeleştirilmesi (WPA); büyük, geometrik, sans-serif başlık; kâğıt grenı ve baskı kayması.
- **Palet (konstrüktivist):** kırmızı `#d7261e`, siyah `#111111`, krem `#ede3d0`, gri `#8a8a85`. **WPA:** lacivert `#2f4858`, mavi `#33658a`, açık mavi `#86bbd8`, hardal `#f6ae2d`, turuncu `#f26419`, krem `#f4ecd8`.
- **Çizgi:** Yok veya kalın düz kenarlar; WPA'da renk alanları arası keskin sınır.
- **Gölgeleme:** Düz ton blokları (her gölge ayrı bir renk/şablon); gölge genelde tek ton.
- **Kompozisyon:** Konstrüktivist: diyagonal eksen, kırmızı kama/çubuklar, metin blokları açılı; WPA: büyük ön plan siluet (ağaç, kaya) + orta plan konu + açık gök, altta başlık bandı.
- **SVG'de:**
  - Palet 4–6 renkle sınırla; her renk bir "şablon" grubu (`<g id="sablon-kirmizi">`) — gerçek ipek baskı gibi düşün.
  - Baskı kayması: her şablon grubunu ±1.5 px rastgele kaydır.
  - Gren: tüm afişin üstüne `feTurbulence baseFrequency="0.9"` → `feColorMatrix` ile seyrek koyu noktalar, `opacity 0.15`.
  - Diyagonal tipografi: `<text transform="rotate(-12 x y)" font-family="Futura, 'Century Gothic', Arial, sans-serif" font-weight="800" letter-spacing="2">`.
  - Posterleştirme kontrolü: fotoğrafik bir ara katmanı sınırlı renge indirmek için `feComponentTransfer` + `type="discrete"`:
```xml
<filter id="poster"><feComponentTransfer>
  <feFuncR type="discrete" tableValues="0.07 0.55 0.93"/>
  <feFuncG type="discrete" tableValues="0.07 0.4 0.9"/>
  <feFuncB type="discrete" tableValues="0.07 0.35 0.85"/></feComponentTransfer></filter>
```

## B32. Vaporwave / synthwave

- **Köken:** **Synthwave/outrun:** 1980'ler film, arcade ve VHS estetiğine 2000'ler sonu nostaljisi (neon, gün batımı, ızgara zemin, spor araba). **Vaporwave:** 2010'ların internet müziği ve estetiği; 80–90'lar alışveriş merkezi kültürü, Yunan-Roma heykelleri, palmiyeler, pastel pembe-camgöbeği, eski bilgisayar arayüzleri, erken 3D modeller, glitch.
- **Görsel imza (synthwave):** Ufka uzanan perspektif ızgara zemin; yatay şeritlerle kesilmiş dev gün batımı güneşi; neon ışıltılı çizgiler; mor-lacivert gece göğü ve yıldızlar; krom yazılar; tel kafes dağlar.
- **Görsel imza (vaporwave):** Pastel pembe/camgöbeği/mor; mermer büst, palmiye, damalı zemin; Windows 9x pencereleri; Japonca katakana; VHS tarama çizgileri ve renk kanal kayması.
- **Palet (synthwave):** gece `#050014`, mor `#3a1c71`, magenta `#ff007c`, turuncu `#ff9f1c`, camgöbeği `#00f5ff`, beyazımsı `#f7f7ff`. **Vaporwave:** `#ff71ce`, `#01cdfe`, `#05ffa1`, `#b967ff`, `#fffb96`.
- **Çizgi:** Neon: ince parlak çizgi + geniş bulanık hale. Vaporwave: piksel/arayüz kenarları.
- **Gölgeleme:** Gradyanlar (güneş, gök), ışıltı; krom için keskin duraklı gradyan.
- **Kompozisyon:** Merkezî simetri: güneş tam ortada ufkun üstünde, ızgara kaçış noktası güneşin altında; araba/figür merkezde.
- **SVG'de:**
```xml
<linearGradient id="gunes" x1="0" y1="0" x2="0" y2="1">
  <stop offset="0" stop-color="#ffd319"/><stop offset="0.55" stop-color="#ff7a3d"/>
  <stop offset="1" stop-color="#ff007c"/></linearGradient>
<mask id="seritler"><rect x="0" y="0" width="1600" height="1000" fill="#fff"/>
  <!-- Python: alt yarıda, aşağı indikçe kalınlaşan siyah yatay şeritler -->
  <rect x="0" y="470" width="1600" height="4" fill="#000"/>
  <rect x="0" y="492" width="1600" height="7" fill="#000"/>
  <rect x="0" y="516" width="1600" height="10" fill="#000"/></mask>
<circle cx="800" cy="430" r="220" fill="url(#gunes)" mask="url(#seritler)"/>
<filter id="neon" x="-20%" y="-20%" width="140%" height="140%">
  <feGaussianBlur in="SourceGraphic" stdDeviation="4" result="b1"/>
  <feGaussianBlur in="SourceGraphic" stdDeviation="12" result="b2"/>
  <feMerge><feMergeNode in="b2"/><feMergeNode in="b1"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
```
```python
def synth_grid(W, H, horizon, vp_x, n_lines=24, n_rows=14):
    s = []
    for i in range(-n_lines, n_lines + 1):           # kaçış noktasına giden çizgiler
        xb = vp_x + i * W / n_lines * 1.6
        s.append(f'<line x1="{vp_x}" y1="{horizon}" x2="{xb:.1f}" y2="{H}"/>')
    for k in range(1, n_rows + 1):                  # yatay çizgiler: aralık öne doğru büyür
        y = horizon + (H - horizon) * (k / n_rows) ** 2.2
        s.append(f'<line x1="0" y1="{y:.1f}" x2="{W}" y2="{y:.1f}"/>')
    return f'<g stroke="#ff007c" stroke-width="2" filter="url(#neon)">' + ''.join(s) + '</g>'
```
  - Izgara zemini önce koyu gradyanla doldur, ızgarayı ufukta `mask` ile şeffaflaştır.
  - VHS: tüm sahneyi kırmızı ve camgöbeği kanallara ayırıp (`feColorMatrix` ile iki kopya) ±3 px yatay kaydır; üstüne 3 px aralıklı yarı saydam siyah yatay çizgiler `<pattern>`.

## B33. Katmanlı editoryal flat (gradyanlı açıklayıcı illüstrasyon)

- **Köken:** 2010'larda bilim iletişimi videoları, dergi kapakları, infografikler ve uygulama tanıtımlarında gelişen açıklayıcı (explainer) illüstrasyon dili. B18'deki düz flat tasarımın üzerine **ışık** ekler: şekil içi yumuşak gradyanlar, yumuşak gölgeler, ışıyan kaynaklar ve atmosferle derinleşen katmanlar. Belirli bir stüdyonun ya da markanın taklidi değil, genel bir üslup ailesidir; karakterleri ve paleti her projede yeniden tasarla.
- **Görsel imza:** Kontur yok; geometrik, yuvarlatılmış şekiller; her şeklin içinde ışık yönüne uyan **iki tonlu ince gradyan** (aydınlık uç ile karanlık uç arasında %8–15 değer farkı); ışık tarafında ince açık kenar (highlight), karşı tarafta şekle kırpılmış koyu yüz; temas noktalarında bulanık, düşük opaklıklı gölge; ışık kaynakları (yıldız, lamba, ekran, hücre çekirdeği) yumuşak hale ile parlar; koyu, doygun bir zemin (gece mavisi, mor) üzerinde canlı vurgu renkleri; 3–5 derinlik katmanı, uzaklaştıkça zemin rengine karışır; küçük dekoratif parçacıklar (yıldız, toz, kabarcık); basit yüzlü, sevimli, yuvarlak karakterler.
- **Palet:** zemin koyu `#0e1638`, zemin orta `#1b2a5c`, uzak plan `#2d3f7c`, turkuaz `#2ec4b6`, mercan `#ff6b6b`, altın `#ffc857`, leylak `#9b7fe6`, ışık/beyazımsı `#f4f1ff`. Her renk için gradyanın açık ucu = renk `mix(beyaz, %12)`, koyu ucu = renk `mix(zemin koyu, %15)`.
- **Çizgi:** Yok; ayrışma tamamen değer ve renk farkıyla. Gerekirse yalnızca ışık tarafında 1.5–3 px açık "kenar ışığı".
- **Gölgeleme:** Yumuşak ama kontrollü: (1) şekil gradyanı (key), (2) ışığın karşı tarafında şekle `clipPath` ile kırpılmış %10–20 koyu yüz (form gölgesi), (3) temasta `feGaussianBlur` 4–8 px, opaklık 0.2–0.3 elips (AO), (4) parlayan nesnelerde hale. Saf siyah gölge yok; gölgeler zeminin koyu mavisine/morluğuna kayar.
- **Kompozisyon:** Merkezde büyük ölçekli tek özne (gezegen, hücre, makine, karakter), arkada atmosferle solan 3–5 katman; geniş koyu negatif alan; çapraz bir ışık yönü (sol-üst ya da sağ-üst); bilgi grafiği öğeleri (oklar, etiket balonları) sahneye entegre, aynı paletle.
- **SVG'de:**
  - Işık vektörünü tek yerden hesapla ve bütün gradyanları ondan üret (`docs/svg-teknikleri.md` §19.2 `lit_gradient`). Gradyanları `<defs>` içinde renk başına bir kez tanımla.
```xml
<linearGradient id="g-mercan" x1="0.2" y1="0.1" x2="0.8" y2="0.9">
  <stop offset="0" stop-color="#ff8585"/><stop offset="1" stop-color="#e2565c"/></linearGradient>
<filter id="yumusak-golge" x="-30%" y="-30%" width="160%" height="160%" color-interpolation-filters="sRGB">
  <feDropShadow dx="0" dy="6" stdDeviation="8" flood-color="#0b1030" flood-opacity="0.35"/></filter>
<clipPath id="kp-govde"><circle r="120"/></clipPath>
<g transform="translate(960,560)" filter="url(#yumusak-golge)">
  <circle r="120" fill="url(#g-mercan)"/>
  <circle r="120" cx="40" cy="45" fill="#b8434c" opacity="0.35" clip-path="url(#kp-govde)"/>  <!-- form gölgesi -->
  <path d="M-95,-60 A120,120 0 0 1 20,-118" fill="none" stroke="#ffd0c8" stroke-width="5"
        stroke-linecap="round" opacity="0.8"/>                                                  <!-- kenar ışığı -->
</g>
```
  - Uzak katmanların rengini `plane(renk, derinlik, zemin)` ile üret (svg-teknikleri §19.1; burada "gök" yerine zemin koyusu).
  - Işıyan nesne: filtresiz radyal hale + `mix-blend-mode: screen` (svg-teknikleri §15.2).
  - Dekoratif yıldız/toz: `<use>` ile 3 boyutta, opaklık 0.3–0.9; filmde `particles` (`dust`).
  - **Filmde:** paralaks katmanları (0.2 / 0.5 / 0.8 / 1 / 1.3), yavaş itme, `oscillate` ile süzülen nesneler (3.7 / 5.3 / 7.1 sn periyot), bilgi öğeleri için `draw` + `letters`. `boil` ve `stepFps` bu üsluba uymaz (temiz dijital his bozulur).
  - Kaçın: her şekle ayrı `feDropShadow` (yavaş ve çamurlu); yalnızca ana öznelere ve ön plana ver.

## B34. Monoline çizgi sanatı ve blueprint

- **Köken:** Teknik resim ve mimari çizim geleneği; 1842'de John Herschel'in bulduğu siyanotip sürecinden doğan **blueprint** (Prusya mavisi zemin üzerinde beyaz çizgiler), 20. yy mühendislik paftaları; yüzyıl ortası çizgi illüstrasyonu; bugünün tek kalınlıklı (monoline) ikon setleri, çizgi karakterleri ve tek çizgi (one-line) çizimleri.
- **Görsel imza (monoline):** Her yerde **aynı kontur kalınlığı**; yuvarlak uç ve birleşimler; dolgu yok ya da tek düz vurgu rengi; kesintisiz, akıcı yollar; az detay, bol boşluk; bazen tek kesintisiz çizgiyle bütün figür.
- **Görsel imza (blueprint):** Koyu mavi zemin, açık mavi-beyaz çizgiler; ince ızgara; ölçü çizgileri (oklu, sayılı); gizli kenarlar kesikli, eksen çizgileri uzun-kısa kesikli; yapı çizgileri soluk; ön/yan/üst görünüş ya da patlatılmış (exploded) görünüş; sağ altta antet (başlık kutusu); teknik yazı karakteri; siyanotip lekesi ve kâğıt dokusu.
- **Palet (blueprint):** zemin `#123c69`, zemin koyu (kenar) `#0b2a4a`, ana çizgi `#e8f1ff`, ikincil çizgi `#a9c8ec`, ızgara `#3a6ea5` (opaklık 0.35–0.5), vurgu (not, ölçü) `#ffd166`. **Monoline:** mürekkep `#1f2430`, kâğıt `#f7f3ea`, tek vurgu `#e76f51` ya da `#2a9d8f`.
- **Çizgi:** 1000 birimlik tuvalde üç kademeli hiyerarşi: dış kontur 2.5, detay 1.5, yapı/ızgara/ölçü 0.75. Gizli kenar `stroke-dasharray="6 4"`, eksen `"14 3 2 3"`. Monoline'da tek kalınlık (2–3), `stroke-linecap="round" stroke-linejoin="round"`.
- **Gölgeleme:** Yok. Kesit yüzeyleri 45° tarama (`<pattern>` ile ince paralel çizgiler); monoline'da gölge yerine tek vurgu rengiyle düz alan ya da nokta tarama.
- **Kompozisyon:** Blueprint: ortografik görünüşler ızgaraya hizalı, aralarında hizalama (projeksiyon) çizgileri; ölçüler nesnenin dışında; geniş kenar boşluğu ve çerçeve; antet sağ altta. Monoline: tek özne merkezde ya da üçler noktasında, %40+ boş alan.
- **SVG'de:**
```xml
<defs>
  <pattern id="izgara" width="20" height="20" patternUnits="userSpaceOnUse">
    <path d="M20,0 L0,0 L0,20" fill="none" stroke="#3a6ea5" stroke-width="0.5" opacity="0.5"/></pattern>
  <pattern id="izgara-buyuk" width="100" height="100" patternUnits="userSpaceOnUse">
    <rect width="100" height="100" fill="url(#izgara)"/>
    <path d="M100,0 L0,0 L0,100" fill="none" stroke="#3a6ea5" stroke-width="1" opacity="0.7"/></pattern>
  <marker id="ok" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7"
          orient="auto-start-reverse"><path d="M0,1 L10,5 L0,9" fill="none" stroke="#ffd166" stroke-width="1.5"/></marker>
  <pattern id="kesit" width="8" height="8" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">
    <line x1="0" y1="0" x2="0" y2="8" stroke="#a9c8ec" stroke-width="0.75"/></pattern>
</defs>
<rect width="1000" height="700" fill="#123c69"/>
<rect width="1000" height="700" fill="url(#izgara-buyuk)"/>
<g fill="none" stroke="#e8f1ff" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
  <rect id="parca-dis" x="300" y="250" width="400" height="200" rx="8"/>
  <circle id="parca-delik" cx="500" cy="350" r="60" stroke-width="1.5"/>
  <line x1="420" y1="350" x2="580" y2="350" stroke-width="0.75" stroke-dasharray="14 3 2 3"/>
</g>
<g id="olcu" stroke="#ffd166" stroke-width="0.75" fill="#ffd166"
   font-family="'JetBrains Mono', 'DejaVu Sans Mono', Consolas, monospace" font-size="14">
  <line x1="300" y1="490" x2="700" y2="490" marker-start="url(#ok)" marker-end="url(#ok)"/>
  <text x="500" y="482" text-anchor="middle" stroke="none">400</text>
</g>
```
  - Ölçeklenen gruplarda çizgi kalınlığını sabit tutmak için `vector-effect="non-scaling-stroke"`.
  - Siyanotip dokusu: düşük frekanslı `feTurbulence` (0.004–0.01) + `feDiffuseLighting` ile zemine düzensiz leke, opaklık 0.15; kenarlara koyu vinyet.
  - Tek çizgi (one-line) figür: Python'da Catmull-Rom ile tek kapalı olmayan uzun yol; düğüm sayısı az (C4).
  - **Filmde:** bu üslubun doğal hareketi `draw`'dur: önce ızgara (opaklık), sonra dış konturlar (`draw` 1–1.5 sn), sonra detaylar ve ölçüler 0.1–0.2 sn kademeyle, en son yazılar (`letters`, `by: "word"`). Kamera: yavaş pan ve ölçü noktalarına punch-in. Patlatılmış görünüş için parçalar `x/y` track'iyle eksen boyunca ayrılır (`easeInOutCubic`, 0.8 sn). `boil` (scale 1–1.5) yalnızca el çizimi eskiz varyantında.
  - Kaçın: dolgulu şekiller (blueprint'te her şey çizgidir), çok fazla kalınlık kademesi, düz siyah zemin.

## B35. Risograph / halftone grenli retro baskı

- **Köken:** Japon Riso Kagaku firmasının 1980'lerde geliştirdiği dijital şablon (stencil) çoğaltıcısı; her renk ayrı bir tamburla, soya bazlı **spot mürekkeplerle** basılır. 2010'larda fanzin, bağımsız yayıncılık ve sanat baskısı stüdyolarının sevdiği bir estetiğe dönüştü. Ofset baskıdaki halftone raster, serigrafi ve fotokopi kültürüyle akrabadır.
- **Görsel imza:** 2–3 parlak spot renk (floresan pembe, mavi, sarı en tipik), üst üste bindikleri yerde **çarpımsal (multiply) karışım** ile üçüncü renkler; tonlar gradyanla değil **nokta rasteri ya da gren yoğunluğuyla**; renk katmanları arasında 1–3 px **kayıklık** (misregistration); düzensiz mürekkep kapsaması, beneklenme, kâğıdın beyazının içinden görünmesi; düz, kalın şekiller ve iri yazı.
- **Palet (mürekkep yaklaşık değerleri, birebir ölçüm değildir):** floresan pembe `#ff48b0`, mavi `#0078bf`, sarı `#ffe800`, turkuaz `#00838a`, turuncu `#ff6c2f`, siyah `#1a1a1a`; kâğıt `#f5f0e6`. Bir işte en fazla 3 mürekkep seç (ör. pembe + mavi → binişimde mor-lacivert).
- **Çizgi:** Yok ya da mürekkep renginde; her çizgi de bir mürekkep katmanına aittir.
- **Gölgeleme:** Halftone: nokta yarıçapı tonla büyür (açık ton küçük nokta). Gren: yoğunluk tonla artar. Yumuşak gradyan yasak; gradyan gerekiyorsa noktaya çevrilir.
- **Kompozisyon:** Poster/fanzin kapağı; büyük düz şekiller ve yarı saydam üst üste binmeler; iri, sıkışık yazı; kâğıt kenarında beyaz pay (riso tam kenara basmaz, 3–5 mm boşluk).
- **SVG'de:**
  - Her mürekkep bir grup; gruplar `mix-blend-mode: multiply` ile basılır, her biri ±1–3 px kaydırılır:
```xml
<defs>
  <filter id="riso-a" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="3" result="n"/>
    <feColorMatrix in="n" type="matrix" result="benek"
                   values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -3 0 0 0 2.5"/>   <!-- R yüksekse delik -->
    <feComposite in="SourceGraphic" in2="benek" operator="in"/>
  </filter>
  <filter id="riso-b" x="0" y="0" width="100%" height="100%" color-interpolation-filters="sRGB">
    <feTurbulence type="fractalNoise" baseFrequency="0.8" numOctaves="2" seed="11" result="n"/>
    <feColorMatrix in="n" type="matrix" result="benek"
                   values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  -3 0 0 0 2.5"/>
    <feComposite in="SourceGraphic" in2="benek" operator="in"/>
  </filter>
</defs>
<rect width="1200" height="1600" fill="#f5f0e6"/>
<g id="murekkep-mavi" filter="url(#riso-a)" style="mix-blend-mode:multiply" fill="#0078bf">
  <circle cx="520" cy="700" r="300"/></g>
<g id="murekkep-pembe" filter="url(#riso-b)" style="mix-blend-mode:multiply" fill="#ff48b0"
   transform="translate(2.5,-1.5)">
  <circle cx="720" cy="820" r="260"/></g>
```
  - Halftone tonlar: `docs/svg-teknikleri.md` §17.2'deki `halftone()` ile; her mürekkebe farklı raster açısı (15° / 45° / 75°). Düz ton için tek `<pattern>` (B15).
  - Tüm sahneye ayrıca ince kâğıt greni (C7, opaklık 0.06) ve kenarda hafif mürekkep birikmesi (kenara yakın koyulaşma).
  - Kayıklığı abartma: 1920 genişlikte 2–5 px; daha fazlası hata gibi durur.
  - **Filmde:** "basılmış flipbook" hissi için `stepFps: 8–12`; mürekkep katmanlarına kare başı değişen küçük kayıklık: her katmana farklı asal periyotlu `oscillate` (`x`, amp 0.8–1.5, period 0.7 / 1.1) ve `stepFps` ile kesikli titreşim; `"grain": 4–6`. `blur` kullanma (baskı asla bulanık değildir).
  - Kaçın: yumuşak gradyan, gölge filtresi, 3'ten fazla mürekkep, kayıklığın bütün katmanlarda aynı yönde olması.

---

# BÖLÜM C — SVG ZANAATİ

## C1. Katman düzeni

SVG'de sonra yazılan öğe üstte çizilir; "z-index" yoktur. Her resmi adlandırılmış gruplarla bu sırayla kur:

```xml
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1600 1000" width="1600" height="1000">
  <defs> gradyanlar, desenler, filtreler, clipPath'ler, symbol'ler </defs>
  <g id="zemin">      kâğıt / gök / düz zemin rengi            </g>
  <g id="uzak">       dağlar, ufuk, bulutlar (soğuk, açık)     </g>
  <g id="orta">       mimari, ağaçlar, ana mekân               </g>
  <g id="golgeler">   düşen gölgeler, AO elipsleri             </g>
  <g id="figurler">   arkadakiler önce, öndekiler sonra        </g>
  <g id="on">         ön plan çerçeveleme öğeleri              </g>
  <g id="efekt">      sis, ışık huzmesi, parıltı               </g>
  <g id="doku">       kâğıt/gren katmanı (düşük opaklık)       </g>
  <g id="cerceve">    bordür, yazı, imza                       </g>
</svg>
```
- Figür içinde de sıra vardır: uzak kol/bacak → gövde → baş → yakın kol/bacak → elde tutulan nesne. Bu sırayı yanlış kurmak, "kol gövdenin arkasında kaldı" hatasının en yaygın nedenidir.
- Kontur hilesinde (C5) önce **tüm** koyu kalın stroke'lar, sonra **tüm** renkli ince stroke'lar çizilirse birbirine bağlı uzuvlar tek parça gibi birleşir; her uzvu ayrı ayrı (koyu+renkli) çizersen eklem yerlerinde kontur görünür. İkisi de doğru olabilir; bilinçli seç.
- Gruplara `id` ver: hem okunabilirlik hem de sonradan animasyon/düzeltme kolaylığı.

## C2. Yeniden kullanım: `<symbol>`, `<use>`, `<pattern>`

- Tekrarlanan öğeyi (ağaç, çiçek, pencere, asker, yıldız) bir kez `<symbol id="selvi" viewBox="...">` olarak tanımla, `<use href="#selvi" x y width height/>` ile çoğalt.
- Renk varyasyonu için symbol içinde `fill="currentColor"` kullan; her `<use>`'a `style="color:#..."` ver. İkinci bir değişken renk gerekiyorsa CSS değişkeni yerine Python'da ayrı symbol üret (eski renderer'lar CSS değişkenlerini desteklemeyebilir).
- `<use>`'daki `x/y`, `transform`'dan **sonra** eklenen bir `translate` gibi davranır; yani dönüştürülmüş koordinat sisteminde ölçülür (`scale(-1,1)` ile aynalarsan `x` de aynalanır). Karışıklıktan kaçınmak için `x/y` kullanma, her şeyi tek bir `transform="translate(x,y) rotate(a) scale(s)"` ile ver.
- Bazı eski renderer'lar `href` yerine `xlink:href` ister; emin değilsen ikisini birden yaz ve kök öğeye `xmlns:xlink="http://www.w3.org/1999/xlink"` ekle.
- Büyük sayıda (binlerce) nesne için `<use>` yerine düz `path` yazmak bazı renderer'larda daha hızlıdır; dosya boyutunu sayılarda 1 ondalık hane ile sınırla.

## C3. Python ile prosedürel üretim

SVG'yi elle değil, **Python üreteciyle** yaz: koordinat hesapları, tekrar, rastgelelik ve düzeltme döngüsü çok kolaylaşır. Önerilen iskelet:

```python
"""sahne.py -> sahne.svg (+ sahne.png).  python sahne.py"""
import math, random
from pathlib import Path

SEED = 1453
random.seed(SEED)                     # aynı tohum = aynı resim; varyasyon için değiştir
W, H = 1600, 1000

# --- Palet (tek kaynak) ---
PAL = dict(ol='#2b1a12', paper='#f4e9cc', sky='#c9d8e6', red='#b8232b', blue='#22408f', gold='#c99a2e')

defs, layers = [], {k: [] for k in ['zemin', 'uzak', 'orta', 'golgeler', 'figurler', 'on', 'efekt', 'doku', 'cerceve']}

def rng(seed):                        # alt sistemler için bağımsız RNG: biri değişince diğerleri bozulmaz
    return random.Random(f'{SEED}-{seed}')

def tree(x, y, s, r):
    h = s * r.uniform(0.85, 1.15)
    return f'<path d="M{x},{y} Q{x-h*0.25:.1f},{y-h*0.5:.1f} {x},{y-h:.1f} Q{x+h*0.25:.1f},{y-h*0.5:.1f} {x},{y}Z" fill="#2c5634"/>'

def stars(n, r):
    return ''.join(f'<circle cx="{r.uniform(0,W):.1f}" cy="{r.uniform(0,H*0.45):.1f}" '
                   f'r="{r.choice([0.6,0.9,1.3]):.1f}" fill="#fff" opacity="{r.uniform(.4,1):.2f}"/>' for _ in range(n))

def rocks(n, r, y0):                  # smooth_closed: C4'te tanımlı
    out = []
    for _ in range(n):
        cx, rad = r.uniform(0, W), r.uniform(20, 60)
        pts = [(cx + rad*r.uniform(.7, 1.2)*math.cos(a), y0 - rad*r.uniform(.5, 1.0)*abs(math.sin(a)))
               for a in [i*math.pi/7 for i in range(8)]]
        out.append(f'<path d="{smooth_closed(pts)}" fill="#7d6b5a" stroke="{PAL["ol"]}" stroke-width="1.5"/>')
    return out

layers['zemin'].append(f'<rect width="{W}" height="{H}" fill="{PAL["paper"]}"/>')
layers['uzak'].append(stars(150, rng('yildiz')))
layers['orta'] += [tree(x, 700, 160, rng(f'agac{i}')) for i, x in enumerate(range(100, 1500, 90))]

svg = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}">',
       '<defs>', *defs, '</defs>']
for name, items in layers.items():
    svg += [f'<g id="{name}">', *items, '</g>']
svg.append('</svg>')
Path('sahne.svg').write_text('\n'.join(svg), encoding='utf-8')
```
- **Alt sistem başına ayrı RNG** (`rng('yildiz')`): yıldız sayısını değiştirdiğinde ağaçların yerleri değişmez — düzeltme turlarında çok önemli.
- **Parametre önce, sayı sonra:** "ağaç 160 px" yerine `TREE_H = H*0.16`. Tuval boyutu değişince sahne bozulmasın.
- **Doğal varyasyon:** boyut ±%15, açı ±5–10°, renk değeri ±%5; tamamen düzenli tekrar yapay görünür, tamamen rastgele dağınık görünür. Yapraklar ve çiçekler için kümelenme (küme merkezi + etrafında Gauss dağılımı) kullan.
- **Render:** SVG'yi PNG'ye çevirmek için ortamda hangisi varsa kullan (Chromium/Playwright, resvg, Inkscape CLI, CairoSVG). **Filtre desteği renderer'a göre değişir** — özellikle `feTurbulence`, `feDisplacementMap`, `mix-blend-mode` ve `feSpecularLighting`. İlk kullanımda küçük bir test SVG'si ile filtrenin gerçekten çalıştığını doğrula; çalışmıyorsa dokuyu Python'da üretilmiş noktalar/çizgilerle taklit et.

## C4. Bézier ile yol yumuşatma ve değişken kalınlıklı darbe

**Catmull-Rom → kübik Bézier.** Noktalardan geçen yumuşak eğri için her `P1→P2` segmentinin kontrol noktaları: `C1 = P1 + (P2 − P0)/6`, `C2 = P2 − (P3 − P1)/6` (düzgün Catmull-Rom). SVG'de doğrudan Catmull-Rom komutu yoktur; bu dönüşüm standart çözümdür.

```python
def smooth_open(pts, t=1.0):
    """Açık eğri. t: gerginlik çarpanı (1 = standart, <1 daha gergin)."""
    p = [pts[0]] + pts + [pts[-1]]
    d = f'M{p[1][0]:.1f},{p[1][1]:.1f}'
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i-1], p[i], p[i+1], p[i+2]
        c1 = (p1[0] + (p2[0]-p0[0])/6*t, p1[1] + (p2[1]-p0[1])/6*t)
        c2 = (p2[0] - (p3[0]-p1[0])/6*t, p2[1] - (p3[1]-p1[1])/6*t)
        d += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d

def smooth_closed(pts, t=1.0):
    n = len(pts); d = f'M{pts[0][0]:.1f},{pts[0][1]:.1f}'
    for i in range(n):
        p0, p1, p2, p3 = pts[i-1], pts[i], pts[(i+1) % n], pts[(i+2) % n]
        c1 = (p1[0] + (p2[0]-p0[0])/6*t, p1[1] + (p2[1]-p0[1])/6*t)
        c2 = (p2[0] - (p3[0]-p1[0])/6*t, p2[1] - (p3[1]-p1[1])/6*t)
        d += f' C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}'
    return d + 'Z'
```
Noktalar çok düzensiz aralıklıysa düzgün Catmull-Rom'da ilmek/aşma olabilir; noktaları yaklaşık eşit aralıkla yeniden örnekle veya merkezcil (alpha = 0.5) varyanta geç.

**Elle Bézier yazarken kurallar:**
- Kontrol noktası, eğrinin o noktadaki **teğet** yönündedir; iki segment arasında yumuşaklık için birleşim noktasının iki yanındaki kontrol noktaları aynı doğru üzerinde olmalı (`S` komutu bunu otomatik yapar).
- Kontrol kolu uzunluğu ≈ segment uzunluğunun 1/3'ü. Daha uzun = daha "şişkin", daha kısa = köşeye yakın.
- Çeyrek daire yaklaşıklığı: kol uzunluğu = 0.5523 × yarıçap.
- Organik şekillerde (yaprak, kas, kumaş) simetrik eğrilerden kaçın: bir taraf daha dolgun, diğeri daha düz ("düz karşısında eğri" ilkesi).

**Değişken kalınlıklı darbe (fırça, gravür, Art Nouveau kontur):**
```python
def tapered_stroke(pts, w_max, profile=lambda u: math.sin(math.pi*u)**0.8, w_min=0.3):
    """pts: omurga noktaları. Kalınlık uçlarda incelir. Dolu, kapalı bir path döndürür."""
    L, R = [], []
    n = len(pts)
    for i, (x, y) in enumerate(pts):
        a = pts[max(i-1, 0)]; b = pts[min(i+1, n-1)]
        tx, ty = b[0]-a[0], b[1]-a[1]; tl = math.hypot(tx, ty) or 1
        nx, ny = -ty/tl, tx/tl
        w = max(w_min, w_max * profile(i/(n-1))) / 2
        L.append((x + nx*w, y + ny*w)); R.append((x - nx*w, y - ny*w))
    return smooth_closed(L + R[::-1], t=0.8)
# Fırça: profile=lambda u: (1-u)**0.6  (baskılı başlangıç, incelen son)
# Şişen gravür çizgisi: varsayılan sin profili
```
Omurga için önce `smooth_open` ile eğri tasarla, sonra eğriyi 20–60 noktayla örnekle (kübik Bézier'i `t` ile değerlendir) ve `tapered_stroke`'a ver.

## C5. "Koyu geniş + renkli dar" kontur hilesi

Bir çizgiye (kol, bacak, mızrak, dal, yazı) kontur vermenin en sağlam yolu, aynı yolu iki kez çizmektir: önce koyu ve geniş, sonra renkli ve dar. Fark/2 kadar kontur kalınlığı oluşur, `stroke-linejoin="round"` ve `stroke-linecap="round"` ile uçlar ve köşeler temiz kalır.

```python
def stroke2(d, color, w, ol='#2b1a12', extra=4, cap='round'):
    return (f'<path d="{d}" fill="none" stroke="{ol}" stroke-width="{w+extra}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{w}" '
            f'stroke-linecap="{cap}" stroke-linejoin="round"/>')
```
- Dolu şekiller için alternatif: önce şekli `stroke="ol" stroke-width="2*k"` ile, sonra aynı şekli stroke'suz dolguyla çiz → konturun yalnızca **dış** yarısı görünür, iç detaylar şişmez.
- Yazı ve karmaşık gruplar için filtre yöntemi: `feMorphology operator="dilate"` ile alfa genişletilir, renklendirilir ve orijinalin altına konur.
```xml
<filter id="disKontur" x="-10%" y="-10%" width="120%" height="120%">
  <feMorphology in="SourceAlpha" operator="dilate" radius="3" result="genis"/>
  <feFlood flood-color="#1a1a1a" result="renk"/>
  <feComposite in="renk" in2="genis" operator="in" result="kontur"/>
  <feMerge><feMergeNode in="kontur"/><feMergeNode in="SourceGraphic"/></feMerge>
</filter>
```
- `transform="scale()"` içeren gruplarda stroke da ölçeklenir; sabit kalınlık istiyorsan `vector-effect="non-scaling-stroke"` kullan (destek renderer'a bağlı) veya koordinatları Python'da ölçekle.

## C6. clip-path ile gölgeleme

Gölge şeklini nesnenin kendisiyle kırpmak, "gölge taşması" sorununu tamamen ortadan kaldırır ve gölgeyi rahat, kaba çizmeye izin verir.

```xml
<defs>
  <clipPath id="govdeClip"><path id="govde" d="M300,400 C...Z"/></clipPath>
</defs>
<use href="#govde" fill="#b8232b"/>                       <!-- 1. temel renk -->
<g clip-path="url(#govdeClip)">
  <ellipse cx="380" cy="520" rx="120" ry="260" fill="#7d141a"/>  <!-- 2. form gölgesi (ışık sol-üst) -->
  <path d="M250,380 Q300,360 340,420" stroke="#e8564f" stroke-width="10" fill="none"/>  <!-- 3. kenar ışığı -->
  <rect x="200" y="640" width="300" height="40" fill="#5e0e14" opacity="0.6"/>         <!-- 4. kemerin düşen gölgesi -->
</g>
<use href="#govde" fill="none" stroke="#2b1a12" stroke-width="2"/>  <!-- 5. kontur en üstte -->
```
- **Yumuşak gölge:** kırpılmış grubun içindeki gölge şekline `feGaussianBlur` uygula — blur nesne dışına taşmaz çünkü clip sonra uygulanır.
- **Çoklu ton:** cel shading için 1–2 sert şekil; yarı gerçekçi için 3 şekil (gölge, çekirdek gölge, yansıyan ışık) + blur.
- **Gölge rengi kuralı (A3):** gölgede hue kaydır, doygunluğu koru; sadece siyah opaklık bindirme (`#000 opacity .3`) çamurlu görünür. Çabuk prototip için kabul edilebilir, son hâlde değil.
- **Desenli kumaşta gölge:** önce `fill="url(#kaftan)"`, sonra aynı clip içinde gölge rengini `opacity 0.45` ile bas; desen gölgede de görünür ama koyulaşır.

## C7. Kâğıt, gren ve doku filtreleri

```xml
<!-- 1. Kabartmalı kâğıt (fractalNoise + diffuse lighting) -->
<filter id="kagit" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.04" numOctaves="5" seed="1" result="n"/>
  <feDiffuseLighting in="n" lighting-color="#ffffff" surfaceScale="2" result="isik">
    <feDistantLight azimuth="45" elevation="60"/></feDiffuseLighting>
</filter>
<rect width="100%" height="100%" filter="url(#kagit)" opacity="0.18"/>

<!-- 2. İnce gren (film/baskı) -->
<filter id="gren" x="0" y="0" width="100%" height="100%">
  <feTurbulence type="fractalNoise" baseFrequency="0.85" numOctaves="2" stitchTiles="stitch"/>
  <feColorMatrix type="saturate" values="0"/>
</filter>
<rect width="100%" height="100%" filter="url(#gren)" opacity="0.08"/>

<!-- 3. Eskimiş kenar (vinyet) -->
<radialGradient id="vinyet" cx="0.5" cy="0.5" r="0.75">
  <stop offset="0.6" stop-color="#3b2a1e" stop-opacity="0"/>
  <stop offset="1" stop-color="#3b2a1e" stop-opacity="0.35"/></radialGradient>
<rect width="100%" height="100%" fill="url(#vinyet)"/>
```
**Parametre rehberi (`feTurbulence`):**
- `baseFrequency` 0.02–0.2 arası makul başlangıç; düşük = büyük leke, yüksek = ince gren. İki değer (`"0.004 0.18"`) yönlü doku verir (ahşap, kumaş, fırça yönü).
- `type="fractalNoise"` yumuşak bulut; `type="turbulence"` keskin damar/dalgalanma (mermer, su).
- `numOctaves` ~5'ten sonra fark görünmez, sadece yavaşlar.
- `seed` farklı leke dağılımı; aynı seed'li bitişik bölgeler sürekli desen verir.
- `feDiffuseLighting` `elevation` düştükçe kabartma kontrastı artar.
- `feDisplacementMap scale` 2–4: titrek el çizgisi; 8–15: suluboya kenarı; 20+: dalgalı/ıslak bozulma.

**Doku kuralları:**
- Doku **en üst katmanda ve düşük opaklıkta** (0.05–0.2); resmi örtmemeli, birleştirmeli.
- Dokuyu her nesneye ayrı uygulama; tek bir global doku katmanı tüm resmi aynı "kâğıda" oturtur.
- Filtre bölgesi (`x y width height`) varsayılan olarak nesnenin %10 dışına kadardır; displacement veya blur kenarı kesiyorsa bölgeyi genişlet (`x="-20%" width="140%"`).
- Ağır filtreler (büyük `numOctaves`, tam sayfa displacement) render süresini katlar; önce küçük tuvalde dene.

## C8. Render sonrası öz-eleştiri listesi

Her render'dan sonra PNG'ye gerçekten bak ve bu listeyi sırayla uygula. En büyük 3 sorunu seç, düzelt, tekrar render et.

**1. Uzaktan (küçültülmüş, ~%25):**
- [ ] Odak noktası 1 saniyede bulunuyor mu? Yoksa: odakta kontrast/doygunluk/kenar sertliğini artır, çevrede azalt.
- [ ] 3–4 büyük değer kütlesi okunuyor mu? (A2'deki `gri` filtresiyle bir kopya render et.)
- [ ] Siluetler okunuyor mu? Figürler ne yapıyor, anlaşılıyor mu?
- [ ] Göz çerçeveden kaçıyor mu (köşeye giden çizgi, kenarda parlak leke)?

**2. Kompozisyon:**
- [ ] Teğetler var mı (kenarlara/birbirine tam değen şekiller)?
- [ ] Boyut çeşitliliği (büyük–orta–küçük) ve nefes alanı var mı?
- [ ] Ufuk ve figür başları tutarlı mı (A4 göz hizası)?
- [ ] Önemli öğe tam ortada veya kenara yapışık mı (bilinçli değilse kaydır)?

**3. Işık ve renk:**
- [ ] Tüm gölgeler tek ışık yönüne uyuyor mu?
- [ ] Işık ailesi ile gölge ailesi karışıyor mu (yansıyan ışık fazla parlak mı)?
- [ ] Palet kartın dışına taştı mı? Kaç farklı renk var (hedef: üsluba göre 5–12)?
- [ ] Saf siyah/beyaz veya çamurlu gri gölgeler var mı?
- [ ] Uzak planlar havaya karışıyor mu (A3 atmosfer)?

**4. Figür ve anatomi:**
- [ ] Baş/boy oranı seçilen tiple tutarlı mı (A5 tablosu)?
- [ ] El ve parmak sayısı, kol-bacak eklem yönleri doğru mu?
- [ ] Uzuvların katman sırası doğru mu (C1)?
- [ ] Bakışlar ve yönelimler hikâyeye hizmet ediyor mu?

**5. Üslup sadakati:**
- [ ] Üslup kartındaki kontur kalınlığı, gölge türü ve perspektif sistemi uygulandı mı? (Ör. minyatürde düşen gölge, ligne claire'de değişken çizgi, empresyonizmde siyah olmamalı.)
- [ ] Doku/filtre gerçekten render edildi mi (renderer desteği)? Etkisi çok mu güçlü?

**6. Teknik:**
- [ ] Kırpılmış kenar, filtre bölgesi kesiği, anti-aliasing çatlakları (bitişik şekiller arası ince beyaz çizgi → aynı renkte 0.5–1 px stroke ekle)?
- [ ] Taşmış gölge/desen (clipPath unutulmuş)?
- [ ] Yazılar: font yüklü mü, taşma var mı, yazım doğru mu?
- [ ] SVG geçerli mi (kapanmamış etiket, tanımsız `url(#id)`), dosya boyutu makul mü?

**Düzeltme sırası:** kompozisyon → değer → renk → kenar → detay. Detayı düzeltip kompozisyonu sonra değiştirmek emeği boşa harcar.

---

# Kaynaklar

**Temeller**
- https://www.virtualartacademy.com/notan/
- https://drawpaintacademy.com/notan/
- https://gurneyjourney.blogspot.com/2008/06/three-value-study.html
- https://www.gutenberg.org/ebooks/45410 (Arthur Wesley Dow, *Composition*)
- https://www.muddycolors.com/2013/12/a-baroque-composition/
- https://www.arthistoryproject.com/essays/advanced-composition-techniques/
- https://streamlinepublishing.com/inside-art/painting-between-the-lines/
- https://fstoppers.com/education/henri-cartier-bresson-and-myron-barnstone-golden-section-and-dynamic-symmetry-183407
- https://site.creativelive.com/class/composition-beyond-the-rule-of-thirds-chris-knight/lessons/diagonals
- https://en.wikipedia.org/wiki/Aerial_perspective
- https://human.libretexts.org/Courses/Coalinga_College/Drawing_Perspectives/05%3A_Atmospheric_Perspective/5.03%3A_Visual_Characteristics_of_Atmospheric_Perspective
- https://en.wikipedia.org/wiki/Color_harmony
- https://www.sessions.edu/notes-on-design/color-series-intro-to-color-harmony/
- https://en.wikipedia.org/wiki/Reverse_perspective
- https://en.wikipedia.org/wiki/Isometric_video_game_graphics
- https://pixelparmesan.com/fundamentals-of-isometric-pixel-art/
- https://docs.krita.org/Projection:_Axonometric
- https://en.wikipedia.org/wiki/Aesthetic_canon
- https://www.proko.com/human-figure-proportions-idealistic-loomis
- https://www.britannica.com/art/contrapposto
- https://lifedrawing.academy/drawing-lessons/contrapposto
- https://www.seattleartistleague.com/2021/03/26/angle-angle-angle-twist-twist-twist/
- https://design.tutsplus.com/tutorials/human-anatomy-fundamentals-mastering-facial-expressions--cms-21140
- https://artistsnetwork.com/art-mediums/drawing/draw-facial-expressions-quick-guide
- https://muddycolors.com/2022/07/color-theory-part-9-the-anatomy-of-shadows
- https://www.sessions.edu/notes-on-design/looking-at-light-the-anatomy-of-a-shadow/
- https://www.proko.com/course-lesson/shading-light-and-form-basics
- https://drawpaintacademy.com/edges/
- https://www.creativebloq.com/illustration/theory-behind-lost-and-found-edges-explained-51620585
- https://pressbooks.cuny.edu/illustration/chapter/the-page-in-comics-and-childrens-books/
- https://madegooddesigns.com/picture-book-design/

**Üsluplar**
- https://en.wikipedia.org/wiki/Ottoman_miniature
- https://www.invaluable.com/blog/the-art-of-the-ottoman-empire/
- https://www.clio.fr/BIBLIOTHEQUE/pdf/pdf_la_miniature_ottomane.pdf
- https://en.wikipedia.org/wiki/Persian_miniature
- https://www.worldhistory.org/article/1811/persian-miniature-painting/
- https://www.britannica.com/art/Herat-school
- https://en.wikipedia.org/wiki/Iznik_pottery
- https://www.vam.ac.uk/shop/exhibition-ranges/constantinople-to-istanbul/blue-flower-ceramic-iznik-tile-173522.html
- https://www.ktb.gov.tr/EN-99946/the-characteristics-of-iznik-tiles.html
- https://ich.unesco.org/en/RL/traditional-turkish-art-of-ebru-marbling-00644
- https://crees.ku.edu/ebru
- https://nytraditions.org/node/127
- https://people.csail.mit.edu/jaffer/Marbling/Mathematics
- https://people.csail.mit.edu/jaffer/Marbling/Dropping-Paint
- https://en.wikipedia.org/wiki/Bokashi_(printing)
- https://cameo.mfa.org/wiki/Prussian_Blue:_Ukiyo-e_colorant
- https://www.metmuseum.org/essays/hokusai-great-wave
- https://en.wikipedia.org/wiki/Ink_wash_painting
- https://exhibitions.vmhost.psu.edu/s/forging-alliances/page/sumi-painting
- https://www.getty.edu/art/exhibitions/prismatic/watercolor_techniques.html
- https://www.skillshare.com/en/blog/essential-watercolor-techniques-for-every-artist/
- https://en.wikipedia.org/wiki/Impressionism
- https://www.thecollector.com/which-5-characteristics-define-impressionist-art/
- https://www.tate.org.uk/art/art-terms/n/neo-impressionism
- https://www.metmuseum.org/essays/georges-seurat-1859-1891-and-neo-impressionism
- https://en.wikipedia.org/wiki/Divisionism
- https://www.theartstory.org/definition/analytic-cubism/
- https://www.tate.org.uk/art/art-terms/s/synthetic-cubism
- https://www.vam.ac.uk/articles/the-whiplash
- https://www.metmuseum.org/essays/art-nouveau
- https://blog.fineartamerica.com/art-nouveau-explained/
- https://posterhouse.org/blog/what-is-art-deco/
- https://www.dezeen.com/2025/03/21/cassandre-art-deco-centenary/
- https://www.theartstory.org/movement/bauhaus/
- https://artsandculture.google.com/story/OwURAJwcVUkTow
- https://www.tate.org.uk/art/art-terms/c/comic-strip-art
- https://publicdelivery.org/what-is/ben-day-dots
- https://en.wikipedia.org/wiki/Ligne_claire
- https://www.clipstudio.net/how-to-draw/archives/162911
- https://www.adobe.com/uk/creativecloud/animation/discover/cel-shading.html
- https://en.wikipedia.org/wiki/Corporate_Memphis
- https://webflow.com/blog/corporate-memphis
- https://eyeondesign.aiga.org/what-the-think-pieces-about-corporate-memphis-tell-us-about-the-state-of-illustration/
- https://pixelparmesan.com/anti-aliasing-fundamentals-for-pixel-artists
- https://learn.adafruit.com/makecode-arcade-pixel-art-sprites/pixel-art-fundamentals
- https://unity.com/glossary/pixel-art
- https://cjqian.github.io/docs/tri_iw_paper.pdf
- https://github.com/tdh8316/triangler
- https://www.metmuseum.org/toah/hd/engr/hd_engr.htm
- https://risdmuseum.org/node/1625116
- https://en.wikipedia.org/wiki/Hatching
- https://www.metmuseum.org/perspectives/materials-and-techniques-drawing-charcoal
- https://en.wikipedia.org/wiki/Charcoal_(art)
- https://courses.lumenlearning.com/suny-ncc-zeliart/chapter/how-stained-glass-is-made/
- https://www.britannica.com/art/opus-vermiculatum
- https://www.britannica.com/art/opus-tessellatum
- https://en.wikipedia.org/wiki/Opus_vermiculatum
- https://www.instructables.com/Paper-Shadowbox-the-Magic-of-Light-and-Shadows
- https://www.painters-online.co.uk/tips-techniques/advice/articles/making-a-layered-papercut/
- https://www.creativebloq.com/art/digital-art/how-to-structure-a-matte-painting-to-create-a-cinematic-environment-game-concept-or-personal-illustration
- https://www.adobe.com/creativecloud/design/discover/matte-painting.html
- https://ich.unesco.org/en/RL/karagz-turkish-shadow-theatre-00180
- https://www.ktb.gov.tr/EN-98575/karagoz.html
- https://www.dailyartmagazine.com/karagoz-turkish-shadow-puppets/
- https://royalacademy.org.uk/article/five-things-graphic-designers-owe-to-russia
- https://creativepro.com/russian-constructivism-and-graphic-design/
- https://www.nps.gov/articles/000/50-nifty-finds-39-an-nps-art-factory.htm
- https://www.npr.org/2014/05/26/314941202/from-yellowstone-to-grand-canyon-wpa-posters-celebrate-national-parks
- https://scalar.usc.edu/works/understanding-vaporwave/vaporwavetopoi.16
- https://daily.bandcamp.com/features/vaporwave-iconography-column
- https://filmora.wondershare.com/video-creative-tips/cyberpunk-color-palette.html
- https://colorswall.com/palette/559596

- https://en.wikipedia.org/wiki/Blueprint
- https://en.wikipedia.org/wiki/Cyanotype
- https://en.wikipedia.org/wiki/Technical_drawing
- https://en.wikipedia.org/wiki/Risograph
- https://en.wikipedia.org/wiki/Halftone
- https://developer.mozilla.org/en-US/web/svg/element/fedropshadow
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/marker
- https://frontendmasters.com/blog/grainy-gradients/

**SVG teknikleri**
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/feTurbulence
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/feDisplacementMap
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/feMorphology
- https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Element/feComponentTransfer
- https://tympanus.net/codrops/2019/02/19/svg-filter-effects-creating-texture-with-feturbulence/
- https://tympanus.net/codrops/2019/01/22/svg-filter-effects-outline-text-with-femorphology/
- https://tympanus.net/codrops/2019/01/29/svg-filter-effects-poster-image-effect-with-fecomponenttransfer/
- https://tympanus.net/codrops/2019/02/05/svg-filter-effects-duotone-images-with-fecomponenttransfer/
- https://www.smashingmagazine.com/2021/09/deep-dive-wonderful-world-svg-displacement-filtering/
- https://old.carto.net/papers/svg/samples/patterns.shtml
- https://en.wikipedia.org/wiki/Catmull%E2%80%93Rom_spline
- https://arxiv.org/abs/2011.08232
- https://gist.github.com/njvack/6925609
