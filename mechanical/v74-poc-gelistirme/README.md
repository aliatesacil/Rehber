# v74 — Kolay montajlı PoC geliştirme kasası

> **13 Kasım 2026:** Basılacak sürüm [v76](../v76-poc-son/README.md). Bu sürümde baskı toleransı ve devre hataları düzeltildi.

Tarih: 13 Kasım 2026. Önceki: [v73](../v73-poc-baski/README.md) (değiştirilmedi). CAD: [poc74.scad](poc74.scad).
- Kontroller: [check_poc74.py](../../scripts/check_poc74.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc74.py](../../scripts/print_check_poc74.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v74 geliştirme kapağıyla](preview/1-dev-lid.png)

**İstek:** Kasanın montajı çok zor olmasın. Yazılım bu kasayla geliştirileceği için kasa bunu da kaldırabilsin.

Dış ölçü v73 ile aynı: 70 × 63 × 28 mm. Kamera tamburu, servo, tuşlar, USB-C ve kapalı kapak da aynı.

## v73'te bulunan sorunlar

Bu sorunlar, her parçanın kasaya nasıl gireceği ve kablolarının nereden geçeceği tek tek denetlenince ortaya çıktı.

| Sorun (v73) | Sonuç | Düzeltme (v74) |
|---|---|---|
| Sol bölmede TP4056 ile ADS1115, MPU6050 ile PAM8403 birbirinin 0,4 mm üstündeydi. Üstteki modülü tutan bir şey yoktu; header ayakları ve lehimler için de yer yoktu. GPS ve anteni de en üstte boşlukta duruyordu | Kurulamaz, bir modüle ulaşmak için hepsini sökmek gerekir | Bölme iki kat oldu. **Alt kat** (zemin): TP4056, MPU6050, pertinaks. **Ara raf** (basılan yeni parça; duvar rafına ve 4 direğe oturuyor, pimlerle hizalanıyor). **Üst kat**: ADS1115, PAM8403, 2 × 6 kablo konnektörü. Her modülün kutusunda lehim ve kablo payı var |
| Tuş kartının oturacağı bir yer yoktu | Tuşa basınca kart çöker | Ön duvarda bir raf, arka sağdaki vida direğinde bir tırnak, arka solda bir direk. Üçü de tuşların lehim ayaklarına değmiyor |
| **GPS'in bağlanacağı pin yoktu.** ESP32-CAM'in altı boş pininin (2, 4, 12, 13, 14, 15) hepsi kullanılıyor ([EspCamBoard.h](../../firmware/poc/EspCamBoard.h)); UART0 da USB seri bağlantısı | GPS takılsa da yazılım okuyamaz | **v74'te GPS yok.** Konum telefondan alınıyor (v72'deki "GPS'siz" seçenek). Cihaz maliyeti 3.000 TL'nin altına iniyor |
| Kabloların geçeceği yer planlanmamıştı. ESP32-CAM'in pin sıralarından biri sağ duvara bakıyor ve oradan kablo geçmiyor: vida direği karttan 0,6 mm, kart duvardan 0,2 mm uzakta | Pinlerin bir kısmına kablo ulaşmaz | Kablolar **ESP32-CAM-MB'nin alt yüzündeki header lehimlerine** lehimleniyor; iki pin sırası da orada. Kablolar kartın altından, pilin üstünden geçip bölmedeki **2 × 6 konnektöre** varıyor. ESP32-CAM, MB'den lehim sökmeden çıkıyor |
| Kamera kablosunun yükseldiği yere yeni raf ve amfi denk geliyordu (v74 ilk denemesinde bulundu) | Kablo ezilir | Raf ve amfi kablonun arkasına alındı |
| Titreşim motoru, tuş kartının ön rafının altında kalıyordu (v74 ilk denemesinde bulundu) | Yukarıdan yerine indirilemez | Motor 0,9 mm geriye alındı |

## Yazılım geliştirmek için

- **Geliştirme kapağı:** Kartın ve bütün sol bölmenin üstü tek bir pencere (57,5 × 38 mm). Modüllere, konnektöre ve kablolara kapak kapalıyken ulaşılıyor. Tuşlar, tambur ve servo kubbesi gerçek kullanımdaki gibi kapalı.
- **USB-C arka duvarda:** Yazılım yükleme, seri ekran ve besleme kapak kapalıyken yapılıyor.
- **Sökülebilir parçalar:** Kart yığını, üst kattaki modüller, konnektör ve tuş kartı, başka hiçbir parça sökülmeden yukarı çıkarılabiliyor. Ara raf da üstündeki modüller alınınca çıkıyor (6/6 kontrol).
- **Kart değişimi:** ESP32-CAM bozulursa MB'den çekip yenisi takılıyor; kablolar MB'de kalıyor.
- **Donanımın yazılımdan beklenen işleri:** Kamera tamburunun ±45° dönüşü ve görüş açısı, tuşlar, nabız sensörünün deriye bakan penceresi, hoparlör ızgarası, pil anahtarı ve USB-C fişi v73'teki kontrollerle yeniden denetlendi.

## Kontroller

**Yerleşim ve erişim: 17/17 temiz.** v73'ün kontrolleri yeniden çalıştırıldı ve şu yenileri eklendi ([check.json](check.json)):
- Geliştirme kapağı kartın ve bölmenin üstünü açık bırakıyor.
- Kablo kanalları boş. Sekiz kanal denetlendi: bölme ile kartın altı, kartın altı, ön şerit ile bölme, tuş kartı / anahtar / motor bağlantıları, hoparlör ile amfi, raf yarığı. Kanallara modüller, kasa, tamburun dönüş alanı ve kamera kablosu girmiyor.

**Montaj sırası: 15/15 adım geçti.** Her parça, kendisinden önce takılanlara ve tabana çarpmadan yukarıdan dik iniyor. Sıra:

| # | Parça | # | Parça | # | Parça |
|---|---|---|---|---|---|
| 1 | Titreşim motoru | 6 | MPU6050 | 11 | 2 × 6 konnektör |
| 2 | Nabız sensörü | 7 | Pertinaks | 12 | Hoparlör |
| 3 | Pil anahtarı | 8 | Ara raf | 13 | Servo + kol + tambur |
| 4 | Pil | 9 | ADS1115 | 14 | Tuş kartı |
| 5 | TP4056 | 10 | PAM8403 | 15 | ESP32-CAM + MB |

**Sökme: 6/6.** Ara raf, ADS1115, PAM8403, konnektör, tuş kartı ve kart yığını, diğer parçalara dokunmadan çıkıyor.

**Destekler: 8/8.** Ara raf duvar rafına ve dört direğin dördüne de basıyor. Tuş kartı ön rafa, arka tırnağa ve direğe basıyor. Bu kontroller boş çıkmamalı: parça 0,3 mm aşağı indirilince desteğe girmeli.

**Kamera kablosu:** 75 mm'nin 15,4 mm'si artıyor (v73 ile aynı).

**Baskı: 7/7 parça desteksiz basılabiliyor** ([print-check.json](print-check.json)), toplam ≈45 g PETG. Yeni parça ara raf: 37 × 37 × 1,2 mm, düz.

Denetimin işe yaradığının kanıtı: v74'ün ilk sürümünde 5 kontrol hata verdi. Bunlar kamera kablosu, titreşim motoru, tuş kartı rafı (iki kontrol) ve raf denetiminin kendi hatasıydı. Hepsi düzeltildi.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır:

| Dosya | Adet |
|---|---|
| `poc74-base.stl` (taban) | 1 |
| `poc74-shelf.stl` (ara raf, yeni) | 1 |
| `poc74-lid-dev.stl` (büyük pencereli geliştirme kapağı) | 1 |
| `poc74-lid-closed.stl` (kapalı gösterim kapağı) | 1 |
| `poc74-hood.stl` (servo kubbesi) | 2 |
| `poc74-drum.stl` (kamera tamburu) | 1 |
| `poc74-caps.stl` (tuş başlıkları) | 1 |
| Hepsi tek tablada: `poc74-build-plate.stl` | |

Baskı ayarları v73 ile aynı: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

## Montaj sırası

Excel'in "Montaj" sayfasında her adımın aletleriyle birlikte duruyor. Kısaca:
1. **Hazırlık:** Masa testi ve ölçü.
2. **Lehim:**
   - Pertinakstaki küçük devreler.
   - **Kart demeti:** ESP32-CAM'i MB'den çıkarın. MB'nin alt yüzündeki header lehimlerine şu kabloları lehimleyin: GPIO 2, 4, 12, 13, 14, 15, 3V3, GND. Uçlarını 2 × 6 erkek header'da toplayın.
   - Bölmedeki modüllerin kablolarını 2 × 6 dişi header'da toplayın.
3. **Taban:**
   - Vida deliklerine diş açın.
   - Titreşim motorunu, nabız sensörünü ve anahtarı yerleştirin.
   - Pili kartın yerine, tabana koyun.
4. **Alt kat:** TP4056, MPU6050 ve pertinaksı çift taraflı bantla yapıştırın.
5. **Ara raf:** Rafı pimlere oturtun. Üstüne ADS1115'i, PAM8403'ü ve konnektörü yerleştirin. Alt kattan gelen kabloları raf yarıklarından geçirin.
6. **Hoparlör, servo ve tambur:** Hoparlörü arka duvara yapıştırın. Servo ile tamburu birlikte yerine oturtun.
7. **Tuş kartı:** Kartı ön raf, arka tırnak ve direğe oturtun. Kablolarını ön kanaldan bölmeye indirin.
8. **Kart:**
   - Demeti kartın altından geçirin.
   - ESP32-CAM'i MB'ye takın ve kamera kablosunu bağlayın.
   - Yığını raylara oturtun.
   - Konnektörü birleştirin.
9. **Kapak:** Yazılım geliştirirken geliştirme kapağını, gösterimde kapalı kapağı kullanın.

## Ölçülmesi gerekenler

Parçalar gelince ölçülüp `poc74.scad` başına yazılacaklar; sonra iki kontrol yeniden çalıştırılır:
- Kart yığınının yüksekliği (16 mm varsayıldı).
- MB'nin alt yüzündeki header lehimlerinin yüksekliği (1,5 mm varsayıldı). Pil ile MB arasında 3,6 mm var: lehimler 1,5 mm, kablolar 2 mm.
- Kamera soketinin yeri ve USB-C'nin yüksekliği.
- TP4056 ve ADS1115'in ölçüleri.
- SG90 milinin gövde ucuna uzaklığı.

## Sınırlar

- **Fiziksel deneme yapılmadı.** Ölçülerin bir kısmı tahmin.
- Montaj denetimi her parçanın dik indiğini sınıyor. Kabloların bükülmesi ve el ile tutma payı ancak gerçek montajda görülür.
- Vidalar baskıya doğrudan vidalanıyor; PETG'de diş çok sık açılıp kapanırsa aşınır. Geliştirme kapağının penceresi sayesinde kapağı sık açmak gerekmiyor. Diş aşınırsa M2,5 vida ya da `FASTEN="insert"` ile ısıl dişli kullanılabilir.
- ESP32-CAM-MB'nin IO0 / RST düğmeleri kart yığınının içinde kalıyor. Yazılım yükleme, programlayıcının otomatik sıfırlama devresiyle yapılıyor; bunun gerçek kartta çalıştığı denenmedi.
