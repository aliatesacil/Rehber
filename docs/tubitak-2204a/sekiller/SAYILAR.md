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
- Kesik yazıdaki 115 hata: 64 ipucu yok, 51 yanlış yön (İki yan (uzaklaş) karesinde "Sol kesik" 44; İki yan (uzaklaş) karesinde "Sağ kesik" 7)

### Kadraj koçu yeniden üretim (tohum [22])

- Kesik yazıda doğru yön: 1450/1500 = %96,7; tam kadrajda gereksiz ipucu 0/300; yaklaş 32/300

## Modelsiz yolda ikinci OCR okuması (asıl ölçümden sonra; her tohum bir kez, o günkü donmuş kodla)

- Tohum 43 (2.400 görüntü): tek okumanın 9 yanlış değerinden 1 tanesi denetimi geçti; söylenmeyen doğru değer 48/3.556 = %1,35
- Tohum 45 (2.400 görüntü): tek okumanın 13 yanlış değerinden 0 tanesi denetimi geçti; söylenmeyen doğru değer 68/3.541 = %1,92
- Tohum 47 (2.400 görüntü): tek okumanın 8 yanlış değerinden 1 tanesi denetimi geçti; söylenmeyen doğru değer 29/3.545 = %0,82
- Tohum 48 (2.400 görüntü): tek okumanın 6 yanlış değerinden 2 tanesi denetimi geçti; söylenmeyen doğru değer 52/3.546 = %1,47
- Tohum 49 (2.400 görüntü): tek okumanın 9 yanlış değerinden 7 tanesi denetimi geçti; söylenmeyen doğru değer 53/3.549 = %1,49
- Tohum 50 (2.400 görüntü): tek okumanın 3 yanlış değerinden 0 tanesi denetimi geçti; söylenmeyen doğru değer 52/3.552 = %1,46
- Hepsi birlikte (6 tohum; kod tohumlar arasında değişti): 11/48 yanlış geçti; söylenmeyen doğru değer 302/21.289 = %1,42
- Aynı koşularda görsel modelli (benzetilmiş) çift okuyucu: 5/216.000 yanlış geçti; doğru söylenen %98,9

## Kelime kutusu yokken "yaklaş" kuralı (asıl ölçümden sonra; görülmemiş tohum 44, aynı kareler)

- Kuralsız: yaklaş 35/300 = %11,7; yazısız karede yanlış yaklaş 1/300; kesik yazıda doğru yön 1447/1500 = %96,5
- Kurallı: yaklaş 256/300 = %85,3; yazısız karede yanlış yaklaş 7/300; kesik yazıda doğru yön 1447/1500 = %96,5

## Konfor modeli (45 yetişkin bileği)

- Bedenle eşleşmiş: 45/45 ≤ 4,3 kPa; en kötü 4,22 kPa; en iyi 2,26 kPa
- Tek beden M: 20/45 ≤ 4,3 kPa; en kötü 10,20 kPa
- Tek beden başka seçilseydi eşik altında kalan: XS 5, S 14, M 20, L 20, XL 11 (/45)
- Duyarlılık, bedenle eşleşmiş: doku 25 kPa/mm ve kayış 1,5 N → 37/45 (en kötü 4,95 kPa); aynı doku, kayış 1,0 N → 45/45 (en kötü 3,78 kPa); doku 15 kPa/mm, sıkı kayış 3,0 N → 3/45 (en kötü 7,10 kPa)
- PoC v82 (70 × 63 × 33 mm, düz taban): kütle 120,0 g; tepe basınç (rahat) 5,72–5,89 kPa
- Normal v83 (41 × 47 mm, düz taban + PPG kubbesi): kütle 19,9 g; tepe basınç (rahat) 13,05–14,33 kPa
- v84 M (alt yüz R 44 mm): kütle 16,9 g; tepe basınç (rahat) 2,59–5,76 kPa

## Deney A'nın gücü (hesap; ölçüm değil)

- 270 fotoğraf, en çok 495 okuma: fark %80 olasılıkla ancak modelin yanlış oranı en az %1,83 ise gösterilir; 0 yanlışta üst sınır (3/n) %0,61
- 180 fotoğraf, en çok 330 okuma: fark %80 olasılıkla ancak modelin yanlış oranı en az %2,74 ise gösterilir; 0 yanlışta üst sınır (3/n) %0,91
- 120 fotoğraf, en çok 220 okuma: fark %80 olasılıkla ancak modelin yanlış oranı en az %4,10 ise gösterilir; 0 yanlışta üst sınır (3/n) %1,36
