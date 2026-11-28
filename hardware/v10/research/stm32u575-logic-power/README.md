# ADC kontrollü logic güç sıralamasının STM32 bağlantısı

[Yeni STM32 hedefi](../../../../firmware/stm32u575/RehberU575LogicPower/main.cpp), önceki güç sıralaması çekirdeğini gerçek uygulama döngüsüne, tek ADC1/PRE sahibine, GPIO kontrolüne ve hareket sensörü iznine bağlar. **Ölçülmüş bir donanım profili sağlanmadı; otomatik başlatma yoktur.** Varsayılan açılışta sağlık logic/OE/LED kapalı, hub reset isteği etkindir. Bu sürüm gerçek nabız/satürasyon ölçümü veya fiziksel doğrulama değildir.

## Bağlanan yol

`LogicPowerConfigure/Begin → Stm32LogicPower → LogicPowerSequence → mevcut NrfHostApplication/PRE sahibi + aynı HealthRailMonitor + gerçek GPIO fonksiyonları`.

Ana döngü önce mevcut uygulamayı, sonra güç sıralamasını, ardından hareket sürücüsünü çalıştırır. Başlangıçtaki normal uygulama ve kamera/servo/navigasyon kaynakları korunur. Güç denetimi sırasında manuel ADC Begin/Take/Cancel girişleri aynı monitörü tüketemez; boş/iptal/fault/bekleyen paket durumları tek tüketicide tutulur. Held durumunda ADC otomatik tekrar çalıştırılmaz. Güç sıralaması Off olduğunda eski manuel ADC tanılaması kullanılabilir. Bir foreground turunda güç sahibi en fazla bir mantıksal ADC örnek adımı yaptırır; mevcut ADC backend'i bu örnekte aynı kilit altında dummy+tutulan dönüşüm çiftini yürütür.

PRE henüz hazır değilken yalnız host VDDA kanıtını tazelemek için kapalı sağlık devresi taranır; bu aşama GPIO açmaz. Eski bir paketin kuyruğu PRE rampası sırasında yeni kanıtı engellemez. Host VDDA hata aralığı ve75ms yaş sınırı, taze mevcut PRE izniyle birlikte değerlendirilir. ADC hatası host kanıtını hemen siler; hata eski iyi VDDA ile atlatılamaz. Host kanıtı, sağlık logic/OE oturumundan ayrı yaşlanır; GPIO değişiminden sonraki sağlık rail taramaları ayrıca zorunludur. Böylece epoch değişiminden sonra yeni tarama başlayabilir; eski sağlık rail verisi yeniden kullanılmaz.

## GPIO ve ölçüm izni

Gerçek yeni GPIO girişleri yalnız logic enable ve arayüz OE HIGH isteğini yapabilir. LED açma veya hub reset bırakma işlevi eklenmedi. Her pozitif işlem öncesi güç sahibinin profil/lease/PRE/host kanıtı ve çekirdeğin beklenen evresi gerekir; pin modu, pull, latch ve pad durumu da denetlenir. İşlemden sonra izin ve pinler tekrar denetlenir. İzin kaybı, başarısız yazı/geri okuma veya oturum sayacı doygunluğu başarı olarak kabul edilmez; GPIO kapatma isteği denenir. Oturum sayacı tükenince yeni HIGH yazısı yapılmaz.

`RehberLogicEnableGrant` güvenilen firmware çağrı sözleşmesidir; bir fiziksel ölçüm raporunu veya güvenlik kimliğini onaylayan mekanizma değildir. Ölçülmüş profil alanlarının doğru ve tam olması donanım sahibinin sorumluluğudur. Testteki sentetik profil cihaza uygulanmamalıdır.

Durumlar:

| Durum | Logic | OE | LED isteği | Reset bırakma | MFIO |
|---|---|---|---|---|---|
| Isolated | LOW | LOW | LOW | LOW | Giriş/pullsuz |
| LogicOnly | HIGH | LOW | LOW | LOW | Giriş/pullsuz |
| Interface | HIGH | HIGH | LOW | LOW | Giriş/pullsuz |

Bunlar MCU kontrol pinlerinin istek/geri okumalarıdır; dış IC pini, gerçek yüksek empedans, filtrelenmiş RSTN veya sıfır LED akımı kanıtı değildir. Logic ve OE geçişleri yeni epoch oluşturur. Üç ayrı paket/40ms ve tam ADC hata aralığı denetimi logic açılışından sonra ve OE geçişinden sonra yeniden yapılır. Kapanışta GPIO izolasyonundan sonra logic ve LED düşük gerilim aralıkları doğrulanmadan normal PRE release istenmez. Kullanılan100–200mV eşiği, ölçülmüş hata sınırına bağlı proje politikasıdır; literal sıfır volt değildir.

## STOP ve hareket sensörü

NrfHostApplication'ın yeni, varsayılan false `externalVitalsOwner` parametresi vardır. Bu hedefte normal STOP/motor hatası, güç sıralaması sağlık lease'ini tutarken onu doğrudan bırakmaz; modem kapanışı sağlık PRE hakkını koruyabilir. Aynı foreground turunda güç sıralaması iptali alır, izni geçersiz kılar ve GPIO/ADC kapanışını yürütür. Sürekli basılı STOP her turda deşarj süresini yeniden başlatmaz. USB takılması ve motor sağlıksızlığı da aynı iptal yolundadır.

Kaynağın kendi algılama hatası veya fiziksel kaybı lease'i dışarıdan kaldırabilir. Bu durum normal kapanış başarısı sayılmaz; bileşen ready vermez. Başarısız release çağrısı zaten etkili olmuşsa geçmiş kesmeyi geri alamaz. Held kaydı her zaman PRE'nin fiziksel olarak kaldığının kanıtı değildir. Fiziksel rail/backfeed/akım ve bağımsız hızlı arıza koruması hâlâ nitelendirilmelidir.

Gerçek main'de Stm32MotionSession artık yalnız Nrf PRE/pin durumuna bakmaz; Stm32LogicPower'ın taze `ready()` sonucunu kullanır. STOP, ADC hatası, epoch/lease/pin kaybı veya stale güç kanıtında eski FIFO paketi alınamaz. ARM çağrı yolunda hareket izninin doğrudan LogicPowerSequence::ready'ye gittiği denetlendi. Bu hazır durumu yalnız logic/I²C erişimidir; hub boot veya sağlık ölçümü hazır değildir.

## Doğrulama ve sınırları

[Host raporu](read-test-check.json):72949 taklit senaryo/kombinasyon ve1492553 denetim. Toplamın65.536'sı önceki kayıt/değer,2.048'i kayıt/uzunluk taramasıdır; fiziksel test sayısı değildir. Yeni birleşik15 senaryo/5097 denetim gerçek GPIO kodunu, HealthRailMonitor'ı, güç portunu/çekirdeğini ve hareket izin/FIFO yolunu birlikte çalıştırır; PRE sahibi ve ADC/rail etkileri modeldir. Varsayılanın açılmaması, ADC kullanım çakışması, uzun PRE rampasında host kanıtı yenileme, sürekli STOP, gerçek gerilim düşmemesi modeli, Held'den açık stop ile çıkış, GPIO sonrası izin iptali, oturum doygunluğu ve warmup ADC hatasının eski host kanıtıyla atlatılmaması denetlenir.

Ayrı gerçek NrfHostApplication testinde, yeni dış sağlık sahibi flag'i ile STOP'un lease'i erken bırakmadığı doğrulandı.45 izolasyon testi gerçek GPIO ile gerçek PRE controller'ını ayrıca çalıştırır.1605 çekirdek,400 ADC ve önceki kamera/servo/navigasyon/FIFO regresyonları da geçti. ASan/UBSan etkin; ptrace nedeniyle LSan kapalı. Tüm main.cpp ve transport_hardware.cpp gerçek HAL etkileriyle hostta yürütülmedi; birleşik testte PRE sahibinin modellenmesi, bütün sistemin fiziksel veya tek testte uçtan uca doğrulandığı anlamına gelmez.

[Native denetim](native-check.json): **128232 bayt Cortex-M33 firmware**. ELF/HEX/BIN aynı flash içeriği,58 gerçek GPIO-net eşleşmesi, tek I²C1/ADC1 sahibi, statik bellek/vector/flash sınırları ve gerçek ARM GPIO/ADC/power/motion çağrı yolu denetlenir. Otomatik LogicPowerBegin çağrısı yoktur. Firmware flash edilmedi. Önceki77 hedef dosyasından73'ü byte olarak korunur; VitalsHardware.cpp, NrfHostApplication.h, main.cpp ve linker değişti; üç başlık eklendi. KiCad ve mekanik aşamalar aynı kaldı.

API'ler güvenilen foreground çağrılarıdır: `Rehber_LogicPowerConfigure`, `Begin`, `Stop`, `Ready`. Hazır bir fiziksel profil yüklenmez. [İnceleme ZIP'i](../../../../release/rehber-stm32-adc-logic-guc-baglantisi-inceleme.zip) SDK/toolchain ve tam üretici PDF'lerini içermez. Yeniden üretim: `python3 scripts/tests/test_u575_logic_power.py`, `python3 scripts/firmware/build_u575_logic_power.py`, `python3 scripts/hardware/check_u575_logic_power_native.py`.

## Kalan işler

Gerçek gerilim/ADC/VREF/RC/kaçak/backfeed/arıza ve yük altında zamanlama ölçümleriyle profil hazırlanması; gerçek açılış/deşarj, RF/servo yükü ve pil tüketimi doğrulanması eksiktir. Hub MFIO/boot/reset protokolü, LED/AFE konfigürasyonu, ivme host-feed'i, optik algoritma/kalibrasyon ve gerçek nabız/satürasyon ölçümü tamamlanmadı.

Güncel KiCad354ref/352footprint,ERC0/DRC307/906 native bağlantısız kenarla kısmi devredir; U1561 ve Y1501 ayak izleri eksik. Servo, kamera ve batarya ana gövdede47×41×9,85mm; tek asimetrik kordon/toka dahil≤60g korunur. Tam sığma, sıkışma güvenliği, tutma/aktarma/FPC, dayanıklılık, ergonomi, gerçek ağırlık/pil süresi ve Android/OCR/ses/Türkiye operatör-IMEI kabulü de açık. Hedef tamamlanmadı.
