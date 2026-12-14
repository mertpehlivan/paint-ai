# 3D ve ses hattı — motor seçimi, model hazırlığı, kamera, ışık, dudak senkronu, miksaj

Bu belge paint-ai'nin 3D film (`scripts/film3d.py`) ve ses (`scripts/voice.py`, `scripts/sounds.py`) hattını uçtan uca bağlar. Plan ölçeklerinin anlamı, açıların psikolojisi, ışık ruh hâli ve ses tasarımının dramaturjisi [yonetmenlik.md](yonetmenlik.md) içinde; Meshy API'si [meshy-3d.md](meshy-3d.md) içinde; ElevenLabs komutları [elevenlabs.md](elevenlabs.md) içinde. Burada onları tekrar etmiyoruz, yalnız sayıya ve koda çeviriyoruz.

---

<!-- toc -->
## İçindekiler

- [1. 3D motor karar matrisi](#1-3d-motor-karar-matrisi)
- [2. Meshy GLB normalizasyonu](#2-meshy-glb-normalizasyonu)
- [3. Rigging ve canlandırma](#3-rigging-ve-canlandırma)
- [4. Fiziksel kamera ve otomatik kadraj](#4-fiziksel-kamera-ve-otomatik-kadraj)
- [5. PBR, ışık ve post zinciri](#5-pbr-ışık-ve-post-zinciri)
- [6. Hibrit: 3D model, 2D sahne](#6-hibrit-3d-model-2d-sahne)
- [7. Önce ses (audio-first)](#7-önce-ses-audio-first)
- [8. Viseme dudak senkronu](#8-viseme-dudak-senkronu)
- [9. ElevenLabs ses yönetimi](#9-elevenlabs-ses-yönetimi)
- [10. Miksaj: seviyeler, ducking, loudness](#10-miksaj-seviyeler-ducking-loudness)
- [11. Master timeline ve render](#11-master-timeline-ve-render)
- [12. Kaynaklar](#12-kaynaklar)
<!-- /toc -->

---

## 1. 3D motor karar matrisi

Üç yol var. paint-ai'nin kendi aracı `film3d.py`'dir; diğer ikisi ancak gerekçesi olduğunda devreye girer.

| Ölçüt | **film3d** (three.js r170, headless Chromium) | **Blender bpy** (`blender -b -P`) | **React Three Fiber + Remotion** |
|---|---|---|---|
| Görüntü kalitesi | Rasterizasyon. Tek yönlü ışıktan PCF-soft gölge, `RoomEnvironment` IBL, toon + inverted-hull kontur, ACES/AgX/Neutral tone mapping, palet pası. **Yok:** AO, ekran-uzayı yansıma, DoF, hareket bulanıklığı, hacimsel ışık. (v4) ile `bloom` ve `vignette` gelir. | Eevee: AO, yumuşak gölgeler, hacimsel sis, DoF, motion blur, bloom (4.2+'da compositor Glare düğümü). Cycles: path tracing, gerçek GI ve kostik. En yüksek tavan. | three.js ile aynı tavan; postprocessing kütüphaneleriyle (SSAO, DoF, bloom) zenginleşir. |
| Hız (720p, tek karakter) | GPU ile kare başına onlarca ms; SwiftShader'da saniyeye çıkabilir. `--workers N` ile paralel. | Eevee GPU'da kare başına ~0,1–1 sn; Cycles kare başına saniyeler–dakikalar (örnekleme + denoise). Her çağrıda Blender açılış maliyeti. | Chromium başına three.js ile benzer; Remotion paralel render ve bulut (Lambda) sunar. |
| Otomasyon | Tek JSON spec → MP4. `applyFrame(t)` saf fonksiyon; `--still`, `--strip`, `--preview` ile tek kare denetimi. Ses, altyazı, SVG katmanları aynı hatta. | Python betiği yazmak gerekir. API sürümden sürüme kırılır: Eevee motor adı 4.2–4.5'te `BLENDER_EEVEE_NEXT`, 5.0'dan itibaren yeniden `BLENDER_EEVEE`. Ses ve altyazı ayrıca ffmpeg'de birleştirilir. | React projesi, npm bağımlılıkları, TSX bileşenleri. Kare, `useCurrentFrame()` ile sürülür. three.js için Chromium GL ayarı `angle` olmalı. |
| Hata toleransı | Bilinmeyen alan uyarı verir, eksik klip/kemik adı listeyle birlikte hata verir; klip boşluğu (T-pose) uyarılır; siyah video kontrolü var. | Hata çoğu zaman sessizdir (yanlış bağlam, yanlış seçim, operatör hiçbir şey yapmaz). Betiğin kendi doğrulaması gerekir. | Tip denetimi iyi; 3D hataları tarayıcı konsolunda kalır. |
| Lisans / bağımlılık | three.js MIT, Playwright Apache-2.0, ffmpeg (libx264 GPL). Ek kurulum yok; three.js CDN'den gelir (`--three` ile yerel). | GPL-3, ücretsiz; ~400 MB kurulum, Eevee için GPU/OpenGL bağlamı. | Remotion: bireyler ve en fazla 3 kişilik şirketler ücretsiz; daha büyük şirketler lisans öder (Creators koltuk başı aylık ücret, Automators render başı ücret). Node.js gerekir. |

**Seçim kuralı.**

1. **Varsayılan film3d.** Stilize karakter, toon/ligne claire, SVG arka plan üstünde 3D figür, dans/klip, belgesel ara planı: hepsi film3d ile biter. Ses, altyazı ve 2D katmanlar zaten bu hatta.
2. **Blender'a ancak şu durumlarda geç:** (a) fotogerçekçi ışık şart (gerçek AO, GI, hacimsel ışık huzmesi, kostik); (b) gerçek optik DoF ve rack focus planın anlatım aracı; (c) 3D yüzde dudak senkronunun ötesinde shape key animasyonu gerekiyor (kaş, göz, ifade; film3d morph ağırlığını yalnız model `lipsync` ile sürer, genel morph track'i yok, bkz. [§8](#8-viseme-dudak-senkronu)); (d) rig onarımı, ağırlık boyama ya da BVH/Mixamo retargeting (çıktıyı GLB olarak alıp yine film3d'de oynatabilirsin); (e) sahne WebGL'in kaldıramayacağı kadar ağır (milyonlarca üçgen, yüzlerce ışık). Blender'ı tüm filmi değil, yalnız o planı render etmek için kullan; MP4'ü `film.py`'de `audio`/`titles` ile birleştir ya da ffmpeg'de kes-ekle.
3. **R3F/Remotion'ı ancak** proje zaten React/Remotion kod tabanıysa ya da 3D, veri sürümlü bir motion-graphics şablonunun küçük bir parçasıysa seç. paint-ai içinde ek bir değer katmaz.

Blender iskeleti (yalnız 2. maddede):

```bash
blender -b -P render_plan.py -- hero.glb out/plan03_#### 24 120
# render_plan.py: sys.argv[sys.argv.index("--")+1:] ile argümanları al
#   bpy.ops.import_scene.gltf(filepath=glb)
#   sc = bpy.context.scene; sc.render.engine = "BLENDER_EEVEE"   # 4.2-4.5: "BLENDER_EEVEE_NEXT"; foto için "CYCLES"
#   sc.render.fps = 24; sc.frame_start, sc.frame_end = 1, 120
#   cam.data.lens = 50; cam.data.dof.use_dof = True; cam.data.dof.aperture_fstop = 2.8
#   sc.render.filepath = out; bpy.ops.render.render(animation=True)
```

## 2. Meshy GLB normalizasyonu

### 2.1 Neden her model farklı boyda ve yerde gelir

- **Ölçek keyfidir.** Metinden/görselden 3D üreten modeller (Meshy dahil) nesnenin gerçek boyunu bilmez. Çıktı çoğu zaman bir birim küpe ya da üreticinin kendi ölçeğine sığdırılmıştır. Kedi de 1,8 birim, tank da 1,8 birim gelebilir.
- **Pivot ortadadır.** Orijin çoğu zaman sınır kutusunun merkezidir, ayak tabanı değil. `position: [0,0,0]` verdiğinde karakter yarı beline kadar zemine gömülür.
- **Eksen karışıklığı.** glTF sağ elli koordinat kullanır: **+Y yukarı, +Z modelin önü, birim metre.** Z-up bir araçtan (bazı FBX/OBJ dönüştürmeleri) yanlış ayarla gelen model sırtüstü yatar; FBX'in santimetre birimi atlanırsa model 100 kat büyük gelir.
- **Rig görevi boyu düzeltebilir.** Meshy Rigging'de `height_meters` parametresi modeli o boya ölçekler (bkz. [meshy-3d.md §3.7](meshy-3d.md#37-rigging)). Rig'lenmemiş prop'lar ve dışarıdan gelen CC0 modeller ise elle düzeltilir.

### 2.2 Gerçek dünya referans boyları

| Nesne | Boy (m) | Nesne | Boy (m) |
|---|---|---|---|
| Yetişkin erkek | 1,75–1,80 | Binek otomobil (tavan) | 1,45–1,50 |
| Yetişkin kadın | 1,62–1,68 | SUV | 1,65–1,80 |
| 6 yaş çocuk | 1,15 | Kapı | 2,0–2,1 |
| Kedi (omuz) | 0,23–0,25 | Masa üstü | 0,75 |
| Orta boy köpek (omuz) | 0,50–0,60 | Sandalye oturağı | 0,45 |
| At (omuz/cidago) | 1,50–1,65 | Bir kat | 3,0 |

Değerler yaklaşık ortalamalardır; stilize karakterde (büyük kafa, chibi) "göz hizası" oranı değişir, bkz. [§4.3](#43-otomatik-kadraj-shot).

### 2.3 Formül

Sınır kutusu `min`, `max` (model döndürüldükten **sonra** ölçülmüş), hedef boy `H_t`:

```
s        = H_t / (max.y − min.y)                 # tekdüze ölçek
pos.y    = ground.y − min.y · s                  # ayak tabanı zemine
pos.x    = x_hedef − (min.x + max.x)/2 · s       # x merkezini hedefe
pos.z    = z_hedef − (min.z + max.z)/2 · s       # z merkezini hedefe
```

Örnek: `--still` logu `size [0.62, 1.94, 0.41]`, ayaklar y = −0,97'de. Hedef 1,75 m → `s = 1.75/1.94 = 0.902`; `pos.y = 0 − (−0.97)·0.902 = 0.875`. Spec: `"scale": 0.902, "position": [0, 0.875, 0]`.

**`fit`** bu hesabı kendisi yapar:

```json
{"id": "kedi", "file": "kedi.glb", "fit": 0.25}
{"id": "asker", "file": "asker.glb", "fit": {"height": 1.78, "ground": true, "center": true}}
```

Sayı = hedef boy (metre); `ground` ve `center` bu durumda da açıktır. Nesne biçiminde `height` boy, `ground` (varsayılan `true`) en alt noktayı modelin yerel sıfırına (yani `position.y`'ye) oturtur, `center` (varsayılan `true`) x/z merkezini `position`'a taşır. `height` verilmezse ölçek değişmez, yalnız oturtma/merkezleme yapılır.

Kodda ne olduğu: model, `holder` ile kök arasına bir ara gruba konur. Sınır kutusu bu grupta, **klipler uygulanmadan önce, yüklenen bind pozda** ölçülür ve ölçek, ara grubun ölçeği olarak verilir. Bu yüzden modelin kendi `scale` ve `position` değerleri `fit`'in **üstüne** uygulanır: `fit: 1.75` ile `scale: 2` verirsen karakter 3,5 m olur. Normalde ikisini birlikte kullanma. Render logu her model için `fit <id>: WxHxD -> xK` satırını yazar.

### 2.4 Kontrol

- `python scripts/film3d.py --list-clips model.glb` klipleri, süreleri, kemik adlarını (three.js'in temizlediği hâliyle), materyal adlarını ve morph target olup olmadığını yazar. **Mevcut kodda boyut yazmaz**, çünkü yalnız GLB'nin JSON bölümünü okur.
- Boyut ve sınır kutusu `--still` (ya da `--preview`) çalışırken loglanır: `model 'x': size [w, h, d] | N bones | clips: …`. Bu ölçüm **t = 0 anındaki pozla** yapılır (o andaki klip uygulanmış olarak). Otomatik kamera ve `shot` kadrajı da bu ölçülen boyu kullanır. Zıplayan ya da çömelen bir klip t = 0'daysa boy yanlış çıkar; filme ayakta duran bir klip ya da `idle` ile başla.
- T-pose'lu bir modelde `fit` (bind poz) ile `size` (t = 0 klip pozu) farklı genişlik gösterir; boy aynı kalmalıdır. Boy da farklıysa klip modeli ölçekliyor ya da kök kemiği kaydırıyordur.
- `size` y değeri küçük, z değeri büyükse (ör. `[0.5, 0.3, 1.7]`) model yatıyor: `rotation: [-90, 0, 0]`. Karakter kameraya sırtını dönüyorsa: `rotation: [0, 180, 0]`.

### 2.5 T-pose ve A-pose

- Meshy rig'i ikisini de kabul eder; kollar gövdeden ayrık olmalı.
- **A-pose** (kollar ~45° aşağıda) omuz deformasyonunda daha temiz sonuç verir; **T-pose** otomatik rig için kolları daha kolay ayırır.
- T-pose'da kol açıklığı boy kadardır. Bind pozda ölçülen genişlik kadrajı şişirir; kadrajı her zaman klip uygulanmış pozla ölç.
- film3d, bir modelin hiçbir klibin kapsamadığı zaman aralığında bind/T-pose'a düştüğünü uyarır (`no clip covers a → b s`). Bu uyarıyı asla geçiştirme.

## 3. Rigging ve canlandırma

### 3.1 Animasyon kaynakları

| Kaynak | Ne verir | Otomasyon | Not |
|---|---|---|---|
| **Meshy auto-rig + kütüphane** | Biped/quadruped iskelet; `skeleton_template` varsayılan `mixamo`. Kütüphaneden `action_ids` ile 10'a kadar klip tek GLB'de. Text to Motion (`swift` BVH, `prime` FBX). | API (kredi). Bkz. [meshy-3d.md §3.7–3.8](meshy-3d.md#38-animasyon-kütüphanesi-ve-animation) | Rig dosyaları 3 gün sonra silinir; animasyonları bu sürede üret. |
| **Mixamo** | Ücretsiz insansı auto-rig + büyük klip kütüphanesi, "In Place" seçeneği. | Resmî API yok; tarayıcıdan elle indirilir (FBX). | FBX → GLB dönüşümü gerekir (Blender ya da FBX2glTF). Kemik adları `mixamorig:Hips` → three.js'te `mixamorigHips`. |
| **BVH (mocap, Meshy swift)** | Yalnız iskelet hareketi. | Dönüştürme betiği gerekir. | film3d BVH okumaz; önce modele retarget edilip GLB'ye gömülmeli. |

film3d yalnız **modelin kendi GLB'sindeki** klipleri oynatır. Başka bir iskeletten klip aktarma (retargeting) film3d'nin işi değildir; çevrimdışı yapılır:

- **three.js:** `SkeletonUtils.retargetClip(target, source, clip, { names, hip, fps, preserveBonePositions, useFirstFramePosition })`. `names` haritası **hedef kemik adı → kaynak kemik adı** yönündedir; `hip` kaynaktaki kalça kemiğinin adıdır (varsayılan `'hip'`). Sonucu GLTFExporter ile yeni bir GLB'ye yaz.
- **Blender:** Blender 5 için Extensions'taki ücretsiz "Retarget" eklentisi ya da Mixamo→Rigify için küçük betikler; BVH için eski ama yaygın Diffeomorphic BVH Retargeter. Sonra `bpy.ops.export_scene.gltf`.

**Kemik adı tuzakları.**

| Kalıp | Kök/kalça | Omurga | Baş |
|---|---|---|---|
| Mixamo | `mixamorig:Hips` | `mixamorig:Spine`, `Spine1`, `Spine2` | `mixamorig:Head` |
| UE5 Mannequin | `pelvis` | `spine_01…spine_05` | `head` |
| Unity Humanoid / genel | `Hips` | `Spine`, `Chest`, `UpperChest` | `Head` |

- GLTFLoader adlardaki boşluğu `_` yapar, `[ ] . : /` karakterlerini siler. Spec'te ve `names` haritasında hep three.js adını kullan (`--list-clips` bunları zaten temizlenmiş yazar).
- Kaynak T-pose, hedef A-pose ise kollar 30–45° kayar. Retarget öncesi iki rest pozu eşitle ya da `localOffsets` ile omuzlara ofset ver.
- Boy farkı kalçanın yüksekliğini bozar: kalça pozisyonunu boy oranıyla ölçekle (`scale` seçeneği) ya da yalnız rotasyonları aktar (`hipInfluence: (1,0,1)` ile dikey sıçramayı sustur).

### 3.2 Crossfade: film3d'de gerçekte ne oluyor

Her klip girdisi bir `AnimationAction`'dır. Ağırlığı `weight × fadeEase(fadeIn oranı) × fadeEase(fadeOut oranı)` olarak her karede hesaplanır, sonra `mixer.update(0)` çağrılır. three.js mikseri, toplam ağırlık 1'in altına düşerse kalan payı **bind pozla** doldurur. Bundan üç kural çıkar:

1. **Örtüşme penceresi tam olsun.** A'dan B'ye `f` saniyelik geçiş: `B.t0 = A.t1 − f`, `A.fadeOut = f`, `B.fadeIn = f`. Pencereler kaymışsa ağırlık toplamı düşer ve karakter bir an T-pose'a doğru "söner".
2. **Eğri simetrik olsun.** A'nın ağırlığı `e(1−u)`, B'ninki `e(u)` olur. Toplam yalnız `linear`, `easeInOutSine`, `easeInOutQuad`, `easeInOutCubic` gibi nokta-simetrik eğrilerde 1 kalır. `easeIn`/`easeOut` crossfade'de kullanma.
3. **İlk klipte `fadeIn` verme.** Öncesinde başka klip yoksa `fadeIn` bind pozdan açılır.

| Geçiş | `f` (sn) | Not |
|---|---|---|
| idle ↔ jest/konuşma | 0,3–0,5 | Yavaş, fark edilmesin |
| idle → yürüme, yürüme → dur | 0,25–0,4 | Ayak temas karesinde başlat |
| yürüme ↔ koşu | 0,2–0,3 | Klipleri ayak fazı aynı olacak şekilde `from` ile hizala |
| dans → dans | 0,5–1,0 | Vuruşa oturt (BPM hesabı: [yonetmenlik.md §4.6](yonetmenlik.md#46-müziğe-göre-kesme-bpm-hesabı)) |
| darbe, tepki, düşme | 0,08–0,15 | Uzun blend fiziksel teması yumuşatır, inandırıcılığı öldürür |

`loop: false` klip son pozunda donar; tek seferlik bir aksiyonun ardından gelen klibi o donmuş pozun üstüne `fadeIn` ile bindir.

### 3.3 Ayak kayması ve `inPlace`

- Root motion içeren bir yürüme klibini **ayrıca** `tracks.position` ile ilerletirsen hareket iki kez uygulanır. `inPlace: true` (ya da `"xz"`) kök kemiğin (ebeveyni kemik olmayan en üst kemik, Mixamo'da `Hips`) x/z konumunu ilk karedeki değere dondurur. `"xyz"` dikey sekmeyi de dondurur; yürümede kullanma, karakter kayar gibi görünür.
- Ardından `tracks.position` hızını adım uzunluğuna eşitle: `v = (bir döngüde alınan yol / klip süresi) × speed`. Başlangıç değeri: 1,75 m insanda yürüme 1,2–1,4 m/sn, koşu 3–4 m/sn. Farklı boyda karakterde boyla orantılı ölçekle (`v × H/1.75`).
- Doğrulama: ayaklara yakın bir kadrajla `--strip t0 t1` al; yere basan ayak kareler boyunca zemindeki aynı noktada kalmalı.

### 3.4 Prosedürel nefes, bakış ve baş çevirme: desteklenmiyor

Bunu açıkça bil: film3d'de `tracks` yalnız **modelin tamamını** taşır (`position`, `rotation`, `scale`). Tek tek kemiklere key, look-at kısıtı, kemik maskeli (yalnız üst gövde) blend ya da additive katman **yoktur**. Klip ağırlıkları tüm iskelete uygulanır. Kemik adı yalnız kamera hedefi olarak kullanılabilir (`"target": "asker:mixamorigHead"`).

Yapılabilecekler:
- **Nefes:** kütüphaneden bir `idle` klibi seç; zaten nefes içerir. Model geneline `scale` salınımı (ör. y 1,000↔1,006) yalnız çok uzak planda kabul edilir; ayaklar da oynar.
- **Baş çevirme / bakış:** "look around", "turn head" türü bir klip ara, kısa bir pencereyle (`weight` 0,6–1) idle üstüne bindir. Yön değişimi için tüm modeli `rotation` track'iyle çevir.
- **Gerçek kemik kontrolü** gerekiyorsa Blender'da klibi düzenleyip GLB'ye yeniden göm, ya da kodu genişlet (kapsam dışı).


## 4. Fiziksel kamera ve otomatik kadraj

Plan ölçeklerinin ve açıların **anlamı** [yonetmenlik.md §3.1–3.4](yonetmenlik.md#3-sinematografi) içinde. Burada yalnız sayıya çeviriyoruz.

### 4.1 Lens (mm) → dikey fov

film3d'nin `fov`'u **dikey** açıdır (three.js `PerspectiveCamera`). 36×24 mm tam kare için:

```
fov_v = 2 · atan(24 / (2·f))  =  2 · atan(12 / f)        (derece)
```

| f (mm) | 18 | 24 | 35 | 50 | 85 | 135 |
|---|---|---|---|---|---|---|
| fov_v | 67,4° | 53,1° | 37,8° | 27,0° | 16,1° | 10,2° |
| 16:9'da yatay fov | 99,7° | 83,3° | 62,7° | 46,2° | 28,2° | 18,0° |

Duygusal kullanım tablosu [yonetmenlik.md §3.4](yonetmenlik.md#34-lens--fov-psikolojisi-3d) içinde; kısaca: 18–24 mm mekân ve kaos, 35 mm anlatı, 50 mm nötr diyalog, 85 mm yüz ve duygu, 135 mm gözetleme ve yalnızlık.

**Dikkat:** 24 mm'lik **yüksekliği** esas alan bu eşleme 16:9 kadrajda yatayda gerçek bir tam kare gövdeden daha geniş görür (görüntü 42,7 mm genişliğinde bir sensör gibi davranır). Sinema kamerası gibi **yatayı** eşlemek istersen: `fov_v = 2·atan((36·H/W) / (2f))`; 16:9'da `2·atan(10.125/f)`, yani 50 mm → 22,9°.

**`lens`:** kamerada üst düzeyde ya da tek bir key'de milimetre ver; film3d bunu yukarıdaki formülle `fov`'a çevirir. Aynı yerde hem `lens` hem `fov` verme.

```json
"camera": {"lens": 35, "keys": [{"t": 0, "position": [0, 1.6, 6], "target": "asker"},
                                {"t": 5, "position": [0, 1.6, 2.2], "target": "asker:mixamorigHead", "lens": 85}]}
```

İki key arasında lens değişirse açı ara değerlenir: bu bir **zoom**dur, dolly değil. Zoom'u bilerek ve yavaş kullan; vertigo için [yonetmenlik.md §3.4](yonetmenlik.md#34-lens--fov-psikolojisi-3d)'teki dolly-zoom formülü geçerlidir.

### 4.2 Alan derinliği (DoF) ve rack focus

**film3d'de DoF yoktur**; her şey keskindir. Aşağıdaki hesap Blender planları ve "bu plan DoF ister mi?" kararı içindir. Hesabın anlamlı olması için sahne metre ölçeğinde olmalı (bkz. [§2](#2-meshy-glb-normalizasyonu)).

- **Karışıklık çemberi (CoC):** tam kare için `c ≈ 0,029–0,030 mm` (köşegen/1500).
- **Hiperfokal:** `Hf = f² / (N·c) + f`. Odak `s`'de iken netlik sınırları: `yakın = s(Hf − f)/(Hf + s − 2f)`, `uzak = s(Hf − f)/(Hf − s)` (s < Hf).
- **Kaba toplam:** `DoF ≈ 2·N·c·s² / f²` (s ≪ Hf).
  - 85 mm, f/2, s = 2 m → ≈ 6 cm: yalnız gözler net, kulaklar yumuşar.
  - 35 mm, f/5.6, s = 3 m → ≈ 2,4 m: tüm figür ve yakın çevre net.
- **Rack focus:** odak mesafesini 0,5–1,5 sn'de `easeInOutSine` ile kaydır. Motivasyondan (bakış, ses) 4–8 kare sonra başlat. Blender'da `cam.data.dof.focus_distance` key'lenir ya da `focus_object` iki boş nesne arasında değiştirilir.
- **film3d'de taklit:** arka planı `backgroundSvg` olarak ver ve SVG'nin içinde `feGaussianBlur` uygula (sabit bulanıklık). Derinliğe bağlı gerçek bulanıklık yok.

### 4.3 Otomatik kadraj: `shot`

Kamera key'i konum yerine plan ölçeği alabilir:

| Alan | Değer | Anlamı |
|---|---|---|
| `shot` | `establishing`, `wide`, `full`, `medium-full`, `medium`, `medium-close`, `close`, `extreme-close` | Kadraj yüksekliği öznenin boyuna göre |
| `subject` | model `id` | Varsayılan: ilk model |
| `angle` | `eye`, `low`, `high`, `bird`, `worm`, `overhead` ya da derece | Yükseliş açısı (+ yukarıdan bakış) |
| `azimuth` | derece | Modelin önüne (+Z) göre kameranın yönü |
| `dutch` | derece | Kadraj yatıklığı (roll) |

Özne hareket ederse kamera onu izler: boy ve genişlik t = 0'da bir kez ölçülür, merkez her karede modelin konumundan yeniden hesaplanır.

```json
"camera": {"lens": 35, "keys": [
  {"t": 0,   "shot": "establishing", "subject": "asker", "angle": "high", "azimuth": 25},
  {"t": 4,   "shot": "full",         "angle": "eye",  "azimuth": 0},
  {"t": 7.5, "shot": "medium-close", "angle": "low",  "azimuth": -20, "lens": 85},
  {"t": 11,  "shot": "close",        "angle": 8,      "azimuth": -30, "dutch": 6}
]}
```

**Kodun yaptığı hesap.** Öznenin sınır kutusu t = 0'da ölçülür (boy `h`, genişlik `w = max(x, z genişliği)`); merkezi modelle birlikte taşınır, bu yüzden kamera yürüyen öznenin peşinden gider. Her `shot` bir kadraj yüksekliği (`span`, boy katı) ve bir çapa kullanır:

| `shot` (eş adlar) | `span` | Çapa | Hedef (bakış) noktası |
|---|---|---|---|
| `establishing` (`extreme-wide`) | 6·h | merkez | kutu merkezi |
| `wide` (`long`) | 2,2·h | merkez | kutu merkezi |
| `full` | 1,25·h | merkez | kutu merkezi |
| `medium-full` (`cowboy`) | 0,85·h | üst | kadraj üstü = baş üstü + 0,08·span |
| `medium` | 0,62·h | üst | 〃 |
| `medium-close` | 0,42·h | üst | 〃 |
| `close` (`close-up`) | 0,26·h | üst | 〃 |
| `extreme-close` | 0,12·h | göz | baş üstünden 0,065·h aşağı |

```
span  = shot_katı · h
         (merkez çapalı planlarda: span = max(span, 1.25 · w · H_px / W_px))   # geniş özne / portre kadraj
ty    = merkez: kutu merkezi.y | üst: baş_üstü + 0.08·span − span/2 | göz: baş_üstü − 0.065·h
d     = (span/2) / tan(fov/2) · (H_px / H_görünür)       # H_görünür: letterbox varsa bantlar arası yükseklik
az    = model_rotation.y + azimuth ;  el = angle
kamera = (cx + d·sin(az)·cos(el),  max(zemin.y + 0.05, ty + d·sin(el)),  cz + d·cos(az)·cos(el))
hedef  = (cx, ty, cz)
```

- **Açı ön ayarları:** `eye` 0°, `low` −15°, `worm` −40°, `high` +25°, `bird` +70°, `overhead` +89°. Sayı verirsen derece olarak kullanılır (+ yukarıdan bakar). Tam 90° verme: `camera.up = (0,1,0)` iken dik aşağı bakan `lookAt` tanımsızlaşır ve kadraj döner (`overhead` bu yüzden 89°).
- Kamera zeminin 5 cm altına inemez. Alçak açı + uzak plan birleşince kamera zemine yapışır ve gerçek açı istenenden düz çıkar; `worm` istiyorsan planı daralt (`medium`, `close`).
- **Azimut:** `azimuth: 0` kamerayı modelin tam önüne koyar (glTF'de ön +Z). glTF'de −X modelin sağı olduğundan `azimuth: 90` modelin **sol** profilini, `-90` sağ profilini gösterir; `180` sırttan çeker. Modelin kendi `rotation.y`'si hesaba katılır.
- `shot` key'i kameranın tamamını tanımlar: `fov` o key için sabitlenir, `dutch` verilmezse roll 0 olur. `target`'ı ayrıca verirsen (ör. `"asker:mixamorigHead"`) yalnız bakış noktası değişir, mesafe hesabı aynı kalır.
- **Portre (9:16) ve geniş özne:** merkez çapalı planlarda (`establishing`, `wide`, `full`) genişlik koşulu devreye girer: araba ya da iki kişi kadraja yatayda sığar. Üst çapalı planlarda bu düzeltme yoktur; dikey kadrajda `medium` plan yine 0,62·h yüksekliği gösterir, yanlar dar kalır.
- **Göz hizası** katı anlamıyla kamera yüksekliğinin göz hizasında (≈ ayak + 0,93·h) olmasıdır. `eye` açısı kamerayı **hedef noktasının** hizasına koyar: `full` planda bu kalça yüksekliğidir. Gerçek göz hizası istiyorsan `angle`'a küçük bir pozitif değer ver ya da `position`'ı elle yaz.
- **Stilize oranlar:** chibi/iri kafalı karakterde gözler baş üstünden 0,065·h değil 0,15–0,25·h aşağıdadır; `extreme-close` alnı çeker. Böyle karakterde `close`/`extreme-close` key'ine `"target": "model:Head"` (kemik) ekle; sabit orandan daha güvenilirdir.
- **Kafa ve büst modelleri (`framing`):** model alanı `framing`: `auto` (varsayılan), `body`, `bust`, `head`. `auto`'da kalça/omurga/bacak kemiği olan model `body`; kemiksiz ve kutusu kabaca küp olan (en kısa kenar ≥ 0,55 × en uzun) model `head` sayılır; sonuç logda `framing <id>: head (auto)` diye yazar. Büst (göğüsten yukarı heykel, kemiksiz büst taraması) kendiliğinden algılanmaz, `"framing": "bust"` yaz. `head` tablosu (görünen yükseklik × kafa boyu): `establishing` 8, `wide` 3, `full` 1,4 (kafa ortada, payla), `medium-full` 1,25, `medium` 1,1, `medium-close` 0,85, `close` 0,62 (alın kesilir, gözden çeneye), `extreme-close` 0,34 (gözler). `bust` tablosu: `full` 1,3, `medium` 1,0, `medium-close` 0,8, `close` 0,55 (yüz), `extreme-close` 0,2 (gözler).
- **`focus`:** shot key'inde bakılacak bölge: `eyes`, `mouth` ya da `center`. Konuşan yüzde `{"shot": "close", "focus": "mouth"}` dudak senkronunu ortalar. Oranlar kutudan tahmin edilir (kafada göz %51, ağız %17 yükseklik); gerçek değer modele göre kayarsa `target: "yuz:Head"` gibi kemik ya da açık `[x,y,z]` ver.
- `dutch` 5–15° ve kısa süre; yatık kadraj kalıcı olursa etkisini kaybeder.

### 4.4 Kamera hareket hızları

| Hareket | Hız | Not |
|---|---|---|
| Duygusal push-in (MCU/CU) | 0,1–0,3 m/sn ≈ 0,05–0,15·H/sn | 4–8 sn sürsün; fark edilmeden hissedilsin |
| Yürüyüşte takip (tracking) | öznenin hızı (1,2–1,5 m/sn) | Mesafe sabit kalsın; kamera özneden önce durmasın |
| Crane/jib yükselişi (reveal) | 0,3–0,8 m/sn | 2–4 m'yi 4–6 sn'de |
| Orbit (dram) | 8–15°/sn | Teğetsel hız `v = ω·r` |
| Orbit (dans, enerji) | 20–40°/sn | Judder sınırına bak |

**Judder sınırı:** 24 fps ve 180° obtüratörde kadraj genişliğini 7 saniyeden kısa sürede geçen pan titrer (RED'in "7 saniye" kuralı). Kamera dönüş hızı için bu, `ω_max ≈ fov_h / 7` °/sn demek: 35 mm'de (16:9, fov_h 62,7°) ≈ 9°/sn. Orbitte uzak arka plan da yaklaşık ω hızıyla süpürülür. film3d'de hareket bulanıklığı olmadığından bu sınır gerçek kameradan daha katıdır. Hızlı orbit şartsa üç çare var: `fps` 30–60, arka planı sis/düz renkle sakinleştir, ya da [§11.4](#114-ffmpeg-şablonları)'teki `tmix` hareket bulanıklığını uygula.

Orbit yarıçapını plan ölçeğinden türet: `r = d` ([§4.3](#43-otomatik-kadraj-shot)). `camera.orbit` alanları `radius`, `height`, `startDeg`, `endDeg`, `t0`, `t1`, `ease` ve `center`/`target`'tır (model ya da `model:Bone` referansı alır).

## 5. PBR, ışık ve post zinciri

Işığın ruh hâli (sıcak/soğuk, yüksek/alçak anahtar) [yonetmenlik.md §7.3](yonetmenlik.md#73-3dde-ışık-ruh-hâli) içinde. Burada film3d'nin gerçekte sunduğu düğmeler var.

### 5.1 IBL ve ortam

- `environment` ön ayarı (`studio`, `sunset`, `night`, `toon`) arka planı, sisi, ışıkları ve IBL şiddetini birlikte seçer. IBL kaynağı three.js'in prosedürel `RoomEnvironment` odasıdır (PMREM). Şiddeti ön ayara bağlıdır: studio 0,5, sunset 0,35, night 0,15, toon 0.
- **HDRI dosyası yüklenemez** ve IBL şiddeti spec'ten ayarlanamaz. Gerçek bir HDRI ile yansıma ya da gökyüzü ışığı gerekiyorsa bu bir Blender planıdır ([§1](#1-3d-motor-karar-matrisi)).
- `lights` dizisi ön ayarın ışıklarına **eklenir**, onları silmez. Ön ayar ışığını kısmak için genel `style.exposure`'u düşür, kendi ışıklarınla dengeyi yeniden kur.

### 5.2 Üç nokta ışık oranları

Işık oranı `(key + fill) : fill` olarak ölçülür. Her 2× bir diyafram (stop) farktır.

| Oran | Stop | His | film3d'de (key = 2,6 iken fill) |
|---|---|---|---|
| 2:1 | 1 | high-key, komedi, reklam, çocuk masalı | ≈ 2,6 |
| 3:1 | ~1,6 | sıcak dram, röportaj | ≈ 1,3 |
| 4:1 | 2 | klasik dram | ≈ 0,9 |
| 8:1 | 3 | noir, gerilim, gece | ≈ 0,37 |

- Yerleşim: key öznenin 30–45° yanından ve 30–45° yukarıdan; fill karşı taraftan ve daha alçaktan; rim/back arkadan (120–160°) ve key'in 1–2 katı şiddetle. Siluetin arka plandan ayrılması rim'in işidir.
- Hemisfer ışığı ve IBL de fill gibi çalışır. Tablodaki oranı yalnız directional ışıklarla kurup `hemisphere`'i 0,2–0,4'e çek; yoksa oran ölçtüğünden düz çıkar.
- `dir` ile verilen yönlü ışık, sahne merkezinden `max(10, 4·yarıçap)` uzaklığa konur. Bu yüzden aynı ışık reçetesi 25 cm'lik kedide de 5 m'lik robotta da çalışır.

```json
"environment": "night",
"lights": [
  {"type": "directional", "dir": [3, 4, 3],   "intensity": 2.6, "color": "#ffe2c0", "castShadow": true},
  {"type": "directional", "dir": [-4, 2, 2],  "intensity": 0.37, "color": "#9fb4ff"},
  {"type": "directional", "dir": [-1, 3, -5], "intensity": 3.5, "color": "#c8d6ff"}
]
```

### 5.3 Gölge: acne ve peter-panning

- **Acne:** yüzeyin kendi gölgesine çarpması; çizgili, hareli gölge. **Peter-panning:** bias fazla büyük olunca gölgenin nesneden kopması; karakter havada yüzer gibi görünür.
- film3d değerleri: `castShadow: true` olan her ışık 2048² harita, PCF-soft filtre, `bias = −0.0004`, `normalBias = 0.01 × sahne yarıçapı`. Gölge kamerası ±1,4·yarıçap ya da `ground.shadowArea`. Bu değerler spec'ten değiştirilemez.
- Pratik: acne görürsen önce gölge alanını daralt (`ground.shadowArea`; gölge haritası daha küçük alana yayılır, texel küçülür), sonra sahneyi ölçekle (`fit`). Topluluk kaynaklarının olağan aralığı bias −0,0001…−0,0005, normalBias 0,02…0,05'tir; daha büyüğü peter-panning üretir.
- Yalnız **bir** ışık gölge düşürsün. İki gölgeli ışık iki kontak gölgesi demektir ve "stüdyo" görüntüsünü bozar.

### 5.4 "Plastik" Meshy görünümünü düzeltmek

AI modelleri çoğu zaman düşük pürüzlülükle (parlak) ya da gereksiz metalikle gelir. `models[].materials` ile malzeme adına göre (ya da `"*"` ile hepsine) şunlar verilir: `color`, `emissive`, `emissiveIntensity`, `metalness`, `roughness`, `opacity`, `keepMap`. Materyal adlarını `--list-clips` yazar.

| Yüzey | roughness | metalness |
|---|---|---|
| Deri (insan) | 0,5–0,65 | 0 |
| Pamuk, yün, keçe | 0,8–0,95 | 0 |
| Deri (ceket), cilalı ahşap | 0,4–0,6 | 0 |
| Seramik, emaye | 0,2–0,35 | 0 |
| Pirinç, altın, çelik | 0,25–0,5 | 1 |

```json
"materials": {"*": {"roughness": 0.75, "metalness": 0}, "Armor": {"roughness": 0.35, "metalness": 1}}
```

- three.js'te `roughness`/`metalness` değeri doku haritasıyla **çarpılır**. Haritalı bir modelde `metalness: 0` metalikliği tamamen kapatır; `roughness: 0.75` haritanın parlak bölgelerini yine biraz parlak bırakır.
- `color` verirsen doku haritası kalkar; dokuyu koruyup tonlamak için `keepMap: true`.
- Malzeme başına `envMapIntensity` **yoktur**. Çok parlak yansıma için çare pürüzlülüğü artırmaktır.

### 5.5 Tone mapping

`style.toneMapping`: `none`, `linear`, `reinhard`, `cineon`, `aces`, `agx`, `neutral`. Varsayılan: `standard` gölgelemede ön ayarın değeri (hepsinde `aces`), `toon`/`flat`/`unlit`'te `none`.

| Seçim | Ne zaman | Dikkat |
|---|---|---|
| `aces` | Sinematik kontrast, gece ve gün batımı | Doygun parlaklarda ton kayar (kırmızı turuncuya, mavi camgöbeğine) |
| `agx` | Çok parlak ışık, emissive, neon, ateş; daha doğal beyaza açılma | Daha yumuşak ve az doygun; renkli sahnede `saturation` 1,1–1,2 ile telafi et |
| `neutral` | Marka/ürün rengi, palet sadakati, SVG paletine yakın dursun istediğin PBR | Daha "düz"; kontrastı ışıkla kur |
| `none` | Toon, flat, unlit; düz SVG ile eşleşme | `exposure` burada doğrudan ışık çarpanıdır |

`style.exposure` 0,8–1,2 aralığında kalsın. Sahne karanlıksa önce ışığı artır.

### 5.6 Post: bloom, vignette ve olmayanlar

- **`style.bloom`:** sayı (güç) ya da `{"strength", "radius", "threshold"}`. Varsayılanlar 0,6 / 0,4 / 0,85. three.js `UnrealBloomPass` kullanılır. Eşik, tone mapping'den **önceki** doğrusal parlaklığa uygulanır: `emissiveIntensity` 2–4 olan yüzeyler (fener, büyü, neon) eşiği aşar, mat yüzeyler aşmaz. Öneriler: belli belirsiz parıltı 0,3–0,5 / 0,3 / 0,9; büyülü ışık 0,8–1,2 / 0,5 / 1,0. Şeffaf arka planda (SVG katmanlı sahne) alfa korunur; parıltı boş alanda yarı opak görünür.
- **`style.vignette`:** 0–1. 0,2–0,35 fark edilmeyen yönlendirme, 0,5+ belirgin "eski film".
- `bloom`/`vignette`, `style.palette` ile **birlikte kullanılamaz**; film3d hata verir.
- **Yok:** SSAO, DoF, hareket bulanıklığı, hacimsel ışık huzmesi, ekran-uzayı yansıma. Yaklaşımlar:
  - Hacim hissi: `fog` (doğrusal `near`/`far` ya da `density` ile üstel) + arka ışık.
  - Işık huzmesi: `overlaySvg` katmanında yarı saydam gradyan çokgenler, `"blend": "screen"`, `"opacity": 0.3–0.5`.
  - Hareket bulanıklığı: [§11.4](#114-ffmpeg-şablonları)'teki `tmix`.
- **Film greni:** `style.grain` (ya da üst düzey `grain`) ffmpeg `noise=alls=N:allf=t+u` uygular. 3–8 ince, 10–15 belirgin. Alfa (`.webm`/`.mov`) çıktıda uygulanmaz.

**İdeal post sırası** (her motorda): sahne (doğrusal HDR) → AO → DoF → hareket bulanıklığı → bloom → tone mapping + sRGB → renk düzeltme/LUT → vignette → gren → letterbox → altyazı.
**film3d'deki gerçek sıra:** çizim (kontur dahil) → bloom → `OutputPass` (tone mapping + sRGB) → vignette → canvas CSS filtresi (`saturation`, `contrast`, `brightness`) → SVG katmanları, başlıklar, altyazı ve letterbox ile sayfada birleşme → ffmpeg (ölçek, gren, yuv420p). `palette` pası bloom/vignette zincirinin yerine geçer.

## 6. Hibrit: 3D model, 2D sahne

### 6.1 Düz SVG'ye uyan 3D

- `style.shading: "toon"` → `MeshToonMaterial`, kademeli ışık. `toonSteps` (varsayılan 3) ya da `toonRamp` (0–255 değer dizisi; varsayılan 3 adımda yaklaşık 89/172/255). SVG'nde 2 ton (ışık/gölge) varsa `toonSteps: 2` kullan; gölge tonunu `toonRamp: [110, 255]` gibi çizimin gölge değerine eşitle.
- Kontur: three.js `OutlineEffect` (inverted hull) kullanılır. Her mesh'in arka yüzleri normal boyunca dışarı itilir, sabit renkle çizilir, ön yüzler üstüne biner. `style.outline`: `{"thickness": 0.004, "color": "#1a1410", "alpha": 1}`; toon'da varsayılan açık. Model bazında `outline` ile ezilir.
- Kalınlık kabaca ekran-sabit davranır. SVG kontur kalınlığını eşlemek için başlangıç `thickness ≈ stroke_px / (H/2)` (1080p'de 3 px çizgi → ≈ 0,0055). Sonucu `--still` ile SVG'nin yanında karşılaştır; bu bir yaklaşık değerdir.
- Kontur yalnız siluet ve kırışıklarda çıkar; iç çizgileri (cep, dikiş) çizmez. Ligne claire için dokuya çizgi bas (Meshy Retexture) ya da kabul et.
- Renkleri SVG paletine kilitlemek için `style.palette` (2–32 renk) + `paletteMix` 0,6–1. Toon ile birlikte "boyanmış hücre" görünümü verir. Bloom/vignette ile birlikte kullanılamaz.

### 6.2 3D kamerayı 2D arka plana eşlemek

Arka plan SVG'si bir perspektif çizimse ufuk çizgisi kameranın göz yüksekliğidir. Eşleme üç sayıyla yapılır:

```
f_px  = (H/2) / tan(fov_v/2)                 # piksel cinsinden odak uzaklığı
pitch = atan2(kamera.y − hedef.y, yatay mesafe)   # aşağı bakış pozitif
ufuk_y = H/2 − f_px · tan(pitch)              # ekranda ufkun y'si (üstten)
```

Örnek: 1280×720, fov 37,8° (35 mm) → `f_px = 360/0,3424 = 1051`. Kamera 1,6 m'de, hedef 1,0 m'de, 5 m uzakta: pitch = atan(0,6/5) = 6,84° → `ufuk_y = 360 − 1051·0,12 = 234 px`. SVG'de ufku y = 234'e çiz ya da tersinden git: çizimdeki ufuk `y_h` ise `pitch = atan((H/2 − y_h)/f_px)`.

- **Göz yüksekliği kuralı:** kamera 1,6 m'deyse arka plandaki 1,6 m boyundaki her figürün başı, uzaklığı ne olursa olsun ufka değer. SVG'deki insan figürlerini bu kurala göre ölçekle; 3D karakter de aynı ölçeğe oturur.
- **Kaçış noktası:** kamera hedefe düz bakıyorsa (yaw = 0) merkezi kaçış noktası ekranın x = W/2'sindedir. SVG'nin kaçış noktası başka yerdeyse kamerayı yatayda kaydır (`position.x` ve `target.x` birlikte).
- **Zemin teması:** `ground: {"type": "shadow"}` (görünmez zemin, yalnız gölge) kullan; ızgara kapalı kalsın. Ayaklar SVG'deki zemin çizgisine otursun (bkz. [meshy-3d.md §8.9](meshy-3d.md#89-backgroundsvg-ve-overlaysvg-2d-minyatür-ile-3d-karakteri-karıştırma)).
- **Hareket sınırı:** düz arka plan dönmez. Orbit 10–15°'yi geçerse illüzyon kırılır. Hibrit planda kamera sabit kalsın ya da yalnız dolly/truck yapsın.

### 6.3 Paralaks

Kamera yatayda `v` m/sn kayarken `Z` derinliğindeki bir katmanın ekran hızı `v·f_px/Z` px/sn olur: hız derinlikle **ters** orantılıdır. Özne 5 m'de, arka plan dağ 200 m'de ise dağ öznenin 1/40 hızıyla kayar.

- `backgroundSvg`/`overlaySvg` katmanlarının kendi 2D `camera`/`tracks`/`loops` alanları vardır (film.py ile aynı). 3D kamera `Δx` kaydığında katmanı ekranda `Δx·f_px/Z_katman` px kaydır. Katmanı birkaç derinlik düzlemine böl (gök ≈ ∞, dağ, ağaçlar, ön plan); her biri kendi oranıyla kaysın.
- Ön plan (`overlaySvg`) özneden **hızlı** kayar (Z küçük) ve sahneye derinlik katan asıl unsurdur.

### 6.4 Hangi katman ne zaman

| Katman | z sırası | Kullan |
|---|---|---|
| `backgroundSvg` | 3D canvas'ın altında | gök, manzara, minyatür sahnesi, iç mekân duvarı |
| 3D canvas | ortada | karakterler, prop'lar, temas gölgesi |
| `overlaySvg` | 3D'nin üstünde | ön plan çerçevesi (kemer, yaprak, pencere), ışık huzmesi (`blend: screen`), toz/kar parçacıkları, grafik |
| altyazı / başlık / letterbox | en üstte | film.py katmanları (letterbox başlıkların da üstündedir) |

Her iki SVG katman türü `blend` (CSS `mix-blend-mode`) ve `opacity` alır, filmin tamamı boyunca durur. Plan değiştikçe arka planın değişmesi gerekiyorsa her planı ayrı render edip birleştir ([§11](#11-master-timeline-ve-render)).

## 7. Önce ses (audio-first)

Animasyon stüdyolarında diyalog animasyondan önce kaydedilir; oyunculuk sesin ritmine göre çizilir. paint-ai'de de sıra budur: **ses → süre kilidi → kamera ve hareket**. Sesten önce kurulan görüntü, ses gelince baştan kaydırılır.

1. **Metni kesinleştir.** Sayıları yazıyla, kısaltmasız yaz ([elevenlabs.md](elevenlabs.md)).
2. **Taslak zamanlama:** `voice.py tts dialog.json --out ses --dry-run`. API çağrılmaz; süre ~12,5 karakter/sn ile tahmin edilir, ton/sessiz MP3 üretilir. Kurguyu ve kamerayı bununla kabaca kur.
3. **Gerçek ses:** aynı komut `--dry-run` olmadan. Her satır için `lNN.mp3` + `lNN.json`; `manifest.json` (`t`, `duration`, `total`) ve `film-audio.json` (`audio`, `lipsync`, `subtitles` blokları).
4. **Süreyi kilitle.** Bundan sonra metni değiştirmek o satırı yeniden üretir; o satırdan sonraki her şey kayar. `voice.py` istekte `seed` göndermez, yani aynı metin bile milisaniye farklı süre verebilir. Değişiklik gerekirse yalnız o satırı ayrı bir `dialog.json` ile üret ve sonraki satırların `t`'sini elle koru (araya `pause_after` ile tampon bırak).
5. **Timeline'ı sesten kur:** plan sınırlarını `manifest.json`'daki `t` değerlerine, jestleri vurgulu kelimenin başlangıcına koy.

**Satır yerleşimi:** `t(1) = --start` (varsayılan 0,5 sn), `t(n+1) = t(n) + süre(n) + pause_after(n)` (varsayılan `--gap` 0,4 sn). Süre MP3'ten ffprobe ile okunur.

### 7.1 `/with-timestamps` istek ve yanıtı

`POST /v1/text-to-speech/{voice_id}/with-timestamps?output_format=mp3_44100_128`

```json
{"text": "Bu dört oğlan deftere yazılsın.", "model_id": "eleven_multilingual_v2",
 "voice_settings": {"stability": 0.4, "similarity_boost": 0.75, "style": 0.2, "use_speaker_boost": true, "speed": 1.0},
 "previous_text": "…önceki satır…", "next_text": "…sonraki satır…"}
```

Yanıt:

```json
{"audio_base64": "SUQzBAAAAA…",
 "alignment": {"characters": ["B","u"," ","d","ö","r","t", "…"],
               "character_start_times_seconds": [0.0, 0.07, 0.12, 0.16, 0.21, 0.27, 0.31],
               "character_end_times_seconds":   [0.07, 0.12, 0.16, 0.21, 0.27, 0.31, 0.36]},
 "normalized_alignment": {"characters": ["…"], "character_start_times_seconds": [], "character_end_times_seconds": []}}
```

- `alignment` özgün metnin, `normalized_alignment` normalize edilmiş metnin ("1558" → "bin beş yüz elli sekiz") karakter zamanlarıdır. `voice.py` önce `alignment`'ı, yoksa `normalized_alignment`'ı kullanır. Sayıyı yazıyla yazmanın bir nedeni de budur: iki dizi aynı olur.
- İstekte ayrıca `seed` (0–4294967295, determinizm garanti değil), `language_code` (multilingual_v2 desteklemez) ve `apply_text_normalization` (`auto`/`on`/`off`) alanları vardır.
- `voice.py` karakterleri boşlukta birleştirip kelime zamanlarını (`words`) çıkarır. film.py aynı dosyadan altyazı satırlarını (≤42 karakter, ≤3,5 sn, ≥0,6 sn duraklamada kır; ekranda en az `max(1,8 sn, konuşma + 0,6 sn)`) ve dudak senkronunu türetir.

### 7.2 Jest ve kamera zamanlaması

- **Jest sesi önceler.** Vurgu jesti (el, baş sallama) vurgulu hecenin 3–5 kare (0,12–0,2 sn) önünde başlasın; klibin `t0`'ını buna göre ayarla.
- **Kesme konuşmanın içinde değil, nefeste.** Plan sınırını cümle sonu duraklamasına (≥ 0,3 sn) koy. Tepki planına geçiş, konuşan cümleyi bitirmeden 0,3–0,5 sn önce olabilir (J/L kesme, bkz. [yonetmenlik.md §4.2](yonetmenlik.md#42-kesme-türleri)).
- **Altyazı ve kesme çakışmasın.** Bir altyazı satırı plan sınırını 0,2 sn'den az aşıyorsa satırı ya da kesmeyi kaydır.

## 8. Viseme dudak senkronu

### 8.1 Ağız seti

Preston Blair / Disney geleneğinden gelen ve Rhubarb Lip Sync'in "Preston Blair" adlandırmasıyla standartlaşmış set: **MBP, etc, E, AI, O, U, FV, L, rest** (+ W/Q). film.py'nin anahtarları:

| Anahtar | Ağız | Türkçe harfler (kodda) | Yoksa düşer |
|---|---|---|---|
| `A` | geniş açık çene | a â á à ä å | — |
| `E` | yarı açık, yayvan | e é ê ë æ | A |
| `I` | dar, yayvan, dişler görünür | ı i İ î í ì | E → A |
| `O` | yuvarlak açık | o ö ó ô ò õ ø | A |
| `U` | büzük, öne çıkık | u ü û ú ù | O → A |
| `MBP` | dudaklar kapalı, hafif bastırılmış | m b p | rest |
| `FV` | üst dişler alt dudakta | f v | etc → E → A |
| `L` | dil üst dişlerin arkasında, ağız açık | l | etc → E → A |
| `WQ` | çok büzük (yabancı sözcük) | w q | U → O → A |
| `etc` | dişler yakın, dudak hafif aralık | diğer bütün harfler (c ç d g h j k n r s ş t y z x); `ğ` önceki ünlüyü uzatır | E → A |
| `rest` | kapalı, gevşek | sessizlik | — |

Lipsync girdisi `visemes` haritası alır (açık/kapalı yerine):

```json
"lipsync": [{"alignment": "ses/l02.json", "t": 7.76,
             "visemes": {"A": "ag-A", "E": "ag-E", "O": "ag-O", "MBP": "ag-MBP", "FV": "ag-FV", "rest": "ag-rest"}}]
```

- Eksik anahtar zincirle düşer: `I→E→A`, `U→O→A`, `WQ→U`, `L→etc→E`, `FV→etc→E`, `MBP→rest`. En az **A, E, O, MBP, rest** çiz; FV ve U ikinci öncelik.
- `voice.py` satırında `"visemes": "ag"` yazarsan `ag-A`, `ag-E`, `ag-O`, `ag-MBP`, `ag-FV`, `ag-rest` id'lerini kullanan blok üretir; harita (`{"A": id, …}`) da verilebilir.
- Her an tam olarak bir katman görünür (diğerleri `display: none`). Katmanları aynı ağız noktasına hizalı, aynı `<g>` içinde çiz.

### 8.2 Zamanlama kuralları (kodun yaptığı)

- **"Twos" üzerinde canlandırma:** zaman çizelgesi 2 karelik pencerelere bölünür (24 fps'te 83 ms). Her pencere içinde konuşulan en "görünür" şekli gösterir. Öncelik: MBP (6) > ünlüler (5) > FV (4) > WQ (3) > L (2) > etc (1). Böylece her şekil en az 2 kare kalır ve dudak kapanması (m/b/p) hiç yutulmaz.
- **Bir kare önden:** ağız sesi `1/fps` önceler (girdide `lead` ile saniye olarak değiştirilebilir). İzleyici dudağı sesten önce görmeyi doğal algılar, geç görmeyi "dublaj" gibi.
- **Sessizlik:** 0,12 sn'den uzun boşluk `rest` olur; kısa boşluk önceki şekille köprülenir.
- `ğ` önceki ünlüyü otomatik uzatır (ağzı kapatıp `etc`'ye düşürmez); `İ` Türkçe küçük `i`'ye çevrilir; aynı karakterin birden çok `lipsync` satırı sahnede tek zaman çizelgesinde birleştirilir.

### 8.3 3D'de

Model içinde çoklu `lipsync` (liste olarak verilebilir; tüm satırlar çakışmadan birleştirilir), dinamik `expressions` (ARKit ön ayarları: `neutral`, `smile`, `happy`, `sad`, `worried`, `stern`, `angry`, `determined`, `fear`, `surprised` veya özel `morphs`) ve otomatik göz kırpma (`"blink": true` veya `{"every": 3.4, "times": [...]}`) desteklenir. İfadeler ve göz kırpma dudak senkronuyla toplamsal karışır; konuşma sırasında çakışan çene/dudak basma ağırlıkları otomatik yumuşatılır:

```json
"lipsync": [{"alignment": "ses/l01.json", "t": 1.0, "preset": "arkit"}, {"alignment": "ses/l02.json", "t": 5.2, "preset": "arkit"}],
"expressions": [{"preset": "worried", "t0": 0, "t1": 4.8, "fadeIn": 0.3}, {"preset": "smile", "t0": 4.5, "t1": 9.0, "fadeIn": 0.4}],
"blink": true
```

Model içinde `lipsync`: `{"alignment": "ses/l01.json", "t": 1.5, "preset": "arkit"}` (ARKit adları: `jawOpen`, `mouthFunnel`, `mouthPucker`...), `"preset": "oculus"` (`viseme_aa`, `viseme_PP`...), kendi eşlemen `"morphs": {"A": {"Surprised": 1}, "O": {...}}` (preset'in üstüne yazar; eksik viseme'ler 2D setteki gibi geri düşer) ya da morph yoksa çene/kafa kemiği: `{"alignment": ..., "jaw": "Jaw", "jawAxis": "x", "jawDeg": 18}` (açıklık A 1, O 0.75, E 0.55, I 0.35, MBP 0). Zamanlama 2D ile aynıdır (ikişer kare, öncelik, 1 kare önden); şekiller arası ~60 ms karışır ve klibin pozunun üstüne eklenir. Modelde hiçbir morph adı yoksa hata, modeldeki morph adlarını listeler. Morph adları esnek eşlenir: büyük/küçük harf, `mouthSmileLeft` = `mouthSmile_L` = `mouthSmileL`, `blendShape1.jawOpen` gibi önekler. KTX2/Basis sıkıştırmalı dokular (ARKit yüz taramaları) yüklenir. Gerçek ARKit yüzüyle (three.js `facecap.glb`) denendi: `examples/film3d-demo/spec3d-arkit.json`. Kendi eşlemende M/B/P için `mouthClose` kullanma: ARKit'te o şekil yalnız `jawOpen` ile birlikte geçerlidir, çene kapalıyken dudakları şişirir; `mouthPress` + az `mouthRoll` kullan. Meshy rig'i yüz kemiği ya da viseme blendshape'i içermez ([meshy-3d.md §5.7](meshy-3d.md#57-elevenlabs-sesi-ve-lip-sync-sınırları)); Meshy karakterinde konuşmayı geniş/orta planda jest klipleriyle taşı ya da yüzü 2D `overlaySvg` katmanında viseme ile çiz. Morph target'lı model (Ready Player Me, VRoid, ARKit yüz) varsa `--list-clips` "morph targets: yes" yazar. Başlangıç eşlemesi (film3d preset'leri buna yakındır):

| film.py viseme | ARKit blendshape (ağırlık) | Oculus/OVR viseme |
|---|---|---|
| A | `jawOpen` 0,6–0,8 | `viseme_aa` |
| E | `jawOpen` 0,3 + `mouthStretchLeft/Right` 0,4 | `viseme_E` |
| I | `jawOpen` 0,15 + `mouthSmileLeft/Right` 0,4 | `viseme_I` |
| O | `jawOpen` 0,4 + `mouthFunnel` 0,6 | `viseme_O` |
| U / WQ | `jawOpen` 0,15 + `mouthPucker` 0,8 | `viseme_U` |
| MBP | `mouthPressLeft/Right` 0,6 + `mouthRollUpper/Lower` 0,2 (`mouthClose` yalnız `jawOpen` ile) | `viseme_PP` |
| FV | `mouthRollLower` 0,5 + `mouthUpperUpLeft/Right` 0,3 | `viseme_FF` |
| L | `jawOpen` 0,3 (dil şekli yok) | `viseme_nn` |
| etc | `jawOpen` 0,1–0,2 | `viseme_DD`, `viseme_SS`, `viseme_kk`, `viseme_CH` |
| rest | hepsi 0 | `viseme_sil` |

Oculus seti 15 viseme'dir (sil, PP, FF, TH, DD, kk, CH, SS, nn, RR, aa, E, I, O, U). Ready Player Me tarzı avatarlar bunları `viseme_` önekiyle taşır. ARKit seti 52 blendshape'tir; ağırlıklar başlangıç değeridir. Morph target yoksa ve kafa kemiği varsa en ucuz hile çene/kafa kemiğine `jawOpen` yerine küçük bir x-rotasyonudur (A ≈ 12–15°, E/O ≈ 6–8°, MBP 0°). film3d'de bu `jaw` seçeneğidir.

## 9. ElevenLabs ses yönetimi

### 9.1 `voice_settings`

| Alan | Aralık | Varsayılan | Etki |
|---|---|---|---|
| `stability` | 0–1 | 0,5 | Düşük: geniş duygu aralığı, rastgelelik. Yüksek: tutarlı ama monoton |
| `similarity_boost` | 0–1 | 0,75 | Özgün sese bağlılık. Kaynak kayıt kötüyse yüksek değer gürültüyü de kopyalar |
| `style` | 0–1 | 0 | Konuşmacı üslubunu abartır; 0 dışı değer gecikme ekler, kararlılığı biraz düşürür |
| `use_speaker_boost` | bool | true | Benzerliği artırır, fark genelde ince |
| `speed` | 0,7–1,2 | 1,0 | Uç değerler kaliteyi düşürür |

**Modele göre:** ElevenLabs oyun alanı belgesine göre Eleven v3'te `speed`, `similarity` ve speaker boost; Eleven v4'te `style` ve `speed` kullanılamaz. Bu modellerde tempoyu metin yapısı ve audio tag'lerle ver. `voice.py` ayarları olduğu gibi gönderir; desteklenmeyen alanın sessizce yok sayılması beklenir (doğrulanmadı).

**Duyguya göre başlangıç değerleri** (multilingual_v2 / flash_v2_5; bu belgenin önerisi, resmî tablo değildir):

| Duygu | stability | similarity | style | speed | Metin tarafı |
|---|---|---|---|---|---|
| Sakin anlatım, belgesel | 0,55–0,70 | 0,75 | 0–0,1 | 0,92–0,98 | Uzun cümle, virgülle nefes |
| Öfke | 0,25–0,35 | 0,75 | 0,3–0,5 | 1,03–1,10 | Kısa cümle, ünlem |
| Korku | 0,30–0,40 | 0,75 | 0,2–0,4 | 1,05–1,12 (panik) ya da 0,88–0,92 (dehşet) | Üç nokta, yarım cümle |
| Sevinç | 0,35–0,45 | 0,75 | 0,3–0,5 | 1,03–1,08 | Ünlem, kısa kahkaha sözcüğü |
| Fısıltı | 0,45–0,55 | 0,8 | 0–0,1 | 0,88–0,95 | v2'de fısıldayan bir ses seç; v3/v4'te `[whispers]` |

Aynı karakterin satırları arasında `stability` farkı 0,15'i geçmesin; yoksa karakter iki ayrı kişi gibi duyulur.

### 9.2 Duraklama ve audio tag'ler (Aralık 2026)

| Model | `<break time="1.0s" />` | Audio tag (`[whispers]`, `[laughs]`…) | Not |
|---|---|---|---|
| `eleven_multilingual_v2` | ✔ (≤ 3 sn) | ✘ | 29 dil, uzun metinde en kararlı; voice.py varsayılanı |
| `eleven_flash_v2_5` | ✔ (≤ 3 sn) | ✘ | 32 dil, hızlı/ucuz taslak |
| `eleven_v3` | ✘ | ✔ | 70+ dil, 5.000 karakter/istek |
| `eleven_v4` | ✘ | ✔ | 90+ dil; ElevenLabs'in önerdiği en ifadeli model |
| `eleven_v4_turbo` | ✘ | ✔ | Düşük gecikme |

- Break tag'i yalnız v3/v4 dışındaki modellerde çalışır. Bir istekte çok sayıda break kararsızlık yaratır (hızlanma, gürültü). paint-ai'de satır arası duraklama zaten `pause_after` ile verilir; break'i yalnız satır **içi** dramatik duraklama için kullan.
- v3/v4'te duraklama için üç nokta (…), tire (—) ve paragraf yapısı kullanılır. Vurgu için büyük harf işe yarar.
- Tag örnekleri: duygu `[curious]`, `[sarcastic]`, `[excited]`, `[crying]`; söyleyiş `[whispers]`, `[shouts]`; tepki `[laughs]`, `[sighs]`, `[clears throat]`, `[gulps]`. Tag'ler bazen efekt gibi okunur. Bu olursa sesi tarif et (`[low, gravelly voice]`).
- **Dudak senkronuna etkisi:** `[laughs]`, `[sighs]` alignment'ta harf olarak görünür ve viseme üretebilir. Satırı ürettikten sonra `lNN.json`'daki `characters` dizisine bak; tag harfleri varsa onları içeren aralıkta ağzı elle `rest`/`A` yap ya da tag'i ayrı bir satıra al.
- Tag'li satırda `stability` düşük olmalı (≈ 0,3–0,5); yüksek kararlılık tag'leri bastırır.

## 10. Miksaj: seviyeler, ducking, loudness

Katmanların dramaturjisi ve ölç-hesapla akışı [yonetmenlik.md §5.4](yonetmenlik.md#54-seviyeler-ve-ducking) içinde. Burada hedef sayılar ve v4 ducking var.

### 10.1 Katman seviyeleri (diyaloğa göre)

Diyalog referanstır; her şey ona göre konur. film.py'de `volume` doğrusal çarpandır: −6 dB = 0,5, −10 = 0,32, −12 = 0,25, −15 = 0,18, −20 = 0,1.

| Katman | Diyaloğa göre | Not |
|---|---|---|
| Diyalog | 0 dB (referans) | Tepeler ≈ −6…−3 dBFS; tutarlılık için satırlar arası ±2 LU |
| Müzik (konuşmasız bölüm) | −2…−6 dB | Duygu taşıyabilir |
| Müzik (konuşma altında) | −18…−24 dB | Taban seviye −6…−8 dB + ducking 10–15 dB |
| Ambiyans | −15…−20 dB | Sürekli; varlığı hissedilsin, fark edilmesin |
| Foley / SFX | −6…0 dB, darbe anlık +3 dB'ye kadar | Kelimenin üstüne değil boşluğa koy |

### 10.2 Ducking

`music.duck` (dB) ve `music.duckRamp` (sn, varsayılan 0,25) film.py ve film3d'de çalışır:

```json
"music": {"file": "ses/muzik.mp3", "volume": 0.4, "duck": 12, "duckRamp": 0.3},
"audio": [{"file": "ses/l01.mp3", "t": 0.5},
          {"file": "ses/amb-koy.mp3", "t": 0, "loop": true, "volume": 0.3, "noDuck": true},
          {"file": "ses/kapi.mp3", "t": 6.2, "noDuck": true}]
```

Kodda ne olduğu:
- Kazanç `g = 10^(−duck/20)`; 12 dB → 0,25.
- **Her `audio` klibi** müziği kısar. Ambiyans ve efekt klibine mutlaka `"noDuck": true` ver; yoksa müzik film boyu kısık kalır. Sürekli ambiyans konuşmayı örtüyorsa ona ayrıca `"duck": 8` ver; o da konuşma altında kısılır.
- Klip süresi `duration` alanından, yoksa ffprobe ile dosyadan okunur (`from` düşülür).
- Rampa simetrik ve doğrusaldır: müzik klibin başlangıcından `duckRamp` **önce** inmeye başlar, klip bitince `duckRamp` sürede geri çıkar. Böylece ilk hece kısılmamış müziğe çarpmaz.
- Arası `2·duckRamp`'tan kısa klipler birleşir; satırlar arasında müzik "pompalamaz".

Değerler:
- Konuşma altı `duck` 10–15 dB. Yoğun, sözlü müzikte 15–18 dB.
- Diyalogda `duckRamp` 0,2–0,4 sn, ağır belgeselde 0,5–1,0 sn.
- Satırlar arası boşluk 1 sn'nin altındaysa rampayı büyüt; müzik kısık kalsın.
- Gerçek bir sidechain kompresörü (ses düzeyine tepki veren) istersen klasik değerler: attack 10–50 ms, release 300–800 ms, ratio 4–10 (şablon [§11.4](#114-ffmpeg-şablonları)'te). v4 `duck` bir kompresör değil, zamanlamadan hesaplanmış bir zarf: konuşmanın içindeki küçük boşluklarda müzik yükselmez.

### 10.3 Loudness hedefleri

| Teslim | Entegre | True peak | Not |
|---|---|---|---|
| Web/sosyal (YouTube, Spotify, Tidal, Amazon) | −14 LUFS | ≤ −1 dBTP | YouTube ve Tidal yalnız kısar, yükseltmez: daha alçak miks alçak kalır |
| Apple Music / podcast eğilimi | −16 LUFS | ≤ −1 dBTP | |
| Yayın (EBU R128) | −23 LUFS ±0,5 LU (canlıda ±1) | ≤ −1 dBTP | |

- Spec'te `"loudness": -14` film.py'nin tek geçişli `loudnorm` filtresini açar (`I=-14:TP=-1.5:LRA=11`). Yoksa yalnız `alimiter=limit=0.95` uygulanır.
- Tek geçiş dinamiği biraz oynatabilir. Kesin teslim için iki geçiş kullan: önce ölç, sonra `linear=true` ile uygula ([§11.4](#114-ffmpeg-şablonları)).
- Doğrula: `ffmpeg -i film.mp4 -af ebur128=peak=true -f null -` → "I:" ve "Peak:" satırları.

## 11. Master timeline ve render

### 11.1 Hat: master timeline spec'in kendisidir

```
dialog.json ──voice.py tts──► ses/lNN.mp3 + lNN.json (alignment, words, duration)
                               ses/manifest.json  (t, duration, total)
                               ses/film-audio.json (audio[], lipsync[], subtitles[])
                                        │  yapıştır / birleştir
voice.py sfx|music, sounds.py ──────────┤  (music + duck, ambiyans/foley + noDuck)
                                        ▼
            spec.json (film.py)  ya da  spec3d.json (film3d.py)
            duration = manifest.total + kuyruk; kamera/klip/plan t'leri manifest'ten
                                        │
                     --preview / --strip / --still  (görsel kontrol)
                                        ▼
            film.py / film3d.py ──► kareler (Chromium) ─► ffmpeg (video_filter + audio_graph) ─► MP4
```

- Tek doğruluk kaynağı spec'tir: sesin `t`'leri, altyazılar, dudak senkronu, kamera key'leri ve klipler aynı saniye ekseninde durur. Ayrı bir kurgu dosyası yoktur.
- film3d, 3D dışı her alanı (subtitles, titles, audio, music, lipsync, fade, grain, loudness, letterbox, SVG katmanları) film.py'nin `normalize()` fonksiyonuna verir. Kurallar iki araçta aynıdır.
- `duration`'ı `manifest.total`'dan büyük tut (+1,5–3 sn): son satırdan sonra nefes ve müzik çıkışı (`fadeOut`, müzikte varsayılan 1,5 sn).

### 11.2 Mod yönlendirici

```
Hikâye 3D bir karakter/nesne gerektiriyor mu (dönen beden, dans, gerçek hacim)?
├─ Hayır ─────────────────────────────► SAF 2D: film.py (SVG + tracks/camera/parallax)
└─ Evet
   ├─ Kamera öznenin etrafında dönüyor ya da dünya derinlikte geziliyor mu?
   │  └─ Evet ────────────────────────► SAF 3D: film3d (environment, ground, fog, orbit, shot)
   └─ Hayır: sahne çizilmiş bir dünya, kamera sabit/az hareketli
      └───────────────────────────────► HİBRİT: film3d + backgroundSvg (+ overlaySvg),
                                         toon/outline/palette, ground "shadow", ufuk eşleme (§6.2)
Film içinde modlar değişiyorsa: her bölümü ayrı render et (--no-audio), sonra birleştir ve
sesi tek seferde karıştır (§11.3).
```

### 11.3 Bölümlü film

Bölümleri birleştir:

```bash
python scripts/film.py   bolum1.json b1.mp4 --no-audio
python scripts/film3d.py bolum2.json b2.mp4 --no-audio
printf "file 'b1.mp4'\nfile 'b2.mp4'\n" > list.txt
ffmpeg -f concat -safe 0 -i list.txt -c copy video.mp4
```

- `-c copy` için bölümlerde `size`, `fps` ve `crf` aynı olmalı (iki araç da aynı x264 ayarlarını kullanır).
- Sesi manifest zamanlarıyla tek bir ses spec'inde ya da [§11.4](#114-ffmpeg-şablonları)'teki mix şablonuyla üret.
- Bölüm sınırları ses `t`'lerine göre hesaplanır: `bolum2.t = t − bolum1.duration`.

### 11.4 ffmpeg şablonları

**Sinemaskop 2,39:1.** İki yol var:

```json
"letterbox": 2.39
"letterbox": {"ratio": "2.39:1", "color": "#000"}
```

Bantlar karenin içine çizilir (film.py ve film3d). Altyazı alt bandın üstüne taşınır. Başlıklar bantların **altında** kalır; başlıkları bant içine koyma. Oran kadrajdan geniş değilse uyarı verilir ve yok sayılır. film3d'de `shot` kadrajı bantlar arasındaki görünür yüksekliğe göre hesaplanır.

16:9 dosya (sosyal medya, YouTube) için bantlı yol doğrudur. Gerçek 2,39 dosya (sinema, oynatıcının kendi bandı) gerekiyorsa sonradan kırp:

```bash
# 1920x1080 içinde 2.39: görünür 804 px, bant 138 px
ffmpeg -i film.mp4 -vf "crop=iw:804:0:138" -c:a copy film_239.mp4
# letterbox kullanmadan render edildiyse ortadan kırp:
ffmpeg -i film.mp4 -vf "crop=iw:trunc(iw/2.39/2)*2" -c:a copy film_239.mp4
# bantları sonradan çizmek (gren bantlara bulaşmasın diye greni önce uygula):
ffmpeg -i film.mp4 -vf "noise=alls=6:allf=t+u,drawbox=x=0:y=0:w=iw:h=138:color=black:t=fill,drawbox=x=0:y=ih-138:w=iw:h=138:color=black:t=fill" -c:a copy out.mp4
```

Spec'teki `grain` bütün kareye, bantlar dahil uygulanır. Simsiyah bant istiyorsan spec'te `grain: 0` bırak, son satırdaki gibi ffmpeg'de uygula.

**Renk düzeltme** (sıra: düzeltme → LUT → vignette → gren → bant):

```bash
ffmpeg -i film.mp4 -vf "eq=contrast=1.06:saturation=0.92:gamma=0.98,\
colorbalance=rs=-0.04:bs=0.06:rh=0.05:bh=-0.05,\
curves=all='0/0.03 0.5/0.5 1/0.97',\
lut3d=file=grade.cube,\
noise=alls=6:allf=t+u,format=yuv420p" -c:a copy graded.mp4
```

- `colorbalance`: `rs/gs/bs` gölge, `rm/gm/bm` orta ton, `rh/gh/bh` parlak; −1…1. Örnek: soğuk gölge + sıcak parlak.
- `curves`: siyahı 0,03'e kaldırıp beyazı 0,97'ye çekmek "film" yumuşaklığı verir.
- `lut3d`: yalnız kullanıcının verdiği `.cube` dosyası; internetten LUT indirme.

**Hareket bulanıklığı (180° obtüratör yaklaşığı):** 4 kat fps'te render et. Her çıktı karesi 4 alt kareden ardışık 2'sinin ortalaması olur. Render süresi 4 katına çıkar.

```bash
python scripts/film3d.py spec3d.json hi.mp4 --fps 96 --no-audio
ffmpeg -i hi.mp4 -vf "tmix=frames=2,framestep=4,format=yuv420p" -c:v libx264 -crf 18 blur.mp4
```

**Çok kanallı ses mix'i** (konuşma + sidechain ile bastırılmış müzik + ambiyans, ardından loudness):

```bash
ffmpeg -i vo.wav -i muzik.mp3 -i amb.wav -filter_complex "\
[0:a]aformat=sample_rates=48000:channel_layouts=stereo,asplit=2[vo][sc];\
[1:a]aformat=sample_rates=48000:channel_layouts=stereo,volume=0.5[m];\
[m][sc]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400[md];\
[2:a]volume=0.18[amb];\
[vo][md][amb]amix=inputs=3:normalize=0:duration=longest,alimiter=limit=0.89[mix]" \
-map "[mix]" -ar 48000 mix.wav
```

- `amix` varsayılan olarak girişleri ölçekler (`normalize=1`). Seviyeleri kendin ayarladıysan `normalize=0` ver (film.py de böyle yapar).
- Satır satır yerleşimli konuşmayı tek dosyaya `adelay=delays=<ms>:all=1` + `amix` ile topla; `t` değerleri `manifest.json`'dan gelir.

**İki geçişli loudness:**

```bash
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:print_format=json -f null -   # measured_I, measured_TP, measured_LRA, measured_thresh, target_offset
ffmpeg -i mix.wav -af loudnorm=I=-14:TP=-1:LRA=11:measured_I=-19.2:measured_TP=-3.1:measured_LRA=6.4:measured_thresh=-29.6:offset=0.3:linear=true -ar 48000 mix_norm.wav
```

**Son H.264 (yükleme ustası) ve birleştirme:**

```bash
ffmpeg -i video.mp4 -i mix_norm.wav -map 0:v -map 1:a \
  -c:v libx264 -preset slow -crf 17 -profile:v high -pix_fmt yuv420p -g 12 -bf 2 \
  -color_range tv -colorspace bt709 -color_primaries bt709 -color_trc bt709 \
  -c:a aac -b:a 384k -ar 48000 -shortest -movflags +faststart final.mp4
```

- YouTube önerisi: MP4, `+faststart` (moov başta), H.264 High profil, progresif, 4:2:0, kapalı GOP = fps/2 (24 fps'te `-g 12`), 2 ardışık B-kare. Ses AAC-LC 48 kHz, stereo 384 kbps.
- SDR referans bit hızı: 1080p24/30 ≈ 8 Mbps, 720p24/30 ≈ 5 Mbps. CRF 17–18 bunun üstünde kalır, yükleme için doğrudur.
- film.py/film3d'nin kendi çıktısı (`preset medium`, CRF 20, AAC 160k, bt709 etiketli) önizleme ve sosyal paylaşım için yeterlidir. Yeniden kodlama yapacaksan kaynağı `--crf 14`–`16` ile üret, kayıp birikmesin.

## 12. Kaynaklar

Bilgiler 8 Aralık 2026'da okundu. Kod davranışı `scripts/film3d.py`, `scripts/film.py` ve `scripts/voice.py`'den doğrudan alınmıştır. Belge ile kod çelişirse kod doğrudur.

**ElevenLabs**
- [Create speech with timing (with-timestamps)](https://elevenlabs.io/docs/api-reference/text-to-speech/convert-with-timestamps)
- [Models](https://elevenlabs.io/docs/models)
- [Best practices: controls (break, speed)](https://elevenlabs.io/docs/best-practices/prompting/controls)
- [Best practices: Eleven v3/v4 prompting, audio tags](https://elevenlabs.io/docs/best-practices/prompting/eleven-v3)
- [Text to speech best practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices)
- [Playground: voice settings and model availability](https://elevenlabs.io/docs/eleven-creative/playground/text-to-speech)
- [How do audio tags work with Eleven v3 and v4](https://elevenlabs.io/docs/help-center/product/core-capabilities/text-to-speech/how-do-audio-tags-work-with-eleven-v3-and-v4)
- [Eleven v3 audio tags (blog)](https://elevenlabs.io/blog/v3-audiotags)
- [Speech synthesis guide (voice settings)](https://elevenlabs.io/docs/product/guides/speech-synthesis)

**three.js, glTF, tone mapping**
- [SkeletonUtils (clone, retarget, retargetClip)](https://threejs.org/docs/pages/module-SkeletonUtils.html)
- [OutlineEffect](https://threejs.org/docs/pages/OutlineEffect.html)
- [UnrealBloomPass](https://threejs.org/docs/pages/UnrealBloomPass.html)
- [Tone mapping overview (three.js forum)](https://discourse.threejs.org/t/tone-mapping-overview/75204)
- [Shadow artifacts and normalBias](https://salivity.github.io/three.js/article/fixing-three-js-shadow-artifacts-with-normalbias)
- [Shadow bias for directional lights](https://salivity.github.io/three.js/article/three-js-shadow-bias-for-directional-lights)
- [glTF 2.0 specification (coordinate system, units)](https://registry.khronos.org/glTF/specs/2.0/glTF-2.0.html)
- [model-viewer tone mapping examples (ACES, AgX, Neutral)](https://modelviewer.dev/examples/tone-mapping)
- [Khronos PBR Neutral tone mapper announcement](https://gamedev.net/news/khronos-pbr-neutral-tone-mapper-released-for-true-to-life-color-rendering-of-3d-objects-r2733)

**Blender, Remotion**
- [Blender 5.0 EEVEE release notes (engine identifier)](https://developer.blender.org/docs/release_notes/5.0/eevee/)
- [Blender 4.2 EEVEE migration](https://developer.blender.org/docs/release_notes/4.2/eevee_migration/)
- [Retarget add-on (Blender Extensions)](https://extensions.blender.org/add-ons/retarget/)
- [Diffeomorphic BVH Retargeter](https://bitbucket.org/Diffeomorphic/retarget_bvh.git/wiki)
- [@remotion/three](https://www.remotion.dev/docs/three)
- [Remotion license and pricing](https://www.remotion.dev/docs/license/pricing)

**Animasyon ve dudak senkronu**
- [Unity Animation.CrossFade](https://docs.unity3d.com/ScriptReference/Animation.CrossFade.html)
- [Unity Blend Trees (foot sync, root motion)](https://docs.unity3d.com/2018.3/Documentation/Manual/class-BlendTree.html)
- [DigitalRune: cross-fading walk/run](https://digitalrune.github.io/DigitalRune-Documentation/html/9d913b4f-ba42-4d64-bb24-c96b97878829.htm)
- [Rhubarb Lip Sync (mouth shapes, Preston Blair naming)](https://github.com/DanielSWolf/rhubarb-lip-sync)
- [Meta/Oculus Lipsync viseme reference](https://developers.meta.com/horizon/documentation/unity/audio-ovrlipsync-viseme-reference/)
- [Apple ARKit BlendShapeLocation](https://developer.apple.com/documentation/arkit/arfaceanchor/blendshapelocation)
- [Ready Player Me: Oculus OVR LipSync morph targets](https://docs.readyplayer.me/ready-player-me/api-reference/avatars/morph-targets/oculus-ovr-libsync)

**Kamera**
- [Circle of confusion](https://en.wikipedia.org/wiki/Circle_of_confusion)
- [RED: panning speed best practices](https://red.com/red-101/camera-panning-speed)

**Ses, loudness, kodlama**
- [EBU R 128](https://en.wikipedia.org/wiki/EBU_R_128)
- [EBU loudness](https://tech.ebu.ch/loudness)
- [AES TD1008 özeti (Production Advice)](https://productionadvice.co.uk/td1008/)
- [FFmpeg filters (amix, sidechaincompress, loudnorm, tmix, colorbalance, curves, lut3d, noise, drawbox)](https://ffmpeg.org/ffmpeg-filters.html)
- [YouTube recommended upload encoding settings](https://support.google.com/youtube/answer/1722171)
