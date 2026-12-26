# Deney A kamera tutucusu

22 Aralık 2026 · **Çizildi ve dilimlendi; basılmadı.** Protokol: [DENEY_PROTOKOLLERI.md](../../docs/tubitak-2204a/DENEY_PROTOKOLLERI.md), A.5.

![Tutucu; kartın yerinde temsili bir blok var](preview/tutucu.png)

**Bu parça şart değil.** İçi doldurulmuş küçük bir karton kutu ve iki paket lastiği aynı işi görür. Yazıcıda önce prototip ve maket baskıları gelir.

| Dosya | Boyut | Doluluk | Kütle | Süre |
|---|---|---|---|---|
| [stl/kamera-tutucu.stl](stl/kamera-tutucu.stl) | 50 × 60 × 72 mm | %15 | 22,59 g | 2 sa 36 dk |

PETG, [REHBER-PETG-0.4mm.ini](../v82-poc-dilimlenmis/REHBER-PETG-0.4mm.ini), desteksiz, taban tablada. Süre ve kütle dilimleyicinin hesabıdır.

1. Kamera kartını pencerenin üstüne koy, yan çentiklere geçen iki paket lastiğiyle bağla. Lastik merceğin önünden geçmesin.
2. Kart dik ya da yatay durabilir. İlk karede yazı yan çıkarsa kartı 90° çevir ve bütün deneyde öyle bırak.
3. Tutucuyu [masa şablonunun](../../docs/tubitak-2204a/duzenek/masa_sablonu.pdf) üstüne koy. 15 cm çizgisinin üstüne gelmesi gereken yer tutucunun kenarı değil, **merceğin ön yüzü**. Sonra tabanı masaya bantla.

Kart ölçüsü (≈27 × 40,5 mm) sıkı geçmeye dayanmıyor; birkaç milimetre fark sorun olmaz. Denetim sonucu: [check.json](check.json) (kapalı gövde, dilimleyici uyarısı yok, 25 g kart önde asılıyken ağırlık merkezi tabanın içinde). Kart ağırlığı varsayımdır.

Üretici: [deney_a_masa.py](../../scripts/tubitak/deney_a_masa.py) `tutucu`, çizim [kamera_tutucu.scad](kamera_tutucu.scad).
