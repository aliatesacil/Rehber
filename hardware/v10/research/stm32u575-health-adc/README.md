# Sağlık beslemelerinin STM32 ADC bağlantısı

[Yeni firmware hedefi](../../../../firmware/stm32u575/RehberU575HealthAdc/main.cpp), [iki ADC bölücüsü bulunan güncel KiCad devresini](../wrist-vitals/rail-sense/README.md) mevcut tek ADC1 sahibine bağlar. **Bu sürüm manuel DC tanılama sağlar; sağlık beslemelerini açmaz, kalibre edilmiş “rail hazır” kararı veya nabız/satürasyon üretmez.** Önceki MotionBus hedefi ve bütün KiCad/mekanik aşamalar korunur.

PA5/H12/ADC1_IN10 logic beslemesini, PA7/K14/ADC1_IN12 LED beslemesini okur. Bu iki pin açılışta analog ve pullsuz ayarlanır; mod/pull/clock denetimi geçmeden ADC erişimi verilmez. Önceki56 GPIO ataması korunur; yeni toplam58 GPIO gerçek güncel netlist ile eşleşir.

## Okuma yolu

`Rehber_HealthRailsBegin → HealthRailMonitor → Stm32HealthRailIo → transport_hardware.cpp/ADC1 → VREFINT,logic,LED,VREFINT`.

Her foreground poll en fazla bir mantıksal örnek çağrısı yapar. Başka ADC kullanıcıları arada kanalı değiştirebildiğinden, aynı ADC kilidi altında **iki fiziksel dönüşüm** yapılır: birincisi atılır, ikincisi tutulur. İki dönüşüm arasında diğer istemci giremez. Buna ek olarak her mantıksal grubun ilk örneği de atılır; sonraki dört örnek ortalanır. Tam snapshot20 mantıksal çağrı/40 fiziksel dönüşüm içerir. Bu edinim politikası fiziksel yerleşim/RC/settling doğrulamasının yerine geçmez.

HAL poll timeout2ms, dönüşüm çifti toplam süre politikası5ms'dir. STOP, START başarısız olduğunda da denenir. STOP dönüşü ve ADSTART/JADSTART bitleri temiz değilse ortak ADC zehirlenme bayrağı kilitlenir; sağlık ve mevcut diğer ADC istemcileri sonraki okumaları reddeder. Otomatik temizleme/yeniden deneme yoktur. Mevcut ADC örnekleyicisi de ortak kilidi ve bu hata bayrağını kullanır. Tek ADC_HandleTypeDef ve tek I²C sahibi korunur. HAL timeout'ları çalışan tick kaynağına bağlıdır; yazılım süre kontrolü bloklayan callback'i önceden kesemez.

Snapshot yalnız dört grup tamamlanınca yayımlanır. Kanallar farklı zamanlarda örneklenir; bu paket eşzamanlı gerilim fotoğrafı değildir. Grup içi tepe farkı≤16 raw count, iki referans arasındaki fark≤%1, toplam tarama≤50ms, tarama sırasında poll aralığı≤10ms ve paket yaşı≤25ms proje politikalarıdır. Bunlar datasheet doğruluk garantisi veya sağlık güç açma eşikleri değildir. Factory kalibrasyonu, başlangıç/son referansları ve nominal VDDA aralığı ayrı denetlenir; uygun görünen ortalama, geçersiz bir uç referansı gizleyemez.

`HealthRailSnapshot` ham ortalamalar ve `nominalLogicMv`, `nominalLedMv`, `nominalVddaMv` taşır. İki10k/10k bölücüsü için nominal kazanç2 kullanılır. [ST datasheet tablo17](https://www.st.com/resource/en/datasheet/stm32u575ag.pdf) factoryVREFINT verisini14bit,3,0V referanslı tanımlar. ADC/ref/direnç/sıcaklık/kaçak/yerleşim toplam hata bütçesi henüz ölçülmedi; nominal milivoltlar kalibre edilmiş voltmetre veya fiziksel rail doğrulaması değildir.

Güç sahibinin oturum sayacı değişirse tarama ve bekleyen paket reddedilir. Kısmi okuma, transfer/clock/referans hatası, bozuk pin durumu veya süre aşımı önceki sonucu dışarı vermez; başarısız `take` sıfır snapshot döndürür ve hata sağlık okuma kapısını geçersiz kılar. Hata sonrası açık `cancel` gerekir; ADC STOP belirsizliği ise cancel ile temizlenmez. STOP/USB girişinde ana döngü tanılamayı iptal eder. Başlatma otomatik çağrılmaz; bağlı API'ler `Begin/Take/Cancel` manuel tanılama içindir.

## Açılış ve kalibrasyon erişimi düzeltmeleri

Önceki hedefte ana program GPIO başlangıcını yaptıktan sonra TransportBegin aynı başlangıcı yeniden çağırıyordu. Sağlık GPIO koruması başarılı yeniden başlangıcı reddettiği için bu kaynak akışı transport açılışını engelleyebilirdi. Yeni `BoardStartupOff` yalnız bir kez çalışır; `TransportBegin`, salt okunur `BoardStartupReady` kontrolünü kullanır. Başarısız bir transport girişiminden sonra canlı tekrar başlatma da reddedilir. Gerçek kartın açılışı henüz denenmedi; kaynak ve ARM çağrı yolu düzeltildi.

VREFINT factory verisi tek sayılı bir adreste başlar. Doğrudan16bit dereference yerine iki volatile bayt okunur. Bu düzeltme yeni hedefin eski rail/servo ADC yollarında da kullanılır. ARM disassembly'de0x…07A5/07A6 erişimleri iki LDRB olarak denetlendi; SDK değiştirilmedi.

## Doğrulama

[Host testleri](read-test-check.json) toplam71282 taklit senaryo/kombinasyon ve1475978 denetim içerir. Sayının65.536'sı önceki kayıt/değer,2.048'i kayıt/uzunluk taramasıdır; fiziksel test sayısı değildir. Yeni ADC monitörü/politikası/adapteri için400 senaryo; gerçek GPIO/başlangıç kodu için49 senaryo çalıştı. Her20 mantıksal örnekte ilk ve tutulan dönüşüme START/POLL/STOP/yetki/oturum/gecikme/saturation hataları enjekte edildi. Kısmi veri, referans kayması, grup saçılımı, iptal, yaş/poll/tarama sınırları, saat sarımı, iç içe erişim, dummy örneğin atılması, poison kilidi ve tek açılış denetlendi. Kamera/servo/navigasyon/ortak PRE ve FIFO regresyonları da geçti. ASan/UBSan etkin; ptrace ortamında LSan kapalıdır.

Hostta gerçek HealthRailMonitor, SingleHealthAdc, Stm32HealthRailIo, VitalsHardware.cpp ve board_init.c çalışır; HAL/ADC/GPIO/saat/güç etkileri taklittir. transport_hardware.cpp içindeki gerçek HAL çağrıları ve main.cpp hostta yürütülmedi. Bunlar Cortex-M33 hedefinde derlenip bağlandı. [Native denetim](native-check.json), ELF/HEX/BIN eşliğini, statik bellek/vector/flash sınırlarını,58 GPIO-net eşleşmesini, gerçek ADC HAL/byte-read çağrı yolunu ve başlangıcın iki kez çağrılmadığını denetler. Binary **124296 bayt**; flash edilmedi. Önceki hedefin66 dosyası byte olarak korunur;7 dosya değişti ve4 başlık eklendi.

[İnceleme ZIP'i](../../../../release/rehber-saglik-adc-yazilimi-inceleme.zip) kaynak/test/derleme raporu ve firmware içerir. SDK/toolchain, tam üretici PDF'leri ve önceki bütün çalışma alanı bağımlılıkları ZIP'te yoktur. Yeniden üretim: `python3 scripts/tests/test_u575_health_adc.py`, `python3 scripts/firmware/build_u575_health_adc.py`, `python3 scripts/hardware/check_u575_health_adc_native.py`.

## Kalan işler

Gerçek ADC/VDDA/VREF/RC/kaçak/backfeed ve açık/kısa arıza ölçümleri, toplam hata bütçesi, kalibre edilmiş rail eşikleri ve sağlık güç sıralaması hâlâ eksiktir. Snapshot “ready” durumu yalnız veri paketinin hazır olduğunu belirtir. Motion sürücüsünün güç izni henüz bu ölçümlere bağlı değildir; gelecekteki tek sağlık güç sahibi bunu bağlamalıdır. LED akımı ve kısa transientler bu DC kanallarla güvenilir biçimde ölçülmez. Hub host-feed, optik algoritma/kalibrasyon ve gerçek nabız/satürasyon ölçümü tamamlanmadı.

Güncel KiCad354ref/352footprint,ERC0/DRC307 ve906 native bağlantısız kenarla kısmi devredir; U1561 ve Y1501 ayak izleri eksiktir. Servo, kamera ve batarya tamamen ana gövdede; kapalı47×41×9,85mm ve tek asimetrik kordon/toka dahil≤60g korunur. Tam sığma, fiziksel sıkışma güvenliği, tutma/aktarma/FPC, dayanıklılık, ergonomi, gerçek ağırlık/pil süresi ve Android/OCR/ses/Türkiye operatör-IMEI kabulü doğrulanmadı. Hedef tamamlanmadı.
