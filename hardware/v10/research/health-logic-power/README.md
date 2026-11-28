# ADC geri bildirimli logic güç sıralaması çekirdeği

[Gerçek C++ kaynak](../../../../firmware/health/LogicPowerSequence.h), [testler](../../../../tests/stm32u575/health_logic_power_test.cpp) ve [test raporu](test-check.json). Bu yeni bileşen, sağlık logic beslemesi için PRE edinme, kapalı başlangıç kontrolü, logic açma, arayüz etkinleştirme, sürekli denetim ve ADC ile kapanış koşullarını uygular. **Henüz mevcut STM32 uygulamasına/HAL/güç sahibine bağlanmadı.** ARM çıktısı yalnız derleme nesnesidir; yüklenebilir firmware veya çalışan donanım değildir. Güncel gerçek uygulama [RehberU575HealthIsolate](../stm32u575-health-isolate/README.md) olarak korunur.

## İşleyiş

`Acquire → WaitPre → Baseline → LogicOn → VerifyLogic → InterfaceOn → VerifyInterface → Ready`.

Başlangıçta profil yoktur ve `begin` GPIO/power işlemi yapamaz. Güvenilen donanım sahibi, ölçülmüş donanım beyanı/rapor kimliği, logic/LED/VDDA toplam hata sınırları ve düşük gerilim kapanış eşiği sağlamalıdır. Sıfır hata sınırı kabul edilmez. Alanların sayısal denetimi gerçek ölçüm raporunu doğrulamaz veya kimliği onaylamaz; testlerdeki profil yalnız model içindir. Mevcut projede fiziksel ölçümlerle hazırlanmış bir profil yoktur.

PRE kullanımını tek mevcut sahip edinmelidir. `preReady`, yalnız lease biti değil, taze PRE doğrulaması ve nitelendirilmiş host3,3V kararlılığı sözleşmesidir. Başka bir sağlık sahibi zaten lease tutuyorsa bileşen onun GPIO'larına veya kullanımına dokunmaz. Başarısız edinme çağrısı kullanım hakkını yine de oluşturmuşsa sonuç belirsiz sayılır ve kendi edinilmiş kullanımını bırakmaz.

Önce LED/OE/reset/MFIO/logic kapatma isteği ve geri okuması gerekir. GPIO değişiminden önce başlamış ADC taraması kullanılamaz. Her kararlılık geçişi, en az üç farklı paket ve ilk–son tarama başlangıcı arasında en az40ms ister. Ölçümün nominal değeri yerine **tam hata aralığı** değerlendirilir: logic alt sınırı `nominal−logicError`, üst sınırı `nominal+logicError` olur. VDDA ve LED kanalları da kendi hata sınırlarıyla denetlenir.

[ADI MAX32664](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf) VDD çalışma aralığı1,71–3,63V, [MAX86140/MAX86141](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX86140-MAX86141.pdf) logic besleme aralığı1,7–2,0V'tur. Çekirdek, mevcut1,8V mimari için **1,710–1,900V proje penceresini** kullanır; bu sayılar üreticinin aynı ortak sınırı veya doğruluk garantisi değildir. Pencerenin tamamı içinde kalan ölçüm aralığı gerekir. Logic üst aralığı1900mV'yi aşarsa hata verilir; rampa sırasında düşük gerilim belirli süre beklenebilir. GPIO'da kapalı istenen LED rail'i yükselirse arayüz izni verilmez.

Logic hazır olduktan sonra arayüz isteği açılır; bu değişimin ardından yeni oturum/tarama ve üç paket/40ms kontrolü yeniden gerekir. `Ready` yalnız **logic ve arayüz erişim iznidir**. Hub reset bırakma veya LED açma metodu yoktur; MFIO giriş/pullsuz, reset isteği etkin ve LED kapalı kalmalıdır. Nabız/satürasyon hazırlığı veya ölçümü değildir. Tüketici durum etiketini değil `ready()` sonucunu kullanmalıdır: oturum, pin, PRE/lease veya ölçüm tazeliği kaybolursa poll çağrılmadan da izin false olur.

## Kapanış ve hata

`stop → StopIsolate → Discharge → Release → Off`.

Stop ölçüm/oturum iznini hemen geçersiz kılar. GPIO kapatma onayından sonra, o işlemden sonra başlayan yeni ADC taramaları gerekir. Hem logic hem LED üst hata sınırı, bildirilen düşük gerilim eşiğinin altında en az üç paket/40ms kalmadan PRE bırakma isteği yapılamaz. Eşik100–200mV proje politikası aralığındadır; **sıfır volt, fiziksel yüksek empedans veya LED akımının sıfır olması anlamına gelmez.** Sonucun fiziksel anlamı ölçülmüş hata sınırlarına ve backend sözleşmesine bağlıdır.

Hatalar ölçümü geçersiz kılar, edinilmiş kullanım için GPIO kapatmayı en iyi çabayla dener ve Held durumunda otomatik işlem/yeniden deneme yapmaz. Hata yolunda PRE release çağrısı yoktur. Ancak release çağrısının kendisi başarısız olmuşsa işlem fiziksel olarak etkili olmuş olabilir; bileşen önceki kesmeyi geri alamaz ve kapanış başarısı bildirmez. `holdsLease()` kendi kayıt durumudur; dış donanımda PRE'nin hâlâ var olduğunun kanıtı değildir. Açık bir `stop` talebiyle kapanış yeniden denenebilir. Başarıdan sonra yeni `begin` gerekir.

Her poll normalde bir dış işlem veya bir sonlu ADC örnek adımı yapar; hata temizliği ek OFF isteği yapabilir. Başlangıç alt evreleri500ms, kapalı-baseline ve deşarj evreleri1000ms, dış poll aralığı10ms ile sınırlıdır. GPIO/ADC callback süre bütçesi5ms, acquire/release50ms'dir; bloklayan callback önceden kesilemez. ADC paketinde tarama≤50ms, paket yaşı≤25ms, en eski tarama başlangıcı yaşı≤75ms ve monoton sıra/zaman koşulları aranır. Kanallar eşzamanlı ölçüm değildir; kararlılık ve hata sınırları fiziksel nitelendirmenin yerine geçmez. Tek foreground sahibi gerekir; ISR/eşzamanlı/reentrant kullanım yoktur.

## Doğrulama

1605 taklit senaryo/9820 denetim ASan/UBSan altında geçti; LSan ptrace ortamında kapalıdır. Referans tam çevrimin258 dış işlem noktasına hata, oturum/pin/PRE/lease kaybı ve gecikme enjekte edildi. Normal başlama/kapanma, fiziksel profile ait olmayan varsayılanın reddi, belirsiz acquire/release yan etkileri, kapalı gerilim/logic/VDDA aralık sınırları, hızlı örneklerin40ms yerine geçmemesi, eski/gelecek/tekrar sıra/zaman paketleri, saat sarımı, stale grant, Held'de işlem olmaması ve açık kapanış sonrası yeniden başlatma denetlendi. Beklenen GPIO oturum değişiklikleri hata sayılmadan yeni paket ister. Bunlar donanım testleri değildir.

Cortex-M33/hardfloat nesne derlemesi ve beş probe sembolü denetlendi. Probe işlevleri yalnız bu bileşenin derlenebilirliğini gösterir. STM32 main/HAL veya tam firmware yeniden bağlanmadı; flash/pin/ADC/rail ölçümü yapılmadı. [İnceleme paketi](../../../../release/rehber-adc-logic-guc-siralamasi-cekirdegi-inceleme.zip), kaynak/test ve nesne derlemesini içerir; önceki hedefler, SDK/toolchain ve tam üretici PDF'leri ZIP'te yoktur. Yeniden çalıştırma: `python3 scripts/tests/test_health_logic_power.py`.

## Uygulamaya bağlamak için kalan işler

Gerçek LogicPowerIo, tek NrfHostApplication/PRE sahibi ve **aynı** HealthRailMonitor nesnesini kullanmalıdır. Pozitif logic/OE GPIO işlemleri, pin durumları ve oturum değişimi bağlanmalı; manuel ADC tanılaması ile aynı paketi iki tüketicinin alması engellenmelidir. Mevcut uygulamanın STOP/fault/lease bırakma yolları bu akışa katılmadan ADC kontrollü deşarj var denemez. Hareket sürücüsünün izni, yalnız eski pin/PRE kontrolü yerine bu bileşenin taze `ready()` sonucuna bağlanmalıdır. Gerçek devre ölçümlerinden hata profili hazırlanması ayrıca eksiktir; örnek test profili cihaza uygulanmamalıdır.

Hub MFIO/boot/reset protokolü, LED/AFE programı, ivme host-feed'i, optik kalibrasyon ve gerçek sağlık ölçümü de tamamlanmadı. Servo, kamera ve batarya tamamen ana gövdede47×41×9,85mm; tek asimetrik kordon/toka dahil≤60g hedefi korunur. Gövdeye tam sığma, sıkışma güvenliği, tutma/aktarma/FPC, dayanıklılık, ergonomi, gerçek ağırlık/pil süresi, bütün PCB yolları ve Android/OCR/ses/Türkiye operatör-IMEI kabulü açık. Hedef tamamlanmadı.
