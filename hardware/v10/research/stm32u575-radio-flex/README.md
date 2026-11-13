# 33 parçalı radyo/GNSS grubunu da taşıyan tam yerleşim araması

Hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. [Yeni araştırma görseli](preview/full248-hint.png), [tam denetim](validation.json), [korunan güncel KiCad projesi](../stm32u575-neighbor-release/full-candidate/rehber-v11-u575-3v3.kicad_pro).

Önceki esnek grup hareketi 24 girdiye kadar çalışıyordu. İşlevsel pin ilişkilerinin bağımsız taraması radyo/GNSS grubunda **33 girdi**, MCU/besleme/reset grubunda 18 girdi buldu. 33 girdili grup esnek hareket için eleniyordu; parçalar modelden çıkarılmıyor, tekil ve rijit hareketler yine deneniyordu. Yeni sınır 40 olduğundan bu grup da esnek harekete uygundur. Grup hareketi öncesi/sonrası tam geometrik, kenar, yakınlık, boşluk ve zorunlu çakışmama koşulları denetlenir.

Bütün **193 girdi / 246 hareketli parça + 2 sabit ürün parçası = 248 parça** korunur. Başlangıç son adayın 26 çakışması / 24,637675 puanıdır. Aynı giriş ve seed 149 ile iki ayrı 120 saniyelik deney:

| Esnek grup sınırı | Çakışma / puan | Maliyet önbelleği denetimi | Esnek teklif / geçerli / kabul edilen |
|---|---:|---:|---:|
| 24 | 26 / 23,472545 | 211 | 559.064 / 50.972 / 10 |
| 40 | **25 / 22,399417** | 186 | 479.232 / 48.665 / 8 |

Sayaçlar tüm esnek hareketleri kapsar; kabul edilenlerin yalnız radyo grubuna ait olduğunu göstermez. Deneyler eşzamanlı duvar saati bütçesiyle çalıştı, yineleme sayıları farklıdır. Bu sabit yinelemeli deterministik nedensellik karşılaştırması değildir. Python ayrıca tüm 193 konumu ve çakışma maliyetini bağımsız denetledi; 66 pin yakınlığı, 7 elektriksel boşluk ve native pad/kenar sınırları geçti. C++ üç zorunlu çakışmama çiftini de korur.

**25 çakışmalı sonuç geçersizdir ve KiCad'a uygulanmadı.** Ön/arka yüz görseli ortak XY koordinatlarındadır, arka yüz aynalanmamıştır; yolları göstermez. Gerçek yerleşim ve bakır yolları tamamlanmış değildir.

Ayrı CP-SAT deneyleri **önceki 26 çakışmalı başlangıçtan** yapıldı; yeni 25 çakışmalı adaya ait değildir:

- 0 µm temas komşuluğu ve işlevsel/boşluk kapanışı: 9 geometrik komşu eklendi; 74 serbest/119 sabit girdi. `INFEASIBLE / 31,93 s`. Bu sabit komşu konumları korunarak çözüm yoktur; genel sığmazlık kanıtı değildir.
- 500 µm komşuluk ve kapanış: 67 geometrik komşu eklendi; 106 serbest/87 sabit girdi. `UNKNOWN / 90,02 s`; sonuç bulunamadı, sığmazlık kanıtı değildir.

Her iki dalda bütün 248 ürün parçası ve kurallar korunur. Çakışma uçları serbest kümededir; diğer sabit parçalar da engel olarak hesaba katılır.

KiCad devresi bu aşamada değiştirilmedi: önceki VDD11 adı düzeltmeli **248 parça / 799 bağlı pin–ağ / ERC 0 / DRC 262 / 499 açık bağlantı** adayı korunur. Küçük kondansatör CSV incelemesi ve önceki ESP32/Nordic/Android kaynak ve gerçek ikilileri de korunur. STM32 saat/VOS ayarı ve yeni ARM uygulaması, HDI üretici kabulü, tam yollar, montaj yüksekliği, kamera/FPC/anten uyumu, gerçek toplam ağırlık/pil ömrü ve Türkiye IMEI/eSIM/operatör kabulü açık. Numune üretimi/fiziksel test yapılmadı.
