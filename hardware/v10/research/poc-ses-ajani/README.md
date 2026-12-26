# Mikrofonlu PoC farkı (bas-konuş ajanı)

7 Aralık 2026. Telefonsuz kullanımda ajanla konuşmak için PoC'ye mikrofon gerekir. Sözleşme: [TELEFONSUZ_AJAN.md §2](../../../../docs/architecture/TELEFONSUZ_AJAN.md). Yazılım tarafı `REHBER_POC_VOICE=1` ile derlenir: [firmware/poc/README.md](../../../../firmware/poc/README.md#mikrofonlu-poc-rehber_poc_voice1).

v82 ESP32-CAM'de boş pin olmadığı için iki parça çıkar, iki parça girer:

| Değişiklik | Neden |
|---|---|
| **Çıkar:** GY-NEO6MV2 GPS ve 25 × 25 mm anten | GPIO13'ü boşaltır. Saat Wi-Fi'den (SNTP) gelir. Acil durumda konum sunucuda Wi-Fi erişim noktalarından bulunur (isteğe bağlı). 45–67 mA yük kalkar. |
| **Çıkar:** BC337 ERM sürücüsü (1 k + transistör) | GPIO12'yi boşaltır |
| **Ekle:** DRV2605L titreşim sürücüsü (I²C 0x5A; örn. Adafruit 2305) | ERM'i I²C ile, 3 V sınırlı, fren ve aşırı sürüşle sürer |
| **Ekle:** PDM MEMS mikrofon kartı (3,3 V; örn. Adafruit 3492, MP34DT01-M) | Bas-konuş, isteğe bağlı çevre sesi dinleme |

## Bağlantı

| Kart ucu | Nereye | Not |
|---|---|---|
| Mikrofon 3V / GND | 3V3 / GND | |
| Mikrofon CLK | GPIO13 | Eski GPS TX teli; açılış pini değil |
| Mikrofon DATA | GPIO12 | MTDI açılış pini. Kartın 10 kΩ GND direnci kalır; mikrofon saatsizken çıkışı yüksek empedanstır. |
| Mikrofon SEL (L/R) | GND | Sol kanal |
| DRV2605L VIN / GND | 3V3 / GND | |
| DRV2605L SDA / SCL | GPIO14 / GPIO15 | ADS1115, MPU6050 ile aynı I²C hattı; adres çakışması yok (0x48, 0x68, 0x57, 0x29, 0x5A) |
| DRV2605L OUT+ / OUT− | ERM | |

## Kasaya sığma

Sınama:

```sh
python3 scripts/hardware/check_poc_voice_fit.py   # sonuç: fit.json
```

v82'nin OpenSCAD çakışma yoklamaları (`check.json` yoklama 1 ve 2) iki kutuyu kasa, raf, güverte ve kapaklarla sıfır kesişimle doğruladı:
- GPS modülü kutusu (25 × 35 × 5 mm, güvertede),
- anten kutusu (25 × 25 × 8 mm, modülün üstünde).

Bu kutuların içinde kalan her şey de o parçalarla çakışamaz.

Kart ölçüleri üreticinin yayımladığı değerler (Adafruit ürün sayfaları, 7 Aralık 2026), her yana 0,3 mm kablo/lehim payıyla:
- DRV2605L (2305): 25,8 × 17,8 × 4,6 mm
- PDM mikrofon (3492): 14,0 × 12,8 × 2,8 mm

İlk sınamada kendi tahminim olan 20 × 18 mm'yi kullanmıştım; DRV kartı bundan uzun çıktı. Yerleşim buna göre değişti:

| Parça | Yer | Sonuç |
|---|---|---|
| DRV2605L | Güvertede, 25,8 mm Y yönünde (X 8,0–26,4, Y 21,0–47,4) | GPS modülü kutusunun içinde |
| 470 µF yükseltici kondansatörü | Eskiden GPS modülünün üstüne yaslanıyordu; şimdi DRV2605L'in üstünde | Tabanının %89'u kartın üstünde; arada 0,3 mm köpük/Kapton takoz |
| PDM mikrofon | Eski antenin yerinde, kapağın 1,2 mm altında (X 9,0–23,6, Y 38,0–51,4) | Anten kutusunun içinde; kondansatöre ve DRV'ye değmiyor |

Sınama sonucu (7 Aralık 2026): **geçti.** Mikrofonun kapağa bu kadar yakın olması ses deliği için iyidir: Ø1–1,5 mm delik, aradaki 1,2 mm'ye köpük conta.

**Basılabilir kasa: [v85-poc-ses](../../../../mechanical/v85-poc-ses/README.md).** Bu kutu sınamasının gösteremediklerini çözer: kapaktaki ses deliği ve mikrofon cebi, köpük halka, kondansatör takozu, kablo kanalları, montaj sırası ve bakımda çıkarma. Bütün kasa denetimleri geçti: 30 çakışma yoklaması, 26 destek, kablo ağı, 13 baskı, 13 dilimleme.

Hâlâ açık olanlar:
1. **Kart doğrulaması:**
   - Gerçek kartlar kumpasla ölçülmeli.
   - Mikrofonun ses girişinin yönü (üst ya da alt) yayımlanmamış; kartta bakılmalı. v85 üst girişe göre tasarlandı.
2. **Baskı ve montaj:** basılıp denenmedi; ses kalitesi ölçülmedi.
3. **Kütle ve denge.** GPS + anten (~12 g) çıkar, iki kart (~3 g) girer; denge yeniden hesaplanmadı.
