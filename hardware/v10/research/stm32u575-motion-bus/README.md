# STM32 ivmeölçer veri yolu ve oturum bağlantısı

[Yeni hedef kaynakları](../../../../firmware/stm32u575/RehberU575MotionBus/main.cpp), önceki VitalsPins hedefini ayrı bir dizinde ilerletir. LIS2DW12 FIFO sürücüsü artık gerçek uygulamanın foreground döngüsünde ve mevcut I²C1 sahibine bağlıdır. **Otomatik başlatma ve sağlık güç hattını açma uygulaması yoktur.** Varsayılan açılışta logic/OE/LED kapalı kalır; bu sürüm fiziksel ölçüm yapan tamamlanmış ürün değildir.

## Bağlanan yol

`Rehber_MotionBegin → Stm32MotionSession → Stm32MotionIo → MotionBusAccess → mevcut transport_hardware.cpp/I²C1 → LIS2DW12 (0x19)`.

`Rehber_MotionBegin`, `Rehber_MotionTake` ve `Rehber_MotionStop` manuel tanılama API'leridir; linker bu işlevleri gerçek ELF içinde tutar. Başlatma için mevcut NrfHostApplication sahibinin güncel sağlık PRE izni ve sağlık logic/OE pinlerinin çıkış modu, push-pull tipi, pull ayarı, yüksek latch ve yüksek pin okuması gerekir. GPIOE saati ve foreground koşulu da denetlenir. Bu işlevler güç hattını açmaz, PRE edinmez, LED açmaz veya hub/kalp ölçümünü başlatmaz. Dolayısıyla gelecekteki doğrulanmış sağlık güç sıralaması olmadan normal başlangıçtan çalıştırılamaz.

Aynı I²C_HandleTypeDef kullanılır; ikinci I²C veya ADC sahibi eklenmedi. Kamera, servo Hall ve genel güç erişimleri motionTransaction bayrağını da denetler. Motion erişimi ise bu sahiplerin işlemlerini, HAL READY/BUSY ve foreground koşulunu denetler. Genel güç erişiminin 0x20/0x75 adres listesi genişletilmedi.

Yalnız WHO_AM_I, CTRL1–6, FIFO_CTRL/FIFO_SAMPLES tek bayt okumaları ve OUT_X_L'den altı bayt okuma mümkündür. Yazılabilecek kayıt/değerler mevcut FIFO sürücüsünün reset, 100 Hz LP4/14 bit/±2g, BDU/auto-increment ve STOP profilidir; diğer kayıt/değerler HAL çağrısı olmadan reddedilir. HAL timeout 2 ms; tamamlanma süresi 5 ms'yi aşarsa sonuç reddedilir. Bu kontrol bloklayan bir HAL çağrısını önceden kesemez. Okuma özel altı baytlık tamponda yapılır; kısmi hata, izin kaybı veya gecikme halinde çağırana eski/yarım veri kopyalanmaz. Geçerli uzunluktaki başarısız okuma sıfırlanır; geçersiz büyük uzunlukta sınırsız bellek yazımı yapılmaz.

## Güç oturumu ve STOP

Güç sahibinin `Rehber_VitalsInvalidate` çağrısı artık okuma kapısını temizlemenin yanında monoton bir oturum sayacı ilerletir. LED OFF işlemi de bu yolu kullanır. Sayaç sarılmaz; UINT32_MAX'a ulaşırsa yeni motion izni verilmez. Açık motion oturumu başladığı sayaca bağlanır: PRE bırakılıp yeniden alınsa bile önceki örnek kullanılamaz. GPIO geri okuması ve sayaç, ölçülmemiş 1,8 V kararlılığının kanıtı değildir; yazılımın görmediği fiziksel bir kesintiyi algıladıkları varsayılmaz.

Veri hatası veya izin kaybı VitalReadingGate'deki önceki nabız/satürasyon sonucunu geçersiz kılar. Yalnız sonuç temizleyen ayrı işlev, yetkili bir register STOP'u gereksiz yere iptal etmez. STOP/USB kenarı bir kez durdurma ister; izin geri geldiğinde kendiliğinden yeniden deneme/veri toplama yoktur. Açık STOP, yeni geçerli güç oturumunda ODR0 ve FIFO bypass yazıp okuyarak sürücüyü kapalı duruma getirebilir. STOP readback'i rail deşarjını kanıtlamaz. Hata da sensörün fiziksel olarak kapandığı anlamına gelmez.

Örneklerin `readAtMs` alanı FIFO'dan kopyalama zamanıdır. Gerçek örnek zamanı/eksen eşlemesi veya MAX32664C host-feed biçimi değildir. Sağlık hub'ına ivme aktarımı henüz yapılmadı; ham ivmeden nabız/satürasyon üretilmiyor.

## Doğrulama ve sınırları

[Host test raporu](read-test-check.json): toplam 70870 taklit senaryo/kombinasyon ve 1468490 denetim. Bunların 65.536'sı kayıt/değer, 2.048'i kayıt/uzunluk kombinasyon taramasıdır; bu sayılar fiziksel test sayısı değildir. Yeni erişim/oturum testinde kalan 31 senaryo/kontrol akışı, kısmi hata, yetki kaybı, meşgul bus, zaman aşımı/saat sarımı, iç içe erişim, oturum değişimi, STOP/yeniden başlangıç ve sayaç doygunluğu içerir. Gerçek FIFO çekirdeğinin önceki 254 hata senaryosu yeni rapor dizininde yeniden çalıştırıldı. Kamera/servo/navigasyon/ortak PRE ve gerçek GPIO başlangıç kodu regresyonları da çalıştı. ASan/UBSan etkin, ptrace ortamı nedeniyle LSan kapalıdır.

Hostta gerçek MotionBusAccess, Stm32MotionIo, Stm32MotionSession, Lis2dw12Fifo ve VitalsHardware.cpp/GPIO başlangıcı çalıştırılır; bus/güç/saat/ADC/GPIO etkileri taklittir. transport_hardware.cpp içindeki gerçek HAL çağrıları hostta yürütülmedi. Bunlar gerçek ARM hedefinde derlenip bağlandı; donanım ölçümü yapılmadı. `main.cpp` hostta çalıştırılmadı.

[Native denetim](native-check.json): ELF/HEX/BIN aynı flash içeriği, gerçek bağlı tanılama sembolleri, 56 GPIO'nun güncel KiCad netlistiyle eşleşmesi, tek I²C1/ADC1 sahibi, önceki kaynakların korunması, statik bellek/vector/flash sınırları ve oturum akışının uygulama çağrıları kontrol edildi. Binary **122024 bayt**, karta yüklenmedi. Önceki hedefteki 64 kaynak byte olarak korundu; değişenler VitalsHardware.h/.cpp, transport_hardware.cpp, main.cpp ve linker'dır. Dört motion başlığı eklendi. Donanım ve mekanik aşamalar değiştirilmedi.

## Kalan işler

Sağlık güç sıralaması ve fiziksel 1,8 V izleme; gerçek I²C adres/hat yükü/yükselme ve backfeed doğrulaması; FIFO/örnek zamanlarının ölçümü; MAX32664C host feed ve algoritma/optik kalibrasyon; kristal ve LIS2DW12 ayak izleri; tüm PCB yerleşimi/yolları açık. C1563'ün seramik seçimi, ST'nin alüminyum bypass örneğine karşı etkin C/ESR/damping/inrush incelemesi gerektirir.

Servo, kamera ve batarya tamamen ana gövdede; kapalı sınır 47 × 41 × 9,85 mm ve tek asimetrik kordon/toka dahil ≤60 g korunur. Tam sığma, gerçek ağırlık, pil süresi, sıkışma güvenliği, tutma/aktarma, kamera FPC, dayanıklılık ve ergonomi doğrulanmadı. Android/OCR/ses ve Türkiye operatör/IMEI kabulü de tamamlanmış değildir. Hedef tamamlanmadı.

Yeniden üretim: `python3 scripts/tests/test_u575_motion_bus.py`, `python3 scripts/firmware/build_u575_motion_bus.py`, `python3 scripts/hardware/check_u575_motion_bus_native.py`. Sabitlenmiş SDK/toolchain yerel bağımlılıktır. [İnceleme ZIP'i](../../../../release/rehber-stm32-hareket-sensoru-baglantisi-inceleme.zip) SDK/toolchain içermez; kaynak ve testlerle birlikte inceleme içindir.
