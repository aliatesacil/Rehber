# Deney C parçaları: düz tabanlı maket, bilek fantomları, yük diskleri

22 Aralık 2026 · **Çizildi ve dilimlendi; basılmadı, hiçbir basınç ölçülmedi.** Protokol: [DENEY_PROTOKOLLERI.md](../../docs/tubitak-2204a/DENEY_PROTOKOLLERI.md), bölüm C.

![Düz maket, fantom çekirdeği ve yük diski; baskı yönünde](preview/parcalar.png)

## Ne basılacak

Hepsi PETG, [REHBER-PETG-0.4mm.ini](../v82-poc-dilimlenmis/REHBER-PETG-0.4mm.ini), desteksiz, dosyadaki yönde. Süre ve kütle dilimleyicinin hesabıdır.

| Dosya | İş | Doluluk | Kütle | Süre |
|---|---|---|---|---|
| [stl/duz-maket.stl](stl/duz-maket.stl) | Karşılaştırma gövdesi: eski v83'ün düz tabanı, nabız kubbesi ve kayış kulakları | %63,5 | 16,73 g | 1 sa 44 dk |
| [stl/fantom-F_P50.stl](stl/fantom-F_P50.stl) | Bilek çekirdeği, çevre 154 mm (v84 bedeni S) | %15 | 42,84 g | 2 sa 54 dk |
| [stl/fantom-M_P50.stl](stl/fantom-M_P50.stl) | Bilek çekirdeği, çevre 176 mm (v84 bedeni M) | %15 | 56,31 g | 3 sa 43 dk |
| [stl/fantom-M_P95.stl](stl/fantom-M_P95.stl) | Bilek çekirdeği, çevre 191 mm (v84 bedeni L) | %15 | 65,67 g | 4 sa 21 dk |
| [stl/yuk-diski-10.stl](stl/yuk-diski-10.stl) | Algılayıcı kalibrasyonu, Ø10 mm basan yüz | %40 | 7,40 g | 46 dk |
| [stl/yuk-diski-20.stl](stl/yuk-diski-20.stl) | Fantom sertliği, Ø20 mm basan yüz | %40 | 7,11 g | 42 dk |

v84 maketleri ayrı klasörde: [S](../v84-hissedilmez/stl/S/maket.stl) (%77,3), [M](../v84-hissedilmez/stl/maket.stl) (%80,4), [L](../v84-hissedilmez/stl/L/maket.stl) (%83,5).

**Zaman azsa** (yol haritasındaki küçük sürüm, tek fantom): `duz-maket`, `fantom-M_P50`, iki yük diski ve v84'ün M maketi. Toplam ≈8 sa 41 dk baskı.

## Sıra

1. Yumuşak katmanı **yapıştırmadan önce dene:** düz bir parçasına Ø20 mm diskle 200 g koy. Model 15 kPa/mm varsayar; bu sertlikte ≈0,42 mm çöker. Çok daha az çöküyorsa malzeme fazla serttir.
2. Uygunsa 5 mm katmanı çekirdeğin ortadaki 80 mm'sine sar. İki uçta 15'er mm çıplak kalır ve desteğe oturur; alttaki düzlük yuvarlanmayı önler. Kayış ve ağırlıklar iki desteğin arasında serbest sarkmalı.
3. Kulakların Ø1,15 mm pim deliklerini gerekirse elle, ince matkapla aç.
4. Maketleri tart. Fark ±0,3 g'ı geçerse dolulukla ya da küçük ağırlıkla eşitle.
5. İki maketin de alt yüzünü 400–600 kum zımparala: v84'te katman çizgileri, düz makette kubbenin 0,2 mm'lik basamakları vardır.

**Katman sertliği neden önemli?** Modele göre tepe basınç (rahat kayış, kPa):

| Katman | F_P50: S / düz | M_P50: M / düz | M_P95: L / düz |
|---|---|---|---|
| 15 kPa/mm (varsayım) | 3,14 / 14,02 | 2,59 / 13,43 | 2,79 / 13,05 |
| 40 kPa/mm | 4,70 / 25,22 | 3,75 / 24,01 | 4,31 / 22,99 |
| 100 kPa/mm | 7,13 / 35,66 | 5,65 / 33,29 | 6,36 / 31,75 |

Sert katmanda v84 de 4,3 kPa'yı aşar; o zaman deney tasarımı değil köpüğü ölçmüş olur. Ölçtüğün sertlikle tahmini yenile:

```sh
.tools/placement-python/bin/python scripts/mechanical/deney_c_parcalari.py --model 40
```

## Denetim ([check.json](check.json))

- Altı dosya da kapalı gövde; dilimleyici hiçbirinde uyarı vermedi.
- Düz maketin kütlesi S, M, L maketlerinden en çok 0,22 g farklı (sınır 0,3 g).
- Düz maket basınç modelinde v83 ile %1'in altında farkla aynı sonucu veriyor. Kalan fark, makette kapalı olan vida ve şarj pimi deliklerinden.
- Çekirdeğe eşit kalınlıkta 5 mm katman sarılınca dış yüz, modeldeki bilek elipsinden en çok 0,001 mm sapıyor (çizimde; elle sarmanın hatası bunun çok üstünde olur).

**Bu denetim bir hatayı da ortaya çıkardı:** basınç modeli v83'ün nabız penceresini boş delik sayıyordu ve düz tabanın tepe basıncı ≈%4 yüksek çıkıyordu. 13,6–15,0 yerine 13,1–14,3 kPa oldu; v84'ün sayıları değişmedi.

Sınırlar: Gerçek bilekte kemik ve kiriş vardır, fantomda yoktur. Fantomun yumuşak katmanı da modelin yay varsayımı da bileğin kendisi değildir.

Üretici: [deney_c_parcalari.py](../../scripts/mechanical/deney_c_parcalari.py), çizim [deney_c.scad](deney_c.scad), test [deney_c_parts_test.py](../../tests/placement/deney_c_parts_test.py).
