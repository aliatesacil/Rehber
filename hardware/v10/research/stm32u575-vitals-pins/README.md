# Sağlık GPIO'ları ve LED kapatma geri bildirimi

[Yeni STM32 hedefi](../../../../firmware/stm32u575/RehberU575VitalsPins/BoardPins.h), [birleşik ana KiCad şemasındaki](../wrist-vitals/main-schematic/README.md) beş sağlık GPIO'sunu bağlar. Önceki SharedPre hedefi korunur. Yeni hedefte BoardPins.h, board_init.c ve Stm32NrfBoard.h değişti; VitalsHardware.h/.cpp eklendi. Kamera, servo, ortak PRE kontrolü, USB ve diğer mevcut hedef kaynakları aynı kaldı.

| İşlev | GPIO / ball | Açılış durumu |
|---|---|---|
| LED anahtarı | PE3 / C15 | Düşük; kapalı |
| Reset bırakma tamponu | PE7 / H8 | Düşük; hub reseti etkin |
| MFIO | PE8 / J9 | Giriş, pullup/pulldown yok |
| I²C/MFIO çevirici enable | PE9 / K8 | Düşük; kapalı |
| 1,8 V logic enable | PE10 / J7 | Düşük; kapalı |

GPIO çıkış kayıtları mod değiştirilmeden önce düşük yüklenir. Tüm dört çıkış ayarlanır; ardından hepsi doğrulanır. MFIO varsayılan giriş olarak kalır; sensör boot protokolü eklenmedi. Kullanılan bütün pinler GPIOE'dedir; kamera için kullanılan PE4/PE5/PE6 korunur. Ball E7 ile GPIO PE7 karıştırılmadı.

`Rehber_BoardStartupOff()` artık sağlık pin başlangıcını da çağırır. `Rehber_VitalsPinsBegin()` yalnız foreground başlangıç işidir; başarılı başlangıçtan sonra canlı yeniden ayarlamayı reddeder. Başlangıç hatası mevcut ana uygulamanın hata yoluna gider. Yeni bir LED açma API'si veya otomatik sağlık başlatma çağrısı eklenmedi.

`Stm32NrfBoard::vitalsLedOff()` artık gerçek `Rehber_VitalsLedOff()` GPIO fonksiyonuna bağlıdır. OFF onayı için GPIOE saati, çıkış modu, push-pull tipi, pull ayarı, düşük çıkış kaydı ve pin okuması kontrol edilir. Bozuk ayarlar canlı oturumda sessizce onarılmaz; sonuç false olur. Mevcut ortak PRE sahibi bu belirsizlikte Held durumuna geçerek kaynağı zorla kesmez. **GPIO onayı anahtarın fiziksel izolasyonunu, LED akımının sıfır olduğunu veya rail'in deşarjını kanıtlamaz.**

LED OFF ve güç sahibi invalidate geri bildirimi ortak VitalReadingGate önbelleğini temizler. Gate açılışta unqualified'dır; eski iyi değerlerin geçersiz sonuçla sızmasına izin vermez. C++ erişim noktası ilerideki tek hub sürücüsü içindir; qualify(true) çağrısı fiziksel/algoritma doğrulamasının yerine geçmez. Gerçek sensör verisi yayımlanmadı; klinik doğruluk iddiası yoktur.

[Birleşik doğrulama](vitals-GPIO-integration-check.json): **2987 senaryo**; 23 yeni gerçek GPIO/başlangıç kaynak testi +2964 mevcut kamera/servo/navigasyon/ortak PRE regresyonu. Yeni testler gerçek VitalsHardware.cpp ve board_init.c'yi çalıştırır; HAL/GPIO etkileri taklit edilir. Çıkış ön yüklemesi, komşu pinlerin korunması, bozuk mod/pull/tip/clock, yazı/okuma uyuşmazlığı, ISR reddi, gate invalidation ve gerçek Stm32NrfBoard OFF bağlantısı kontrol edildi. ASan/UBSan kullanıldı; ptrace nedeniyle LSan kapalıdır. Mevcut uygulama regresyonlarında yeni hardware hook'ları taklit edilir; gerçek modül ayrı GPIO testinde çalıştırılır.

Cortex-M33 ARM binary **118412 bayt**. Native kontrolde 56 GPIO'nun birleşik ana şemadaki gerçek pin-net eşleşmesi, eski 51 atamanın korunması, başlangıçtan sağlık modülüne ve Stm32NrfBoard'dan OFF fonksiyonuna gerçek ARM çağrıları, ELF/HEX/BIN eşliği, tek I²C/ADC sahibi ve bellek/vector sınırları denetlendi. Derleme karta yüklenmedi; fiziksel pin/akım/rail ölçülmedi.

**Açık işler:** sağlık sensörü/hub protokolü, logic ve LED rail izleme, MFIO boot zamanlaması, besleme sıralaması, gerçek optik LED/fotodiyot ve IMU/algoritma entegrasyonu, örnek kalitesi ve hareket/RF etkileşimi. Sağlık PCB ayak izleri ve tüm yerleşim henüz yoktur. 47 × 41 × 9,85 mm, kordon/toka dahil ≤60 g hedefi korunur; 57,4 g mekanik bütçe sağlık elektroniğini içermez. Servo aktarımı/tutma/sıkışma/dayanıklılık, ergonomi, tüm sığma, gerçek ağırlık ve pil süresi de tamamlanmadı.

Yeniden üretim: proje çalışma alanında `python3 scripts/tests/test_u575_vitals_pins.py`, `python3 scripts/hardware/build_u575_vitals_pins.py`, `python3 scripts/hardware/check_u575_vitals_pins_native.py`. Sabitlenmiş SDK/toolchain ve ana KiCad netlisti de girdidir. İnceleme ZIP'i SDK/toolchain'i içermez.
