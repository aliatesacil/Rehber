# Rapor sayıları (otomatik üretildi — `scripts/tubitak/rapor_sekilleri.py`)

Bu dosyadaki sayılar ölçüm JSON dosyalarından hesaplanır. Rapordaki sayılar bununla aynı olmalıdır.

## Çift okuyucu (görülmemiş tohumlar [6, 7, 8])

- Sese ulaşan yanlış: 10/67500 = %0,0148; %95 CP üst %0,0272 → bağımsızlıkla ≥ 3.671×
- Doğru söylenen: 19935/20250 = %98,4
- Doz: yanlış sese 5/22500; doğru söylenen %98,6; yalnız OCR yanlış 12/2231 (%0,54), değer çıkarma 2231/2250
- SKT: yanlış sese 1/33750; doğru söylenen %98,3; yalnız OCR yanlış 8/3325 (%0,24), değer çıkarma 3325/3375
- Fiyat: yanlış sese 4/11250; doğru söylenen %98,6; yalnız OCR yanlış 12/1120 (%1,07), değer çıkarma 1120/1125
- Küme (etiket alanı) düzeyi: sızan alan 4/6750 (alan başına sızma 1, 2, 3, 4 / 10 deneme); önyükleme %97,5 üst sınırı %0,0326 → ≥ 3.068×; tutucu küme sınırı (alan CP üst × en büyük alan içi oran) → ≥ 1.648×; en tutucu (sızan alanda her deneme sızar) → ≥ 659×

### Yeniden üretim (tohum [21])

- Sese ulaşan yanlış: 0/22500; doğru söylenen 6675/6750 = %98,9
- Doz yalnız OCR yanlış: 1/745
- SKT yalnız OCR yanlış: 2/1111
- Fiyat yalnız OCR yanlış: 3/375

## Duyarlılık analizi (çift okuyucu)

- Ölçülen bağımsız bileşen p = 10/67500 = %0,0148

| e (model hata) | Alan | OCR hata o | Risk tek okuyucu | Risk çift (en kötü) | Azalma (nokta) | Azalma (o %95 üst sınırla) |
|---|---|---|---|---|---|---|
| %5,0 | Doz | 12/2231 = %0,54 (üst %0,94) | %5,0 | %0,539 | 9× | 5× |
| %5,0 | SKT | 8/3325 = %0,24 (üst %0,47) | %5,0 | %0,241 | 21× | 11× |
| %5,0 | Fiyat | 12/1120 = %1,07 (üst %1,86) | %5,0 | %1,072 | 5× | 3× |
| %22,2 | Doz | 12/2231 = %0,54 (üst %0,94) | %22,2 | %0,541 | 41× | 24× |
| %22,2 | SKT | 8/3325 = %0,24 (üst %0,47) | %22,2 | %0,244 | 91× | 47× |
| %22,2 | Fiyat | 12/1120 = %1,07 (üst %1,86) | %22,2 | %1,075 | 21× | 12× |
| %34,6 | Doz | 12/2231 = %0,54 (üst %0,94) | %34,6 | %0,543 | 64× | 37× |
| %34,6 | SKT | 8/3325 = %0,24 (üst %0,47) | %34,6 | %0,246 | 141× | 72× |
| %34,6 | Fiyat | 12/1120 = %1,07 (üst %1,86) | %34,6 | %1,077 | 32× | 19× |

## Görüntü zorluğuna göre çift okuyucu

| Düzey | Doğru söylenen | Wilson %95 GA | Sese ulaşan yanlış |
|---|---|---|---|
| Temiz | 6684/6750 = %99,0 | %98,8–99,2 | 0/22500 |
| Orta | 6705/6750 = %99,3 | %99,1–99,5 | 0/22500 |
| Zor | 6546/6750 = %97,0 | %96,5–97,4 | 10/22500 |

## Kadraj koçu (tohum 12, 13)

- Kesik yazıda doğru yön: 2885/3000 = %96,2 (Wilson %95 GA %95,4–96,8)
- Tam kadrajda gereksiz ipucu: 0/600 (Wilson %95 üst sınır %0,64)
- Sol kesik: 599/600 = %99,8
- Sağ kesik: 572/600 = %95,3
- Üst kesik: 580/600 = %96,7
- Alt kesik: 600/600 = %100,0
- İki yan (uzaklaş): 534/600 = %89,0
- Çok küçük (yaklaş): 83/600 = %13,8
- Tam kadraj (ipucu yok): 600/600 = %100,0

### Kadraj koçu yeniden üretim (tohum [22])

- Kesik yazıda doğru yön: 1450/1500 = %96,7; tam kadrajda gereksiz ipucu 0/300; yaklaş 32/300

## Konfor modeli (45 yetişkin bileği)

- Bedenle eşleşmiş: 45/45 ≤ 4,3 kPa; en kötü 4,27 kPa; en iyi 2,28 kPa
- Tek beden M: 20/45 ≤ 4,3 kPa; en kötü 10,20 kPa
- PoC v82 (70 × 63 × 33 mm, düz taban): kütle 120,0 g; tepe basınç (rahat) 5,72–5,89 kPa
- Normal v83 (41 × 47 mm, düz taban + PPG kubbesi): kütle 19,9 g; tepe basınç (rahat) 13,61–14,96 kPa
- v84 M (alt yüz R 44 mm): kütle 16,8 g; tepe basınç (rahat) 2,60–5,84 kPa
