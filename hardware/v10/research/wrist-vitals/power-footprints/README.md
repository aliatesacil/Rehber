# Sağlık reseti ve güç çiplerinin ayak izleri

[KiCad projesi](rehber-v15-health-power.kicad_pro) ve [kısmi PCB](rehber-v15-health-power.kicad_pcb): **341 şema referansı / 315 PCB ayak izi**. Önceki312 ayak izi, pad ağları/konumları, yollar ve zone tanımları korundu. Üç yeni IC x=256 mm inceleme konumundadır; kart/gövde sınırına yerleştirilmedi. **26 sağlık ayak izi hâlâ eksiktir.** Gerçek optik LED/fotodiyot ve IMU parçaları bu341 referansa henüz dahil değildir; bu sayı tamamlanmış BOM değildir.

| IC | Seçim | PCB durumu |
|---|---|---|
| U1505 reset tamponu | SN74LVC1G07DPWR | DCK yerine küçük DPW; yeni maske tanımlı ayak izi |
| U1506 1,8 V LDO | TPS7A2018PDQNR | Mevcut aynı U701 parçasının DQN ayak izi kullanıldı |
| U1507 LED anahtarı | TPS22916CYFPR | Yeni YFP0004 ayak izi |

**DPW kaynağı görsel olarak incelendi.** [TI SN74LVC1G07 Rev AG](https://www.ti.com/lit/gpn/sn74lvc1g07) PDF sayfa3 pin tablosu ve sayfa23/24/25 paket/land/stencil çizimleri yerelde render edilip açıldı. DPW0005A /4223102D03/2022: azami0,85 ×0,85 ×0,4mm; ortadaki pin3 GND'dir. Pin1 NC, pin2 A, pin4 Y, pin5 VCC; elektriksel pin numaraları eski DCK devresiyle aynı kaldı.

DPW sinyal maske/pasta açıklıkları0,42 ×0,22mm; iç köşe pahı ve0,06mm kısa kenarı, dış köşelerinR0,05'i işlendi. Bakır, maske açıklığından en az0,05mm geniş olacak şekilde üretildi; bu genişlik proje seçimidir. Ortadaki Cu/maske/pasta nominal kare boyları0,35/0,25/0,24mm ve dönüş45°'dir. Native alanda ground pasta/maske oranı yaklaşık%91,85 çıktı; üretici örneğinin yaklaşık%92 değerine yakın. Yuvarlatma/poligon yaklaşımı ve baskı süreci ayrıca doğrulanmalıdır.

**Merkez ground için via eklenmedi.** Üretici çizimindekiØ0,1mm via örneği otomatik olarak üretim kabulü sayılmadı. Merkez pad'in kaçış yolu veya dolgulu/kapalı via-in-pad süreci henüz çözülmedi; mevcut varsayılan track açıklıklarıyla routability kanıtı yoktur. Küçük DPW paketini seçmek tek başına üretilebilir yerleşim sağlamaz.

DQN ayak izi, önceki aynı TPS7A2018PDQNR parçasıyla byte düzeyinde aynıdır. Bu kontrol mirası doğrular; üretici çizimiyle yeni ve bağımsız bir doğrulama değildir. Ground köşe yuvarlatması, maske ve pasta şekilleri güncel [TPS7A20 veri sayfasıyla](https://www.ti.com/lit/ds/symlink/tps7a20.pdf) ayrıca karşılaştırılmalı. Kaynak PDF'nin yerel indirmesi DNS hatasıyla başarısız oldu; yeni görsel kontrol bekliyor.

YFP için [TI TPS22916](https://www.ti.com/lit/ds/symlink/tps22916.pdf) pin ve paket/land/stencil tabloları metinden incelendi; yerel PDF görsel kontrolü DNS hatası nedeniyle bekliyor. Azami paket0,81 ×0,81 ×0,5mm; pitch0,4mm, CuØ0,23mm, ayrı pasta0,25mm/R0,05. Maske radyal payı0,03mm proje seçimidir; nominal maske açıklığıØ0,29mm olur. PinlerA1 OUT,A2 IN,B1 GND,B2 ON olarak bağlandı. YFP'nin0,5mm azami yüksekliği önceki0,49mm üst bölüm tahsisine sığmış sayılmaz.

[Native kontrol](native-check.json): üç yeni IC'nin14 numaralı land'i ve adsız maske/pasta açıklıkları, gerçek PCB yeniden açılarak kontrol edildi. DPW'de5 Cu/5 maske/5 pasta şekli; merkez ground ve minimum Cu aralığı yaklaşık**0,10734mm** doğrulandı. Adsız açıklıklara ağ verilmedi. Tüm şema pin–işlev–ağ eşleşmeleri korundu; güncel firmware'deki56 GPIO da fiziksel U201 pad ağlarıyla eşleşir. [Görünüş](preview/pcb/power-land-detail.png), native pad poligonlarından oluşturuldu; birleşik mask/paste pad'lerinde gerçek genişleme/daralma değerleri uygulanır. Görünüş görsel olarak incelendi.

Eski DRC kuralları dosyanın başında aynen korundu. Yalnız aynı yeni IC'nin pad çiftleri için koşullu açıklık kuralları eklendi: U1505/U1506 için0,10mm, U1507 için0,15mm. Global, track ve diğer parça kuralları değiştirilmedi. **Bu yeni paket içi proses koşullarının üretici/fabrikasyon kabulü yoktur.** Nominal CAD mesafesinin geçmesi üretim toleransı, lehim köprüsü, mask kayması veya montaj güvenilirliği kanıtı değildir.

[KiCad raporu](rule-check-summary.json): **ERC0; DRC307 bulgu; bu çalıştırmada499 unconnected_items; parity yalnız26 eksik footprint.** Yeni yol çizilmedi. Eksikler:18 kondansatör,5 direnç, optik AFE/hub ve kristal. Gerçek LED/fotodiyot/IMU, rail izleme, hub protokolü, optik/algoritma ve fiziksel sağlık ölçümü de tamamlanmadı. Kart üretime hazır değildir.

[56 GPIO'lu firmware hedefi](../../stm32u575-vitals-pins/README.md) korunur; yeni reset paketinde mantık/pin numaraları değişmedi. Servo, kamera ve batarya tamamen ana gövdede kalır.47 ×41 ×9,85mm ve kordon/toka dahil≤60g hedefi korunur.57,4g mekanik bütçe sağlık elektroniğini içermez. Tam sığma/yollar, gerçek ağırlık/pil süresi, ergonomi ve servo sıkışma/tutma/dayanıklılık doğrulaması açık.

Yeniden üretim: yerel KiCad runtime/Python ortamında `build_wrist_vitals_power_pcb.py`, `check_wrist_vitals_power_pcb.py`, `audit_wrist_vitals_power_pcb.py`, `render_wrist_vitals_power_pcb.py`. Geometry üreticisi `build_wrist_vitals_power_lands.py`, Shapely bulunan placement-python ortamını kullanır; native checker da bu ortamda çalıştırılır. Önceki aşamalar ve yerel TI PDF indirmesi girdidir. Kaynak URL/SHA ve görsel inceleme sayfaları [source-review.json](source-review.json) içindedir. İnceleme ZIP'ine üçüncü taraf PDF'nin tamamı ve runtime/SDK eklenmedi; türetilmiş KiCad dosyaları, kod ve raporlar eklendi.
