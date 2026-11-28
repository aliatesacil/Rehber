# STM32U575 modem güç kontrolü ve bağımsız GNSS host sürümü

Hedef gövde **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. [Güncel KiCad](../stm32u575-neighbor-release/full-candidate/rehber-v11-u575-3v3.kicad_pro) 248 parça / ERC 0 / DRC 262 / 499 açık durumundadır. Bu sürüm yeni işlemciye yazılım portunu ilerletir; tam yerleşim, fiziksel sığma, ağırlık veya pil ömrü doğrulaması değildir.

[Uygulama kaynağı](../../../../firmware/stm32u575/RehberU575NrfHost/main.cpp), [gerçek Cortex-M33 ARM ELF](../../../../release/firmware/stm32u575-nrf-host/rehber-u575-nrf-host.elf), [BIN](../../../../release/firmware/stm32u575-nrf-host/rehber-u575-nrf-host.bin), [bağımsız ikili/test denetimi](host-native-check.json), [pin–ağ denetimi](pin-binding-check.json).

İlk ARM başlangıç sürümünden ayrı yeni hedefin davranışı:

- Mevcut güç denetleyicisi, modem kimlik sorgusu ve RPOS2 GNSS istemcisi kaynakları önceki ESP32 hedefinden byte değişmeden taşındı. STM32 adaptörü bunların mantıksal pin kimliklerini yeni GPIO'lara bağlar. Modem dönüştürücüsünün `BB_EN` çıkışı PD0/C5 → U2 EN; ana güç anahtarının isteği PD4/D8 → U3 ON; IOX reset PG11/E9; PG girişi PD5/B6. 39 işlev pin–ağ ve 13 kullanılan çevresel pin bağlaması native XML/CSV/header ile kontrol edildi.
- I2C1 PG14/PG13 AF4, PCAL6416A 0x20 ve TPS63811 0x75; yalnız bu adreslere erişim. PCLK1 160 MHz için `TIMINGR=0xF0F8313B`, analog filtre açık, dijital filtre 0. Prescaler sonrası nominal düşük/yüksek süreleri 6/5 µs, veri setup/hold 1,6/0,8 µs. Bu değerler filtre ve hat kenar sürelerini içermez; fiziksel pull-up/kapasite/rise/fall ölçümü ve üretici zamanlama doğrulaması henüz yok.
- ADC1 14 bit, 20 MHz asenkron saat, offset/linearity kalibrasyonu; her ölçümde 4 VREFINT + 4 sinyal örneği. PB0/1/2 sırasıyla kanal 15/16/17. Resmi ST fabrika VREFINT değeri de 14 bit / 3 V olduğundan çözünürlük karışmaz. Native şemadaki 47k %1 / 47k %1 bölücüler için nominal oran kullanılır. Geçersiz/sature örnek, geçersiz fabrika değeri, 2,7–3,6 V dışında hesaplanan VDDA veya 5 ms'yi geçen toplam ölçüm reddedilir. Tolerans, gürültü ve sıcaklık hata bütçesi fiziksel doğrulanmadı.
- USART2 PA0/1/2/3 AF7, 115200 8N1, RTS/CTS, FIFO. Gönderim/alım sınırlı ve beklemesizdir; UART veya okuma hatası üst katmana iletilir. Başlatma hatasında kısmi HAL durumu temizlenir ve host TX/RTS LOW tutulur. Bu temizleme başka güç hatlarını kendiliğinden kesmez. Fiziksel FIFO/CTS davranışı henüz ölçülmedi.
- Açılışta basılı READ düğmesi oturum başlatmaz. Taze, 20 ms doğrulanmış READ kenarı güç sırasını başlatır. Ready durumundan 500 ms sonra yalnız kimlik sorgusu `AT+CGMM`; nRF9151 eşleşince GNSS `AT#RPOS2` protokolü. STOP, kimlik/iletişim hatası veya besleme hatası mevcut izolasyon ve güç kapama sırasına gider; PG takılı kalırsa güç kesmek yerine Held durumuna geçer.
- Konum ancak ilerleyen iki GNSS epoch'u, yaş/doğruluk/uydu denetimleriyle yayımlanır. Geçersiz veya eski konumda debugger kaydı fix=false ve koordinatlar sıfır olur. UTC yalnız modemden gelen geçerli UTC ile işaretlenir. Telefon gerekmez; fiziksel uydu fix'i veya iki MCU haberleşmesi test edilmedi.

İç LDO/VOS1, MSI 4 MHz / PLL M1 N80 R2 ve 160 MHz ayarı korunur. SWD/BOOT0 değiştirilmez. C++ statik nesne başlatma kaydı ve ARM reset yolunda `__libc_init_array` → main sırası denetlendi. SysTick/WFI var; STOP modu ve tamamlanmış düşük güç politikası yok.

Arm GNU 13.3.Rel1, Cortex-M33 hard-float, resmi sabit ST CMSIS/HAL/Core kaynaklarıyla derlendi. **60.912 bayt flash**, 1.776 bayt başlangıç verisi, 1.592 bayt BSS; ayrıca 4.096 bayt linker heap/stack rezervi. `size` data=1.780 sayısı 4 bayt C++ init-array kaydını da içerir. BSS=5.688 sayısı 4.096 bayt rezervi de içerir. ELF/HEX/BIN flash içerikleri ve 0x20030000 başlangıç stack adresi eşleşir. `_sbrk` 1.024 bayt heap sınırına bağlandı; en az 3.072 bayt stack alanını aşamaz. Gerçek çalışma stack ihtiyacı ve libc tahsis davranışı ölçülmedi. Kesme rutinleri bellek tahsisi yapmamalıdır.

Bilgisayarda gerçek kaynaklarla ASan/UBSan test sonuçları:

- 4.174 entegrasyon/pin sınırı/hata senaryosu; bunların 4.162'si tek bir güç döngüsündeki her HAL sınırı işlemini bir kez başarısız kılar. Yazma etkisi oluşup ACK başarısız olabilir. Güç kesmeden önce izolasyon denetlenir. Kısmi UART, düğme sıçraması/eşzamanlı STOP, sayaç taşması, yanlış modem, eski/bozuk/kayıp konum, düşük gerilim, servis aralığı ve takılı PG kapsanır.
- 22.975 ADC dönüşüm karşılaştırması; bağımsız kayan nokta oracle'u ve geçersiz sınırlar. Bunlar fiziksel ADC ölçümleri değildir.
- 56 gerçek `transport_hardware.cpp` senaryosu; HAL ve register etkileri taklit edilerek başlangıç/I2C/ADC/UART hata temizleme ve süre/işlem sınırları kontrol edilir. Testteki HAL sabitleri semantik token'lardır; gerçek register sayısal değerleri resmi SDK ile ARM derlemesinde kullanılır. FIFO ve kesme donanımı simülasyonu yapılmaz.
- 38 heap sınırı/taşma/küçültme kontrolü. Helper denetimi libc veya stack çalışma testi değildir.

LeakSanitizer ptrace ortamı nedeniyle kapalıdır. Entegrasyon fixture'u STL heap kullanır; MCU heap/stack ölçümü yerine geçmez. Hiçbir ikili cihaza yüklenmedi.

Kaynaklar ve derleyici hazırken yeniden üretim:

```
python3 scripts/firmware/build_v11_u575_nrf_host.py
python3 scripts/firmware/check_v11_u575_nrf_pins.py
python3 scripts/tests/check_v11_u575_nrf_host.py
```

Derleyici yolu ve SDK geri yükleme [korunmuş başlangıç aşamasında](../stm32u575-firmware-baseline/README.md) açıklanır. Yeni sürüm önceki kaynak, test, KiCad ve ikilileri değiştirmez. Linker TZEN=0 / bootloader yok sözleşmesini ve ilk 192 KiB SRAM1 bütçesini kullanır; option byte'lar okunmadı/değiştirilmedi.

**Tam bileklik firmware'i tamamlanmadı:** kamera/DCMI/JPEG/DMA, OCR/TLS/eSIM bağlantı ayarları, rota/titreşim, ses, USB/Android ve kalıcı ayarlar bu STM32 uygulamasına henüz entegre değil. Önceki ESP32/Nordic/Android sürümleri korunur. Fiziksel RF/GNSS, Türkiye IMEI/eSIM/operatör kabulü, HDI yolları, tam 3D montaj, ≤60 g ve pil ömrü açık.

Yerleşim araştırmasının 97427 oturumu hâlâ işlem sonu raporu vermedi; ara amaç değeri 16, konumları bağımsız doğrulanmış yerleşim değildir. Son doğrulanmış ipucu 25 çakışmalıdır ve PCB'ye uygulanmamıştır. Tam sığma kanıtı yoktur.
