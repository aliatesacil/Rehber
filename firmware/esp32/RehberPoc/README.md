# RehberPoc

v82 PoC kasasındaki AI-Thinker ESP32-CAM ve [modüllü saatteki](../../../hardware/v13-modullu/README.md) XIAO ESP32-S3 Sense için cihaz yazılımı. Kartı `PocBoard.h` seçer. Kararlar host'ta test edilen [../../poc/PocRuntime.h](../../poc/PocRuntime.h) içindedir; bu klasör yalnız donanım bağlantısıdır. Neyin bağlı olduğu, pinler, derleme ve sınırlar: [../../poc/README.md](../../poc/README.md). Telefonsuz kullanım sözleşmesi: [../../../docs/architecture/TELEFONSUZ_AJAN.md](../../../docs/architecture/TELEFONSUZ_AJAN.md).

| Dosya | Görev |
|---|---|
| `RehberPoc.ino` | `PocIo` uygulaması, sensörler (MPU6050 ivme + jiroskop vektörü), GPS, Wi-Fi ağları sırayla deneme, BLE kurulum sonucu, cam taraması kareleri ve sonucu, DRV2605L tıkları |
| `PocSettings` | NVS'teki ayarlar (`agent::StoredSettings`); NVS'te olmayan grup `ConfigPrivate.h`'den gelir. LRA kalibrasyonu ayrı `hcal`, ses maskesi ayrı `snd`, cevap hızı ayrı `spd` anahtarında |
| `PocCamera` | Kamera ve ağ görevi (çekirdek 0): okuma, `look`, ajan, SOS, cam taraması ve canlı bakış işleri; mikrofon için kamerayı kapatıp açma |
| `PocNet` | HTTPS istekleri (`/v1/read`, `/v1/agent`, `/v1/agent/look`, `/v1/agent/live`, `/v1/sos`, `/v1/glass`) ve ortak başlıklar |
| `PocBle` | BLE GATT: CMD, EVENT, kurulum için SETUP ve (modüllü saatte) telefonun konumu için LOC karakteristiği |
| `PocMic` | Yalnız mikrofonlu PoC: PDM mikrofon (I2S0), bas-konuş kaydı ve ses tanıma (okuyucu + ses görevi) |
| `PocHaptic` | Yalnız mikrofonlu PoC: DRV2605L titreşim sürücüsü (gerçek zamanlı sürüş ve ROM tıkları; `REHBER_POC_HAPTIC_LRA=1` ile LRA) |
| `PocAudio`, `PocBus`, `Vl53l1x` | Ses çıkışı (Deney B için cevabın ilk örneği/ilk hecesi anı), I²C sensörleri (MPU6050 sıcaklığı dahil; MAX30102 erişimi `Max30102Bus`), ToF |

Kasa birleştirildikten sonra önce [RehberPocKasaTest](../RehberPocKasaTest/README.md) yüklenip her parça denenir; sonra bu yazılım yüklenir.

Geliştirici varsayılanları için `ConfigPrivate.h.example` dosyasını `ConfigPrivate.h` adıyla kopyalayın (git dışında tutulur). Telefonla yapılan kurulum bu değerlerin yerine geçer. Boş bir `ConfigPrivate.h` bırakmayın; derlemeyi bozar.

Derleme: `bash scripts/firmware/build_poc.sh [ses|v82|modullu]`. Karta yazmaz. Elle derlerken mikrofonlu PoC için `REHBER_POC_VOICE=1`, modüllü saat için `REHBER_BOARD_V13=1` tanımlanır.

Modüllü saat (24 Aralık 2026) yalnız derlendi: servo, ADS1115, MAX30102 ve engel sensörü yoktur; pil kartın kendi girişinden ölçülür, motor transistörle sürülür, istasyon bir bacaktan algılanır.

## İlk kart denemesi (ESP32-S3: modüllü saat, v14)

Aşağıdakiler yalnız derlendi ve bilgisayarda sınandı. Sırayla denenir; biri olmazsa sonrakine geçilmez.

1. **Bluetooth S3'te hiç denenmedi.** Boş kartı aç: "Kurulum açık…" demeli, yeniden başlamamalı, telefonla kurulum baştan sona yapılabilmeli. S3 başka bir Bluetooth yığını kullanır (NimBLE). 26 Aralık'a kadar kod denetleyiciyi iki kez açıyordu; kütüphane kaynağına göre bu, boş kartı ilk açılışta çökertirdi. Şimdi denetleyiciyi yalnız kütüphane açar. Açılamazsa saat "Kurulum kapalı. Ayarlar kaydedilmedi." der ve çalışmayı sürdürür. O zaman karekod da işe yaramaz (ayarı telefon Bluetooth'la gönderir); ayarlar `ConfigPrivate.h` ile derlenip USB'den yüklenir. Kütüphane yığının hazır olmasını süresiz bekler. Bu yüzden açılışı görev bekçisi izler: 5 saniyede bitmezse saat yeniden başlar. Boş saat en çok iki kez dener, sonra Bluetooth'suz çalışır ve aynı cümleyi söyler; kurulu saat bir denemeden sonra günlük kipe döner. Kapatıp açınca yeniden denenir ([`BluetoothStart.h`](../../poc/BluetoothStart.h)). Seri günlükteki `ble: start 1 in … ms` satırını yaz: 5 saniyeye yakınsa bekçi süresi uzatılmalı.
2. **Telefonla SOS.** Eşleşmiş telefonla "telefona gönderildi", telefonun uygulaması kapalıyken "gönderilemedi" demeli. Sunucu kapalı ve telefonda SIM yokken önce "telefona gönderildi", sonra "gönderilemedi" demeli.
3. **Dinlenme.** 30 saniye bekle, kolunu oynat (Wi-Fi açılmamalı), sonra tuşa bas ve ilk cevabın gecikmesini yaz.
4. **Kamera uyanmazken SOS.** Kamera kablosu çıkıkken okuma başlat, hemen SOS ver. Çağrı sunucuya kamerayı beklemeden ulaşmalı. Kalan sınır: o anda bozuk bir JPEG gelirse sürücü yenisini kendi içinde bekler ve SOS en çok 4 saniye gecikir; sürücünün bunu kesen bir işlevi yok.
5. **İstasyon.** Dolu saati bir gece istasyonda bırak: "Saat şarj olmuyor" dememeli.

**ESP32-CAM'de 26 Aralık'ta bilerek değişen davranış:** SOS tetiklenince artık "gönderildi" titreşimi değil geri sayım titreşimi çalar; "gönderildi" titreşimi yalnız teslimde. Yeni titreşim daha kısa olduğu için pil çoğunlukla 1–5, benzetimde en çok 10 saniye erken ölçülebilir ve pil sözleri o kadar erken gelebilir (benzetimde 400 çalıştırmanın 9'u; eski titreşimle 400'ü de eskisiyle aynı).

## Deneme saati (v82): ilk açılış ve sabah denetimi

Bu yazılım (`RehberPoc`) içindir. Sergi masasında kablolu yazılım (`RehberUsbRead`) koşacaksa sıra [SERGI_GUNU.md](../../../docs/guides/SERGI_GUNU.md)'dedir. Kasa yeni kapatıldıysa ya da taşındıysa önce [kasa testi](../RehberPocKasaTest/README.md). Aşağıdakiler koddan yazıldı; kartta denenmedi.

1. **Anahtar AÇIK, pil dolu.** Anahtar kapalıyken kart USB'den çalışır ama hoparlör, titreşim, tambur ve GPS beslenmez: saat sessiz kalır, bozuk sanılır.
2. **Açarken tuşlara dokunmayın.** STOP basılı açılırsa Bluetooth kurulumu başlar ve kamera kapalı kalır; READ basılı açılırsa titreşim ayarı başlar. "Rehber hazır." duyulmalı.
3. **Seri çıktı** (115200): `audio 1, i2c 1, ads 1, imu 1, camera 1, clips 1` olmalı. Sondaki `reset`: 1 güç verildi (olağan), 3 yazılım istedi (kurulumdan çıkış), 4 çökme, 5–7 bekçi süresi doldu, **9 besleme çöktü** (zayıf pil, gevşek kablo). Gün içinde 4–7 ya da 9 görürseniz satırı saklayın.
4. **STOP'a bir kez kısa basın.** Tuş merdiveni öğrenilir, iki tuş sonra hemen tanınır.
5. **READ'e uzun basın:** menü açılır, ilk madde "Durum." Bir kez daha uzun basın: pil, bağlantı ve engel durumu söylenir. Sonra düz bir yazıyı okutun.
6. **SOS'u kayıtlı kişi varken denemeyin:** gerçek mesaj gider.

| Duyulan | Anlamı ve yapılacak |
|---|---|
| "Okumak için bağlantı yok…" | Wi-Fi yok. Saat kendisi dener: görünmeyen ağdan birkaç saniye, cevap vermeyenden 12 saniye sonra kayıtlı öbür ağa geçer |
| "Sunucuya ulaşamadım. Okunamadı…" | Sunucu kapalı, adres değişmiş ya da salon ağı giriş sayfası istiyor. Giriş sayfası isteyen ağ bu saatle çalışmaz; telefonun erişim noktasını kullanın |
| "Sunucu cihaz belirtecini kabul etmedi. Okunamadı…" | Belirteç yanlış; yeniden basmak işe yaramaz, kurulumu yenileyin |
| "Sunucu hata verdi. Okunamadı…" | Sunucunun günlüğüne bakın |
| Yalnız "Okunamadı…" | Kamera kare vermedi ya da gelen ses bozuk. Bir kez daha basın: susan kamera baştan başlatılır. Sürerse kamera şeridini denetleyin |
| Karanlık uyarısı, ortam aydınlıkken | Mercek kapalı |

- Cevap vermeyen bir sunucuya bağlanırken STOP hemen susturur, ama ağ işi en çok 30 saniye (TCP 15 + TLS 15) ve ad çözümü kadar daha sürer. O arada yeni okuma "Okunamadı" diyebilir; kendiliğinden düzelir.
- **Masada duran saat takılı sayılmaz** (MAX30102 takılıysa): düşme algılanmaz, engel titreşimi çalışmaz. Okuma, tuşlar ve SOS çalışır. Eşik ölçülmedi; bilekteyken seri çıktıda `wear off` yazıyorsa `REHBER_POC_WEAR_GATE 0` ile derleyin.

## v14 anakartı (25 Aralık 2026)

`bash scripts/firmware/build_poc.sh anakart14` ([kart](../../../hardware/v14-anakart/README.md), ESP32-S3-WROOM-1-N16R8). **Kart henüz yok: aşağıdakilerin hepsi yalnız derlendi; karar kodu bilgisayarda, benzetilmiş parçalarla denendi.** Bacak numaraları elle yazılmaz, şemadan üretilir (`scripts/hardware/v14_pins.py` → `firmware/poc/AnaKart14Pins.h`).

| Parça | Nasıl kullanılıyor | Kod |
|---|---|---|
| Kamera (OV5640) | Beslemesi yalnız çekerken açık; kapalıyken veri uçları bırakılır. Açılış beklemesi 80 ms, kapalı kalma en az 250 ms (hesap) | `PocCamera.cpp` |
| Ses (MAX98357A) | I2S1; ses yokken yükselteç ve saatleri kapalı | `PocAudio.cpp` |
| Titreşim (DRV2605L) | Titreşimli motor (ERM) ayarıyla; motor türü seçilmedi | `PocHaptic.cpp` |
| Hareket (LSM6DS3TR-C) | Eksenler saatin eksenlerine çevrilir (`toWatch`). Yönü ilk kartta tek hareketle denenmeli | `PocBus.cpp` |
| Konum (MAX-M10S) | Açılışta uyutulur, yalnız sorulunca ya da acil çağrıda uyanır | [`GnssReceiver.h`](../../poc/GnssReceiver.h) |
| Nabız (MAX30101) | Yalnız sorulunca, en çok 30 sn; sayı seri günlüğe de yazılmaz | [`PulseMeter.h`](../../health/PulseMeter.h) |
| İstasyon ve şarj | Tek gerilim ölçümü: istasyonda mı, şarj sürüyor mu, bitti mi ("Pil doldu.") | [`AnaKart14.h`](../../poc/AnaKart14.h) `DockWire` |

- **I2C hattı:** nabız ölçerin telleri iki transistörle ayrılır ve yalnız yükselteç bacağı yüksekken bağlanır. Bu bacak hat boşken değişir (`BusGuard`). Hareket sensörü yarım saniye susarsa hat dokuz saat darbesiyle kurtarılır; yoksa takılan bir parça düşme algılamayı da durdururdu.
- **Uyku:** alıcı uyanıkken kart uyumaz (gelen baytlar kaybolurdu). İstasyon uyandırma bacağı değildir, her 100 ms'lik dilimden sonra ölçülür.
- **Kablosuz güncelleme bu kartta kapalı:** modüllü saatin paketi yanlışlıkla buraya kurulmasın diye.
- **Ses paketi:** `poc_prompt_clips.py --board anakart14`. Nabzın 24 cümlesi yalnız bu karttadır; eski kartların bölümüne sığmıyordu. 26 Aralık'ta kameranın dinlenmesini ve şarj olmamayı söyleyen üç cümleyle 158 ses oldu: 1.192 KiB, bölüm 2.560 KiB (`release/poc-prompts-v14-158/`, git dışı).
  - Sayılar ("yetmiş", "iki") tek tek üretilemiyor: arka arkaya söyletilip en uzun duraklardan bölünür ([`number_voice.py`](../../../scripts/firmware/number_voice.py)). İlk üretimde sözcükler yanlış yerden kesilmişti; Whisper "Nabzın dakikada yetmiş iki" gibi 25 cümlenin 9'unu anlıyordu, şimdi 25'ini. Sesler tek tek dinletilince 155'in 153'ü anlaşılıyor; kalan ikisi ("bir", "elli") yalnız cümle içinde anlaşılıyor. İnsan dinlemedi, karta yazılmadı.
- **Kendiliğinden uyanan alıcı:** giriş telindeki tek bir kenar alıcıyı uyandırır ve boşuna 14 mA çektirir. `GnssReceiver` ses duyunca yeniden uyutur.

Açık işler: bütün süreler ve akımlar ilk kartta ölçülmeli; 15 °C altında yavaş şarj yazılmadı (güvenilir sıcaklık ölçümü yok); eğik kameranın karesi yan durabilir ve ne yana yattığı ancak ilk kartta görülür, bu yüzden EXIF yön etiketi yazılmadı. Sunucu dört yönü de okumayı dener; ama kare yan gelirse Gemma'nın anlatımı ve kadraj önerisi şaşabilir. İlk karede bakılacak ilk şey budur.

## Cam taraması

Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](../../../docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md). Kararları `PocRuntime` verir; bu klasör kareyi çeker, saklar ve gönderir. Yalnız derlendi; donanımda denenmedi.
- **Kare:** `requestScanFrame(i)` okumadaki kamera kurallarıyla (mikrofonlu PoC'de I2S0 önce mikrofondan alınır) bir SVGA (800 × 600) JPEG çeker ve `i` numaralı PSRAM yuvasına koyar. Okuma ve `look` UXGA'da kalır; boyut değişince ilk kareler atılır. 200 KiB'tan büyük ya da toplamı 600 KiB'ı aşacak kare çekilemedi sayılır.
- **Gönderme:** `/v1/glass`'a kareler tek gövdede, kopyalanmadan arka arkaya yazılır (`X-Glass-Frames`, `X-Glass-Pose`, `X-Glass-Camera` ve ortak başlıklar). Cevaptaki `X-Glass-Status` ve `X-Glass-Targets` çalışma zamanına gider; MP3 varsa okuma cevabı gibi saklanır (2 × READ tekrarlar). Gönderimden ya da iptalden sonra kareler sıfırlanıp silinir. 503 (sunucu meşgul) "Unavailable" olur.
- **Kamera yerleşimi (`Config.h`):** kamera eksenleri MPU6050 gövde çerçevesinde, tambur 0°'de. Varsayımlar: MPU6050 kasanın tabanında yüzü yukarı, +Y ele doğru (`REHBER_IMU_TOF_AXIS`); optik eksen kapaktan dışarı (+Z); tambur ekseni kasanın X'i (MPU'da −X); görüntünün sağı MPU'da −X; görüş açısı 54° × 41° (tahmin); tarama açısı 40° (ele doğru). **Masada ölçülmeli:** servonun dönme yönü (`REHBER_POC_DRUM_SIGN`), görüntünün yönü (yere konmuş bir okla tek kare), görüş açısı (bilinen uzaklıkta cetvel).
- **Titreşim:** mikrofonlu PoC'de kısa onaylar ve işaretçi tıkları DRV2605L'nin ROM etkileridir (`tap()`). v82'nin BC337'li ERM'inde `tap()` `false` döner, çalışma zamanı kısa darbeye düşer. LRA derlemesinde sürücünün otomatik kalibrasyonu NVS'e yazılır; yalnız ilk açılışta (ya da saklı değer uymazsa) ~1,2 s titreşir.

## Ses tanıma (mikrofonlu PoC)

Tasarım: [SES_TANIMA.md](../../../docs/architecture/SES_TANIMA.md); başlıklar ve ölçüm: [sensors README](../../sensors/README.md). Kararları `SoundRecognizer` ve `PocRuntime` verir; bu klasör yalnız bağlar. **Yalnız derlendi; donanımda, bilekte ve kullanıcıyla denenmedi.**
- **Görevler (çekirdek 1):** okuyucu görev (öncelik 4, 3 KB yığın) her 20 ms'lik çerçeveyi `SoundFrontEnd`'e verir: kurallar + bir log-mel adımı + halka. Kural uyarısı küçük bir kuyrukla, 0,5 s'de bir 1 s'lik pencere tek yuvalı posta kutusuyla ses görevine gider. Ses görevi (öncelik 1, Arduino döngüsüyle aynı; 3 KB yığın) `SoundRecognizer`'ın tek sahibidir: kural uyarısı → `onRuleAlert`, pencere → `SoundClassifier::classify` → `onModelWindow`. Son uyarılar bugünkü `pollAlert()` kuyruğundan döngüye gelir. Sınıflandırıcı yetişemezse pencere düşer ve sayılır.
- **Bellek:** ön uç (19 520 B), posta kutusu (8 020 B) ve sınıflandırıcı karalama alanı (63 424 B) açılışta bir kez PSRAM'den alınır. İç RAM'e yalnız ses görevinin yığını (3 KB) ve birkaç yüz bayt gelir; statik bellek eski kural algılayıcısı çıktığı için 1 152 B azaldı. PSRAM yoksa ön uç iç RAM'e düşer ve yalnız kurallar çalışır (seri günlükte `sound:` satırı). Ağırlıklar (98 572 B) flaştadır.
- **Maske:** çalışma zamanının ses maskesi `setSoundMask` ile gelir ve NVS'te ayrı `snd` anahtarında saklanır (yoksa `0x003F`). Maskede modelin tanıdığı hiçbir ses yoksa sınıflandırıcı hiç çalışmaz (pil).
- **Kendi sesimiz:** hoparlör ya da titreşim motoru çalışırken (DRV2605L sürüşü > 0 ya da ROM tıkı sürüyor) ve ardından 300 ms pencere sınıflandırılmaz, kurallar da susar. Sık engel darbeleri bu yüzden tanımayı azaltabilir; bilekte ölçülmeli.
- **Kamera:** kamera I2S0'ı aldığında dinleme durur. Dinleme durunca ve yeniden başlayınca ön uç sıfırlanır, bekleyen pencere atılır; mikrofon kapalıyken ses görevi uyur. Seslerin bekleme süreleri kamera arasında korunur.
- **Derleme:** çekirdek her şeyi `-Os` ile derler; bu kipte sınıflandırıcının iç döngüsü çarpma-toplama başına iki dallanma yapar. `PocMic.cpp` log-mel ve sınıflandırıcı başlıklarını `#pragma GCC optimize("O2")` ile derler (sıfır ek yüklü döngü, ≈1 KB flaş). Kural algılayıcıları `-Os`'ta kalır.
- **İşlemci (tahmin, ölçülmedi):** pencere başına 50–110 ms: hesap 31–50 ms (çarpma-toplama başına 5–8 çevrim, 240 MHz), artı 4. ve 5. blokların noktasal ağırlıklarının her konumda flaştan yeniden okunması (36 KB'lık matris 32 KB önbelleğe sığmaz; pencere başına ≈ 1–2 MB okuma). Saniyede 2 pencereyle çekirdek 1'in ≈ %10–22'si; okuyucu görevde çerçeve başına ≈ 0,3–0,7 ms. Seri günlükte 10 s'de bir `snd:` satırı gerçek süreyi, atlanan ve düşen pencereleri verir.

| Derleme (çekirdek 3.3.2) | Program | Global değişkenler | IRAM boş |
|---|---|---|---|
| v82 (mikrofonsuz) | 2.015.767 B (+452) | 110.840 B (±0) | 2.100 B |
| Mikrofonlu | 2.147.919 B (+108.484) | 112.416 B (−1.152) | 700 B |
| Mikrofonlu + LRA | 2.149.231 B (+108.416) | 112.416 B (−1.152) | 700 B |

Farklar bu işten önceki çalışma ağacına göredir. Mikrofonsuz derleme sınıflandırıcıyı ve ağırlıkları içermez; +452 B ses maskesinin NVS kodudur.

**IRAM bütçe kapısı (11 Aralık 2026):** derlemeden sonra `python3 scripts/firmware/iram_budget.py --elf <derleme>/RehberPoc.ino.elf --min-free 512 --label mikrofonlu` boş IRAM'i (131072 − `.iram0.vectors` − `.iram0.text`) hesaplar; eşiğin altında 1 ile çıkar. Sayı yalnız proje çekirdeği 3.3.2 ile karşılaştırılır. Betik örnek `size -A` çıktılarıyla test edildi (`tests/poc/iram_budget_test.py`); 3.3.2 bu makinede kurulu değil; kapı 21 Aralık'ta 3.3.11 ile derlenen gerçek ELF'lerde koşturuldu (aşağıda "IRAM"). `check.sh` derleme yapmadığı için orada çalışmaz.

## Hatırlatıcılar (8 Aralık 2026)

Sözleşme: [TELEFONSUZ_AJAN.md §4.8](../../../docs/architecture/TELEFONSUZ_AJAN.md). Kararları `PocRuntime` verir (`remind=<dakika>`, en çok 4 süre, vakti gelince bildirim titreşimi + "Hatırlatma zamanı." + Wi-Fi varsa sunucudan kullanıcının sözleri). Bu klasörde değişiklik yoktur: sözler mevcut `sendAgentText` yoluyla istenir. **Yalnız derlendi ve host'ta test edildi; kartta denenmedi.** Süreler `millis()` ile tutulur; kip değişirken NVS'e (`rem`) yazılıp geri alınır, beklenmedik yeniden başlatmada silinir; kristal kayması 24 saatte ölçülmedi. "Hatırlatma zamanı." 93. sestir; ses paketi yüklenmeden yalnız ton olarak duyulur (aşağıda "Ses paketi").

| Derleme (çekirdek 3.3.2, 8 Aralık) | Program | Global değişkenler | IRAM boş |
|---|---|---|---|
| v82 (mikrofonsuz) | 2.016.651 B (+884) | 110.864 B (+24) | 2.101 B |
| Mikrofonlu | 2.148.719 B (+800) | 112.440 B (+24) | 701 B |

Farklar yukarıdaki tabloya göredir; uyarı yok. Hatırlatıcı kodu flaştadır, IRAM değişmedi.

## Ses paketi (9 Aralık 2026)

**26 Aralık, ikinci paket:** cümle sayısı 134 oldu (158 "Saat şarj olmuyor. Isınmış olabilir…"; yalnız modüllü saat söyler, ama ESP32-CAM ile aynı görüntüyü kullanır). Yalnız bu ses üretildi, öteki 133'ü bayt bayt aynı: 1.116 KiB, LittleFS'te ≈1.148 KiB; sınır 1.152 KiB. **Paket doldu:** yeni bir cümle için başka bir cümle kısalmalı ya da modüllü saatin paketi ayrılmalı. Ses, önceki paketle aynı yoldan üretildi (Chatterbox, örneği Piper sesi). Whisper 134 cümlenin 134'ünü tanıdı (yenisi 0,98). İnsan dinlemedi, karta yazılmadı. Paket `release/poc-prompts-134/` içinde (git dışı).

**26 Aralık:** cümle sayısı 133 oldu (130 "nabız ölçer yok", 154 "konumunu bulamadım", 156–157 kameranın dinlenmesi). Yeni dört ses önceki paketin üstüne üretildi (157'nin sonunda fazladan bir ses vardı, başka tohumla yenilendi): 1.096 KiB, LittleFS'te ≈1.132 KiB. Betik en çok 1.152 KiB'ye izin verir, yani yeni cümleye neredeyse yer kalmadı. Whisper 133 cümlenin 133'ünü tanıdı. İnsan dinlemedi, karta yazılmadı. Paket `release/poc-prompts-133/` içinde (git dışı).

**24 Aralık:** cümle sayısı 129 oldu (alarm 123–126, istasyon 127–129). Doğal sesli paket 1.062 KiB, LittleFS'te ≈1.096 KiB; bölüm 1.280 KiB. Whisper 129 cümlenin 129'unu tanıdı (benzerlik en az 0,85). İlk üretimde ikisi tanınmıyordu, biri "Acil yardım iptal edildi."; 22 cümle başka tohumla yeniden üretildi. İnsan dinlemedi, karta yazılmadı. Paket `release/poc-prompts-129/` içinde (git dışı). Aşağıdaki boyutlar 9 Aralık'ındır.

Bilekliğin 93 cümlesi artık tek bir LittleFS dosyasında: `/prompts.rpk`. Biçimi ve sınır denetimleri [`firmware/poc/PromptPack.h`](../../poc/PromptPack.h)'te; host testi `tests/poc/prompt_pack_test.cpp`. Neden: LittleFS her dosyaya bütün 4 KiB'lik bloklar veriyor. Ses kalitesi aynı kaldığında (24 kbit/s), 93 ayrı dosya ≈924 KiB tutuyor ve 896 KiB'lik `spiffs` bölümüne sığmıyordu; paket ≈688 KiB tutuyor. `PocAudio` önce paketteki sesi, sonra eski `/p/NN.mp3` dosyasını, o da yoksa tonu çalar. Paketin başlığı, girdisi ya da sesi dosyanın dışını gösterirse ses yok sayılır ve ton çalar; dosya dışından okuma yapılmaz. Ses üretimi ve yükleme: [TELEFONSUZ_KULLANIM.md §2](../../../docs/guides/TELEFONSUZ_KULLANIM.md). **Kartta denendi (9 Aralık 2026):** [`RehberSesPaketiTest`](../RehberSesPaketiTest/README.md) bu `PocAudio`'yu değiştirmeden derledi. Gerçek ESP32-CAM'de 93 sesin 93'ü bilgisayardaki paketle birebir aynı okundu ve hatasız çözüldü. Çözme gerçek zamanın ≈23 katı hızlıydı, bir sesin paketten okunması ≈8 ms sürdü. Çalma, sesin süresinden en çok 24 ms uzun sürdü. Kartta hoparlör yoktu; ses kulakla dinlenmedi.

| Derleme (çekirdek 3.3.2, 9 Aralık) | Program | Global değişkenler | IRAM boş |
|---|---|---|---|
| v82 (mikrofonsuz) | 2.017.123 B (+472) | 110.864 B (±0) | 2.100 B |
| Mikrofonlu | 2.149.159 B (+440) | 112.440 B (±0) | 700 B |

Farklar 8 Aralık tablosuna göredir; uyarı yok. Paket okuma kodu flaştadır; IRAM'deki 1 baytlık fark hizalamadır.

## Canlı bakış, cevap hızı ve "unut" (16 Aralık 2026)

Sözleşme: [TELEFONSUZ_AJAN.md §4.10–§4.11](../../../docs/architecture/TELEFONSUZ_AJAN.md). Döngünün bütün kararları `PocRuntime`'dadır (`tests/poc/poc_runtime_test.cpp`); davranış özeti [../../poc/README.md](../../poc/README.md) "Canlı bakış ve panel rehberi" satırında. **Yalnız derlendi ve host'ta test edildi; kartta denenmedi.**
- `Io::requestLiveFrame` → `poc_cam::requestLive`: cam taramasının boyutunda (SVGA) tek kare, ≤ 204.800 B → `LiveFrame` sonucu (kamera yükü biter) → `poc_net::postLive` (`POST /v1/agent/live`, `image/jpeg`) → `Live` sonucu: `X-Live-Status`, `X-Live-Urgent`, `X-Live-Next-Ms` (400–5000'e sıkıştırılır; yoksa 0) ve `X-Agent-Actions` (`dir=N`). Baş tek başına tam sonuçtur: söz alınamazsa uyarı ve yön yine gelir. Kare gönderimden sonra sıfırlanıp silinir. Sensör kareler arasında SVGA'da kalır; sonraki okuma UXGA'ya döner (iki kare atılır). İş kuyruğu doluysa çalışma zamanı "kare yok" duyar.
- Ses dinleme (mikrofonlu PoC): `soundWatchStep` kararı `rt.soundWatchMayResume()`'a bırakır. Boştayken kamera 3 s dinlenince, canlı bakışta kareler arasında sonraki kare ≥ 1 s uzaktayken I2S0 mikrofona geçer; kare isteği (`releaseMicForCamera`) onu geri alır, kameranın yeniden başlatılması (0,3–0,7 s) karenin çekim süresine düşer.
- Sözün MP3'ü `adoptAnswer` ile saklanır (sessiz kipte çalınmaz, 2 × READ ile dinlenir). `forget` eylemi `Io::forgetAnswer` → `poc_audio::adoptAnswer(nullptr, 0)`: saklı MP3 sıfırlanıp silinir.
- Cevap hızı NVS'te ayrı `spd` anahtarında (`uint8`, 1 = hızlı; yoksa dikkatli). Paketlenmiş `prefs` düzeni değişmedi; telefonla fabrika ayarına dönüşte `rt.setFastAnswers(false)`.
- **Fabrika ayarı (26 Aralık 2026):** ayarlardan ayrı duran kullanıcı verisi de silinir: alarmlar, hatırlatıcılar, bekleyen eylemler, saklı son cevap ve titreşim eşiği (`PocRuntime::eraseWearer`, `poc_settings::resetAndSave`). Önceden alarmlar ve eşik yeni kullanıcıya kalıyordu. Güç silme sırasında kesilirse NVS'teki `wipe` işareti kalır ve sonraki açılış silmeyi bitirir (`firmware/poc/FactoryWipe.h`; kesinti yalnız bilgisayarda benzetildi). Kalanlar: motorun kendi ayarı (`hcal`), gönderilmekte olan acil çağrı (`sos`) ve Bluetooth eşleşmeleri. Eşleşmeleri silmek, o anda kurulum yapan telefonun bağını da koparabilir; kart ve telefonla denenmeden yazılmadı. Host testi: `alarm_clock_test`.
- Yeni cümleler 120–122 ("Canlı bakış kapandı.", "Canlı bakış durdu.", "Canlı bak."); ses paketi yeniden üretilene kadar tonları duyulur.
- **Derleme (yalnız derleme denetimi, çekirdek 3.3.11):** proje 3.3.2'ye sabitli, ama 3.3.2 bu makinede yok (veri klasörü `/tmp`'deydi). Aynı çekirdekle bu işten önceki ağaç ve sonrası: v82 program 2.047.734 → 2.052.550 B (+4.816), global 113.988 → 114.052 B (+64), IRAM kullanımı ikisinde de 131.043 B (değişmedi), uyarı yok. Mikrofonlu derleme 3.3.11'de önce de sonra da IRAM'i aynı 1.372 B ile taşırıyor (çekirdeğin kendi büyümesi); yeni kod IRAM'e bir bayt eklemedi, `IRAM_ATTR` yok. **21 Aralık'ta çözüldü:** aşağıda "IRAM".

## Kamera, ses ve IRAM (20–21 Aralık 2026)

**Yalnız derlendi ve host'ta test edildi; kartta denenmedi.** Süreler hesaptır, ölçüm değildir.

### IRAM: mikrofonlu yapı 3.3.11'de yeniden sığıyor

Klasik ESP32'de 128 KiB IRAM vardır. Yerel çekirdek 3.3.11 ile mikrofonlu yapı 1.372 B taşıyordu ve hiç bağlanmıyordu. Mikrofonun I2S sürücüsü ve APLL saati ≈1,4 KB IRAM ister; mikrofonsuz yapıda ise yalnız 29 B boştu.

Yer, bizim üç satırımızdan geldi. `localtime_r`, `setenv("TZ")` ve `tzset`, newlib'in saat dilimi kodunu bağlıyordu; PSRAM önbellek düzeltmesi yüzünden çekirdek bu kodu IRAM'e koyar. Bilekliğin tek ihtiyacı saat ve dakikadır, Türkiye de bütün yıl UTC+3'tür. Bu yüzden:
- `NmeaTime.h` `localHourMinute(time_t)` yerel saati sabit farkla hesaplar; host testi onu C kitaplığıyla karşılaştırır.
- `startSntp()`, çekirdeğin `configTzTime()` işlevinin aynısını saat dilimi ayarlamadan yapar. Sistem saati UTC kalır.

Davranış ve özellikler değişmedi; çekirdeğe ve bağlayıcı betiğine dokunulmadı. SNTP'nin yeni başlatma yolu kartta denenmedi: ilk Wi-Fi bağlantısından sonra dokunsal saatin doğru saati verdiğine bakılmalı.

| Derleme (çekirdek 3.3.11, uyarısız) | Program (bölümün %'si) | Global değişkenler | IRAM boş |
|---|---|---|---|
| v82 (mikrofonsuz), önce | 2.056.866 B (%75) | 114.068 B (%34) | 29 B |
| v82 (mikrofonsuz), sonra | 2.045.236 B (%74) | 113.760 B (%34) | **2.945 B** |
| Mikrofonlu, önce | bağlanmadı | – | −1.372 B |
| Mikrofonlu, sonra | 2.176.728 B (%79) | 115.440 B (%35) | **1.545 B** |
| Mikrofonlu + int8 sınıflandırıcı | 2.108.848 B (%77) | 115.440 B (%35) | 1.545 B |
| Mikrofonlu + LRA | 2.178.132 B (%79) | 115.440 B (%35) | 1.545 B |

Yüzde, `partitions.csv`'deki 2.752.512 baytlık uygulama bölümüne göredir (`arduino-cli` 3 MB'a göre yazar). `iram_budget.py --elf … --min-free 512` "sonra" satırlarında ve iki seçenekli yapıda geçti. Boşluk hâlâ dardır: `localtime`, `mktime`, `strftime`, `getLocalTime` ya da `configTime` çağıran yeni bir satır bu yeri geri alır. `tests/poc/iram_budget_test.py` bu çağrıları kaynakta arar; `check.sh` derleme yapmasa da yakalanır.

Yeniden taşarsa sıradaki seçenekler (hiçbiri denenmedi):
- **Halka tamponu flaşa almak (−4.160 B, map dosyasından):** `libesp_ringbuf` IRAM'de. Espressif'in `CONFIG_RINGBUF_PLACE_FUNCTIONS_INTO_FLASH` seçeneği bunu flaşa koyar; hazır Arduino kitaplıklarında kapalıdır, değiştirilmiş bir `sections.ld` gerekir.
- **`REHBER_POC_BLE=0`:** Bluetooth denetleyicisi ≈33 KB IRAM kullanır, ama telefonla ilk kurulum kaybolur.
- **ESP-IDF'i kendi `sdkconfig`'imizle derlemek:** indirme ve yeniden doğrulama ister.
- **ESP32-S3'e geçmek:** kalıcı çözümdür. Kamera S3'te kendi LCD_CAM birimini kullanır, I2S0 mikrofona kalır; kamerayı kapatıp açma döngüsü (0,3–0,7 s) ve bu taşma ortadan kalkar.

### Kamera

- **OV3660 aynası:** OV3660 sürücü varsayılanında görüntüyü sağ-sol ters verir (8 Aralık'ta kartta ölçüldü). `initCamera()` her açılışta, mikrofondan sonraki yeniden açılış dahil, `REHBER_CAM_OV3660_HMIRROR` ile düzeltir; OV2640'a dokunmaz. `tests/poc/camera_orientation_test.py` bunu beş kamera sketch'inde denetler. **Masada bakılmalı:** ayna düzeltmesi yazıyı okunur yapar ama 180° dönüklüğü göstermez. `Config.h`'deki kamera eksenleri (`REHBER_CAM_IMAGE_RIGHT`) OV2640 varsayımıyla yazıldı; cam taraması ve gimbal kullanılmadan önce yerdeki bir okla OV3660 için de doğrulanmalı.
- **Önizleme parlaklığı (`REHBER_POC_FAST_PROBE`, varsayılan 1):** parlaklık JPEG'in kendi Huffman verisinden okunur ([`FrameSharpness.h`](../../poc/FrameSharpness.h)); resim çözülmez. Dokuz UXGA karede sonuç PIL'inkinden en çok 1/255 ayrıldı. Komut sayımıyla ≈60–110 ms; eski yol kartta kare alma dahil ≈300–430 ms sürüyordu. Okunamayan kare eski yola düşer.
- **İki karelik çekim (`REHBER_POC_READ_BURST`, varsayılan 0):** iki ardışık UXGA kareden ölçülen kenar netliği yüksek olan gönderilir. JPEG boyu kullanılmaz: karanlıkta gürültü, kötü kareyi büyütür. Okuma başına ≈0,2–0,35 s ekler (hesap). Yararı ölçülmediği için kapalı.
- **Bilek durunca çek (`REHBER_POC_STILL_WAIT_MS`, varsayılan 0):** jiroskop hızı ([`ShutterGate.h`](../../poc/ShutterGate.h)) düşene kadar en çok bu kadar bekler; denenecek değer 400. Eşik bilekte ölçülmediği için kapalı.
- **Renk ve ışık sorularında küçük kare gönderilmedi:** sunucu bileklikten yalnız `look` ister, neye bakılacağını söylemez; bileklik renk sorusunu okuma sorusundan ayıramaz. Sözleşmeye yeni bir alan gerekir. Işık denetimi zaten bileklikte yapılır, kare gönderilmez.

### Mikrofon

- **Bas-konuş kaydı (`REHBER_POC_SPEECH_FRONTEND`, varsayılan 1):** 120 Hz yüksek geçiren, sabit kazanç ve tepe sınırlayıcı ([`AudioFrontEnd.h`](../../sensors/AudioFrontEnd.h) `SpeechConditioner`). 0 eski davranıştır (13 Hz DC süzgeci ve kırpma).
- **Sessizlik kapısı:** odanın kendi gürültüsünün üstüne çıkmayan pencere sınıflandırılmaz; kurallar (duman, siren, cam) her zaman çalışır.
- **int8 sınıflandırıcı (`REHBER_POC_SOUND_INT8`, varsayılan 0):** 68 KB flaş ve 48 KB PSRAM kazandırır, hızı ölçülmedi. Ayrıntı ve ölçümler: [sensors README](../../sensors/README.md) "Ses tanıma: 20 Aralık 2026 değişiklikleri".
- **"Rehber" ile uyanma (`REHBER_POC_WAKE_WORD`, varsayılan 0, 24 Aralık 2026):** "sesleri dinle" açıkken "Rehber, saat kaç?" demek yeter, tuş gerekmez. Saat titreşir, söz bitince kendisi gönderir. `REHBER_EXTRA_FLAGS="-DREHBER_POC_WAKE_WORD=1" bash scripts/firmware/build_poc.sh modullu` ile derlenir (yuvanın %50'si). Bu kipte saat uyuyamaz, pil daha çabuk biter. Kartta denenmedi: önce seri günlükteki `wake max` (20 ms'yi geçmemeli) ve birkaç kişinin sesiyle uyanma sayılmalı. Ayrıntı ve ölçüm: [sensors README](../../sensors/README.md) "Rehber" ile uyanma.

## Güç, takılma ve Deney B kaydı (11 Aralık 2026)

**Yalnız derlendi ve host'ta test edildi; kartta denenmedi.** MAX30102, MPU6050, ADS1115, DRV2605L, GPS ve SG90 bu çalışma sırasında bilgisayara bağlı değildi; hiçbir eşik ölçülmedi. Kararlar `PocRuntime`'dadır (`tests/poc/poc_power_test.cpp`), bu klasör yalnız bağlar.

- **Takılma (MAX30102):** [`firmware/health/Max30102Wear.h`](../../health/Max30102Wear.h) yongayı SHDN'de tutar, 250 ms'de bir uyandırır, ~45 ms sonra (100 sps, 2 örnek ortalaması) IR'yi okur ve yeniden kapatır (tahmini ortalama ≈0,15 mA, ölçülmedi). IR 7,2 mA, 118 µs, 4096 nA; kırmızı LED kapalı. MAX30102, MAX30101 ile aynı PART_ID'yi (0x15) ve aynı FIFO/kip/LED yazmaçlarını taşır; yeşil LED'i yoktur ve "HR" kipi yalnız kırmızıyı yaktığı için IR için SpO2 kipi (0x03) kullanılır. Engellemesiz: döngü hiç beklemez. 8 ardışık başarısız patlamada sensör "kayıp" sayılır. `PocRuntime` IR'yi (tam ölçeğin kesri) `WearFitMonitor`'a verir: takılı ≥ 0,12 (1,5 s), çıkarılmış < 0,06 (4 s). **Bu eşikler kitaplığın başlangıç değerleridir; masada bilekte, havada ve masaya yüzüstü konmuşken ölçülmeli** (yüzüstü masa IR'yi yansıtıp "takılı" gösterebilir). Çıkarılmışken: düşme algısı başlamaz (başlamış ön alarm sürer), engel uyarısı kapanır, acil olmayan titreşim çalmaz; güvenlik tactonları (SOS, duman, STOP …) çalar. Tuşlar her durumda çalışır. Sensör yoksa ya da kaybolursa bugünkü gibi "hep takılı". **Risk:** bu kasadaki pencere için yanlış bir eşik, bilekteyken "çıkarılmış" deyip düşme algısını susturabilir; eşikler ölçülene kadar `REHBER_POC_WEAR_GATE 0` ile kapı kapatılabilir (patlamalar, IR günlüğü ve sıcaklık koruması sürer, bileklik hep takılı sayılır).
- **Kasa tabanı sıcaklığı ve kameranın dinlenmesi (26 Aralık 2026):** MAX30102 varsa onun yongası (10 s'de bir), yoksa aynı tabandaki MPU6050'nin yongası okunur. ≥ 40,0 °C → yeni kamera işi (okuma, canlı bakış, ışık denetimi, ışık arama, cam taraması) "Bileklik ısındı. Kamera biraz dinleniyor." ile reddedilir (sonuç 14), süren canlı bakış kapanır; 39,4 °C altında "Bileklik soğudu. Kamera hazır." ESP32-S3'lü kartlarda işlemcinin kendi algılayıcısı ayrıca bakılır (70 °C'de dinlenir, 60 °C'de açılır); kasa sıcaklığı yerine geçmez.
  - **Sıcaklık hiç okunamıyorsa** (parça yok, sustu ya da okuma 30 s'den eski) koruma süreyle çalışır: 3 dakika kamera ve ağ işinden sonra 3 dakika dinlenir (istasyonda 6), "Kamera uzun süre çalıştı, biraz dinleniyor." / "Kamera dinlendi, hazır." Isındığı söylenmez, çünkü ölçülmedi. Takılı kalan sıcaklık da okunamamış sayılır: 3 dakikalık kamera ve ağ işi boyunca son basamağına kadar hiç değişmiyorsa. İşler arasındaki bekleme yarı hızla geri sayar. 26 Aralık'a kadar bu durumda koruma sessizce kapalıydı; modüllü saatte (v13) hep öyleydi.
  - Dinlenirken kamera kapatılır (`poc_cam::park()`); önceden yalnız yeni iş reddediliyor, kamera görüntü akıtıp ısıtmayı sürdürüyordu. Acil çağrı, düşme algısı, alarm, dokunsal saat ve sesle soru bundan etkilenmez.
  - **Kasa dinlenince de soğumuyorsa** (sıcak hava, güneş, yüksek okuyan bir sensör) ısıtan kamera değildir. 3 dakikalık her dinlenmeden sonra 20 saniyelik kamera ve ağ işi açılır, yaklaşık bir okuma; "Kamera dinlendi, hazır." denir, "soğudu" denmez. Okumalar arasında kamera kapalı durur, çünkü bekleyen kamera da ısıtır; okuma onu açar. 41,0 °C ve üstünde bu da yoktur. 26 Aralık'a kadar kasa 40 °C'nin biraz üstünde kalırsa kamera hiç açılmıyordu.
  - **İstasyonda** saati kimse kullanmıyorsa ısınma ve soğuma söylenmez; tuşa basan nedenini ve sonunu duyar.
  - **Modüllü saat (v13) daha erken dinlenir (26 Aralık 2026; hesap, kartta denenmedi).** Kapalı kasanın [ısı hesabı](../../../hardware/v13-modullu/README.md#isı), bilek yüzü 40 °C iken kasa sensörünün 33–36, işlemcinin 50–60 °C gösterdiğini söylüyor. Bu yüzden asıl sınır işlemcidedir (`closedCase()`, `PocRuntime.h`):
    - **50 °C:** süren iş biter (canlı bakış, panel rehberi, cam taraması, ışık arama); 42 °C'nin altında ya da 3 dakikalık dinlenmeden sonra 46 °C'nin altındaysa yeniden açılır. Cam taraması çektiği kareleri yine gönderir.
    - **46 °C: tek okuma, ışık denetimi ve sesle istenen tek kare bunun altında başlar;** başlayan okuma yarıda kesilmez. Hesapta yarım saat durmadan okumak bilek yüzünü ortada 40–41, 100 hesabın 95'inde en çok 43 °C'ye çıkarıyor (60 °C sınırıyla 48–49'du). Hedef olan 40 °C tutulamıyor: 35 °C'lik odada tek bir okuma bile ona ulaşıyor. İşlemci algılayıcısı 5 °C düşük okursa 95'te 45 °C.
    - **Dinlenme soğutmazsa** (güneş, yüksek okuyan algılayıcı) 3 dakikalık her dinlenmeden sonra 60 °C'nin altında **bir** okuma açılır ve "Kamera dinlendi, hazır." denir. Bu kural olmadan, algılayıcı 8 °C yüksek okursa saat sıcak odada hiç okuyamazdı.
    - **İşlemci okunamıyorsa** (değer yok, akla yatkın değil, 3 dakika takılı ya da kasadan 10 °C soğuk): 30 saniye kamera ve ağ işi, 3 dakika dinlenme. Bu dinlenmede tek okuma da bekler.
    - **Dinlenirken** kamera hemen kapanır, işlemci 80 MHz'e iner; 3 saniye sessizlikten sonra Wi-Fi kapanır ve saat dilimler hâlinde uyur (olağan bekleme bu saatte 30 saniye). Bilek hareketi Wi-Fi'yi açmaz, yalnız uykuyu keser; düşme algısı her örneği alır (26 Aralık'tan beri olağan dinlenmede de böyle, aşağıda "Uyku düzeni"). Tuş, düşme, SOS ve alarm saati hemen uyandırır; SOS'un cevabı gelene kadar Wi-Fi açık kalır. Düşme sorusu ya da SOS geri sayımı sürerken hiçbir şey kapatılmaz. Sürekli ses dinleme açıksa saat uyumaz.
    - **Ne duyulur:** işi kesilen ya da geri çevrilen kişi her seferinde "Bileklik ısındı. Kamera biraz dinleniyor.", yeniden okunabildiğinde bir kez "Bileklik soğudu. Kamera hazır." duyar. Kamerayı kimse kullanmıyorsa ses çıkmaz.
    - **İstasyonda** canlı bakış, cam taraması ve ışık arama başlamaz, sürüyorsa biter; tek okuma çalışır. Nedenini sunucu söyler ("Saat şarj olurken kamerayı sürekli açmıyor…"). İş yoksa 30 saniye sonra saat burada da uyur (Wi-Fi ve kamera kapalı, 100 ms'lik dilimler). Tuş, alarm, hatırlatıcı ve istasyondan alınmak uyandırır; pil gerilimi her saniye ölçülmeye devam eder. Uyku bunların hiçbirini bozmadığı için 80 MHz'te uyanık beklemek yerine seçildi (bilgisayar testi; kartta denenmedi). Öbür kartlar istasyonda uyanık kalır.
    - **Kamera yalnız resim gerekince açık.** Okuma tuşuna basılınca açılır, son kareden 15 saniye sonra kapanır: "bulanık, yeniden çek" cevabı birkaç saniyede gelir, uzun cevap ise kamera kapalıyken dinlenir. XIAO'da sensörün PWDN ucuna tel yok (`PWDN_GPIO_NUM -1`), bu yüzden sensörün kendi beklemesi kullanılır: yazmaç 0x3008, bit 6; ayarlar silinmez, tipik 20 µA ([OV5640 belgesi](https://www.acmesystems.it/www/roadrunner_isc/OV5640.pdf) §2.9, Tablo 8-3). Uyumadan önce de yazılır: bir [Seeed forumu ölçümünde](https://forum.seeedstudio.com/t/xiao-esp32s3-sense-camera-sleep-current/271258?page=2) uyuyan kart bu komut olmadan OV5640 ile 104, OV3660 ile 38 mA, komutla ≈1,4 mA çekti.
    - **Bedeli:** beklemeden sonra ilk kareye kadar parlaklığın durulması beklenir (`ExposureSettle.h`): sabit ışıkta 3 kare (saniyede 6–15 kareyle 0,2–0,5 sn, hesap), en çok 1,4 sn (projede ölçülen oturma 0,4–1,4 sn). Saat uyuyorsa sürücü de baştan kurulur (0,3–0,7 sn, tahmin); o sırada Wi-Fi zaten 2–3 saniye bağlanır. Tuş titreşimi gecikmez. "İlk ses" süresine projede sayı hedefi konmadı, Deney B'de ölçülecek; `ttfa:` satırındaki `cap` bu gecikmeyi içerir.
    - **İşlemci saati:** bilek kıpırdasa da son tuş ya da işten 30 saniye sonra 80 MHz (Wi-Fi açık kalır); ses dinleme açıksa 240 MHz.
    - **Bunlar başlangıç değeridir, ısınma deneyinden sonra yenilenir.** `chipTempC` işlemcinin içini okur, hesap arka yüzünü kullanır; aradaki fark ölçülmedi. Öbür üç kartın sınırları değişmedi.
  - **Bütün sınırlar başlangıç değeridir, hiçbiri saatte ölçülmedi.** Okunan sayı yonganındır, derinin değil; aradaki fark ölçülmedi (Deney B: alt yüz ≤ 40 °C ölçütüyle karşılaştırılmalı). v14 anakartının hareket sensörü (LSM6DS3TR-C) kullanılmaz: üretici sapmayı ±15 °C verir. O kartta işlemci sınırı ve süre çalışır.
  - Kaynaklar: [MPU-6050 veri sayfası](https://components101.com/sites/default/files/component_datasheet/MPU6050-DataSheet.pdf), [yazmaç belgesi](https://cdn.sparkfun.com/datasheets/Sensors/Accelerometers/RM-MPU-6000A.pdf), [ESP32-S3 sıcaklık algılayıcısı](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/temp_sensor.html), [XIAO S3 ısı ölçümü](https://files.seeedstudio.com/wiki/XIAO/Seeed_Studio_XIAO_ESP32-S3_Series_Datasheet-26.11.3.pdf), [LSM6DS3TR-C](https://www.st.com/resource/en/datasheet/lsm6ds3tr-c.pdf).
- **MPU6050 ölçüm aralığı (26 Aralık 2026):** aralık yazıldıktan sonra yongadan geri okunur, ölçek ona göre seçilir ve saniyede bir yeniden bakılır. MPU-6500 ailesi (GY-521 kartlarında çıkan klonlar) besleme çökmesinden sonra ±2 g'de ve uyanık açılır; eski ölçekle 1 g, 4 g okunurdu ve düşme hiç görülmezdi. Kaynak: [MPU-9250 yazmaç belgesi, 1.6](https://embedded.fel.cvut.cz/sites/default/files/kurzy/lpe/gyro_mpu9250/MPU9250_register_map.pdf) (aynı aile; MPU-6500'ün kendi belgesi açılamadı). Kartta denenmedi.
- **MPU6050 sıcaklığı:** 14 baytlık okumadaki TEMP_OUT çözülür ([`firmware/poc/ImuTemp.h`](../../poc/ImuTemp.h); MPU-6500 ailesi klonları ayrı formül). Jiroskop sapmasını `AttitudeFilter` zaten durgun anlarda öğreniyor (2 s alçak geçiren, sıcaklık kayması dahil); ayrı bir sıcaklık tablosu eklenmedi. `pwr:` satırı sıcaklığı ve öğrenilen sapmayı birlikte yazar: masada sapma–sıcaklık ilişkisi buradan çıkar. Yonga beslemedeki bir çökmeyle sıfırlanıp uykuda kalırsa (bütün yazmaçlar 0) okuma geçersiz sayılır ve yarım saniye sonra yeniden kurulur; yoksa düşme algısı sessizce dururdu.
- **GPS (GPS'li PoC):** `$GxGGA` da ayrıştırılır; kullanılabilir düzeltmede (GPS/DGPS/RTK, ≥ 4 uydu, HDOP var) doğruluk HDOP × 5 m (yukarı yuvarlanır, 5–250 m), 5 s tazelikle `X-Device-State` ve SOS'taki `acc`'ye gider. Yoksa eski sabit 25 m.
- **Yol tarifi (27 Aralık 2026):** `nav=start` gelince saat konumunu bulur, `POST /v1/nav/route` ile yolu ister, sonra [`WalkGuide.h`](../../poc/WalkGuide.h) ile kendisi izler; dönüşler titreşimle verilir. Sözleşme ve sınırlar: [YOL_TARIFI.md](../../../docs/architecture/YOL_TARIFI.md).
  - **Konum:** v82 ve v14'te kendi alıcısından. Modüllü saatte telefondan (`REHBER_POC_PHONE_POS`): Bluetooth yalnız yol gösterirken açılır, bitince kapanır. Bunun için o kartta günlük kipte Bluetooth belleği geri verilmez. Kamera, Wi-Fi ve Bluetooth'un birlikte belleğe sığdığı **kartta görülmedi**; `nav` ve `nav ble` satırları boş belleği yazar.
  - **v82'de mikrofon yok:** saat yolu gösterebilir, ama sesle başlatılamaz; menüde de karşılığı yok (ses paketi dolu). **Mikrofonlu ESP32-CAM'de** alıcı yok, Bluetooth'a yer yok: yol tarifi yoktur.
  - **İkinci motor:** `REHBER_POC_TWO_MOTORS=1` (yalnız modüllü saat, varsayılan 0). Derleme: `REHBER_EXTRA_FLAGS="-DREHBER_POC_TWO_MOTORS=1" bash scripts/firmware/build_poc.sh modullu`.
  - **Yolda yalnız önceden eşleşmiş telefon** (`poc_ble::begin(ad, true)`): yabancının bağlantısı kesilir, eşleşmesi silinir (seri günlük: `ble: unknown phone refused`). Kendi telefonunuzda bu satır çıkarsa kural yanlış çalışıyordur: kartta denenmedi.
  - **Bluetooth açılıp kapanırken döngü ≈0,3–0,5 saniye durur** (tahmin; `ble: start` satırı süreyi yazar). O sırada çalan titreşim kesilir, alarmsa baştan başlar (`PocRuntime::step`).
  - Yol gösterirken saat uyumaz; pilin ne kadar gideceği ölçülmedi.
- **Pil (yükten arındırılmış):** [`firmware/poc/CellGauge.h`](../../poc/CellGauge.h). Kamera, yükleme, hoparlör, servo, ağ işi (`poc_cam::idle()` değilken) ya da SOS gönderimi sürerken ve bittikten sonraki 2 s içinde gelen okumalar sayılmaz; motor yalnız çalıştığı anda. Son 5 dinlenik okumanın ortancası genel bir LiPo eğrisiyle yüzdeye çevrilir (3,69 V ≈ %10; bu hücre için ölçülmedi). Düşük pil uyarısının kuralı aynı (üç dinlenik okuma < 3,45 V), USB her okumada görülür.
- **SOS hayatta kalma kipi (≤ %10):** bir kez "Pil çok az. Yalnız acil yardım, düşme algısı ve dokunsal saat açık." (sessiz kipte de). Kapanır: kamera okuması (sonuç 15, "Pil çok az. Bu işlev kapalı."), ışık denetimi, ışık arama, cam taraması, ajan (bas-konuş, menü soruları, hatırlatıcının sunucudaki sözleri), ses dinleme (saklı tercih korunur). Kalır: düşme algısı, READ+STOP SOS (Wi-Fi ile sunucuya), durum, 2 × READ tekrar, dokunsal saat, hatırlatıcının kendi titreşimi ve cümlesi, engel uyarısı (yürürken güvenlik; VL53L1X ≈ 20 mA, gerekirse kapatılabilir). Kamera `poc_cam::park()` ile kapatılır (`esp_camera_deinit` + GPIO32 PWDN yüksek; normalde sensör sürekli UXGA akıtır), Wi-Fi `WIFI_PS_MAX_MODEM`, işlemci 80 MHz. USB'de ya da ≥ %25'te "Pil tasarrufu bitti. Bütün işlevler açık." ile çıkılır.
- **İşlemci saati (`REHBER_POC_DFS 1`):** `PocRuntime::cpuMhz()`: 2 dk tuş, bilek hareketi (sapması düşülmüş > 20 °/s ya da yürüme) ve iş yoksa, bileklik çıkarılmış ya da sıcakken boşta kaldığında, ve hayatta kalma kipinde 80 MHz; ilk tuşta (20 ms sıçrama önlemeden sonra), harekette ya da işte 240 MHz. Ses dinleme açıkken hep 240 (sınıflandırıcı). BLE kurulum kipinde değiştirilmez. `setCpuFrequencyMhz` 80–240 MHz arasında APB'yi 80 MHz'te tutar (LEDC, ses zamanlayıcısı, I²C, UART, Wi-Fi etkilenmez) ve zaten bağlıdır (Arduino açılışta F_CPU'yu onunla kurar), IRAM değişmedi. Kamera DMA'sı ve PDM mikrofonu frekans değişimi sırasında hiç denenmedi; değişim yalnız boştayken olur ve okuma/kayıt başlamadan 240'a dönülür. **Otomatik hafif uyku yok:** bu çekirdeğin hazır ESP-IDF kitaplıklarında `CONFIG_PM_ENABLE` kapalı (`sdkconfig`, 3.3.2), bu yüzden `esp_pm_configure()` ve FreeRTOS tickless idle kullanılamaz. Bunun için ESP-IDF'i kendimiz derlememiz (esp32-arduino-lib-builder ya da saf ESP-IDF projesi) gerekir; Wi-Fi bağlıyken hafif uyku ayrıca DTIM'e bağlı gecikme getirir.
- **Titreşim ayarı (eşik merdiveni):** açılışta READ basılı tutulursa (STOP'un kurulum penceresi gibi; o basış tuş sayılmaz) ya da mikrofonsuz PoC'nin menüsünde "Titreşim ayarı." `AdaptiveHaptics.h` `PerceptionStaircase` (1 yukarı / 2 aşağı, %70,7 noktası): 1,2–2,0 s rastgele bekleme, 150 ms ham motor darbesi; READ = hissettim, STOP = hissetmedim, 5 s cevapsız = hissetmedim; uzun basış iptal eder, SOS akoru her zaman çalışır. Sonuç `tactonOut`/`clockOut` eşiğine uygulanır (taban = 1,5 × eşik), NVS'te ayrı `hthr` anahtarında saklanır ve açılışta yüklenir. En güçlüde bile hissedilmezse "Titreşim zayıf hissediliyor. Kayışı biraz sık, sonra yeniden dene." Dokunsal eğitici (tacton adları + sınav) ve sağır-kör kipi yapılmadı: tacton adlarının sesleri yok ve iki tuşla sınav cevabı tasarlanmadı.
- **Yeni cümleler:** 110–119 (`SurvivalOn` … `MenuCalib`; sona eklendi, eski numaralar değişmedi). Ses paketi yeniden üretilene kadar (`scripts/firmware/poc_prompt_clips.py`) yalnız tonları duyulur.
- **İsteğe bağlı iki karelik çekim (`REHBER_POC_READ_BURST`, varsayılan 0):** 20 Aralık'tan beri iki kareden **kenar netliği yüksek olan** seçilir, büyük olan değil (aşağıda "Kamera"). Deney B'nin `ttfa:` satırları ve OCR sonuçlarıyla karşılaştırılmadan açılmamalı.

**Bu turda yapılmayanlar ve nedenleri:**
- *BLE parolası sesle (ESP_IO_CAP_OUT):* bu kartın paketinde rakam sesi yok (1–9 yalnız v14 paketinde; "sıfır" hiçbirinde); rakamlar ton olarak çalınca altı haneli parola iletilemez ve kurulum (cihazı ayarlamanın tek yolu) bozulur. Bedeli: [EN303645.md](../../../docs/verification/EN303645.md#parolasız-bluetooth-eşleşmesi). Gerekenler: 10 rakam sesi, `BLESecurityCallbacks::onPassKeyNotify` → döngü görevine kuyruk → rakamları sırayla söyleme, uygulamanın PIN girişli eşleşmeyi beklemesi ve kartta Android ile deneme.
- *Akışlı cevap (`/v1/read/stream`):* `PocNet` yalnız `Content-Length`'li tek cevap okur, `PocAudio` MP3'ü bütün olarak çözer. Akış için parça parça okuma (chunked) ve ağ görevi ile ses görevi arasında halka tampon gerekir; kartta ölçülmeden TTFA kazancı bilinmiyor.
- *Tamburda `GimbalAim`:* servonun yönü (`REHBER_POC_DRUM_SIGN`) ve kamera yerleşimi masada ölçülmedi; yanlış işaretle kamera sayfadan uzağa döner. Ayrı `RehberGimbalTest` taslağında kalıyor.
- *Dokunsal eğitici ve sağır-kör kipi:* tacton adlarının sesi yok; pil yüzdesi gibi sayıları titreşimle vermek için yeni bir işaret (saat ve ses koduyla karışmayan) tasarlanıp `TactonPerception.h` algı modelinde sınanmalı.
- *ESP32-CAM'de kablosuz güncelleme (OTA):* `partitions.csv`'de tek uygulama yuvası (2,625 MB) var; 4 MB flaşa ~2,17 MB'lık iki yuva ve 1280 KiB ses bölümü sığmaz.

**Yalnız modüllü saatte (24 Aralık 2026, kartta denenmedi):**
- *Uyku düzeni (`REHBER_POC_REST`, [`RestSleep.h`](../../poc/RestSleep.h)):* v14'te iki dakika, modüllü saatte 30 saniye sessizlikten sonra kamera ve Wi-Fi kapalı, 100 ms'lik `esp_light_sleep_start()` dilimleri. ESP32-CAM'de yok: tuşlar I²C'den okunuyor, tuşla uyanamaz; IRAM da dar.
  - **Hareket Wi-Fi'yi açmaz (26 Aralık 2026).** Wi-Fi açılırken döngü durur ve ivme örneği alınmaz; benzetimde 300 ms'lik duruşta 34 düşmenin 10'u, 400 ms'de hepsi kaçıyordu. Wi-Fi'yi yalnız tuş, SOS, algılanmış çarpma, alarm, hatırlatıcı ve istasyon açar; saatlik saat eşitlemesi de bilek durunca yapılır.
  - **Neden "değerlendirme bitince aç" değil:** düşmeden önce çoğu zaman sendeleme olur; bilek kıpırdadıkça değerlendirmenin güvenle bittiği bir an yok. **Neden FIFO ya da ayrı görev değil:** hiç kartta çalışmamış yazmaç ve eşzamanlılık kodu isterdi, v14'te sensör de başka. Bedeli: dinlenmeden sonraki ilk cevap Wi-Fi'yi bekler (süresi ölçülmedi). Kazancı: yürürken Wi-Fi kapalı kalır.
- *Kablosuz güncelleme ([`PocUpdate.cpp`](PocUpdate.cpp), [`FirmwareUpdate.h`](../../poc/FirmwareUpdate.h)):* 8 MB'lık kartta iki yuva (`partitions_8mb.csv`; `build_poc.sh modullu` onu koyar). Ses bölümü aynı boyda, adresi `0x670000`. Yalnız `REHBER_OTA_KEY` ile derlenen yazılımda açık.

### Deney B satırı (`REHBER_POC_LOG 1`)

Her kamera okuması bittiğinde (cevap çalındı, hata, STOP ya da SOS) seri günlüğe tek satır:

```
ttfa: n=3 res=0 tgt=read dim=0 key=1 press=812345 ack=512 cap=1630 sent=2210 head=4050 reply=4380 audio=4402 voice=4530 total=9870 mv=3890 mv_min=3712 pct=66 cpu=240 skin=33.4
```

Boşlukla ayrılmış `anahtar=değer` çiftleri; sıra sabit, yeni alanlar yalnız sona eklenir. `press` dışındaki zamanlar `press`'ten itibaren ms'dir; o aşamaya gelinmediyse `-1`.

| Alan | Anlam |
|---|---|
| `n` | Açılıştan beri okuma sırası |
| `res` | `ReadResult`: 0 Ok, 1 bağlantı ayarı yok, 2 kamera, 4 ağ, 6 HTTP, 16 belirteç reddedildi (401/403; telefona 6 gider), 7 bellek, 9 iptal (STOP/SOS), 10 zaman aşımı, 11 karanlık, 14 kamera dinleniyor, 15 hayatta kalma kipi |
| `tgt` | `read` (`/v1/read`) ya da `look` (`/v1/agent/look`) |
| `dim` | 1 = loş yol (sabit tutma + az ışık ayarı) |
| `key` | 1 = `press` gerçek READ kenarı; 0 = ajanın ya da BLE'nin başlattığı okuma (`press` = başlangıç) |
| `press` | `millis()`, mutlak. Tuşun 20 ms sıçrama önlemesinden ve 10 ms'lik ADS1115 adımından sonra: parmağın değdiği andan ≈20–35 ms geç |
| `ack` | Okuma başladı: kabul titreşimi ve bekleme tonu bu anda sıraya girer (çift basış penceresi dahil) |
| `cap` | JPEG alındı (döngü görevi, `onCaptureDone`) |
| `sent` | İstek gövdesinin son baytı TLS soketine yazıldı (ağ görevi) |
| `head` | Cevabın HTTP başlığı geldi (sunucu işini bitirdi) |
| `reply` | Cevap MP3'ü tamamen indi ve çalışma zamanına verildi |
| `audio` | Cevabın ilk örneği hoparlöre ulaştı (halka gecikmesi eklenmiş) |
| `voice` | Cevabın ilk ~−30 dBFS üstü örneği (ilk hece) hoparlöre ulaştı: videodaki "cevabın ilk hecesi"nin karşılığı |
| `total` | Çalma bitti, ya da okuma hata/STOP ile bitti |
| `mv` | Dinlenik pil gerilimi (CellGauge ortancası); 0 = bilinmiyor ya da USB |
| `mv_min` | Okuma sürerken görülen en düşük ham pil okuması (1 Hz; 0 = yok): yük altında çöküş |
| `pct` | Pil yüzdesi (genel eğri); −1 = bilinmiyor ya da USB |
| `cpu` | Satır yazılırken işlemci MHz'i |
| `skin` | MAX30102 yonga sıcaklığı °C (derinin değil); −1.0 = yok |

Saniyede bir yazılan durum satırı değişmedi; yanına bir `pwr:` satırı eklendi: `pwr: rest <mV> mV <yüzde>%[ SURVIVAL] | cpu <MHz> | wear <-|?|on|off> ir <sayım> | skin <°C> C | imu <°C> C chip <°C> C[ REST] bias <x> <y> <z> | gps sats <n> acc <m> m` (ör. `pwr: rest 3890 mV 66% | cpu 240 | wear on ir 41230 | skin 33.4 C | imu 31.2 C chip -1.0 C bias 0.01 -0.02 0.00 | gps sats 7 acc 10 m`; `scripts/tubitak/deney_b_gunluk.py --egri` okur) (−1 = bilinmiyor; `chip` yalnız ESP32-S3'te; `REST` = kamera dinleniyor). Kip değişimleri `power: cpu <MHz> MHz` ve `power: survival mode on|off` satırlarıyla yazılır.

| Derleme (çekirdek 3.3.2, 11 Aralık) | Program | Global değişkenler | IRAM boş |
|---|---|---|---|
| v82 (mikrofonsuz), önce | 2.023.075 B | 110.896 B | 2.101 B |
| v82 (mikrofonsuz), sonra | 2.034.891 B (+11.816) | 111.408 B (+512) | 2.101 B |
| Mikrofonlu, önce | 2.154.739 B | 112.472 B | 701 B |
| Mikrofonlu, sonra | 2.165.107 B (+10.368) | 112.976 B (+504) | 701 B |
| Mikrofonlu + LRA + iki karelik çekim (yalnız derleme denetimi) | 2.166.735 B | 112.976 B | 701 B |

"Önce" bu işten hemen önceki çalışma ağacıdır (9 Aralık tablosundan sonra başka oturumların değişiklikleri de içinde). `--warnings all` ile üç derlemede de uyarı yok, `ConfigPrivate.h` yokken; IRAM `scripts/firmware/iram_budget.py --min-free 512` ile. Yeni kod flaştadır (`IRAM_ATTR` yok); IRAM boşluğu değişmedi. Statik bellekteki artışın 376 B'ı `PocRuntime` nesnesi (takılma izleyicisi, pil tahmini, okuma izi, eşik merdiveni), 60 B'ı `Max30102Wear`.
