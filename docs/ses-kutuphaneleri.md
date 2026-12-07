# Açık lisanslı ses kütüphaneleri: efekt, ortam sesi, müzik

paint-ai filmlerinin sesi iki yoldan gelebilir:

1. **Üretim:** ElevenLabs ile seslendirme, efekt ve müzik üretilir (`scripts/voice.py`, bkz. [elevenlabs.md](elevenlabs.md)).
2. **Hazır kütüphane:** açık lisanslı ya da ücretsiz efekt ve müzik aranır, indirilir ve atfı kaydedilir (`scripts/sounds.py`, bu belge).

Bu belge platformların lisanslarını, tuzaklarını ve API'lerini karşılaştırır. Ardından `sounds.py` kullanımını ve sonuçların `film.py` spec'ine nasıl bağlanacağını anlatır.

> Bilgiler **Aralık 2026** itibarıyla resmî lisans, SSS ve API sayfalarından derlendi. Lisanslar değişebilir: yayından önce parçanın kendi sayfasına bakın. "doğrulanamadı" yazan maddeler resmî sayfadan teyit edilemedi; site bota kapalıydı ya da giriş istiyordu. Bu belge hukuki danışmanlık değildir.

<!-- toc -->
## İçindekiler

- [Kısa özet](#kısa-özet)
- [1. Karşılaştırma tablosu](#1-karşılaştırma-tablosu)
- [2. Hangi durumda hangisi?](#2-hangi-durumda-hangisi)
- [3. Derinlemesine: Freesound](#3-derinlemesine-freesound)
- [4. Derinlemesine: Pixabay (Sound Effects ve Music)](#4-derinlemesine-pixabay-sound-effects-ve-music)
- [5. Türk / Osmanlı / Orta Doğu geleneksel müziği](#5-türk--osmanlı--orta-doğu-geleneksel-müziği)
- [6. Lisans kopya kâğıdı](#6-lisans-kopya-kâğıdı)
- [7. `scripts/sounds.py` başvurusu](#7-scriptssoundspy-başvurusu)
- [8. `film.py` spec'ine bağlama](#8-filmpy-specine-bağlama)
- [Kaynaklar](#kaynaklar)
<!-- /toc -->

## Kısa özet

- **En güvenli (atıf yok, ticari serbest):**
  - Kenney (CC0)
  - Freesound'daki CC0 sesler
  - Sonniss GDC paketleri
  - Pixabay (Content ID kalkanına dikkat)
  - Mixkit efektleri
  - Gerçekten kamu malı olan tarihî kayıtlar
- **Atıfla serbest:**
  - CC BY: Freesound, Commons, ccMixter, OpenGameArt
  - Kevin MacLeod / Incompetech (CC BY 4.0)
  - Zapsplat'ın ücretsiz üyeliği
- **Kaçının:**
  - **NC** (monetize YouTube da ticari sayılır)
  - **ND** (filmle senkronlamak "uyarlama" sayılır)
  - Sampling+
  - BBC RemArc
  - "Personal use only" etiketli sesler
- **Sinsi tuzak, BY-SA müzik:** CC 4.0 lisanslarında müziği hareketli görüntüyle senkronlamak **her zaman uyarlama** sayılır. Film de BY-SA (ya da uyumlu bir lisans) olmak zorunda kalır. Bu yüzden `sounds.py search --license by` SA'lıları eler.
- **Content ID:** lisans doğru olsa bile otomatik hak talebi gelebilir. Pixabay (kalkan simgeli parçalar), Incompetech, FMA ve Free To Use bunu resmî olarak kabul ediyor. Hak talebi gelmeyeceğini yalnızca YouTube Audio Library garanti ediyor.

---

## 1. Karşılaştırma tablosu

Kısaltmalar: **Ticari** = ticari kullanım ve monetize YouTube. **Atıf** = kaynak gösterme zorunluluğu. **API** = programla arama ve indirme.

| Platform | Tür | Lisans | Ticari | Atıf | API | Not / tuzak |
|---|---|---|---|---|---|---|
| **Freesound** | Efekt, ambiyans, loop, saha kaydı | Ses başına: CC0, CC BY 4.0, CC BY-NC 4.0; eski 3.0 sürümleri ve emekli Sampling+ hâlâ var | CC0 ve BY: evet. NC ve Sampling+: hayır | BY'de zorunlu | **Var:** APIv2, `Authorization: Token`, 60/dk ve 2000/gün. Orijinal dosya OAuth2 ister | NC sonuçlarla karışık. Yükleyicinin AI tercihi var (`gen_ai_preference`). İşlenmemiş ses şarkıda Content ID'ye takılabilir |
| **Openverse** | Arama motoru: Freesound, Jamendo, Commons | Öğe başına CC ve PDM | Filtreyle (`license_type=commercial`) | Lisansa göre; hazır `attribution` metni var | **Var:** anahtarsız; 20 sonuç/sayfa, 100/dk, 1000/gün | Lisansı doğrulamaz. Freesound kayıtlarında `url` önizlemedir. Şu an ccMixter'ı indekslemiyor |
| **Wikimedia Commons** | Tarihî kayıt, müzik, efekt, telaffuz | Yalnız özgür lisanslar: CC0, PD, CC BY, CC BY-SA, GFDL. NC ve ND yasak | Evet | Dosya başına | **Var:** MediaWiki API, anahtarsız; User-Agent politikası geçerli | BY-SA çok yaygın. Meta veride HTML var |
| **Free Music Archive** | Müzik | Parça başına CC; çoğu NC. Eski "FMA-Limited" yalnız dinleme içindir | Yalnız NC olmayanlar | Başlık, sanatçı, kaynak, lisans | Yok (eski API 404) | NC parçalarda kendi uyarısı "Not compatible with YouTube". Sanatçılar Content ID kullanabiliyor |
| **ccMixter** | Remiks, stem, a cappella, enstrümantal | CC BY, BY-SA, BY-NC, Sampling+, PD (çoğu 3.0) | BY ve BY-SA | Zorunlu, şablonu var | **Var:** `api/query`, anahtarsız | NC karışık. Üçüncü taraflardan haksız Content ID talepleri bildirilmiş |
| **Incompetech** (Kevin MacLeod) | Müzik | CC BY 4.0; atıfsız kullanım için ücretli lisans | Evet; monetize serbest | Zorunlu, şablonu var | Yok | Müzik Content ID'ye **"ön-kayıtlı"**. Açıklamaya atıf yazıp itiraz edin; genelde 72 saatte kalkar |
| **Pixabay** | 130.000'den fazla efekt, müzik | Pixabay Content License | Evet | Gerekmez; "by X via Pixabay" önerilir | **Ses için API yok.** Resmî API yalnız görsel ve video | Kalkan simgesi Content ID kaydı demek. Tek başına dağıtım yasak. ML amaçlı veri kazıma yasak |
| **Mixkit** (Envato) | Müzik, efekt | "Stock Music Free License" ve "Sound Effects Free License" | Efekt: evet. Müzik: TV ve radyo yayını, oyun, CD/DVD hariç | Gerekmez | Yok | Müzikte remiks ve hak yönetimine kayıt yasak. Toplu indirme botu yasak |
| **YouTube Audio Library** | Müzik, efekt (Studio içinde) | YouTube standart lisansı ya da CC BY | YouTube'da evet | Standartta yok; CC'de açıklamaya yazılır | Yok | Content ID talebi gelmez. YouTube dışı kullanım belirsiz |
| **Musopen** | Kamu malı klasik müzik kayıtları | Kayıt başına PD ya da CC; NC ve ND de olabilir (doğrulanamadı) | Kayda göre | Kayda göre | Yok | Site bota kapalı. Ücretsiz hesapta günde yaklaşık 5 indirme (doğrulanamadı) |
| **Internet Archive** | Netlabel müziği, 78'lik plaklar | Öğe başına (`licenseurl`). Çoğu 78'likte lisans alanı yok | Yalnız gerçekten PD ya da ticari CC olanlar | Lisansa göre | **Var:** advancedsearch ve metadata, anahtarsız | Netlabel'ların yaklaşık %63'ü NC. Great 78 davası 2025'te uzlaşmayla bitti. Remasterlar Content ID'ye takılabilir |
| **OpenGameArt** | Oyun efekti, müzik | CC0, CC BY 3.0/4.0, BY-SA, OGA-BY, GPL | Evet | Şablonu var | Resmî API yok | BY-SA ve GPL copyleft. DRM'li platformlarda yalnız CC0 ya da OGA-BY kullanın |
| **Kenney** | 10 ses paketi (UI, RPG, sci-fi, darbe...) | CC0 | Evet | Gerekmez | Yok | Yok |
| **Sonniss #GameAudioGDC** | Profesyonel efekt; 2026 paketi 7,47 GB, 347'den fazla WAV | Sonniss GDC Bundle License v2.0 (27.08.2026) | Evet (medya prodüksiyonu) | Gerekmez | Yok (zip ya da torrent, girişsiz) | Efekt olarak yeniden dağıtım ve **AI/ML eğitimi yasak** |
| **BBC Sound Effects** | Yaklaşık 33.000 arşiv efekti | RemArc: kişisel, eğitim ve araştırma kullanımı | **Hayır**; monetize YouTube da yasak | "© copyright BBC" (doğrulanamadı) | Yok | Ticari lisans Pro Sound Effects üzerinden |
| **Zapsplat** | Efekt, müzik | Zapsplat Standard License; bazı sesler CC0 | Evet | Ücretsiz üyelikte zorunlu: "Sound from Zapsplat.com" | Yok | Giriş gerekli, saatlik indirme limiti var |
| **Uppbeat** | Müzik, efekt | Uppbeat lisansı | Ücretsiz plan: yalnız kendi kanalın | Her video için ayrı kredi kodu | Yok | Giriş gerekli, aylık kota var |
| **Chosic** | Müzik (dış sanatçılar) | Parça başına CC BY, BY-SA ya da PD | Çoğu evet | CC BY'de | Yok | Parça sayfasına tek tek bakın. Content ID riski var |
| **Bensound** | Müzik | Free License with Attribution | Monetize YouTube evet. Reklam ve podcast ücretli | Her video için indirme penceresindeki metin | Yok | Content ID beyaz listesi ücretli |
| **SoundBible** | Efekt | PD, CC BY 3.0, Sampling Plus, "Personal use" | Yalnız PD ve BY | BY'de | Yok | Aralık 2026'da erişilemedi (DNS) |
| **Free To Use** | Müzik | Free To Use License | Kişisel içerikte evet; marka işi ücretli | Zorunlu şablon | Yok | AI eğitimi yasak. Content ID talepleri "Younited Media" adıyla gelir |
| **Jamendo** | Müzik | CC, BY her zaman var, çoğu NC; ticari kullanım ücretli Jamendo Licensing ile | NC'de hayır | Var | API v3 (`client_id`). API yalnız ticari olmayan kullanım için | CC0 yok |
| **Europeana / Gallica** | Tarihî 78'likler (Türk taksimleri dahil) | PDM 1.0 | BnF ticari kullanım için ücret ve lisans istiyor | "Source: BnF" | Europeana API (`wskey`) | Monetize YouTube ticari sayılır |

---

## 2. Hangi durumda hangisi?

### Film müziği (fon)

1. **Atıfsız ve rahat:**
   - Pixabay Music: kalkan simgesi **olmayan** parçaları seçin.
   - Mixkit müzikleri: YouTube ve sosyal medya için uygun; TV yayını ve oyun için değil.
   - Yalnız YouTube'a çıkacaksa YouTube Audio Library.
2. **Atıfla, geniş arşiv:**
   - Kevin MacLeod (CC BY 4.0). Content ID ön-kaydı nedeniyle açıklamaya atfı mutlaka yazın.
   - ccMixter (CC BY): `sounds.py search "..." --type music --source ccmixter`.
   - Openverse müzik kategorisi (Jamendo'nun BY ve BY-SA parçaları): `--type music --license by`.
3. **Uzak durun:** FMA ve Jamendo'daki NC parçalar, BY-SA müzik (film de SA olur), BBC.

### Ortam sesi (yağmur, rüzgâr, pazar, orman, kalabalık)

- Ana kaynak Freesound. Openverse üzerinden anahtarsız da aranabilir:
  `sounds.py search "rain on roof" --type sfx --min-dur 20`.
- Loop gerekiyorsa başlıkta "loop" geçenleri seçin ve `film.py`'de `"loop": true` kullanın.
- Alternatifler: Pixabay ve Sonniss GDC (uzun, kaliteli ambiyanslar).

### Efekt (kılıç, kapı, ayak sesi, whoosh, UI)

- Kenney (CC0 paketler), Sonniss GDC, Freesound (CC0 ya da BY), Pixabay, Mixkit SFX.
- Hızlı arama: `sounds.py search "sword clash" --type sfx --max-dur 3 --license cc0`.

### Tarihî / Osmanlı müziği (mehter, ney, kudüm, saz, taksim)

Ayrıntılar [Bölüm 5](#5-türk--osmanlı--orta-doğu-geleneksel-müziği)'te.

- **Kamu malı tarihî kayıtlar:**
  - Commons'taki 78'likler. Canlı arama örneği: `sounds.py search "ottoman march" --source wikimedia --license cc0` şunları döndürüyor: Vatan Marşı (Mızıka-yı Hümâyûn), Hamidiye Marşı, Plevne Marşı, Sivastopol Marşı. Hepsi PD etiketli.
  - Internet Archive'daki 1926 öncesi Türk 78'likleri.
- **Enstrüman örnekleri (CC0 ve CC BY):** Freesound'da ney, bağlama ve kudüm kayıtları var. Ancak CompMusic'in makam ve kudüm usul kayıtları **NC**.
- **Telifsiz olan beste değil kayıttır:** Itrî ya da Dede Efendi bestesi kamu malıdır, ama modern bir icranın kaydı korunur.

---

## 3. Derinlemesine: Freesound

**Ne sunar:** kullanıcıların yüklediği efektler, saha kayıtları, ambiyanslar ve loop'lar. Openverse'e göre yaklaşık 590.000 ses var.

### Lisanslar (ses başına)

| Lisans | Ticari | Atıf | Not |
|---|---|---|---|
| CC0 1.0 | Evet | Hayır | En güvenlisi |
| CC BY 4.0 (eskiler 3.0) | Evet | Evet | 2023'ten beri yükleyici isterse 3.0'dan 4.0'a geçebiliyor; eski 3.0 sesler duruyor |
| CC BY-NC 4.0 (3.0) | **Hayır** | Evet | Monetize YouTube da ticari sayılır |
| Sampling+ (emekli) | Kısıtlı | Evet | Kaldırılıyor ama hâlâ var. Ticari reklamda kullanılamaz |

API'de lisans ses kaydının `license` alanında gelir. Belgelere göre değerler `"Attribution"`, `"Attribution NonCommercial"` ve `"Creative Commons 0"`. Eski yanıtlarda lisans URL'si de dönebilir, ör. `http://creativecommons.org/licenses/by/3.0/`. `sounds.py` her iki biçimi de tanır. Sürüm yalnız URL'den çıkarsa ve URL yoksa, kayda "sürümü sayfadan kontrol edin" notu düşer.

**Yeni alan, `gen_ai_preference`:** yükleyicinin üretken AI eğitimi tercihini taşır. Değerler `no-additional-preferences`, `open-source-models`, `noncommercial-open-source-models` ve `no-gen-ai`. Film kullanımını etkilemez; `sounds.py` yine de nota yazar.

### APIv2

- **Anahtar:** https://freesound.org/apiv2/apply adresinden alınır, ortam değişkenine konur:
  `[Environment]::SetEnvironmentVariable("FREESOUND_API_KEY","<anahtar>","User")`
- **Kimlik doğrulama:** başlık `Authorization: Token <anahtar>` ya da `?token=` parametresi.
- **Arama:** `GET https://freesound.org/apiv2/search/`. Eski `/apiv2/search/text/` hâlâ yanıt veriyor ama belgelerde artık yok; `sounds.py` 404 alırsa ona düşer.
  - `query`: arama metni.
  - `filter`: Solr sözdizimi, ör. `license:"Creative Commons 0" duration:[0 TO 5]`. `TO` büyük harfle yazılır, `*` açık uç demektir, VEYA için `license:("Creative Commons 0" OR "Attribution")`.
  - `fields`: ör. `id,name,username,license,duration,previews,url`.
  - `sort`: `score`, `duration_asc`, `downloads_desc`, `rating_desc`...
  - `page_size`: en çok 150.
- **Önizlemeler** (`previews` alanı): `preview-hq-mp3` (~128 kbps), `preview-hq-ogg` (~192 kbps), `preview-lq-mp3`, `preview-lq-ogg`. **Yalnız API anahtarıyla indirilebilir.**
- **Orijinal dosya** (`/apiv2/sounds/<id>/download/`) **OAuth2 ister:** kullanıcı onayı ve 24 saatlik Bearer token. `sounds.py` bunu yapmaz, HQ önizlemeyi indirir ve kayda not düşer. Film miksajı için 128 kbps mp3 çoğu zaman yeterli. Stüdyo kalitesi gerekiyorsa orijinali siteden giriş yaparak kendiniz indirin ve `add-local` ile kaydedin.
- **Hız limiti:** standart 60 istek/dk ve 2000/gün. Orijinal indirme 30/dk ve 500/gün. Aşınca HTTP 429 döner.
- **API kullanım koşulları:** ticari API kullanımı UPF ile ayrıca görüşülür. Veritabanının tam kopyası ve kazıma yasak. Sesler yalnız kendi uygulamanız içinde sunulabilir.

### Atıf biçimi (Freesound SSS)

Her sesin adı, yazarı, bağlantısı ve lisansı yazılır:

```
"Rain, Moderate, C.wav" by InspectorJ — https://freesound.org/people/InspectorJ/sounds/401275/ — CC BY 4.0
```

Uzun listeler için ayrı bir "credits" sayfası yeterli. `sounds.py` bu satırı otomatik üretir.

### Tuzaklar

- NC sesler normal aramada çıkar. `sounds.py` varsayılan olarak `license:("Creative Commons 0" OR "Attribution")` filtresi gönderir.
- İşlenmemiş ham bir sesi şarkıda kullanmak Content ID'ye takılabilir. SSS'nin önerisi: ses sayfasının bağlantısını ve sesin daha önce yüklendiğini göstererek itiraz edin.
- Sitede indirmek için giriş gerekir; API önizlemeleri için yalnız anahtar yeterli.

---

## 4. Derinlemesine: Pixabay (Sound Effects ve Music)

**Ne sunar:** https://pixabay.com/sound-effects/ sayfası "Over 130,000+ free sound effects" diyor. Kategoriler arasında Film & Special Effects, Horror ve Musical var; whoosh, riser, rain, click gibi etiketler, Editor's Choice ve çalma listeleri bulunuyor. Müzik bölümü ayrı (https://pixabay.com/music/).

### Lisans: Pixabay Content License

Kullanım koşulları son olarak 20 Ekim 2026'da güncellendi.

**İzinler:**
- Ücretsiz; ticari ve ticari olmayan kullanım serbest.
- İndirmek, kopyalamak, değiştirmek ve uyarlamak serbest. Lisans "irrevocable, worldwide, perpetual, non-exclusive, royalty-free".
- **Atıf gerekmez.** SSS'nin önerdiği biçim: `by [Contributor] via Pixabay` (Pixabay bağlantılı).

**Yasaklar (lisans özeti ve koşullar):**
1. **Tek başına (Standalone) satış ya da dağıtım:** "üzerine yaratıcı emek katılmamış, sitedekiyle büyük ölçüde aynı biçimde kalan" içerik. Stok sitelerine yüklemek, NFT ve ses paketi buna girer. Film içinde kullanmak sorun değildir.
2. Tanınabilir marka, logo ya da ticari markayla birlikte mal veya hizmet için ticari kullanım.
3. Ahlaka aykırı, yasa dışı, yanıltıcı ya da aldatıcı kullanım.
4. İçeriği ticari marka, firma adı ya da hizmet markası olarak kullanmak.
5. **Veri kazıma ve AI:** koşullar "data mining, extraction, scraping… for machine learning purposes" ifadesiyle otomatik toplamayı yasaklıyor. Pixabay'ın kendisi yüklenen içerikle AI eğitebiliyor (katkıcı kapatabilir). SSS'ye göre müziğe AI ile vokal eklemek, sonuç yeni bir eser olduğu ve müzik tek başına dağıtılmadığı sürece serbest.

**Content ID:**
- Bazı katkıcılar parçalarını YouTube Content ID'ye kaydediyor. Lisans geçerli olsa bile **hak talebi gelebilir.**
- Parça sayfasında **kalkan simgesi** varsa parça Content ID'ye kayıtlıdır. "Download certificate" ile lisans sertifikasını alın ve itirazda kullanın.
- Sertifika yalnız kayıtlı parçalarda var. Diğerleri için sayfa bağlantısını, dosya adını ve lisans özetini saklayın.
- Hak talebi bir telif ihtarı (strike) değildir, ama monetizasyonu etkileyebilir.
- **Öneri:** film müziğinde kalkan simgesiz parçaları tercih edin.

### API durumu (Aralık 2026)

**Resmî Pixabay API'sinde ses, müzik ya da efekt uç noktası YOK.** https://pixabay.com/api/docs/ yalnız iki uç nokta belgeliyor:

- `https://pixabay.com/api/`: görseller.
- `https://pixabay.com/api/videos/`: videolar.

Diğer API kuralları: anahtar (`key`) girişle alınır; 60 saniyede 100 istek; 24 saat önbellek zorunlu; toplu indirme yasak. Bu yüzden `sounds.py`'de `pixabay` arama kaynağı **yoktur**. Site de kazınmaz, bunu Pixabay koşulları zaten yasaklıyor.

### Elle iş akışı

1. Kullanıcı https://pixabay.com/sound-effects/ ya da `/music/` sayfasında arar.
2. Kalkan simgesine bakar; varsa sertifikayı da indirir.
3. "Free Download" ile dosyayı indirir ve projenin `ses/` klasörüne koyar.
4. Atıf kaydını yazdırır:

```powershell
python scripts/sounds.py add-local ses/whoosh.mp3 --source pixabay `
  --url "https://pixabay.com/sound-effects/<parça-sayfası>/" --title "Whoosh" --creator "<katkıcı>"
# İsteğe bağlı: --out ses/whoosh.wav (ffmpeg ile dönüştürür), --mod "kırpıldı"
```

Lisans otomatik olarak `pixabay` (Pixabay Content License) atanır. CREDITS'e `"Whoosh" by <katkıcı> via Pixabay (<url>)` satırı ve Content ID notu yazılır.

---

## 5. Türk / Osmanlı / Orta Doğu geleneksel müziği

### Temel kural: beste ≠ kayıt

- **Beste:** Türkiye'de eser sahibinin ölümünden sonra 70 yıl korunur. Itrî (ö. 1712) ve Dede Efendi (ö. 1846) besteleri her yerde kamu malıdır. Sadettin Kaynak (ö. 1961) gibi 20. yüzyıl bestecileri hâlâ korunuyor.
- **Kayıt:**
  - ABD'de 1926 öncesi yayımlanan kayıtlar 2026 itibarıyla kamu malı (Music Modernization Act). 1926 kayıtları 1 Ocak 2027'de serbest kalır.
  - AB'de 1963 öncesi yayımlanmış fonogramlar genelde serbest; sonrası 70 yıl korunur.
  - Türkiye'de fonogram koruması da yayından itibaren 70 yıl olarak aktarılıyor (doğrulanamadı; FSEK md. 82'ye bakın).
- **Sonuç:**
  - Modern bir Itrî icrası (Kalan, Folkways CD'leri) **korunur.**
  - 1930'ların bir 78'liği ABD'de henüz serbest değil, ve bestesi Türkiye'de hâlâ korunuyor olabilir.
- **ABD federal eserleri:** ABD askerî bandolarının kayıtları (ör. US Navy Band, İstiklal Marşı enstrümantal) ABD'de kamu malıdır. Besteci hakları ayrıca kontrol edilmeli.

### Somut kaynaklar

| Kaynak | Ne var | Lisans durumu |
|---|---|---|
| Commons, [Category:Songs of the Ottoman Empire](https://commons.wikimedia.org/wiki/Category:Songs_of_the_Ottoman_Empire) | Plevne Marşı (Gaisberg kaydı), Sivastopol Marşı, Hamidiye Marşı, Vatan Marşı, Mehmed Zâti'nin "Marche des Députés" | PD etiketli. Vatan Marşı YouTube kaynaklı, provenansı zayıf |
| Commons, [Category:Ottoman music](https://commons.wikimedia.org/wiki/Category:Ottoman_music) | "Husseyni Saz Semayissi" (Hafız Kemal Bey kemençe, Hayriye Hanım ud; Gallica, 1939 öncesi) | PD |
| Commons, "Ceddin Deden.ogg" | Kullanıcının kendi icrası | **CC BY-SA 4.0**: film de SA olur. Provenansı zayıf |
| Commons, "Istiklâl Marsi instrumetal.ogg" | US Navy Band | ABD federal eseri, PD |
| Internet Archive, `collection:78rpm` + Turkish | Yaklaşık 226 kayıt: Kemany Minas (1916, PDM), Columbia E serisi, Udi Hrant (1937), Marko Melkon, İzmirli Recep (1935)... | Çoğunda lisans alanı yok, "araştırma/öğretim" beyanı var. **1926 öncesi = ABD'de PD.** 1930'lar korunuyor |
| Europeana / Gallica (BnF) | 143 Türk kaydı: "Taksim Nahwand", "Taksim Bayat", "Hedjaz Saz Semayissi", "Nev Eser Peşrevi", Hubert Pernot'nun 1930 Anadolu saha kayıtları | PDM 1.0. **Ancak BnF ticari yeniden kullanım için ücret ve lisans istiyor**; monetize YouTube ticari sayılır |
| Freesound: [aliaref, Ankara ney](https://freesound.org/people/aliaref/sounds/580759/) | Ney | CC0 |
| Freesound: [fcerim, Baglama Notes](https://freesound.org/people/fcerim/packs/40093/) | Bağlama tek notalar | CC0 |
| Freesound: [xserra, turkish music](https://freesound.org/people/xserra/packs/7862/) | Beyoğlu müzik dükkânı saha kayıtları (bağlama vb.) | CC BY 4.0 |
| Freesound: [gopalkoduri, Makam music of Turkey](https://freesound.org/people/gopalkoduri/packs/12385/) | Kemençe, ney, tar, bağlama (CompMusic) | **CC BY-NC 3.0, ticari değil** |
| Freesound: [barisbozkurt kudüm usulleri](https://freesound.org/people/barisbozkurt/sounds/140571/) | Aksak, semai, sofyan, düyek... | **CC BY-NC 4.0, ticari değil** |
| Freesound: [_bliind, Ney Flute Samples](https://freesound.org/people/_bliind/packs/27726/) | Ney | **CC BY-NC 4.0, ticari değil** |

Diğer gözlemler:
- Musopen'da Osmanlı ya da Türk repertuvarı bulunamadı.
- TRT ve Kültür ve Turizm Bakanlığı arşivlerinde açık lisanslı ses bulunamadı. Bakanlığın Türk müziği dijital arşivi 2027'de planlanıyor, lisansı bilinmiyor.
- UCSB, Harvard ve British Library EAP koleksiyonları yalnız erişim sunuyor, açık lisans vermiyor.

**Pratik öneri:**
- Mehter ya da marş havası için Commons'taki PD 78'likleri kullanın: `sounds.py search "march" --source wikimedia --license cc0`. Hışırtılı, dönemin sesi olduğu için tarihî filme de yakışır.
- Ney ya da kudüm dokusu için Freesound'daki CC0 ve BY kayıtları.
- Temiz ve modern bir mehter gerekiyorsa ElevenLabs müzik üretimi (`voice.py music "mehter marşı, kös, zurna, nakkare"`).

---

## 6. Lisans kopya kâğıdı

| Lisans | Ticari | Değiştirme / filmle senkron | Atıf | Film için |
|---|---|---|---|---|
| **CC0 / PDM / PD** | Evet | Evet | Gerekmez (nezaketen yazın) | En iyisi |
| **CC BY** | Evet | Evet | **Zorunlu** | İyi, atfı yazın |
| **CC BY-SA** | Evet | Evet, ama **uyarlama da BY-SA olmalı** | Zorunlu | Müzikte film SA olur; dikkat |
| **CC BY-NC (-SA)** | **Hayır** | Evet | Zorunlu | Monetize, sponsorlu ya da reklamlı kanalda kullanılamaz |
| **CC BY-ND / BY-NC-ND** | ND: evet | **Hayır**; senkron = uyarlama | Zorunlu | Kullanılamaz |
| **Sampling+ / NC-Sampling+** | Kısıtlı / hayır | Örnekleme serbest | Zorunlu | Kaçının |
| **Pixabay / Mixkit / Sonniss** (özel) | Evet (koşullu) | Evet | Gerekmez | Tek başına dağıtım yasak |
| **"Personal use only"**, RemArc | **Hayır** | Duruma göre | Duruma göre | Kullanılamaz |

**Neden ND ve SA müzikte önemli?** CC 4.0 lisansları açıkça şunu söyler: müzik eseri, icra ya da ses kaydı hareketli görüntüyle zamanlı senkronlanırsa her zaman "Adapted Material" (uyarlama) oluşur. Yani:
- ND parçayı filme koyamazsınız.
- BY-SA parçayı koyarsanız film de BY-SA'ya uyumlu olmalı.

### Atıf nasıl yazılır? (TASL)

**T**itle (başlık), **A**uthor (yaratıcı), **S**ource (sayfa bağlantısı), **L**icence (lisans ve bağlantısı). Değişiklik yaptıysanız belirtin.

```
"Rain, Moderate, C.wav" by InspectorJ (https://freesound.org/people/InspectorJ) — https://freesound.org/people/InspectorJ/sounds/401275 — CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/) — Changes: trimmed, converted to mp3
```

Platforma özel şablonlar:

- **Kevin MacLeod:**
  `"Parça Adı" Kevin MacLeod (incompetech.com) / Licensed under Creative Commons: By Attribution 4.0 / https://creativecommons.org/licenses/by/4.0/`
- **ccMixter:**
  `Music "Başlık" by sanatçı / Available at ccMixter.org <url> / Under CC BY license <lisans-url>`
- **Pixabay** (isteğe bağlı): `"Başlık" by Katkıcı via Pixabay (<url>)`
- **Zapsplat** (ücretsiz üye): `Sound from Zapsplat.com`
- **Free To Use:** `Music from Free To Use / Source: https://freetouse.com/music / Parça by Sanatçı`
- **Bensound ve Uppbeat:** indirme penceresindeki metni ya da kodu **aynen** yapıştırın. Her video için ayrıdır. `sounds.py add-local ... --code "<metin>"`.
- **Wikimedia Commons:** yazar, lisans, bağlantı ve "via Wikimedia Commons". Yazarın istediği özel bir biçim varsa ona uyun.

**Nereye yazılır?**
- YouTube: video açıklamasına. Uzunsa açıklamaya kısa satırlar, ayrıntı için bağlantı.
- Filmde: son jeneriğe (`film.py` `titles` ile).
- `sounds.py` her `ses/` klasöründe hazır bir **CREDITS.md** üretir; "YouTube açıklaması için" bloğunu kopyalayın.

---

## 7. `scripts/sounds.py` başvurusu

Yalnız Python 3.10+ standart kütüphanesi ve ffmpeg (dönüştürme için) gerekir.

### Desteklenen kaynaklar

| Kaynak | Anahtar | Arama | İndirme |
|---|---|---|---|
| `openverse` | Gerekmez (isteğe bağlı `OPENVERSE_TOKEN` Bearer) | Evet. `--type sfx`: Freesound ve Commons; `--type music`: müzik kategorisi | `url` alanı. Freesound kayıtlarında HQ önizleme |
| `wikimedia` | Gerekmez. `SOUNDS_CONTACT` (e-posta ya da URL) User-Agent'a eklenir | Evet (`filetype:audio`) | Orijinal dosya, gerekirse ffmpeg ile mp3/wav |
| `freesound` | **`FREESOUND_API_KEY`** | Evet; sunucu tarafında lisans ve süre filtresi | `preview-hq-mp3` (orijinal OAuth2 ister, yapılmaz) |
| `ccmixter` | Gerekmez | Evet (`--type music` olunca varsayılana eklenir) | mp3 |
| Pixabay, Mixkit, Kenney, Sonniss, Incompetech, YouTube AL, Zapsplat, Bensound, Uppbeat, Free To Use, Internet Archive... | API yok ya da uygun değil | Yok, siteden elle | **`add-local`** ile atıf kaydı |

### Komutlar

```powershell
# Arama: varsayılan kaynaklar openverse + wikimedia (+ anahtar varsa freesound, müzikte ccmixter)
python scripts/sounds.py search "rain on roof" --type sfx --min-dur 10 --max-dur 60 --limit 10
python scripts/sounds.py search "sword clash" --type sfx --license cc0 --max-dur 3
python scripts/sounds.py search "march" --source wikimedia --license cc0
python scripts/sounds.py search "cinematic piano" --type music --license by
python scripts/sounds.py search "door creak" --source freesound --dry-run   # istek URL'si, ağa çıkmaz
python scripts/sounds.py search "wind" --json > sonuc.json

# İndirme + dönüştürme + atıf
python scripts/sounds.py get openverse:994d22d3-7dfc-4479-ab60-60acc8ef64aa --out ses/yagmur.mp3 --dry-run
python scripts/sounds.py get wikimedia:20886409 --out ses/plevne.mp3 --mod "ilk 20 sn kullanıldı"
python scripts/sounds.py get freesound:580759 --out ses/ney.wav
python scripts/sounds.py get ccmixter:25389 --out ses/fon.mp3

# Elle indirilen dosya için atıf
python scripts/sounds.py add-local ses/whoosh.mp3 --source pixabay --url <sayfa> --title "Whoosh" --creator "Ad"
python scripts/sounds.py add-local ses/tema.mp3 --source incompetech --url <sayfa> --title "Parça Adı"
python scripts/sounds.py add-local ses/x.wav --source sonniss --url https://gdc.sonniss.com/ --title "Wood Door Slam" --creator "<vendor>"
python scripts/sounds.py add-local ses/y.mp3 --source archive --license pdm --url <ia-sayfası> --title "..." --creator "..."

python scripts/sounds.py credits ses/        # atıf satırlarını yazdır (YouTube açıklaması)
python scripts/sounds.py licenses            # bilinen lisans kodları ve notları
```

### `--license` filtresi (search)

| Değer | Neyi geçirir |
|---|---|
| `commercial` (varsayılan) | Ticari kullanıma ve değiştirmeye izin verenler: CC0, PDM/PD, BY, BY-SA, GFDL, FAL. **NC, ND, Sampling+ ve bilinmeyenler elenir** |
| `by` | CC0, PD, BY. **SA da elenir**; film müziği için önerilir |
| `cc0` | Yalnız CC0, PDM ve PD |
| `all` | Hepsi (NC ve ND dahil, tabloda işaretli). Yalnız ticari olmayan iş için |

Diğer seçenekler:
- `--min-dur` / `--max-dur`: saniye. Openverse'te sunucu tarafında uzunluk kovaları (`length=shortest,short…`), Freesound'da `duration:[a TO b]` kullanılır; kesin süzme istemcide yapılır.
- `--limit`: **kaynak başına** en çok sonuç. Openverse anonim sayfası en çok 20; araç gerekirse 3 sayfaya kadar çeker.

### Çıktı

Tabloda şu sütunlar var: kaynak:id, başlık, yaratıcı, süre, lisans, ticari (evet / HAYIR / sınırlı), atıf (evet/hayır). Her satırın altında sayfa ve önizleme URL'si yer alır. `SA!` ShareAlike, `NC!` ticari değil demektir.

### `get` ne yapar?

1. Meta veriyi kaynağın API'sinden yeniden çeker; lisans arama sonucundan değil kaynağın kendisinden okunur.
2. **Lisans denetimi:**
   - Tanınmayan lisans → **her zaman reddedilir.** Sayfayı elle kontrol edip `add-local --license <kod>` kullanın.
   - NC, ND, Sampling+ → reddedilir. Ticari olmayan bir iş için `--allow-nc` ile uyarıyla geçilir.
   - BY-SA ve özel lisanslar → uyarı verir.
3. Dosyayı indirir. Uzantı `--out` ile farklıysa ffmpeg ile dönüştürür: mp3 (`libmp3lame -q:a 2`), wav (`pcm_s16le`), ogg, m4a ya da flac.
4. Çıktının klasöründeki **`credits.json`**'a kayıt ekler (aynı dosya adı varsa günceller) ve **`CREDITS.md`**'yi yeniden üretir. Kayıtta şunlar var:
   - başlık, yaratıcı, sayfa URL'si, indirme URL'si
   - lisans adı, lisans URL'si ve bayraklar
   - değişiklikler (`--mod` ve otomatik "converted wav to mp3")
   - notlar (önizleme kullanıldı, Content ID, SA...)
   - tarih ve hazır atıf metni
5. `film.py` için yapıştırmaya hazır `audio` / `music` satırlarını basar.

`--dry-run`: meta veriyi alır ve indirme isteğini, ffmpeg komutunu ve credits kaydını ekrana basar; **hiçbir dosya yazmaz ve indirmez.**

### Ortam değişkenleri

| Değişken | Ne için |
|---|---|
| `FREESOUND_API_KEY` | Freesound arama ve önizleme (https://freesound.org/apiv2/apply) |
| `OPENVERSE_TOKEN` | İsteğe bağlı; Openverse kayıtlı istemci limiti |
| `SOUNDS_CONTACT` | Wikimedia User-Agent politikası için e-posta ya da proje URL'si. Yoksa istekler "tanımsız" sayılır ve dakikada yaklaşık 10 istekle sınırlanabilir |

> **Kural (Claude için):** `search` serbesttir. `get` ise dosya indirir: önce kullanıcıya başlığı, yaratıcıyı, lisansı ve kaynağı gösterin, onay alın, gerekirse `--dry-run` ile kaydı gösterin. NC, ND ya da bilinmeyen lisansı kullanıcı açıkça "ticari olmayan iş" demeden `--allow-nc` ile geçmeyin. Pixabay ve diğer API'siz siteleri programla kazımayın; kullanıcı indirir, Claude `add-local` ile kaydeder.

---

## 8. `film.py` spec'ine bağlama

`film.py` ses girdilerini spec dosyasının klasörüne göre çözer:
- `audio: [{file, t, volume, fadeIn, fadeOut, loop, from, duration}]`
- `music: {file, volume, fadeIn, fadeOut, loop}`

Sahne içindeki `audio` girdilerinde `t` sahne başlangıcına göredir. Müzik varsayılan olarak döngüye girer, `volume` 0.35 ve `fadeOut` 1.5 sn'dir.

```powershell
cd examples/benim-filmim
python ../../scripts/sounds.py search "ottoman march" --source wikimedia --license cc0
python ../../scripts/sounds.py get wikimedia:20886409 --out ses/plevne.mp3
python ../../scripts/sounds.py search "rain light loop" --type sfx --license by --min-dur 10
python ../../scripts/sounds.py get openverse:994d22d3-7dfc-4479-ab60-60acc8ef64aa --out ses/yagmur.mp3
python ../../scripts/sounds.py search "sword clash" --type sfx --license cc0 --max-dur 3
python ../../scripts/sounds.py get <kaynak:id> --out ses/kilic.mp3
```

```json
{
  "music": {"file": "ses/plevne.mp3", "volume": 0.25, "fadeIn": 2.0, "fadeOut": 3.0, "loop": true},
  "audio": [
    {"file": "ses/yagmur.mp3", "t": 0.0, "volume": 0.5, "loop": true, "duration": 12.0, "fadeIn": 1.0},
    {"file": "ses/kilic.mp3", "t": 6.4, "volume": 0.9},
    {"file": "ses/l01.mp3", "t": 1.0}
  ],
  "titles": [
    {"t0": 11.0, "t1": 15.0, "text": "Müzik: Plevne Marşı (F. Gaisberg kaydı, kamu malı) — Yağmur: Arctura, CC BY 3.0 — ses/CREDITS.md"}
  ]
}
```

İpuçları:
- **Ortam sesi döngüsü:** `loop: true` ve `duration` ile ortam sesini sahne boyunca uzatın. Dikiş yeri duyuluyorsa başlığında "loop" geçen sesleri seçin.
- **Seslendirmenin altında müzik:** `volume` 0.2–0.3 yeterli. Yayın için `film.py`'nin `loudness` seçeneğiyle (ör. -14 LUFS) normalize edin.
- **Uzun parçadan kesit:** `from` ile parçanın ortasından başlatın, ör. `"from": 42.0`. Bunu `--mod "42. saniyeden itibaren kesit"` olarak atfa yazmak iyi olur.
- **Yayından önce:** `ses/CREDITS.md`'deki "YouTube açıklaması için" bloğunu açıklamaya yapıştırın. Content ID hak talebi gelirse sayfa bağlantısıyla, Pixabay'de ise sertifikayla itiraz edin.

---

## Kaynaklar

**Freesound**
- https://freesound.org/docs/api/resources_apiv2.html
- https://freesound.org/docs/api/overview.html
- https://freesound.org/docs/api/authentication.html
- https://freesound.org/help/faq/
- https://freesound.org/help/tos_api/
- https://freesound.org/apiv2/apply

**Pixabay**
- https://pixabay.com/sound-effects/
- https://pixabay.com/service/license-summary/
- https://pixabay.com/service/terms/
- https://pixabay.com/service/faq/
- https://pixabay.com/api/docs/

**Openverse**
- https://api.openverse.org/v1/schema/
- https://api.openverse.org/v1/audio/stats/
- https://docs.openverse.org/terms_of_service.html

**Wikimedia Commons**
- https://commons.wikimedia.org/wiki/Commons:Licensing
- https://commons.wikimedia.org/wiki/Commons:Reusing_content_outside_Wikimedia
- https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy
- https://www.mediawiki.org/wiki/Wikimedia_APIs/Rate_limits

**Diğer müzik ve efekt kaynakları**
- Free Music Archive: https://freemusicarchive.org/faq, https://freemusicarchive.org/License_Guide
- ccMixter: https://ccmixter.org/query-api, https://ccmixter.org/how-to-attribute-ccmixter-tracks, https://dig.ccmixter.org/licenses
- Incompetech:
  - https://incompetech.com/music/royalty-free/licenses/
  - https://incompetech.com/music/royalty-free/faq.html
  - https://incompetech.com/music/royalty-free/youtube-contentid.html
- Mixkit: https://mixkit.co/license/, https://mixkit.co/terms/
- YouTube Audio Library: https://support.google.com/youtube/answer/3376882
- Musopen (bota kapalı, doğrulanamadı): https://musopen.org/faq/
- Internet Archive:
  - https://archive.org/developers/md-read.html
  - https://archive.org/advancedsearch.php
  - https://archive.org/details/georgeblood
  - https://archive.org/details/netlabels
  - https://blog.archive.org/2025/09/15/an-update-on-the-great-78s-lawsuit/
- OpenGameArt: https://opengameart.org/content/faq, https://opengameart.org/content/oga-by-30-faq
- Kenney: https://kenney.nl/assets/category:Audio, https://kenney.nl/support
- Sonniss: https://sonniss.com/gameaudiogdc, https://sonniss.com/gdc-bundle-license
- BBC Sound Effects: https://sound-effects.bbcrewind.co.uk/licensing
- Zapsplat: https://www.zapsplat.com/license-type/standard-license/, https://www.zapsplat.com/youtube-safe-content-faq
- Uppbeat:
  - https://uppbeat.io/user-agreement
  - https://uppbeat.io/blog/royalty-free-and-copyright-free-music/uppbeats-music-licenses
  - https://uppbeat.io/help-center/channel-safelisting
- Chosic: https://www.chosic.com/free-music-policy/
- Bensound: https://www.bensound.com/faq
- Free To Use: https://freetouse.com/license, https://freetouse.com/faq
- Jamendo:
  - https://developer.jamendo.com/v3.0
  - https://devportal.jamendo.com/api_terms_of_use
  - https://support-artist.jamendo.com/creative-commons-explained

**Tarihî ve Osmanlı kayıtları**
- https://commons.wikimedia.org/wiki/Category:Songs_of_the_Ottoman_Empire
- https://commons.wikimedia.org/wiki/Category:Ottoman_music
- https://commons.wikimedia.org/wiki/Category:Mehter
- https://www.europeana.eu
- https://www.bnf.fr/fr/faire-une-utilisation-commerciale-dune-reproduction

**Lisanslar**
- https://creativecommons.org/licenses/by/4.0/legalcode (senkron = uyarlama, Bölüm 1(a))
- https://wiki.creativecommons.org/wiki/Recommended_practices_for_attribution
