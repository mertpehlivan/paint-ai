---
name: paint-ai
description: Kod ile (SVG) resim/illüstrasyon çizer, PNG'ye render eder, kendi gözüyle eleştirip düzeltir; çizimi katmanlarından canlandırıp istenen sürede film (MP4) yapar; süreyi kullanıcı belirler, sınır yoktur. Kullanıcı "çiz", "resim yap", "illüstrasyon", "sahne çiz", "minyatür", "karakter çiz", "poster", "animasyon", "film yap", "canlandır", "draw", "illustrate", "animate", "make a film" dediğinde veya görsel bir sahne/figür/video istediğinde kullan. 30+ üslup (Osmanlı minyatürü, ukiyo-e, sumi-e, suluboya, pop art, manga, pixel art, isometric, gravür, vitray...) destekler.
---

# paint-ai — çiz, bak, düzelt, canlandır

Ressam gibi çalış: araştır → kompozisyon → katman katman boya → render et → kendi gözünle eleştir → düzelt → (istenirse) canlandır. Tek seferde "bitti" deme.

Bu klasördeki dosyalar (`SKILL_DIR` = bu SKILL.md'nin klasörü):
- `scripts/render.py` — SVG → PNG (headless Chrome/Edge, ek paket yok)
- `scripts/film.py` — SVG + zaman çizelgesi (JSON) → MP4 (Playwright + ffmpeg)
- `scripts/voice.py` — ElevenLabs: diyalog/anlatım (kelime zamanlarıyla), efekt, müzik, kota
- `scripts/meshy.py` — Meshy: 3D karakter, rig, animasyon kütüphanesi (kredi kapılı)
- `scripts/film3d.py` — GLB (animasyonlu) + spec3d.json → MP4 (three.js, deterministik)
- `docs/cizim-turleri.md` — temel ilkeler + 32 üslup kartı + SVG zanaatı. **Üslup seçince ilgili bölümü oku** (Grep ile `## B` başlıklarında ara, tamamını okuma).
- `docs/film-yapimi.md` — animasyon ilkeleri, spec formatının tamamı, kamera tarifleri
- `docs/elevenlabs.md` — ses kurulumu, modeller, `dialog.json`, dudak senkronu
- `docs/meshy-3d.md` — Meshy ile 3D karakter/rig/animasyon ve 3D film hattı
- `docs/lemo-opuscar-notlari.md` — film/hikâye iş akışı için alınan dersler
- `examples/devsirme/` — uçtan uca örnek: `devsirme.py` (SVG üretici) + `dialog.json` + `build.py` (tek komutla film)
- `examples/film-demo/` — film.py özelliklerinin küçük demosu

## 0. Araçlar
- Basit sahne: `.svg` dosyasını elle yaz.
- Karmaşık sahne: **Python üretici** yaz (`sahne.py` → `sahne.svg`). Figürleri fonksiyon yap (`boy(id, x, y, scale)`), prosedürel öğeleri (kaya, yaprak, çiçek, yıldız) sabit `random.seed` ile üret. Örnek: `examples/devsirme/devsirme.py`.
- Render: `python SKILL_DIR/scripts/render.py sahne.svg sahne.png [--scale 2]`
- Render'ı **Read ile aç ve bak**. Görmeden düzeltme yapma.

## 1. Brief + referans araştırması
- Netleştir: kim, ne yapıyor, nerede, ne zaman, hangi duygu, hangi üslup, hangi format (dikey poster / yatay 16:9 film karesi / kare).
- Tarihî/kültürel konu ise web'de ara: kıyafet, silah, mimari, renk, dönemin sanat üslubu. 3–6 somut görsel detay not et (ör. "yeniçeri: beyaz keçe börk, arkaya sarkan yatırma, alnında altın kaşıklık; lacivert dolama, kuşak, sarı çizme").
- Hassas tarihî konular (zorla toplama, savaş): belgesel ve ölçülü anlat; yüceltme ya da karikatürleştirme yok, tüm tarafların insanlığını göster (ör. ağlayan anne).

## 2. Kompozisyon
- Tek odak. 1/3 kuralı, diyagonal ya da merkez simetri (minyatürde sık).
- Okuma yolu: odak → ikincil figürler → arka plan. Bakışlar ve jestler odağa yönelsin.
- Üç düzlem: ön (en yüksek kontrast), orta (anlatı), arka (en düşük kontrast).
- Oranlar: yetişkin ~7–7.5 baş, kahraman 8, çocuk 5–6. Önce hareket çizgisi + iskelet, sonra hacim.
- Siluet testi: figür düz siyah olsa da eylem okunmalı.
- Örtüşme kontrolü: el/silah başka figürün yüzüne değmesin (teğet çizgi = kötü).

## 3. Değer ve renk planı
- 2–3 değerli plan: açık / orta / koyu nerede? Odak en yüksek kontrastta.
- Palet: 5–8 ana renk, üretici dosyanın başında sabit olarak tanımla.
- Işık yönünü seç, tüm gölgeler uysun. Sıcak ışık → soğuk gölge.

## 4. Katman sırası (SVG'de sonra yazılan üstte)
1. Gök / zemin rengi → 2. uzak arka plan → 3. orta plan → 4. arka figürler → ön figürler
5. Figür içinde: arka kol/bacak → gövde/kıyafet → baş → ön kol → eşyalar
6. Gölge/ışık (clip'li) → 7. desen, kontur, yazı → 8. doku (grain) → 9. çerçeve

**Her katmanı ve hareket edecek her parçayı `<g id="...">` ile adlandır.** Kol, baş, göz gibi parçaları pivotu (omuz, boyun) grubun `(0,0)` noktasına gelecek şekilde `translate(...)` içinde çiz → sonra `rotate()` ile oynatmak kolay olur (`yeniceri-kol` örneğine bak).

## 5. Hacim ve gölgelendirme teknikleri
- **Düz taban + clip'li gölge**: şekli düz çiz, gölge şeklini `clip-path` ile tabana kırp.
- **Konturlu uzuv hilesi**: aynı path'i önce koyu ve kalın (`w+4`), sonra renkli ve ince (`w`) stroke et, `stroke-linecap="round"` → konturlu kol/bacak tek satırda.
- **Gradyan**: `linearGradient` kumaş ve gök; `radialGradient` yuvarlak hacim. Hepsi `<defs>` içinde.
- **Yarı saydam gölge**: `fill="#000" opacity=".15–.3"` veya `mix-blend-mode:multiply`.
- **Kenar ışığı**: ışık tarafına ince açık şerit.
- **Doku**: `feTurbulence` + `feColorMatrix` ile kâğıt/grain, düşük opaklıkta multiply.
- **Desen**: `<pattern>` ile kumaş, halı, kuşak, tarama (hatching).
- **Eğri**: `Q`/`C` bezier; kumaş kıvrımı için uzun S-eğrileri.
- **Hacim için iç içe küçültme**: aynı kayalık/bulut şeklini %78 ve %50 ölçekte açık tonla üst üste koy (minyatür "sünger kaya").

Malzeme taklidi (boyalı üsluplar için):
- **Fırça darbesi**: çizgi değil, kalınlığı değişen dolu şerit (iki kenarı ayrı bezier). Kuru fırça için üstüne kesik çizgili (`stroke-dasharray`) ince "kıl" path'leri.
- **Suluboya yıkama**: aynı lekeyi hafif kaydırılmış/titretilmiş 3 geçişte, her biri ~⅓ opaklık, `multiply`; kenarda `feDisplacementMap` ile tırtıl. Beyaz = boyanmamış kâğıt; tek vurgu rengi tek anlam taşısın.
- **Mürekkep (sumi-e)**: 5 ton opaklık ≈ .96 / .82 / .60 / .34 / .16; boşluk resmin parçası.
- **Kalem + yıkama**: renk yıkamasını mürekkep çizgisinden 1–3 px kaydır (el işi hissi).
- **Tek çizgi çizim**: önce bitmiş resmi tasarla, sonra tek path'e böl; filmde `pathLength="1"` + `stroke-dashoffset` ile kendini çizdir.
- **Çöp adam / basit rig**: her uzuv tek bezier, eklem = kontrol noktası.
- **Doku kamerayla gelsin**: kâğıt dokusu sahneyle birlikte hareket etmeli, ekrana yapışık kalmamalı.

## 6. Üslup seçimi
Üslubu seç ve `docs/cizim-turleri.md` içindeki bölümünü oku (palet, kontur, gölge, kompozisyon, SVG tarifi). Hızlı özet:
- **Osmanlı minyatürü**: düz perspektif (uzak = sayfada yukarı), gölge yok, saf renkler (al, lacivert, yeşil, altın), altın gök, sünger kayalar, selvi, desenli kumaş, ince siyah kontur, cetvel + altın çerçeve, kartuş.
- **Düz vektör**: sınırlı palet, geometrik şekil, 1–2 gölge tonu, kontur yok.
- **Sinematik**: gradyan, atmosferik perspektif (uzak = soluk/mavi), rim light, 16:9.
- Diğerleri (ukiyo-e, sumi-e, suluboya, pop art, manga, pixel, isometric, gravür, vitray, Karagöz...) → docs.

## 7. Render → eleştir → düzelt döngüsü
Her render sonrası şu listeyle eleştir, sorunları maddele, düzelt, tekrar render et (en az 2, en fazla ~4 tur):
- Anatomi: oran, eklem, el, yüz yerleşimi; kopuk kol, yanlış yöne bakan göz?
- Okunabilirlik: anlatı ilk bakışta anlaşılıyor mu?
- Katman: yanlış önde/arkada parça, taşan gölge, teğet çizgiler?
- Değer: odak yeterince kontrast mı?
- Üslup tutarlılığı.
- Boşluk: ölü ya da aşırı kalabalık bölge?
Detay için `--scale 2` ile render edip yakına bak.

## 8. Film (istenirse) — yönetmen gibi çalış
`docs/film-yapimi.md` (teknik) ve `docs/elevenlabs.md` (ses) oku. Akış:

1. **Tek tur soru.** Bir mesajda, yalnız senin karar veremeyeceğin şeyleri sor: süre (kullanıcı söylemediyse mutlaka sor; skill süreye üst sınır koymaz — 10 sn de olur 20 dk da), dil, anlatıcı/diyalog var mı, şart olan gerçekler/isimler, kullanıcının kendi malzemesi (ses, logo, foto). Cevaptan sonra bir daha sorma; boşlukları makul varsayılanlarla doldur ve varsayımlarını tretmanda yaz.
2. **`TREATMENT.md` yaz (çizmeden önce):**
   - tek cümlelik logline; 3 aday yapı (ör. kronolojik / tersten / tek mekânda gerçek zaman) → birini seç, nedenini yaz;
   - 1–2 referans eser: "ondan ne öğreniyoruz / neyi almıyoruz";
   - çekim listesi: her çekim için çerçeve (geniş/orta/yakın), kamera hareketi, süre, ses, **neden** var olduğu.
3. **Hikâye kuralları:** ilk 3 sn'de kanca; final açılışı yankılasın; duygusal zirvede bu üsluba özgü bir "yerli hamle" (minyatürde sayfanın açılması, mürekkepte lekenin yayılması, gravürde çizginin kendini çizmesi); en az 4 farklı kamera hareketi + 1 imza çekimi; geçişleri üslubun kendi malzemesinden yap (sayfa çevirme, mürekkep yayılması), her yerde düz fade kullanma.
4. **Ses:** `voice.py tts` ile diyalog/anlatım (önce `--dry-run`, sonra gerçek), `sfx` ile efekt, `music` ile altta müzik. Zamanlamayı `manifest.json`'dan al; görüntüyü sese göre kur, tersine değil.
5. **Sahneyi animasyona hazırla:** oynayacak parçalar ayrı `<g id>`, pivot `(0,0)`'da; konuşan karakterde `X-agiz` (açık, opacity 0) + `X-agiz-kapali` katmanları; 16:9 (1280×720) ya da kamera `viewBox` ile kadrajla.
6. **Spec yaz** (`spec.json`): kamera keyframe'leri, parça izleri (translate/rotate/scale/opacity + easing), göz kırpma döngüleri, `voice.py`'nin verdiği `audio`/`lipsync`/`subtitles` blokları, müzik.
7. **Kontrol:** `film.py --preview` ile kontakt sayfası (1–2 sn'de bir kare) ve kritik hareket için 0.2 sn'lik şerit al, Read ile bak. 480 px küçük boyda da okunuyor mu? Okuma süresi: altyazı ≥ max(1.8 sn, konuşma + 0.6 sn), başlık kartı ≥ 4 sn.
8. **Tek düzeltme turu**, sonra tam render. Sonsuz cilalama yok.
9. **Animasyon ilkeleri:** hazırlık (anticipation), yumuşak giriş-çıkış (ease), aşma-geri dönme (overshoot), ikincil hareket (yatırma, kumaş gecikmeli sallanır), tutma (hold). Her şey aynı anda hareket etmesin; göz kırpma 3–5 sn'de bir, düzensiz.
10. **Teslim paketi:** `film.mp4`, poster PNG, `.srt`, `TREATMENT.md`, `CREDITS.md` (kullanılan her harici varlık + lisansı; ElevenLabs sesleri dahil), gerçeklere dayalı filmde `FACTS.md` (iddia → kaynak), tek komutla yeniden üreten `build` betiği.

**Uzun film (süre sınırı yok):** süreyi kullanıcı belirler; sen kısaltma ya da uzatma. Uzun işlerde:
- Filmi sahnelere/bölümlere böl (`scenes`), her bölümü ayrı spec + `--preview` ile kontrol et; gerekirse bölümleri ayrı MP4 render edip ffmpeg `concat` ile birleştir.
- `film.py --workers N` ile paralel render; uzun render'ları arka planda çalıştır.
- Anlatımı satırlara böl (ElevenLabs istek başı karakter sınırı modele göre 5k–100k); `voice.py` satır satır üretir.
- Müzik: `voice.py music --length` her uzunluğu kabul eder; 600 sn'yi aşınca otomatik parçalar halinde üretip çapraz geçişle birleştirir. Alternatif: kısa parça + `music.loop`.
- Krediyle çalışan adımlarda (ElevenLabs, Meshy) uzun filmin toplam maliyetini önceden hesapla, kullanıcıya söyle, onay al.

## 8b. 3D film (Meshy + three.js)
3D karakter, dans, dövüş, yürüyüş gibi bedensel hareket veya kamera etrafında dönen sahne istenirse. `docs/meshy-3d.md` oku.

**Kredi kuralı (değişmez):** Meshy her adımda kredi harcar. `meshy.py` kredi harcayan her komutta önce `MALİYET: ... → N kredi` yazar ve durur (çıkış kodu 3). Maliyeti kullanıcıya söyle, **açık onay** al, sonra aynı komutu `--yes` ile çalıştır. Yetersiz kredi/plan (402) → dur, bildir; satın alma ya da plan yükseltme önerme. Ücretsiz: `balance`, `library`, `task`.

Akış:
1. `python SKILL_DIR/scripts/meshy.py balance` (ücretsiz; Pro plan + `MESHY_API_KEY` gerekir).
2. Animasyonları **adla ara, ID tahmin etme**: `meshy.py library --search "hip hop"`. Kullanıcıya bulunan adları göster.
3. Karakter: `meshy.py character "<tarif>" --out meshy-models/<ad>` → maliyet (dokulu 30 kredi) → onay → `--yes`. Script prompt'a otomatik A-pose ifadesi ekler (kollar gövdeden ayrık, kaide yok, önden). Üsluba uygun doku için `--texture-prompt` (ör. "flat cel-shaded colors, Ottoman miniature palette").
4. `rigcheck` (1) → `rig --height 1.8` (5, Walking/Running bedava) → `animate --names "Hip Hop Dance" "Boom Dance"` (3/klip, en fazla 10 klip tek GLB+FBX'te). Hepsi tek seferde: `make ... --names ...` (toplam maliyeti tek onayla).
   Sıra şart: doku → rig → animasyon (retexture/remesh rig'i siler). Rig dosyaları 3 gün geçerli; animasyonu 3 gün içinde üret.
5. Film: `python SKILL_DIR/scripts/film3d.py --list-clips model.glb` ile klip adlarını gör; `spec3d.json` yaz (model, klipler + geçişler, kamera keyframe/orbit, ışık, toon/outline, altyazı, ses); `film3d.py spec3d.json out.mp4 --preview` → bak → tam render.
6. 2D ile karıştırma: paint-ai SVG sahnesini `backgroundSvg`/`overlaySvg` olarak ver; toon shading + outline ile 3D karakteri 2D üsluba yaklaştır.
**Meshy yoksa / anahtar yoksa / kredi harcamadan deneme:** ücretsiz, rig'li ve animasyonlu CC0 modellerle aynı hattı çalıştır: three.js örnekleri (`https://threejs.org/examples/models/gltf/RobotExpressive/RobotExpressive.glb`: Dance, Wave, Jump, Punch, Yes, No, ThumbsUp, Walking...), Quaternius ve Kenney CC0 karakter paketleri. `--list-clips` ile klip + materyal adlarını gör, `models[].materials` ile renkleri değiştir (ör. kırmızı-mavi zırh). Tek dans klibi varsa diğer rutinleri mevcut kliplerin hızlı kombinasyonlarıyla kur. Örnek: `examples/hero-dance/spec3d.json`. Lisansı ve modelin kaynağını CREDITS'e yaz; model yerine Meshy çıktısı gelince yalnız `file` ve klip adları değişir.
7. Meshy rig'lerinde yüz/ağız kemiği yok → dudak senkronu yerine geniş/orta plan, jest klipleri, anlatıcı sesi kullan.

## 9. Teslim
- PNG (ve varsa MP4) dosyasını kullanıcıya göster; SVG + üretici dosyayı yanında bırak.
- Kısa not: üslup, kullanılan teknikler, kalan zayıf noktalar, sonraki iyileştirme önerisi.
