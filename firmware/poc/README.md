# PoC başlıkları ve cihaz yazılımı

v68–v82 PoC hattı: AI-Thinker ESP32-CAM, OV2640 (masadaki kartta OV3660; yazılım ikisini de tanır ve OV3660'ın aynasını düzeltir), SG90 servo tambur, tek ERM (BC337), PAM8403 + hoparlör, MPU6050, MAX30102, NEO-6M, ADS1115, READ/STOP tuşları, 400 mAh LiPo. Kasa: [v82](../../mechanical/v82-poc-dilimlenmis/README.md), malzeme: [v74](../../hardware/v10/research/v74-poc-malzeme/README.md).

Telefon yalnız ilk kurulumda gerekir; günlük kullanım tuşlar ve sunucudaki bas-konuş ajanıyla yapılır. Sözleşme: [TELEFONSUZ_AJAN.md](../../docs/architecture/TELEFONSUZ_AJAN.md). Mikrofonlu donanım farkı (`REHBER_POC_VOICE=1`) aşağıda ayrıca anlatılır.

## Dosyalar

| Dosya | Görev |
|---|---|
| `EspCamBoard.h` | Pin planı ve çakışma denetimi (`static_assert`), ADS1115 → tuş/pil, PWM ses örneği |
| `KeyLadder.h` | Tek pinli READ/STOP merdiveni, 20 ms sıçrama önleme |
| `KeyChord.h` | READ + STOP birlikte (SOS akoru). Merdiven "ikisi birden"i STOP okur. Akor iki göreli işaretten bulunur: READ basılıyken seviyenin "boş"tan geçmeden STOP'a düşmesi ya da tutulan STOP seviyesinin ≈%6–12 düşmesi. STOP-tek seviyesi her STOP basışında öğrenilir. İki tuşa aynı anda (≈20 ms içinde) basılırsa ne sıra ne düşüş görülür: seviye boştaki gerilimin 0,0871 katının altında 0,5–1,2 sn kalırsa ikisi sayılır, SOS'un 3 saniyesi yine basıştan işler (27 Aralık 2026; önceden bu basış SOS'u bir sonraki tek STOP'a kadar kapatıyordu). %1 dirençte iki durum karışmaz. %5 dirençte tek STOP da bu aralığa düşebilir; o zaman STOP 3 sn basılı tutulursa SOS olur. Denetim: tek STOP'un gerilimini boştaki gerilime bölün, 0,0871'den büyük olmalı. Besleme bir an düşünce (Wi-Fi, motor, hoparlör) gerilim iki tuş gibi görünür; bu yüzden seviye son üç örneğin en yükseğidir, düşük taraf kesintisiz sürmelidir ve READ ancak seviye STOP-tek düzeyine dönünce bırakılmış sayılır; öğrenilmiş düzey boştaki gerilimle birlikte kayar. Kalan sınır: tuşa basıldığı an başlayıp 3 saniye süren %4'ten büyük bir düşme tek STOP'u iki tuş gibi gösterir (27 Aralık; benzetim, gerçek çöküş ölçülmedi). |
| `ServoDrum.h` | Servo tambur (DrumMotion yörüngesi, boşta darbe yok) |
| `AnaKart14.h`, `AnaKart14Pins.h` | [v14 anakartı](../../hardware/v14-anakart/README.md): kamera beslemesi, pil ve istasyon ölçümü, hareket sensörünün eksenleri (`AnaKart14Pins.h` karttan üretilir: `scripts/hardware/v14_pins.py`) |
| `GnssReceiver.h` | MAX-M10S konum alıcısı: yalnız sorulunca ve acil çağrıda uyanır, işi bitince uyutulur; kart onu uyanık unutmaz |
| `NmeaTime.h` | NEO-6M `$GxRMC` → UTC → Türkiye saati (UTC+3), WiFi yokken dokunsal saat için; aynı cümleden konum. `$GxGGA` → düzeltme kalitesi, uydu, HDOP, yükseklik; `accuracyFromHdop` (HDOP × 5 m, 5–250 m) |
| `ChargeWatch.h` | Modüllü saat: istasyonda durup şarj olmayan saati pil geriliminden bulur (ısı anahtarı açık ya da temas zayıf). Dolan pilin kendi gevşemesini kesik şarjdan ayırır. Eşikler hesapla seçildi, **kartta denenmedi**. Bilinen sınır: 20 dakikadan kısa sürede yeniden dolan ve 0,1 V ya da daha düşük ölçen saat bir kez yanlış uyarabilir |
| `ExposureSettle.h` | Kamera sensörü yeniden başlayınca parlaklık durulana kadar kare atar (en çok 1,4 sn). Yalnız modüllü saat, **kartta denenmedi** |
| `CellGauge.h` | Yükten arındırılmış pil tahmini: yalnız dinlenik okumalar, son 5'in ortancası, genel LiPo eğrisiyle yüzde (ölçülmedi) |
| `ImuTemp.h` | MPU6050 / MPU-6500 ailesi yonga sıcaklığı (TEMP_OUT); uykuda kalmış yonga okuma sayılmaz |
| `AgentLink.h` | Telefonsuz sözleşmenin cihaz tarafı: `X-Agent-Actions`, `X-Device-State`, BLE kurulum çerçeveleri ve blob'u, SOS gövdesi |
| `PocRuntime.h` | Cihazın bütün kararları; Arduino'suz, host'ta test edilir. 11 Aralık 2026: takılma, sıcaklık koruması, pil yüzdesi ve SOS hayatta kalma kipi, işlemci saati isteği (`cpuMhz()`), okuma izi (`ReadTrace`), titreşim eşik merdiveni |
| `../sensors/ArmGesture.h`, `../sensors/SpeechEnd.h` | Tek kolla kullanım (`REHBER_POC_ARM_CONTROL`, varsayılan 0): bilek iki kez çevrilince dinler, okur ya da susar; SOS'a ve düşme alarmına dokunmaz. Eşikler benzetimden, bilekte denenmedi |
| `AssemblyCheck.h` | Kasa testinin ([RehberPocKasaTest](../esp32/RehberPocKasaTest/README.md)) eşikleri ve notları: pil, tuş merdiveni, SOS akoru, IMU yönü ve kol ekseni, I²C adresleri, kamera, GPS, besleme düşüşü |
| `UsbBenchControl.h` | Masa kartı ([RehberUsbRead](../esp32/RehberUsbRead/README.md)): GPIO4 flaş için `FlashGuard` (fener 180 yumuşak tavanı, 5/15/45 s sınırı + 6 s soğuma, çekim flaşları için sızdıran ısı kovası, yürüyüş görünürlük nabzı) ve GPIO13 düğmesi için `BenchButton` (tek / çift / uzun basış) |
| `FrameSharpness.h` | JPEG'in Huffman verisinden parlaklık, kenar netliği ve beyaz kırpılma oranı; resmi çözmez. `PocCamera` önizleme parlaklığında (`REHBER_POC_FAST_PROBE`, açık) ve iki karelik çekimde (`REHBER_POC_READ_BURST`, kapalı), `RehberKamera` çekim öncesi denetimde kullanır |
| `ShutterGate.h` | Bilek durana kadar deklanşörü bekletir (jiroskop hızı, süre sınırlı). `PocCamera` kullanır; `REHBER_POC_STILL_WAIT_MS` varsayılan 0 = beklemez |
| `SensorGain.h` | Az ışık kazanç tavanı sensöre göre: OV2640 `gainceiling_t` sırası alır, OV3660/OV5640 ham 10 bitlik tavanı (×16) alır. `GAINCEILING_16X` OV3660'ta 3/16× demektir; 10 Ara 2026 hatası buydu |

Cihaz yazılımı: [../esp32/RehberPoc/](../esp32/RehberPoc/). `RehberPoc.ino`, sensörleri okuyup her 10 ms'de `PocRuntime::step()` çağırır. Kamera, ağ ve ses sonuçlarını geri bildirir ve `PocIo` isteklerini yerine getirir. Yardımcı dosyalar:
- `PocBus` — ADS1115, MPU6050
- `Vl53l1x` — ST ULD'den en küçük sürücü
- `PocAudio` — 16 kHz PWM, MP3, tonlar
- `PocSettings` — NVS'teki ayarlar (Wi-Fi ağları, sunucu, belirteç, kök CA, ad, acil kişiler, tercihler)
- `PocCamera` — kamera (OV2640 / OV3660) ve ağ görevi: okuma, ajan, ajanın kamera turu, SOS
- `PocNet` — HTTPS istekleri ve ortak başlıklar
- `PocBle` — BLE GATT, kurulum karakteristiği
- `PocMic`, `PocHaptic` — yalnız mikrofonlu PoC: PDM mikrofon, DRV2605L

## Ne bağlı, ne değil

| İşlev | Durum |
|---|---|
| Tuşlar (ADS1115 AIN0) → `KeyChord` → `BlindButtonUx` | **Bağlı.** READ = oku, 2 × READ = tekrar, uzun READ = menü (ilk maddesi durum: pil, bağlantı, engel ve saat biliniyorsa dokunsal saat; bir daha uzun READ seçer), STOP = her şeyi durdur, uzun STOP = ses düzeyi, READ + STOP 3 sn = SOS, 3 × READ = dokunsal saat (bunu açan profillerde). Mikrofonlu PoC'de uzun READ bas-konuştur. Açılışta STOP basılı tutulursa kurulum penceresi açılır; o basış tuş olarak sayılmaz. |
| Okuma | **Bağlı.** Belgelerdeki yol: cihaz yalnız fotoğrafı çekip gönderir, yazıyı bulut okur (v68, v72). Akış: `AnswerWait` onayı → önizleme karesinin ortalama parlaklığı → `LowLightAssist::planCapture` → loşsa `StillnessGate` → çekim → WiFi + HTTPS ile OCR servisine `/v1/read` → bekleme ipuçları → MP3 cevap → hoparlör. Başlıklar: `Authorization`, `X-Request-Id`, `X-Profile`, `X-Speech-Rate`, `X-Cloud-Consent`, `X-Device-State`, `X-Guidance-Audio: 1`. Çekim sırasında `LoadArbiter` motoru ve tamburu durdurur. Karanlıkta "Ortam karanlık…" denir; PoC'de flaş LED'i yok (R13 sökülü, GPIO4 servo). |
| Ayarlar (NVS) | **Bağlı.** `PocSettings`: Wi-Fi ağları (en çok 3), sunucu taban adresi, belirteç, kök CA, ad, acil kişiler ve tercihler (profil, düşme kipi, sessiz kip, ses düzeyi, konuşma hızı, engel uyarısı, bulut izni, bilek). NVS'e hiç yazılmamış grup `ConfigPrivate.h`'den gelir; eski `https://…/v1/read` değeri tabana kısaltılır. Tercihler yalnız değiştiğinde yazılır. |
| BLE ilk kurulum | **Bağlı.** SETUP karakteristiği (`…0003`, şifreli bağ, yanıtlı yazım, MTU 247). Her yazım `SetupAssembler`'a gider. COMMIT'te pencere kapalıysa sonuç 1; açıksa blob ayrıştırılır, ayarlarla birleştirilir, NVS'e yazılır (hata: 6), çalışırken uygulanır, ağ listesi değiştiyse Wi-Fi yeniden başlar. Sonuç `SETUP_RESULT` olayıyla gider. Parola, belirteç ve CA günlüğe yazılmaz. |
| Wi-Fi | **Bağlı.** Kayıtlı en çok 3 ağ sırayla denenir: 12 s içinde bağlanılamazsa sıradaki. Modem uykusu, 13 dBm TX gücü ve SNTP eskisi gibi. Yükleme yalnız sunucu ayarı tamsa ve bağlıysa yapılır. |
| Ajan (bas-konuş) | **Yalnız mikrofonlu PoC.** Kayıt 16 kHz 16 bit mono PCM olarak `/v1/agent`'a gider (`audio/L16;rate=16000;channels=1`). Cevaptaki `X-Agent-Actions` ve MP3 `PocRuntime`'a verilir; gövde boş olabilir. 503 "kullanılamıyor" olur. Mikrofonsuz derlemede `startListening()` hep `false` döner. |
| Ajan menüsü (mikrofonsuz) | **Bağlı.** Uzun READ menüyü açar. Kısa READ sıradaki, çift READ önceki seçenek; uzun READ seçer; STOP kapatır. Seçenekler `kAgentMenu`'dadır (17). 11 seçenek `/v1/agent`'a gövdesiz istekle `X-Agent-Text` olarak gider (`poc_net::postAgentText`); "Canlı bak" (`canlı bak`) "Tuşlar"ın hemen önündedir. Durum, ışık arama, kurulum kipi, cam parçası arama, titreşim ayarı ve tuş kılavuzu bileklikte çalışır. |
| Tuş alıştırması | **Yalnız mikrofonlu kartta; kartta denenmedi (1 Ocak 2027).** "Tuşları deneyelim" denince sunucu `practice` yollar; `PocRuntime::practiceStep` basılan tuşu söyler, işini yapmaz. İki kez DUR ya da 30 saniye tuşsuzluk bitirir. Acil yardım gerçek kalır, 5 saniyelik geri sayımla. Yeni ses dosyası yok. [TELEFONSUZ_AJAN.md §4.22](../../docs/architecture/TELEFONSUZ_AJAN.md), `practice_flow_test`. |
| Cam kırılması | **Mikrofonlu PoC, "alarm dinle" açıkken.** `SoundAlert::GlassBreak` bileklikte algılanır. `AlertGlass` (`. . . . .`) konuşmasız tanınır, sessiz kipte de çalar. Konuşma ("Dikkat! Cam kırılma sesi duydum…") yalnız sessiz kip kapalıyken çalar. Sonraki 60 s'de kısa READ okuma yerine cam taramasını başlatır. ESC-50'nin ayrılmış dilimlerinde 4/16 kırılma bulundu, 784 başka seste 1 yanlış alarm verdi; bilekte ölçülmedi ([sensors README](../sensors/README.md)). |
| Cam taraması | **Bağlı.** Akış: ajanın `glass` eylemi, menü ya da uyarı sonrası READ → kol sabit ve önceki karelerden ≥ 35° döndükçe kare çekilir (`AttitudeFilter`, `CameraMount`) → en çok 3 kare ve duruşları `POST /v1/glass`'a gider → konuşma (sessiz kipte değilse) → en yakın parçanın yön kodu → 20 s `HapticPointer`. Kare çekilirken kol 6°'den çok dönerse kare yeniden çekilir (duruş kare istenince alınır). Tarama kareleri SVGA, kalite 12; her kare ≤ 200 KiB, toplam ≤ 600 KiB. Kareler PSRAM'de tutulur, gönderimden sonra silinir. Bulut izni ve Wi-Fi yoksa taramadan önce söylenir. Kamera–IMU eksenleri ve görüş açısı `Config.h`'de tahmindir; masa testinde ölçülmeli. Tasarım: [CAM_PARCASI_VE_SESSIZ_YON.md](../../docs/architecture/CAM_PARCASI_VE_SESSIZ_YON.md). |
| Ses tanıma | **Mikrofonlu PoC, "alarm dinle" açıkken** ([SES_TANIMA.md](../../docs/architecture/SES_TANIMA.md)). Kurallar (duman, siren, zil, cam, çaydanlık) ve log-mel CNN (tıklatma, öksürük, bebek, köpek, kedi, akan su, bip, cam, siren, korna) bileklikte çalışır; ses kaydedilmez. `PocRuntime` yalnız maskede açık sesleri bildirir (`sounds=<hex>`, varsayılan `3f`). Güvenlik sesleri bugünkü gibi. Bilgi sesleri cihaz boşken bildirilir; okuma ya da konuşma sürüyorsa en çok 10 s bekler. Sessiz kip kapalıysa `SoundHeard` (`. . . —`) ve sesin adı, sessiz kipte ses kodu. Son ses `X-Device-State`'te `heard=` ile gider ("ne duydun?"). ESC-50 5 katlı CV'de sınıf başına 22–31/40 yakalandı; bilekte ölçülmedi. |
| Sessiz yön | **Bağlı.** `dir=N` eylemi (ajan ya da `/v1/agent/look` cevabı) konuşmadan sonra saat yönünü `DirectionCode` ile titreştirir. Kod: işaret `. — — .`, ara, ardından dokunsal saatin saat grubu. |
| Canlı bakış ve panel rehberi | **Bağlı, kartta denenmedi (16 Aralık 2026).** [TELEFONSUZ_AJAN.md §4.10](../../docs/architecture/TELEFONSUZ_AJAN.md). Cevaptaki `live=look\|panel` konuşmadan sonra döngüyü başlatır: SVGA kare (≤ 200 KiB, tarama boyutu) → `POST /v1/agent/live` → `X-Live-Urgent: 1` ise sözden önce uyarı titreşimi (`AlertHorn`, alarm ailesi) → söz (sessiz kipte çalınmaz, 2 × READ için saklanır) → `dir=N` yön kodu → `X-Live-Next-Ms` (400–5000; yoksa Dikkatli 3000, Hızlı 1500, panel 800) → yeni kare. Bitirenler: STOP ("Canlı bakış kapandı."), kısa READ (ardından okuma), çift READ (ardından son cümle yeniden), `done`, `ended` ("Canlı bakış kapandı."), üst üste 3 başarısız adım ("Canlı bakış durdu."; kare yok, 4 s'de kare gelmedi, 35 s'de cevap gelmedi, hata cevabı, Wi-Fi yok ya da kamera 5 s'den uzun motor yüküyle bekletildi), 10 dk, SOS, ısınma / hayatta kalma kipi. Bas-konuş döngüyü duraklatır; cevapta `live=` varsa sürer. Duraklarken de `live=1` gönderilir (sunucu `live=0`'da oturumu kapatır). Canlı bakışta engel sensörü açık kalır, panel rehberinde kapalıdır. "Alarm dinle" açıksa ses dinleme kareler arasında, sonraki kareye en az 1 s varken geri gelir (`PocRuntime::soundWatchMayResume`); korna, siren ve cam döngü sürerken de duyulur. Panel rehberinin 800 ms'lik arasında dinleme açılmaz. Döngü sırasında gelen hatırlatıcı titreşim ve cümlesiyle çalar, sözleri istenmez. `speed=fast\|careful` NVS'te (`spd` anahtarı) saklanır ve `spd=f\|c` olarak gider; `forget` saklı son cevabı siler. |
| Ajanın kamera turu | **Bağlı.** `look` eylemi `/v1/agent/look`'a son cevabın `X-Agent-Turn` değeriyle gider; tur tek kullanımlıktır. Tur yoksa resim düz okuma olarak `/v1/read`'e gider. |
| SOS (telefonsuz) | **Bağlı.** `POST /v1/sos`, JSON `agent::formatSosJson` ile: ad ve acil kişiler NVS'ten, pil/USB/profil çalışma durumundan, GPS konumu varsa o; konum yoksa kısa bir Wi-Fi taramasıyla en güçlü 8 erişim noktası. Sonuç `X-Sos-Status`'tan; bağlantı hatası `Network`. SOS işi kuyruktaki okumanın önüne geçer ve süren yüklemeyi keser (aşağıda "Sınırlar"). |
| WiFi yok, telefon bağlı | READ telefona `EVT_READ` olarak gider; uygulama kendi kamerasıyla okur. 2 × READ `EVT_REPEAT` gönderir. |
| Düşme | **Bağlı.** MPU6050 \|a\| (±8 g, 50 Hz) → `FallDetector` → ön alarm (30 sn, STOP iptal eder; ön alarmdan önceki STOP şüpheyi silmez, tuşa düşen bilek çarpmış olabilir; profil ya da ayar değişikliği, algıyı kapatmak da, başlamış olanı kesmez) → `FALL_SUSPECTED/CANCELLED/CONFIRMED`. PoC yapılandırmasında açık (`REHBER_POC_FALL_MODE 1`). Profil kendi hâline bırakılırsa yalnız Yaşlı profilinde açıktır. Takılı/çıkarılmış bilgisi MAX30102'den gelir (aşağıda); bileklik çıkarılmışken yeni düşme algılanmaz, başlamış ön alarm sürer. MAX30102 yoksa `worn = true` (eskisi gibi). |
| Dokunsal saat | **Bağlı.** `HapticClock` (profil temposu). Saat kaynağı WiFi'de SNTP, yoksa GPS RMC. |
| Engel uyarısı | **Bağlı, sensör isteğe bağlı.** Açılışta 0x29 yoklanır. VL53L1X yoksa "Engel sensörü takılı değil" denir ve engel kipi kapalı kalır. Ayrıntı: [poc-tof-engel](../../hardware/v10/research/poc-tof-engel/README.md). |
| Titreşim | **Bağlı.** Taptic: sürücü `Tap` çalabiliyorsa (mikrofonlu PoC, DRV2605L; `PocIo::tap`) tek vuruşlu onaylar (`KeyClick`, `ReadAccepted`, `ScanCaptured` …) ve işaretçinin tıkları ROM etkisi olarak çalar (aşırı sürüş + aktif fren; zamanlamayı yonga tutar). Çalamıyorsa kısa darbeler ERM yolundan gider. LRA seçeneği: `REHBER_POC_HAPTIC_LRA=1` ([poc-lra-taptic](../../hardware/v10/research/poc-lra-taptic/README.md)). Tek ERM önceliği: güvenlik tactonları (düşme, SOS, duman, STOP) > acil engel > diğer tactonlar > dokunsal saat > yakın/uzak engel darbeleri. Kamera pozlarken yalnız güvenlik tactonları çalışır. `AdaptiveTactonOutput` profil ölçeğini ve sessiz kipi uygular. Görev oranı en çok %75'tir ve ortalama gerilim 3 V'u geçmez (`ermDutyPermille`). Mikrofonlu PoC'de ERM'i DRV2605L sürer: açık çevrim, gerçek zamanlı oynatma, tam ölçek aşırı sürüş sınırıyla ≈2,94–2,99 V; besleme dengelemesi açık olduğu için pil gerilimi bilinmeden de 3 V aşılmaz. |
| BLE | **Bağlı.** nRF52 bilekliğiyle aynı servis ve karakteristikler, şifreli bağ. Komutlar: 0–7 ve 9–24. Olaylar: `STATUS`, `ACK`, `READ`, `REPEAT`, `STOPPED`, `LOW_BATTERY`, `CAMERA_RESULT`, `FALL_*`, `SOS_TRIGGERED`, `LIGHT_STATE`. Bayrak baytı nRF52 düzenindedir: bit0 USB, bit1 pil düşük, bit2 hazır, bit3 GPS, bit4 konum. |
| Pil | **Bağlı.** ADS1115 AIN1, saniyede bir. Pil_SW < 2,5 V ise USB modu sayılır (her okumada). Şarj yalnız dinlenik okumalardan: kamera, yükleme, hoparlör, servo, ağ işi ya da SOS gönderimi sürerken ve sonraki 2 s içinde okuma sayılmaz (`CellGauge.h`, son 5'in ortancası, yüzde). Üç ardışık dinlenik okuma 3,45 V altındaysa `LOW_BATTERY` gönderilir ve uyarı söylenir; 3,6 V'ta temizlenir. **≤ %10: SOS hayatta kalma kipi** (bir kez söylenir): kamera, ajan ve ses dinleme kapanır, kamera güç kesilerek park edilir, işlemci 80 MHz, Wi-Fi en derin modem uykusu; düşme algısı, READ+STOP SOS, durum ve dokunsal saat çalışır. USB'de ya da ≥ %25'te çıkılır. Yüzde eğrisi genel LiPo değerleridir, bu hücre için ölçülmedi. |
| Konuşma | **Kısmen.** Cevap MP3'ü sunucudan gelir. Cihazın kendi cümleleri (`promptText()`) için cihazda konuşma sentezi yok: LittleFS'teki tek paket `/prompts.rpk`'ta o numaranın sesi varsa o çalınır ([`PromptPack.h`](PromptPack.h), 16 kHz mono MP3; eski görüntülerdeki `/p/NN.mp3` de okunur). Yoksa cümlenin türüne göre ton çalınır (bilgi / tamam / uyarı / alarm). 134 cümlenin paketi `scripts/firmware/poc_prompt_clips.py` ile üretilir (26 Aralık 2026, `release/poc-prompts-134/`, git dışı); karta yazılmadı. 10 Aralık'ta 109 cümlelik paketi kart okudu ve çözdü, hoparlörden dinlenmedi. |
| MAX30102 | **Takılma ve sıcaklık bağlı (11 Aralık 2026, kartta denenmedi); nabız bağlı değil.** `health/Max30102Wear.h`: 4 Hz kısa IR patlaması (arada SHDN), 10 s'de bir yonga sıcaklığı. IR → `WearFitMonitor` → `worn`: çıkarılmışken düşme algısı, engel uyarısı ve acil olmayan titreşim susar. Kasa tabanı ≥ 40 °C → kamera dinlenir; sensör yoksa MPU6050, o da yoksa ya da değeri takılı kaldıysa süre sayılır ([ayrıntı](../esp32/RehberPoc/README.md)). Eşikler başlangıç değeri; masada ölçülmeli. `PpgVitals.h` (nabız) bağlanmadı (v74: önce tek başına 3,3 V denemesi; 1,8 V çekme dirençli modüller). |
| GPS konumu | **Bağlı (GPS'li PoC).** RMC'deki konum 5 s tazelikle `X-Device-State`'e (`loc=`) ve SOS gövdesine girer. Doğruluk GGA'nın HDOP'undan (HDOP × 5 m, 5–250 m; GPS/DGPS/RTK düzeltmesi, ≥ 4 uydu); taze GGA yoksa sabit 25 m. Mikrofonlu PoC'de GPS yok. |
| Tambur | Okumada `REHBER_POC_READ_ANGLE` açısına gider (varsayılan 0°), okuma bitince park eder. Açılışta 600 ms 0° darbesiyle konumlanır. |

## Pinler ve çakışmalar

Varsayılan derlemede (`REHBER_POC_VOICE=0`) yeni pin kullanılmadı. Hepsi `EspCamBoard.h`'deki gibi:

| Pin | Görev |
|---|---|
| GPIO14 / 15 | I²C, 400 kHz |
| GPIO4 | Servo, LEDC kanal 0, 50 Hz |
| GPIO12 | ERM, LEDC kanal 1, 20 kHz |
| GPIO2 | Ses, LEDC kanal 2, 78 kHz; 16 kHz zamanlayıcı kesmesiyle örnek |
| GPIO13 | GPS RX, UART2, 9600 baud |

- Kameranın XCLK'ı LEDC kanal 7 / zamanlayıcı 3'te; yazılımın kanalları 0–2 ve zamanlayıcıları 0–2.
- Kameranın SCCB hattı I²C port 1'de (GPIO26/27); `Wire` port 0'da. İkisi de yeni I²C sürücüsünü kullanır, çakışma yok.
- **VL53L1X XSHUT ve GPIO1 bağlanmaz.** Boş pin yok; veri hazır bayrağı I²C'den yoklanır.
- **Açılış pinleri:** GPIO12 için 10 kΩ GND direnci şart; yazılım bu pini açılışta hemen düşük sürer. GPIO2 yüklemede düşük olmalı (ses bölücüsü). GPIO15 I²C çekme direnciyle yüksek kalır; bu varsayılan durumdur.
- **Flaş LED'i yok.** R13 sökülü ve GPIO4 servoya ayrıldığı için çekim LED'i kullanılamıyor; karanlıkta okuma yapılamaz.
- UART0 yalnız USB seri günlük için.

### Mikrofonlu PoC (`REHBER_POC_VOICE=1`)

Parça farkı ve bağlantı tablosu: [poc-ses-ajani](../../hardware/v10/research/poc-ses-ajani/README.md). Basılabilir kasa: [v85-poc-ses](../../mechanical/v85-poc-ses/README.md).

Sözleşme §2. Pinler `EspCamBoard.h` içindeki `voice` ad alanında; iki pin planı da her derlemede `static_assert` ile denetlenir.

| Pin / adres | Görev |
|---|---|
| GPIO13 | PDM mikrofon CLK (çıkış). Kayıtta 128 × 16 kHz = 2,048 MHz, diğer zamanlarda düşük. Açılış pini değil. |
| GPIO12 | PDM mikrofon DATA (giriş). MTDI açılış pini: saat yokken mikrofonun DATA'sı yüksek empedanstır; v82'deki 10 kΩ GND direnci açılışta hattı düşük tutar. Bu pin hiç sürülmez. |
| I²C 0x5A | DRV2605L (ERM). VDD = Pil_SW, EN yüksek, IN/TRIG GND. |
| GPIO14 / 15, GPIO4, GPIO2 | Değişmedi (I²C, servo, ses) |

Malzeme farkı: GY-NEO6MV2 ve BC337 katı (1 kΩ baz direnciyle) sökülür. Eklenen: 3,3 V PDM MEMS mikrofon kartı (MP34DT05 / SPH0641 sınıfı; L/R seçme ucu GND = sol kanal) ve DRV2605L kartı. ERM, DRV2605L'nin OUT+/OUT− uçlarına bağlanır.

**I2S0 paylaşımı.** ESP32 klasikte PDM alımı yalnız I2S0'da var; kamera da I2S0'ı kullanır. Bu çekirdekteki esp32-camera, IDF I2S sürücüsünün port kilidini (`i2s_platform_acquire_occupation`) almaz: I2S0'ı referans sayaçlı `periph_module_enable()` ile açar ve yazmaçları doğrudan yazar. `esp_camera_deinit()` kesmeyi, DMA'yı, kare tamponlarını, XCLK'ı ve SCCB'yi bırakır ama I2S0'ı kapatmaz. Bu yüzden:
1. Bas-konuş başlarken kamera kapatılır (`poc_cam::pauseForMic`, en çok 300 ms bekler; ön izleme ya da yeniden açılış sürüyorsa mikrofon açılmaz ve "Mikrofon açılamadı" denir).
2. PDM kanalı açılır; okuyucu görev örnekleri DC ayıklama (≈13 Hz yüksek geçiren) ve sabit +12 dB kazançla PSRAM'e yazar (en çok 15 s = 480.000 bayt). İlk 50 ms atılır; 0,3 s'den kısa kayıt sessizlikle 9.600 bayta tamamlanır.
3. Bırakınca PDM kanalı silinir ve I2S0 sıfırlanır. ESP32 HAL'i I2S0'ın saatini hiç kapatmaz, kameranın bir sonraki `periph_module_enable()` çağrısı da ilk çağrı olmadığı için bloğu sıfırlamaz; kamera yazmaçların sıfır değerlerine güvendiği için sıfırlama şarttır.
4. Kayıt ağ görevine gider; cevap döndükten sonra kamera aynı görevde yeniden açılır ve iki kare atılır (pozlama otursun diye). Cevap çalarken olduğu için `look` ve okuma bekletilmez.

Açılışta kameradan önce kısa bir mikrofon yoklaması yapılır: ~100 ms'lik örnekler tamamen sabitse mikrofon yok sayılır (`micPresent = false`).

**"Dinliyorum" tonu kayda girmez.** Ton mikrofon açılmadan önce sıraya konur. Okuyucu görev, kaydın başında hoparlör çalarken gelen örnekleri yazmaz.

**Çevre sesi dinleme** ("alarm dinle", ajan eylemi `alerts=1`, NVS'te kalıcı):
- Okumalar arasında PDM kanalı açık kalır. Her 20 ms'lik kare cihazda `SoundAlertDetector`'dan geçer (duman alarmı, siren, korna, kapı zili). Ses kaydedilmez, gönderilmez; hoparlör çalarken kareler yok sayılır.
- Algılama `PocRuntime::onSoundAlert`'e gider. Duman, siren ve korna güvenlik titreşimi ve sesli uyarıdır, sessiz kipte de verilir. Kapı zili sessiz kipte yalnız titreşimdir.
- Önizleme ya da çekim istenince kanal kapanır (`poc_mic::suspendForCamera`), kamera yeniden açılır (okuma ~0,3–0,7 s uzar).
- Kamera 3 s boşta kalınca dinleme kendiliğinden geri gelir. Bas-konuş açık kanalı kullanır; o sırada kamera kapalı kalır, sonraki kamera işinde açılır.
## Derleme ve kurulum

```sh
arduino-cli core install esp32:esp32@3.3.11      # bir kez
bash scripts/firmware/build_poc.sh ses           # mikrofonlu prototip (ESP32-CAM)
bash scripts/firmware/build_poc.sh v82           # GPS'li prototip (ESP32-CAM)
bash scripts/firmware/build_poc.sh modullu       # modüllü saat (XIAO ESP32-S3 Sense)
```

Betik karta yazmaz. Programın bölüme sığdığını ve ESP32-CAM'de boş IRAM kaldığını denetler. 27 Aralık 2026 (çekirdek 3.3.11): mikrofonlu 2.202.192 bayt (%80, boş IRAM 1.545), v82 2.071.904 bayt (%75, 2.945), modüllü 1.641.520 bayt (%49).

8 Aralık 2026 derlemesi (cam taraması, sessiz yön, Taptic ve ses tanıma dahil), `--warnings all` (`-Wall -Wextra`) ile, bizim dosyalarımızda uyarısız, `ConfigPrivate.h` yokken:

| Derleme | Program | Global değişkenler | IRAM (128 KiB) boş |
|---|---|---|---|
| Varsayılan (v82, ajan menüsü dahil) | 2.015.891 bayt (%64) | 110.840 bayt (%33) | 2.100 bayt |
| Mikrofonlu (ses tanıma modeli dahil, ≈98,6 KB ağırlık) | 2.148.039 bayt (%68) | 112.416 bayt (%34) | 700 bayt |
| Mikrofonlu + LRA (`-DREHBER_POC_HAPTIC_LRA=1`) | 2.149.363 bayt (%68) | 112.416 bayt (%34) | 700 bayt |

Ses tanıma PSRAM'da ≈90 KB kullanır (ön uç 19,5 KB, posta kutusu 8 KB, karalama 63,4 KB). İç RAM net ≈+2,4 KB (ses görevinin yığını ve kuyruğu; eski algılayıcı nesnesi kalktı). v82 derlemesine sınıflandırıcı girmez.

Bölüm şeması 10 Aralık 2026'dan beri sketch klasöründeki `partitions.csv`dir: `huge_app` düzeni, ama uygulama 2,625 MB (2.752.512 bayt), ses bölümü (LittleFS) `0x2B0000`'da 1.280 KiB. Mikrofonlu derleme uygulama bölümünün %78'ini kullanır (21 Aralık 2026, çekirdek 3.3.11: %79). `arduino-cli` derleme sonunda hâlâ "Maximum is 3145728" yazar; asıl sınır 2.752.512'dir. NVS yerinde kaldı, ayarlar korunur. Bayrağın gerçekten geçtiği ikili dosyadaki sürüm etiketinden (`poc-0.6v`) ve bağlanan PDM sürücüsünden doğrulandı.

Önceki 1.862.527 baytlık (5 Aralık) rakam HTTPS'i içermiyordu: `ConfigPrivate.h` yokken kimlik denetimi derleme anında `false` olduğundan yükleme kodu tümüyle atılıyordu. Ayarlar artık çalışırken NVS'ten geldiği için TLS ve HTTP yolu her derlemede vardır. Bu yolda `HTTPClient` kullanılmaz: çerez ayrıştırıcısının bağladığı newlib `strptime` / `mktime` bu çekirdekte IRAM'e konuyor ve IRAM'i ~1 kB taşırıyordu. `PocNet` doğrudan `NetworkClientSecure` üzerinde küçük bir HTTP/1.1 POST yapar (bağlantı başına tek istek, `Content-Length` zorunlu).

Geliştirici varsayılanları `firmware/esp32/RehberPoc/ConfigPrivate.h` dosyasına yazılır (örnek: `ConfigPrivate.h.example`). Bu dosya klasördeki `.gitignore` ile dışarıda tutulur: WiFi, sunucu taban adresi (`https://sunucu`), en az 32 karakterlik belirteç, kök CA. Telefonla yapılan kurulum NVS'e yazılır ve bu değerlerin yerine geçer. Sunucu, belirteç ya da CA yoksa cihaz yükleme yapmaz ve kurulum penceresi açık kalır.

## Testler

```sh
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_runtime_test.cpp -o /tmp/poc_runtime_test && /tmp/poc_runtime_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/media/obstacle_ranger_test.cpp -o /tmp/obstacle_ranger_test && /tmp/obstacle_ranger_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_drum_keys_test.cpp -o /tmp/poc_drum_keys_test && /tmp/poc_drum_keys_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_espcam_test.cpp -o /tmp/poc_espcam_test && /tmp/poc_espcam_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/agent_link_test.cpp -o /tmp/agent_link_test && /tmp/agent_link_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/assembly_check_test.cpp -o /tmp/assembly_check_test && /tmp/assembly_check_test
```

11 Aralık 2026 eklenenler (host, ASan/UBSan):

```sh
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/poc_power_test.cpp -o /tmp/poc_power_test && /tmp/poc_power_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/max30102_wear_test.cpp -o /tmp/max30102_wear_test && /tmp/max30102_wear_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/nmea_gga_test.cpp -o /tmp/nmea_gga_test && /tmp/nmea_gga_test
g++ -std=c++17 -Wall -Wextra -Werror -fsanitize=address,undefined -I. tests/poc/cell_gauge_test.cpp -o /tmp/cell_gauge_test && /tmp/cell_gauge_test
```

- `poc_power_test`: takılma (sensör yok / bilekte / çıkarılmış / kayıp / eşik arası), kameranın dinlenmesi (sıcak taban, sıcak işlemci, sıcaklık okunamıyorsa ya da takılıysa süre; sürekli sıcak kasada kısa iş; istasyonda sessizlik; acil çağrı ve düşme etkilenmez), yükte okuma atma, ortanca, hayatta kalma kipinde neyin kapandığı ve neyin kaldığı, USB ile çıkış, işlemci saati, okuma izi, titreşim eşik merdiveni (benzetilmiş kullanıcıyla), MPU sıcaklığı ve ölçüm aralığı.
- `max30102_wear_test`: yazmaç düzeyinde sahte MAX30102 ile kimlik, sıfırlama, yapılandırma, 4 Hz patlamalar arasında kapalı kalma, IR ve sıcaklık çözümü, ölü hat ve dolmayan FIFO.
- `nmea_gga_test`: yayımlanmış GGA cümleleri (NMEA örneği, u-blox örneği, düzeltmesiz NEO-6M, DGPS), bozuk cümleler, HDOP → doğruluk, rastgele bozma.
- `cell_gauge_test`: eğri, ortanca, geçersiz okumalar.
- `closed_case_test`: modüllü saatin kapalı kasası: süren iş 50 °C'de biter, tek okuma 46 °C'nin altında başlar, hep sıcaksa 3 dakikada bir okuma; düşme, SOS ve alarm sürer; işlemci okunamıyorsa 30 sn / 3 dk; istasyonda uyku; kamera yalnız gerekince açık; pozlamanın oturması; öbür kartlar eskisi gibi.
- `charge_watch_test`: hesaplanmış pille normal şarjda hiç yanlış uyarı yok, kesik şarj en geç 65 dakikada bulunur; sessiz kip, gece, yineleme, istasyondan çıkış.

27 Aralık 2026 sonuçları (`tests/poc` içindeki C++ testlerinin hepsi geçti):
- `poc_power_test`: 45 senaryo, 60.350 kontrol. `poc_soak_test` (27 Aralık 2026): rastgele bir kullanım günü; süresiz ya da sözsüz biten SOS aranır (hızlı evre 200 sn, yavaş evre 31 dk); tuşlar, düşme, kopan ağ, susan kamera ve hoparlör, `millis()`'in 24,9 ve 49,7 günlük sınırları, yılbaşı ve 60.000 bozuk girdi. Sekiz saatlik günler: `poc_soak_test 1 9 480`. `factory_wipe_test`: 19 yazma adımının her birinde güç kesintisi, 810 kontrol. `alarm_clock_test`: 24 senaryo, 633 kontrol (fabrika ayarı ve saatin bilinmemesi dahil).
- `poc_runtime_test`: 1.211 senaryo, 23.585 kontrol (SOS'un yavaş evresi üç başlangıç zamanında, telefona SOS'un teslimi ve telefonun 23/24 cevabı ve iptali (7), yeniden başlatmanın düşmeyi ve SOS'u beklemesi, SOS'un sıfırlanmadan sonra sürmesi, cam uyarısı, tarama, sessiz kip, işaretçi, `dir`, Taptic dahil). Senaryoların 567'si akor toleransı: dirençler ±%20, besleme 3,2–3,4 V.
- `agent_link_test`: 14 senaryo, 1.131 kontrol (`glass`, `dir`, `X-Glass-*` dahil).
- `assembly_check_test`: 75 senaryo, 824 kontrol. Tuş merdiveni ve SOS akoru dirençler ±%20, besleme 3,2–3,4 V ile; yanlış takılan MPU6050 yönleri; NMEA, JPEG ve I²C adres hataları.
- `poc_espcam_test`: 257 / 203.418 (iki pin planı da `static_assert` ile).

5 Aralık 2026 sonuçları:
- `obstacle_ranger_test`: 652 kontrol; `obstacle_ranger_floor_cone_test` 21; `obstacle_ranger_ttc_test` 13 senaryo.
- `poc_drum_keys_test` 33 / 329 (26 Aralık: `micros()` başa dönerken yerleşme darbeleri de sınanır).

## Sınırlar

- 11 Aralık 2026 eklemeleri (MAX30102 takılma/sıcaklık, MPU6050 sıcaklığı, GGA, yükten arındırılmış pil ve hayatta kalma kipi, işlemci saati, `ttfa:` satırı, titreşim eşik merdiveni, isteğe bağlı iki karelik çekim) yalnız derlendi ve host'ta test edildi; kartta hiçbiri çalıştırılmadı. Masada önce: takılma eşikleri (bilek / hava / masaya yüzüstü), MAX30102'nin 1,8 V çekme dirençleri, frekans değişiminde kamera ve PDM mikrofonu, park edilen kameranın geri gelişi, pil yüzdesi eğrisi (tam boşaltma).
- **Kartta görülen:** 9–10 Aralık 2026'da bir ESP32-CAM'de ses paketi okundu ve çözüldü (109/109), yazılım açıldı ve bellek yetmediği için kamera ile Bluetooth ayrı kiplere alındı. **Kartta denenmeyen:** ADS1115, MPU6050, VL53L1X, hoparlörden duyulan ses, bütün bileklik bir arada; 24 Aralık'ta eklenen alarm, istasyon ve modüllü kart.
- Telefonsuz parçalar da donanımda çalıştırılmadı: BLE SETUP yazımı (MTU 247 dahil), NVS kaydı, üç ağ arasında geçiş, SOS isteği ve Wi-Fi taraması, kendi HTTP/1.1 istemcisinin gerçek sunucuyla konuşması.
- Mikrofonlu PoC: PDM mikrofon, 2,048 MHz saat, örnek sırası ve düzeyi (kazanç +12 dB başlangıç değeri), açılış yoklaması, DRV2605L (aşırı sürüş sınırı formülü ≈21,6–22,0 mV/basamak; 136 seçildi), kamera kapat-aç döngüsü ve I2S0 sıfırlaması ölçülmedi. Kamera yeniden açılırken iç RAM parçalıysa (TLS, BLE) DMA tamponu alınamayabilir; o durumda bir sonraki karede yeniden denenir.
- Mikrofonlu derlemede IRAM'de 1.545 bayt boş kalıyor (çekirdek 3.3.11, 21 Aralık 2026; [RehberPoc README](../esp32/RehberPoc/README.md) "IRAM"). IRAM'e kod ekleyen her değişiklik derlemeyi bozabilir; newlib'in yerel saat işlevleri (`localtime`, `mktime`, `strftime`) de IRAM'e girer.
- SOS süren okumayı, soruyu ve yüklemeyi keser (`abortForSos` → `cancelRead`). Kesilemeyen tek adım kurulmakta olan bağlantıdır: sunucu o anda cevap vermiyorsa SOS onu bekler. Üst sınır ad çözümü + TCP 15 s + TLS 15 s'dir (`kConnectMs` ikisine ayrı ayrı uygulanır; ad çözümünün sınırını lwIP koyar). Süreler kartta ölçülmedi. Kısaltılmadı: yavaş bir cep modeminde el sıkışmanın ne kadar sürdüğü ölçülmeden kısaltmak SOS'un kendisini de kesebilir.
- **SOS ve uzun kesinti (27 Aralık 2026, kartta denenmedi).** Hızlı 4 deneme olmazsa "Acil yardım isteği gönderilemedi." denir, sonra 60 saniyede bir, en çok 30 dakika sessizce denenir (`PocRuntime::lateStep`). Bunun için sunucunun olay kimliğini tanıdığını (`X-Sos-Id`) daha önce söylemiş olması gerekir; yoksa 4 denemeyle kalır. DUR bırakır. Kesinti 30 dakikayı aşarsa çağrı gitmez, söz bir kez daha söylenir. Hayatta kalma kipinde işlemci yalnız deneme yoldayken 240 MHz'dir. Dinlenmede (RestSleep) Wi-Fi her deneme için açılır. Pilden çektiği ölçülmedi. Bütün kurallar: [PROTOKOL.md](../../docs/architecture/PROTOKOL.md) "Sunucuya deneme".
- **Susan parçalar (27 Aralık 2026, kartta denenmedi).** ADS1115 yarım saniye cevap vermezse basılı tuş bırakılmış sayılır, hat kurtarılır ve saniyede 5 kez yeniden sorulur; önceden tek bir I²C hatası tuşları kapatıp açana kadar öldürüyordu. 1,5 saniye kare vermeyen ya da açılışta başlamayan kamera bir sonraki okumada baştan başlatılır (bütün kartlar). Yinelenen besleme çökmesine karşı ayrı bir koruma yok; açılış satırındaki `reset 9` onu gösterir.
- Tercih kaydı (NVS yazımı) sırasında flaş önbelleği kapanır; o birkaç ms'de ses kesmesi gecikebilir ve hafif bir tık duyulabilir.
- WiFi, BLE, TLS, kamera ve MP3'ün birlikte çalışırken kullandığı yığın belleği ölçülmedi. Tepe akımı da ölçülmedi (v72: TPS7333 500 mA).
- Düşme, yürüme ve engel eşikleri başlangıç değerleri; bilekte ayarlanmalı.
- Önizleme parlaklığı JPEG'in Huffman verisinden okunur (`FrameSharpness.h`); okunamayan kare eski yolla, 1/8 ölçekte çözülür. Çekimden önce bir kare daha alınır; gecikme ölçülmedi.
