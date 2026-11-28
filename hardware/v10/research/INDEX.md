# Donanım araştırma indeksi

Bu klasördeki 239 araştırma konusu kategoriye göre listelenmiştir. Her satır ilgili klasörün README dosyasına veya klasörüne bağlanır.

## Özet

- **STM32U575 hedefleri:** 44 konu
- **nRF9151 hedefleri:** 24 konu
- **Kamera ve görüntü:** 41 konu
- **Servo, tambur ve sürüş:** 10 konu
- **Güç, pil ve şarj:** 28 konu
- **eSIM:** 6 konu
- **Sağlık ve sensörler:** 5 konu
- **Ses:** 3 konu
- **Yerleşim, paketleme ve mekanik arayüz:** 28 konu
- **PoC ve maliyet:** 13 konu
- **Diğer araştırmalar:** 37 konu

## STM32U575 hedefleri

44 konu.

| Konu | Açıklama |
|---|---|
| [stm32u575-3v3-candidate](stm32u575-3v3-candidate/README.md) | Güncel hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **en fazla 60 g**. Kasa dış sınırları önceki CAD kontrolünde hedefe uydu; tam elektronik montajı, ağ… |
| [stm32u575-bridge-guard](stm32u575-bridge-guard/README.md) | Yeni hedef `firmware/stm32u575/RehberU575BridgeGuard`, önceki seri UART hedefinin devamıdır. **94 dosya:84 eski dosya aynı,6 dosya değişik,4 yeni dosya.** Önceki firmware/KiCad/… |
| [stm32u575-camera-config](stm32u575-camera-config/README.md) | Hedef **47 × 41 × 9,85 mm**, tek24mm asimetrik55/145mm kordon ve toka dahil **≤60g**;10,7mm karşılaştırması korunur. Bu aşama sensör register ayarlarını bağlar; gerçek çekim vey… |
| [stm32u575-camera-control](stm32u575-camera-control/README.md) | Güncel hedef **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordonun 55/145 mm kolları ve toka dahil **≤60 g**. Bu aşama kamera için gerekli saat ve register erişimini ekler; bütün … |
| [stm32u575-camera-dma](stm32u575-camera-dma/README.md) | Güncel gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordon ve toka dahil **≤60 g**. Önceki 10,7 mm çalışma korunur. Bu aşama yazılım bileşenidir; tam sığma, ağırlık v… |
| [stm32u575-camera-power](stm32u575-camera-power/README.md) | Güncel hedef **47 × 41 × 9,85 mm**, tek24mm asimetrik55/145mm kordon ve toka dahil **≤60g**; önceki10,7mm çalışma korunur. Bu aşama STM32 kamera beslemesini ortak genişletici sa… |
| [stm32u575-capture-identity](stm32u575-capture-identity/README.md) | Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde 47 × 41 × 9,85 mm, tek asimetrik kordon ve toka dahil en fazla 60 g hedefi korunur. Bu aşama elektronik y… |
| [stm32u575-clutch-feedback](stm32u575-clutch-feedback/README.md) | Kamera açısı kavramanın **çıkışını**, servo komutu ise **girişini** anlatır. Kavrama kayınca veya enerji kesikken iki taraf ayrı hareket edince bunların sıfır noktaları ayrılabi… |
| [stm32u575-conflict12](stm32u575-conflict12/README.md) | Hedef **47 × 41 × 9,85 mm**, tek24mm asimetrik55/145mm kordon ve toka dahil **≤60g**;10,7mm karşılaştırması korunur. |
| [stm32u575-firmware-baseline](stm32u575-firmware-baseline/README.md) | Kaynak, ARM ELF, BIN, native ve test denetimi. |
| [stm32u575-full-seed](stm32u575-full-seed/README.md) | Hedef **47 × 41 × 9,85 mm**, tek 24 mm genişlikli, 55/145 mm kollu asimetrik kordon ve toka dahil **≤60 g**. Bu aşama dış kasa hedefini veya devreyi değiştirmez. |
| [stm32u575-health-adc](stm32u575-health-adc/README.md) | Yeni firmware hedefi, iki ADC bölücüsü bulunan güncel KiCad devresini mevcut tek ADC1 sahibine bağlar. **Bu sürüm manuel DC tanılama sağlar; sağlık beslemelerini açmaz, kalibre … |
| [stm32u575-health-isolate](stm32u575-health-isolate/README.md) | Yeni firmware hedefi, sağlık PRE kullanımını edinmeden veya bırakmadan önce yalnız LED kapatmak yerine bütün sağlık kontrol pinleri için kapanış isteği uygular. Bu, besleme sıra… |
| [stm32u575-input-park](stm32u575-input-park/README.md) | Yeni kaynak hedefi, uyku çekirdeği, gerçek ortak I2C bağlantısı. KiCad v25 içindeki U1601/U1602, servo anahtarlanan beslemesinden bağımsız MCU_3V3'e bağlıdır. Önceki yazılım bu … |
| [stm32u575-input-raw](stm32u575-input-raw/README.md) | Yeni hedef: `firmware/stm32u575/RehberU575InputRaw`. **133208 bayt ARM ikilisi**, ELF/HEX/BIN tutarlılığı ve 58 GPIO'nun güncel KiCad netlerine eşleşmesi doğrulandı. Önceki Inpu… |
| [stm32u575-io-domain](stm32u575-io-domain/README.md) | Aktif hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **en fazla 60 g**. Yeni STM32U575 mimarisi bu hedefi sağladığı kanıtlanmış bir ürün değildir. Önceki tam 238 parçalı kart, E… |
| [stm32u575-key-feedback](stm32u575-key-feedback/) |  |
| [stm32u575-lid-capture](stm32u575-lid-capture/README.md) | Yeni hedef **RehberU575LidCapture**, önceki dondurulmuş LidControl hedefinden ayrı bir kopyadır. Servo hâlâ tamamen ana gövdede hedeflenir. **114.588 bayt ARM flash**, 2.064 bay… |
| [stm32u575-lid-control](stm32u575-lid-control/README.md) | GPIO/TIM3 sürücüsü artık gerçek STM32 HAL/registreleriyle derlenir. PB4/TIM3_CH1 AF2, 1 MHz sayaç; kamera TIM1 ve titreşim TIM4 ayrı kalır. PWM periyodu/kalibreli uç darbeleri z… |
| [stm32u575-lid-read-control](stm32u575-lid-read-control/README.md) | Yeni **RehberU575LidReadControl** hedefi, dondurulmuş LidCapture hedefinden ayrı bir kopyadır. **117.380 bayt ARM flash**, 2.072 bayt veri + 8 bayt yapıcı tablosu, 10.832 bayt s… |
| [stm32u575-logic-power](stm32u575-logic-power/README.md) | Yeni STM32 hedefi, önceki güç sıralaması çekirdeğini gerçek uygulama döngüsüne, tek ADC1/PRE sahibine, GPIO kontrolüne ve hareket sensörü iznine bağlar. **Ölçülmüş bir donanım p… |
| [stm32u575-motion-bus](stm32u575-motion-bus/README.md) | Yeni hedef kaynakları, önceki VitalsPins hedefini ayrı bir dizinde ilerletir. LIS2DW12 FIFO sürücüsü artık gerçek uygulamanın foreground döngüsünde ve mevcut I²C1 sahibine bağlı… |
| [stm32u575-navigation](stm32u575-navigation/README.md) | Uygulama kaynağı, gerçek ARM ELF, ikili/test denetimi, motor register denetimi, pin–ağ denetimi. |
| [stm32u575-neighbor-release](stm32u575-neighbor-release/README.md) | Güncel hedef gövde **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Numune üretilmedi. Bu aşama tam sığma veya üretim onayı değildir. |
| [stm32u575-nrf-ground-reference](stm32u575-nrf-ground-reference/README.md) | Güncel ürün hedefi **47 × 41 × 9,85 mm**, tek24mm asimetrik55/145mm kordon ve toka dahil **≤60g**;10,7mm karşılaştırması korunur. Bu aşama yeni bir ürün yerleşimi değildir. |
| [stm32u575-nrf-host](stm32u575-nrf-host/README.md) | Hedef gövde **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Güncel KiCad 248 parça / ERC 0 / DRC 262 / 499 açık durumundadır. Bu sürüm yeni işlemciye yaz… |
| [stm32u575-options252](stm32u575-options252/README.md) | Hedef **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordonun 55/145 mm kolları ve toka dahil **≤60 g**. Son model görünüşü, son bağımsız denetim, ilk dal denetimi, üretici toprak/ı… |
| [stm32u575-packing-checkpoints](stm32u575-packing-checkpoints/README.md) | Hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **≤60 g**. Ön/arka taslak, bağımsız denetim, sonuç. |
| [stm32u575-packing252](stm32u575-packing252/README.md) | Hedef **47 × 41 × 9,85 mm**, tek asimetrik kordon/toka dahil **≤60 g**. Ön/arka model görünüşü, bağımsız aday denetimi, arama sonucu. Bu görsel avlu ve rezervleri gösterir; KiCa… |
| [stm32u575-passive-hold](stm32u575-passive-hold/README.md) | Yeni hedef: RehberU575PassiveHold. Önceki Servo333 hedefindeki yalnız `LidMotion.h` değişti; kaynakların geri kalanı byte olarak korundu. Tutma mekanizması hâlâ fiziksel olarak … |
| [stm32u575-placement](stm32u575-placement/README.md) | Güncel hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **en fazla 60 g**. Dış kasa sınırları önceki CAD kontrolüne uydu; tam elektronik montaj, ağırlık, ba… |
| [stm32u575-progressive252](stm32u575-progressive252/README.md) | Hedef **47 × 41 × 9,85 mm**, tek asimetrik24 mm kordonun55/145 mm kolları ve toka dahil **≤60 g**. Görünüş, bağımsız denetim, seçilen aday. **13 çakışmalı model GEÇERSİZ; PCB’ye… |
| [stm32u575-radio-flex](stm32u575-radio-flex/README.md) | Hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Yeni araştırma görseli, tam denetim, korunan güncel KiCad projesi. |
| [stm32u575-resume252](stm32u575-resume252/README.md) | Güncel gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordonun 55/145 mm kolları ve toka dahil **≤60 g**. Önceki 10,7 mm çalışma korunur. Yeni görünüş, bağımsız denetim… |
| [stm32u575-route-persistence](stm32u575-route-persistence/README.md) | Gövde hedefi **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **≤60 g**. Bu aşama yeni bir harici bellek çipi gerektirmez. Önceki donanım/yazılım aşamaları korunu… |
| [stm32u575-serial-camera](stm32u575-serial-camera/README.md) | **Ayrı yerel firmware hedefi:** `firmware/stm32u575/RehberU575SerialCamera`. Eski `RehberU575InputRaw` ve dondurulmuş incelemeler değiştirilmedi. Batarya/servo/kapalı kamera tam… |
| [stm32u575-serial-capture](stm32u575-serial-capture/README.md) | Manuel request, caller'ın tekrarsız epoch/ticket kimliği, gerçek guard'ın güncel Online durumu, boş görüntü RAM'i ve mevcut `Rehber_LidImageAllowed()` kanıtıyla kabul edilir. Bu… |
| [stm32u575-servo333](stm32u575-servo333/README.md) | Yeni STM32U575 hedefi: RehberU575Servo333. Önceki sabitlenmişREADkontrolü korundu; yalnız `LidMotion.h`, `lid_hardware.cpp` değişti, ortak `LidPwmBounds.h` eklendi. Üretici tekn… |
| [stm32u575-shared-pre](stm32u575-shared-pre/README.md) | Yeni STM32 kaynak hedefi, sağlık LED devresinin modemden önceki PRE_3V8 kaynağını kullanmasına yönelik güç sahipliğini ekler. Önceki PassiveHold hedefi ve paketleri değiştirilme… |
| [stm32u575-soft-packing](stm32u575-soft-packing/README.md) | Gövde hedefi **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Önceki doğrulanmış aday 25 çakışma / 22,399417 puan; KiCad devresi değiştirilmedi. |
| [stm32u575-unrestricted](stm32u575-unrestricted/README.md) | Hedef **47 × 41 × 9,85 mm**, tek 24 mm genişlikli, 55/145 mm kollu asimetrik kordon ve toka dahil **≤60 g**. Bu hedefler fiziksel olarak doğrulanmadı. |
| [stm32u575-usb-cdc](stm32u575-usb-cdc/README.md) | Hedef **47 × 41 × 9,85 mm**, tek asimetrik kordon/toka dahil **≤60 g**. 10,7 mm karşılaştırma paketi korunur. Bu aşama yeni USB firmware’ini ve ayrı Android test sürümünü ekler.… |
| [stm32u575-usb-vbus](stm32u575-usb-vbus/README.md) | Hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon ve toka dahil **≤60 g**. Önceki 248 parçanın tamamı korunarak dört zorunlu algılama parçası eklendi. Bu aşama **252 parça… |
| [stm32u575-vitals-pins](stm32u575-vitals-pins/README.md) | Yeni STM32 hedefi, birleşik ana KiCad şemasındaki beş sağlık GPIO'sunu bağlar. Önceki SharedPre hedefi korunur. Yeni hedefte BoardPins.h, board_init.c ve Stm32NrfBoard.h değişti… |

## nRF9151 hedefleri

24 konu.

| Konu | Açıklama |
|---|---|
| [nrf9151-application](nrf9151-application/) |  |
| [nrf9151-cellular](nrf9151-cellular/) |  |
| [nrf9151-compact-complete](nrf9151-compact-complete/README.md) | Güncel hedef **47 × 41 × 9,85 mm; tek geniş, asimetrik kordon ve toka dahil ≤60 g**. Kamera, bağımsız GNSS, eSIM internetiyle OCR ve Android kaynakları korunur. Bu çalışma tam d… |
| [nrf9151-compact-io](nrf9151-compact-io/README.md) | **Ana 238 parçalı devre değiştirilmedi.** Bu ayrı KiCad kartı, mevcut TCA9539RTWR ile PCAL6416AEX1Z'nin gerçek lehim alanlarını ve işlevsel pin eşlemesini karşılaştırır. Üretime… |
| [nrf9151-compact-io-escape](nrf9151-compact-io-escape/README.md) | **47 × 41 × 9,85 mm / kordon ve toka dahil ≤60 g hedefi korunur.** Yeni PCAL6416AEX1Z, iki mevcut kondansatörüyle birlikte önceki 79 parçanın konumlarını koruyarak yerleşti. **8… |
| [nrf9151-compact-io-firmware](nrf9151-compact-io-firmware/README.md) | 47 × 41 × 9,85 mm / kordon ve toka dahil ≤60 g hedefindeki |
| [nrf9151-compact-io-target](nrf9151-compact-io-target/README.md) | RehberV11CompactTarget |
| [nrf9151-core](nrf9151-core/) |  |
| [nrf9151-edge-placement](nrf9151-edge-placement/) |  |
| [nrf9151-full-packing](nrf9151-full-packing/) |  |
| [nrf9151-ground-capacity](nrf9151-ground-capacity/README.md) | Hedef gövde 47 × 41 × 9,85 mm, tek geniş asimetrik kordon ve toka dahil ≤60 g. Bu aşama tam kartı tamamlamaz. Korunan 238 parçalı KiCad projesi hâlâ 88 doğrulanmış konum ve 150 … |
| [nrf9151-host-firmware](nrf9151-host-firmware/) |  |
| [nrf9151-idle](nrf9151-idle/) |  |
| [nrf9151-joint-layout](nrf9151-joint-layout/README.md) | Güncel gövde hedefi **47 × 41 × 9,85 mm**, kordon ve toka dahil ağırlık hedefi **≤60 g**. Bu aşamada tasarım tamamlanmadı. Yeni 238 parçalı KiCad adayı, şema, koşullu BOM. |
| [nrf9151-mainboard](nrf9151-mainboard/) |  |
| [nrf9151-navigation](nrf9151-navigation/) |  |
| [nrf9151-packing-extension](nrf9151-packing-extension/) |  |
| [nrf9151-peripherals](nrf9151-peripherals/) |  |
| [nrf9151-placement](nrf9151-placement/) |  |
| [nrf9151-placement-refinement](nrf9151-placement-refinement/) |  |
| [nrf9151-radio](nrf9151-radio/) |  |
| [nrf9151-read](nrf9151-read/) |  |
| [nrf9151-sequenced](nrf9151-sequenced/) |  |
| [nrf9151-whole-placement](nrf9151-whole-placement/) |  |

## Kamera ve görüntü

41 konu.

| Konu | Açıklama |
|---|---|
| [camera-bridge-power](camera-bridge-power/README.md) | **Somut çıktı: ayrı bir KiCad şematiği ve 16 ayak izli, bağlantıları çizilmemiş PCB.** Bu, ana gövdedeki sabit taraf için devre önerisidir. Güncel 358 parçalı ana kart değiştiri… |
| [camera-bypass](camera-bypass/README.md) | Dört TXU0104 çeviricisi, kendi iki 100 nF kondansatörüyle birlikte taşınan gruplara dönüştürüldü. U704–U707 ile C710–C717 aynı kart yüzünde; ilgili besleme padlerinin merkezleri… |
| [camera-byte-link](camera-byte-link/README.md) | Bir baytın alınma zamanından foreground işlenmesine kadar izin verilen yaş **5 ms**; bir kısmi çerçevenin ilk baytından tamamlanmasına kadar mutlak bütçe **20 ms**. Bunlar proje… |
| [camera-capture-session](camera-capture-session/README.md) | Önceki görüntü alıcısını çekim isteği anında arm etmek, 1500 ms boyunca görüntü başlamazsa hataya düşürüyordu. Yeni akışta çekim ayrı beklenir. Alıcı yalnız kamera `READY` bildi… |
| [camera-carrier-deck](camera-carrier-deck/README.md) | Taşıyıcı SCAD, katman çizimi, native parçalar ve31 sorgu, gerçek PCB ile destek denetimi, yeni kablo eğrisi. |
| [camera-flex-kinematics](camera-flex-kinematics/README.md) | 25 Ekim 2026. Mevcut nominal kamera/menteşe yönünde, **düz 9,2 mm boyun ve kapalı pozdaki sabit kuyruk ucu**, başlıkla birlikte 45° dönen kamera ucuna uzamadan bağlanamaz. Bu be… |
| [camera-flex-leads](camera-flex-leads/README.md) | 25 Ekim 2026. Spiral bölüme hareketli ve sabit kuyruklar, nominal8×8 kamera başlığı, soket rezervi ve taşıyıcı taban cebi eklendi. **Bu aday kabul edilmedi.** Hareketli kuyruk s… |
| [camera-host-frame-store](camera-host-frame-store/README.md) | Durum akışı `Free → Reserved → Capture → Published → OcrJob → Free` olur. Alıcı CRC32, beklenen kimlik, toplam uzunluk ve JPEG başlangıç/bitiş işaretlerini doğruladığında görünt… |
| [camera-ldo-caps](camera-ldo-caps/README.md) | **C702, C705 ve C708 için ayrı KiCad denemesi hazır.** TDK C1005X5R1C225K050BC ile montaj kutularının toplamı koşullu olarak **7,8603 mm²** küçülür. Henüz yeniden yerleştirme ya… |
| [camera-ldo-packing](camera-ldo-packing/README.md) | **Güncel inceleme: 232 gerçek footprint içeride / 22 dışarıda.** Önceki modem toleranslı çalışma 226/28 idi. Üç koşullu 0402 adayın sağladığı alan yeni aramada kullanıldı; tam d… |
| [camera-microcoax-study](camera-microcoax-study/README.md) | Batarya, servo ve kapalı kamera tamamen **47 × 41 × 9,85 mm ana gövdede** kalacak. Kordon/toka dahil **60 g** sınırı korunur. Bu çalışma ana KiCad kartını veya firmware'i değişt… |
| [camera-power-groups](camera-power-groups/README.md) | Sekiz kamera entegresi, kendilerine ait **16 kondansatörle birlikte** yerleşir. U704–U707’nin önceki sekiz bypass grubu korundu; U701–U703 regülatörlerinin giriş/çıkış kondansat… |
| [camera-power-guard](camera-power-guard/README.md) | **Yeni yazılım bileşeni:** BridgePowerGuard.h. Önceki 21 parçalı pencere/MR devresinin denetim davranışını tanımlar. Gerçek GPIO, ADC, UART, OCR veya mevcut STM32 hedefe bağlanm… |
| [camera-protected-power](camera-protected-power/README.md) | **Değişiklik:** önceki TPS22916C anahtarının yerine **TPS22950YBHR**; 2,21 kΩ akım ayar direnci, FLT pullup'ı ve host arayüzünde ayrı hata teması eklendi. Yeni ayrı proje **18 r… |
| [camera-serial-architecture](camera-serial-architecture/README.md) | **Araştırmaya değer mimari; henüz uygulanmadı.** Kamera bloğunu hareketli kapağa taşımak, hem çok iletkenli dinamik bağlantıyı hem ana kart alanını etkileyebilir. Seri köprü işl… |
| [camera-serial-sender](camera-serial-sender/README.md) | **Uygulanan:** CameraSender.h ile stop-and-wait gönderici, sınırlı tekrar, görüntü tamponu sahipliği sözleşmesi, iptal paketi ve 40 baytlık ACK akış ayrıştırıcısı. Önceki alıcı … |
| [camera-serial-transfer](camera-serial-transfer/README.md) | **Uygulanan: donanımdan bağımsız protokol, akış ayrıştırıcısı ve işlemli görüntü alıcısı.** CameraTransfer.h yeni kamera köprüsü önerisinin yazılım bileşenidir. Güncel STM32 fir… |
| [camera-series](camera-series/README.md) | R702–R713 için **Panasonic ERJ1GNF22R0C** bulundu: 22 Ω, ±%1, ±200 ppm/K, 0,05 W, 0,60 × 0,30 mm (0201). Üretici parça sayfası. Önceki hassas ERJ1RH ailesi 1 kΩ’dan başladığı iç… |
| [camera-voltage-interlock](camera-voltage-interlock/README.md) | **Yeni devre oluşturuldu; son tasarım olarak seçilmedi.** TPS3808G33 izleyici ve SN74LVC1G08 AND kapısıyla `OE = IO_REQUEST AND UV_OK` kuruldu. 24 referans / 74 numaralı bakır t… |
| [camera-window-interlock](camera-window-interlock/README.md) | **21 parçalı yeni KiCad adayı hazır; üretim/kullanım onayı yoktur.** Önceki 24 parçalı düşük gerilim taslağındaki ayrı AND kapısı, onun bypass kapasitörü ve OE pulldown'ı kaldır… |
| [camera3660-coherent-candidate](camera3660-coherent-candidate/README.md) | **Yeni mekanik bağlantı adayı:** Hizalı kontrol arayüzü, bu devrede yalnız SW201/SW202 konumlarını değiştirip kılavuz ve alt destek rezervlerini ekler. Bu klasör kaynak devre ol… |
| [compact-moving-camera](compact-moving-camera/README.md) | KiCad proje, PCB, iki yüz haritası. **65 referans korundu;50 F,15 B yüzünde.** Parça sayısı ve270pin–ağ işlevi değişmedi. C703/C706/C709 veC710–C719 olmak üzere13adet100nF için … |
| [corner-camera-v59](corner-camera-v59/) |  |
| [drum-camera-v58](drum-camera-v58/) |  |
| [esim-camera-clearance](esim-camera-clearance/README.md) | Native KiCad adayı · önce/sonra çizimi · taban çakışması · OpenSCAD yükseklik rezervleri |
| [esp32s3-camera-source](esp32s3-camera-source/README.md) | Yeni `firmware/esp32/RehberCameraBridge` hedefi, OV3660 için Espressif kamera SDK'sını gerçek Xtensa yazılımında çağırır. Bu, hareketli kapaktaki aktif kamera mimarisinin **görü… |
| [esp32s3-serial-bridge](esp32s3-serial-bridge/README.md) | Batarya, servo ve kapalı kamera ana gövdede; 47 × 41 × 9,85 mm, tek asimetrik24mm kordon/toka dahil ≤60g hedefi korunur. Aktif hareketli kart devresi/yerleşimi, FPC ve tam gövde… |
| [fh34-camera-interface](fh34-camera-interface/README.md) | **Bu galeri J701'in yerine takılabilir bir kamera arayüzü değildir. Ana devre değiştirilmedi; 47 × 41 × 9,85 mm / ≤60 g hedefinin tamamlandığı anlamına gelmez.** |
| [front-socket-moving-camera](front-socket-moving-camera/README.md) | 65 referans, 270 pin işlevi ve mevcut parça kimlikleri korundu; J701 yalnız genel5034802400/FLAT CAMERA REVIEW etiketi aldı. Soket F/90°, kart21,7×15,2×0,4mm;0,3mm kenar ve2,5mm… |
| [iadiy-camera](iadiy-camera/README.md) | **21 mm kablolu seçenek araştırma adayıdır; satın alma veya PCB değişimi yapılmadı.** Önceki Seeed çiziminin sipariş kodu eksikliğine alternatif bulundu. Bu ürün, o çizimle aynı… |
| [m5-a182-camera](m5-a182-camera/README.md) | **Karar: koşullu aday; aktif kamera ve PCB değiştirilmedi.** Önceki Seeed çiziminin kesin satın alma kodu belirsizdi. A182 üretici kaydı ve satış sayfası bu boşluğu gideren fark… |
| [main-camera-reservation](main-camera-reservation/README.md) | KiCad projesi · yerleşim çizimi · native F.Cu/Edge.Cuts SVG |
| [molex-camera-candidate](molex-camera-candidate/) |  |
| [moving-camera-circuit](moving-camera-circuit/README.md) | KiCad projesi, şema, PCB, çekirdek görünüşü, sekiz sayfa görünüşü. |
| [ov3660-camera](ov3660-camera/README.md) | **Sonraki yazılım güncellemesi:** Deneysel OV3660 profili artık 0x3C/16 bit SCCB ve harici 1,5 V güç sırasını destekler. Aşağıdaki eski yazılım eksikleri araştırmanın yapıldığı … |
| [ov3660-profile](ov3660-profile/README.md) | Yeni tedarik araştırması: IADIY DCM3M120M7 / 21 mm FPC. Sipariş ailesi bulundu; kesin lens ve modül içi besleme bağlantısı doğrulanmadığı için bu profilin onaylı donanımı sayılmaz. |
| [ov5640-short-module](ov5640-short-module/README.md) | **Somut ilerleme:** Kamera başlığını, dar boynu ve kontak ucunu ayrı gösteren bir referans model oluşturuldu. 28 mikrokoaksiyel için önceki dinamik zarf 2,91 mm sağa alındı. Beş… |
| [serial-bridge-host-circuit](serial-bridge-host-circuit/README.md) | KiCad projesi, PCB, yeni devre görünüşü, pin planı, BOM. |
| [servo-camera-circuit](servo-camera-circuit/README.md) | Son denetim: **ERC 0**, **1.006 pin–ağ eşleşmesi**, **DRC 307 bulgu**. DRC dosyası 499 bağlantı maddesi raporluyor; tüm ratsnest bağlantı grafiği **783 tamamlanmamış bağlantı ke… |
| [servo-camera-inside](servo-camera-inside/README.md) | Kullanıcı servonun tamamen ana gövdede olmasını seçti. Mekanik model, kapalı 47 × 41 × 9,85 mm ve 45° açık yaklaşık 18,94 mm sınırını gösterir. Servo taşıma ve kamera kapağı ayr… |
| [split-camera-main](split-camera-main/README.md) | Kapalı gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik kordon ve toka dahil **≤60 g**. Batarya, servo ve kapalı kamera ana gövdede kalır. Bu sürüm tam sığma, güvenli hareket v… |

## Servo, tambur ve sürüş

10 konu.

| Konu | Açıklama |
|---|---|
| [helical-drive](helical-drive/) |  |
| [servo-collar-flanges](servo-collar-flanges/) |  |
| [servo-end-shrouds](servo-end-shrouds/) |  |
| [servo-full310](servo-full310/README.md) | Servo kullanıcının seçtiği gibi **tamamen ana gövdede** kalır. Kapalı hedef **47 × 41 × 9,85 mm**, tek 24 mm asimetrik kordon ve toka dahil sınır **60 g**. Bu aşama sığma iddias… |
| [servo-guard-interface](servo-guard-interface/README.md) | Model ve açıklama, çizim, kontroller. |
| [servo-hinge-retention](servo-hinge-retention/README.md) | Yeni mekanik kaynak ve açıklama. Önceki pozitif hacimli iki ayrı sabit CAD parçası, tabana bağlı tek kasa/yatak katısına düzeltildi. Pim/kamera taşıyıcısı için açık üst yatak ve… |
| [servo-internal-battery](servo-internal-battery/README.md) | Kullanıcı13Ekim2026 tarihinde bataryanın kordon bölmesinde olmasını reddetti. Batarya, servo ve kamera ana gövdede kalacak. Yeni mekanik ön yerleşim önceki BAT/servo çakışmasını… |
| [servo-nrf-pocket](servo-nrf-pocket/README.md) | Batarya, servo ve kamera ana gövdede; yerel arka cep çipin kart altında durması için nominal14×13mm boşluk sağlar. Bu, tam PCB yerleşimi veya fiziksel cihaz doğrulaması değildir. |
| [servo-spec-correction](servo-spec-correction/README.md) | Batarya da ana gövde içinde tutuldu. Mekanik model ve sonuçlar:6,5mm ihtiyatlı servo zarfı, yerel ince üstkapak adayı, kapalı47×41×9,85mm,67büyükparça kontrolü,57,2g ölçülmemiş … |
| [slip-clutch](slip-clutch/) |  |

## Güç, pil ve şarj

28 konu.

| Konu | Açıklama |
|---|---|
| [battery-flex-2layer](battery-flex-2layer/README.md) | **47 × 41 × 9,85 mm / kordon dahil ≤60 g hedefi için adaydır. Tam cihaz yerleşimi veya üretim dosyası değildir. Ana kartın J2 soketi değiştirilmedi.** |
| [battery-stack](battery-stack/README.md) | 47 × 41 × **9,85 mm** hedefinde L-kartın boşluğunu kapatmak için iki değişiklik incelendi: pili LTE'nin üstüne almak ve mevcut pilin altına kart eklemek. Mevcut pil, kamera veya… |
| [bm25-battery-interface](bm25-battery-interface/README.md) | Yeni KiCad lehim alanı incelemesi: üretici katalog51 çiziminden 16/10 bağlantısız alan aktarıldı ve native ölçüler doğrulandı. Güncel53 pin eşleşmesi henüz kesinleşmedi; J2 deği… |
| [body-battery-hdi-audit](body-battery-hdi-audit/README.md) | Batarya, servo ve kapalı kamera tamamen ana gövdede kalacak. Kapalı gövde hedefi 47 × 41 × 9,85 mm, kordon ve toka dahil ağırlık sınırı 60 g. Kordona batarya taşınması kabul edi… |
| [bulk-column-screen](bulk-column-screen/README.md) | 27 Ekim 2026. Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; kordon ve tokayla toplam hedef 60 g. Bu çalışma **yeni bir yönlendirilmiş… |
| [button-column-power-card](button-column-power-card/README.md) | Tarih: 1 Kasım 2026 |
| [charger-flexible-bootstrap](charger-flexible-bootstrap/README.md) | **Beş yeni U1 yerleşimi native KiCad geometrisiyle doğrulandı; tam kartta daha iyi bir sonuç henüz elde edilmedi.** 47 × 41 × 9,85 mm kasa, kordon/toka dahil en fazla 60 g, bütü… |
| [core-power-routing](core-power-routing/README.md) | KiCad projesi · İç katman çizimi · Bağımsız kontrol · HDI gereksinimleri. |
| [direct-battery-screen](direct-battery-screen/README.md) | **Şimdiki devrede hayır.** 47 × 41 × 9,85 mm hedefinde alan kazanmak için U2/L2 grubunu kaldırma seçeneği incelendi; mevcut devreye uygulanmadı. Sayısal rapor ve kaynaklı girdil… |
| [elevated-power-card](elevated-power-card/README.md) | Tarih: 31 Ekim – 1 Kasım 2026 |
| [ferrite-floor-candidate](ferrite-floor-candidate/README.md) | 28 Ekim 2026. **İnceleme adayıdır; üretim, güvenli kullanım veya tam sığma onayı değildir.** KiCad projesi, PCB, şema, seçili beş parça. |
| [health-logic-power](health-logic-power/README.md) | Gerçek C++ kaynak, testler ve test raporu. Bu yeni bileşen, sağlık logic beslemesi için PRE edinme, kapalı başlangıç kontrolü, logic açma, arayüz etkinleştirme, sürekli denetim … |
| [local-modem-power-route](local-modem-power-route/README.md) | KiCad projesi ana295 parçanın konumunu, footprintini, değerini ve şematik bağlantılarını korur. Sağlık45 ve kamera65 ile toplam405 PCB referansı değişmez. Batarya/servo/kapalı k… |
| [lte-flexible-power](lte-flexible-power/README.md) | 47 × 41 × 9,85 mm kasa ve kordon/toka dahil en fazla 60 g hedefi için beş yerel yerleşim seçeneği hazırlandı. **Tam devre yerleşimi çözülmedi.** Güç elektroniği, batarya ve fizi… |
| [mcu-bypass-vdda2](mcu-bypass-vdda2/README.md) | **12 parçalık saat/besleme grubu KiCad'de doğrulandı; bütün kartın bu koşullarla sığması henüz doğrulanmadı.** U201 işlemci, yedi besleme kondansatörü, Y201 kristal, L202 seri e… |
| [merged-power-host](merged-power-host/README.md) | v45 ana kart KiCad projesi · bağımsız kontrol · port yerleşimi · nominal mekanik ekran. |
| [merged-sim-power-placement](merged-sim-power-placement/README.md) | Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi **47 × 41 × 9,85 mm**, kordon ve toka dahil kütle sınırı **60 g**. Bu aday bu koşulları değiştirme… |
| [merged-sim-power-routing](merged-sim-power-routing/README.md) | KiCad projesi · altı bakır katmanının çizimi · bağımsız native kontrol. |
| [parallel-bulk-candidate](parallel-bulk-candidate/README.md) | 27 Ekim 2026. **İnceleme adayıdır; üretim veya besleme uygunluğu onayı değildir.** KiCad projesi, PCB, şema. |
| [power-blade-prototype](power-blade-prototype/README.md) | 9 referanslı KiCad elektrik prototipi · çakışma çizimi · native denetim · mekanik denetim |
| [power-groups](power-groups/README.md) | **Tarihsel çalışma:** Yeni kompakt varyant dört grubun geometrisini yeniden düzenleyip tüm zorunlu grupları aynı ön yerleşime aldı: 200 içeride / 54 dışarıda. Aşağıdaki başarısı… |
| [power-groups-compact](power-groups-compact/README.md) | **Daha yeni çalışma:** Grupları birlikte hareket ettiren varyant 210 içeride / 44 dışarıda sonucuna ulaştı. Buradaki 200/54 dosyası karşılaştırma başlangıcı olarak korunur. |
| [power-groups-refined](power-groups-refined/README.md) | 47 × 41 × 9,85 mm gövde hedefindeki ön yerleşim **200 → 210 gerçek footprint** oldu. **44 footprint hâlâ dışarıda:** 41 gerekli R/C ve gerçek ayak izleri henüz uygulanmamış J2/J… |
| [power-host-routing](power-host-routing/README.md) | KiCad projesi · bağımsız native kontrol · temizlik · adacık incelemesi. |
| [thin-ferrite-candidate](thin-ferrite-candidate/README.md) | 28 Ekim 2026. **Alternatif inceleme adayıdır; çalışan cihaz, filtre eşdeğerliği veya üretim onayı değildir.** KiCad projesi, PCB, şema, seçili parçalar. |
| [under-battery-health](under-battery-health/README.md) | KiCad projesi **17 ×25 ×0,30 mm** bir alt kart adayıdır. Mevcut MAX86141/MAX32664C, LED/iki fotodiyot, beslemeler ve LIS2DW12 dahil **44 sağlık referansı, 166 pin bağlantısı, de… |
| [vdd-filter-route](vdd-filter-route/README.md) | KiCad projesi ana295 referansı korur; sağlık45 ve kamera65 ile toplam405 PCB referansı değişmez. Batarya, servo ve kapalı kamera ana gövdede; 47 ×41 ×9,85 mm ve kordon/toka dahi… |
| [wider-modem-power](wider-modem-power/README.md) | 28 Ekim 2026. **İnceleme adayıdır; besleme, güvenli kullanım veya üretim onayı değildir.** KiCad projesi, PCB, şema. |

## eSIM

6 konu.

| Konu | Açıklama |
|---|---|
| [compact-esim](compact-esim/README.md) | **6 Ekim devam çalışması:** 24 ped ve bağlantı yolları bulunan ayrı inceleme kartı eklendi. ERC/DRC ve yol bağlantısı denetlendi; A1 yönü ve üretim süreci hâlâ doğrulanmadı. Aşa… |
| [esim-mff2-group](esim-mff2-group/README.md) | Hedef **47 × 41 × 9,85 mm ve kordon dahil en fazla 60 g**. Bu çalışma, önceki gerçek MFF2 modelini değişmeyen devreyle daha küçük bir arama problemine dönüştürür. U604, C614 ve … |
| [esim-mff2-placement](esim-mff2-placement/README.md) | PICO-1 devresindeki U604 artık küçük WLCSP alan kutusuyla temsil edilmiyor. Bu ayrı çalışmada mevcut **ST4SIM-200M MFF2 mühendislik footprint’i**, sekiz pedi ve devre bağlantıla… |
| [esim-wlcsp-escape](esim-wlcsp-escape/README.md) | **Bu 8 × 8 mm kart, ST4SIM-300M WLCSP24 pedlerinden bağlantı çıkarmayı inceleyen ayrı bir KiCad çalışmasıdır. Ana bileklik kartına uygulanmadı; üretime hazır değildir.** Hedef g… |
| [sim-host-routing](sim-host-routing/README.md) | Batarya, servo ve kapalı kamera **tamamen ana gövdede** kalacak. Kordonda batarya bölmesi yok. Kapalı gövde hedefi **47 × 41 × 9,85 mm**, kordon/toka dahil kütle hedefi **en faz… |
| [vertical-esim](vertical-esim/README.md) | Aynı ST4SIM-200M/MFF2 ve altı pasifi, batarya ile servo arasındaki boşlukta dik duran **15 × 6 × 0,4 mm** karta taşıdım. Kasa tabanı oyulmadı. Kontrol edilen rezervlerde taban, … |

## Sağlık ve sensörler

5 konu.

| Konu | Açıklama |
|---|---|
| [health-host-main](health-host-main/README.md) | Ana KiCad projesi, **295 ana +45 sağlık +65 hareketli kamera =405 PCB referansı** olan yeni inceleme düzenidir. Sağlık projesi ve hareketli kamera projesi dondurulmuş girdilerdi… |
| [lis2dw12-fifo-driver](lis2dw12-fifo-driver/README.md) | Gerçek C++ kaynak,hata testleri,rapor. Bu bileşen yeni LIS2DW12 şemasının yazılım yolunu ilerletir; **mevcut STM32 uygulamasına/HAL I²C sahibine henüz bağlanmadı.** Cortex-M33 ç… |
| [tmag3001-pair-acquisition](tmag3001-pair-acquisition/README.md) | Yeni sürücü bileşeni, 0x34 ve 0x37 adreslerindeki sensörlerden X/Z ölçüm çifti alır. **Gerçek STM32 HAL/scheduler bağlantısı ve milimetre kalibrasyonu henüz yoktur.** Güncel `Re… |
| [vitals-integrated-module](vitals-integrated-module/README.md) | **Bu değişim tek başına yeterli değil.** Güncel v25 kartın 44 sağlık parçasının avluları native KiCad dosyasından yeniden okundu. Sağlık donanımının tamamına sıfır alan verip ön… |
| [wrist-vitals](wrist-vitals/README.md) | 22 Ekim 2026: Ergonomi, nabız ve saturasyon kapsamda. Mevcut 310 parçalı native devre incelendi; bu sensörler henüz kartta yok. Önceki servo/kamera, batarya gövdede, tek 24 mm k… |

## Ses

3 konu.

| Konu | Açıklama |
|---|---|
| [audio-wlp-candidate](audio-wlp-candidate/README.md) | **47 × 41 × 9,85 mm gövde, kordon dahil ≤60 g hedefi için inceleme adayıdır. Tam sığma, üretim ve fiziksel ses doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Yeni … |
| [compact-speaker](compact-speaker/README.md) | **Koşullu aday; aktif hoparlör değiştirilmedi.** Hedef 47 × 41 × 9,85 mm, kordon dahil en fazla 60 g. Daha küçük hoparlör önceki küçük direnç/RF/DTR/J1/eSIM seçenekleriyle ayrı … |
| [speaker-metadata-corrected](speaker-metadata-corrected/README.md) | **47 × 41 × 9,85 mm / kordon dahil en fazla 60 g hedefi devam ediyor.** Bu proje, son 241 parçalı native kartın hoparlör bilgilerini düzeltir. Yerleşim sonucu veya yeni bir dona… |

## Yerleşim, paketleme ve mekanik arayüz

28 konu.

| Konu | Açıklama |
|---|---|
| [aligned-controls](aligned-controls/README.md) | **Bütün gerekli parçalarla yeni arama:** 183 girdili çalışma, 128 bağımsız R/C dahil başlangıçtaki 151 rezerv çakışmasını 80’e indirdi. Sekiz yakınlık kuralı korundu. Aday geçer… |
| [assembly-clearance](assembly-clearance/README.md) | **Sonraki denetim:** Bu incelemenin üç düğmesi de alt yüzde kalmıştı. Güncel beş yükseklik kurallı çalışma bu eksikliği giderir; 223 içeride / 31 dışarıda sonucu verir. Aşağıdak… |
| [body-full354](body-full354/README.md) | 24 Ekim 2026. Bu çalışma, v24 kristal eklenmiş **gerçek354 referanslı devreyi**, önceki310 parçalı yerleşim modeline taşır. Alan eksikliği hesabının yalnız310 parçaya dayanması … |
| [clock-gnss-placement](clock-gnss-placement/README.md) | **Bu bir yönlendirilmemiş KiCad yerleşim çalışmasıdır; üretim kartı değildir.** Önceki 210/44 incelemesinde kristalin iki yük kondansatörü ve GNSS'in iki besleme kondansatörü dı… |
| [combined-compact](combined-compact/README.md) | **47 × 41 × 9,85 mm**, kordon dahil **60 g** hedefi için mevcut küçük parça seçenekleri tek KiCad inceleme kartında birleştirildi. Aktif devre ve firmware değiştirilmedi; tam sı… |
| [compact-interfaces](compact-interfaces/README.md) | J301 (GNSS) ve J601 (LTE) için **I-PEX 20449-001E-03 / MHF4** adayları ayrı inceleme PCB'sine eklendi. Eksik WiFi bağlantısı J202 de aynı ayak iziyle, şemadaki RF/GND ağlarına b… |
| [compact-interval-placement](compact-interval-placement/README.md) | Gövde hedefi **47 × 41 × 9,85 mm**, kordon/toka dahil ağırlık hedefi **en fazla 60 g**. Bu çalışma 237 parçalı KiCad adayının sayısal yerleşim aramasını değiştirir. Devrede, par… |
| [compact-passives](compact-passives/README.md) | 63 direnç için Panasonic ERJ1RH ailesinden **10 gerçek parça numarası** doğrulandı ve ayrı KiCad inceleme kartına işlendi. Dirençlerin nominal değerleri ve pin-net eşleşmeleri k… |
| [dynamic-flex-spiral](dynamic-flex-spiral/README.md) | 25 Ekim 2026. Önceki düz boyun/sabit kuyruk varsayımındaki uzama gereğini karşılamak üzere, menteşeX'e paralel6,5mm genişlikte, YZ düzleminde şekil değiştiren bir spiral bölüm o… |
| [face-corrected-placement](face-corrected-placement/README.md) | Hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **en fazla 60 g**. Bu çalışma, 237 parçalı mevcut KiCad adayının yerleşim aracını düzeltir. Devrede parça silinmedi; PCB üzerindek… |
| [fixed-plane-capacity](fixed-plane-capacity/) |  |
| [flex-lap-candidate](flex-lap-candidate/README.md) | **Güncel hedef 47 × 41 × 9,85 mm, tek asimetrik kordon dahil ≤60 g. Bu klasör inceleme adayıdır; tam yerleşim, üretim veya fiziksel çalışma doğrulanmadı.** |
| [four-layer-thin-main](four-layer-thin-main/README.md) | Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde 47 × 41 × 9,85 mm; tek asimetrik 24 mm kordon ve toka dahil 60 g hedefi korunur. Kordonda batarya yoktur. |
| [front-middle-placement](front-middle-placement/README.md) | **206 gerçek footprint içeride / 48 dışarıda; üretim kartı değildir.** Önceki 205/49 yerleşimine göre net bir parça daha sığdı. 254 geometrinin/netin korunduğu ve içerideki 903 … |
| [front-socket-clearance-moving](front-socket-clearance-moving/README.md) | KiCad proje, PCB, iki yüz yerleşimi, native denetim, 15 hacim sorgusu. |
| [functional-neighborhood](functional-neighborhood/README.md) | **47 × 41 × 9,85 mm kasa hedefi için yönlendirilmemiş KiCad incelemesidir. Üretim kartı değildir.** Kristal/GNSS koşullu önceki 199/55 yerleşimi, aynı problem ve parça geometril… |
| [guard-fit-mount](guard-fit-mount/README.md) | Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve toka dahil hedef en fazla 60 g. Bu çalışma hedefleri do… |
| [hard-functional-clusters](hard-functional-clusters/README.md) | **U201 işlemcisi, C201 ve C202 artık arama sırasında birbirinin üstüne yerleşemiyor.** Mevcut parça geometrileri ve elektriksel yakınlık sınırları korunur. Bu çalışma 47 × 41 × … |
| [input-feedback-fit](input-feedback-fit/README.md) | Ana açıklama ve sınırlar. |
| [joint-placement](joint-placement/README.md) | 47 × 41 × 9,85 mm gövdedeki L biçimli kart için 80 deterministik sıralama denendi. En iyi sonuçta **143 gerçek footprint içeride, 109 footprint dışarıda**. 107 parça için yer bu… |
| [lowered-main-datum](lowered-main-datum/README.md) | Batarya, servo ve kapalı kamera ana gövdede kalır; 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri korunur. Yeni fiziksel numune gerektiren ölçümler yapılmış gibi kabul ed… |
| [lte-bypass-packing](lte-bypass-packing/README.md) | Bu ayrı KiCad çalışması 47 × 41 × 9,85 mm hedefini kullanır. Altı modem besleme kondansatörü, modemin VBAT42/43 pedlerinin arkasında alt yüze sabitlendi. İşlemci U201 alt yüzde … |
| [mcu-bypass-placement](mcu-bypass-placement/README.md) | **İşlemci ve yedi kondansatörün ayrı KiCad yerleşimi doğrulandı; bu koşulları sağlayan bütün kart henüz doğrulanmadı.** Önceki 205/49 ve sonraki 206/48 yerleşimleri yeni dokuz M… |
| [raised-board](raised-board/README.md) | **Sonuç:** Üç yeni katalog adayı incelendi; hiçbiri aktif pilin yerine alınmadı. Pili ve modemi yükseltilmiş kartın altında yan yana tutmak, üst yüzde alan açabilir. Ancak iki k… |
| [static-main-flex-reservation](static-main-flex-reservation/README.md) | Üst ana kart ile alt kart bölgesi arasına sabit bir FPC için geometrik güzergâh bulundu. **Bu bir elektriksel bağlantı, tamamlanmış kart ayrımı veya üretim onayı değildir.** Bat… |
| [switch-clearance](switch-clearance/README.md) | Sonraki motor bağlantısı incelemesi, sol/sağ lehim pedlerine kenar konumu kısıtı ekler. Aşağıdaki sonuç bu ek kısıttan önceki karşılaştırmadır. |
| [thicker-main-core-screen](thicker-main-core-screen/README.md) | Batarya, servo ve kapalı kamera ana gövdede; 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri korunur. Bu çalışma mevcut üretim uyumsuzluğuna karşı daha kalın PCB'yi ve kam… |
| [upper-flex-clearance](upper-flex-clearance/README.md) | v53 KiCad projesi, v49'dan türetilen yeni araştırma adayıdır. Üst esnek bağlantı kanadındaki üç courtyard örtüşmesi giderildi. **Gerçek FPC uçları, kart ayrımı veya çalışan bağl… |

## PoC ve maliyet

13 konu.

| Konu | Açıklama |
|---|---|
| [bank-pocket-clearance](bank-pocket-clearance/README.md) | 28 Ekim 2026. **KiCad inceleme adayı; üretime hazır değildir.** Proje, PCB, şema. |
| [v60-cost-turkey](v60-cost-turkey/README.md) | Tarih: 1 Kasım 2026. Hesap: v60_cost_mass_turkey.py → v60-cost-mass-turkey.json. Kur: 1 $ = 49,94 TL (1 Kasım 2026). |
| [v61-drive-haptics-vitals](v61-drive-haptics-vitals/README.md) | Tarih: 2 Kasım 2026. |
| [v62-cost-down](v62-cost-down/README.md) | Tarih: 2 Kasım 2026. Hesap: v62_cost_down.py → cost-down.json. Kur: 49,94 TL/$. |
| [v63-optimal-build](v63-optimal-build/README.md) | Tarih: 3 Kasım 2026. Hesap: v63_optimal_build.py → optimal-build.json. Yazılım kuralı: LoadArbiter.h, test: load_arbiter_test.cpp. |
| [v64-esp32-host](v64-esp32-host/README.md) | Tarih: 3 Kasım 2026. |
| [v65-tedarik-turkiye](v65-tedarik-turkiye/README.md) | Tarih: 5 Kasım 2026. Kaynak: v64 ana kart (build-report.json) + v63 seçimi + v62 teklif listesi. Kur: 49,94 TL/$. |
| [v66-ucuz-yapim](v66-ucuz-yapim/README.md) | Tarih: 5 Kasım 2026. Hesap: v66_cheap_build.py → cheap-build.json. Çıkış noktası: v62 tam sürüm (single-unit.json). Fiyat kaynakları: v65 tedarik listesi. Kur 49,94 TL/$. |
| [v67-butce-10bin](v67-butce-10bin/README.md) | Tarih: 5 Kasım 2026. Hesap: v67_budget_10k.py → budget-10k.json. Kur 49,94 TL/$. |
| [v68-poc](v68-poc/README.md) | > **Baskıya hazır kasa (v73):** STL'ler baskı yönünde, desteksiz, tek tablada ≈45 g PETG. Tambur ve servo artık birlikte takılabiliyor (U yuvası). Isıl dişli yerine M2 vida doğr… |
| [v71-poc-3000](v71-poc-3000/README.md) | Tarih: 6 Kasım 2026. Hesap: v71_poc_budget.py → budget.json. Kasa: mechanical/v71-poc-3000. |
| [v72-poc-stok](v72-poc-stok/README.md) | Tarih: 6 Kasım 2026. Hesap: v72_poc_stock_budget.py → budget.json. Kasa: mechanical/v72-poc-stok. Önceki: v71. |
| [v74-poc-malzeme](v74-poc-malzeme/README.md) | Tarih: 26 Kasım 2026 (stok taraması 23 Kasım; ilk taslak: 7 Kasım 2026). Dosyalar: REHBER-PoC-malzeme-listesi.xlsx · REHBER-PoC-malzeme-listesi.pdf (17 sayfa A4, 59 tıklanabilir… |

## Diğer araştırmalar

37 konu.

| Konu | Açıklama |
|---|---|
| [android-cellular-settings](android-cellular-settings/README.md) | Güncel APK `0.4-cellular-setup-prototype` (sürüm kodu 4, Android 8+), telefonsuz okuma için gerekli APN, HTTPS hizmet alan adı, erişim anahtarı ve CA sertifikasını USB üzerinden… |
| [android-usb-route](android-usb-route/README.md) | Bu dosyanın test sayıları rota aktarımının eklendiği sürüme aittir. Güncel APK `0.4-cellular-setup-prototype`; APN/hizmet ayarlarının aktarımı daha sonra eklenmiştir. |
| [bias-consolidation](bias-consolidation/README.md) | **6 Ekim yerleşim devamı:** Çözümleyicide sayısal ön/arka yüz düzeltmesi ve yeni arama. Bu klasördeki 50 saniyelik eski kayıt tarihsel olarak korunur; yeni kontrol 179 girdiyi d… |
| [bootstrap-shift-candidate](bootstrap-shift-candidate/README.md) | **Hedef 47 × 41 × 9,85 mm; kordon ve toka dahil ≤60 g. Tam sığma, üretim ve fiziksel çalışma doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Bu dosya 241 parçalı de… |
| [charge-contacts](charge-contacts/README.md) | Hedef gövde **47 × 41 × 9,85 mm**, kordon dahil sınır **60 g**. Bileklikte iki düz PCB teması, dışarıdaki deney düzeneğinde iki yaylı prob önerilir. Bu çalışmada gerçek pad/net … |
| [corner-search](corner-search/README.md) | Bu klasör, aynı iki yükseklik kuralıyla arama yöntemini karşılaştırır. **Güncel montaj çalışması değildir:** üç düğmenin üst yüz zorunluluğu burada uygulanmaz. Bunun için beş yü… |
| [gnss-utc](gnss-utc/) |  |
| [host-button-relocation](host-button-relocation/README.md) | Tarih: 1 Kasım 2026 |
| [host-core-cluster](host-core-cluster/README.md) | KiCad projesi · F/B çizimi · 16 parçalık BOM · güncel parça konumları. |
| [host-mcu-inside](host-mcu-inside/README.md) | Ana KiCad adayı: rehber-v47-mcu-inside.kicad_pro. Gerçek B katmanı çizimi. |
| [lte-inductor-2520](lte-inductor-2520/README.md) | **241 parçalı ayrı KiCad projesi hazır; tam sığma ve elektriksel uygunluk henüz doğrulanmadı.** DFE252012F-R47M=P2, önceki 2016 boyutlu bobinden biraz büyük; akım ve direnç değe… |
| [lte-small-inductor](lte-small-inductor/README.md) | **Tam yerleşim bulunmadı; bobin elektriksel olarak onaylanmadı.** Bu ayrı çalışma, L2'yi DFE201612E-R47M=P2 ile değiştirmenin alan etkisini gösterir. Mevcut üretim adayı ve firm… |
| [modem-ca](modem-ca/) |  |
| [modem-clock](modem-clock/) |  |
| [modem-tolerance](modem-tolerance/README.md) | **U601 çevresindeki montaj alanı büyütüldü ve dört çakışma giderildi.** Kamera güç gruplarındaki 16 kondansatör yakınlığı korunur. Yeni sonuç **226 gerçek footprint içeride / 28… |
| [motor-dqn-candidate](motor-dqn-candidate/README.md) | **Hedef gövde 47 × 41 × 9,85 mm; kordon ve toka dahil ≤60 g. Tam devre yerleşimi, üretim ve fiziksel çalışma henüz doğrulanmadı.** KiCad 9'da `rehber-pico1.kicad_pro` açılır. Ye… |
| [motor-egress](motor-egress/README.md) | Sonraki pasifleri birlikte yerleştirme çalışması aynı boyut ve motor bölgesi kurallarıyla 238/16 sonucunu verdi. Aşağıdaki 217/37 yerleşim, karşılaştırma kaydı olarak korunur. |
| [neighborhood-repair](neighborhood-repair/README.md) | **Tam yerleşim hâlâ çözülemedi; 65 çakışma ve 25,820026 mm² toplam kesişim alanı korunuyor.** Bu çalışma yeni alan eklemez, hiçbir parçayı veya boşluk payını küçültmez. Hedef 47… |
| [no-wake-button](no-wake-button/) |  |
| [passive-pool](passive-pool/README.md) | 47 × 41 × 9,85 mm kasa hedefinde, parça boyutları ve montaj boşlukları korunarak **238 gerçek footprint içeride / 16 dışarıda** sonucu elde edildi. Önceki motor bölgesi yerleşim… |
| [passive-repack](passive-repack/README.md) | Önceki motor bağlantı yerleşimindeki büyük parçalar ve bütün RF/delik rezervleri aynı konumda tutuldu. 193 direnç/kondansatör sökülüp geometrik kutu modeliyle yeniden dağıtıldı.… |
| [pico1-candidate](pico1-candidate/README.md) | Güncel hedef **47 × 41 × 9,85 mm**, kordon ve toka dahil **en çok 60 g**. Bu klasör, bu hedef için hazırlanan ayrı bir elektrik devresi adayıdır. **Tam yerleşim veya üretime haz… |
| [precision-probe-candidate](precision-probe-candidate/README.md) | **47 × 41 × 9,85 mm gövde, kordon dahil ≤60 g hedefi için koşullu donanım adayıdır. Tam yerleşim, yollar ve fiziksel uygunluk doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro… |
| [read-aim](read-aim/) |  |
| [read-voice](read-voice/) |  |
| [rear-rf-main](rear-rf-main/README.md) | Batarya, servo ve kapalı kamera ana gövdede kalır; kapalı 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri değişmez. Tek 24 mm genişliğinde 55/145 mm asimetrik kordon korunur. |
| [resistor-array-candidate](resistor-array-candidate/README.md) | KiCad projesini aç · Şema · PCB · BOM · Ölçekli karşılaştırma |
| [sccb-yzp-candidate](sccb-yzp-candidate/README.md) | 47 × 41 × 9,85 mm gövde ve kordon dahil ≤60 g hedefi için yeni tam devre adayıdır. **Tam yerleşim, üretim ve fiziksel çalışma doğrulanmadı.** |
| [service-pad-candidate](service-pad-candidate/README.md) | 47 × 41 × 9,85 mm hedefi için J201 programlama/servis alanı küçültüldü. **242 parçalı tam devre şeması ve PCB adayı vardır; tam yerleşim ve bakır yollar tamamlanmamıştır.** Bu d… |
| [slider-calibration](slider-calibration/README.md) | SliderCalibration.h, iki TMAG3001A1 ham X/Z örneğini, **ileride fiziksel ölçümlerle oluşturulacak bir tablo** üzerinden 0–9 mm giriş konumuna çevirecek matematik katmanıdır. Üre… |
| [slider-feedback-circuit](slider-feedback-circuit/README.md) | KiCad projesini aç, PCB, ana şema, 358 elemanlı BOM. Bu sürüm mevcut tam devreye iki Hall sensörü ve iki kondansatör ekler. **Kart üretime hazır değildir; yeni parçalar PCB düze… |
| [slider-magnetic-study](slider-magnetic-study/README.md) | Önceki STM32 sürümü, kayabilir kavramanın girişini kamera açısından bağımsız ölçmeyi gerektirir. Bu çalışma eksik sensör donanımı için iki Hall sensörlü bir adayın alan ve hata … |
| [supervisor-drv-candidate](supervisor-drv-candidate/README.md) | U202, TPS3808G33DBVR yerine **TPS3808G33DRVR** kullanacak biçimde yeniden çizildi. Önceki turda saptanan pil esnek devresi çakışmasını çözmek için, entegre ve C210 besleme konda… |
| [tactile-evpbb-candidate](tactile-evpbb-candidate/README.md) | **Sonraki uyumluluk düzeltmesi:** OV3660 / 1,5 V birleşik aday, bu modelin OV3660 mekanik zarfı ile OV2640 besleme/yazılımı arasındaki farkı giderir. Bu klasör tarihsel OV2640 e… |
| [thin-fixed-main](thin-fixed-main/README.md) | KiCad ana proje, **295 parçalı ana kartın0,40mm/altı bakır katmanlı inceleme adayıdır**. Sağlık45 ve kamera65 kartlarıyla devre düzeni405 PCB referansı olarak kalır. Kapalı47 ×4… |
| [txu-dtr-candidate](txu-dtr-candidate/README.md) | Bu klasör, 47 × 41 × 9,85 mm hedefi için küçük paket incelemesidir. **Aktif devredeki U704–U707 hâlâ TXU0104RUTR'dir.** Aday ayak izi aktif kitaplık tablosuna bağlanmadı; satın … |
| [v57-decisions](v57-decisions/README.md) | Tarih: 1 Kasım 2026. Kullanıcı bütün kararları tasarıma bıraktı. Öncelik sırası: kullanıcı güvenliği ve ergonomi > su/darbe dayanımı > maliyet > ağırlık/boy (sınırlar korunarak). |
