# Yönetmenlik — paint-ai ile film yönetmek

Bu belge **zanaat** belgesidir: hikâye, çekim, kurgu, ses, oyunculuk, renk. Teknik alanların tamamı başka yerde:
`docs/film-yapimi.md` (film.py spec'i, 12 ilke, kamera/hareket tarifleri), `docs/meshy-3d.md` §8 (film3d.py),
`docs/elevenlabs.md` (voice.py), `docs/lemo-opuscar-notlari.md` (iş akışı dersleri). Burada alanlar yalnızca **adıyla**
anılır; ayrıntısı için o belgelere git. Her bölüm `paint-ai'de:` satırlarıyla biter: kuralın spec alanına, CLI bayrağına
ya da iş akışı adımına karşılığı.

Kullanım: film isteği gelince §1–§2 ile tretmanı ve çekim listesini yaz, türüne uyan §8 tarifini aç, çekimleri §3–§4'e,
sesi §5'e göre kur, her aşamada §9'daki kontrol listesinden geç.

---

<!-- toc -->
## İçindekiler

- [1. Hikâye](#1-hikâye)
- [2. Tretman, çekim listesi, storyboard ve animatik](#2-tretman-çekim-listesi-storyboard-ve-animatik)
- [3. Sinematografi](#3-sinematografi)
- [4. Kurgu](#4-kurgu)
- [5. Ses tasarımı](#5-ses-tasarımı)
- [6. Performans ve animasyon oyunculuğu](#6-performans-ve-animasyon-oyunculuğu)
- [7. Renk ve ışık](#7-renk-ve-ışık)
- [8. Tür tarifleri](#8-tür-tarifleri)
- [9. Yönetmenin kontrol listeleri](#9-yönetmenin-kontrol-listeleri)
- [10. Kaynaklar](#10-kaynaklar)
<!-- /toc -->

## 1. Hikâye

### 1.1 Logline ve öncül

Logline tek cümledir, 25–50 kelimeyi geçmez ve dört parçası olur: **kahraman + istek + engel + bedel**. Kalıp:
"[Olay] olunca, [kahraman] [hedef] için [engel]e rağmen [eylem]; başaramazsa [bedel]." Engel en sık unutulan parçadır.
Engel yoksa hikâye de yoktur, yalnızca bir durum vardır.

- Kötü: "Bir yeniçerinin hayatı."
- İyi: "Devşirme kafilesine yazılan on iki yaşındaki Andrea, annesinin verdiği haçı saklamak ister; ama her gece
  aranan bir koğuşta kalıyor."

**Öncül (premise)**, filmin savunduğu tek fikirdir ("sevgi ayrılığı da taşır", "hırs yalnızlık getirir"). Her çekim ya
bu fikri ilerletir ya da filmden çıkar. Pixar hikâye kurallarının sonuncusu da aynı şeyi söyler: hikâyenin özünü ve onu
en tasarruflu nasıl anlatacağını bil, gerisini oradan kur.

### 1.2 Yapı seçenekleri

Tretmana her zaman **3 aday yapı** yaz, birini gerekçesiyle seç. İlk akla gelen yapı çoğu zaman o üslubun klişesidir.

**a) Üç perde (çatışma eksenli).** Oranlar: kurulum %25, yüzleşme %50, çözüm %25. Önemli anlar:

| Beat | Oran | 60 sn'lik filmde | 120 sn'lik filmde |
|---|---|---|---|
| Kanca | 0–5% | 0–3 sn | 0–3 sn |
| Olağan dünya | 5–10% | 3–6 sn | 3–12 sn |
| Tetikleyici olay | ~10–12% | 6–7 sn | 12–14 sn |
| 1. perde dönemeci (karar) | ~25% | 15 sn | 30 sn |
| Orta nokta (yanlış zafer / ifşa) | ~50% | 30 sn | 60 sn |
| En dip an | ~75% | 45 sn | 90 sn |
| Doruk | 85–95% | 51–57 sn | 102–114 sn |
| Kapanış imgesi (açılışın yankısı) | son 5% | 57–60 sn | 114–120 sn |

**b) Kishōtenketsu (dört bölüm, çatışma şart değil).** *Ki* tanıtım, *shō* gelişme, *ten* bakış açısını değiştiren
dönüş, *ketsu* yeni anlamla kapanış. Dönüş bir "olay patlaması" olmak zorunda değildir. Daha çok önceki iki bölümü yeniden
okutan bir perspektif kaymasıdır. Şiir, ilahi, masal, gündelik hayat ve "an" filmleri için batı yapısından çoğu zaman daha
iyidir. Dört bölüm eşit uzunlukta olabilir ya da dönüş kısa tutulabilir (25/25/15/35).

**c) Kahramanın yolculuğu, sıkıştırılmış.** Vogler'in 12 durağı kısa filmde 6 beat'e iner, aşamalar atlanabilir ya da
yer değiştirebilir:
1. olağan dünya → 2. çağrı (+ kısa ret) → 3. eşik (akıl hocası bir nesne ya da tek replik olabilir) →
4. sınav ve en büyük sınav → 5. ödül → 6. değişmiş olarak dönüş (açılış imgesinin yankısı).

**d) Hikâye omurgası (Pixar).** "Bir zamanlar… Her gün… Bir gün… Bu yüzden… Bu yüzden… Sonunda…" Her satır bir beat
olur. Bir dakikalık filmi on saniyede kontrol etmek için iyi bir araçtır. "Bu yüzden" satırları birbirini doğurmuyorsa
olay örgüsü dağınıktır.

**e) Döngü / ayna.** Son çekim ilk çekimin aynısıdır, ama anlamı değişmiştir: aynı kadraj, farklı mevsim, boş sandalye.
Kısa filmde en güçlü kapanışlardan biridir.

### 1.3 Kanca, göster-söyleme, kurulum/karşılık

- **İlk 3 saniyede kanca.** Beş tür kanca vardır: *soru* (açıklanmamış bir imge), *hareket* (kadraja bir şey girer),
  *ses* (siyah ekranda keskin bir ses), *karşıtlık* (huzurlu bir manzarada yanlış bir ayrıntı) ve *olayın ortasından
  başlamak*. Logo, başlık kartı ya da 2 saniyelik siyahtan açılma kanca değildir.
- **Göster, söyleme.** Anlatıcının ya da repliğin söylediğini görüntü tekrar etmesin. Görüntü bir şey göstersin, ses başka
  bir katman eklesin. "Annesi üzgündü" demek yerine annenin elinde sıktığı mendili yakın planda göster. Kuleshov etkisi
  burada işe yarar: aynı nötr yüz, ardından gelen çekime göre farklı okunur. Duyguyu çoğu zaman yüz değil **kesme** üretir.
- **Kurulum → karşılık (setup/payoff).** Doruğu çözen her nesne ya da bilgi ilk perdede, dikkat çekmeden kurulmuş olmalı
  (bir kez göster, bir kez hatırlat, sonra kullan). Kurulup hiç kullanılmayan bir şey vaat ihlalidir, ya kullan ya çıkar.
- **Final açılışı yankılar.** Aynı kompozisyon, aynı ses ya da aynı söz, ama yeni anlamıyla.
- **Tek özne, tek amaç, tek dönüm.** Kısa filmde ikinci bir yan hikâye okunmaz.

### 1.4 Duygu eğrisi

Tretmanın beat sheet'inde her beat'e 0 (umutsuz) ile 10 (coşkulu) arasında bir değer ver (5 = nötr). Kurallar:
- Eğri düz olmasın. Yükselme ve düşme dönüşümlü gelsin. Doruk 5'ten en uzak değeri alsın.
- Dorukta en az bir "en dip / en sessiz" an olsun. Kontrast duyguyu büyütür.
- Eğri öteki kararları da yönetir: yoğunluk arttıkça plan **yakınlaşır**, gerilimde kesme sıklaşır, kederde **uzar**,
  müzik yükselir ya da tamamen kesilir, renk doygunluğu değişir (§7).

### 1.5 Süreye göre ölçekleme (süreyi kullanıcı belirler)

| Süre | Yapı | Plan sayısı | Ort. plan süresi | Karakter | Ses |
|---|---|---|---|---|---|
| 10–15 sn | tek fikir: kanca → dönüş → "button" (son vurgu) | 3–6 | 2–4 sn | 1 | ses efekti + tek müzik cümlesi, en fazla 1 replik |
| 30–60 sn | kurulum → dönüm → son (ya da kishōtenketsu) | 8–15 | 3–5 sn | 1–2 | 2–5 replik ya da anlatım, 1–2 müzik cue'su |
| ~2 dk | 3 perde ya da 4 bölüm, 2–4 sahne | 18–35 | 3–6 sn | 2–3 | 2–3 cue, en az bir sessizlik |
| ~5 dk | 3 perde + orta nokta, 5–9 sahne | 45–80 | 3–6 sn | 2–4 | leitmotif, ambiyans her mekânda değişir |
| 10–20 dk | **sekanslar**: 2–2.5 dk'lık 5–8 sekans, her biri kendi mini yayına sahip | 120–300 | 3–6 sn | 3–6 | tema + varyasyonlar, bölüm başlıkları |
| 30 dk+ | bölümler: her bölüm kancayla açılır, merakla biter | yüzlerce | — | — | bölüm başına ayrı müzik planı |

Uzun filmde hikâyeyi önce sekans başlıklarıyla bir sayfada yaz. Her sekansın bir sorusu olsun ve bir sonraki sekans o
soruyu cevaplayıp yenisini açsın. Süre uzadıkça tekrar eden **motifler** (bir nesne, bir müzik cümlesi, bir kadraj)
izleyiciye "yol işaretleri" verir.

### 1.6 Belgesel ve tarihî anlatı (anlatıcı + illüstrasyon)

- Anlatım hızı: dakikada **130–150 kelime** başlangıç değeridir. Yoğun bilgi veren belgeseller daha yavaştır
  (90–110 kelime). Türkçede kelimeler uzun olduğu için 115–135 kelime/dk planla. Görüntüye nefes payı bırak: anlatım
  filmin %60–75'ini kaplasın, gerisi müzik, ambiyans ve sessizlik olsun.
- **Görüntünün yapamadığını söyle, sesin yapamadığını göster.** Tarih, isim ve sayı anlatıcıda kalır. Duygu, mekân ve
  hareket görüntüde. Anlatıcı "kalabalık toplandı" diyorsa kalabalığı zaten görüyoruz. Bunun yerine "kimse konuşmuyordu"
  de ve sessiz bir kalabalık göster.
- Her paragraf bir imge kümesine gider. Her 5–9 saniyede yeni bir kadraj gelsin: aynı minyatürde yeni bir ayrıntı
  (Ken Burns), harita, bir eşya, ya da başka bir sayfa.
- Gerçekleri `FACTS.md`'ye yaz (iddia → kaynak). Hassas konularda ölçülü ol, tüm tarafların insanlığını göster.
- Belgeselde başlık kartı "bölüm" işlevi görür. Yer ve tarih bilgisini alt bantta ver.

### 1.7 Müzik videosu yapısı

Görüntü yapısı şarkının yapısını izler: **giriş – kıta – nakarat – kıta – nakarat – köprü – nakarat – çıkış.**
- Üç tür vardır: *performans* (sanatçı ya da karakter söyler/çalar), *anlatı* (paralel küçük bir hikâye) ve *konsept*
  (tek görsel fikrin varyasyonları). Çoğu iyi klip performansı anlatıyla kesişir.
- **Nakarat = görsel nakarat.** Her nakaratta aynı görsel motif dönsün (aynı mekân, aynı hareket) ve her dönüşte biraz
  büyüsün: daha geniş, daha çok renk, daha hızlı kesme.
- Kıtalarda anlatıyı ilerlet. Köprüde ritmi kır (yavaşlama, tek uzun plan, renk değişimi). Son nakarat zirvedir.
- Kesmeler müzik cümlelerine oturur, değişimler 4 ya da 8 ölçüde bir gelir (§4.6).

### 1.8 Dans filmi yapısı

- **Kamera için koreografi.** Sahne dansı yalnızca önden izlenir. Ekranda kamera dansın etrafında dolaşır ve hareketin
  bir parçası olur. Kurgu da koreografinin devamıdır.
- Ayak işi ve tüm beden çizgisi **geniş planda** okunur. Yakın plan yalnızca jest ve yüz için kullanılır. Kural: tüm
  bedeni kesen bir kadrajda ayak hareketi gösterme.
- Hareketin tepe noktasında kesme (sıçramanın en yükseği, dönüşün ortası). Kesmeden sonra aynı hareketi yeni açıdan
  sürdür, böylece süreklilik "dans eden kurgu"ya dönüşür.
- Yapı: tanıtım (tek dansçı, yavaş) → çoğalma (eşlik, kopyalar) → doruk (tam grup, en hızlı kesme, orbit) →
  çözülme (tek dansçı, son poz, hold).

**paint-ai'de:**
- Logline, öncül, 3 aday yapı ve duygu eğrisi `TREATMENT.md`'ye yazılır (`new_project.py` şablonu, §2.1). Çizime
  ancak ondan sonra geç.
- Beat oranlarını saniyeye çevir ve `scenes[].duration` toplamını hedef süreye eşitle. Örtüşmeli geçişlerin süresini
  düş (toplam = süreler − geçişler). Plan başlangıçlarını `film.py --dump` ile doğrula.
- Kanca: t=0'da kamera ya da bir katman zaten hareket ediyor olsun. `fade.in` ≤ 0.5 sn olsun. İlk `titles` kartını
  aksiyonun **üstüne** bindir ya da kancadan sonraya koy.
- Ayna son: son planda ilk planın `camera` key'ini aynen kullan, yalnız `switches`/`opacity` ile değişen öğeyi göster
  (boş sandalye, kırık çanak).
- Belgesel: anlatımı `dialog.json` satırlarına paragraf paragraf böl. Kamera key'lerini `@lNN` çapalarıyla satır
  başlarına bağla (`{"t": "@l04", "view": [...]}`): her satırın başında yeni kadraj ya da yeni bir Ken Burns hedefi.
- Uzun film: her sekans için ayrı bir spec yaz, ayrı `--preview` al, sonra ffmpeg `concat` ile birleştir
  (SKILL.md "Uzun film").

---

## 2. Tretman, çekim listesi, storyboard ve animatik

### 2.1 `TREATMENT.md`: şablonu nasıl doldurmalı

`new_project.py --type film|film3d` şablonu (`assets/templates/TREATMENT.md`) proje klasörüne yazar. Başlıkları
yeniden icat etme. Her başlığı şu yönetmen sorularıyla doldur:

| Şablon başlığı | Doldururken |
|---|---|
| Künye | Süre kullanıcının kararıdır. Yayın yeri formatı belirler (dikey mi, sessiz izlenecek mi, §8.7). |
| Logline | 4 parça (§1.1). Engel yoksa yeniden yaz. |
| Tema ve ton | Öncül tek cümle olsun. Kapanış imgesi temayı nasıl gösteriyor? Referanslar için "öğren / alma" listesi. |
| Yapı — 3 aday | §1.2'den üç **farklı** aile seç (ör. 3 perde / kishōtenketsu / ayna). Seçim gerekçesi duygu eğrisine dayansın. |
| Vuruşlar | Saniyeyi §1.2 oranlarından hesapla. Duygu sütunu (0–10, 5 nötr) §1.4 kurallarına uysun. Kurulum/karşılık çiftlerini işaretle. |
| Karakterler | İstek + korku. Siluet ve tek "imza" renk. Hareket karakteri (hızlı/ağır, §6.2). Her karaktere ayrı ses. |
| Dünya ve görsel kurallar | "Asla hareket etmeyenler", imza çekimi ve üsluba özgü doğal hamle (doruğa konur). |
| Renk senaryosu | Perde başına baskın renk + değer. Vurgu renginin tek anlamı (§7.1). |
| Ses konsepti | Mekân başına ambiyans, foley malzemeleri, spotting tablosu (§5.3), sessizlik anları, leitmotif. |
| Varsayımlar | Kullanıcıya sorulmadan doldurulan her boşluk. |

### 2.2 Çekim listesi (`SHOTLIST.md`)

Şablon (`assets/templates/SHOTLIST.md`) zamanları diyalog satırlarına bağlar: `@l03`, `@l03.end`, `@l03+0.5`, `@end`.
`build.py` bunları `ses/manifest.json`'dan saniyeye çevirir, böylece ses değişince kurgu da kendiliğinden kayar.
Şablonun sütunlarına iki sütun ekle: **Lens/fov** (3D'de derece, 2D'de zoom ya da viewBox genişliği) ve **Motivasyon**
(hareketin sebebi, §3.5). Örnek:

| # | Başla | Bitir | Boyut | Açı | Lens/fov | Hareket · motivasyon | Özne / eylem | Ses | Geçiş | Neden var? |
|---|---|---|---|---|---|---|---|---|---|---|
| 1 | 0 | @l01-0.5 | EWS | yüksek | zoom 1 → 1.15 | yavaş push · huzurun içine girmek | köy, duman yükselir | amb: kuş, rüzgâr · ney girer | fade-in 0.4 | yer + huzur (sonra bozulacak) |
| 2 | @l01-0.5 | @l01.end | MS | göz hizası | — | sabit · kahramanı ilk kez net görmek | Andrea koşarak girer, durur | l01, ayak sesi | kesme (eylemde) | kahramanı tanıt |
| 3 | @l01.end | @l02-0.3 | CU | alçak | — | punch-in 0.2 sn · ani fark ediş | uzağa bakar | uzak davul (J-cut) | kesme | tetikleyici olay |
| 4 | @l02-0.3 | @l02.end+1 | WS | OTS | — | pan + paralaks · bakışı izlemek | kafile yokuştan iner | l02, davul yükselir | kesme | tehdit, coğrafya (180° çizgisi kuruldu) |

Kurallar:
- **"Neden var?" sütunu boş kalmaz.** Nedeni yazılamayan çekim filmden çıkar.
- Ardışık iki çekimde boyut aynıysa ve açı farkı 30°'den azsa kesme sıçrama (jump cut) olur. Bilerek yapmıyorsan değiştir (§3.6).
- `@` çapaları **global** zamandır. Tek planlı spec'te ve üst düzey `audio`/`subtitles`/`titles` alanlarında doğrudan
  kullanılır. `scenes[]` içindeki zamanlar plan saatine göredir. Orada çapayı plan süresi hesabında kullan (ör. plan
  süresi = `@l02.end+1` − plan başlangıcı) ya da planı tek bir SVG'de kamera key'leriyle kur.

### 2.3 Storyboard → animatik akışı (paint-ai araçlarıyla)

1. **Küçük resimler.** Her çekim için kaba bir SVG pano çiz: gri tonlu değer blokları, ok ile hareket, figürler siluet.
   Bir üretici betikte `pano(no, ...)` fonksiyonu tek tek `pano01.svg …` yazar. Bunları `render.py` ile PNG'ye çevir.
2. **Kontakt sayfası.** Panoları tek sayfada gör:
   `ffmpeg -i pano%02d.png -vf "scale=480:-1,tile=4x3:padding=8:color=white" -frames:v 1 storyboard.png`.
   Read ile aç ve şunu sor: hikâye seslendirme olmadan anlaşılıyor mu? Ölçekler çeşitli mi? Ekran yönü tutarlı mı?
3. **Geçici ses.** `voice.py tts dialog.json --out ses-taslak --dry-run` ve `voice.py music "..." --length N --dry-run`
   kredi harcamadan tahmini zamanlama ve sessiz/tonlu MP3 üretir. `ses-taslak/film-audio.json` bloklarını animatik
   spec'ine yapıştır.
4. **Animatik spec.** Her pano bir `scenes[]` girdisi olur (`svg: pano03.svg`) ve süreyi beat sheet'ten alır. Yalnızca
   kamera key'leri ve **hold**'lar olsun, karakter animasyonu olmasın. Çekim numarasını küçük bir `titles` ile
   (`pos: top`, `size: 0.035`) yaz. Geçişler bu aşamada da gerçek türleriyle konur.
5. **Render ve izleme.** `film.py animatik.json animatik.mp4 --scale 0.5` ve `--preview`. Tempo, okuma süreleri ve sesin
   görüntüyle oturması burada düzeltilir. Animasyona emek harcamadan önce **zamanlamayı kilitle**.
6. **Anahtar kareler.** Gerçek sahne çizildikçe her çekimin kilit anını `film.py spec.json k03.png --still T` ile al ve
   panonun yerine koy (aynı `tile` komutu = "stil kareleri sayfası" ve renk senaryosu, §7).
7. **Gerçek ses.** Zamanlama kilitlenince sesi gerçek olarak üret (`--dry-run` olmadan) ve `film-audio.json`'ı yeniden
   yapıştır. Gerçek konuşma süreleri tahminden farklıdır: plan sürelerini `manifest.json`'daki `total` ve satır `t`
   değerlerine göre bir kez daha ayarla.

**paint-ai'de:**
- İskelet: `new_project.py <klasör> --type film` → `TREATMENT.md`, `SHOTLIST.md`, `dialog.json`,
  `spec.template.json`, `build.py`. Animatik için `python build.py --preview`. Spec'teki her `scenes[].name` çekim
  numarasıyla başlasın (`"03-cu-andrea"`), böylece `--dump` çıktısı çekim listesiyle satır satır karşılaştırılabilir olur.
- Animatik ile final aynı spec'in iki hâlidir: `svg` alanları pano yerine gerçek sahneyi gösterir, `tracks`/`loops`
  eklenir. Kamera key'leri çoğu zaman aynen kalır.
- Storyboard'u kullanıcı istemediyse onay için durma. Animatiği kendi kontrolün için yine de yap (SKILL.md'deki "tek
  düzeltme turu" ilkesiyle uyumlu).

---

## 3. Sinematografi

### 3.1 Plan ölçekleri

| Ölçek | Kadrajda ne var | Ne anlatır | Ne zaman | 2D viewBox yüksekliği (H = karakter boyu, SVG px) | 3D kadraj yüksekliği |
|---|---|---|---|---|---|
| **EWS** (çok geniş) | mekân, figür minik | yer, ölçek, yalnızlık | açılış, bölüm başı, final | ≥ 4H | ≥ 4H |
| **WS** (geniş) | tüm beden + çevre | coğrafya, aksiyonun haritası | sahne başı, dans, komedi | 1.2–1.6H | 1.2–1.6H |
| **MWS / kovboy** | dizden yukarı | beden dili + yüz | yürüyerek konuşma, gerilim | ~0.8H | ~0.8H |
| **MS** (orta) | belden yukarı | aksiyon, jest | diyalog tabanı | ~0.6H | ~0.6H |
| **MCU** (yakın orta) | göğüsten yukarı | duygu + bağlam | önemli replik | ~0.4H | ~0.4H |
| **CU** (yakın) | baş ve omuz başı | duygu, düşünce | dönüm, tepki | ~0.3H | ~0.3H |
| **ECU** (çok yakın) | göz, el, nesne | ayrıntı, gerilim, sembol | kurulum/karşılık nesnesi, doruk | ~0.12H | ~0.12H |

(Değerler SKILL.md'deki tabloyla aynıdır. Buraya MWS ve MCU ara basamakları eklendi.)

Kurallar:
- **Uzak → yakın = bağlam → duygu.** Bir sahne genellikle geniş açılır, duygu yükseldikçe yaklaşır, sonra karakteri
  yalnız bırakmak için yeniden açılır.
- Kilit anlarda özne kadraj yüksekliğinin en az 1/3'ünü kaplasın. Telefon ekranında WS içindeki minik yüz okunmaz.
- **Insert (ECU nesne)** 1–1.5 saniye yeter ve hikâyede bir işi olmalıdır (kurulum/karşılık).

### 3.2 Açılar

| Açı | Etki | 2D'de | 3D'de |
|---|---|---|---|
| Göz hizası | tarafsız, empati | sahne bu açıdan çizilir | `camera.position[1]` ≈ hedefin göz yüksekliği |
| Yüksek açı (yukarıdan) | özne küçük, savunmasız | ufku kadrajın üstüne koy, figürü kısalt (ayrı çizim) | kamera y > hedef y, aşağı bakar |
| Alçak açı (aşağıdan) | güç, tehdit, kahramanlık | ufku alçak çiz, figür gökyüzüne karşı | kamera y < göğüs, yukarı bakar, fov biraz geniş |
| Kuş bakışı / tepeden | harita, kader, tanrısal bakış | minyatürün doğal açısı (düz perspektif) | kamera neredeyse dikey; ya da `projection: "orthographic"` |
| Dutch (yatık) | huzursuzluk, delilik | bütün sahneyi bir kök `<g id="dunya">` içine al, `rotate` 8–15° | `roll` 8–15°, kısa süreli |
| POV (öznel) | izleyici karakterin gözünde | maske (dürbün, anahtar deliği), hafif `@camera` salınımı | kamera baş kemiğinde, `shake` küçük |
| OTS (omuz üstü) | iki kişi arası ilişki, diyalog | ön planda bulanık/koyu omuz siluet katmanı, paralaks > 1 | kamera A'nın omzunun arkasında, hedef B'nin başı |

Açı bir **tutum**dur. Aynı karaktere film boyunca hep yüksek açıdan bakıp doruğa doğru göz hizasına, sonra alçak açıya
geçmek tek başına bir karakter yayı anlatır.

### 3.3 Hareket içinde kompozisyon

- **Üçte bir ve bakış payı.** Baktığı ya da yürüdüğü yönde boşluk bırak. Boşluk arkasında kalırsa kadraj "bir şey
  gelecek" gerilimi taşır. Bunu yalnızca bilerek kullan.
- **Baş boşluğu (headroom).** Yakın planda göz çizgisi kadraj yüksekliğinin üst üçte birinde olsun. CU'da kafanın
  tepesini kesmek serbesttir, çeneyi kesmek değildir.
- **Göz izi (eye-trace).** Kesmeden sonra izleyicinin gözü önceki kadrajda baktığı yerdedir. Yeni çekimin öznesini
  oraya ya da yakınına koy, hızlı kurguda bu kritik hâle gelir. Ekran konumu hesabı:
  `ekran_x = (x − view.x) / view.w`. İki ardışık çekimde özne için bu değer ±0.15 içinde kalsın.
- **Derinlik düzlemleri.** Ön plan (koyu, büyük, bulanık), orta plan (özne), arka plan (soluk). Kamera hareket edince
  paralaks derinliği kendiliğinden üretir.
- **Çerçeve içinde çerçeve.** Kapı, pencere, minyatürün kemerli çerçevesi. Hapsolmuşluğu ve odağı anlatır.
- **Tek odak.** Bir anda tek şey hareket etsin. Kamera hareket ediyorsa karakter genellikle durur, karakter hareket
  ediyorsa kamera onu izler ya da sabit kalır.

### 3.4 Lens / fov psikolojisi (3D)

film3d.py'deki `fov` **dikey** görüş açısıdır. 35 mm tam kare karşılığı: `fov = 2·atan(12 / f)`.

| Odak uzaklığı | Dikey fov | His | Kullanım |
|---|---|---|---|
| 18 mm | 67° | aşırı geniş, mekân büyür, yakında yüz bozulur | kaos, panik yakın planı, küçük odada sıkışma |
| 24 mm | 53° | geniş, enerjik, izleyici içeride | aksiyon, dans orbiti, kuruluş planı |
| 35 mm | 38° | doğal-geniş, "belgesel göz" | genel anlatı (film3d varsayılanı 35°) |
| 50 mm | 27° | nötr | orta plan, diyalog |
| 85 mm | 16° | sıkıştırılmış, yüz güzelleşir, arka plan yakınlaşır | yakın plan, duygusal an |
| 135 mm+ | ≤ 10° | gözetleyen, mesafeli, düzleşmiş | izlenme hissi, yalnızlık, uzun yolda yürüyüş |

- Bir sahneyi normal fov ile kur, karakterin içine girmek istediğin anda uç bir fov'a geç. Fark izleyici tarafından fark
  edilmeden hissedilir.
- Kadraja sığdırma mesafesi: `d = h / (2·tan(fov/2))`. h = §3.1'deki kadraj yüksekliği (1.8 m karakterde CU için
  h ≈ 0.3·1.8 = 0.54 m; fov 22°'de d ≈ 1.4 m).
- **Dolly zoom (vertigo):** kamerayı yaklaştırırken `d·tan(fov/2)` sabit kalacak şekilde fov'u aç. Örnek: d 6 → 2.5,
  fov 20° → 46°. Özne aynı boyda kalır, arka plan "kaçar". Bu, idrak ve şok anı için bir kez kullanılır.

### 3.5 Kamera hareketi sözlüğü ve motivasyon

| Hareket | Ne ifade eder | Motivasyonu | 2D (film.py) | 3D (film3d.py) |
|---|---|---|---|---|
| **Push-in** (yaklaşma) | içe dönme, karar, gerilimin artması | bir düşünce, bir ifşa, önemli replik | `camera` w/h 3–5 sn'de %10–30 küçülür, `easeInOutSine` | `position` hedefe doğru, `easeInOutSine`; fov sabit |
| **Pull-out** (uzaklaşma) | yalnızlık, ifşa, son | bağlamın açıklanması, final | w/h büyür; yakından (zoom 2–2.5) başla | `position` geri ya da `orbit.radiusEnd` |
| **Pan** | bakışı izleme, iki şeyi bağlama | karakterin bakışı ya da yürüyüşü | `center` x değişir, zoom sabit + `parallax` | `target` kayar, `position` sabit |
| **Tilt** | yükseklik, güç, ifşa (aşağıdan yukarı) | bir kule, bir dev, gökyüzü | `center` y değişir | `target[1]` değişir |
| **Truck / izleme** | birlikte yolculuk | yürüyen karakter | `center` karakter hızıyla, `linear`, paralaks şart | `position` ve `target` aynı vektörle |
| **Crane / vinç** | büyüklük, bölüm sonu | sahnenin "nefes" anı | tilt + zoom out | `orbit.heightEnd` ya da `position[1]` yükselir |
| **Orbit / yay** | kahramanlık, dans, tutku | doruk, dönüm, dans | yok (SVG düz). Taklit: ön/arka katman paralaks + pan | `orbit` 10 sn'de 90–180° |
| **Zoom (optik)** | yapay, dikkat çekici, gözetleyen | vurgu, komedi | punch-in: 0.2 sn `easeOutExpo` | `fov` key'i (pozisyon değil) |
| **El kamerası** | belgesel, panik, öznellik | kaos, POV | `@camera` `oscillate` x/y, düşük genlik | `shake` amp 0.01–0.02, freq 1–1.5 |
| **Sarsıntı** | darbe, patlama | yalnızca fiziksel bir sebep | `shake` `@camera`, `decay: true`, 0.3–0.6 sn | `shake` amp 0.03–0.08, kısa |
| **Whip pan** | hızlı bağlantı, zaman sıçraması | iki sahneyi birbirine bağlamak | 0.2 sn'lik hızlı `center` kayması + `slide` geçişi | hızlı `target` dönüşü + kesme |
| **Ken Burns / multiplane** | belgesel düşünme, durağan resmi canlandırma | anlatım | `camera` + `parallax` (film-yapimi §5) | `backgroundSvg.camera` |

**Motivasyon kuralları:**
1. Kamera **bir sebeple** hareket eder: karakter hareket eder, bir şey ifşa edilir, duygu değişir ya da bakış bir şeyi
   izler. Sebebi yazılamayan hareket süslemedir. Ya kaldır ya da yerine hold koy.
2. Hareketin başında ve sonunda 0.5–1 sn **durgunluk** bırak. Hem kesmeyi kolaylaştırır hem de hareket "bir yerden bir
   yere" okunur. Hareketin ortasında kesmek ise yalnızca aynı yönde hareket eden iki çekim arasında işe yarar.
3. Aynı anda en fazla iki eksen: pan + hafif zoom olur, pan + tilt + zoom + sarsıntı olmaz.
4. Hız duyguyla eşleşir. Huzur: 5–10 sn'lik yavaş push. Gerilim: yavaş ama durmayan push. Şok: 0.2 sn punch-in.
5. Hareket çeşitliliği: kısa filmde en az 4 farklı hareket türü ve bir **imza çekimi** kullan (SKILL.md §3B). Ama
   hareketsiz planlar da bir türdür. Kesinlik ve otorite için sabit kamera kullan.

### 3.6 Süreklilik: 180°, 30°, bakış eşleşmesi, ekran yönü, coverage

- **180° kuralı.** İki karakter arasına hayali bir çizgi çek. Bütün çekimler çizginin aynı tarafından alınır. Böylece A
  hep solda sağa, B hep sağda sola bakar. Çizgiyi geçmek için ya kamera hareketi içinde çizgiyi görünür biçimde geç, ya
  araya nötr bir çekim (çizginin üstünden, ya da insert) koy, ya da bilinçli bir kopuş (kafa karışıklığı, dönüm) için kullan.
- **30° kuralı.** Aynı özneye ardışık iki çekimde kamera açısı en az ~30° değişsin **ya da** plan ölçeği belirgin
  değişsin (WS → MCU). İkisi de yoksa görüntü "zıplar".
- **Bakış eşleşmesi (eyeline match).** Karakter kadraj dışında bir şeye bakıyorsa sonraki çekim baktığı şeyi göstermeli
  ve bakış yönü/yüksekliği tutarlı olmalı: yukarı bakıyorsa nesne yüksek açıdan değil, aşağıdan görülür.
- **Ekran yönü.** Yolculuk tek yönde akar: soldan sağa giden kafile her çekimde soldan sağa gider. Batı izleyicisi için
  soldan sağa "ilerleme/gidiş", sağdan sola "dönüş/engel" okunur. Dönüşü göstermek için yönü değiştir.
- **Coverage (kapsama).** Bir sahne için: master (WS, tüm aksiyon), her karakter için tek çekim (MS/CU), insert'ler
  (eşya, el) ve cutaway'ler (çevre, tepki). Kurguda master'a ancak coğrafyayı yeniden kurmak için dön.
- **Kuruluş planı.** Her yeni mekân WS/EWS ile açılır, ya da bilinçli olarak yakından başlar ve bekletilmiş bir geniş
  ifşa ile sonuçlanır. İki yeni mekânı art arda kuruluş planı olmadan kesme.

**paint-ai'de:**
- 2D'de "coverage bedavadır": aynı SVG, farklı `camera.view` = farklı çekim. Master için `view` tüm sahneyi, tek çekim
  için karakterin başına göre `w ≈ 0.4H·(16/9) ≈ 0.7H` (MCU) verir. Her çekim ayrı bir `scenes[]` girdisi olur ve geçişi `cut`
  olur.
- 180°: 2D'de karakterlerin bakış yönü çizimdedir. Ters açı (OTS) için **ayrı bir SVG** çiz. Mevcut figürü
  `scale: [-1, 1]` ile aynalamak çizgiyi geçirir, yalnızca bilerek yap.
- 3D'de çizgi: iki modeli birleştiren doğrunun bir tarafını seç. Bütün `camera.keys[].position` değerleri o yarı
  uzayda kalsın. `orbit` çizgiyi geçer, bu yüzden yalnızca dansta ya da bilinçli dönüm anında kullan.
- 30°: aynı karakterin iki ardışık 2D çekimi arasında boyut en az 2 basamak değişsin (WS → MS), yani `w` en az
  ~1.6 kat (ör. 1280 → 760). 3D'de kamera
  azimutu ≥ 30° değişsin ya da kadraj yüksekliği ≥ 1.6 kat farklı olsun.
- Dutch açı için kök sarmalayıcı `<g id="dunya">`'ya `rotate` track'i ver (`pivot: "center"`). Sarmalayıcı içindeki
  katmanlar `parallax` alamaz (paralaks yalnızca kök katmanlarda çalışır). Paralaks gerekiyorsa 3D'de `roll` kullan.
- Eyeline: bakılan nesnenin çekiminde kamera yüksekliğini bakış yönüne göre seç. 3D: `target` nesneyse kamera bakan
  karakterin göz hizasına yakın dursun.

---

## 4. Kurgu

### 4.1 Öncelik sırası (Murch'ün altı kuralı)

Walter Murch'e göre iyi bir kesme şu sırayla değerlendirilir: **duygu > hikâye > ritim > göz izi > ekranın iki boyutlu
düzlemi (ekran yönü) > üç boyutlu uzay (süreklilik)**. Bir şeyden vazgeçmen gerekirse sondan başla. Duyguyu doğru
taşıyan ama küçük bir süreklilik hatası olan kesme, kusursuz ama duygusuz bir kesmeden iyidir.

### 4.2 Kesme türleri

| Tür | Ne zaman | Nasıl |
|---|---|---|
| **Süreklilik kesmesi** | sahne içi, görünmez olsun | ölçek ve açı değişir (30°), ekran yönü ve bakış korunur |
| **Hareket üzerinde kesme** | her hareketli sahne | hareket başladıktan 2–4 kare sonra kes, hareketi yeni çekimde tamamla. Göz hareketi izler, kesmeyi görmez |
| **Eşleşme kesmesi (match cut)** | zaman ya da mekân sıçraması, metafor | şekil (dolunay → kalkan), hareket (düşen yaprak → düşen kâğıt) ya da ses eşleşmesi. Eşleşen öğe ekranda **aynı konum ve boyutta** olmalı |
| **J-cut** | sahne geçişi, merak | sonraki sahnenin sesi görüntüden **önce** başlar (0.5–2 sn) |
| **L-cut** | tepki, düşünce, anlatımdan montaja | önceki sahnenin sesi yeni görüntünün üstünde **devam** eder |
| **Jump cut** | zamanın geçtiğini sıkıştırmak, huzursuzluk, komik hız | aynı kadraj, zaman atlar (bilerek, en az 3 tekrar ki "hata" değil "üslup" okunsun) |
| **Paralel kurgu (cross-cutting)** | iki eşzamanlı olay, gerilim | iki hikâye dönüşümlü, her dönüşte çekimler **kısalır** ve sonunda birleşir |
| **Montaj** | zamanın geçişi, eğitim, büyüme | müzik üstünde 5–12 kısa çekim, her biri bir ilerleme adımı. Anlatı yerine ritim taşır |
| **Smash cut** | şok, komedi kontrastı | gürültülü andan sessiz ana (ya da tersi) uyarı vermeden, tam vuruşta |
| **Cutaway / insert** | bilgi, tempo, kurgu yaması | ECU nesne ya da çevre 1–1.5 sn |

### 4.3 Geçişler ve anlamları

| Geçiş | Anlamı | Süre | Not |
|---|---|---|---|
| `cut` | şimdi, aynı zaman | 0 | varsayılan. Geçişlerin %80–90'ı kesme olsun |
| `crossfade` / `dissolve` | zaman geçti, anı, düşünce, iki imgenin şiirsel birleşimi | 0.5–1 sn = kısa süre, 2–3 sn = uzun süre / yıllar | süre ima edilen zamanla orantılıdır. Şiir ve ilahide ana araçtır |
| `fade` / `fadeblack` | bölüm sonu, ölüm, uyku, büyük zaman atlaması | 1–2 sn | filmde 1–3 kez. Her sahne arasına koyma |
| `fadewhite` | ifşa, rüya, patlama, cennet/aydınlanma | 0.6–1.5 sn | — |
| `wipe-*` | mekân değişimi, "bu arada" | 0.4–0.8 sn | sayfa çevirme hissi verir (minyatür, masal kitabı). Yön = ekran yönü |
| `iris` | masal, nostalji, odak | 0.6–1 sn | film.py iris'i **açılır**. Kapanan iris için aşağıdaki tarife bak |
| `slide-*` | hızlı, oyunbaz, çizgi roman / sosyal medya | 0.3–0.5 sn | çocuk ve ürün filmlerinde |

Kural: geçiş dili **tutarlı** olsun. Bir filmde bir ya da iki özel geçiş seç (ör. bütün mekân değişimleri `wipe-left`
= sayfa çevirme, bütün zaman atlamaları `crossfade`), gerisi kesme olsun. Üsluba özgü geçişi (mürekkebin yayılması,
çerçevenin açılması) SVG'de bir maske katmanıyla kendin kur.

### 4.4 Ritim, tempo ve plan süresi

Bordwell'in ölçümlerine göre bugünkü ana akım filmlerde ortalama plan süresi (ASL) türden bağımsız olarak 3–5 sn'dir.
1960'tan bu yana kurgu sürekli hızlanmıştır. Başlangıç değerleri:

| Duygu / tür | Plan süresi |
|---|---|
| Kavga, çarpışma anı | 0.6–1.5 sn |
| Gerilim, kovalamaca | 1.5–3 sn |
| Genel anlatı, diyalog | 3–5 sn |
| Dram, keder, tefekkür | 5–10 sn (tek uzun plan 15–30 sn) |
| Belgesel Ken Burns | 5–9 sn |
| Şiir / ilahi | 6–12 sn |
| Çocuk filmi | 3–6 sn (küçük yaş için daha uzun) |

- **Planın okunma süresi.** Bir çekim izleyici onu "okuyana" kadar ekranda kalmalı: EWS/WS 2.5–4 sn, MS 2 sn, CU 1.5 sn,
  insert 1 sn. Daha kısa çekimler ancak tekrar eden bir görüntü dizisinde ya da müzik vuruşunda kullanılabilir.
- **Tempo değişmeli.** Hızlı-yavaş dönüşümlü olsun. En az bir belirgin hızlanma (doruğa doğru plan süreleri kısalır) ve
  bir "nefes" anı (uzun hold, tek uzun plan, sessizlik) olsun. Tekdüze tempo filmi öldürür.
- **Tepki aksiyondan uzun sürer.** Duygu, olayı izleyen yüzde yaşanır. Tepki çekimine aksiyonun 1.5–2 katı süre ver.
- **Geç gir, erken çık.** Sahneye aksiyon başlamak üzereyken gir. Anlam verildiği anda çık. Karakter kapıya yürüyüp
  açıp oturuyorsa yalnızca kapının açıldığı anı ve oturduğu anı göster.

### 4.5 Okuma süresi: altyazı ve ekran metni

film.py'nin kuralı (altyazı ≥ max(1.8 sn, konuşma + 0.6 sn), başlık kartı ≥ 4 sn) alt sınırdır. Ek profesyonel ölçüler
(Netflix zamanlı metin kılavuzları):
- Okuma hızı: Latin alfabeli dillerin çoğunda yetişkin içeriğinde **≤ 17 karakter/sn**, çocuk içeriğinde **≤ 13
  karakter/sn**.
- Olay başına en az 5/6 sn (24 fps'te 20 kare), en fazla 7 sn. En fazla 2 satır. Satırı noktalamadan sonra ya da bağlaçtan
  önce böl. İsimle sıfatını ya da öznesini fiilinden ayırma.
- Altyazı mümkünse kesmeyi aşmasın. Aşacaksa kesmeden en az ~0.5 sn önce ya da sonra bitsin. Kesmeyle aynı karede
  başlayıp biten altyazı titrer gibi görünür.
- Ekranda aynı anda iki okunacak metin olmasın (başlık + altyazı). Başlık kartı varken konuşma olmasın.
- Animasyonla beliren metin (daktilo, kendini çizen yazı) **bittikten sonra** yaklaşık (harf ÷ 15 + 1.5) sn tutulur.

### 4.6 Müziğe göre kesme (BPM hesabı)

```
vuruş (sn)     = 60 / BPM
ölçü (4/4, sn) = 240 / BPM
vuruş (kare)   = fps · 60 / BPM          (24 fps'te = 1440 / BPM)
n'inci vuruşun zamanı = t0 + n · 60 / BPM (t0 = müzikteki ilk güçlü vuruş)
```

24 fps'te vuruşu **tam kareye** düşüren tempolar (1440'ın bölenleri): 60 (24 kare), 72 (20), 80 (18), 90 (16), 96 (15),
120 (12), 144 (10), 160 (9), 180 (8). Müzik üretirken bunlardan birini iste. Kare kayması birikmez.

| BPM | Vuruş | Ölçü | 4 ölçülük cümle | 8 ölçülük cümle |
|---|---|---|---|---|
| 72 | 0.833 sn | 3.33 sn | 13.3 sn | 26.7 sn |
| 90 | 0.667 sn | 2.67 sn | 10.7 sn | 21.3 sn |
| 96 | 0.625 sn | 2.5 sn | 10 sn | 20 sn |
| 120 | 0.5 sn | 2 sn | 8 sn | 16 sn |

Kurallar:
- **Büyük değişimler** (sahne, mekân, renk) ölçü başlarına (downbeat) ve tercihen 4/8 ölçülük cümle sınırlarına düşer.
  **Küçük kesmeler** vuruşlara düşer. Her vuruşta kesme, iki ölçüde bir kesme ya da senkoplu kesme gibi tercihler
  dönüşümlü kullanılır. Her vuruşta kesmek yorar.
- Kesmeyi vuruşun **0–2 kare önüne** koy. Göz değişimi algılamak için o kadar zamana ihtiyaç duyar. Vuruşta görülmesi
  gereken bir aksiyon (darbe, el çırpma) varsa aksiyonun kendisi vuruşta olsun, kesme ondan önce gelsin.
- Müzikteki ilk güçlü vuruşu (`t0`) bul: `ffmpeg -i muzik.mp3 -filter_complex "showwavespic=s=2400x300" -frames:v 1 dalga.png`
  ile dalga biçimini çiz, Read ile bak ve başlangıçtaki ilk tepeyi oku. Üretici modeller BPM'e tam uymayabilir. İstenen
  BPM'i dalga resmindeki tepe aralıklarıyla doğrula.

**paint-ai'de:**
- Kesme anları: plan süreleri `scenes[].duration` alanından gelir. Global kesme anı T isteniyorsa, örtüşmeli geçişlerde
  plan başlangıcı = önceki planın sonu − geçiş süresidir. Hesabı kısa bir Python betiğiyle yap
  (`kesmeler = [t0 + i*240/BPM for i in range(...)]`) ve `--dump` ile doğrula.
- Hareket üzerinde kesme: önceki planda hareketin ilk key'i planın son 0.1–0.15 sn'sine, sonraki planda aynı hareketin
  devamı planın ilk key'ine gelir. Pozlar ve hız eşleşir.
- Eşleşme kesmesi: iki SVG'de eşleşen öğenin ekran konumu ve boyutu aynı olacak şekilde iki planın `camera.view`
  değerlerini ayarla. `--still` ile iki kareyi alıp yan yana kontrol et.
- **J-cut:** plan içi `audio` klibinde `t` negatif olur (ör. `{"file": "davul.mp3", "t": -1.2}`: ses, plan
  başlamadan 1.2 sn önce girer). **L-cut:** önceki planın klibini `duration` ile plan sonundan sonraya uzat, ya da sesi
  üst düzey `audio` listesine global zamanla koy.
- Kapanan iris (iris-out): SVG'nin en üst katmanına, ortasında delik olan siyah bir maske çiz
  (`<path fill-rule="evenodd" d="M-2000,-2000 h6000 v6000 h-6000 Z M640,360 m-900,0 a900,900 0 1,0 1800,0 a900,900 0 1,0 -1800,0"/>`,
  `id="iris-kapan"`). `scale` track'i 1 → 0 (`pivot: [640, 360]`, `easeInCubic`) ile kapat. Merkezi karakterin yüzüne koy.
- Geçiş süresi = ima edilen zaman: aynı gün içinde `crossfade` 0.6 sn, yıllar geçtiyse 2–3 sn.
- `--preview` kontakt sayfası tempo dağılımını gösterir: art arda aynı kareye benzeyen 3+ küçük resim, plan ya da
  hareket eksikliği anlamına gelir.

---

## 5. Ses tasarımı

### 5.1 Katmanlar ve öncelik

Öncelik sırası: **diyalog/anlatım > anlam taşıyan ses efekti > foley > ambiyans > müzik.**
- **Diegetik** (sahnenin içinden gelen) ses: konuşma, ayak sesi, rüzgâr, sahnede çalan bir saz. **Diegetik olmayan** ses:
  anlatıcı ve film müziği. Bu ikisinin arasındaki sınırı geçmek güçlü bir hamledir: sahnede çalan ney, film müziğine
  dönüşür.
- **Ambiyans yatağı.** Her mekânın bir "oda tonu" olsun (kuş + uzak rüzgâr, kalabalık uğultusu, hamamda su damlası).
  Dijital sessizlik (−∞) yalnızca bilinçli bir araç olarak kullanılır. Aksi hâlde "bozuk ses" gibi okunur. Mekân
  değişince ambiyans da değişir, ve bu değişim J/L-cut için en doğal yerdir.
- **Foley / efekt katmanlama.** Görünen her eylemin malzemesine uygun bir sesi olsun (kâğıt, ahşap, metal, kumaş). Önemli
  bir darbe üç katmandan oluşur: *transient* (keskin başlangıç: çıt, şak), *gövde* (ağırlık: gümbürtü) ve *kuyruk*
  (yankı, döküntü). Üç ayrı efekti aynı `t`'de, farklı seviyelerde üst üste koy.
- **Senkron.** Ses görüntüden önce gelmesin. Darbe sesi temas karesinde ya da en fazla 1 kare sonra olsun. Uzaktaki
  olaylarda sesin hafif gecikmesi gerçekçidir (top atışı → ışık önce, ses sonra).

### 5.2 Sessizlik bir araçtır

- Doruktan ya da dönümden önce **en az bir gerçek sessizlik** olsun: müzik ve ambiyans 0.5–2 sn kesilir. Sessizlikten
  sonra gelen ilk ses filmin en önemli seslerinden biridir. Onu seç, ona özen göster.
- Şok anında sesi tamamen kesip yalnızca tek bir sesi (kalp atışı, çınlama, nefes) bırakmak öznel bir an yaratır.
- Komedide sessizlik, şakanın patlamasından önceki "vuruş"tur (§8.6).

### 5.3 Müzik: spotting (yerleştirme oturumu)

Profesyonel akışta yönetmen ve besteci kurgu kilitlendikten sonra filmi birlikte izler ve **her cue'nun nerede başlayıp
nerede bittiğini ve nedenini** kararlaştırır. Aynısını tretmanda yap:

| Cue | Giriş (sn) | Çıkış (sn) | Neden girer | Nasıl biter | Duygu / enstrüman | Seviye |
|---|---|---|---|---|---|---|
| M1 | 0.0 | 14.0 | açılış dünyası | anlatıcı başlamadan önce söner | huzur, ney + kanun | açık → anlatım altında düşük |
| M2 | 31.5 | 52.0 | kahramanın kararı | **kesmede** keskin biter (smash) | gerilim, kudüm ostinatosu | orta |
| — | 52.0 | 55.0 | sessizlik | — | yalnız rüzgâr | — |
| M3 | 55.0 | son | ayrılık, tema dönüşü | filmle birlikte söner | M1 temasının yavaş hâli | yükselir |

Kurallar:
- Müzik **motive bir anda girer**: karar, ifşa, mekân değişimi, kesme. Sahnenin ortasında sebepsiz girmez. En iyi giriş,
  izleyicinin fark etmediği giriştir (ambiyansın altından süzülerek) ya da tam tersine bir vuruşla.
- Müzik **bir sebeple biter**: kesmede, bir darbede ya da bir replikten önce. "Duvardan duvara müzik" duyguyu düzleştirir.
  Kısa filmde müziğin filmin %40–70'ini kaplaması iyi bir başlangıçtır. Uzun belgeselde daha az.
- **Leitmotif.** Ana karaktere ya da fikre 3–5 notalık bir tema bağla ve onu her önemli dönüşte farklı bir biçimde
  (yavaş, hızlı, tek enstrüman, tam orkestra) duyur. Final, temanın dönüştürülmüş hâlidir.
- Jenerik "piyano + yaylılar" yerine üslubun enstrümanlarını seç: minyatür için ney, kanun, ud, kudüm; ukiyo-e için
  shamisen ve koto; gravür için klavsen; piksel için chiptune.
- Konuşmanın altında **sözlü müzik kullanma.** İki ses aynı anda anlaşılmaz.

### 5.4 Seviyeler ve ducking

- Son miks (web/sosyal medya) **−14 LUFS** entegre, true-peak ≤ −1 dBTP (film.py güvenlik payıyla −1,5 hedefler). Yayın standartları daha düşüktür
  (EBU R128 −23 LUFS).
- **Konuşma altındaki müzik, sesten algısal olarak 18–24 dB aşağıda** olmalı. Konuşma olmayan bölümlerde müzik 6–10 dB
  yükselebilir. Audacity'nin otomatik ducking varsayılanı 12 dB'dir, bu bir alt sınırdır. Ses geniş, müzik yoğunsa
  20–25 dB'e çık.
- dB → çarpan dönüşümü (`volume` alanı doğrusaldır): −6 dB = 0.5, −10 = 0.32, −12 = 0.25, −18 = 0.126, −20 = 0.1,
  −24 = 0.063.
- Dosyalar farklı yükseklikte gelir: ElevenLabs müziği genellikle konuşmadan daha yüksek masterlanmıştır. Önce **ölç**,
  sonra hesapla:
  ```
  ffmpeg -hide_banner -i ses/l01.mp3  -af ebur128=framelog=quiet -f null -   # "I: -18.7 LUFS"
  ffmpeg -hide_banner -i ses/muzik.mp3 -af ebur128=framelog=quiet -f null -   # "I: -11.2 LUFS"
  hedef_müzik = konuşma_LUFS − ayrım   →  −18.7 − 20 = −38.7
  volume = 10 ** ((hedef_müzik − müzik_LUFS) / 20)  →  10 ** (−27.5/20) ≈ 0.042
  ```
- Ses efektleri anlam taşıyorsa konuşmayla yarışmasın. Darbe efektini kelimenin üstüne değil, kelimeler arasındaki boşluğa
  koy.

**Ducking akışı.** film.py ve film3d müziği konuşma anlarında kendisi kısar: `"music": {..., "duck": 12, "duckRamp": 0.25}`,
efekt ve ambiyans kliplerine `"noDuck": true` (ayrıntı `docs/3d-ve-ses-hatti.md` §10.2). Bu zarf zamanlamadan hesaplanır.
Ses düzeyine tepki veren gerçek bir sidechain istersen müziği önceden işle:
1. Filmi müziksiz bir kez render et (ya da yalnız sesi: `--scale 0.25` hızlıdır) ve sesini çıkar:
   `ffmpeg -i taslak.mp4 -vn -ac 2 -ar 48000 vo.wav`.
2. Müziği sesle bastır:
   `ffmpeg -i muzik.mp3 -i vo.wav -filter_complex "[0:a][1:a]sidechaincompress=threshold=0.02:ratio=10:attack=20:release=400[d]" -map "[d]" muzik-duck.wav`.
3. Spec'te `music: {"file": "muzik-duck.wav", "loop": false, "volume": <konuşmasız bölüm seviyesi>}` kullan. Müziğin
   `t`'si 1. adımdaki hizayla aynı kalsın (genellikle 0).

**Kaynak ve lisans.** Ses üç yoldan gelir: ElevenLabs ile üretim (`voice.py tts|sfx|music`), açık lisanslı
kütüphaneler (`sounds.py search/get`; ayrıntı `docs/ses-kutuphaneleri.md`) ve kullanıcının kendi dosyaları. Hepsi
`CREDITS.md`'ye girer (`sounds.py` kaydı kendisi yazar, API'siz siteler için `add-local`). CC0 atıf istemez. CC BY
atıf ister (başlık, yazar, URL, lisans sürümü). NC lisanslar ticari işte ve reklamda kullanılmaz, bu yüzden ürün
filminde hiç seçme. Gerçek bir ses kaydı (gerçek kapı, gerçek kalabalık) çoğu zaman üretilmiş efektten daha
inandırıcıdır. Ambiyans için önce kütüphaneye bak, özel ve tuhaf sesler için üretime git.

**paint-ai'de:**
- Ambiyans: `voice.py sfx "<mekân> ambiyansı" --loop --duration 20 --out ses/amb-koy.mp3` → plan içi `audio` klibi
  (`loop: true`, `volume` 0.3–0.5). Klip `fadeOut` filmin **sonuna** göre çalışır. Sahne sonunda yumuşak bir çıkış için
  dosyaya önceden fade uygula: `ffmpeg -i amb.mp3 -af "afade=t=in:d=0.5,afade=t=out:st=9.5:d=0.5" amb-s2.wav`, ve
  `duration` ile kırp.
- Foley: her `tracks` aksiyon key'inin `t` değerine bir `audio` klibi koy. Temas karesi = klibin `t`'si. Katmanlı darbe
  = aynı `t`'de 2–3 klip.
- Sessizlik: o aralıkta hiçbir klip olmasın, müzik dosyasında boşluk olsun (bir cue'yu bitir, sonrakini `t` ile başlat).
  `music` tek dosyadır. Birden çok cue için cue'ları `audio` klipleri olarak koy (`from`, `duration`, `fadeIn`).
- Leitmotif: tek bir "tema" müziği üret, varyasyonlar için aynı tarif kelimeleriyle (enstrüman + tempo + mod) ikinci
  bir parça iste, ya da aynı dosyadan farklı `from`/`duration` kesitleri kullan.
- Son miks: spec'e `"loudness": -14` yaz. Teslimden önce `ffmpeg -i film.mp4 -af ebur128=framelog=quiet -f null -` ile
  doğrula.

---

## 6. Performans ve animasyon oyunculuğu

### 6.1 Oyunculuk beat'i

Ed Hooks'un ilkesine göre **düşünce sonuçlara, duygu eyleme götürür.** Karakter bir eylemi, onu değiştirmeye zorlayan bir
şey olana kadar oynar. Bu değişim anı bir **oyunculuk beat'idir**. Her beat dört aşamadan oluşur:
1. **Algı.** Bir şey olur: ses, replik, nesne.
2. **Düşünce.** Önce gözler hareket eder, sonra bir göz kırpma ve kaş değişimi gelir. Kararın görüldüğü an budur.
3. **Eylem.** Hazırlık → eylem → takip (follow-through).
4. **Hold.** Yeni durum okunsun diye 0.5–1.5 sn tutulur.

Repliğin kendisi değil, repliğin **öncesi ve sonrası** oyunculuktur. Karakter konuşmadan önce düşünür, konuştuktan sonra
karşı tarafın tepkisini bekler.

### 6.2 Hareket hiyerarşisi ve zamanlama

- **Gözler önde gider.** Bakış değişiminde sıra: gözler (0) → baş (2–4 kare sonra) → gövde (4–8 kare sonra). Hepsi aynı
  karede dönerse robotik görünür.
- **Göz kırpma düşünce değişimini işaretler.** Düzenli `blink` döngüsünün yanında, her bakış değişiminde ve her kararda
  elle bir kırpma ekle.
- **Jest vurguyu izler.** Bir cümlede tek bir net jest olsun ve vurgulanan kelimeye otursun. Jestin doruk noktası
  vurgulanan kelimenin başlangıcındadır, hazırlığı 0.2–0.3 sn önce başlar. Her kelimede jest yapan karakter sinirli ya da
  amatör görünür.
- **Dinleyen de oynar.** Konuşmayan karakter tamamen donarsa sahne ölür. Küçük baş sallamaları, nefes ve bakış ile hayatta
  kalır. Tepkiyi gag'in **sonrasına** koy, gag sırasında değil.
- **Hareketli hold.** Poz tutulurken nefes (`oscillate scaleY` çok küçük genlikle) ve seyrek kırpma sürsün. Tam donmuş
  karakter "kare donması" gibi okunur.
- **Ağırlık ve karakter.** Yaşlı karakter yavaş hazırlanır, kısa adım atar ve uzun hold yapar. Çocuk hızlı ve aşırı
  tepki verir. Otorite figürü az hareket eder ama her hareketi kesin ve tamdır.
- **Siluet testi.** Önemli pozun siyah siluetinde de eylem okunmalı (SKILL.md §3A).

### 6.3 2D kuklada sınırlar ve hileler

- Kukla tek açıdan çizilir (profil ya da üç çeyrek). Açı değişimi gerekiyorsa `switches` ile baş/gövde değiştir
  (Karagöz mantığı) ya da açı değişimini **kesmeye** sakla: yeni çekim, yeni çizim.
- El pozları ve ağız şekilleri değiştirmelidir (replacement). Dönen tek bir el yerine 3–4 el pozu çiz.
- Göz bebekleri ayrı bir grup olsun (`X-goz-bebek`). Bakış yönü küçük bir `x/y` ötelemesidir ve en ucuz, en etkili
  oyunculuk aracıdır.
- Kaşlar ayrı bir grup olsun. "Endişeli" ile "kızgın" arasındaki fark yalnızca kaşın eğimidir.

### 6.4 3D'de klip seçimi

- **Taban + üst katman.** Her karakterin bir `Idle` tabanı olur. Jest klipleri (`Wave`, `Yes`, `No`, `ThumbsUp`) onun
  üstüne 0.3–0.6 sn'lik çapraz geçişlerle gelir. Jest bitince Idle'a dönülür.
- **Klibin doğru yerinden başla.** `from` ile hazırlık pozunun başladığı yeri seç. Klibin başındaki ölü süreyi atla.
  `speed` 0.9–1.1 arası değerlerle klibi repliğe sığdır. Daha büyük oynamalar ağırlığı bozar.
- **Senkron dansı önle.** Aynı Idle'ı kullanan iki karakter aynı anda nefes almasın: farklı `from` (0.7 sn kaydır) ve
  `speed` (0.96 / 1.04) ver.
- **Dudak senkronu yoksa.** Diyalog çekimlerini OTS (konuşan arkadan), geniş plan ya da dinleyenin tepkisi üzerine kur.
  Konuşan karakteri jest klibiyle "konuştur". Anlatıcıyla anlatılan bir yapı seç.
- **Root motion.** Yürüme yolunu `inPlace` + `tracks.position` ile kendin çiz. Ayak kaymasını `--strip` ile kontrol et.

**paint-ai'de:**
- Göz → baş → gövde: aynı bakış değişimi için üç track, `t`'ler 0, +0.1, +0.25 sn. Baş için `easeOutBack` ile küçük
  bir aşma (overshoot) kullan.
- Kararda kırpma: `blink.times` listesine bakış değişiminin `t`'sini ekle.
- Vurgulu kelimeye jest: `ses/lXX.json` → `words[]` içinden vurgulu kelimenin `start`'ını bul. Kol track'inin doruk
  key'i `audio.t + start` anına, hazırlık key'i 0.25 sn öncesine gelsin.
- Dinleyen: `oscillate rotate` (baş, amp 2–3°, period 1.2) yalnızca diğer karakterin konuştuğu aralıkta çalışsın
  (`t0`/`t1`). Konuşan ağız `talk` + `who` ya da `lipsync` ile oynar.
- 3D jest çapraz geçişi: A `t1`/`fadeOut` ile B `t0`/`fadeIn` arasında örtüşme bırak (meshy-3d §8.4). Geçişi
  `--strip t-0.5 t+0.5 --strip-step 0.1` ile incele.

### 6.5 Sahneleme (blocking): kim nerede durur

2D filmde en sık görülen amatör izlenim "okul fotoğrafı"dır: herkes aynı çizgide, aynı boyda, eşit aralıklı durur,
kafalar kadraj kenarında kesilir, yakındaki figür uzaktakinin arkasında çizilir. Kurallar:

- **Perspektif ölçeği.** Figür boyu ayak çizgisiyle orantılı olsun: `h(y) = h1 · (y − ufuk) / (y1 − ufuk)`. Çocuk ×0.7,
  oturan figür ×0.78. Aynı satıra iki figür koyacaksan boylarını ve y'lerini en az %4 farklılaştır.
- **Kümeler, sıra değil.** Kalabalığı 2–4 kişilik gruplara böl (baba + oğul, iki kadın, üç tüccar). Gruplar arasında
  boşluk bırak, gruplar arası mesafeler eşit olmasın; her grup bir şeye dönük olsun (masaya, konuşana, olaya).
- **Derinlik sırası ayaklardan.** Çizim sırası ayak y'sine göre: aşağıdaki (yakındaki) sonra çizilir. Sahnenin büyük
  bölümünü başka yerde geçiren figüre sabit bir derinlik anahtarı ver (`z`), yoksa yürürken yanlış figürün önüne geçer.
  `y` ekseninde uzun yürüyen figürü iki ayrı aktöre böl (aynı kıyafet, iki derinlik) ve kesmede değiştir.
- **Baş payı.** Letterbox (2.39) bandı içinde başın üstünde figür boyunun en az %8'i boşluk kalsın. Bandın kenarı başı
  ya da boynu kesmesin. Arka plandaki figüranlar bu kuralı bozuyorsa o çekimde gizle; önemli karakteri kadraja göre
  yerleştir, kadrajı figürana göre değil.
- **Yüz kapanması.** Bir karakterin yüzü bir başkasının arkasında %50'den fazla kalmasın (geçerken anlık kapanma hariç).
  Kamera bir karakteri izliyorsa o karakter yolu boyunca kimsenin arkasından geçmesin.
- **Konuşan görünür.** Diyalog satırı sırasında konuşanın yüzü ekranda (CU/MCU) ya da ekran dışındaysa dinleyenin
  tepkisi ekranda olsun. Uzaktan konuşan küçük figür "kim konuşuyor?" sorusu doğurur.
- **Kadraj figürden hesaplanır.** Kamerayı elle tahmin etme: figürlerin çekimdeki gerçek konumlarından (ofset ve ölçek
  dahil) birleşik kutuyu al, boyuta göre kes (WS tam boy, MWS diz üstü, MS bel üstü, MCU göğüs üstü), baş payı ekle,
  bandı arka planın dışına taşırma.

**paint-ai'de:** `scripts/stagekit.py` → `Scene.fig/walker/prop` (ayak y'sine göre otomatik sıralama, `z=` anahtarı),
`F(*ids, size="MWS", k=1.05, lead=0.2)` otomatik kadraj, `declutter` (başı kesilecek figüranı o çekimde gizler ve
listeler). Kontrol: `python SKILL_DIR/scripts/blocking.py spec.json` → HEADCUT / NECKCUT / DEPTH / FACE hatası (çıkış
kodu 1), CROWD / LINEUP / STATIC / LONG uyarısı, sonda tempo özeti (ortalama, medyan, en uzun çekim, ekranda hareket
oranı). Figürlerde `data-actor="1"`, kutu `data-box="x0 y0 x1 y1"` (100 birim = boy) ve `data-head` (baş oranı) olsun.

### 6.6 Yaşayan kare: nefes, bakış, el kol, el kamerası

Kullanıcıların en çok şikâyet ettiği şey "çok bekleme, çok az animasyon"dur. Sayısal hedefler:
- **Ortalama çekim ≤ 4.5 sn** (anlatılı belgeselde bile), hiçbir çekim 8 sn'yi geçmesin; uzun repliği kelime
  sınırlarında 2–3 çekime böl (`wcut(lid, word="...")` / `wcut(lid, 0.5)`). Kesme kelime sonuna +0.05 sn düşsün.
- **Tam durgunluk ≤ 3.5 sn.** Ekranda her an bir şey hareket etsin (blocking.py "motion on screen %" ≥ %85).
- **Her figürde yaşam katmanı:** nefes (scaleY %0.5, 3.2–4.6 sn), baş salınımı (1.5–3.5°, 3.5–6.5 sn), göz kırpma
  (2.8–4.4 sn, düzensiz), bakış kayması (göz bebeği `-bak` grubu), boşta kol salınımı (1–2.5°), gövde ağırlık aktarımı.
  Hepsi rastgele fazla: iki figür aynı anda nefes almaz.
- **El kamerası:** her çekimde kadraj genişliğinin %0.15'i kadar yavaş x/y sürüklenmesi. Kilitli kamera bilinçli
  seçimse kapat.
- **Her çekimde en az bir oyunculuk fiili:** baş çevirme, bakış, kaş, kol jesti, baş sallama, yürüme/varış. Hareketsiz
  kalabalık çekimi bile bir kişinin dönmesiyle yaşar.
- **Kamera her çekimde bir şey yapar:** itme, çekme, pan, izleme ya da eğim; en az %5 boyut değişimi veya kadrajın
  %5'i kadar kayma. Sabit kamerayı yalnız en güçlü repliğe sakla.

**paint-ai'de:** `stagekit.Shot` fiilleri: `walk/arrive` (bacak-kol salınımı + yaylanma), `turn`, `look`, `brow`, `arm`,
`nod`, `tear`, `show`, `only/hide`; `Shot.life()` yaşam katmanını ve el kamerasını her çekime otomatik ekler.

### 6.7 Yakın plan ve dudak senkronu (2D)

- **Her diyalog satırı bir CU/MCU ile.** Konuşan ressamca bir portre (göğüs üstü, kadrajın ~%80'i) olarak ayrı bir sahne
  dosyasında: arka plan aynı mekânın bulanık kırpımı (sığ alan derinliği, `blur` 7–10), üstüne sahnenin ışığına uygun
  renk tonu ve vinyet. Portrenin yüzü kadrajın 1/3 çizgisinde, bakış yönünde boşluk.
- **Karşı çekim kuralı.** A solda sağa bakar, B sağda sola bakar; kesmede taraf değişmez (180°).
- **Ağız viseme ile.** Portre ağzı `{pid}-agiz-{rest,A,E,O,U,I,MBP,FV,etc}` grupları; figür ağzı daha az şekille
  (`rest,A,E,O,MBP,FV`). spec'te üst düzey `lipsync` girdisi hizalama JSON'una (ElevenLabs karakter zamanları) bağlanır.
- **Yüz mimiği.** Kaş grubu (`-kas`, y ötelemesi: −2 endişe, +2 sert), göz bebekleri (`-bak`), göz kapağı (`-goz`
  kırpma), gözyaşı (`-yas`). Duygu ifadesi `expr` ile çizimde de değişir (neutral / worried / sad / stern / fear / smile).
- **Tepki çekimi.** Önemli replikten sonra dinleyenin CU'su 1.5–2.5 sn: bakış kayar, kaş oynar, gerekirse gözyaşı.
- **Portre hareketi.** Göğüs nefesi, baş salınımı, konuşurken başın küçük vurguları; kamera 3–5 sn'de %6–10 içeri itsin.
- **Konuşan görünsün.** Bir satırın en az %50'sinde (ideal %60+) konuşanın ağzı ekranda olsun. Dinleyen ve ayrıntı çekimleri kalan kısımla sınırlı kalsın. Uzun dikte ya da anlatı satırını konuşan → ayrıntı → konuşan diye böl. `blocking.py` altındaki `MUTE` uyarısı bunu ölçer. Sonradan eklenen tempo kesmelerinden sonra yeniden çalıştır.
- **Açıklık telefona göre.** Viseme açıklığı (portre ölçüsünde) yaklaşık şöyle: A ≈ 0.42, O ≈ 0.34, E/L ≈ 0.26, I ≈ 0.15, ünsüzler (`etc`) ≈ 0.12. Dişler ve ağız içi görünsün. Daha küçük açıklıklar 480p'de kapalı ağız gibi okunur. Kontrolü `film.py --strip` ile kelime içinden 1/12 sn aralıkla yap.
- **Konuşma beden dili.** Her kelimede başta küçük bir vuruş olsun: portrede 4–6 px aşağı eğilme ve ±1.5° yatma, figürde ±4°. Vuruşlar pencereli ve toplamalı döngü olarak eklenir; `turn`/`look` key'leriyle çakışmaz (`stagekit.talk_pass`, `speaks()` verilen her satıra otomatik uygulanır).

---

## 7. Renk ve ışık

### 7.1 Renk senaryosu (color script)

Pixar'da renk senaryosu üretimin başında yapılır: her sahne için küçük, soyut bir resim çizilir ve yan yana konur. Amaç
nihai görüntüyü değil her sahnenin **duygusal tonunu** göstermektir. Film boyunca neyin değiştiği tek bakışta görünür.
- Filmin bir "ev paleti" olsun (1. perde). 2. perde bu paletten uzaklaşır (doygunluk artar ya da azalır, sıcaklık kayar).
  Doruk ya en yüksek kontrastı ya da bütün film boyunca saklanmış bir vurgu rengini taşır. 3. perde ev paletine
  **dönüşmüş** olarak döner.
- **Tek vurgu = tek anlam.** Kırmızı bir mendil yalnızca anneyi temsil ediyorsa başka hiçbir şey kırmızı olmasın.
- Sıcak / soğuk eşlemesi bağlamsaldır, mutlak değildir:
  - sıcak (turuncu, altın, kırmızı): yakınlık, ev, güvenlik ama aynı zamanda tehlike, öfke, ateş;
  - soğuk (mavi, camgöbeği, mor): yalnızlık, sükûnet, gece, hüzün, mesafe;
  - doygunluğu düşük: anı, kayıp, yorgunluk; doygunluğu yüksek: hayal, çocukluk, coşku;
  - gün doğumu umut, gün batımı nostalji ya da veda, gece gizem ya da gerilim.
- Mekân/karakter renkleri ile duygu renkleri çatışmasın: önce duygu eğrisini (§1.4) çiz, renk onu izlesin.

### 7.2 Değer kontrastı ve odak

- Göz önce **en yüksek kontrasta**, sonra en doygun renge, sonra yüze ve harekete gider. Odağı bu dördünün kesiştiği yere
  koy.
- Ortamın değerini sıkıştır (orta tonlar). Özneyi açık-koyu sınırına yerleştir. Kenarları kararmaya bırak (vinyet).
- Atmosferik perspektif: uzak düzlemler daha açık, daha az doygun, daha mavi. 2D'de derinliği tek başına bu kural verir.
- 480 px testi: kare küçültüldüğünde de özne okunuyor mu?

### 7.3 3D'de ışık ruh hâli

| Ruh hâli | `environment` | Ek `lights` / `style` |
|---|---|---|
| Nötr, ürün, tanıtım | `studio` | rim güçlü (ayrışma), `toneMapping: "aces"` |
| Nostalji, veda, romantik final | `sunset` | alçak sıcak key, arkadan mavi rim. Uzun gölge = zamanın geçtiği |
| Gizem, gerilim, korku | `night` | key zayıf, rim güçlü (siluet). `fog` derinlik ve tehdit verir |
| Masal, çocuk, çizgi roman | `toon` | `shading: "toon"`, `toonSteps` 2–3, `outline` açık |
| Dram, sorgu (low-key) | `night` ya da `studio` | tek yönlü sert key (`directional`, intensity 3), fill neredeyse yok |
| Komedi (high-key) | `studio` / `toon` | fill yüksek, gölge yumuşak, doygunluk yüksek |

`style.saturation`/`contrast` bütün film için sabittir. Perdeler arası renk değişimi için ya her perdeyi ayrı bir spec3d
olarak render edip birleştir, ya da `overlaySvg` içinde opaklığı canlandırılan bir renk katmanı kullan (aşağıda).

**paint-ai'de:**
- Renk senaryosu sayfası: her planın kilit anını `film.py spec.json rs01.png --still T` ile al ve
  `ffmpeg -i rs%02d.png -vf "scale=320:-1,tile=8x1" -frames:v 1 renk-senaryosu.png` ile tek şerit yap. Read ile bak:
  eğri görünüyor mu, doruk farklı mı?
- 2D renk geçişi (grade): SVG'nin üstüne `<rect id="grade-soguk" fill="#1b2a4a" style="mix-blend-mode:multiply" opacity="0"/>`
  koy ve `opacity` track'iyle 0 → 0.35 götür. Gün doğumu için iki gök katmanı tarifi film-yapimi §6'da.
- 3D renk geçişi: `overlaySvg: {"svg": "grade.svg", "blend": "soft-light", "tracks": {"sicak": [...], "soguk": [...]}}`.
  Karakter de dahil her şey renklenir.
- Palet kilidi: 3D'de `style.palette` (+ `paletteMix` 0.4–0.7) 2D sahne paletiyle aynı renkleri kullansın. 2D'de palet
  üretici dosyanın başında sabittir (SKILL.md §3A).
- Kontrast kontrolü: `--still` karesini `--scale 0.4` ile render et (≈ 480 px) ve Read ile bak.

---

## 8. Tür tarifleri

Her tarif bir başlangıç planıdır: süreyi kullanıcı belirler, oranları koruyarak ölçekle (§1.5). Tablolarda t saniyedir.

### 8.1 Tarihî belgesel (Osmanlı minyatürü) — örnek 90 sn

**Yapı:** kishōtenketsu ya da kronolojik. Anlatıcı + minyatür sayfaları. Duygu eğrisi: merak → gerilim → insani an →
tefekkür.
**Görsel dil:** düz perspektif, kuş bakışı. Kamera minyatürün içinde "gezer" (Ken Burns + paralaks). Mekân değişimi
sayfa çevirmedir (`wipe-left`). İmza çekimi: minyatürün çerçevesinin açılıp sayfanın bir sahneye dönüşmesi.

| # | t | Ölçek | Kamera | Görüntü | Ses | Geçiş |
|---|---|---|---|---|---|---|
| 1 | 0–6 | ECU → MS | pull-out (zoom 3 → 1.4) | altın varak üzerinde bir göz, sonra yüz | tek kudüm vuruşu, sonra ney | fade-in 0.3 |
| 2 | 6–16 | EWS | yavaş pan sağa, paralaks | şehir, kervan yolu | anlatım L1 (yer + yıl), ambiyans | wipe-left (sayfa) |
| 3 | 16–28 | WS → MS | push-in | kafile, yazıcı defteri | L2, kalem cızırtısı (foley) | cut |
| 4 | 28–34 | ECU insert | sabit | defterdeki isim, mürekkep kendini yazar (`draw`) | yalnız kalem sesi, müzik susar | cut |
| 5 | 34–48 | MCU / CU | çok yavaş push | anne ve çocuk | L3 (insani ayrıntı), müzik yalnızca kanun | crossfade 1.0 |
| 6 | 48–52 | — | sabit | çocuğun elinde nesne (kurulum) | **sessizlik** | cut |
| 7 | 52–70 | WS | crane (tilt yukarı + zoom out) | kafile uzaklaşır, gökte altın | L4, M1 teması yükselir | cut |
| 8 | 70–84 | MS | push-in | yıllar sonra: aynı nesne başka bir elde (karşılık) | L5 | crossfade 2.5 (yıllar) |
| 9 | 84–90 | EWS | pull-out, kartuşta başlık | açılış kompozisyonunun yankısı | ney son cümlesi | fade 1.5 |

**Ses:** ney/kanun/kudüm. Anlatıcı sakin, orta yaşlı (`stability` 0.5–0.6). Anlatım altında müzik 20 dB aşağıda.
Ambiyans: kuş, rüzgâr, uzak kalabalık.
**Renk:** lacivert-altın ev paleti → 5–6. planlarda soğuk ve az doygun → finalde altın geri döner.
**paint-ai'de:** her sayfa ayrı bir SVG olur (`scenes[].svg`). Kartuş başlıkları `titles` yerine SVG içinde yazılır ve
`draw` + `opacity` ile belirir. Yer/yıl bilgisi `titles` `pos: "lower-third"` ile verilir. `FACTS.md` zorunlu. Kamera
key'leri `manifest.json` satır başlarına bağlanır.

### 8.2 Masal / çocuk hikâyesi — örnek 2 dk

**Yapı:** "Bir varmış bir yokmuş" çerçevesi + **üç deneme** (iki başarısızlık, üçüncüsü farklı bir yolla başarı) + kıssa
yerine imgeyle biten son. Duygu eğrisi yumuşaktır, gerçek tehlike yoktur, ama bir "korkulu an" vardır.
**Görsel dil:** sıcak, doygun, yuvarlak formlar. Göz hizası çocuk boyundadır (dünya büyük görünür). Çekimler 4–6 sn
sürer, kamera yavaş ve öngörülebilir hareket eder.

| Bölüm | t | Plan sayısı | Kamera | İçerik |
|---|---|---|---|---|
| Açılış | 0–12 | 2 | iris açılır, EWS → WS | kitap sayfası gibi dünya, "Bir varmış..." |
| Olağan dünya + istek | 12–30 | 3 | sabit + yavaş pan | kahraman ve isteği (göster: istediği şeye uzanır) |
| Deneme 1 | 30–50 | 3 | WS, sabit | ilk yöntem, komik başarısızlık |
| Deneme 2 | 50–70 | 3 | aynı kadraj, aynı kurulum | daha büyük başarısızlık (tekrar + tırmanma) |
| Korkulu an | 70–82 | 2 | push-in, renk soğur | yalnızlık, sessizlik |
| Deneme 3 | 82–102 | 4 | yeni açı (alçak), daha hızlı kesme | yardım ya da içgörü, başarı |
| Son | 102–120 | 2 | pull-out, iris kapanır | açılış imgesinin yankısı, yeni dengesiyle |

**Ses:** sıcak anlatıcı ses + karakter sesleri (her karaktere ayrı ses). Altyazı ≤ 13 karakter/sn. Her denemede aynı müzik
cümlesi, ama her seferinde bir enstrüman eklenir. Başarısızlıklarda "pıt" ve "boing" gibi tonlar kullanılır, korkulu anda
yalnızca rüzgâr.
**paint-ai'de:** üç deneme aynı `camera.view` değerini kullanır (komedi ve çocuk dilinde tekrar = beklenti).
Açılışta `transition: "iris"`, kapanışta §4.6'daki kapanan iris maskesi. `slide-left` sayfa geçişi olarak kullanılabilir.
Korkulu an `grade-soguk` katmanıyla verilir.

### 8.3 Müzik videosu / dans (3D) — örnek 120 BPM, 64 sn

**Yapı:** giriş 4 ölçü (8 sn) → kıta 8 ölçü (16 sn) → nakarat 8 ölçü (16 sn) → köprü 4 ölçü (8 sn) → son nakarat
8 ölçü (16 sn). Bu yapı müzik ızgarasından türetilir.
**Kural:** klip değişimleri ölçü başlarına, kamera ölçeği değişimleri cümle başlarına, kesmeler vuruşlara düşer. Nakarat
görsel olarak tekrar eder ve büyür.

| Bölüm | t | Kamera | Klip | Kesme sıklığı |
|---|---|---|---|---|
| Giriş | 0–8 | WS sabit, fov 35, `night` ışığı, silüet | `Idle`, 6. sn'de ilk adım | kesme yok (tek plan) |
| Kıta | 8–24 | MS, yavaş truck sola | dans A | 2 ölçüde bir (4 sn) |
| Nakarat 1 | 24–40 | **orbit** 180°, fov 28 | dans B | her ölçüde (2 sn) |
| Köprü | 40–48 | CU (baş takibi), sonra EWS crane | `Idle` → yavaş jest, `speed` 0.8 | tek plan, nefes |
| Son nakarat | 48–64 | orbit 360° + `shake` vuruşlarda, fov 24 | dans B + C | yarım ölçüde (1 sn) |

**Ses:** müzik tek kaynaktır. Kesme vuruşun 1 kare önünde. Ayak darbesi efektleri (isteğe bağlı) vuruşlara oturur.
**paint-ai'de:** film3d.py'de "kesme" kamera key'inin anlık değişimidir: aynı `t` değerine iki key ver
(`{"t": 23.96, ...eski}`, `{"t": 24.0, ...yeni, "ease": "step"}`) ya da her bölümü ayrı spec3d olarak render edip
birleştir. Orbit için `orbit` `t0`/`t1` cümle sınırlarına gelir. Klip geçişlerinde `fadeIn`/`fadeOut` = yarım vuruş
(0.25 sn). Müzikte BPM'i 120 iste, dalga resmiyle `t0`'ı doğrula (§4.6). 2D varyant: `oscillate` döngülerinin `period`
değeri = 60/BPM'in katları (yürüme = 2 vuruş), `phase` ile vuruşa kilitle.

### 8.4 Aksiyon sahnesi — örnek 30 sn

**Yapı:** gerilim (yavaş) → patlama (hızlı) → sonuç (yavaş). Coğrafya ilk 5 sn'de kurulur, 180° çizgisi hiç bozulmaz.
Seyirci kimin nerede olduğunu her an bilir.

| # | t | Ölçek | Kamera / kesme | Aksiyon | Ses |
|---|---|---|---|---|---|
| 1 | 0–4 | WS | sabit | iki rakip, aralarında mesafe (coğrafya) | rüzgâr, sessizlik |
| 2 | 4–7 | CU A ↔ CU B | yavaş push, kesmeler 1.5 sn | gözler, el kılıçta | kalp atışı |
| 3 | 7–7.4 | ECU | — | parmak sıkılır (hazırlık) | **tam sessizlik** |
| 4 | 7.4–8.4 | MS | hareket üzerinde kesme | hamle | whoosh + darbe (3 katman) |
| 5 | 8.4–15 | MS/CU dönüşümlü | 0.6–1.2 sn'lik kesmeler, her darbede `shake` + punch-in | 3 darbe takası | darbe efektleri, müzik vuruşları |
| 6 | 15–16.5 | WS | sabit (coğrafyayı yeniden kur) | A düşer | gövde düşüşü |
| 7 | 16.5–20 | CU | yavaşlama (speed 0.5) | son hamle hazırlığı | ses boğuklaşır |
| 8 | 20–21 | ECU | smash cut | darbe anı, 2–4 karelik **hold** | tek yüksek ses, sonra kesilir |
| 9 | 21–30 | EWS | yavaş pull-out | sonuç, toz çöker | yalnız rüzgâr, müzik geç girer |

**Kurallar:** darbe anında 2–4 kare hold (vuruş okunsun). Darbeden önce mutlaka hazırlık gelsin. Hız kontrastı yarat:
yavaş → çok hızlı → durgun. Kamera sarsıntısını yalnızca temas anında kullan.
**paint-ai'de:** darbe = `tracks` key'i + `hold: 0.1` + `@camera` `shake` (`t0` = temas, 0.3 sn, `decay`) + aynı `t`'de
2–3 `audio` klibi. Punch-in = `camera` key'i `easeOutExpo` ile 0.15 sn'de zoom 1 → 1.25. 3D'de yavaşlama klip
`speed` 0.5 ile yapılır. Temas karesini `--strip t-0.4 t+0.4 --strip-step 0.08` ile incele.

### 8.5 Duygusal dram anı — örnek 45 sn

**Yapı:** tek sahne, tek dönüm. Önemli olan repliğin kendisi değil, söylenmeden önceki sessizlik ve sonraki tepkidir.
**Görsel dil:** uzun planlar (6–10 sn), yavaş push-in, MS → CU. Kamera neredeyse fark edilmez.

| # | t | Ölçek | Kamera | İçerik | Ses |
|---|---|---|---|---|---|
| 1 | 0–8 | WS | sabit | iki karakter, aralarında boşluk (kompozisyon ilişkiyi anlatır) | oda tonu, saat tıkırtısı |
| 2 | 8–16 | MS (A) | 8 sn'de çok yavaş push %12 | A bir şey söyleyecek, söyleyemez (göz kaçırma, kırpma) | oda tonu |
| 3 | 16–22 | CU (A) | sabit | replik | ses, müzik **yok** |
| 4 | 22–32 | CU (B) | push %8 | B'nin tepkisi — A'nın sesi L-cut ile B'nin üstünde biter | 1.5 sn sessizlik, sonra müzik çok alçaktan girer |
| 5 | 32–38 | ECU | sabit | eller birbirine yaklaşır (ya da uzaklaşır) | müzik yükselir |
| 6 | 38–45 | WS | pull-out | açılış kompozisyonu, ama boşluk kapanmış (ya da büyümüş) | müzik cümlesi biter |

**Renk:** soğuk → sıcak geçiş (`grade` katmanı 30 sn boyunca). Pencere ışığı tek kaynak.
**paint-ai'de:** push = `camera` w %8–12 küçülür, `easeInOutSine`, plan süresinin tamamında. Düşünme: göz bebeği track'i +
`blink.times`. Müzik girişi repliğin **sonrasına**, `fadeIn` 2–3 sn. Tepki planına konuşma süresinin 1.5–2 katı süre ver.

### 8.6 Komedi gag — örnek 20 sn (üçlü kural)

**Yapı:** kurulum (desen) → tekrar (beklenti) → bozulma (punchline). İlk iki tekrar deseni kurar, üçüncüsü bükülür.
Olay aynen tekrarlanmaz, desen tekrarlanır. Her tekrar biraz büyür.
**Zamanlama:** punchline'dan önce 0.4–0.8 sn'lik bir "vuruş" (duraklama), sonrasında 1–2 sn tepki hold'u. Tepki gag'in
sonrasına konur, sırasında değil. Sakin bir "düz adam" bakışı kahkahayı onaylar.
**Kamera:** komedi geniş ve sabit kadrajı sever. Fiziksel gag bütün bedenle okunur, kamera hareketi şakayı öldürür.

| # | t | Ölçek | İçerik | Ses |
|---|---|---|---|---|
| 1 | 0–3 | WS (sabit) | kedi rafa zıplar, başarır (desen) | "pat" |
| 2 | 3–6.5 | aynı kadraj | daha yüksek rafa zıplar, başarır, kendini beğenmiş poz (hold 0.8) | "pat" + küçük müzik vurgusu |
| 3 | 6.5–9 | aynı kadraj | en yüksek rafa hazırlanır, **uzun hazırlık** (abartılı anticipation) | sessizlik |
| 4 | 9–9.6 | aynı kadraj | zıplar ... ve raf yerine perdeye yapışır | yırtılma sesi |
| 5 | 9.6–11 | CU | kedinin yüzü, sakin (göz kırpma) | sessizlik (vuruş) |
| 6 | 11–13 | WS | perde yavaşça kayıp düşer | uzun "zzzıııp" + düşüş |
| 7 | 13–20 | MS (düz adam) | başka bir kedi izliyor, tek kaşını kaldırır (hold) | — / smash cut ile müzik |

**paint-ai'de:** üç zıplama aynı `camera.view` ve aynı ölçekteki `tracks` yapısıyla, artan `y` genliğiyle yapılır. Kahkaha
anında kamera hareket etmez. Vuruş `hold` ile verilir. Tepki CU'su ayrı bir plan olur (`cut`). Ses efektleri temas
karelerine oturur. Gag küçük resimde okunmuyorsa çıkar (tek okunan gag, üç okunmayan gag'den iyidir).

### 8.7 Ürün / tanıtım filmi — örnek 30 sn (16:9 ve 9:16)

**Yapı:** kanca (0–3) → sorun ya da arzu (3–8) → ürün ifşası (8–12) → 3 fayda (12–24, her biri 4 sn) → kanıt/duygu
(24–27) → çağrı + logo (27–30, kart ≥ 3–4 sn).
**Görsel dil:** temiz, yüksek kontrastlı, bol boşluklu. Ürün her zaman ışığın en parlak yerindedir. Fayda başına tek fikir
ve tek metin olsun.

| # | t | Kamera | İçerik | Metin | Ses |
|---|---|---|---|---|---|
| 1 | 0–3 | ECU makro, hızlı push | ürünün en çarpıcı ayrıntısı ya da sorunun görüntüsü | — | keskin bir efekt + müzik girişi (vuruşta) |
| 2 | 3–8 | MS, sabit | sorun yaşayan karakter | — | — |
| 3 | 8–12 | 3D turntable (`orbit` 90°), `studio` ışığı | ürün ifşası, rim ışığı | ürün adı (alt bant) | müzik nakarata girer |
| 4–6 | 12–24 | her fayda bir hareket türü (push / pan / orbit) | fayda gösterimi | ≤ 5 kelime, her biri ≥ 2.5 sn | vuruşlarda kesme |
| 7 | 24–27 | CU yüz | memnuniyet | — | müzik doruk |
| 8 | 27–30 | sabit, logo | çağrı | "Şimdi dene" + URL | müzik son akoru |

**Kurallar:** sessiz izlenebilsin (sosyal medyanın çoğu sessiz izlenir), bu yüzden metin ve görüntü tek başına anlamı
taşımalı. 9:16'da metni üst %10 ve alt %20 güvenli alanın dışında tut. Marka rengi zemin değil vurgu olsun. Lisanslı
olmayan müzik ve CC BY-NC ses kullanma.
**paint-ai'de:** `size: [1080, 1920]` ile dikey sürüm. Her çekimi dikey kadraja yeniden çerçevele (`camera.view`),
yalnızca kırpma yapma. Ürün 3D ise film3d.py `environment: "studio"`, `orbit` ve `ground: {"type": "shadow"}`
kullanılır. 2D arka plan `backgroundSvg` ile verilir. Fayda metinleri `titles` (`size` 0.06–0.08, `pos: "center"`) olur.
`subtitleStyle.bottom` 0.22 civarına çıkar (9:16 arayüz çubukları için).

### 8.8 Şiir / ilahi görselleştirme — süre okumanın süresidir

**Yapı:** her beyit (ya da kıta) bir imgedir. Şiirin kendi yapısı (açılış beyti, gelişme, "nakarat" mısra, mahlas beyti)
filmin yapısıdır. Kishōtenketsu ile iyi uyuşur: dönüş beyti = görsel dönüş.
**Görsel dil:** sözcüğü **birebir** resmetme. "Gül" mısraında gül çizmek yerine mısraın duygusunu taşıyan bir imge seç
(ışık, su, rüzgârda sallanan selvi). Uzun planlar (6–12 sn), yavaş `crossfade` (1–2 sn), mürekkebin yayılması,
hattın kendini yazması (`draw`).

| Birim | Süre | Görüntü | Kamera | Metin |
|---|---|---|---|---|
| Açılış (sessiz) | 3–5 sn | boş kâğıt / ufuk | sabit | — |
| Beyit 1 | okuma + 1.5 sn | imge A | çok yavaş push | mısralar `titles` ya da hat olarak, okumayla eşzamanlı |
| Beyit 2 | okuma + 1.5 sn | imge A'nın gelişimi | pan | — |
| Dönüş beyti | okuma + 2 sn | karşıt imge (renk değişir) | sabit, sonra pull-out | — |
| Mahlas / son | okuma + 3 sn | açılış imgesinin yankısı | pull-out, fade | — |

**Ses:** okuyucu sesi tek ve sade olsun. Müzik tek enstrümanla, makam/mod şiirin duygusuna uyumlu, mısralar arasında
nefes alacak şekilde çalsın. İlahi ezgiliyse görüntü ezginin cümlelerine kesilir (§4.6).
**Saygı:** dinî metinlerde kutsal kişileri tasvir etme. Hat, tezhip, doğa ve ışık kullan. Metni değiştirme, kaynağını ve
şairini `CREDITS`/`FACTS`'e yaz.
**paint-ai'de:** her beyit `dialog.json`'da bir satırdır (`pause_after` 1.0–1.5). Plan süresi = satır süresi +
`pause_after`. Ekrandaki mısra okunuşla eşzamanlıysa altyazı ve başlığı aynı anda gösterme: ya `titles` (şiirsel
tipografi) ya `subtitles`. Hat `draw` ile kendini yazar, süresi okunuş süresi kadar olur. Ardından §4.5'teki tutma süresi
gelir.

---

## 9. Yönetmenin kontrol listeleri

### 9.1 Ön hazırlık (çizimden önce)
- [ ] Süre, dil, anlatıcı/diyalog ve kullanıcının malzemesi **tek turda** soruldu, varsayımlar tretmana yazıldı.
- [ ] Logline 4 parçalı (kahraman, istek, engel, bedel). Öncül tek cümle.
- [ ] 3 aday yapı yazıldı, seçim gerekçelendirildi, duygu eğrisi çizildi.
- [ ] Kanca ilk 3 sn'de. Kapanış imgesi açılışı yankılıyor. Kurulum/karşılık çiftleri listelendi.
- [ ] Çekim listesinde her satırın **amacı** var. En az 4 hareket türü ve 1 imza çekimi var.
- [ ] Renk senaryosu ve ses konsepti (ambiyans, cue tablosu, sessizlik anları) yazıldı.
- [ ] Krediyle çalışan adımların (ElevenLabs, Meshy) maliyeti hesaplandı ve onay alındı.

### 9.2 Animatikten sonra
- [ ] Seslendirme ve müzik olmadan da hikâye anlaşılıyor mu?
- [ ] Her yeni mekânın bir kuruluş planı var mı? 180° ve ekran yönü korunuyor mu?
- [ ] Tempo değişiyor mu (bir hızlanma, bir nefes)? Ortalama plan süresi türe uygun mu (§4.4)?
- [ ] Altyazı, başlık ve ekran metni okuma sürelerini karşılıyor mu (§4.5)?
- [ ] Toplam süre hedefle uyumlu mu? (`--dump` ile kontrol et.) Gerçek ses gelince sapma ±%5 içinde kalıyor mu?
- [ ] Zamanlama kilitlendi. Bundan sonra yalnızca animasyon ve cila yapılır.

### 9.3 İlk kurgudan (ilk tam render) sonra
- [ ] `--preview` kontakt sayfası: ölçekler çeşitli mi, art arda aynı kare var mı, özne her karede okunuyor mu?
- [ ] Kilit aksiyonlar `--strip` ile kontrol edildi: hazırlık, temas, aşma (overshoot), ağız senkronu.
- [ ] Her şey aynı anda hareket etmiyor mu? Her planda tek bir odak var mı?
- [ ] Ses: görünen her eylemin sesi var mı? En az bir sessizlik ve en az bir J/L-cut var mı? Müzik nerede başlıyor ve
      neden?
- [ ] Konuşma müziğin üstünde net duyuluyor mu (18–24 dB ayrım)?
- [ ] Film bir kez **tam hızda ve sesli** izlendi mi? Sıkılınan yer kısaltılır, anlaşılmayan yer uzatılır ya da netleştirilir.
- [ ] Tek düzeltme turu yapıldı.

### 9.4 Son teslim
- [ ] Loudness −14 LUFS (`ebur128` ile ölçüldü), clipping yok, `blackdetect` uyarısı yok.
- [ ] 480 px'te (küçük ekranda) özne, altyazı ve metin okunuyor.
- [ ] Teslim paketi: `film.mp4`, poster (en güçlü kare, `--still`), `.srt`, `TREATMENT.md`, `CREDITS.md` (her
      harici varlık + lisansı, ElevenLabs sesleri dahil), gerekiyorsa `FACTS.md`, tek komutluk `build` betiği.
- [ ] Kalan zayıf noktalar teslim notunda tek satırla belirtildi.

### 9.5 Sık yapılan amatör hataları

| Hata | Belirti | Çözüm (paint-ai) |
|---|---|---|
| Her şey aynı anda hareket ediyor | göz nereye bakacağını bilmiyor | bir anda tek aksiyon. Kamera hareket ederken karakter tutsun. Döngüleri `t0`/`t1` ile sınırla |
| Kuruluş planı yok | izleyici nerede olduğunu bilmiyor | her yeni mekânın ilk planı WS/EWS olsun, 2.5–4 sn |
| Sebepsiz kesme | kesmeler "zıplıyor" | her kesmenin bir sebebi olsun (yeni bilgi, tepki, aksiyon). Yoksa planı uzat ya da hareketle birleştir |
| Duvardan duvara müzik | duygu düzleşiyor, konuşma boğuluyor | spotting tablosu yap. Sessizlik ekle. Konuşma altında müzik ducking (§5.4) |
| Okunmayan altyazı | çok uzun satır, çok kısa süre, açık zeminde beyaz yazı | ≤ 42 karakter, ≤ 17 karakter/sn, `subtitleStyle.bg` aç. Uzun cümleyi böl |
| Çizginin geçilmesi | karakterler yer değiştirmiş gibi | 180° çizgisi. 2D'de figürü aynalama. 3D'de kamera konumlarını tek yarı uzayda tut |
| Çok uzun statik kare | "donmuş" his | 4 sn'den uzun planda en az yavaş bir push, nefes döngüsü ya da ikincil hareket olsun |
| Sürekli kamera hareketi | deniz tutması, hiçbir hareket önem taşımıyor | hareketlerin başında ve sonunda hold. Sabit planı da araç olarak kullan |
| Sürekli fade | amatör slayt gösterisi | %80–90 kesme. Fade yalnızca bölüm sonlarında |
| Özne çok küçük | telefonda bir şey görünmüyor | kilit anlarda özne ≥ kadraj yüksekliğinin 1/3'ü |
| Tepki yok | duygu yaşanmıyor | olaydan sonra tepki planı, olayın 1.5–2 katı süre |
| Hazırlıksız hareket | hareket "ışınlanma" gibi | her anlamlı harekete ters yönde bir hazırlık key'i (film-yapimi §2) |
| Görüntü sesi tekrarlıyor | anlatıcı ne gösteriliyorsa onu söylüyor | görüntünün göstermediğini söyle (§1.6) |
| Sonu olmayan son | film "bitiyor" ama kapanmıyor | açılış imgesinin yankısı + müziğin son cümlesi + fade 1.5–2 sn |

---

## 10. Kaynaklar

Hikâye ve yapı
- https://en.wikipedia.org/wiki/Kish%C5%8Dtenketsu · https://www.tvtropes.org/pmwiki/pmwiki.php/Main/Kishotenketsu · https://nofilmschool.com/what-is-kishotenketsu
- https://medium.com/film-courage/12-stages-of-the-heros-journey-christopher-vogler-eed53460ff7 · https://en.wikipedia.org/wiki/The_Writer%27s_Journey:_Mythic_Structure_for_Writers
- https://www.finaldraft.com/blog/big-breaks-crash-course-on-writing-loglines-look-for-the-big-but · https://savethecat.com/tips-and-tactics/how-and-why-to-write-a-good-logline · https://www.studiobinder.com/blog/write-compelling-logline-examples · https://www.backstage.com/magazine/article/what-is-a-logline-1630/
- https://www.nyfa.edu/student-resources/pixars-rules-for-great-storytelling/ · https://tubefilter.com/2012/06/12/pixar-rules-of-storytelling/
- https://en.wikipedia.org/wiki/Kuleshov_effect · https://www.britannica.com/topic/Kuleshov-effect
- Anlatım hızı: https://typecast.ai/learn/?p=15068 · https://www.studiobinder.com/blog/narration-in-documentary/

Sinematografi
- https://www.studiobinder.com/blog/types-of-camera-shot-sizes-in-film · https://www.adobe.com/creativecloud/video/discover/types-of-shots-in-films.html
- https://www.studiobinder.com/blog/what-is-the-180-degree-rule/ · https://www.studiobinder.com/blog/what-is-an-eyeline-match/ · https://www.studiobinder.com/blog/what-is-screen-direction-in-film/ · https://en.wikipedia.org/wiki/30-degree_rule
- https://nofilmschool.com/2017/06/how-to-capture-different-emotions-different-lenses · https://www.indepthcine.com/videos/focal-length · https://wolfcrow.com/what-is-focal-length-in-cinematography/

Kurgu
- https://www.studiobinder.com/blog/walter-murch-rule-of-six · https://nofilmschool.com/2016/11/6-rules-good-cutting-according-oscar-winning-editor-walter-murch
- https://www.davidbordwell.net/blog/2011/06/09/cognitive-scientists-1-screenplay-gurus-0/ · https://www.artforum.com/features/david-bordwell-2-195241/ · https://cinemetrics.uchicago.edu/
- https://en.wikipedia.org/wiki/J_cut · https://www.adobe.com/creativecloud/video/discover/j-cut-and-l-cut · https://www.techsmith.com/blog/how-to-edit-videos-l-cuts-and-j-cuts/
- https://www.adobe.com/creativecloud/video/discover/types-of-film-transitions.html · https://www.adobe.com/creativecloud/video/hub/ideas/what-is-iris-wipe · https://en.wikipedia.org/wiki/Wipe_(transition) · https://www.studiobinder.com/blog/what-is-a-wipe-transition/
- https://www.silvermansound.com/bpm-to-fps-calculator · https://support.apple.com/guide/final-cut-pro/ver65b55a2b7/mac · https://community.adobe.com/t5/premiere-pro-discussions/adjusting-tempo/m-p/11301404
- Altyazı: https://partnerhelp.netflixstudios.com/hc/en-us/articles/215758617-Timed-Text-Style-Guide-General-Requirements · https://backlothelp.netflix.com/hc/en-us/articles/215350158-Dutch-Timed-Text-Style-Guide

Ses
- https://www.overseeros.com/blog/background-music-volume-under-voiceover · https://www.storyblocks.com/resources/tutorials/how-to-balance-audio-premiere-pro · https://salford-repository.worktribe.com/OutputFile/1489990
- https://soundbridge.io/spotting-session-film · https://www.sfu.ca/~gotfrit/ZAP_Sept.3_99/s/spotting.html
- https://www.freesound.org/help/faq

Performans, renk, tür
- https://magazine.artstation.com/2020/01/acting-for-animators-with-ed-hooks/ · https://www.actingcoachscotland.co.uk/blog/principles-acting-animators-and-actors · https://adweaver.blogspot.com/2012/12/7-acting-principle-ed-hooks.html
- https://www.moma.org/audio/playlist/192/2575 · https://www.ted.com/ideas/how-color-helps-a-movie-tell-its-story/ · https://www.studiobinder.com/blog/what-is-a-color-script-definition/
- https://writersdigest.com/there-are-no-rules/comedy-writing-secrets-triples · https://studio.blender.org/blog/writing-funny-how-approach-humor-filmmaking · https://app.studyraid.com/en/read/103627/4638250/boarding-for-comedy-and-timing-gags
- https://flipeducation.ai/curriculum/us/arts/grade-12/choreography-for-camera · https://ojs.library.osu.edu/screendance/
- paint-ai iç belgeleri: `docs/film-yapimi.md`, `docs/meshy-3d.md` §8, `docs/elevenlabs.md`, `docs/lemo-opuscar-notlari.md`
