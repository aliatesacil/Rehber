# STM32U575 bağımsız GNSS, rota ve titreşim sürümü

[Uygulama kaynağı](../../../../firmware/stm32u575/RehberU575Navigation/main.cpp), [gerçek ARM ELF](../../../../release/firmware/stm32u575-navigation/rehber-u575-navigation.elf), [ikili/test denetimi](navigation-native-check.json), [motor register denetimi](motor-register-check.json), [pin–ağ denetimi](pin-binding-check.json).

Hedef **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Bu yazılım portu tam fiziksel sığma/ağırlık/pil ömrü doğrulaması değildir. [Güncel KiCad](../stm32u575-neighbor-release/full-candidate/rehber-v11-u575-3v3.kicad_pro) 248 parça / ERC 0 / DRC 262 / 499 açık. [Yeni yerleşim deneyi](../stm32u575-packing-checkpoints/README.md) 16 çakışmalıdır ve geçersizdir; PCB'ye uygulanmadı.

Bu hedef önceki STM32 modem/GPS sürümünden ayrı oluşturuldu. Onun I2C/14 bit ADC/UART RTS–CTS, LDO/VOS1/160 MHz, güç sırası, kimlik sorgusu ve RPOS2 GNSS bağlantısı korunur. Rota motoru, düğme hareketi ve Nordic konum → rota eşlemesi önceki portable kaynaklardan taşındı. HapticCues yalnız GPIO açıklama yorumunda uyarlandı; motor pin numaralarını yeni adaptör belirler.

**Rota yükleme henüz ürün arayüzü değildir:** `Rehber_LoadRouteRam(bytes,size)` native ELF'te korunmuş bir foreground servis girişidir. Yalnız başlatılmış uygulama ve modem Off durumunda geçerli CRC/koordinat/segment/dönüş kurallı RBR2 rota kabul eder. Rota RAM'dedir, resetle kaybolur. Firmware'de varsayılan veya uydurulmuş rota yoktur. Bu giriş USB sürücüsü, Android yükleme bağlantısı veya kalıcı depolama sağlamaz; bunlar açık port işleridir. ISR veya eşzamanlı sahip tarafından çağrılmamalıdır.

Geçerli rota yüklendikten sonra taze 3 saniyelik READ tutuşu navigasyonu başlatır. Açılışta basılı düğme, sıçrama, eşzamanlı STOP veya meşgulken yapılmış hareket kuyruğa alınmaz. Kısa bırakma bu geliştirme hedefinde yalnız GPS tanı oturumunu başlatır; nihai OCR davranışı değildir. STOP ilk gözlenen basılı durumda rota darbelerini durdurur ve mevcut modem izolasyonu/güç sırasını ister.

Konum ve yön ayrıdır: GNSS konumu taze, ilerleyen iki epoch ve uydu/doğruluk kontrolleriyle kabul edilir. Rota motoru ayrıca hareket, hız, yön ve yön doğruluğu ister; hareketsiz veya yönü belirsiz veriyle yön oku/titreşimi üretmez. Rota dışı konum ve eski/bozuk/kayıp cevap darbeyi keser. Başlangıç onayı iki kısa sol darbedir; yön komutu değildir. Başlangıç düz yönü iki dönüşümlü darbe, sol/sağ dönüş ilgili motorda tek darbe, varış dört dönüşümlü darbedir. Varış dizisi bitince modem kapama sırası istenir. İnsanla ayırt etme/konfor testi yapılmadı.

Motor adaptörü native PB8/B14 → TIM4_CH3/AF2 ve PB9/A15 → TIM4_CH4/AF2'yi kullanır. GPIO'lar R501/R503 üzerinden FET gate'lerine gider; native şemada R502/R504 **30,1k %0,5** harici gate pulldown'dır. Kapatırken önce GPIO latch LOW yazılır, PWM mux'u output moda alınır ve okunur; sonra timer kanalları durur. LOW veya mode okuması uyuşmazsa ilgili pin input'a alınır ve adaptör hata durumunu korur. Harici pulldown'ın fiziksel motor kapaması ölçülmedi.

TIM4, PWM2/upcount/one-pulse olarak ayarlanır: PCLK1 160 MHz, prescaler 15999, 10 kHz nominal sayaç, CCR3/4=1, ARR=2200. Bir nominal 0,1 ms gecikmeden sonra yüksek bölüm en fazla nominal **220 ms** için tasarlanır; normal cue motoru daha erken kapatabilir. [ST AN4776 bölüm 3.1](https://www.st.com/resource/en/application_note/dm00236305-pwm-generation-using-stm32-general-purpose-timers-stmicroelectronics.pdf) OPM'de update olunca sayacın durmasını ve upcount'ta sıfıra dönmesini açıklar. PWM2, sıfır sayacında çıkışı pasif tutar. UDIS update'i maskeleyebileceğinden sıfır kalmalıdır. Kaynakta saat/clock enable, OPM, UDIS, yön, preload, prescaler/ARR/CCR, PWM modu, kanal seçimi ve GPIO modu okunarak başlatma reddedilebilir. TIM4 sleep saati açıkça etkinleştirilir ve APB1SMENR1.TIM4SMEN okunur; WFI sırasında sayacın clock sözleşmesi korunur. Saat darbe boyunca çalışmalıdır; yeni STOP/saat düşürme politikası eklenirse bu sözleşme tekrar doğrulanmalıdır. Debugger timer freeze'i veya fiziksel clock arızası bu hesapla kapsanmaz.

Resmi ST LL_TIM yorumları ve HAL PWM Start/Stop kodu yerel sabit SDK'dan incelendi. ST AN4776'nın resmi arama indeksindeki bölüm 3.1 metni alındı; tam AN4776/RM0456 PDF indirmeleri ağ hatası/zaman aşımından tamamlanmadı, paket içinde varmış gibi sunulmaz. Register denetimi testteki 23 sabiti gerçek ST SDK'sıyla ayrı Cortex-M33 nesnesinde derleyip eşleştirdi. Counter testi, CPU poll yapmadan sleep clock ile sayacın ilerlediği çevresel register davranışının modelidir; gerçek silikon veya osiloskop ölçümü değildir.

Gerçek Cortex-M33 hard-float derlemesi **75.208 bayt flash**, 1.784 bayt başlangıç verisi, 2.984 bayt BSS; ayrıca 4.096 bayt linker heap/stack rezervi. `size` data=1.788, 4 bayt C++ init-array kaydını da içerir; BSS=7.080 rezervi de içerir. ELF/HEX/BIN flash, reset/stack vektörü, C++ başlangıç yolu, RAM bütçesi ve retained rota giriş noktası denetlendi. 1 KB sınırlı heap / en az 3 KB stack rezervi korunur; gerçek stack/libc kullanım ihtiyacı ölçülmedi. TZEN=0 / bootloader yok sözleşmesi, ilk 192 KiB SRAM1; option byte okunmadı/değiştirilmedi.

ASan/UBSan ile bilgisayarda gerçek kaynak testleri:

- **19 navigasyon entegrasyonu:** sağ/sol/düz/varış, yanlış yön, rota dışı konum, hareket verisi yokluğu, eski/bozuk/kayıp cevap, motor hatası, 51 ms servis gecikmesi, taze/held/sıçrayan düğme, STOP, CRC reddi, sayaç taşması. Bozuk rota önceki kabul edilmiş RAM rotasını değiştirmez. HAL/motor etkileri taklit edildi.
- **35 gerçek motor kaynağı/adaptör senaryosu:** her init/start/stop hatası, yanlış timer/saat/mode, UDIS, GPIO mode/readback ve iki kanalı yanlış açma; işlemci poll yapmadan counter modelinde tek darbenin sonu. 23 test register sabiti gerçek SDK'yla eşleşir.
- **56 transport kaynağı senaryosu** ve **38 heap sınırı kontrolü** korunup yeni hedef kaynaklarıyla denetlendi. Entegrasyon fixture'ları STL heap kullanır; ptrace ortamında LeakSanitizer kapalıdır. MCU tahsis/stack testi sayılmaz.

Yeniden üretim, derleyici ve korunmuş SDK hazırken:

```
python3 scripts/firmware/build_v11_u575_navigation.py
python3 scripts/firmware/check_v11_u575_navigation_pins.py
python3 scripts/hardware/check_v11_u575_motor_registers.py
python3 scripts/tests/check_v11_u575_navigation.py
```

Derleyici/SDK yolları [ilk ARM aşamasında](../stm32u575-firmware-baseline/README.md) açıklanır. Önceki STM32 modem/GPS, ESP32/Nordic ve Android kaynak/ikili/testleri değişmeden korunur.

**Tam ürün tamamlanmadı:** USB/Android rota yükleme, kalıcı rota/ayar, kamera/DCMI/DMA/JPEG, OCR/TLS/eSIM ayarları, ses ve tam düşük güç politikası STM32'de açık. Hiçbir firmware cihaza yüklenmedi. Fiziksel GNSS/RF/darbe/rota/IMEI/eSIM/operatör testi, tam PCB yolları/HDI/3D sığma, ≤60 g ve pil ömrü doğrulanmadı.
