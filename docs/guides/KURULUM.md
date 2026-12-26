# Montaj, derleme ve ilk kullanım

**PoC (ESP32-CAM) telefonsuz kullanım:** telefon yalnız ilk kurulumda gerekir; günlük kullanım bileklikteki tuşlar ve bas-konuş ajanıyla yapılır. Adımlar: [TELEFONSUZ_KULLANIM.md](TELEFONSUZ_KULLANIM.md). Aşağıdaki bölümler v0.2 nRF52 hattına aittir.

**v0.2:** Bileklik kendi GPS alıcısını içerir. GPS kartı bağlantıları, USB ile rota yükleme ve telefonsuz kullanım için [GPS kılavuzunu](../architecture/GPS.md) izle. Aşağıdaki günlük akış telefonlu moda aittir. v0.1 kartı yeni firmware ile pin uyumlu değildir: STOP D8, GPS UART D6/D7, GPS güç D10.

## 1. Parçalar ve mekanik montaj

`hardware/v02/bom.csv` ana kart parçalarını ve harici bileşenleri; `hardware/v02/gnss/bom.csv` GPS kartının parçalarını içerir. Dirençler 0805, en az 0,125 W; kapasitörler belirtilen gerilimde veya daha yüksek ve seramik olmalı. Pil korumalı tek hücreli LiPo olmalı: aşırı şarj/deşarj ve aşırı akım koruması bulunan paket. Pilin üretici şarj sınırı en az 50 mA olmalı. Kullanılacak motorun 3 V çalışma ve başlangıç akımı ölçülmeli; tek motorun başlangıç akımı 200 mA altında kalmalı. MCP1700 250 mA sınıfında olduğundan daha güçlü motor doğrudan ikame edilmez.

1. Kartın altına pil yerleştirmeden önce F1, R/C, U2, Q1/Q2 ve diyotları lehimle. U2 ve Q1/Q2 aynı SOT-23 şekline rağmen **farklı pin işlevlerine** sahip; birbirleri yerine takılmaz.
2. SS14 diyotlarının çizgili katodu VMOTOR/pin 1'e bakar. AO3400A pin 1 gate, pin 2 source/GND, pin 3 drain'dir. MCP1700T-3002E/TT pin 1 GND, pin 2 OUT, pin 3 IN'dir.
3. XIAO için 2,54 mm aralıklı iki adet 1×7 soket kullan. Sıralar arası merkez mesafe 15,24 mm. USB soketi kartın üst kenarına bakar. **Plus kart veya farklı XIAO ailesi kullanılmaz.** İlk siparişten önce elindeki modülle 1:1 çıktı üzerinden ölçüleri karşılaştır.
4. J2 pin 1'i XIAO'nun altındaki BAT+ pedine, J2 pin 2'yi BAT−/GND pedine kısa ve yalıtımlı kablolarla bağla. Bunlar PCB başlıklarında bulunmayan pil bağlantılarıdır. 5 V veya 3V3 pinine pil bağlama.
5. J1 pin 1 pil artı, pin 2 pil eksi. Kare ped pin 1'dir. Pil kablo renklerine güvenmek yerine polariteyi ölç.
6. J3 sol motor, J4 sağ motor; her ikisinde pin 1 motor artı, pin 2 anahtarlanan motor eksi. Motorları bileğin farklı taraflarına sabitle. Motor kabloları kısa ve birlikte bükülmüş olmalı; pil/anten yanından dolaştırma.
7. SW2 okuma, SW3 durdurma. Fiziksel güç anahtarında pin 2 ortak, pin 1 ON, pin 3 OFF tarafıdır. Anahtar yönünü ohmmetreyle işaretle.
8. Elektroniği terden/cilt temasından yalıt. Anten bölgesi üzerinde veya altında pil, metal kayış, vida ya da motor bulunmasın. Pil, kasanın alt yarısına yerleşir. Motorlar ayrı kayış ceplerindedir.

Kasa bir **ölçüye uyarlanacak taslaktır**. `mechanical/enclosure.scad` içinde `part` değerini `base`, `lid`, `button` veya `motor_pod` yapıp OpenSCAD'de F6 ile işleyebilirsin. Soket yüksekliği, düğme basma mesafesi, USB fişi ve pil kalınlığına göre tolerans ayarı gerekir. Gövde kenar destekleri kartı taşır; kartta montaj deliği yoktur. Pil ezilmemeli; baskı yüzeyleri/kenarları cilt için uygun kapatılmalı. Su geçirmezlik veya biyouyumluluk doğrulanmadı.

## 2. Firmware yükleme

Arduino IDE'de ek kart paketi adresi:

```text
https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json
```

**Seeed nRF52 Boards 1.1.13** kur; **Seeed XIAO nRF52840** seç. mbed çekirdeği kullanılmaz. `firmware/nrf52/RehberBileklik/RehberBileklik.ino` dosyasını aç, USB-C ile bağla ve Upload yap. Board/port görünmüyorsa XIAO reset düğmesine iki kez basarak önyükleyici modunu dene.

CLI karşılığı:

```sh
arduino-cli core update-index --additional-urls https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json
arduino-cli core install Seeeduino:nrf52@1.1.13 --additional-urls https://files.seeedstudio.com/arduino/package_seeeduino_boards_index.json
arduino-cli compile --fqbn Seeeduino:nrf52:xiaonRF52840 --output-dir firmware/build firmware/nrf52/RehberBileklik
arduino-cli upload --fqbn Seeeduino:nrf52:xiaonRF52840 --port /dev/ttyACM0 --input-dir firmware/build firmware/nrf52/RehberBileklik
```

Port örnektir; kendi portunu seç. Linux'ta paketleme aracı bulunamazsa bir Python sanal ortamında `pip install adafruit-nrfutil==0.5.3.post16` kur ve o ortamın `bin` klasörünü PATH'e ekle. Çekirdek ayrıca `python` komutunu bekleyebilir. `release/firmware/` altında derlenmiş HEX ve DFU ZIP vardır. HEX dosyası önyükleyici/SoftDevice'nin yerine yazılacak tam fabrika imajı değildir; ilk yükleme için IDE önerilir.

## 3. Android

Android 8.0/API 26 veya üzeri ve BLE destekli telefon gerekir. `release/rehber-debug.apk` geliştirme imzasıyla imzalanmış prototiptir; telefona kopyalayıp yalnızca bu kaynak için kurulum izniyle yükle. Mağaza sürümü değildir. İlk çalıştırmada Yakındaki Cihazlar (Android 12+) ve hassas konum izinlerini ver; yalnızca yaklaşık konum rota takibi için yeterli değildir.

Kaynak koddan derlemek için `apps/android/` klasörünü Android Studio'da aç. Proje AGP 8.7.3, Gradle 8.9, compile/target SDK 35 kullanır; JDK 17 veya uyumlu JDK 21 gerekir. İlk derleme için internet gerekir. Uygulamanın INTERNET izni 16 Aralık 2026'dan beri yalnız "Asistan ve hesaplar" ekranı içindir: telefon yalnız kullanıcının kendi REHBER sunucusuyla HTTPS üzerinden konuşur (hesap bağlama, hafıza, talimatlar); kamera kareleri ve telefondaki okuma cihazda kalır. SDK yolunu Android Studio veya yerel `local.properties` belirler.

```sh
cd apps/android
./gradlew assembleDebug testDebugUnitTest lintDebug
```

Çıktı: `app/build/outputs/apk/debug/app-debug.apk`. Türkçe çevrimdışı TTS ses paketini telefonun metin okuma ayarlarından önceden indir. Fotoğraf/metin hesabı veya sunucu anahtarı gerekmez. OCR Latin harfli basılı metne yöneliktir; el yazısı, bulanık fotoğraf, ilaç dozu ve benzeri kritik metinler doğrulanmadan kullanılmaz.

## 4. Günlük akış

1. Bilekliği ON yap; telefon Bluetooth ve konumunu aç. Uygulamada **Bilekliği bul ve bağlan** seç; kendi bilekliğini seçip sistemin eşleştirme isteğini onayla.
2. USB kablosu çıkarılmış ve pil yeterliyken SW2 ve SW3'ü **birlikte 1,5 saniyeden uzun** tut. Telefonda “Bileklik etkinleştirildi” duyulur. Sol/sağ deneme düğmeleriyle kayış yönünü öğren. İki deneme arasında en az iki saniye bırak.
3. **Kamerayla yazı oku** veya bileklikte kısa SW2 basışı telefon kamerasını açar. Telefonun erişilebilir çekim düğmesiyle fotoğraf çek; uygulamaya dönünce metin okunur. SW2'yi 1–3 saniye tutup bırakmak son söyleneni tekrar eder. “Fotoğraftan yazı oku” da kullanılabilir.
4. Yürünerek denetlenmiş rota dosyasını seç. Başlangıca 20 m içinde ol; doğru başlangıç yönünü refakatçiyle doğrula. **Rota takibini başlat** seç. Telefon ekranı açık tutulur; başka uygulamaya geçmek takibi durdurur.
5. SW3 motorları durdurur ve fiziksel etkinleştirmeyi kapatır. Telefonun DURDUR düğmesi rotayı, sesi ve mevcut titreşimi durdurur. Yeniden BLE bağlantısı kurulunca fiziksel etkinleştirme yeniden gerekir.
6. Şarj için anahtar **ON** kalır ve XIAO USB-C kullanılır. OFF konumunda pil şarj yolundan ayrılır ve şarj olmaz. USB algılandığında (en çok yaklaşık bir saniyelik örnekleme gecikmesiyle) motorlara izin verilmez. Şarjı bilekten çıkarılmış cihazda yap.

Pil 3,3 V altında motorlar engellenir; yeniden açılmak için 3,5 V üzeri gerekir. Bu ölçüm kalibre edilmelidir; pil yüzdesi tahmini yerine gerilim gösterilir. Koruma kartı fiziksel son güvenlik katmanıdır.

## 5. Rota hazırlama

Bu sürümde otomatik harita/yaya yolu sağlayıcısı yoktur. `docs/examples/routes/template.json` **kasıtlı olarak** `walked_and_reviewed:false` içerir ve uygulama tarafından reddedilir; içindeki koordinatlar gerçek kullanım için seçilmedi.

Refakatçiyle uygun bir yaya rotası belirle, koordinatları ve sözlü talimatları kaydet. Her noktada `lat`, `lon`, `instruction` ve `cue` bulunur. `cue`: 1 sol, 2 sağ, 3 düz, 4 varış. Son nokta varış olmalı; başka noktalarda 4 kullanılmaz. İlk nokta doğru yöne bakılarak başlanacak başlangıçtır; bağımsız mod için cue değeri 3 olmalıdır. Noktalar 25–200 m aralıkta olmalı; dönüşler ve yol geometrisi ara noktalarla tarif edilmeli. Kontrol gerçekten yapıldıktan sonra `walked_and_reviewed:true` yap ve dosyayı telefona aktar.

İki ayrı, güncel GPS ölçümüyle noktaya 12 m içinde girildiğinde o noktanın talimatı verilir. 12 m üstü konum hatası, 10 saniyeden eski veri, 3,5 m/s üstü hız veya rota segmentinden 25 m'den fazla uzaklaşma yönlendirmeyi duraklatır. Bu eşikler GPS'nin yanlış bir konumu doğru sanmasını önlemez; dar sokaklar, bina içi ve çok yakın dönüşler için uygun değildir. Rota dosyasındaki “kontrol edildi” alanı imza/sertifika değildir; dışarıdan gelen dosyalara güvenlik kanıtı sayılmaz.
