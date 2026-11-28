# Birleşik küçük parça incelemesi

**47 × 41 × 9,85 mm**, kordon dahil **60 g** hedefi için mevcut küçük parça seçenekleri tek KiCad inceleme kartında birleştirildi. Aktif devre ve firmware değiştirilmedi; tam sığma hâlâ sağlanmadı.

- [Birleşik KiCad PCB](joint-placement/joint-xy-review.kicad_pcb)
- [İki yüzün alan haritası](joint-placement/preview.png)
- [Bağımsız KiCad tekrar okuma kontrolü](joint-placement/readback-check.json)
- [Alan karşılaştırması ve kaynak hash'leri](comparison.json)

## Birleştirilen değişiklikler

Önceki 63 Panasonic ERJ1RH direnç, üç MHF4 RF soketi ve küçük eSIM alan kutusuna dört **TXU0104DTRR** kamera çeviricisi ile iki padli **J1** eklendi. U704–U707 için [DTR referans ayak izi](../txu-dtr-candidate/README.md) kullanıldı; 1,8/3,3 V alanları, OE ve bütün 48 numaralı pinin ağları korundu. Her çipte ayrıca 12 numarasız pasta açıklığı bulunur. Bu, üretici CAD'iyle uzlaştırılmamış referans land çizimidir; montaj onayı değildir.

[J1 şarj temasları](../charge-contacts/README.md) gerçek CHARGE_5V/GND ağlarıyla alt yüzde yer alır. Pasta yoktur. 7 × 4 mm kutu yalnız temas tahsisidir: PCB'yi üstten tutacak parça, sızdırmaz geçiş, ters takma önleme ve giriş koruması için gereken alan henüz dahil değildir.

J2, J701 ve U604 için eski elektrik footprint'leri kart dışında korunur; içeride yalnız BM25, FH34SRJ ve küçük WLCSP eSIM aday kutuları vardır. Kamera soketinin güncel resmi çizimi bu turda HTTP403 verdi ve tarayıcıda görüntülenemedi. M0031 şeridinin eşleşmesi, çıkış yönü ve boyu doğrulanmadı; yeni bir kamera soketi seçilmiş sayılmaz.

## Sonuç

| İnceleme | Gerçek footprint içeride / dışarıda | Modelde alan açığı |
|---|---:|---:|
| Önceki küçük eSIM seçeneği | 176 / 77 | 35,7012 mm² |
| DTR + gerçek J1 ile birleşik seçenek | 175 / 79 | 32,2640 mm² |

Toplam 254 footprint vardır: aktif kartın 252 referansı korunur, J1/J202 eklenir. Dört DTR'nin montaj kutuları, algoritmanın 0,004 mm ek payıyla birlikte **7,4812 mm²** azaltır. Gerçek J1 aynı hesapta **4,044016 mm²** ekler; net fark **3,437184 mm²** olur. Bu fark 6,8 mm² nominal çip gövdesi tasarrufundan farklıdır; kullanılan ölçüt montaj kutusudur.

80 deterministik yerleştirme sırası denendi. Alan küçülmesine rağmen bulunan yerleşimde dışarıda kalan parça sayısı arttı. Bir yeni footprint eklenmesi ve dikdörtgenlerin parçalı boşluklara farklı oturması sonucu etkiler; alan farkı daha iyi yerleşim garantisi değildir. Pahların tüm alanı geri verilse bile bu modelde 20,2640 mm² açık kalır. Bu hesap fiziksel imkânsızlık kanıtı değildir.

Kontrolde bütün pin-net eşleşmeleri, 841 padin sınır kutusu köşeleri, DTR numaralı/pasta pad ayrımı, J1'in alt yüzü/pasta yokluğu, üç karşı yüz RF yasağı ve bütün parça referansları denetlendi. Yerleşim kutuları arasında çakışma bulunmadı. Dört DTR ve J1 içerideki aday konumlardadır. Sabit modüllerin önceki montaj sınırı taşmaları korunur.

**Yükseklik, kamera/pil FPC yolları, üst şarj tutucusu, antenler, bypass yakınlığı, yüksek akım ve sinyal yolları tamamlanmadı.** İnceleme kartının eski yolları kaldırıldı; yeni yollar çizilmedi. Hiçbir parçanın elektrik işlevi yalnız sığdırmak için kaldırılmadı. Firmware değişmedi; fiziksel çalışma, pil ömrü veya ölçülmüş ağırlık doğrulaması yoktur.

## Yeniden üretme

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --compact-camera-charge --trials 80
python3 scripts/hardware/check_v11_joint.py --compact-camera-charge
python3 scripts/hardware/preview_v11_joint.py --compact-camera-charge
python3 scripts/hardware/summarize_v11_combined.py
```

SVG kaynak çıktıdır; PNG önizleme SVG'den rasterleştirilir. Önceki küçük eSIM/RF/direnç ve başlangıç modellerinin tekrar okuma kontrolleri de geçti. Bu kontroller üretim DRC'si veya kasa uyumu testinin yerine geçmez.
