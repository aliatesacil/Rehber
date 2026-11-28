# v78 — Kablo yolları düzeltilmiş PoC kasası

> **Yeni sürüm: [v79](../v79-poc-servo-devre/README.md).** v79 servo kablosunun çıktığı ucu, servo yüksekliğini, küçük devrelerin yerini, tuş başlıklarını ve anahtar yarığını düzeltiyor. Ayrıca bu sürümün `poc78-build-plate.stl` dosyasında **taban yok**; tek tek STL'ler tam.

Tarih: 14 Kasım 2026. Önceki: [v77](../v77-poc-duzeltme/README.md) (değiştirilmedi). CAD: [poc78.scad](poc78.scad).
- Kontroller: [check_poc78.py](../../scripts/mechanical/check_poc78.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc78.py](../../scripts/mechanical/print_check_poc78.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v78, kablo kanalları (kırmızı)](preview/4-wires.png)

**İstek:** Kalan hataları dışarıdan bir inceleme beklemeden bulup düzeltmek.

**Basılan parçalar v77 ile birebir aynı.** v77'nin STL'leri ile v78'inkiler geometrik olarak karşılaştırıldı: hacim, üçgen sayısı ve köşe noktaları aynı. v77'yi bastıysanız yeniden basmanız gerekmiyor. Değişen, kabloların kasanın içinden nereden geçeceği ve 2 × 6 konnektörün yeri.

## Bulunan hatalar

Önceki kontroller her kablo kanalının boş olduğuna bakıyordu, ama kanalların birbirine bağlanıp bağlanmadığına bakmıyordu. v78'de buna da bakan bir kontrol eklendi. Kanallar bir ağ oluşturmalı ve kablosu olan her parça bir kanala değmeli. Aynı hesap v77'nin ölçülerine uygulandı ve 1, 3 ve 4. hataları buldu. 2. hata, kanalların çevresine elle bakılırken bulundu:

| # | Sorun (v77) | Düzeltme (v78) |
|---|---|---|
| 1 | **Servo kablosu bir yere varmıyordu.** Kanalı, servo yuvasının arkasından çıkıp ara rafın önünde bitiyordu; başka hiçbir kanala bağlı değildi. Rafın üstünden geçilemiyor: ADS1115 ve PAM8403 rafı GPS rafının 0,5 mm altına kadar dolduruyor. Altından da geçilemiyor: TP4056 ile MPU6050 arasında 0,3 mm var | Yeni kanal: ara rafın ön kenarı boyunca, MPU6050'nin üstünden sağa, kartın önündeki dikey kanala |
| 2 | **Hoparlör kablosunun yolu 0,8 mm'ydi.** Hoparlörden amfiye giden tek yol, GPS rafının ortadaki ayağı ile 2 × 6 konnektör arasından geçiyordu | Konnektör 0,7 mm sağa alındı; yol 1,4 mm oldu ve modele kanal olarak eklendi |
| 3 | Kartın altındaki kanal, bölmeye inen kanaldan modelde 0,6 mm ayrıydı. Arası boştu; yalnız modelde birleşik değildi | Kanal uzatıldı |
| 4 | Tuşların lehimleri, aşağı inen kanaldan 1,65 mm uzaktaydı | Tuş plakasının altında, lehimlerden kanala giden kısa bir kanal eklendi |

Montaj adımları da buna göre değişti (Excel'in Montaj sayfası):
- **Montaj 6:** Konnektörü GPS rafının ortadaki ayağının ≈1,5 mm sağına koyun.
- **Montaj 7:** Hoparlör kablosu ADS1115'in arkasından geçer, sonra ADS1115 ile konnektörün arasından amfiye gider.
- **Montaj 8:** Servo kablosu ara rafın önünden sağa gider, kartın önündeki kanaldan aşağı iner.

Belge düzeltmeleri:
- `poc78.scad` başındaki eskimiş açıklamalar düzeltildi: başlık "kulakları" yerine flanş, anahtarın dik durması, pertinakstaki LR9102 yerine TPS7333.
- Malzeme listesi belgesindeki toplamlar tablosu v76'dan kalmıştı (3.168 TL). Excel'deki değerlerle eşitlendi: **cihaz 3.174 TL**, her şey dahil 6.588 TL. Cihaz maliyeti 3.000 TL'lik bütçe sınırını 174 TL aşıyor; bu v76'da da böyleydi.

Devre yeniden gözden geçirildi; yeni bir hata bulunmadı.

## Kontroller: 85/85 temiz

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanallarının boşluğu | 18/18 |
| Montaj sırası | 17/17 |
| Sökme | 8/8 |
| Destekler | 13/13 |
| Baskı toleransı: 0,3 mm büyütülen 16 parça | 16/16 |
| **Kablo ağı (yeni):** kanallar tek ağ; hoparlör–amfi bağlantısı ayrı | bağlı |
| **Her kablolu parça bir kanala değiyor (yeni)**, en fazla 0,6 mm | 12/12 |
| Kamera kablosu | 7,2 mm artıyor (v77 ile aynı) |
| Baskı: desteksiz basılabilir | 9/9 parça, ≈52 g PETG |

ADS1115, TP4056 ve pertinaks gibi alt kattaki modüller birbirine doğrudan, yan yana kablolanıyor. Bunlar ayrı kanal olarak modellenmedi.

## Basılacaklar

[stl/](stl/) klasöründe: `poc78-*.stl`, hepsi tek tablada `poc78-build-plate.stl`. Adetler ve baskı ayarları v77 ile aynı. Baskı ayarları: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

## Sınırlar

v77'deki sınırlar aynen geçerli:
- **Fiziksel deneme yapılmadı.**
- Kamera kablosunun boyu, soketin yeri, IC206'nın ayak yönü ve modül ölçüleri tahmin. Parçalar gelince ölçülüp kontroller yeniden çalıştırılmalı.
- Kablo kanalları "bu boşlukta kablo geçebilir" demek. Kablo kalınlığı ve demetin kaç tel olduğu modellenmedi. En dar kanal 1,4 mm genişliğinde (hoparlörün iki teli) ve 1,7 mm yüksekliğinde (tuşlar).
