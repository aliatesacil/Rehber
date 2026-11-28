# Sağlık beslemeleri için ADC izleme devresi

[KiCad projesi](rehber-v22-health-sense.kicad_pro), [şema](rehber-v22-health-sense.kicad_sch) ve [kısmi PCB](rehber-v22-health-sense.kicad_pcb) önceki hareket sensörü aşamasını ilerletir. **354 şema referansı / 352 PCB ayak izi** vardır. İki sağlık beslemesinin DC gerilimini MCU'ya taşıyan aday devre eklendi; güç sıralaması ve gerçek ölçüm henüz uygulanmadı. [İnceleme paketi](../../../../../release/rehber-saglik-besleme-izleme-inceleme.zip).

| Kanal | Devre | MCU bağlantısı | Nominal ADC düğümü |
|---|---|---|---|
| Logic | PPG_1V8 → R1571 10k → ölçüm düğümü; R1572 10k ve C1571 100n düğümden GND'ye | PA5 / H12 / ADC1_IN10 | 1,8 V beslemede 0,9 V |
| LED | PPG_VLED → R1573 10k → ölçüm düğümü; R1574 10k ve C1572 100n düğümden GND'ye | PA7 / K14 / ADC1_IN12 | 3,8 V beslemede 1,9 V |

[ST DS13737 Rev10](https://www.st.com/resource/en/datasheet/stm32u575ag.pdf) tablo26, sayfa109–110 pin/ADC işlevleri birincil metinden ve yerel PDF görüntülerinden karşılaştırıldı. WLCSP90 sütunu kullanıldı: PA5/H12 ile PA7/K14. Bu iki pin önceki şema/PCB'de NC idi; mevcut56 firmware GPIO'su değiştirilmedi. İki ADC pininin firmware ataması ve tek mevcut ADC1 sahibine bağlantısı sıradaki iştir. I²C sürücüsü/ADC örneklemesi yeni bir çevre birimi sahibi açmamalı.

Dört direnç, mevcut R1501 ile aynı **Vishay CRCW020110K0FKED** adayını ve incelenmiş 0201 land'ini kullanır. İki filtre kondansatörü mevcut **TDK C0603X5R1A104K030BC** adayını ve aynı0201 land'ini kullanır. BOM alanları, üretici ve MPN gerçek şema sembollerine yazıldı. Yeni altı parça x=302 mm inceleme sütununda, gövde dışında durur; yönlendirilmedi. Bağlantılar yalnız şemada bırakılmadı: kısmi PCB'de MCU'nun iki pad ağı da güncellendi. Bu fiziksel montaj veya gövde içine yerleşim değildir.

## Elektriksel sınırlar

[Koşullu hesap](conditional-sense-screen.json): nominal ek yük, logic açıkken90µA ve LED beslemesi açıkken190µA; birlikte0,884mW. Bu yalnız dirençlerin yüküdür, bilekliğin pil süresi hesabı değildir. LED rail açık değilse o bölücünün rail kaynaklı sürekli yükü yoktur. Yeni ADC kondansatörleri10k üst dirençlerin arkasında olduğundan doğrudan LDO bypass toplamına eklenmedi; önceki24,8µF nominal bulk hesabı değişmedi.

Nominal bölme oranı1/2, Thevenin direnci5kΩ, RC0,5ms ve köşe frekansı yaklaşık318Hz'dir. ±%1 başlangıç direnci, ±100ppm/K ve −40…85°C için bağımsız işaretli sıcaklık köşeleri ayrıca hesaplandı. ±1µA giriş kaçağı **yalnız proje örneği varsayımıdır; doğrulanmış MCU sınırı değildir.** ADC kazanç/offset, VREFINT, VDDA, sıcaklık, kaçak, sayısal gürültü, gerçek kondansatör, yerleşim ve kalibrasyon hataları tamamlanmadığı için toplam ölçüm hata sınırı ve “besleme hazır” eşikleri henüz yoktur.10ms koşullu RC hesabı fiziksel rail doğrulaması değildir.

Bu düşük geçiren DC kanalları hızlı LED darbesi, kısa brownout veya aşırı akımı güvenilir biçimde yakalayan donanımsal interlock değildir. Besleme kapalı MCU'ya enjeksiyon/ters besleme, VDDA aralığı ve açık/kısa parça hataları nitelendirilmedi. Özellikle alt direnç açık kalırsa ölçüm düğümünün beklenen yarım gerilime bölündüğü varsayılamaz. Üst direncin akım sınırlaması tek başına güç kapalı davranışına onay değildir. Bunların ölçümü ve gerekli ek koruma, etkinleştirme öncesinde tasarımın parçası olmalıdır.

## Doğrulama

[Native denetim](native-check.json), altı parçanın12 padini ve her ADC ağındaki tam dört düğümü ayrı bir beklentiyle kontrol eder. Önceki345 ayak izinin **tam nesneleri** korundu. U201'de yalnız iki padin ağ/pin tipi alanı değişti; bütün geometrisi, diğer padleri ve eski pin–işlev–ağlar korundu. Yeni ağlar eklendiğinde KiCad'in yaptığı iç ağ numarası değişimi, isimle eşlenerek eski ID'lere geri taşındı; bu işlem bakır/bağlantı değişikliği değildir. Yollar, via, zone, kart kenarları ve DRC kuralları aynı kaldı.

[ERC/DRC raporu](rule-check-summary.json): ERC0, DRC307,499 **raporlanan** bağlantısız öğe ve2 eksik footprint. Raporlanan499, bütün yönlendirme grafiği değildir: native ratsnest grafiği önceki894 kenardan906 kenara çıktı. U1561/LIS2DW12 ve Y1501/kristal fiziksel ayak izleri hâlâ eksik. Yeni şema sayfası ve kısmi PCB'nin native SVG/PNG görünüşleri görsel incelendi.

![Yeni ADC izleme şeması](preview/health-rail-sense.png)

## Tamamlanmayan işler

ADC başlangıcı/sonlu örnekleme/dönüşüm, sağlık güç sıralaması, rail hata eşikleri ve gerçek ölçümler; hub/host-feed/nabız/satürasyon algoritması ve optik kalibrasyon açık. Güncel firmware [RehberU575MotionBus](../../../../../firmware/stm32u575/RehberU575MotionBus/main.cpp) olarak korunur; bu aşamada firmware değiştirilmedi ve sağlık ölçümü etkinleştirilmedi.

Servo, kamera ve batarya tamamen ana gövdede; kapalı47×41×9,85mm ve tek asimetrik kordon/toka dahil≤60g hedefi değişmedi. Tam PCB sığması, gerçek ağırlık, güç bütçesi/pil süresi, servo tutma/aktarma, sıkışma güvenliği, kamera FPC, dayanıklılık ve ergonomi doğrulanmadı.57,4g mekanik bütçe sağlık elektroniğini içermez. Android/OCR/ses ve Türkiye operatör/IMEI kabulü de tamamlanmadı.

Yeniden üretim: native KiCad/pcbnew ortamında `scripts/hardware/build_wrist_vitals_rail_sense.py`, `scripts/hardware/check_wrist_vitals_rail_sense.py`, ardından `python3 scripts/hardware/audit_wrist_vitals_rail_sense.py`, `python3 scripts/hardware/screen_wrist_vitals_rail_sense.py`, ve render ortamında `scripts/hardware/render_wrist_vitals_rail_sense.py`. Araç/SDK ve tam üretici PDF'leri ZIP'e eklenmez.
