# STM32U575 köprü GPIO/ADC ve güç denetimi — 26 Ekim 2026

Yeni hedef `firmware/stm32u575/RehberU575BridgeGuard`, önceki seri UART hedefinin devamıdır. **94 dosya:84 eski dosya aynı,6 dosya değişik,4 yeni dosya.** Önceki firmware/KiCad/mekanik incelemeler değiştirilmez. Batarya/servo/kapalı kamera ana gövdede,47 ×41 ×9,85 mm ve kordon/toka dahil≤60 g gereksinimleri korunur; fiziksel sığma veya güvenlik kanıtı yoktur.

## Bağlanan donanım

V26 netlistte PC6=BRIDGE_POWER_EN,PC7=BRIDGE_IO_REQUEST,PC8=BRIDGE_FAULT_N,PC9=BRIDGE_IO_READY; PA4/ADC1_IN9=köprü gerilimi,PA6/ADC1_IN11=host gerilimi eşleşir. Startup, PC6/PC7'yi LOW output,PC8/PC9'u input,PA4/PA6'yı analog yapar. Modlar ve GPIO **IDR** pad seviyeleri okunur; ODR yazılması gerçek pad/gerilim kanıtı sayılmaz. LOW, genel uygulama izni kaybolsa da istenir; HIGH yalnız güç guard'ının komut callback'i içinde, geçerli profil ve mevcut uygulama izniyle mümkündür. Dış doğrudan HIGH çağrısı reddedilir.

Güç guard'ı MR LOW → UART kapat/LOW → güç OFF → kaynak görüntüyü iptal sırasını kullanır ve bir işlem başarısız olsa da diğerlerini dener. UART quiet denetimi aktif/clocked durumunu, RCC USART1 clock-off, PB6 output LOW pad okumasını,PB7 analog modunu ve TX stage/kuyruk boşluğunu kapsar. Peripheral reset, IRQ durdurma ve kaynak iptali önceki gerçek UART backend'ine gider. Analog sızıntı/backpower/gerçek switch kesilmesi ölçülmedi. Başarısız kapanış yeniden arm edilmez; explicit retry ve yeni OFF kanıtı gerekir.

`Stm32BridgeGuard` artık gerçek GPIO ve tek ADC üzerinden `BridgePowerGuard` besler. UART açma izni, uygulama sahibinin boşta olmasının yanında guard Online ve güncel zaman denetimini ister. Bu denetim geç kalmışsa kapanış istenir. **HostCaptureSession/camera REQUEST akışı bu hedefte henüz UART callback'lerine bağlanmadı; callback'ler boot'ta kayıtlı değildir.**

## Tek ADC sahibi

Yeni ADC handle yoktur. `transport_hardware.cpp` içindeki mevcut `static ADC_HandleTypeDef adc`, `adcTransaction` ve kalıcı `adcPoisoned` bütün istemciler tarafından paylaşılır. Köprü scan'i aynı lease'i şu dört kanal boyunca tutar:

1. VREFINT öncesi
2. ADC1_IN9 köprü
3. ADC1_IN11 host
4. VREFINT sonrası

Her kanalda dummy+retained dönüşüm, toplam8 dönüşüm yapılır. Her START denemesi, başarısız START dahil STOP ile biter. Config hatasında da STOP denenir. STOP belirsizse ADC zehirlenir; sağlık,eski rail ve köprü istemcilerinin sonraki erişimleri reddedilir. Normal hata tüm çıktıyı sıfırlar, lease'i bırakır; kısmi ölçüm yayımlanmaz. Diğer uygulama sahipleri sağlık/ADC işi sürdürüyorsa köprü isteği başlatılmaz. Diğer ADC istemcilerinin dönüşüm sırasında yeniden girmesi ortak bayrakla reddedilir.

Dört kanalın tamamı için2 ms tick bütçesi ve iki GPIO okuması arasında≤2 ms sınırı vardır. GPIO seviyeleri scan sırasında değişirse o scan guard'a geçerli örnek olarak verilmez. Tekrar eden belirsizlik son gerçek örneğin5 ms ömrünü uzatmaz; guard sonraki kod çalışmasında kesme ister. HAL'in2ms poll timeout'u, SysTick kuantizasyonu ve işlem süresi gerçek worst-case zamanı ölçmez;2 ms fiziksel süre garantisi değildir. CPU/saat durmasında bağımsız kesme sağlamaz.

## Kalibrasyon ve izin

**Boot'ta kalibrasyon boş ve bütün güç qualification işaretleri false'dur. Otomatik ADC scan, güç açma, UART açma veya hareket başlatılmaz.** Manuel ham ADC teşhisi ayrı API'dir; ham değer alınması rail-ready kabulü değildir.

Her kanalın commissioning profili gain1,9..2,1, offset±200mV, beyan edilen toplam hata1..10mV ve physicalVerified işareti ister. Reference/environment doğrulama işareti ve beş güç qualification alanı da gerekir. Nominal2 kazancı veya v26'daki1% dirençlerden otomatik profil üretilmez. VREFINT bracket drift proje sınırı0,1%'tir; bu toplam doğruluk kanıtı değildir. 64bit tamsayı dönüşümde doygun/geçersiz kodlar ve sonuç aralığı reddedilir.

**Bu bayraklar ve hata beyanı dış commissioning verisidir; fiziksel doğruluk kanıtı değildir. Ölçülmüş profil, canlı sıcaklık/çevre doğrulaması veya gerçek≤10mV hata kanıtı bu pakette yoktur.** V26 kalibrasyonsuz direnç oranı±33mV yapabildiğinden gerçek analog qualification açılmamalıdır. Profil her değiştiğinde guard yeniden Latched olur; eski kalibrasyonla toplanmış OFF örnekleri kullanılamaz. Yeniden20ms güncel OFF kanıtı ve explicit clear/on gerekir. Profil aktifken değiştirme isteği de kapanışa gider.

Manuel configure sonrasında guard her uygun foreground döngüsünde ölçüm yapar. Bu commissioning/aktif izleme yolunun ürün uyku duty politikası ve gerçek akımı ölçülmedi; pil süresi kazanımı iddia edilmez. Varsayılan profilsiz durumda otomatik ADC scan yoktur. Mevcut v26 host divider nominal165µA yükü ayrıca devam eder.

## Ana uygulama

Guard startup, UART/SRAM başlangıcından sonra çağrılır. Döngüde guard poll, UART poll'dan önce çalışır. READ/STOP/USB geldiğinde kaynak kapanır; kullanıcı iptali mühürlü OCR işini de siler. Normal güç/transport iptali yalnız kaynak sahipliğini siler, mühürlü host işi korunur. Köprü güç sahibiyken yeni ham sensör/kapak/sağlık/USB flash hizmeti başlatılması mevcut izin kapılarına eklendi. Servo/sağlık çekirdekleri kaldırılmadı; gerçek hareket sağlayıcısı hâlâ varsayılan geçersizdir.

Manuel API'ler `BridgeHardware.h` içindedir: configure,clear fault,request on,cancel,retry shutdown ve raw snapshot. Bunlar fiziksel READ/Android/OCR kullanıcı akışının tamamlanması değildir. Persistent epoch, gerçek ESP32-S3 kamera yakalama/Source, bulut OCR/TLS/TTS ve klinik sensör ölçümü hâlâ eksiktir.

## Kanıt

- **72 native GPIO/ortak ADC/guard-adapter senaryosu**, gerçek transport ve GPIO .cpp dosyalarıyla taklit HAL/register ortamında geçti.28 HAL çağrısının her hata konumu, ortak poison/lease, reentry, süre/sayaç taşması, profil değişikliği, stale UART grant, GPIO mode/pad hatası ve kapanış/STOP sahipliği kapsanır.7027 assertion; fiziksel test değildir.
- **52 gerçek UART kaynak register senaryosu**,256 bayt stage için1000 eşzamanlı frame ve yedi ek quiet denetimi geçti. ASan/UBSan açık; LSan ptrace ortamı nedeniyle kapalı,TSan uygulanmadı.
- Gerçek ST HAL/CMSIS ile tam Cortex-M33 ELF/HEX/BIN **133884 bayt** (131788 text +2096 data). UART1 vektörü, GPIO startup çağrısı, main→guard/UART poll, tek ADC ve tek512 KiB SRAM3 denetlendi; DCMI node yoktur. Native main hostta yürütülmedi.
- `_ebss=0x20008634`;192KiB ana RAM'de mevcut4096bayt heap/min-stack rezervi sonrası158156bayt atanmış olmayan pay. Bu gerçek en kötü stack/ISR/CPU yükü ölçümü değildir.
- V26'nın sekiz MCU pin-ağ eşlemesi native kaynak/ELF ve XML ile denetlendi. V26 hâlâ384parçalı geçiş adayıdır;328geometri DRC,8eski açık hat uyarısı ve984çizilmemiş kenar bu firmware değişikliğiyle düzelmez.

Fiziksel tedarik/numune yoktur; firmware programlanmadı. Tam47×41×9,85mm/60g, gerçek pil süresi, kapak kuvveti/tutma/çevrim/ergonomi ve nabız/SpO₂ doğrulaması açık. Kalifiye supply/thermal profil ve bağımsız donanım kesmesi yoktur. USB'nin devralınmış1209:0001 VID/PID'si özel laboratuvar içindir.

`build_u575_bridge_guard.py`, `test_u575_bridge_guard.py`, `check_u575_bridge_guard_native.py` yeni raporları üretir. Paket, önceden izole kaynak build/test/audit tekrarı yapıldıktan sonra sabitlenir; ZIP'ten ikinci native tekrar ve BIN eşliği denetlenir. ST SDK kaynak/lisansları dahil, `/tmp/rehber-stm32-arm/bin` araç zinciri haricidir. ELF/MAP debug yolları nedeniyle hash eşliği iddia edilmez; test/native raporları ve BIN aynı olmalıdır.
