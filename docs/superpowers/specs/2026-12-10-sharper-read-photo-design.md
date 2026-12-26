# Daha net okuma fotoğrafı (masa köprüsü) — kısa tasarım

10 Aralık 2026. Onaylayan: kullanıcı ("lets go with half a second for testing", "go ahead").

## Amaç ve neden
Kullanıcı: "make it capture video before capturing the photo and use software that renders the picture more clearly. most phones use similar stuff". Son gerçek okuma karesi (telefon kilit ekranı) yumuşak (Laplace varyansı 20), loş (ortalama 90/255), düz (p5–p95 60–162); 8 okumanın 3'ü "Yazı görünmedi". Hedef: Gemma'ya ve Tesseract'a daha okunur kare.

## Hedefler / hedef olmayanlar
- Hedef: okuma en çok ~0,5 s uzar; yalnız dizüstü yazılımı (firmware değişmez).
- Hedef değil: çoklu tam kare (burst) birleştirme, sensör ayarı (pozlama, kart üstü keskinlik) — firmware ve kullanıcının elinde deneme ister; gerekirse sonraki tur.
- Anti-hedef: okumayı bozan "güzelleştirme" (ölçüm söylemiyorsa açılmaz); sayı doğrulamasının zayıflaması.

## Yaklaşımlar (seçilen: A + B)
- A. Sabit an deklanşörü (seçildi): Oku/Sor'da en çok 0,5 s önizleme izlenir; hareket eşiğin altında ve netlik son 2 s'nin zirvesine yakınsa READ gönderilir, yoksa 0,5 s'de. Sayfa "Sabit tutun…".
- B. Telefon tarzı işleme (seçildi): loş karede parlaklık, yerel kontrast (CLAHE), hafif keskinleştirme; ~50 ms. Gemma'ya ve Tesseract'a hangisi daha iyi okuyorsa o gider (ölçüm karar verir). `--no-enhance`.
- C. Kartta 3–4 tam kare + hizalayıp birleştirme: kullanıcı +2–3 s'yi istemedi (0,5 s seçti).

## Kararlar
- Ölçüm: loş/düz/yumuşak yapay sayfalar, Gemma yazısı ham ↔ işlenmiş (CER); ayar tohumu 40, doğrulama 41 (bu ölçümün kendi dizisi). Tabela ölçümü tohum 34, ham ↔ işlenmiş eşli.
- "Okunan kare" okuyucuya giden kareyi gösterir.

## Kurucuya kalan
Eşikler (hareket, netlik oranı), işleme parametreleri — ölçümle; kod yerleri: `scripts/hardware/` yeni modül + `usb_read_bridge.py`.
