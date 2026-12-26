# RehberPocKasaTest — kasa birleştirildikten sonra test

v82 PoC kasası birleştirildikten sonra her parçanın çalıştığını tek tek dener: kablolar, modüller, tuşlar, ses, titreşim, tambur, kamera, GPS, Wi-Fi ve besleme. Ayrı bir sketch'tir. `RehberPoc`'a dokunmaz, NVS'teki ayarlara (Wi-Fi, sunucu, belirteç) yazmaz. Test bitince `RehberPoc` yeniden yüklenir.

Kararlar ve eşikler [`firmware/poc/AssemblyCheck.h`](../../poc/AssemblyCheck.h) içindedir ve host'ta test edilir ([`tests/poc/assembly_check_test.cpp`](../../../tests/poc/assembly_check_test.cpp)). Bu klasör yalnız ölçer, sorar ve gösterir. Pinler, sürücüler (`PocBus`, `Vl53l1x`), ses yolu, servo yörüngesi, ERM görev oranı sınırı ve kamera ayarı `RehberPoc` ile aynıdır.

Birleştirme rehberi: [v82 README](../../../mechanical/v82-poc-dilimlenmis/README.md). Rehberin 20. adımındaki "−45° … +45° tarama programı" ve 22. adımdaki ilk açılış denetimi bu sketch'le yapılabilir.

## Yükleme

```sh
.tools/arduino-cli compile --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam firmware/esp32/RehberPocKasaTest
.tools/arduino-cli upload  --config-file .tools/esp32.yaml --fqbn esp32:esp32:esp32cam -p /dev/ttyUSB0 firmware/esp32/RehberPocKasaTest
.tools/arduino-cli monitor -p /dev/ttyUSB0 -c baudrate=115200
```

- Yüklemeden önce anahtar **KAPALI** olsun (rehberdeki gibi). İki USB kablosunu (MB Micro-USB ve TP4056 USB-C) aynı anda takmayın.
- Bölüm tablosu `RehberPoc` ile aynıdır (aynı `partitions.csv`). LittleFS'teki ses dosyaları silinmez.
- `ConfigPrivate.h`'de Wi-Fi varsa test o ağa da bağlanmayı dener. NVS'te telefonla kaydedilmiş ağlar okunmaz. Bağlanınca test erişim noktası o ağın kanalına geçer; telefon bir an kopup yeniden bağlanabilir.
- Mikrofonlu PoC (`REHBER_POC_VOICE=1`) için değildir; o derlemede sketch bilerek derlenmez.
- Bitince: `.tools/arduino-cli upload ... firmware/esp32/RehberPoc`.

## Nasıl çalıştırılır

1. Kasayı **kapağı yukarı** bakacak şekilde masaya koyun.
2. Tam test için anahtarı **AÇIN**: servo, ses, titreşim ve GPS pilden beslenir.
   - USB takılı + anahtar açık olabilir (rehberdeki besleme ölçümü 3). Seri günlük o zaman görünür.
   - Anahtar kapalıysa bu dört parça "ATLANDI" olur ve pil satırı uyarı verir.
3. Açılışta ≈10 s kendiliğinden ölçer. Sonra sırayla sorar:

| Adım | Ne yapılır | Cevap |
|---|---|---|
| READ | READ'e (noktalı) bir kez basıp bırakın | tuşun kendisi |
| STOP | STOP'a (iki çizgili) bir kez basıp bırakın | tuşun kendisi |
| SOS akoru | Önce STOP'u tutun, sonra READ'e de basın; 1 s tutup bırakın | tuşların kendisi |
| Hoparlör | Üç yükselen ton çalar | READ = duydum, STOP = duymadım |
| Titreşim | Üç kez titrer | READ / STOP |
| Tambur | −45° ↔ +45° iki tur | READ = takılmadan döndü |
| Tambur yönü | Tambur +40°'ye gider | READ = mercek ele (ön duvar) eğildi |
| Kol ekseni | Kasayı bilekteymiş gibi tutun, 3 bipten sonra eli yere doğru indirin | hareketin kendisi |

- **El tarafı:** READ/STOP tuşlarının yakın olduğu ön duvar. Micro-USB deliği arka duvarda, dirsek tarafındadır.
- Cevaplar tuşlarla, seri porttan (`e` evet, `h` hayır, `g` geç) ya da web sayfasından verilir. 20 s cevap gelmezse adım "ATLANDI" olur.
- Her adımın başında kısa bir bip çalar (anahtar açıksa).

Sonunda özet seri günlüğe yazılır, sesle ve titreşimle de bildirilir:
- yükselen üç ton + kısa titreşim: hepsi geçti;
- iki aynı ton: uyarı var;
- üç pes ton + uzun titreşim: kalan var.

### Web sayfası

Telefonu ya da bilgisayarı `REHBER-KASA-XXXX` ağına bağlayın (parola `rehberkasa`) ve `http://192.168.4.1` açın.
- Sonuç tablosu ve o anki soru (Evet / Hayır / Geç düğmeleri).
- Kamera karesi (VGA). Rehberin "görüntüyü Wi-Fi'den doğrulayın" adımı buradan yapılır.
  - Tambur 0°'deyken görüntünün üst kenarı el tarafını, sağ kenarı anahtar kolunun olduğu sağ duvarı göstermeli. Bu, `Config.h`'deki kamera eksenleri varsayımıdır.
  - Farklıysa `REHBER_CAM_IMAGE_RIGHT` ve eksenler düzeltilmeli. Yere konmuş bir okla bakmak en kolayıdır.
- Sorular bitince: tambur −45° / 0° / +45° / tarama düğmeleri, ses, titreşim.
  - Rehberin 20. adımında kapalı kapağı vidalamadan koyup taramayı buradan tekrarlayın.
- **Titreşim desenleri (Deney E):** 1 sol, 2 sağ, 3 dur, 4 vardın, 5 rotadan çıktın. Numaralar `scripts/tubitak/deney_e_liste.py` formundakiyle aynıdır. İnsanla denemek için izin ve imzalı onam gerekir.
- **Yük testi (20 s):** tambur sürekli tarar, kamera kare çeker, sayfa kareleri Wi-Fi'den alır. Pille (USB çıkarılmış) ve sayfa açıkken yapın.
  - Rehberin besleme ölçümündeki "Wi-Fi ile fotoğraf gönderirken reset yok" maddesini dener.
  - Reset olursa bir sonraki açılışta "Önceki açılış" satırı nedenini (brownout / panik) ve aşamayı söyler.

Seri komutlar: `t` ses, `v` titreşim, `1`–`5` Deney E desenleri, `d` tarama, `l` / `o` / `a` tambur −45° / 0° / +45°, `y` yük testi, `p` özet, `r` yeniden başlat, `?` yardım.

## Ne denetlenir

| Satır | Geçme koşulu | Kalırsa ilk bakılacak yer |
|---|---|---|
| Önceki açılış | Önceki çalışma brownout ya da panikle bitmemiş | Akım tepesi: pil, IRLML6401 düşümü, 470 µF'lar |
| PSRAM | ≥ 3 MB | Kart AI-Thinker değil ya da arızalı |
| I²C hattı | SDA ve SCL boşta yüksek; beklenmeyen adres yok | Hat GND'ye değiyor, modüllerin 3V3'ü yok |
| ADS1115 | 0x48 yanıt veriyor, iki girişte dönüşüm var | 0x49–0x4B'de ise ADDR → GND |
| MPU6050 | 0x68, başlatılıyor | 0x69'da ise AD0 → GND |
| MAX30102 | 0x57, PART_ID 0x15 (yoksa yalnız uyarı: yazılım kullanmıyor) | Kablolar, 1,8 V çekme dirençleri |
| VL53L1X | Takılıysa ölçüm veriyor (takılı değilse atlanır) | Önü kapalı mı |
| Pil (Pil_SW) | 3,45–4,25 V | < 2,5 V: anahtar kapalı; 2,5–3,3 V: boş; > 4,25 V: bölücü yanlış |
| Tuş hattı boşta | ≥ 2,98 V, tuş okunmuyor | Basılı kalan başlık, kaçak, 10 k çekme |
| İvmeölçer durgun | \|a\| 0,9–1,1 g, jiroskop ≤ 25 °/s | Kasa kıpırdadı mı |
| MPU6050 yönü | Kapak yukarıyken çipin Z'si yukarı | Kart ters yapışmış |
| Kamera | Açılıyor, OV2640, 4/4 tam JPEG, parlaklık 12–245 | FFC'nin yüzü, pin 1, kilitler |
| GPS | 3 s içinde geçerli NMEA (konum gerekmez) | GPIO13 kablosu, GPS beslemesi (Pil_SW) |
| Wi-Fi | Erişim noktası açılıyor; kayıtlı ağ varsa bağlanıyor, ≥ −80 dBm | Anten, kasa içindeki yer |
| READ / STOP | Doğru seviyede, eşiklerden 150 sayım uzakta | Merdiven dirençleri (10 k / 1 k) |
| SOS akoru | `KeyChord` akoru görüyor; adım ≥ %5,5 | READ'in 10 k'u, ortak hat |
| Hoparlör, titreşim, tambur | Kullanıcının cevabı | Satırın notu |
| Servo dönerken Pil_SW | Düşüş ≤ 0,3 V (≤ 0,6 V uyarı), en düşük ≥ 3,2 V | Pil, güç kabloları |
| Tambur yönü | Mercek +40°'de ele eğiliyor | Değilse `REHBER_POC_DRUM_SIGN`'ı çevirin (ayrıntıda yazar) |
| Kol ekseni | Ele doğru eksen `REHBER_IMU_TOF_AXIS` / `_SIGN` ile aynı | Değilse ayrıntıdaki değerleri `Config.h`'ye yazın |
| Yük testi | 20 s reset yok, Pil_SW düşüşü sınırda | Önceki açılış satırına bakın |

Sonuçlar: **GEÇTİ**, **UYARI** (çalışıyor ama bakılmalı ya da bir ayar gerekiyor), **KALDI** (bu parça çalışmaz), **ATLANDI** (denenemedi). Genel sonuç en kötü satırdır.

Seri günlükte her sonuç ayrıca makinece okunur bir satırdır:

```
KASA|kamera|GEÇTİ|Kamera|PID 0x26, 4/4 kare tam, son 142 KB (1600x1200), parlaklık 104|
```

## Sınırlar

- **Yalnız derlendi.** ESP32-CAM'e yüklenmedi, gerçek kasada çalıştırılmadı (8 Aralık 2026: program %34, RAM %19, bizim dosyalarda uyarı yok). Eşikler ilk değerlerdir; ilk kasada ölçülüp gerekirse `AssemblyCheck.h`'de ayarlanmalı.
- Ses, titreşim ve tambur için yazılım çıkışı sürer; çalışıp çalışmadığını kullanıcı söyler. Hoparlörün ve motorun gücü ölçülmez.
- Pil_SW, ADS1115 ile 1,2 ms'lik tek ölçümlerle izlenir. Servo sırasında 20 ms'de bir örneklenir: kısa akım tepeleri kaçabilir. Asıl kanıt resetin olmamasıdır.
- MAX30102'nin yalnız varlığı ve kimliği denetlenir; nabız ölçülmez (yazılım da henüz kullanmıyor).
- BLE denenmez. BLE, Wi-Fi ile aynı radyo ve anteni kullanır.
- GPS'in konum bulması beklenmez; kapalı yerde ilk konum dakikalar sürebilir. Sayfa açık kaldıkça GPS satırı güncellenir.
- Telefonla NVS'e kaydedilmiş Wi-Fi ağları ve sunucu denenmez. Uçtan uca okuma için `RehberPoc` yüklenip READ'e basılır.
