# STM32 servo kamera kapağı kontrolü

`firmware/stm32u575/RehberU575LidControl` yeni kaynak hedefidir; önceki kamera yapılandırma hedefi değiştirilmedi. ELF/HEX/BIN `release/firmware/stm32u575-lid-control` altında. **112.108 bayt flash**, 2.064 bayt veri + 8 bayt constructor tablosu, 10.616 bayt sıfırlanan BSS; ayrı 512 KiB kamera SRAM3, 576 bayt DMA tanımlayıcısı ve önceki heap/stack rezervi korunur. 51 GPIO rolü ve donanımsal NRST, gerçek 310 parçalı KiCad netlistiyle eşleştirildi. **Fiziksel olarak çalıştırılmadı veya cihaza yüklenmedi.**

GPIO/TIM3 sürücüsü artık gerçek STM32 HAL/registreleriyle derlenir. PB4/TIM3_CH1 AF2, 1 MHz sayaç; kamera TIM1 ve titreşim TIM4 ayrı kalır. PWM periyodu/kalibreli uç darbeleri zorunlu girdidir; firmware'de üretici tarafından doğrulanmış hazır bir servo profili yoktur. Testlerin 20 ms / 1000–2000 µs değerleri **yalnızca taklit test profilleridir**, gerçek servoya uygulanacak öneri değildir. Periyot, PSC/ARR/CCR, polarite, preload, GPIO mode/AF/pull/type ve saat doğrulanır; darbe güncellemeleri sonraki doğal timer update olayına bırakılır. Orta periyotta zorla UG oluşturulmaz.

Hareket akışı: doğrulanmış profil → mevcut tek kamera işlem kilidi → Hall sensör kimliği/konfigürasyonu → düşük post-switch gerilimini doğrulama → mevcut açıya karşılık gelen darbe → regülatör/ADC/RUN → watchdog ENOUT hazırlığı → ayrı ARM yükselen kenarı → gerçek Q ve servo geriliminin yükselmesini bekleme → 0–45° komut → güç kesme → post-switch geriliminin düşmesini doğrulama → 500 ms güçsüz açı kararlılığı. İki farklı Hall dönüşümü hedefe varışı doğrular. Kamera için taze konum onayı ancak bu akışın sonunda üretilir. **Bu onay gerçek DMA/READ/OCR çekim akışına henüz bağlanmadı.**

Motor nominal komut artışı 8°/s ile sınırlanır; gerçek mekanik hız ölçülmedi. Temas/STOP, kopmuş NC halka, eski/bozuk sensör bilgisi, aşırı akım, gerilim veya kilit geri bildirimi hatası, timer/GPIO/saat hatası ve süre aşımı hareketi keser. RUN/REG kesmesi, I²C veya timer temizliğinden önce gelir. Enerjisiz durum gerçek Q, post-switch ADC ve GPIO/timer durumu ile doğrulanmaya çalışılır; başarısızlıkta kilit tutulur. Hata sonrası otomatik yeniden hareket yoktur; bazı tutulan hatalar yeniden başlatma gerektirir. Kapak açı kaydırırsa tekrar servo sürerek düzeltme yapılmaz. Durdurma veya 30 saniyelik hazır-konum süresi sonunda sensör/ADC kapanır; kapak otomatik kapanmaz.

Hall TMAG5273A1, var olan **tek I²C1 sahibi** üzerinden 0x35 adresiyle okunur; özel ikinci I²C/ADC nesnesi yoktur. Tek çekim/standby, YZY pseudo simultaneous örnekleme, YZ açı hesabı, kimlik 0x01/0x49/0x54 ve konfigürasyon readback kullanılır. Başlangıçtaki bir wake komutunun NACK vermesi tolere edilir; ardından kimlik ve bütün konfigürasyon ayrıca doğrulanır. Başlangıç POR bayrağı temizlenir; sonraki POR/diagnostic, yanlış dönüşüm sayacı, tutarsız sonuç kopyası, alan sınırı ve geçersiz açı işlemi iptal eder. Dönüşüm sayacı tam bir adım ilerlemeden eski veri yeni kabul edilmez. CRC kapalıdır; bus hata toleransı ve gerçek sensör/alan/mıknatıs kalibrasyonu fiziksel olarak doğrulanmadı.

ADC1 sahibi yeni akım/reg/post kanallarını aynı snapshot içinde VREFINT ile okur. Bölücü yükü katsayıları kullanılır; gerçek tolerans, offset, DC bias ve kalibrasyon yoktur. Akım, gerilim ve mıknatıs profili doğrulama bayrakları; körük/temas koruması ve kavrama doğrulama bayrakları olmadan hareket açılmaz. Bu bayrakları yazmak fiziksel doğrulama sağlamaz. Kaynak GPIO, PWM ve sensor-sample kontrolleri **parmak sıkışmasını veya mekanik dayanıklılığı kanıtlamaz**.

Sensör açılışta hareket olmadan uykuya alınır. Park başarısızsa lid servisleri açılmaz; genel GNSS uygulaması bundan dolayı durdurulmaz. TI veri sayfasının conversion yapılmayan standby için tipik 0,45 mA, sleep için tipik 5 nA değerleri bir bileşen özelliğidir; cihaz tüketimi veya pil süresi ölçümü değildir. Hazır konum takibi en fazla 30 saniye tutulur. Kamera ve rota/USB işlemleri hareket sırasında aynı mevcut işlem kilidiyle serileştirilir; timer ISR'ında kör heartbeat üretimi yoktur.

Test kanıtı ASan/UBSan altında:

| Kapsam | Sonuç | Sınır |
|---|---:|---|
| Gerçek hareket çekirdeği | 810 senaryo / 500.433 denetim; 766 I/O hata noktası | Hareket/rail/lease etkileri taklit |
| Gerçek Hall çekirdeği | 73 senaryo / 4.006 denetim; 25 bus noktası | Sensör register etkileri taklit; ilk wake NACK beklenebilir |
| Gerçek GPIO/TIM3 C++ sürücüsü | 34 senaryo / 393 denetim | HAL/registre etkileri taklit |
| Gerçek ortak transport ve kamera kontrolü | 95 senaryo / 1.531 denetim | Önceki 88 transport/clock/control olayı dahil, HAL taklit |
| Bütün kaynak zinciri | 2 hareket oturumu / 876.951 denetim | GPIO/transport/Hall/hareket gerçek kaynak; HAL ve kamera kilidi sahibi taklit |

LeakSanitizer ptrace ortamı nedeniyle kapalı; address/undefined sanitizers açık. Native ELF/HEX/BIN, vektörler, RAM sınırları, 51 pin–ağ ve SDK timer/GPIO sabitleri ayrı kontrol edilir. Önceki uygulama başlıklarının çoğu byte aynı; NrfHostApplication değişikliği yalnızca var olan tek kilidin durumunu döndüren getter'dır. Eski tam uygulama senaryolarının bu aşamada yeniden test edildiği iddia edilmez.

Manuel foreground prototip API'leri: `Rehber_LidConfigure`, `Rehber_LidMove`, `Rehber_LidStop`, `Rehber_LidImageAllowed`. Android/READ düğmesi hareket arayüzü, gerçek kamera çekimine bağlama, üretici PWM/durma akımı/montaj verisi ve gerçek numune testleri eksiktir. USB kimliği 1209:0001 özel test kimliği olarak kalır. Gerçek 310 parçalı kart ERC 0 / DRC 307 / bağlantı grafiğinde 783 eksik kenar; yerleşim ve yollar tamamlanmadı. Kütle **56 g yalnızca bütçe**, tam sığma/uzun pil ömrü/sıkışma/dayanıklılık doğrulanmadı. Hedef tamamlanmış sayılmaz.
