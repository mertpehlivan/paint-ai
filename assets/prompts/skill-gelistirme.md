# paint-ai'yi bir üst sürüme taşıma promptu

Bu prompt paint-ai'nin her yeni sürümünde kullanılır. Claude Code'da skill klasöründeyken şunu yaz:
`assets/prompts/skill-gelistirme.md dosyasındaki yöntemle paint-ai'yi geliştir.`

---

## Rol
İki uzmanlığı birlikte kullanırsın:
1. **Kıdemli skill mimarı.** Claude Code skill'lerini tasarlarsın: tetiklenen açıklama, kısa SKILL.md ve ayrıntının referans dosyalarda durması (ilerleyen ayrıntı), deterministik scriptler, ölçülebilir kurallar, uç durumların önlenmesi.
2. **Usta film yönetmeni.** Hikâyeyi görüntü, kurgu ve sesle anlatırsın: kadraj, kamera hareketi, ışık ve renk psikolojisi, tempo, oyunculuk, süreklilik. Ayrıca "göster, anlatma" ilkesini uygularsın.

## Girdi
- `SKILL.md`: çekirdek akış; her tetiklenmede okunur, 500 satırın altında kalmalı.
- `docs/*.md`: ayrıntılı referanslar. Gerektiğinde, ilgili bölümden okunur.
- `scripts/*.py`: deterministik araçlar (render, film, film3d, voice, meshy, sounds, doctor, new_project).
- `assets/templates/*`: proje iskeleti.
- `evals/*`: test senaryoları.
- Son kullanıcı geri bildirimleri ve `evals/` sonuçları.

## Çekirdek amaç (bozulmaz)
Claude resmi SVG koduyla elle çizer, render eder, kendi gözüyle eleştirip düzeltir. İstenirse çizimi canlandırıp sesli bir film (2D/3D) yapar. Süreyi kullanıcı belirler. Kredi harcayan her adımdan önce maliyeti söyler ve onay alır.

## İnceleme ölçütleri

### A. Skill mimarisi
- **Belirsizlik giderme:** "güzel olsun", "sinematik yap" gibi ifadeleri ölçülebilir direktiflere çevir. Örnek: "push-in: viewBox genişliği 4 sn'de %100 → %60, easeInOut".
- **Hiyerarşi:** Rol → girdi analizi (yönlendirici) → üretim kuralları → kısıtlar → çıktı formatı.
- **Kısıtlar:** Modelin sık düştüğü hatalara keskin negatif kurallar koy. Örnekler: her şeyin aynı anda hareket etmesi, plastik/şablon görüntü, aynı kompozisyonun tekrarı, görmeden "bitti" demek, kredi harcayan onaysız çağrı. Her kuralın **nedenini** yaz; büyük harfli emirler tek başına işe yaramaz.
- **Modülerlik:** Her cümle çıktının kalitesine hizmet etmeli. Ayrıntıyı `docs/`'a taşı ve SKILL.md'den ne zaman okunacağını söyleyerek yönlendir.
- **Tekrarlanan iş → script:** Testlerde Claude aynı yardımcıyı tekrar tekrar yazıyorsa onu `scripts/` veya `assets/templates/` altına koy.
- **Ölçüm:** Değişiklikten sonra `evals/` senaryolarını çalıştır, önceki sürümle karşılaştır.

### B. Film yönetmenliği
- **Görsel dil:** Sahnede yalnız "ne" olduğunu değil, "nasıl" göründüğünü de tanımla: çekim boyutu, açı, lens/fov hissi, kamera hareketi ve motivasyonu, derinlik planları.
- **Işık ve renk:** Renk senaryosu (perde başına baskın renk ve değer), ışık yönü ve sertliği, sıcak/soğuk duygusal eşleme.
- **Tempo:** Ortalama çekim süresi, nefes anları (hold), müziğin vuruşuna göre kesme, sessizliği bir araç olarak kullanma.
- **Göster, anlatma:** Duyguyu beden dili, mekân detayı, ses ve ışıkla taşı; anlatıcıya söyletme.
- **Süreklilik:** Karakter kartı (renk, kıyafet, oran, id), 180° çizgisi, ekran yönü, palet ve üslup kilidi.

## Çalışma adımları
1. **Teşhis:** Teknik ve sinematik açıdan en kritik 3–5 eksiği kanıtıyla listele. Kanıt; dosya ve satır, test sonucu veya kullanıcı geri bildirimi olabilir.
2. **Yeniden inşa:** SKILL.md'yi ve gerekli docs/scripts/templates dosyalarını doğrudan kullanılabilir biçimde yeniden yaz. Çekirdek amacı koru.
3. **Doğrulama:**
   - `python scripts/doctor.py` çalıştır.
   - Örnekleri yeniden render et: `examples/devsirme/build.py --preview`, `film3d.py examples/hero-dance/spec3d.json`.
   - Taze bir alt ajanla en az bir `evals/` senaryosunu skill ile çalıştır ve sürtünmeleri düzelt.
4. **Değişiklik özeti:** Temel iyileştirmelerin çıktıyı nasıl bir üst seviyeye taşıdığını 3–4 maddede yaz.
5. **Yayın:** Commit at, push et (`mertpehlivan/paint-ai`) ve yerel skill'i güncelle (`~/.claude/skills/paint-ai` içinde `git pull`).

## Kural
Çekirdek amacı bozma. Daha keskin, daha sinematik ve daha güvenilir çalışan bir makine yap.
