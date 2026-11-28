# Ortak PRE_3V8 beslemesi için sağlık kullanım izni

[Yeni STM32 kaynak hedefi](../../../../firmware/stm32u575/RehberU575SharedPre/NrfBoardController.h), sağlık LED devresinin modemden önceki PRE_3V8 kaynağını kullanmasına yönelik güç sahipliğini ekler. Önceki PassiveHold hedefi ve paketleri değiştirilmedi. Bu hedefte yalnız NrfBoardController.h ve NrfHostApplication.h değişti; servo/kamera/USB/donanım pin dosyaları korundu.

Controller `vitalsAcquire()` ile kaynağı ister. Modem kapalıyken dönüştürücüyü programlar, taze besleme örnekleri ve kayıt geri okumalarıyla doğrular ve AuxiliaryReady durumuna geçer; modem anahtarı/UART kapalı kalır. Kaynak istenirken kamera izni verilmez. Modem hazırken de sağlık isteği alınabilir; bu, eşzamanlı LED/LTE yükünün elektriksel yeterliliğini onaylamaz.

Modem, AuxiliaryReady durumundan PRE'yi kapatıp yeniden programlamadan başlatılabilir. Normal modem kapanışı kendi GPIO ve ana besleme sırasını korur; sağlık kullanım izni varsa PRE açık kalır. Son sağlık izni modem kapanışının Disarming veya Discharging evresinde bırakılmışsa da sonunda PRE kapatılır. Sağlık izni modem çalışırken bırakılırsa modem beslemesi korunur.

`vitalsRelease()` önce ölçümleri geçersiz kılar ve LED anahtarının kapatılması için onay ister; ardından kullanım iznini bırakır. Sağlık adaptöründen kapatma onayı gelmezse Held durumunda kalır; PRE zorla kesilmez. Hata, besleme kaybı, kayıt bozulması veya servis aralığı aşımında sağlık ölçümleri geçersiz kılınır. Normal modem iptali sağlık iznini korur; uygulamadaki fiziksel STOP sağlık iznini de bırakmayı ister. Hata sonrası toparlanma açık bir begin çağrısı ister ve önce LED izolasyonunu tekrar doğrular.

`NrfHostApplication` sağlık acquire/release/ready arayüzlerini sunar. READ kısa isteği/GNSS ve navigasyonun başlatılması AuxiliaryReady'den geçebilir; saklama/flash ve kamera hizmetleri mevcut Off şartını korur. Kaynak izni optik darbe üretme izni değildir; sensör protokolü, akım profili, hareketsizlik/kalite kapısı ve RF yük koşulları ayrıca gerekir.

**Gerçek sağlık donanım adaptörü henüz bağlanmadı.** NrfBoardHal'in varsayılan vitalsLedOff dönüşü false'tur; mevcut Stm32NrfBoard bunu değiştirmez. Bu nedenle derlenen gerçek kart hedefi sağlık iznini reddeder. Yeni GPIO ataması, LED açma çıkışı veya çalışan sağlık ölçümü eklenmedi. Bu sınır, eksik sensör devresini etkinmiş gibi göstermeyi önler; ürün işlevinin tamamlandığı anlamına gelmez.

[Birleşik doğrulama](shared-pre-integration-check.json): **2964 senaryo**, bunların 585'i yeni ortak besleme davranışı, 2379'u mevcut kamera/servo/READ/navigasyon kontrolüdür. Yeni testler 569 I/O noktasında belirsiz onay hatasını, sayaç sarımını, kaynak paylaşımını, modemin kapatılmasını, son izin bırakma zamanlamalarını, fiziksel STOP'u ve hata sonrası toparlanmayı denetler. Gerçek başlık kaynakları çalıştırıldı; HAL/GPIO/ADC/modem/sensör etkileri taklit edildi. ASan/UBSan kullanıldı; ptrace ortamı nedeniyle LSan kapalıdır.

Cortex-M33 ARM hedefi **117980 bayt** binary olarak derlendi. Native kontrolde ELF/HEX/BIN eşliği, 51 mevcut GPIO'nun ana KiCad pin-net eşliği, tek I²C/ADC sahibi, bellek/vector sınırları ve mevcut servo/kamera kapıları denetlendi. Bu derleme fiziksel çalıştırma veya yeni sağlık GPIO'larının bağlı olduğunu kanıtlamaz; karta yüklenmedi.

LED devre adayı: [KiCad ve elektriksel açıklar](../wrist-vitals/led-power-pin-draft/README.md). Ana 310 parçalı PCB değişmedi. Sağlık optiği/algoritma/sürücü, LED açılış akımı ve transient, LTE ile eşzamanlı akım, ısı/RF, tüm parçaların gövdeye sığması, gerçek ağırlık/pil süresi, ergonomi/sıkışma/dayanıklılık açık. 47 × 41 × 9,85 mm / kordon-toka dahil ≤60 g hedefi korunur; 57,4 g mekanik bütçe sağlık donanımını içermez.

Yeniden üretim: proje çalışma alanında `python3 scripts/tests/test_u575_shared_pre.py`, `python3 scripts/hardware/build_u575_shared_pre.py`, ardından `python3 scripts/hardware/check_u575_shared_pre_native.py`. Derleme mevcut sabitlenmiş SDK girdileri ve ARM toolchain'i kullanır; inceleme ZIP'i tüm SDK'yı içermez.
