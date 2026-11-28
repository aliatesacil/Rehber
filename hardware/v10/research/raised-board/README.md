# İnce pil ve yükseltilmiş PCB seçeneği

**Sonuç:** Üç yeni katalog adayı incelendi; hiçbiri aktif pilin yerine alınmadı. Pili ve modemi yükseltilmiş kartın altında yan yana tutmak, üst yüzde alan açabilir. Ancak iki kutunun sığması kamera, hoparlör, anten, bağlantılar ve bütün devrenin sığdığını göstermez.

[Karşılaştırma çizimi](comparison.png) · [Hesap](screen.json) · [Bağımsız kontrol](check.json) · [Kaynaklar](sources.json) · [Katman senaryoları](vertical-scenarios.csv) · [XY karşılaştırması](pair-screens.csv)

## Yeni hücre adayları

| Kesin katalog satırı | Nominal hücre (kalınlık × en × boy) | Katalog C hesabı | Nominal enerji | Mevcut adaya göre |
|---|---:|---:|---:|---:|
| Padre PD402035H20, 180 mAh / 20C | 4,0 × 20 × 35 mm | 3,6 A | 0,666 Wh | −%35,1 |
| BIHUADE Liter-4125035, 250 mAh / 20C | 4,1 × 25 × 35 mm | 5,0 A | 0,925 Wh | −%9,8 |
| BIHUADE Liter-4124042, 320 mAh / 20C | 4,1 × 24 × 42 mm | 6,4 A | 1,184 Wh | +%15,4 |

[Padre üretici tablosu](https://www.pdbattery.com/high-rate-rc-lipo-battery-cell-list.html) 48. satırda 180 mAh varyantını; başlıkta kalınlık ±0,20, en/boy ±0,50 mm toleransını verir. [BIHUADE üretici tablosu](https://www.akkus-battery.com/index.php?c=category&id=10) diğer iki varyantı listeler; bunların kesin paket toleransı elde edilmedi. Kodlardan boyut türetilmedi.

Karşılaştırma tabanı mevcut 270 mAh × 3,8 V = 1,026 Wh katalog değeridir. Enerji oranı çalışma süresi oranı değildir: gerilim eğrileri, yük, dönüşüm verimi ve şarj sınırı değişebilir. Üç aday da önceki **3,244 A ölçülmemiş tasarım senaryosunun** katalog akım hesabını geçer; bu, gerilim çökmesi veya korumalı paketin akım yeterliliği onayı değildir. Şarj ayarları değiştirilmedi.

## Dikey sınır

1 mm taban, 1 mm kapak, 0,6 mm PCB ve üç ayrı 0,2 mm boşluk varsayımı korunur. Kartın üstünde mevcut düğmeler için ayrılan 1,9 mm kalırsa:

- Kartın alt düzlemi en fazla **6,15 mm** olabilir.
- Kart altındaki bütün pil paketi en fazla **4,75 mm** olabilir.
- 4,1 mm nominal hücre için tolerans, yalıtım, koruma/NTC ve şişme dahil kalan toplam yükseklik payı **0,65 mm** olur. Bu payın yeterli olduğu kanıtlanmadı.

Üç hücre için toplam 0 / 0,3 / 0,7 mm ek paket payı ve dört üst parça yüksekliği tarandı: **36 senaryo**. Bu paylar alternatif hesap varsayımlarıdır; üretici paket garantisi değildir. Padre hücre toleransı ek payın bir kısmını zaten tüketir.

[Quectel V1.1](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf), basılı sayfa 56 / PDF sayfa 57, EG800Q gövdesini **17,7 ±0,2 × 15,8 ±0,2 × 2,4 ±0,2 mm** verir; çizim görüntüden okundu. Bu nedenle modem üst yüzdeyken 2,6 mm azami gövde + varsayılan 0,15 mm lehim = **2,75 mm** tahsis kullanılır. Bu durumda altındaki pil paketi için yalnız **3,90 mm** kalır; üç aday da nominal kalınlıkta bile geçmez. Nominal 2,55 mm tahsis ayrı duyarlılık satırları olarak tutulur, azami ölçü yerine kullanılmaz.

## Yan yana sınır ve montaj boşluğu

45 × 39 mm iyimser kasa iç dikdörtgeni ve 43 × 37 mm mevcut PCB çevre dikdörtgeni ayrı incelendi. İkinci dikdörtgen mevcut L-kartın kesintisini içermez; ilkinde köşe yuvarlamaları, tutucular ve başka parçalar yoktur. İkisi de yalnız üst sınırdır.

Hücre nominal ölçüsü ve her XY ekseninde toplam +1 mm paket senaryosu; nominal modem, azami modem, önceki kamera güç grupları KiCad courtyard ve azami gövdeye 3 mm montaj payı eklenmiş kutu karşılaştırıldı. **48 durum / 384 yön-ayırma denemesi**. Yalnız 0/90° yönler ve 0,2 mm iki kutu aralığı kullanılır; bütün olası eğik yerleşimler hakkında sonuç çıkarılmaz.

- **180 mAh:** +1 mm paket ve modemin azami montaj kutusu 45 × 39 mm dikdörtgende birlikte bulunabilir; 43 × 37 mm kart dikdörtgeninde bulunamaz. Bu, yeni kart dış sınırı gerektirir. Yaklaşık %35 nominal enerji kaybı nedeniyle otomatik seçim yapılmadı.
- **250 mAh:** +1 mm paket ve modem gövdesi birlikte bulunabilir; modem montaj kutusu korununca bulunamaz. Bu aday bütünüyle elenmiş sayılmaz: aşağıdaki montaj sırasının uygulanabilirliği çözülecek.
- **320 mAh:** +1 mm paket, azami modem gövdesiyle bile 45 × 39 mm dikdörtgende yan yana bulunamaz. Aynı alt düzlem önerisi bu modelde elenir.

Quectel basılı sayfa 58, anakart bileşenlerine 3 mm boşluğu lehimleme ve bakım için ister. Bu ifade çıkarılabilir pil için ayrıca yazılmış değildir. Bu çalışmada pili de bu boşluğun dışında tutmak **muhafazakâr bir varsayımdır**. PCB lehimlendikten sonra takılan ve modeme müdahale öncesinde çıkarılan bir pil/tutucu bu ilişkiyi değiştirebilir; tutucu, kablo, erişim ve ısı doğrulanmadan montaj payı geri alınmadı. Soldered PCB parçaları için boşluk korunmalıdır.

## Önceki 229/25 yerleşiminde bulunan tolerans açığı

Önceki 229/25 incelemesindeki U601 courtyard sınırları KiCad yerleşim kaydında **23,75 × 21,85 mm**. Azami 17,9 × 16,0 mm gövde etrafında her yönde 3 mm için **23,90 × 22,00 mm** gerekir. Tam boy farkı her eksende **0,15 mm**, merkez korunursa her kenarda 0,075 mm'dir. Bu alanın büyütülmesi gerektiği saptandı; önceki 229/25 sonucu bu yeni koşulu denetlememiştir. Merkezi korunmuş yeni alan `[21,90; −0,90; 45,80; 21,10]` mm olur. Kamera güç grupları incelemesinde **L3, R403, R404 ve R405** montaj kutularıyla kesişir; bunlar bakır kısa devresi değil montaj alanı çakışmalarıdır. L3 için Y çakışması 0,008 mm, üç direnç için 0,044 mm'dir. Ana elektrik PCB'si ve mevcut inceleme dosyası burada değiştirilmedi.

## Sonraki uygulama

[Modem toleranslı sonraki incelemede](../modem-tolerance/README.md) U601 montaj alanı düzeltildi ve dört çakışma giderildi; sonuç 226/28 oldu. Bu karşılaştırma eski 229/25 konumlarını tarihsel referans olarak korur. Yükseltilmiş mimari için 250 mAh hücrede çıkarılabilir pil/tutucu ve montaj sırası incelenebilir. Kamera için kart açıklığı ve FPC bükümü, hoparlör, tüm parça yükseklikleri, düğme basıcıları, motor kabloları ve şarj temasları yeniden yerleşmelidir. **Mevcut kasa veya eski mekanik kontrol bu mimariyi doğrulamaz.** Yeni KiCad kartı sığıyor gibi gösterilmedi; güncel devre incelemesi bağlantılı modem toleransı çalışmasıdır.

Kontrol: 36 dikey durum bağımsız Decimal hesabıyla, 48 XY durumu ayrı analitik ayırma koşuluyla denetlendi; kaynak dosya SHA256'ları ve ana PCB'nin değişmediği kontrol edildi. Fiziksel sığma, ağırlık, pil ömrü ve üretim onayı yoktur.

```sh
python3 scripts/hardware/screen_v11_raised_board.py
python3 scripts/hardware/check_v11_raised_board.py
python3 scripts/hardware/preview_v11_raised_board.py
```
