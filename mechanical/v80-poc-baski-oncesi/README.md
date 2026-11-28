# v80 — Basım öncesi son denetim

> **Yeni sürüm: [v81](../v81-poc-baski-sonrasi/README.md).** Bu sürümün ince yer taraması, bazı katmanlarda tabanın dış duvarları gibi bütün konturları kaybediyordu; aşağıdaki "ince yer yok" sonucu bu yüzden eksik. Düzeltilmiş tarama v80'de basılamayacak ya da kırılabilecek yerler buldu: rafta 0,25 mm'lik ve pim deliklerinin çevresinde 0,15–0,45 mm'lik duvarlar, GPS rafında, tuş plakasında ve kapak dudağında ince şeritler, birbirine 0,33 mm yaklaşan iki direk. v81 bunları ve baskının parçalara yaptığı değişiklikleri (ilk katman, büzülme, köprü sarkması) düzeltiyor.

Tarih: 15 Kasım 2026. Önceki: [v79](../v79-poc-servo-devre/README.md) (değiştirilmedi). CAD: [poc80.scad](poc80.scad).
- Kontroller: [check_poc80.py](../../scripts/mechanical/check_poc80.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc80.py](../../scripts/mechanical/print_check_poc80.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v80, kapağın altı: iç dudak vida direklerinin çevresinden çentikli](preview/5-lid-underside.png)

**İstek:** Basmadan önce bütün hataların giderildiğinden emin olmak.

Tasarım v79 ile aynı; yalnız aşağıdaki hatalar düzeltildi. v79'a kadarki kontroller hep **modülleri** kasaya karşı sınıyordu. **Basılan parçaları birbirine karşı** sınayan bir kontrol yoktu: kapağı tabana, rafı direklere, başlıkları kapağa. Ayrıca baskı dosyalarında ince, basılamayacak yer ya da kopuk gövde aranmıyordu. v80'de bu kontroller eklendi ve şunları buldu:

| # | Sorun (v74–v79) | Düzeltme (v80) |
|---|---|---|
| 1 | **Kapak kapanmıyordu.** Kapağın altındaki 1,2 mm'lik iç dudak dört vida direğinin üstüne basıyordu (17,5 mm³ çakışma). Kapak kasanın 1,2 mm üstünde kalırdı. Bu, v74'ten beri böyleydi | Dudakta her direğin çevresinde bir çentik var; dudak direklerden, duvarlardan olduğu gibi 0,35 mm uzak |
| 2 | **Kapak dudağında basılamayacak iki şerit vardı.** Kartın üstündeki kesim dudağın dış kenarına 0,05 mm kala bitiyordu ve sağ duvar boyunca 0,05 mm'lik bir şerit bırakıyordu. Arka sağ direğin yanında da 0,4 mm'lik bir kama kalıyordu. Dilimleyici bunları atar ya da kötü basar | Kesim duvara ve direğe kadar uzatıldı |
| 3 | **Tambur mil yatağı tabana kaynaşmamıştı.** Yatak tabana yalnız değiyordu ve baskı dosyasında ayrı bir gövde olarak duruyordu. Dilimleyiciler bunu genellikle birleştirir, ama ağ hatası olarak da gösterebilir | Yatak tabana 0,01 mm gömüldü; taban tek gövde |
| 4 | **Raf pimleri deliklerine sıkı giriyordu.** 1,2 mm'lik pimlerle delikler arasında yalnız 0,2 mm vardı; basılan küçük delikler bu kadar daralır | Delikler 1,9 mm; pimlerin çevresinde 0,35 mm |

Montajda (Excel'in Montaj 12. adımı): kapağı önce vidasız yerine koyun. Kapak her kenarda kasaya boşluksuz oturmalı; oturmuyorsa vidaları sıkmayın, nedenine bakın.

## Kontroller: 101/101 temiz

v79'un bütün kontrolleri, artı yenileri:

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanalları, servo yüksekliği ±0,9 mm | 19/19 |
| Montaj sırası | 19/19 |
| Sökme | 8/8 |
| Destekler | 14/14 |
| Baskı toleransı: modüller 0,3 mm büyütülmüş | 19/19 |
| Kablo ağı ve her kablolu parçanın bir kanala değmesi | bağlı; 14/14 |
| **Yeni:** basılan parçalar birbirine karşı, iki kapakla da (yalnız temas, çakışma yok) | 2/2 |
| **Yeni:** basılan parça boşlukları 0,2 mm büyütülmüş: raf, GPS rafı, kapak dudağı, başlık gövdeleri, tambur mili | 5/5 |
| Kamera kablosu | 6,4 mm artıyor (v79 ile aynı) |
| Baskı: desteksiz basılabilir; **yeni:** 0,42 mm'den ince yer yok, her parça tek gövde | 9/9 parça + tabla, ≈53 g PETG |
| Yazılım testleri (yazılım değişmedi) | 248 senaryo / 2.394 kontrol ve 32 senaryo geçti |

İnce yer taraması her 0,2 mm'lik katmanda kesit alıyor. 0,4 mm'lik bir nozül çizgisinin dolduramayacağı yerleri arıyor. v79'un kapağında 2. hatadaki şeridi buldu; v80'de hiçbir parçada böyle yer yok.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc80-build-plate.stl` (198 × 189 mm).

| Dosya | Adet | v79'a göre |
|---|---|---|
| `poc80-base.stl` | 1 | Mil yatağı tabana kaynaştı |
| `poc80-lid-dev.stl`, `poc80-lid-closed.stl` | 1 + 1 | Dudakta direk çentikleri; şeritler yok |
| `poc80-shelf.stl` | 1 | Pim delikleri 1,9 mm |
| `poc80-deck.stl`, `poc80-keyplate.stl`, `poc80-hood.stl` (2), `poc80-drum.stl`, `poc80-caps.stl` | | Aynı |

Baskı ayarları: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

**Basmadan önce:**
1. Dosyaları dilimleyicide açın. Ağ hatası uyarısı çıkmamalı. Bu makinede dilimleyici yok; dilimlenmiş önizlemeye bir kez bakılmalı.
2. Önce yalnız tabanı basın. Nabız sensörünü, anahtarı, servoyu ve kartı yerine koyarak deneyin.
3. Kamera kablosunun yolunu 13 mm genişliğinde, 64 mm uzunluğunda bir kağıt şeritle deneyin.
4. Sonra geri kalanını basın. Kapağı vidasız oturtup deneyin.

## Sınırlar

Bu denetim tasarımdaki geometrik hataları arar. Parçaların gerçek ölçülerini bilemez:
- **Fiziksel deneme yapılmadı.**
- Tahmin olan ölçüler parçalar gelince ölçülüp `poc80.scad` başına yazılmalı, sonra iki kontrol yeniden çalıştırılmalı:
  - SG90 kablosunun hangi uçtan çıktığı ve servonun tabanından kolun üstüne yüksekliği.
  - IC206'nın kolu ve ayakları.
  - 470 µF kondansatörün ölçüsü.
  - Kamera kablosunun boyu ve genişliği; soketin yeri.
  - Kart yığını, MB lehimleri, GPS + anten, TP4056 ve ADS1115.
- OpenSCAD 2021'in yazdığı taban dosyasında 17 sıfır alanlı (çizgi) üçgen var. Bunlar CAD'in yüzeyleri bölerken bıraktığı izler: ağ kapalı ve tek gövde. Dilimleyiciler bunları yok sayar. Ama OpenSCAD tabanı yeniden içe aktaramıyor (öbür 8 parça aktarılabiliyor). Tek tabla dosyası bu yüzden doğrudan ağlar birleştirilerek üretiliyor.
- Baskı payları PETG ve 0,4 mm nozül için seçildi. Başka bir yazıcıda delikler ve boşluklar farklı çıkabilir. Önce tabanı basmak bunu da gösterir.
