# Kamera köprüsü için anahtarlanan güç ve UART izolasyonu — KiCad taslağı

**Somut çıktı: ayrı bir KiCad şematiği ve 16 ayak izli, bağlantıları çizilmemiş PCB.** Bu, ana gövdedeki sabit taraf için devre önerisidir. Güncel 358 parçalı ana kart değiştirilmedi; ESP32-S3 köprüsü ve hareketli kamera kartı bu projede yoktur. 50 × 35 mm PCB dış çizgisi parçaları incelemek için kullanılan sahnedir; 47 × 41 × 9,85 mm bileklik kartı değildir.

KiCad'da [proje dosyasını](rehber-camera-bridge-power.kicad_pro) açıp [şematiği](rehber-camera-bridge-power.kicad_sch) ve [PCB'yi](rehber-camera-bridge-power.kicad_pcb) inceleyebilirsiniz. Ana alt sayfa `power-uart.kicad_sch`; yerel semboller ve ayak izleri pakette bulunur.

![Şematik önizlemesi](preview/power-uart.png)

## Devrede ne var?

- **U1701 TPS22916CYFPR:** yavaş açılan, aktif-yüksek C varyantı; kamera köprüsünün 3,3 V beslemesini anahtarlar. Kapatıldığında QOD çıkışı boşaltmayı amaçlar. **Akım sınırlaması yoktur.** [TI SLVSDO5F, Tablo 5-1 ve 8-1/8-2](https://www.ti.com/lit/ds/symlink/tps22916.pdf).
- **U1702 TXU0202DTTR:** A1→B1Y ve B2→A2Y olmak üzere ters yönlü iki UART kanalı. A beslemesi MCU_3V3, B beslemesi anahtarlanan BRIDGE_3V3. OE ile çıkışlar yüksek empedansa alınır; Ioff/VCC izolasyonu kapalı besleme durumları için üretici özellikleridir. Bu devrede ölçülmüş sıfır geri besleme garantisi değildir. [TI SCES942A, Tablo 6-1 ve §9.3](https://www.ti.com/lit/ds/symlink/txu0202.pdf).
- Güç enable ve OE için ayrı 100 kΩ pulldown; UART yollarında iki 33 Ω seri direnç. HOST_RX pullup'ı sürekli MCU beslemesine, köprü RX/TX pullup'ları **yalnız anahtarlanan beslemeye** bağlıdır. Değerler sinyal bütünlüğü ölçümüyle onaylanmadı.
- İki 4,7 µF ve iki 100 nF kapasitör adayı; etkin kapasite/ESR ve kablo üzerinden köprüye sağlanan geçici akım doğrulanmadı. Bunlar hareketli SiP'nin kendi yakın bulk/bypass bankının yerine kabul edilmedi. 100 kΩ ek çıkış bleeder'ı mevcut.

J1701 altı temaslı host arayüzü, J1702 dört temaslı hareketli arayüz için **proje rezervleridir**. Seçilmiş soket veya çevrim ömrü onaylı kablo değildir. Hareketli sınırda güç, GND, TX ve RX bulunur; gerekli ek dönüş/koruma iletkenleri henüz belirlenmedi. Host tarafındaki güç/OE GPIO'ları ve ölçüm/PG sinyali ana devreye atanmadı. Sinyal izolasyonu galvanik izolasyon değildir; GND ortaktır.

## Güç sıralaması ve kalan riskler

Önerilen kapatma sırası: yeni yakalamayı durdur, aktarımı iptal et, TX kuyruğunu sınırlı sürede boşalt veya at; OE'yi LOW yap; host TX'i kontrollü LOW seviyesine getir; güç anahtarını kapat; düşen gerilimi doğrula ve oturum/görüntü kimliklerini geçersizleştir. Bu akış **henüz yazılımda uygulanmadı ve bir donanım gerilim izleyicisine bağlanmadı**. QOD için tipik değer veya sabit bekleme süresi, gerçek sıfır güç kanıtı sayılmaz.

Açılışta OE kapalı tutulmalı; köprü beslemesi ve UART hazır olmalı, RX kuyruğu temizlenmeli, yeni istek kimliğiyle el sıkışma yapılmalıdır. Üst capture/READY protokolü henüz yoktur. Ani ray kaybı/MCU reseti, kapalı beslemeye I/O kaçağı, çıkışın boşalma süresi ve 2 Mbaud dalga biçimi fiziksel olarak sınanmalıdır.

MCU_3V3 kaynağının ek köprü/kamera yükünü kaldırdığı gösterilmedi. Ortak beslemenin düşmesi ana işlemciyi, servo denetimini ve sağlık sensörlerini etkileyebilir. Bu yüzden bu parça seçimi son ürün besleme onayı değildir. Kısa devre/tepe akım koruması, kablo ESD'si ve gerekiyorsa ayrı regülatör/topoloji hâlâ değerlendirilmelidir. Yeni güç devresi eklendi diye pil ömrü iyileştiği iddia edilmez.

İki IC de seçilen paketlerde 0,5 mm maksimum yüksekliğe sahiptir. Bunlar önceki **0,49 mm** batarya üstü bütçeye otomatik sığmaz. Kart tarafı ve gerçek yerleri çözülmedi. Kapasitör, lehim ve montaj toleransları ayrıca hesaba katılmalıdır.

## Native doğrulama

`build_camera_bridge_power.py` ve bağımsız `check_camera_bridge_power.py`:

- 16 referans, 46 elektriksel bakır terminal; üretici numaraları, netler ve PCB pin işlevleri karşılaştırıldı.
- **ERC 0; geometri DRC ihlali 0; şematik–PCB uyumsuzluğu 0.** Buna karşılık **35 bağlantı eksik, çizilmiş iz/via yok**. Üretime hazır PCB değildir.
- Varsayılan net sınıfı 0,2 mm açıklıkta. Yalnız U1701'in kendi YFP pad çiftleri için 0,15 mm koşullu kural var; kaynak pad merkezleri 0,4 mm, çapları 0,23 mm. DRC muafiyet listesi boş. Bu ince paket için montajcı kabulü ve gerçek kaçış yönlendirmesi alınmadı.
- Ayak izleri mevcut projeden birebir kopyalandı. Birincil TI PDF metnindeki pin/mode tabloları yeniden okundu; bu aşamada yerel PDF indirmeleri DNS hatasıyla başarısız oldu. Yeni yerel PDF görsel doğrulaması yapıldığı iddia edilmez. KiCad SVG'si PNG'ye çevrilip incelendi.

Yeni 14 sabit devre elemanının proje courtyard toplamı **22,6276 mm²**; iki arayüz temas rezervi ayrıca **32 mm²**. Önceki kamera+üst direnç aktarımı varsayımının 35,09372 mm² iyimser payından yalnız bu 14 parçayı çıkarmak **12,46612 mm²** bırakır. Köprü işlemcisi, hareketli kart, gerçek soketler, diğer bankanın bağlantıları ve yönlendirme hâlâ bu hesapta yoktur. Bu, önceki modele yapılan açıklayıcı alan muhasebesidir; yeni tam kart yerleşimi veya sığma kanıtı değildir. Mevcut ana kartın alan açığı değişmedi.

Batarya, servo ve kamera ana gövdede; toplam 60 g hedefi korunur. Gerçek kuvvet/sıkışma önleme, tutunma, kablo çevrim ömrü, ergonomi, kütle, pil süresi ve nabız/SpO₂ ölçümleri açık kalır.
