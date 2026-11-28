# STM32U575 için ilk gerçek hedef derlemesi

[Kaynak](../../../../firmware/stm32u575/RehberU575Baseline/main.c), [ARM ELF](../../../../release/firmware/stm32u575-baseline/rehber-u575-baseline.elf), [BIN](../../../../release/firmware/stm32u575-baseline/rehber-u575-baseline.bin), [native ve test denetimi](baseline-native-check.json).

Hedef gövde **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Bu sürüm yerleşim, ağırlık veya pil ömrü doğrulaması değildir. KiCad'ın mevcut 248 parçalı STM32U575 adayına bağlı başlangıç altyapısıdır.

**Cortex-M33 ARM hedefinde gerçek derleme:** Arm GNU Toolchain 13.3.Rel1 / gcc 13.3.1, hard-float ABI. 7.620 bayt flash ikilisi; 12 bayt başlangıç verisi, 24 bayt BSS, ayrıca 4.096 bayt linker heap/stack rezervi ve 4 bayt hizalama. `size` çıktısındaki 4.124 bayt BSS bu rezerv/hizalamayı da içerir; çalışma zamanı toplam stack ihtiyacı ölçülmedi. ELF/HEX/BIN flash içerikleri, reset vektörü, 0x20030000 başlangıç stack adresi ve gerçek ARM makine türü bağımsız kontrol edildi.

İlk sürümün davranışı:

- KiCad U201 netlist'iyle **39 işlev pin–ağ**, 38 normal GPIO bağlaması eşleşir. NRST, GPIO değildir. SWD ve BOOT0 değiştirilmez.
- 12 başlangıç çıkışı LOW yazıldıktan sonra output moduna alınır ve okunur: IOX reset, modem isteği, ana dönüştürücü, şarj izni, iki motor, modem TX/RTS, kamera XCLK ve üç ses hattı. Okuma uyuşmazlığı başlatmayı durdurur. Bu yalnız başlangıç işlevi; çalışan modem oturumunun acil güç kesme yöntemi değildir.
- Kamera veri/senkron, ADC, USB ve I2C uçları başlangıçta analog/yüksek empedans; düğmeler, PG ve RX/CTS input. Kamera/modem/motor başlatılmaz; hiçbir çevresel AF seçilmez.
- İç LDO, VOS1, MSI 4 MHz / PLL M1 N80 R2 ile **160 MHz ayarı** ve flash latency 4. Bu devrede SMPS pinleri GND olduğundan ST Nucleo örneğinin SMPS seçimi kullanılmaz.
- SysTick/debugger durum kaydı ve kesmeler arasında WFI var. STOP modu, tam düşük güç politikası veya ölçülmüş tüketim yok.

Saat ayarı [ST'nin resmi U575 GPIO örneğine](https://github.com/STMicroelectronics/STM32CubeU5/blob/ed6c4b1e964bc617e96c98c78c1040ecb700604f/Projects/NUCLEO-U575ZI-Q/Examples/GPIO/GPIO_IOToggle/Src/main.c) dayanır; besleme bu kart için LDO'dur. CMSIS/HAL/Core kaynakları resmi ST depolarından sabit commit'lerle alındı; lisansları `sources/` içinde korunur. `sdk-source-check.json` URL, commit ve SHA256 kayıtlarını içerir.

Gerçek uygulama C kaynaklarına bağlı host testlerinde **6 saat/hata + 13 başlangıç/readback senaryosu** ASan/UBSan ile geçti; donanım HAL çağrıları taklit edildi. ptrace ortamında LeakSanitizer kapatıldı; bu testlerde heap tahsisi yok. Saat/pin seviyeleri fiziksel ölçülmedi.

Derleme komutları, kaynaklar pakette mevcutken:

```
python3 scripts/hardware/prepare_v11_u575_baseline_pins.py
python3 scripts/firmware/build_v11_u575_baseline.py
python3 scripts/tests/check_v11_u575_baseline.py
```

Derleyici `/tmp/rehber-stm32-arm/bin/` yolunda beklenir. Resmi [Arm öğrenme sayfasındaki](https://learn.arm.com/learning-paths/embedded-and-microcontrollers/mlek/build/) 13.3.Rel1 Linux x86_64 arm-none-eabi arşivi buraya ilk dizin çıkarılarak açılır; indirilen arşivin SHA256 değeri `target-build-check.json` içinde kayıtlıdır. Sistem paketi kurulmadı. `fetch_v11_u575_sdk.py` aynı sabit ST commit'lerini geri yükler; paket içindeki kaynaklar için tekrar indirme gerekmez.

**Bu tamamlanmış yardımcı bileklik firmware'i değildir.** Kamera/JPEG/DCMI/DMA, OCR aktarımı, Nordic UART/güç denetleyicisi, I2C/IOX, ADC kalibrasyonu, navigasyon, motor PWM, ses, USB/Android ve kalıcı ayar/rota işlemlerinin STM32 portu açık. Önceki ESP32/Nordic/Android kaynak ve gerçek ikilileri korunur.

Linker **TZEN=0 / bootloader yok** sözleşmesiyle 0x08000000 flash ve ilk 192 KiB SRAM1'i kullanır. Cihazın option byte'ları okunmadı/değiştirilmedi; cihaza yükleme yapılmadı. Tam SRAM/DMA/TrustZone/USB tasarımı henüz doğrulanmadı. Tam PCB yolları/HDI/3D montaj, fiziksel toplam ağırlık/pil ömrü ve Türkiye IMEI/eSIM/operatör kabulü açık.

Paralel yerleşim araştırmasının canlı 97427 oturumu henüz işlem sonu raporu vermedi; son ara amaç değeri 16, bağımsız doğrulanmış yerleşim değildir. Son doğrulanmış araştırma ipucu 25 çakışmalıdır; PCB’ye uygulanmamıştır.
