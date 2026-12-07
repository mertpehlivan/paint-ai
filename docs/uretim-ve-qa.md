# Üretim ve QA: ritim, teslim mühendisliği, erişilebilirlik, otonom kontrol (paint-ai)

Bu belge, çizim ve film **bittikten sonra** gelen işin ve küçük ölçekli zamanlamanın belgesidir: 5 saniyelik bir hareketin
iç dramaturjisi, sanal vuruş ızgarası, web'e gidecek SVG'nin mühendisliği, erişilebilirlik, font güvenliği, etkileşimli
oynatıcı ve kendi kendine QA döngüsü. Büyük yapı (perde, sekans, kurgu, müziğe kesme) `docs/yonetmenlik.md` belgesinde;
spec alanlarının tamamı `docs/film-yapimi.md` §4'te; çizim ve hareket teknikleri `docs/svg-teknikleri.md` belgesinde.
Burada o belgelerdeki kurallar tekrarlanmaz, yalnız adıyla anılır.

Her bölüm `paint-ai'de:` satırlarıyla biter. Bu satırlar kuralı bir araca bağlar: `film.py` (`bpm`, `"8b"` zamanları,
`--html`, `--scroll`, `interactive`), `svgexport.py`, `svglint.py` (kontrast denetimi dahil), `render.py --check`
(kısık göz karesi dahil) ve `qa.py`.

---

<!-- toc -->
## İçindekiler

- [1. Mikro-dramaturji ve ritim](#1-mikro-dramaturji-ve-ritim)
- [2. Üretim mühendisliği](#2-üretim-mühendisliği)
- [3. Erişilebilirlik](#3-erişilebilirlik)
- [4. Tipografi ve font güvenliği](#4-tipografi-ve-font-güvenliği)
- [5. İnteraktif hareket ve durum makinesi](#5-interaktif-hareket-ve-durum-makinesi)
- [6. Otonom QA döngüsü](#6-otonom-qa-döngüsü)
- [Kaynaklar](#kaynaklar)
<!-- /toc -->

---

## 1. Mikro-dramaturji ve ritim

### 1.1 Beş saniyede bile üç vuruş: kurulum → dönüş → karşılık

Bir hareketin uzunluğu ne olursa olsun izleyici onu küçük bir hikâye olarak okur. Logo animasyonu, döngü, ikon ya da tek
bir plan için de kurulum, dönüş ve karşılık gerekir. Bu üçlü olmazsa hareket "bir şey oldu ama ne?" duygusu bırakır.

| Vuruş | Ne olur | Görsel karşılığı |
|---|---|---|
| **Kurulum** | Dünya ve beklenti kurulur | Nesne yerinde, küçük nefes; göz odağı bulur |
| **Dönüş** | Beklenti kırılır ya da yön değişir | Hazırlık (anticipation), asıl hareket, sürpriz |
| **Karşılık** | Sonuç görünür ve **tutulur** | Yerleşme (overshoot → settle), 0.5–1 sn poz tutma, "button" |

Süre oranları için iki başlangıç değeri:

| Oran | 5 sn'de | 3 sn'de | Ne zaman |
|---|---|---|---|
| **30 / 40 / 30** | 1.5 / 2.0 / 1.5 sn | 0.9 / 1.2 / 0.9 sn | Dengeli anlatı, ürün ifşası, belgesel geçişi |
| **25 / 50 / 25** | 1.25 / 2.5 / 1.25 sn | 0.75 / 1.5 / 0.75 sn | Dönüşün kendisi gösteri ise: morph, dönüşüm, aksiyon |
| **20 / 30 / 50** | 1.0 / 1.5 / 2.5 sn | 0.6 / 0.9 / 1.5 sn | Duygu karşılıkta yaşanıyorsa: tepki, kapanış logosu |

Kurallar:
- Karşılık, dönüşten **kısa olmasın** (20/30/50 dışında en az %25). Karşılığı kesik bırakmak en yaygın hatadır. Göz
  sonucu okumak için en az 0.5 sn ister. `docs/yonetmenlik.md` §4.4'teki plan okuma süreleri bu ölçeğin büyüğüdür.
- Dönüşün içinde de mikro üçlü vardır: hazırlık (ters yönde, 0.15–0.3 sn) → hareket → yerleşme. Hazırlık dönüşün
  süresine dahildir.
- Döngüde (loop) karşılık kurulum pozuna geri bağlanır: son karenin pozu ilk karenin pozuyla aynıdır. Bağlantı noktası
  karşılığın tutma kısmının sonuna düşer, ortasına değil.
- Kullanıcı arayüzü hareketleri için ölçek çok daha küçüktür. Nielsen Norman Group'a göre çoğu UI animasyonu 100–400 ms
  sürer: basit geri bildirim yaklaşık 100 ms, modal gibi büyük değişimler 200–300 ms. 500 ms ve üstü ağır hissettirir.
  Giriş çıkıştan biraz uzun olur (ör. 300 ms giriş, 200–250 ms çıkış). Üçlü yapı burada da geçerlidir, yalnız saniyeler
  milisaniyeye iner.

### 1.2 Sesi olmayan filmde sanal BPM ızgarası

Müzik olmasa bile hareketleri görünmez bir vuruş ızgarasına oturtmak animasyona ritim verir. İnsan gözü düzenli aralıkla
gelen vurguları "müzikal" algılar. Rastgele aralıklarla gelen vurgular ise dağınık görünür. Izgara ayrıca sonradan müzik
eklemeyi kolaylaştırır: müziği aynı BPM'le üretmek ya da seçmek yeter.

```
vuruş (dörtlük) = 60 / BPM            120 BPM → 0.5 sn
sekizlik        = 30 / BPM            120 BPM → 0.25 sn
onaltılık       = 15 / BPM            120 BPM → 0.125 sn (24 fps'te 3 kare)
ölçü (4/4)      = 240 / BPM           120 BPM → 2 sn
```

Vurgu hiyerarşisi:
- **Vuruş başı (downbeat, ölçünün 1. vuruşu):** büyük değişim: dönüşün tepesi, iniş, kesme, renk değişimi.
- **Diğer vuruşlar:** temas, adım, göz kırpma, ikincil vurgu.
- **Sekizlik ara:** hazırlık. Asıl hareketten bir sekizlik önce başlayan hazırlık, vuruşu "beklenen" kılar.
- **Senkop:** bir vurguyu bilerek sekizlik kaydırmak sürpriz yaratır. Komedide gag'in karşılığı için kullan, her
  yerde kullanma.

Hangi tempo hangi ruh hâline uyar? Müzik psikolojisi araştırmaları hızlı tempoyu mutluluk ve canlılıkla, yavaş tempoyu
hüzün ve ağırlıkla ilişkilendirir. Sınırlar çalışmadan çalışmaya değişir; bir çalışma 60–76 BPM'i yavaş, 76–120'yi orta,
120 üstünü hızlı sayar. Mod (majör/minör) da tempo kadar etkilidir. Başlangıç tablosu:

| BPM | Vuruş | His | Örnek kullanım |
|---|---|---|---|
| 60 | 1.0 sn | ağır, törensel, keder | anma, ilahi, uzun tutmalar |
| 72 | 0.833 sn | tefekkür, nostalji | belgesel girişi, şiir |
| 80 | 0.75 sn | sakin anlatı | masal, yürüyüş, gün doğumu |
| 90 | 0.667 sn | rahat, güven veren | eğitim, açıklayıcı film |
| 96 | 0.625 sn | hafif, iyimser | ürün tanıtımı, karakter tanıtımı |
| 120 | 0.5 sn | canlı, enerjik | logo, müzik videosu, dans, komedi |
| 144 | 0.417 sn | telaş, heyecan | kovalamaca, aksiyon; vurguları her 2 vuruşa koy |

### 1.3 24 fps'te kare-tam tempolar

24 fps'te bir vuruş `1440 / BPM` karedir. Bu sayı tam sayı değilse vuruşlar karelerin arasına düşer ve hata birikir.
1440'ın bölenleri kare-tam tempolardır: **60 (24 kare), 72 (20), 80 (18), 90 (16), 96 (15), 120 (12), 144 (10)**; daha
hızlısı 160 (9) ve 180 (8). 120 BPM'de onaltılık bile tam sayıdır (3 kare). Bu yüzden 120 en rahat çalışılan ızgaradır.
Başka kare hızları için aynı hesap:

| fps | Formül | Kare-tam BPM'ler |
|---|---|---|
| 24 | 1440 / BPM | 60, 72, 80, 90, 96, 120, 144 |
| 25 | 1500 / BPM | 60, 75, 100, 125, 150 |
| 30 | 1800 / BPM | 60, 72, 75, 90, 100, 120, 150 |

60 ve 120 her üç kare hızında da kare-tamdır. Teslim kare hızı belli değilse bunlardan birini seç.

### 1.4 Key zamanlarını vuruşa yaslamak: `"8b"`

`film.py` spec'inde üst düzeye `"bpm"` ve isteğe bağlı `"beatOffset"` yazınca zamanlar vuruş cinsinden verilebilir:
`"t": "8b"` = 8 · 60 / bpm + beatOffset saniye. Kesirli vuruş yazılabilir: `"8.5b"` bir sekizlik sonrasıdır. Süre
alanları (`duration`, `hold`, `stagger`, `period`, `fadeIn`, `fadeOut` ...) da vuruş alır, ama onlara `beatOffset`
eklenmez, çünkü bunlar süredir, zaman noktası değil. Örnek: 5 sn'lik bir logo, 120 BPM, 30/40/30:

```json
{
  "svg": "logo.svg", "fps": 24, "bpm": 120, "beatOffset": 0.0,
  "duration": "10b",
  "tracks": {
    "amblem": {"pivot": "center", "keys": [
      {"t": "0b",   "scale": 0.92, "opacity": 0},
      {"t": "1b",   "scale": 1.0,  "opacity": 1, "ease": "easeOutCubic"},
      {"t": "2.5b", "scale": 1.0},
      {"t": "3b",   "scale": 0.94, "ease": "easeInSine"},
      {"t": "4b",   "scale": 1.12, "ease": "easeOutBack"},
      {"t": "6b",   "scale": 1.0,  "ease": "easeInOutSine", "hold": "4b"}
    ]},
    "yazi": [
      {"t": "6.5b", "opacity": 0}, {"t": "7b", "opacity": 1, "hold": "3b"}
    ]
  }
}
```

Okuma: kurulum 0–3 vuruş (1.5 sn), dönüş 3–7 vuruş (2 sn; 2.5–3 hazırlık, 4. vuruşta tepe), karşılık 7–10 vuruş
(1.5 sn; yazı belirir ve tutulur). Tepe (`4b`) ölçünün başına değil ama güçlü bir vuruşa düşer. Kesirli `2.5b` hazırlığı
bir sekizlik önceye koyar.

Kurallar:
- Müzik sonradan eklenecekse müzikteki ilk güçlü vuruşu (`t0`, `docs/yonetmenlik.md` §4.6) `beatOffset` olarak yaz; bütün
  key'ler kendiliğinden kayar.
- Çok sahneli spec'te zamanlar sahneye göredir. Sahne sürelerini tam vuruş ver (`"duration": "8b"`); böylece her sahne
  ızgaranın üstünde başlar. Bu durumda `beatOffset`'i 0 tut ve müziği `music` alanının `t`/`from` değerleriyle hizala.
- Kare-tam olmayan bir BPM verirsen `film.py` uyarır ve kare-tam listeyi yazar.

### 1.5 Kısma ve siluet testi

Animatörlerin eski testi: gözünü kısarak bak. Ayrıntı kaybolunca geriye değer kütleleri ve siluet kalır. Resim o hâlde de
okunuyorsa kompozisyon sağlamdır. Disney animatörleri pozu düz siyaha boyayıp aynı soruyu sorardı: eylem siluetten
anlaşılıyor mu? Kollar gövdenin önünde kalırsa siluet "patates" olur. Kolu gövdeden ayır, el siluetin dışına taşsın.

Testin üç sorusu:
1. Odak, bulanık görüntüde de ilk bakılan yer mi? (değer kontrastı odakta mı)
2. Figürün eylemi siluetten anlaşılıyor mu? (uzuvlar gövdeden ayrık, bakış yönü belli)
3. Ekrandaki yazı bulanık hâlde zeminden ayrılıyor mu? (§4.4)

Hareketli işte testi **dönüşün tepesindeki** karede ve **karşılığın tutma** karesinde yap. Bu iki kare filmin özüdür.

**paint-ai'de:**
- Spec'e `"bpm"` ekle, key'leri `"Nb"` ile yaz; `film.py --dump` saniyeye çevrilmiş zamanları gösterir.
- Hareketin üçlü yapısını `film.py spec.json x --strip t0 t1` şeridinde kontrol et: hazırlık var mı, tepe vuruşta mı,
  karşılık en az 0.5 sn tutuluyor mu?
- `render.py kare.png --check` sayfasındaki **kısık göz** karesi kısma testinin makinedeki karşılığıdır. Önemli kareleri
  önce `film.py spec.json kare.png --still T` ile al, sonra `--check` ile bak.

---

## 2. Üretim mühendisliği

### 2.1 id çakışması ve ad alanı (namespacing)

HTML'de `id` bütün belge için tektir. Aynı sayfaya iki satır içi (inline) SVG koyduğunda ikisi de `id="gok"` adlı bir
gradyan tanımlarsa, ikinci SVG'deki `fill="url(#gok)"` birinci SVG'nin gradyanını bulur. Gradyan, filtre, `clipPath`,
`mask`, `marker`, `pattern` ve `<use href="#...">` başvurularının hepsi bu sorundan etkilenir. Belirtiler:

- İkinci resim birincinin renklerini alır. Aynı adlı iki filtre varsa ikinci resim yanlış bulanıklıkla çizilir.
- Birinci SVG `display:none` ise (sekme, mobilde gizli blok) ona ait `<defs>` içindeki gradyan ve filtreler bazı
  tarayıcılarda hiç çizilmez. İkinci resim de boş ya da düz renk görünür.
- `aria-labelledby="baslik"` yanlış SVG'nin başlığını okur (§3.1).
- SVG içindeki `<style>` blokları da satır içi kullanımda **sayfa geneline** uygulanır. `.a { fill: red }` gibi bir
  kural sayfadaki başka öğeleri boyayabilir.

Çözüm, her SVG'nin bütün id'lerine ve bütün başvurularına (`url(#...)`, `href`, `xlink:href`, `aria-labelledby`,
`aria-describedby`, `begin="x.click"` gibi SMIL olay başvuruları) aynı ön eki eklemektir:

```svg
<!-- önce -->
<linearGradient id="gok">…</linearGradient>
<rect fill="url(#gok)"/>

<!-- sonra: svgexport.py --prefix kus- -->
<linearGradient id="kus-gok">…</linearGradient>
<rect fill="url(#kus-gok)"/>
```

Sınıf adları için de aynı kural geçerlidir: `<style>` kullanıyorsan seçicilere de ön ek ver ya da sunum özniteliklerini
(`fill="..."`) tercih et. Sunum öznitelikleri sayfaya sızmaz.

### 2.2 `preserveAspectRatio`: viewBox kutuya nasıl oturur?

SVG'nin `viewBox`'ı ile onu taşıyan kutunun en-boy oranı farklıysa bu öznitelik karar verir. Değer iki parçadır:
hizalama + `meet`/`slice`. Varsayılan `xMidYMid meet`'tir. `viewBox` yoksa etkisizdir.

| Değer | Davranış | CSS benzeri | Ne zaman |
|---|---|---|---|
| `xMidYMid meet` | Bütün viewBox görünür, boş kenar kalabilir | `object-fit: contain` | Logo, ikon, poster, açıklayıcı çizim |
| `xMidYMid slice` | Kutu tamamen dolar, taşan kırpılır | `object-fit: cover` | Tam genişlik hero arka planı, kapak |
| `xMidYMax slice` | Dolar, kırpma üstten yapılır, zemin hep görünür | `cover` + `bottom` | Manzara: yer çizgisi ve figürlerin ayağı kesilmesin |
| `xMidYMin slice` | Dolar, kırpma alttan yapılır | `cover` + `top` | Gökyüzü ve başlık üstteyse |
| `none` | Oran bozulur, iki eksende ayrı esner | `object-fit: fill` | Yalnız esneyebilen süs: dalga ayraç, zemin şeridi |

Hizalamanın dokuz kombinasyonu vardır (`xMin|xMid|xMax` × `YMin|YMid|YMax`). `slice` kullanırken odak ve yazı, kırpılacak
kenarlardan uzakta, merkezdeki güvenli dikdörtgende olmalıdır (§2.3). `none` ile esneyen bir şekilde kontur kalınlığı da
esner. Bunu önlemek için `vector-effect="non-scaling-stroke"` kullan (§2.4).

### 2.3 Çok formatlı teslim: güvenli alanlar

Yayın standardı SMPTE ST 2046-1, kadrajın içinde iki eşmerkezli dikdörtgen tanımlar: **aksiyon güvenli alanı**
genişlik ve yüksekliğin %93'ü, **başlık güvenli alanı** %90'ıdır (her kenardan %3.5 ve %5 iç pay). Modern ekranlar
artık eskisi kadar kırpmıyor. Yine de bu alanlar sosyal medya arayüzleri, yuvarlatılmış telefon köşeleri ve
yeniden kırpma için hâlâ en iyi başlangıçtır.

16:9 bir anayı (master) 9:16 ve 1:1 olarak da teslim edeceksen ortadan kırpılan dikdörtgenleri baştan hesapla.
1920×1080 tuval için:

| Alan | x, y, w, h (SVG birimi) |
|---|---|
| 16:9 aksiyon güvenli (%93) | 67, 38, 1786, 1004 |
| 16:9 başlık güvenli (%90) | 96, 54, 1728, 972 |
| 1:1 orta kırpma | 420, 0, 1080, 1080 |
| 1:1 başlık güvenli | 474, 54, 972, 972 |
| 9:16 orta kırpma | 656, 0, 608, 1080 |
| 9:16 başlık güvenli | 687, 54, 547, 972 |
| 9:16 + sosyal arayüz payı (üst %10, alt %20) | 687, 108, 547, 756 |

1280×720 tuvalde (paint-ai'nin 16:9 varsayılanı) bütün değerleri 2/3 ile çarp. Örneğin 9:16 orta kırpma
437.5, 0, 405, 720 olur.

Son satır **üç formatın ortak güvenli alanıdır**. Tek kompozisyonu üç formata kırpacaksan odak, yüz ve bütün yazı bu
dikdörtgende kalmalıdır. Bu alan ana kadrajın yalnız %20'si kadar olduğu için genelde daha iyi yol, her formata ayrı
kadraj kurmaktır (`docs/yonetmenlik.md` §8.7: "yeniden çerçevele, yalnızca kırpma"). Bunun için iki strateji var:

1. **Evrensel tuval.** Sahneyi 1920×1920 gibi kare ve taşma paylı bir tuvale çiz. 16:9 görünüm (0, 420, 1920, 1080),
   9:16 görünüm (420, 0, 1080, 1920), 1:1 görünüm (0, 0, 1920, 1920) olur. Her format kendi alanını gerçekten çizilmiş
   bulur, boş kenar kalmaz.
2. **Format başına kamera.** Aynı SVG ve aynı `tracks`, ama üç spec dosyası. Her birinde farklı `size` ve `camera`
   olur. SVG vektör olduğu için 9:16 kırpmayı 1080×1920'ye büyütmek kalite kaybettirmez. Raster kırpmadaki 1.78× bulanıklık
   burada yoktur.

```json
{"svg": "sahne.svg", "size": [1080, 1920], "fit": "cover",
 "camera": [{"t": 0, "view": [656, 0, 608, 1080]},
            {"t": 4, "view": [700, 120, 520, 924], "ease": "easeInOutSine"}]}
```

`film.py`'nin `fit` alanı `preserveAspectRatio`'nun karşılığıdır: `cover` = `slice`, `contain` = `meet`, `stretch` =
`none`.

### 2.4 `vector-effect="non-scaling-stroke"`

Normalde kontur kalınlığı da dönüşümlerle (scale, viewBox zoom) birlikte ölçeklenir. Kamera 2× yaklaşınca çizgiler 2×
kalınlaşır. Gerçek bir kamerada da böyle olur, bu yüzden çoğu sahnede doğru davranıştır.
`non-scaling-stroke` konturu ekran koordinatında hesaplar ve kalınlık her zoom'da aynı kalır. Spec beş değer tanımlar
ama tarayıcılarda yalnız `non-scaling-stroke` uygulanmıştır. `non-scaling-size`, `non-rotation` ve `fixed-position`
desteklenmez, bunları kullanma.

Ne zaman kullanılır:
- Harita rotası, diyagram, infografik çizgisi, ızgara, cetvel, ince çerçeve: zoom'da "kâğıt üstündeki kalem çizgisi"
  gibi sabit kalması gereken çizgiler.
- `preserveAspectRatio="none"` ile esneyen ayraçlar: kontur esnemeden kalır.
- Aynı `<use>` şablonunu çok farklı ölçeklerde çoğaltıyorsan (uzak ve yakın ağaç) ve kontur kalınlığının eşit kalmasını
  istiyorsan.

```svg
<path d="M80,600 C300,420 520,640 900,380" fill="none" stroke="#c0392b"
      stroke-width="3" stroke-dasharray="10 8" vector-effect="non-scaling-stroke"/>
```

Dikkat: `draw` (stroke-dash ile çizilerek belirme) key'iyle birlikte kullanırken çizgi uzunluğu ölçeğe göre hesaplandığı
için çizim sonu kayabilir. `--strip` ile kontrol et. Sahnenin geri kalanında kalınlığı ölçeklenen konturlar ile sabit
konturlar yan yana tutarsız görünebilir. Üslup kartıyla çelişiyorsa kullanma.

### 2.5 Dosya ve DOM bütçesi

Film için (MP4) SVG boyutu yalnız render süresini etkiler. Web'e giden SVG için ise bayt, düğüm sayısı ve filtre maliyeti
doğrudan kullanıcının yaşadığı şeydir.

**Ondalık hassasiyeti ve tuval boyutu.** Gereken hassasiyet, bir SVG biriminin ekranda kaç piksele denk geldiğine bağlıdır:

```
en büyük yuvarlama hatası (px) ≈ 0.5 · 10^(−ondalık) · (gösterim genişliği px / viewBox genişliği)
```

- 1280 birimlik sahne 2560 px'te gösteriliyorsa 1 ondalık yeter: hata en fazla 0.1 px.
- 24 birimlik ikon 96 px'te gösteriliyorsa 1 ondalıkta hata 0.2 px olur ve köşeler titrer. 2 ondalık kullan.
- Python üreticinin bastığı `123.456789` (10 karakter) ile `123.5` (5 karakter) arasındaki fark, 2.000 koordinatlık bir
  path'te yaklaşık 10 KB eder.

Kural: büyük tuvalli sahnelerde (≥ 1000 birim) `--precision 1`, küçük viewBox'lı ikon ve logolarda `--precision 2`.
Asıl çözüm, geometriyi en baştan büyük ve tam sayılı bir tuvalde çizmektir. Üreticide `round(x, 1)` kullan.

**Düğüm sayısı.** Lighthouse, sayfanın gövdesinde yaklaşık 800 düğümün üstünde uyarı, 1.400'ün üstünde hata verir. Satır
içi SVG'nin her öğesi bu sayıya dahildir. Kaba bütçeler:

| Kullanım | Bayt (sıkıştırmadan önce) | Düğüm | Filtre |
|---|---|---|---|
| Satır içi ikon | < 2 KB | < 30 | yok |
| Satır içi hero illüstrasyonu | < 100 KB | < 1.000 (sayfanın geri kalanıyla toplam < 1.400) | en fazla 1–2 küçük filtre |
| Bağımsız `.svg` (`<img>` ile) | < 300 KB | < 2.000 | büyük alanda animasyonlu filtre yok |
| Yalnız MP4'e gidecek sahne | sınır yok | sınır yok (render süresine bak) | serbest |

**`<use>` ile yeniden kullanım.** 30 öğeli bir ağacı 200 kez kopyalamak 6.000 düğüm eder. `<symbol>` ya da `<defs>`
içinde bir kez tanımlayıp 200 `<use>` ile çoğaltmak yaklaşık 230 düğüm eder. Renk farkı için içeride
`fill="currentColor"`, `<use>` üstünde `color` kullan (`docs/svg-teknikleri.md` §3.4).

**Filtre maliyeti.** `feGaussianBlur`, `feTurbulence` ve `feDisplacementMap`'in maliyeti filtre bölgesinin alanıyla
orantılıdır. Animasyonlu bir filtre her karede yeniden rasterleşir. Web'de tam tuval gren ya da bulanıklık yerine küçük
gruplara filtre ver, gren için tekrar eden küçük bir `<pattern>` kullan. MP4'te gren için zaten `film.py`'nin `grain`
alanı (ffmpeg) var.

**paint-ai'de:**
- `film.py` her sahnenin SVG'sini HTML'ye gömerken id'lere sahne başına ön ek verir (`s0-`, `s1-`...). Film ve `--html`
  oynatıcı için ayrıca bir şey yapma.
- Web'e ya da başka bir sayfaya gidecek bağımsız SVG için:
  ```
  python SKILL_DIR/scripts/svgexport.py scene.svg kus.svg --prefix kus- --title "Göçmen kuşlar" \
      --desc "Gün batımında güneye uçan leylek sürüsü." --precision 1 --reduced-motion --aspect meet
  ```
  Komut bütün id'leri ve başvurularını ad alanına alır, ondalıkları yuvarlar, `role="img"`, `<title>`, `<desc>` ve
  `aria-labelledby` ekler, istenirse `prefers-reduced-motion` CSS kuralını ekler, `preserveAspectRatio`'yu ayarlar ve
  önceki/sonraki bayt boyutunu yazar. Boyut bütçeyi aşıyorsa önce düğüm sayısını (`<use>`), sonra hassasiyeti düşür.
- Çok formatlı teslimde her format için ayrı spec yaz (`spec.16x9.json`, `spec.9x16.json`, `spec.1x1.json`), `tracks`
  ortak kalsın. Her formatın kapak karesini `--still` ile alıp `render.py --check` ile bak.

---

## 3. Erişilebilirlik

### 3.1 Anlamlı resim: `role="img"`, `<title>`, `<desc>`, `aria-labelledby`

Ekran okuyucu ve tarayıcı kombinasyonları üzerinde yapılan testlerde (Carie Fisher, Smashing Magazine) satır içi SVG için en
tutarlı sonuç veren desenler şunlardır: `role="img"` + `<title>` ya da `role="img"` + `<title>` + `aria-labelledby`.
Karmaşık resimlerde `<desc>` de eklenir ve `aria-labelledby` ikisine birden başvurur:

```svg
<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1280 720" lang="tr"
     role="img" aria-labelledby="kus-title kus-desc">
  <title id="kus-title">Göçmen kuşlar</title>
  <desc id="kus-desc">Gün batımında, Boğaz üzerinde güneye uçan bir leylek sürüsü.
    Önde tek bir yavru sürüden geri kalmış.</desc>
  …
</svg>
```

Kurallar:
- `<title>` kök `<svg>`'nin **ilk çocuğu** olsun. Kısa olsun: resmin adı, en fazla 5–8 kelime.
- `<desc>` resmin **anlamını** anlatsın, kodunu değil. "Mavi daire ve üç path" yanlış; "sürüden geri kalmış yavru"
  doğru. 1–3 cümle yeter.
- `role="img"` altındaki öğeler ekran okuyucuya kapalıdır. Resmin içindeki `<text>` (poster başlığı, tarih) okunmaz.
  Yazının taşıdığı bilgiyi `<title>` ya da `<desc>` içine de koy.
- `lang="tr"` ekran okuyucunun Türkçe telaffuz etmesini sağlar.
- `<img src="kus.svg" alt="...">` ile kullanılıyorsa açıklamayı `alt` taşır. Testlerde `<img>` için `role="img"` + `alt`
  en güvenilir desendir.
- Uzun açıklamalı resimlerde (infografik, harita) bilgiyi ayrıca sayfada metin olarak da ver. SVG kodunun içine gömülü
  metne herkes ulaşamaz.

### 3.2 Süs resmi: gizle

Yalnız süs olan SVG (arka plan deseni, ayraç, tekrar eden ikon yanında zaten yazı varsa) ekran okuyucudan gizlenir:

```svg
<svg aria-hidden="true" focusable="false" viewBox="0 0 400 20">…</svg>
<!-- ya da --> <img src="ayrac.svg" alt="">
```

`alt` özniteliğini hiç yazmamak, boş `alt=""` yazmakla aynı şey değildir. Eksik `alt` durumunda bazı okuyucular dosya
adını okur.

### 3.3 `prefers-reduced-motion`: CSS ve SMIL farkı

Kullanıcı işletim sisteminde "hareketi azalt" ayarını açtıysa `@media (prefers-reduced-motion: reduce)` eşleşir.
Vestibüler bozukluğu olan kişilerde büyük ölçekli hareket, paralaks ve zoom baş dönmesi ve bulantı yapabilir.

**CSS animasyonları** bu sorguyla kolayca durdurulur:

```css
@media (prefers-reduced-motion: reduce) {
  .kus, .bulut { animation: none !important; transition: none !important; }
}
```

**SMIL** (`<animate>`, `<animateTransform>`, `<animateMotion>`) CSS'in denetiminde değildir. `animation: none` SMIL'i
durdurmaz. Seçenekler:

1. **Başlatmayı JS'e bırak.** Animasyonu `begin="indefinite"` ile yaz. Hareket istenmiyorsa hiç başlatma:
   ```svg
   <animateTransform id="kanat" attributeName="transform" type="rotate"
                     values="0 0 0;-18 0 0;0 0 0" dur="0.6s" repeatCount="6" begin="indefinite"/>
   <script>
     if (!matchMedia('(prefers-reduced-motion: reduce)').matches)
       document.getElementById('kanat').beginElement();
   </script>
   ```
2. **Duraklat ve anlamlı kareye git.** `svg.pauseAnimations()` bütün SMIL animasyonlarını durdurur,
   `svg.setCurrentTime(t)` saati istenen ana taşır. Durdurduğun karenin **karşılık pozu** olmasına dikkat et (§1.1).
   Boş ilk kare değil, hikâyenin sonucu görünsün:
   ```js
   const svg = document.querySelector('#kus-svg');
   if (matchMedia('(prefers-reduced-motion: reduce)').matches) { svg.pauseAnimations(); svg.setCurrentTime(4.2); }
   ```
3. **JS yoksa (`<img>` ya da CSS arka planı):** SVG'nin içindeki `<style>` bloğunda medya sorgusuyla animasyonlu grubu
   gizle, statik bir grubu göster. Medya sorguları resim bağlamında da çoğu tarayıcıda değerlendirilir. Hedef tarayıcıda
   dene:
   ```css
   .statik { display: none }
   @media (prefers-reduced-motion: reduce) { .canli { display: none } .statik { display: inline } }
   ```

Hareketi azaltmak hareketi tamamen yok etmek demek değildir. Opaklık geçişi ve renk değişimi genelde sorun yaratmaz.
Asıl sorunlu olanlar büyük öteleme, zoom, dönme ve paralakstır. Azaltılmış sürümde bunları bir çapraz geçişe çevirmek iyi
bir orta yoldur.

### 3.4 WCAG 2.2.2: 5 saniyeden uzun hareket durdurulabilmeli

WCAG 2.2 başarı ölçütü 2.2.2 (Duraklat, Durdur, Gizle; A düzeyi): otomatik başlayan, **5 saniyeden uzun süren** ve başka
içerikle yan yana sunulan hareketli, yanıp sönen ya da kayan içerik için kullanıcıya duraklatma, durdurma ya da gizleme
yolu verilmelidir. Fareyle üstüne gelme, odaklanma ya da kaydırarak görünür alana sokma ile tetiklenen içerik de
"otomatik başlayan" sayılır. Yalnız odaklanınca duran bir animasyon bu ölçütü karşılamaz. Tek başına sunulan içerik
(tam sayfa yükleme ekranı gibi) ve hareketin özünde olduğu içerik bu kuralın dışındadır.

Web'e giden animasyonlu SVG için pratik:
- **Toplamı 5 sn'nin altında tut ve son pozda dur:** `dur="1.2s" repeatCount="4"` (4.8 sn) ve `fill="freeze"`. En
  temiz çözüm budur. Karşılık pozu son kare olur.
- **Sonsuz döngü gerekiyorsa** görünür bir duraklat düğmesi ver: SMIL için `pauseAnimations()` / `unpauseAnimations()`,
  CSS için `animation-play-state: paused`.
- Video (MP4) bir oynatıcı içinde sunulur. Oynatıcının kendi duraklat düğmesi ölçütü karşılar. `autoplay` + `loop` +
  denetimsiz arka plan videosu ise karşılamaz.

### 3.5 WCAG 2.3.1: saniyede 3 flaştan fazla yok

Ölçüt 2.3.1 (A düzeyi): içerik herhangi bir 1 saniyelik dilimde **3'ten fazla flaş** içermemelidir. Yoksa flaşın alanı ve
parlaklığı eşiklerin altında kalmalıdır. Tanımlar:
- **Genel flaş:** göreli parlaklığın en az %10 artıp azalması (ya da tersi), koyu durumun 0.80'in altında olması.
- **Kırmızı flaş:** doygun kırmızıyı içeren karşıt geçiş çifti. Ayrıca sıkı tutulur.
- **Alan eşiği:** eşzamanlı flaş, herhangi bir 10°'lik görme alanının %25'ini geçmemeli. Bu, 1024×768 ekranda yaklaşık
  341×256 px'lik bir bloğa, yani ekran alanının yaklaşık %11'ine denk gelir.

Filmde sorun çıkaran tipik efektler: şimşek, silah ağzı ışığı, strob, hızlı beyaz geçiş (`fadewhite`) dizileri, yanıp
sönen uyarı ışığı. Bunlar için:
- Bir saniyede en fazla 2 flaş yap. Art arda şimşekler arasında en az 0.4 sn bırak.
- Tam kare beyaz yerine kısmi parlama kullan: kadrajın bir köşesinde, alanın %10'undan küçük.
- Parlaklık farkını azalt: siyahtan beyaza değil, koyu laciverde ve açık griye.
- Doygun kırmızı yanıp sönme hiç kullanma.

**paint-ai'de:**
- `svgexport.py --title ... --desc ...` §3.1 desenini kurar ve `aria-labelledby` dahil bütün id'leri ön ekle tutarlı tutar.
  `--title` vermediğin SVG'yi web'e anlamlı resim olarak gönderme. Süs ise `aria-hidden="true"` ver.
- `svgexport.py --reduced-motion` CSS animasyonlarını ve geçişlerini durduran kuralı ekler. SMIL içeren SVG'de buna ek
  olarak §3.3'teki 1. ya da 3. yolu uygula.
- MP4 teslimde erişilebilirlik altyazıdır: `film.srt` her zaman teslim paketinde olsun (diyalog varsa). Flaş içeren
  sahneyi `--strip` ile 0.1 sn adımla incele ve 1 saniyedeki flaş sayısını say.

---

## 4. Tipografi ve font güvenliği

### 4.1 `<img>` içindeki SVG neden Google Fonts'u yüklemez?

SVG bir **resim** olarak kullanıldığında (`<img src>`, CSS `background-image`, `<picture>`, favicon) tarayıcı onu
kum havuzunda (sandbox) çalıştırır: JavaScript kapalıdır ve **dış kaynaklar yüklenmez**. Dış stil dosyaları, resimler ve
fontlar bu kapsamdadır. SVG içine yazılmış `@import url(https://fonts.googleapis.com/...)` ya da harici `@font-face` sessizce
yok sayılır ve metin yedek fonta düşer. Yalnız `data:` URL'leriyle gömülü kaynaklar çalışır. Bu kısıtlar SVG doğrudan
açıldığında ya da `<iframe>`, `<object>`, `<embed>` ile belge olarak gömüldüğünde uygulanmaz. Satır içi SVG ise sayfanın
yüklediği fontları zaten kullanır.

Sonuç: tasarımcının ekranında güzel görünen SVG, `<img>` ile yayınlandığında Times New Roman'a düşebilir. Üstelik Türkçe
harfler için ayrı bir tuzak vardır: seçilen font `ğ` ya da `İ` içermiyorsa tarayıcı **yalnız o harfi** başka bir fonttan
alır ve kelime "kesip yapıştırılmış" gibi görünür.

### 4.2 Seçenekler

**A. Sistem font yığını (sıfır bayt).** Her işletim sisteminde bulunan ve Latin Extended-A kapsayan (ğ, Ğ, ş, Ş, ı, İ, ç,
ö, ü) fontlar:

```
Sans:  font-family="system-ui, 'Segoe UI', Roboto, 'Helvetica Neue', 'Noto Sans', 'DejaVu Sans', Arial, sans-serif"
Serif: font-family="Georgia, Cambria, 'Times New Roman', 'Noto Serif', 'DejaVu Serif', serif"
Mono:  font-family="ui-monospace, 'SF Mono', Menlo, Consolas, 'DejaVu Sans Mono', monospace"
```

Segoe UI (Windows), San Francisco (`system-ui` ile macOS/iOS), Roboto (Android), Noto ve DejaVu (Linux) Türkçe glifleri
içerir. Yığının sonu her zaman genel aile (`sans-serif`) olsun. `system-ui` bazı dil ayarlarında beklenmedik fontlar
seçebilir. Görünüm kritikse `'Segoe UI'` gibi adlarla başla.

**Türkçe büyük harf tuzağı.** CSS `text-transform: uppercase` dile duyarlıdır. `lang="tr"` yoksa "istanbul" →
"ISTANBUL" olur (noktasız I). Kök `<svg>`'ye `lang="tr"` ver ya da büyük harfi metne doğrudan yaz ("İSTANBUL").

**B. Alt küme fontu base64 olarak gömmek.** Marka fontu şartsa yalnız kullanılan harfleri içeren bir alt küme üret ve
`data:` URL olarak göm. Başlık için 40–80 glif, WOFF2 biçiminde genelde 5–15 KB eder. Base64 kodlama bunu yaklaşık %33
büyütür.

```
pyftsubset Marka.ttf --text="Göçmen Kuşlar 2026" --flavor=woff2 --output-file=baslik.woff2
```

```svg
<style>
  @font-face { font-family: "MarkaBaslik";
    src: url(data:font/woff2;base64,d09GMgABAAAA…) format("woff2"); }
  .baslik { font-family: "MarkaBaslik", Georgia, serif; }
</style>
```

Fontun lisansı gömmeye izin vermeli. SIL Open Font License (Google Fonts'taki fontların çoğu) izin verir. Ticari
fontların çoğu web gömme için ayrı lisans ister. Lisansı `CREDITS.md`'ye yaz. Metin değişirse alt kümeyi yeniden üret,
yoksa yeni harf yedek fonta düşer.

**C. Metni path'e çevirmek.** Font bağımlılığını tamamen ortadan kaldırır:
- Inkscape 1.x: `inkscape in.svg --export-text-to-path --export-plain-svg --export-filename=out.svg`
- fontTools: glif konturları `SVGPathPen` ile path verisine çevrilebilir. Ancak harf aralığı (kerning) ve bitişik harf
  biçimlendirmesi (shaping) için ek iş gerekir (ör. HarfBuzz).

Bedeli: metin seçilemez ve aranamaz, ekran okuyucu okuyamaz (§3.1'deki `<title>`/`<desc>` artık şarttır), dosya büyür.
Kısa logo ve başlıklar için uygundur, paragraf için değil. **paint-ai bu dönüşümü yapan bir araç içermez.** Gerekiyorsa
kullanıcının Inkscape'ini kullan ya da kullanıcıya önerin.

### 4.3 MP4 için bunların hiçbiri gerekmez

`film.py` ve `render.py` SVG'yi Chromium'da satır içi olarak çizer ve render makinesinde **kurulu** fontları kullanır.
Kum havuzu kısıtı yoktur. Kare bir kez rasterleştikten sonra videoda font kalmaz. Dikkat edilecek iki şey var:
- Font render makinesinde kurulu değilse Chromium sessizce yedeğe düşer. Yazılı kareyi `--still` ile alıp mutlaka gözle
  kontrol et.
- Ağdan font çekmeye (Google Fonts `@import`) güvenme. Render anında ağ yoksa ya da yavaşsa ilk kareler yedek fontla
  çizilir ve deterministiklik bozulur. Fontu kur ya da §4.2-B ile göm.

### 4.4 Yazıyı yerleştirme: negatif alan, kontrast, ayırma

**Yer.** Yazı resmin en az ayrıntılı, en düşük kontrastlı bölgesine, yani negatif alana konur: gökyüzü, düz duvar,
deniz, sis. Yazı odakla çakışmasın ve figürün bakış yönündeki boşluğa girmesin. Bakış alanı figürün kendi alanıdır.
Kompozisyonu tasarlarken yazı kutusunu da `scene.py` planındaki kutulara ekle (SKILL §3A, 1b).

**Kontrast (WCAG 2.2).** Kontrast oranı `(L1 + 0.05) / (L2 + 0.05)` formülüyle hesaplanır; L göreli parlaklıktır.

| Düzey | Normal metin | Büyük metin (≥ 24 px ya da ≥ 18.66 px kalın) |
|---|---|---|
| AA (1.4.3) | **4.5 : 1** | **3 : 1** |
| AAA (1.4.6) | 7 : 1 | 4.5 : 1 |
| Metin dışı öğe (1.4.11: ikon, grafik çizgisi) | 3 : 1 | — |

Somut örnek: beyaz zemin üstünde AA'yı geçen en açık gri `#767676`'dır (4.54:1). `#777777` 4.48:1 ile kalır.

Resim üstündeki yazıda kontrast **en kötü noktada** ölçülür. Gradyanlı gökyüzünde yazının açık ucunda kalan harf, ortadaki
harften daha az kontrastlı olabilir.

SVG'de bir tuzak daha var: `font-size` SVG birimiyle ölçülür, ekran pikseliyle değil. 1920 birimlik tuvalde 24 birimlik
yazı, resim 480 px genişlikte gösterilince **6 px** olur. "Büyük metin" eşiğini teslim boyutuna göre hesapla:
`ekran px = font-size × gösterim genişliği / viewBox genişliği`. `docs/yonetmenlik.md` §4.5 ve SKILL'deki "480 px genişlikte
de okunmalı" kuralı bundandır.

**Ayırma teknikleri** (kontrast yetmezse, ucuzdan pahalıya):

1. **Kontur + `paint-order`.** Yazının etrafına zeminle zıt renkte kontur çiz. `paint-order="stroke"` konturu dolgunun
   altına koyar, harf incelmez. Kontur genişliği font boyunun yaklaşık %8–12'si olsun:
   ```svg
   <text x="640" y="660" font-size="48" fill="#fff" stroke="#1a1a2e" stroke-width="5"
         stroke-linejoin="round" paint-order="stroke" text-anchor="middle">Göçmen Kuşlar</text>
   ```
2. **Perde gradyanı (scrim).** Yazının arkasına, kenardan içe doğru şeffaflaşan koyu bir gradyan koy. Alt bant için alt
   %30'luk alanda siyahı %0'dan %55–65 opaklığa çıkar. Resmin geri kalanı etkilenmez, değer planı korunur:
   ```svg
   <linearGradient id="perde" x1="0" y1="0" x2="0" y2="1">
     <stop offset="0" stop-color="#000" stop-opacity="0"/>
     <stop offset="1" stop-color="#000" stop-opacity="0.6"/>
   </linearGradient>
   <rect x="0" y="504" width="1280" height="216" fill="url(#perde)"/>
   ```
3. **Gölge.** `feDropShadow` (`dx="0" dy="2" stdDeviation="3"`, `flood-opacity="0.6"`) ya da daha ucuzu: aynı yazıyı
   koyu renkte 2 px kaydırarak altına bir kez daha yaz. Gölge yumuşak bir ayrım verir ama tek başına AA'yı nadiren
   kurtarır. Kontur ya da perdeyle birlikte kullan.
4. **Zemini değiştir.** En iyi ayırma, çizimin kendisini düzeltmektir: yazının arkasındaki bölgenin değerini sadeleştir,
   ayrıntıyı azalt, atmosferik perspektifi artır. Zaten yazı için negatif alan bırakılmalıydı.

**paint-ai'de:**
- `svglint.py` yazı kontrastını WCAG'a göre denetler: normal metinde AA 4.5:1, büyük metinde (≥ 24 px ya da ≥ 18.66 px
  kalın) 3:1. Ölçüm, yazının altındaki **render edilmiş zemine** göre yapılır. Bu yüzden gradyan ve resim üstündeki yazı
  da gerçek değeriyle ölçülür. Uyarı gelirse önce yeri, sonra §4.4'teki ayırma tekniklerini dene.
- Film yazıları için (`titles`, `subtitles`) `subtitleStyle.bg` ve `titles[].bg` zaten bir perde verir. Bunu kaldırırsan
  kontrastı `--still` karesi üzerinde yeniden kontrol et.
- Teslim SVG'si `<img>` ile kullanılacaksa ya sistem font yığını ya da gömülü alt küme kullan. Harici font URL'si bırakma.

---

## 5. İnteraktif hareket ve durum makinesi

### 5.1 Sıçramasız geçiş: baştan başlatma, bulunduğun yerden geri dön

Etkileşimli bir illüstrasyon (buton maskotu, hover'da açılan çiçek, tıklanınca zıplayan karakter) bir **durum
makinesidir**: boşta (idle) → üstünde (hover) → etkin (click/active). En sık yapılan hata, her olayda animasyonu baştan
başlatmaktır. Fare hover animasyonunun yarısında çıkarsa ve "geri" animasyonu tam açık pozdan başlarsa çiçek bir karede
tam açılıp sonra kapanır. Bu bir sıçramadır.

Kurallar:
1. **Bulunduğun zamandan ters yöne oyna.** Hover 0.6 sn'lik bir segmentse ve fare 0.25'inci saniyede çıktıysa, ters oynatma
   0.25'ten başlar ve 0.25 sn sürer. CSS geçişleri (`transition`) bunu kendiliğinden yapar. Web Animations API'de
   `animation.reverse()` mevcut konumdan geri oynatır. Kendi zaman çizelgende oynatma başını (`t`) ve yönü tut, `t`'yi
   asla sıfırlama.
2. **Kavşak pozları eşleşsin.** Boşta döngüsünün başlangıç pozu, hover segmentinin ilk pozu ve click segmentinin ilk ve
   son pozu **aynı nötr poz** olsun. O zaman segmentler arasında geçiş anında hiçbir şey zıplamaz. Döngü nötr pozdan
   uzaktayken hover gelirse ya kısa bir ara geçişle (0.15–0.25 sn) nötre dön ya da boşta döngüsünü genliği küçük tut ki
   fark görünmesin.
3. **Asimetrik süre.** Tepki hızlı, geri dönüş yumuşak olsun. Hover girişi 150–300 ms, çıkışı biraz daha uzun ama
   `ease-out` ile. NN/g'nin UI aralığı (100–400 ms) burada da geçerlidir.
4. **Click bir kez oynar ve boşta durumuna döner.** Click sırasında gelen yeni hover/leave olaylarını segment bitene kadar
   kuyruğa al. Yarıda kesilen click, kesildiği yerden sıçrar.

```json
"interactive": {
  "idle":  [0.0, 4.0],
  "hover": [4.0, 4.6],
  "click": [4.6, 6.2]
}
```

Bu spec'te 0–4 sn boşta döngüsüdür (nefes, göz kırpma; 4.0'daki poz 0.0'dakine eşit). 4.0–4.6 hover segmentidir: ileri
oynar ve 4.6'da tutulur, fare çıkınca bulunduğu yerden 4.0'a geri oynar. 4.6–6.2 click segmentidir: bir kez oynar,
6.2'deki poz nötr pozdur ve oynatıcı boşta döngüsüne döner.

### 5.2 Kaydırmayla sürülen animasyon (scroll-driven)

Kaydırmayla sürülen hikâyede zaman saatle değil, sayfanın kaydırma konumuyla ilerler. Kullanıcı durunca film de durur;
geri kaydırınca geri oynar. Hikâyenin hızını okur belirler.

**Yerel CSS: `animation-timeline`.** CSS Scroll-driven Animations modülü iki zaman çizelgesi tanımlar:
- `scroll()`: bir kaydırma kabının ilerlemesi (`scroll(root block)` = sayfanın dikey kaydırması).
- `view()`: bir öğenin görünür alandan geçişi. `animation-range` ile aralık seçilir (`entry`, `cover`, `contain`, `exit`).

Destek durumu (Aralık 2026): Chrome ve Edge 115'ten (Temmuz 2023), Safari 26'dan (Eylül 2025) beri destekliyor.
Firefox 159 ile (27 Ekim 2026) varsayılan olarak açıldı ve özellik MDN'de "Baseline newly available" oldu. Yeni olduğu
için eski tarayıcılar uzun süre ortada kalacak. Her zaman `@supports` ile koru:

```css
@supports (animation-timeline: view()) {
  #kus {
    animation: uc 1ms linear both;      /* kısaltma önce gelir: animation-timeline'ı sıfırlar */
    animation-timeline: view();
    animation-range: entry 10% cover 60%;
  }
}
@keyframes uc { from { transform: translate(-200px, 40px) } to { transform: none } }
@media (prefers-reduced-motion: reduce) { #kus { animation: none } }
```

İki tuzak: `animation-timeline` kısaltmadan **sonra** yazılmalıdır, yoksa kısaltma onu sıfırlar. Bazı motorlar sıfır
olmayan bir `animation-duration` ister; `1ms` yazmak güvenlidir.

**JS yedeği: kaydırma ilerlemesini `t`'ye eşlemek.** Uzun ve çok katmanlı bir film için CSS keyframe'leri yetmez. Zaten
deterministik bir `applyFrame(t)` olduğu için kaydırma ilerlemesini (0–1) filmin süresine eşlemek yeter:

```js
const sahne = document.querySelector('#hikaye');           // yüksekliği ör. 400vh, içindeki svg sticky
let hedef = 0, t = 0;
addEventListener('scroll', () => {
  const r = sahne.getBoundingClientRect();
  const p = Math.min(1, Math.max(0, -r.top / (r.height - innerHeight)));
  hedef = p * SURE;                                         // SURE = filmin saniyesi
}, { passive: true });
const azalt = matchMedia('(prefers-reduced-motion: reduce)').matches;
(function dongu() {
  t = azalt ? hedef : t + (hedef - t) * 0.15;             // yumuşatma; azaltılmış harekette doğrudan atla
  applyFrame(t); requestAnimationFrame(dongu);
})();
```

Yumuşatma katsayısı (0.1–0.2), fare tekerleğinin basamaklı kaydırmasını akıcı hâle getirir. Yüksekliği hikâyenin
uzunluğuna göre ayarla: okurun bir ekran kaydırmasına 1.5–3 sn film düşsün. 20 sn'lik film için yaklaşık 700–1300vh.
Kaydırmayı ele geçirme (scroll-jacking), yani tekerleği yakalayıp sayfayı kendin kaydırma. Tarayıcının kaydırmasını oku,
değiştirme.

**Erişilebilirlik notu.** Kaydırmayla sürülen hareket kullanıcı durunca durur, bu yüzden 2.2.2'nin "5 sn" sorunu
doğrudan doğmaz. Ama kaydırınca görünür alana girip **kendi kendine** oynayan bir döngü otomatik başlayan içerik sayılır.
WCAG 2.3.3 (AAA, etkileşimden doğan animasyon) kaydırmaya bağlı büyük hareketin kapatılabilmesini önerir.
`prefers-reduced-motion` altında paralaksı kapat, zoom'u kesmeye çevir.

### 5.3 Hangisi ne zaman?

| İhtiyaç | Araç |
|---|---|
| Tek öğenin görünür alana girerken belirmesi, ilerleme çubuğu, basit paralaks | CSS `animation-timeline: view()/scroll()` (+ `@supports`) |
| Çok katmanlı, kameralı hikâyenin kaydırmayla oynatılması (sessiz) | paint-ai `--html --scroll` (JS, `applyFrame(t)`) |
| Buton maskotu, hover/click tepkisi, boşta döngüsü | paint-ai `interactive` durum makinesi ya da küçük işte CSS `transition` |
| Logo, ikon döngüsü, JS'siz bağımsız `.svg` | SMIL (toplam ≤ 5 sn ya da duraklat düğmesi, §3.4) |
| Sosyal medya, sunum, her yerde aynı görünmesi gereken iş | MP4 (`film.py`) |

**paint-ai'de:**
- Kaydırmayla sürülen hikâye: `python SKILL_DIR/scripts/film.py spec.json hikaye.html --html --scroll`. Oynatıcı sayfa
  kaydırmasını filmin zamanına eşler. Aynı spec MP4 de üretir, ikisi kare kare aynıdır. Kaydırma ve `interactive`
  oynatıcıları sessizdir (ses geri sarmayı izleyemez); sesli web sürümü için düz `--html` kullan.
- Etkileşimli illüstrasyon: spec'e `"interactive": {"idle": [t0, t1], "hover": [t0, t1], "click": [t0, t1]}` yaz ve
  `--html` ile dışa aktar. Boşta döngüsü tekrar eder; hover ileri oynayıp tutar, ayrılınca geri oynar; click segmentini
  bir kez oynatıp boşta durumuna döner.
- Segment sınırlarındaki pozları `film.py spec.json x.png --still T` ile al ve yan yana koy (`idle` başı/sonu, `hover`
  başı, `click` başı/sonu). Hepsi aynı nötr poz olmalı. Değilse geçişte sıçrama görürsün.
- Boşta döngüsü sonsuzdur ve 5 sn'den uzunsa sayfaya yerleştirirken duraklatma yolu ver ya da döngüyü küçük genlikli
  tut (nefes, göz kırpma). Büyük hareketi hover ve click'e sakla.

---

## 6. Otonom QA döngüsü

### 6.1 `qa.py` kontrol listesi

`qa.py` tek komutla `svglint`'i, `render.py --check` sayfasını ve spec doğrulamasını çalıştırıp geçti/kaldı listesi basar.
Her maddenin ne anlama geldiği ve kalınca ne yapılacağı:

| Madde | Neyi denetler | Kalırsa |
|---|---|---|
| viewBox içinde | id'li katmanlar kadrajın dışına taşmıyor | Koordinat kaymasını düzelt ya da kamera kadrajını genişlet |
| Kopuk `url(#id)` yok | Her `url(#x)`, `href="#x"` ve `aria-labelledby` başvurusu var olan bir id'ye gidiyor | Yazımı düzelt; ad alanı verdiysen başvuruları da ön ekle |
| Yinelenen id yok | Her id bir kez tanımlı | Üreticide sayaçla benzersiz id üret (`f"{ad}-{i}"`) |
| Döndürülen katmanların pivotu var (elle bak; `qa.py` denetlemez) | Spec'te `rotate` key'i olan her katmanın `pivot`'u, `data-pivot`'u ya da `(0,0)` orijinli grubu var | Parçayı pivotu `(0,0)`'da olacak şekilde çiz ya da `"pivot": [x, y]` ver |
| Yazı kontrastı | AA: normal 4.5:1, büyük 3:1, render edilmiş zemine göre | §4.4: yer, kontur, perde, gölge |
| Değer / siluet okunurluğu | Değer dağılımı ve kısık göz karesi | Odakta kontrastı artır, uzuvları gövdeden ayır (§1.5) |
| Okuma süresi | Altyazı ≥ max(1.8 sn, konuşma + 0.6 sn), başlık kartı ≥ 4 sn | Süreyi uzat ya da cümleyi böl (`docs/yonetmenlik.md` §4.5) |
| Eksik id (spec) | Spec'teki her track ve katman adı SVG'de var | Adı düzelt ya da SVG'ye `<g id>` ekle |
| Ses yüksekliği | `--mp4` verilince çıktı −14 LUFS ±1.5 | Spec'e `"loudness": -14` ekle, müzik `volume` değerini düşür |

```
python SKILL_DIR/scripts/qa.py scene.svg --focus x,y,w,h    # tek resim: lint + check sayfası + kontrast + odak
python SKILL_DIR/scripts/qa.py spec.json --mp4 film.mp4     # film: sahne SVG'lerine lint + spec (okuma süresi) + orta kare (eksik id, JS) + MP4 süresi ve LUFS
python SKILL_DIR/scripts/qa.py spec3d.json --mp4 film.mp4   # 3D film: film3d --dump + orta kare (model, klip, kemik, WebGL) + kadraj tablosu + MP4
```

Liste "geçti" dese bile görme işi bitmez. `qa.py` yapısal hatayı bulur, güzelliği ölçmez. Check sayfasını yine Read ile aç.

### 6.2 Render edilemiyorsa: statik yedek kontrol listesi

Chromium ya da Playwright yoksa (`doctor.py` eksik gösterirse) render ve geometri tabanlı kontroller çalışmaz. O zaman en
azından dosyayı metin olarak denetle. Bu liste görmenin yerini tutmaz. Kullanıcıya "render edilmedi, yalnız statik
kontrol yapıldı" diye söyle.

1. **İyi biçimli XML:** dosya bir XML ayrıştırıcıyla hatasız açılıyor. Tek kök `<svg>`, `xmlns="http://www.w3.org/2000/svg"`
   var. `&` karakteri `&amp;` olarak yazılmış.
2. **Dengeli etiketler:** her `<g>` kapanmış, `<defs>` içinde görünür içerik kalmamış. Üreticide `gopen`/`gclose` çiftleri
   eşit sayıda.
3. **Başvurulan her id var:** `url(#…)`, `href="#…"`, `aria-labelledby`, SMIL `begin="x.end"` hedefleri tanımlı. Hiçbir
   id iki kez tanımlı değil.
4. **Sayılar sonlu:** hiçbir öznitelikte `NaN`, `Infinity`, `undefined`, `None` yok. Bunlar genelde Python'da sıfıra
   bölmeden ya da boş listeden gelir.
5. **Animasyonlu her dönmenin pivotu var:** spec'te `rotate` alan her katman için pivot verilmiş ya da grup
   `translate(...)` ile pivotu `(0,0)`'a getirilerek çizilmiş. SMIL `rotate`'te merkez değerleri (`values="0 cx cy;…"`)
   yazılmış.
6. **viewBox dört sonlu sayı**, genişlik ve yükseklik pozitif. Kaba bir taşma denetimi için en büyük ve en küçük
   koordinatları viewBox ile karşılaştır.
7. **Spec tarafı:** her track adı SVG'de id olarak geçiyor. Key `t` değerleri artan sırada. `duration` son key'den büyük.
   `"8b"` biçimli zamanlar varsa üst düzeyde `bpm` tanımlı.

Bu kontroller için birkaç satırlık bir Python yeter (yalnız standart kütüphane):

```python
import re, sys, xml.etree.ElementTree as ET
src = open(sys.argv[1], encoding="utf-8").read()
root = ET.fromstring(src)                                   # 1–2: ayrışmazsa ParseError
ids = [e.get("id") for e in root.iter() if e.get("id")]
dup = {i for i in ids if ids.count(i) > 1}
refs = set(re.findall(r'url\(#([^)]+)\)', src)) | set(re.findall(r'href="#([^"]+)"', src))
print("yinelenen:", dup or "yok"); print("kopuk:", (refs - set(ids)) or "yok")
print("geçersiz sayı:", re.findall(r'"[^"]*\b(?:NaN|Infinity|undefined|None)\b[^"]*"', src)[:5] or "yok")
```

### 6.3 Nasıl yinelemeli: tara → render et → bak → düzelt, en fazla N tur

Döngünün sırası:

```
qa.py (ilk tarama) → HATA'ları düzelt → render.py --check → Read ile bak → ölçütlere göre eleştir
   → en büyük 1–3 sorunu düzelt → qa.py → render → bak …  (en fazla N tur) → son doğrulama render'ı
```

Kurallar:
- **Önce yapı, sonra göz.** HATA düzeyindeki bulguları (kopuk başvuru, yinelenen id, NaN) render'a bakmadan düzelt.
  Bozuk başvurulu bir resme bakmak boşa giden bir turdur.
- **Tur başına en büyük 1–3 sorun.** Önem sırası: okunurluk (odak, siluet) → değer → kompozisyon → anatomi ve katman →
  yazı kontrastı → ayrıntı. Bir turda on küçük şeyi düzeltmek yeni hatalar doğurur ve neyin işe yaradığını gizler.
- **Tur sınırları.** SKILL'deki gibi: tek resimde en az 2, en fazla 4 tur. Filmde önizleme sonrası tek düzeltme turu, sonra
  tam render. Son doğrulama render'ı tura sayılmaz.
- **Aynı sorun iki turdur duruyorsa yaklaşımı değiştir.** Değeri ufak ufak kaydırmak yerine parçayı yeniden çiz, katman
  sırasını değiştir, kompozisyonu yeniden kutula. Üçüncü kez aynı düzeltmeyi deneme.
- **Gerilemeyi izle.** Her turdan sonra `qa.py` yeniden çalışsın. Önceki turda geçen bir madde kaldıysa son düzeltme
  onu bozmuştur. Önce onu geri al.
- **Durma koşulu.** `qa.py` temiz, ölçüt tablosu (SKILL §3A.7) geçiyor ve son turda yalnız zevk düzeyinde değişiklikler
  kaldıysa dur. N tura ulaştıysan ve hâlâ ciddi bir sorun varsa durup kullanıcıya göster, iki seçenek sun.
- **Kanıtla teslim et.** Son mesajda hangi kontrollerin geçtiğini (`qa.py` özeti) ve bilinen zayıf noktaları yaz. Render
  edilemediyse bunu açıkça söyle (§6.2).

**paint-ai'de:**
- Her resim ve her film için ilk ve son komut `qa.py`'dir. Arada `render.py --check`, `--crop`, `film.py --strip` ve
  `--still` ile bakılır.
- Web teslimi varsa son adım: `svgexport.py` → çıktı dosyası üzerinde yeniden `qa.py` (ad alanı ve yuvarlama sonrası
  kopuk başvuru kalmadığını görmek için) → bayt boyutunu §2.5 bütçesiyle karşılaştır.

---

## Kaynaklar

**Ritim ve hikâye**
- Nielsen Norman Group, "Executing UX Animations: Duration and Motion Characteristics": https://www.nngroup.com/articles/animation-duration/
- Tempo ve duygu: Hunter, Schellenberg ve Schimmack (2010): https://sites.utm.utoronto.ca/sites/sites.utm.utoronto.ca.glenn_website/files/download/HunterEtAl2010.pdf · Frontiers in Psychology (2018), tempo ve duygu: https://www.frontiersin.org/journals/psychology/articles/10.3389/fpsyg.2018.02118/full
- Siluet ve poz: Frank Thomas ve Ollie Johnston, *The Illusion of Life: Disney Animation* (1981), "Staging" bölümü
- Animasyon ilkeleri (staging, anticipation): https://en.wikipedia.org/wiki/Twelve_basic_principles_of_animation

**SVG mühendisliği**
- MDN, `preserveAspectRatio`: https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/preserveAspectRatio
- Sara Soueidan, "Understanding SVG Coordinate Systems and Transformations": https://www.sarasoueidan.com/blog/svg-coordinate-systems/
- CSS-Tricks, "How to Scale SVG": https://css-tricks.com/scale-svg/
- MDN, `vector-effect`: https://developer.mozilla.org/en-US/docs/Web/SVG/Reference/Attribute/vector-effect
- W3C SVG 2, Painting (vector effects): https://www.w3.org/TR/SVG2/painting.html
- SVGO, `prefixIds` ve `cleanupNumericValues` eklentileri: https://svgo.dev/docs/plugins/prefixIds/ · https://svgo.dev/docs/plugins/cleanupNumericValues/
- Chrome Lighthouse, "Avoid an excessive DOM size": https://developer.chrome.com/docs/lighthouse/performance/dom-size
- SMPTE ST 2046-1:2009 (güvenli alanlar): https://pub.smpte.org/doc/st2046-1/ · SMPTE RP 2046-2:2009: https://pub.smpte.org/latest/rp2046-2/rp2046-2-2009.pdf · NAB özeti: https://www.nab.org/xert/scitech/pdfs/tv031510.pdf
- Safe area (genel bakış): https://en.wikipedia.org/wiki/Safe_area_(television)

**Erişilebilirlik**
- Carie Fisher, "Accessible SVGs: Perfect Patterns For Screen Reader Users" (Smashing Magazine): https://www.smashingmagazine.com/2021/05/accessible-svg-patterns-comparison/
- CSS-Tricks, "Accessible SVGs": https://css-tricks.com/accessible-svgs/
- W3C SVG Accessibility API Mappings: https://www.w3.org/TR/svg-aam-1.0/
- WCAG 2.2: https://www.w3.org/TR/WCAG22/
- Understanding 2.2.2 Pause, Stop, Hide: https://www.w3.org/WAI/WCAG22/Understanding/pause-stop-hide.html
- Understanding 2.3.1 Three Flashes or Below Threshold: https://www.w3.org/WAI/WCAG22/Understanding/three-flashes-or-below-threshold.html
- Understanding 2.3.3 Animation from Interactions: https://www.w3.org/WAI/WCAG22/Understanding/animation-from-interactions.html
- Understanding 1.4.3 Contrast (Minimum): https://www.w3.org/WAI/WCAG22/Understanding/contrast-minimum.html · 1.4.6 Contrast (Enhanced): https://www.w3.org/WAI/WCAG22/Understanding/contrast-enhanced.html
- MDN, `prefers-reduced-motion`: https://developer.mozilla.org/en-US/docs/Web/CSS/@media/prefers-reduced-motion
- web.dev, "Animation and motion" (Learn Accessibility): https://web.dev/learn/accessibility/motion
- MDN, `SVGSVGElement.pauseAnimations()`: https://developer.mozilla.org/en-US/docs/Web/API/SVGSVGElement/pauseAnimations
- Primer, "Motion and animation": https://primer.style/accessibility/design-guidance/motion-and-animation

**Tipografi ve font**
- MDN, "SVG as an image" (resim bağlamındaki kısıtlar): https://developer.mozilla.org/en-US/docs/Web/SVG/Guides/SVG_as_an_image
- MDN, `paint-order`: https://developer.mozilla.org/en-US/docs/Web/CSS/paint-order
- MDN, `text-transform` (dile duyarlı büyük harf): https://developer.mozilla.org/en-US/docs/Web/CSS/text-transform
- fontTools `pyftsubset`: https://fonttools.readthedocs.io/en/latest/subset/index.html
- Inkscape komut satırı: https://inkscape.org/doc/inkscape-man.html
- Modern Font Stacks: https://modernfontstacks.com/
- SIL Open Font License: https://openfontlicense.org/

**Etkileşim ve kaydırma**
- MDN, CSS scroll-driven animations: https://developer.mozilla.org/en-US/docs/Web/CSS/Guides/Scroll-driven_animations
- W3C, Scroll-driven Animations taslağı: https://drafts.csswg.org/scroll-animations-1/
- Chrome for Developers, scroll-driven animations: https://developer.chrome.com/docs/css-ui/scroll-driven-animations
- WebKit, "A guide to Scroll-driven Animations with just CSS" (Safari 26): https://webkit.org/blog/17101/a-guide-to-scroll-driven-animations-with-just-css/
- InfoQ, Firefox 159 ve scroll-driven animations (Aralık 2026): https://infoq.com/news/2026/12/firefox-159-scroll-animations
- MDN, `Animation.reverse()`: https://developer.mozilla.org/en-US/docs/Web/API/Animation/reverse
