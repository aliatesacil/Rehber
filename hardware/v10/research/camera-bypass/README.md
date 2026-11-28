# Kamera çeviricileri ve sekiz yakın bypass kondansatörü

Dört TXU0104 çeviricisi, kendi iki 100 nF kondansatörüyle birlikte taşınan gruplara dönüştürüldü. U704–U707 ile C710–C717 aynı kart yüzünde; ilgili besleme padlerinin merkezleri arasındaki uzaklık **1,153 mm**. Bu ölçü gerçek KiCad dosyasından bağımsız olarak tekrar okundu. Kondansatör ve pad boyutları küçültülmedi.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [Yakın görünüş](closeup.png) · [Bütün kart](joint-placement/preview.png) · [Sekiz bağlantı kontrolü](bypass-check.json).

[TI TXU0104 veri sayfası](https://www.ti.com/lit/ds/symlink/txu0104.pdf), SCES937B, §8.4.1, sayfa 26: iki besleme ucunda yakın bypass ve 0,1 µF önerilir. Üretici sayısal bir azami mesafe belirtmez. **1,2 mm bizim pad merkezi yerleşim hedefimizdir**, elektrik performansı garantisi değildir. Şekil 8-3’teki küçük kapasitörleri doğrudan kopyalamadık; mevcut 0402 ayak izlerini koruduk. Gerçek etkin kapasitans, toprak dönüşü, yol endüktansı ve dinamik çalışma henüz doğrulanmadı.

## Sonuç ve önceki çalışmayla fark

512 ana yerleşimde, her tam pasif dışı yerleşim sonrası serbest kalan 185 pasif birlikte dağıtıldı; sekiz bağlı bypass gruplarında kaldı. 300 numaralı aday seçildi: **233 gerçek footprint içeride / 21 dışarıda**. Dışarıda 18 gerekli pasif ve J2/J701/U604 için 3 eski footprint var; bu arayüzlerin yerine hâlâ yalnız aday alan kutuları kullanılıyor. [Eksik pasif listesi](remaining-passives.csv).

Önceki [238/16 serbest yerleşimde](../passive-pool/README.md) sekiz çevirici kondansatörü dışarıdaydı. Yeni sonucun parça sayısı daha düşük, fakat bu sekiz parçanın doğru entegreye yakınlığı artık korunuyor. İki çalışma farklı yerleşim koşullarına sahiptir; eski sayı tam veya işlevsel devre anlamına gelmez. R7/R8/R9 gibi güç devresi parçaları ve diğer eksikler tamamlanmadan bu yeni çalışma da işlevsel değildir.

## Kontroller ve sınır

254 footprint’in pad geometrisi ve pin/net eşleşmesi korundu. Yerleşmiş parçaların 957 padinin köşeleri gerçek kart sınırında; montaj kutuları çakışmıyor. 3 RF karşı yüz alanı, 3 servis deliği boşluğu, 5 üst yüz yükseklik kuralı ve 2 motor bölgesi korunur. Sekiz güç çifti doğru raya ve aynı yüze bağlıdır; U707’nin ters besleme yönü ayrıca denetlendi. 16 yüz/dönüş şablonu KiCad dönüşümleriyle hesaplandı. Görseller gerçek bakır poligonlarından üretildi ve incelendi; kesik çizgiler mesafe gösterir, bakır yol değildir.

Grupların dış kutusu 2,174 × 4,609 mm; her parçanın kendi montaj kutusu korunur. Kalan kamera bypassları, regülatör kondansatörleri, FFC, sinyal sonlandırma yakınlığı, ground dönüşü ve tam yönlendirme açık. OV3660 mekanik adayının aktif OV2640 besleme/firmware’iyle uyuşmazlığı sürer. Aktif elektrik PCB’si ve firmware değiştirilmedi; bu inceleme üretim kartı değildir. Gövde hedefi 47 × 41 × 9,85 mm ve toplam ağırlık hedefi 60 g olarak kalır, tam sığma/ağırlık/pil süresi kanıtlanmadı.

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_camera_cells.py
python3 scripts/hardware/pack_v11_joint.py --camera-bypass --trials 512
python3 scripts/hardware/check_v11_joint.py --camera-bypass
python3 scripts/hardware/check_v11_camera_cells.py
python3 scripts/hardware/preview_v11_joint.py --camera-bypass
python3 scripts/hardware/preview_v11_camera_cells.py
```

Proje ayarları ve footprint kütüphane tablosu passive-pool incelemesinden korunur. `cells.json` kaynak kartın SHA256 değerini içerir; şablonlar gerçek ayak izlerinden yeniden üretilir.
