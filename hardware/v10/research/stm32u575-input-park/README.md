# STM32 — iki servo giriş sensörünü açılışta uyutma

[Yeni kaynak hedefi](../../../../firmware/stm32u575/RehberU575InputPark), [uyku çekirdeği](../../../../firmware/stm32u575/RehberU575InputPark/InputHallPark.h), [gerçek ortak I2C bağlantısı](../../../../firmware/stm32u575/RehberU575InputPark/transport_hardware.cpp). [KiCad v25](../slider-feedback-circuit/README.md) içindeki U1601/U1602, servo anahtarlanan beslemesinden bağımsız MCU_3V3'e bağlıdır. Önceki yazılım bu iki cihazı uyutmuyordu. Bu sürüm açılışta uyku komutlarını gönderen sınırlı akışı ana döngüye bağlar.

**Bu, ölçülmüş düşük akım veya çalışan konum geri bildirimi değildir.** Yeni yazılımda da `Rehber_LidSliderRead` false döndürür; hareket, kamera izni ve fiziksel kalibrasyon varsayılan kapalıdır. Park sonucunun başarılı olması, guard/clutch/ADC/pasif tutma/PWM/Hall/slider doğrulamalarının yerine geçmez. Donanıma yükleme veya fiziksel test yapılmadı.

Açılış sırası:

1. Mevcut çıkış Hall sensörünün (U1409/0x35) açılış parkı tamamlanır veya hata ile sona erer; bu sırada giriş sensörlerine dokunulmaz.
2. Her giriş sensörü ayrı denenir:0x34 ve0x37. İlk ID erişimi yalnız uyandırmadır; NACK ve gelen baytlar kullanılmaz. Ardından en az1 ms yazılım beklemesi vardır.
3. Kimlik0x0D–0x0F okunur. Yalnız TMAG3001A1 için0x00/0x49/0x54 kabul edilir. A2 veya eski TMAG5273 kimliği kabul edilmez. Kimlikten önce yazma yoktur.
4. Normal/CRC kapalı I2C çerçevesi denetlenir. Desteklenmeyen CRC/alternatif okuma biçimine körlemesine yeniden yapılandırma yapılmaz; o cihaz hata sayılır. Bu akış genel amaçlı bilinmeyen durum kurtarma sürücüsü değildir.
5. Standby ve bilinen standart ayar yazılır/geri okunur. INT maskelenir/geri okunur.0x0C adres yazmacına U1601 için0x69, U1602 için0x6F yazılır ve doğrulanır. Böylece ADDR pininin uyku modundaki davranışına bırakılmaz.
6. Son işlem0x01'e0x01 uyku komutudur. ACK sonrası cihazdan tekrar okuma yapılmaz; okuma onu uyandırır. Sonuç **sleep command ACK** olarak kaydedilir, kalıcı/ölçülmüş uyku hali olarak değil.

Bir cihazda kimlik, çerçeve, I/O, geri okuma veya süre hatası olması diğer cihazın denemesini atlatmaz. Her cihazın250 ms yazılım deneme bütçesi vardır; yeni görev her `poll` çağrısında en çok bir işlem yapar. Son I2C işlemi bütçe sınırından sonra tamamlanabilir. HAL çağrılarının zaman aşımı2 ms'dir; çalışan HAL zaman tabanı ve düzenli önalan çağrısı varsayılır, gerçek WCET ölçülmedi. Meşgul veri yolu beklenirken çağrı hızlıca döner. İşlem ISR/PRIMASK/BASEPRI/FAULTMASK altında, başka lid/motion/camera I2C işlemi varken veya servo donanımı sessiz değilken başlamaz.

İki deneme bitince yeni görev artık I2C trafiği üretmez. Periyodik uyandırma veya otomatik hata tekrarı yoktur. Yerel sensor reseti/brownout sonrası durumun korunması izlenmez; yeniden başlatma/servis ve çalışma zamanı güç durumu kurtarma politikası henüz tamamlanmadı. Debugger veya gelecekteki başka bir görev sensöre erişirse kayıt, son komutun tarihi olarak kalır; güncel uyku durumu sayılmaz.

Mevcut tek I2C1 ve ADC1 korunur. Yeni park çağrıları yalnız0x34/0x37 ve gerekli birkaç yazmaç/değere izin verir. GPIO, genişletici, şarj entegresi, kamera, diğer sensör veya dönüşüm tetikleme adresine yazma yetkileri yoktur. HAL dönüşünde yetki/sessizlik yeniden denetlenir; başarısız veya kesintiye uğramış okumadaki kısmi baytlar çağırana kopyalanmaz. Yeni giriş parkı başarısızsa lid yapılandırma/hareket/READ yolu hazır sayılmaz. Park görevi kendi başına global güç reseti istemez; ortak fiziksel I2C arızasının diğer hizmetleri etkilemeyeceği iddia edilmez.

`rehber_input_park_status` durum, denenen cihaz maskesi, uyku komutu maskesi, iki hata ve komut zamanını taşır. Bu alanlar akım sensörü, yerinde kalma veya güvenlik kanıtı değildir. Önceki81 hedef dosyasından78'i byte olarak aynıdır; `main.cpp`, `TransportHardware.h`, `transport_hardware.cpp` değişti ve3 başlık eklendi. Eski transport uygulaması metni korunur; ana programdaki değişiklikler yalnız park nesnesi, çağrı sırası, durum ve ek lid koşullarıdır. KiCad ve mekanik bu sürümde değişmedi.

Doğrulama:

- 69 yaşam döngüsü senaryosu: ilk uyandırma NACK'i, her transferde hata, yanlış kimlik, bozuk veri, desteklenmeyen çerçeve, meşgul veri yolu, süre aşımı ve32-bit saat taşması.851968 adres/yazmaç/uzunluk/değer sınır bileşimi ayrıca tarandı; bunlar851968 fiziksel senaryo değildir.
- 18 test grubu gerçek `transport_hardware.cpp` içindeki yeni girişleri yürütür: veri yolu/işlem sahibi/IRQ maskeleri, adresleme, başarısız okuma çıktısı, HAL dönüşünde yetki kaybı ve iç içe çağrı reddi. HAL etkileri taklittir; ADC/GPIO/saat başlatma yolları host testte yürütülmedi.
- 6 birleşik açılış senaryosu gerçek eski Hall parkı, yeni çekirdek, STM32 adaptörü ve ortak transport kodunu birlikte yürütür. Hem eski Hall'ın başarılı parkı hem hatası; eksik/yanlış ilk giriş sensörü; ikinci sensörün yine uyutulması; bus meşgul ve saat taşması denetlendi. Ana döngü sırası testte elle sürüldü; `main.cpp` host üzerinde yürütülmedi.
- ASan/UBSan geçti. LSan ptrace ortamı nedeniyle kapalıdır. Cortex-M33 için **130144 bayt BIN** derlendi; ELF/HEX/BIN eşitliği,58 GPIO–güncel358 parçalı netlist, iki sensörün pin/adres eşleşmesi ve gerçek ARM park/adapter/HAL çağrıları incelendi. Son konum sağlayıcısının ARM'da false dönmesi de korunur.

[Test raporu](read-test-check.json), [native ARM incelemesi](native-check.json), [kaynak/varsayım incelemesi](source-review.json), [derleme](target-build-check.json). Kaynak [TI SLYS053C](https://www.ti.com/lit/ds/symlink/tmag3001.pdf) bölüm5.11/6.3.5/6.4.2/7.1.1–2/7.1.9/7.1.13–16'dır. Üreticinin tipik uyku akımı pil ömrü hesabına geçirilmedi. Servo enerjili/enerjisiz akım, uykuya gerçek geçiş, zamanlar, reset ve besleme kesintisi hâlâ ölçülmelidir.

Yeniden deneme: depo kökünde `scripts/tests/test_u575_input_park.py`, `scripts/firmware/build_u575_input_park.py`, `scripts/hardware/check_u575_input_park_native.py`. Native derleme sabitlenmiş ST SDK, GNU13.3 toolchain ve korunmuş önceki kaynak klasörlerine ihtiyaç duyar. Host test arşivinde gerekli taklit başlıklar ve kaynaklar vardır; tam SDK/toolchain dağıtılmaz. İnceleme manifestinden sonra aşama yeniden yazılmaz.

**Tam bileklik tamamlanmadı.** Ham sensör edinimi/CRC, eşlenmiş zaman damgası, gerçek0–9 mm kalibrasyonu ve konum sağlayıcısı eksiktir. Kavrama kuvveti, tutma, sıkışma güvenliği, sağlık ölçümleri, dayanıklılık ve ergonomi doğrulanmadı.358 parçalı PCB üretime hazır değildir; tam gövde içi sığma,47×41×9,85 mm/≤60 g ve pil ömrü henüz kanıtlanmadı. Batarya/servo/kamera ana gövdede kalma şartı değişmedi.
