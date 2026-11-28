# Kamera regülatörleri, çeviricileri ve SCCB kondansatörleri

Sekiz kamera entegresi, kendilerine ait **16 kondansatörle birlikte** yerleşir. U704–U707’nin önceki sekiz bypass grubu korundu; U701–U703 regülatörlerinin giriş/çıkış kondansatörleri ile U708 SCCB çeviricisinin iki kondansatörü gruplara eklendi. Mevcut ayak izleri küçültülmedi.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [Gerçek bakır yakın görünüşü](closeup.png) · [Tüm kart](joint-placement/preview.png) · [16 çiftin kontrolü](bypass-check.json) · [Önce/sonra tablosu](pair-comparison.csv).

| Grup | Kondansatörler | Yeni pad merkezleri arası mesafe | Seçilen geometrik hedef |
|---|---|---:|---:|
| U704–U707 TXU0104 | C710–C717 | 1,153 mm | ≤1,2 mm |
| U701 TPS7A2018 | C701/C702 | 1,271 mm | ≤1,35 mm |
| U702 TPS7A2028 | C704/C705 | 1,271 mm | ≤1,35 mm |
| U703 TPS7A2013 | C707/C708 | 1,271 mm | ≤1,35 mm |
| U708 TCA9406 | C718/C719 | 1,395 mm | ≤1,5 mm |

Bütün çiftler aynı kart yüzünde ve doğru besleme netindedir. Mesafeler KiCad padlerinden geri okundu; bakır yol uzunluğu değildir. Sayısal hedefler üretici sınırı değil, mevcut montaj boşluklarını koruyan tasarım seçimleridir. Önceki U702 kondansatörlerinin XY pad izdüşümü uzaklıkları 25,77 / 23,47 mm idi ve karşı yüzdeydiler. U701 ve U703 çiftlerinin izdüşümü mesafeleri 5,95–9,04 mm arasındaydı. C718/C719 önceki yerleşimde dışarıdaydı.

## Kaynak ve elektriksel kapsam

[TI TPS7A20](https://www.ti.com/lit/ds/symlink/tps7a20.pdf), SBVS338H §7.4.1, sayfa 31, giriş/çıkış kondansatörlerini entegreye yakın tutmayı ve ısı için bakır kullanımını önerir; DQN termal pedi altına termal via koyulmamasını belirtir. [TI TCA9406](https://www.ti.com/lit/ds/symlink/tca9406.pdf), SCPS221G §11.1, sayfa 23, iki besleme ve GND’ye yakın bypass ile kısa hatları önerir. Önceki [TXU0104 kaynağı](https://www.ti.com/lit/ds/symlink/txu0104.pdf), SCES937B §8.4.1, korunur.

Regülatör kapasitörleri nominal 2,2 µF/10 V X5R, diğer on kondansatör nominal 100 nF/10 V olarak kaldı. Kesin kapasitör kodu/etkin kapasite, ısı bakırı, toprak dönüşü, empedans ve kararlılık henüz doğrulanmadı. C703/C706/C709 FFC besleme bypassları bu gruplara dahil değildir; gerçek konnektör pinleri ve kablo henüz çözülmedi.

## Yerleşim sonucu ve sınırlar

32 yüz/dönüş şablonu gerçek KiCad dönüşümleriyle üretildi. 512 ana yerleşim tarandı; uygun adaylarda serbest kalan 177 pasif birlikte dağıtıldı. 381 numaralı aday seçildi: **229 gerçek footprint içeride / 25 dışarıda**. Dışarıda 22 gerekli pasif ve J2/J701/U604 için yalnız aday kutuyla temsil edilen 3 eski footprint var. [Eksik pasif listesi](remaining-passives.csv).

Önceki [233/21 kamera-bypass](../camera-bypass/README.md) çalışması altı regülatör kondansatörünün yakınlığını korumuyor ve iki SCCB kondansatörünü içeri yerleştirmiyordu. Ek koşullarla daha fazla parça dışarıda kaldı; iki sayı aynı şartların iyileştirmesi değildir. Yerleşim sayısı işlevsel devre veya tam sığma kanıtı olarak kullanılmaz.

254 footprint’in pad geometrisi/pin-net eşleşmesi korundu. Yerleşmiş parçaların 949 padinin köşeleri gerçek kart sınırında; montaj kutuları çakışmıyor. 3 RF karşı yüz alanı, 3 servis deliği boşluğu, 5 yükseklik kuralı ve 2 motor bölgesi korundu. Her iki görsel incelendi. Şema bağları mantıksal olarak korunur; burada bakır yollar çizilmedi. Tam yönlendirme, kalan bypasslar, kaynak sonlandırmaları, antenler, kablolar, kasa basıcıları ve mekanik montaj açık. Aktif elektrik PCB’si ve firmware değişmedi.

Kasa hedefi **47 × 41 × 9,85 mm**, kordon dahil ağırlık hedefi **≤60 g**. Tam sığma, gerçek ağırlık ve pil süresi doğrulanmış değildir. [0201 seri direnç adayının](../camera-series/README.md) alan kazancı bu çalışmaya eklenmedi.

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_camera_cells.py --power-control
python3 scripts/hardware/pack_v11_joint.py --camera-power-groups --trials 512
python3 scripts/hardware/check_v11_joint.py --camera-power-groups
python3 scripts/hardware/check_v11_camera_cells.py --power-control
python3 scripts/hardware/preview_v11_joint.py --camera-power-groups
python3 scripts/hardware/preview_v11_camera_cells.py --power-control
```

Proje ayarları ve kütüphane tablosu camera-bypass incelemesinden korunur. `cells.json` kaynak PCB’nin SHA256 değerini ve kaynakları içerir.
