# Haptik ortak kütüphanesi

ERM/LRA tek motor sürüşü ve görme engelli kullanıcılar için ritmik takton sözlüğü (`TactonHaptic.h`): anında `15 ms` tuş tepkisi (`KeyClick`), yön/okuma taktonları, ultra-yumuşak bekleme nabzı (`WorkingTick`, `220/1000`) ve aşama adımı (`WaitStageStep`), ışık bulucu darbesi (`LightFinderPing`), gözsüz şarj geri bildirimleri (`ChargeStarted`, `ChargePoorContact`, `ChargeFull`, `ChargeDisconnected`), çevre sesi uyarı taktonları (`AlarmSmoke`, `AlertSiren`, `AlertHorn`, `AlertDoorbell`) ile düşme (`FallWarning`) ve çocuk kayış kopma (`BreakawayAlert`) güvenlik taktonları, cam kırılma alarmı (`AlertGlass`), kırık parça taramasının iki sonucu (`ScanCaptured`, `ScanNothing`) ve ses tanımanın "ses duydum" işareti (`SoundHeard`). Yaşam güvenliği alarmları (`isSafetyAlarmTacton`) kesintisiz yön/şarj taktonlarını her zaman keser; `Stopped` her şeyi koşulsuz keser.

### Karışmayan titreşim sözlüğü (5 Aralık 2026)

Tek motorda kullanıcı titreşimi "kaç vuruş" ve "kısa mı uzun mu" diye tanır; şiddet farkı zayıf ve güvenilmezdir (Jones & Sarter 2008). Tek bilek aktüatöründe güvenilir tanınan örüntü sayısı ≈5–8'dir (Learning Vibes, WHC 2021; Wang vd. 2018: 5 örüntü %95,7 laboratuvar, ≈%90 dış ortam). Eski 27 taktonluk sözlükte algısal model **55 karışan çift** buldu; en tehlikelileri:

- `FallWarning` ile `Arrived` aynı ritimdeydi (uzun-kısa-uzun): düşme uyarısı "vardın" sanılabilirdi.
- `PreTurnLeft/Right` dönüşün yalnız daha yumuşak kopyasıydı: kullanıcı 25 m erken dönebilirdi.
- `Right` uzun vuruşla başlıyordu: ilk anda `Stopped` ile karışıyordu.
- `SosSent`, `AlarmSmoke` ve `BreakawayAlert` aynı ritimdeydi; `SosCountdown` ise `AlertHorn` ve `Left` ile karışıyordu.

Yeni sözlük dört sınıflıdır. Kısa "." = 70 ms, uzun "—" = 260 ms; hızlı aralık 90 ms, ağır aralık 300 ms.

| Sınıf | Tactonlar | Örüntü | Kural |
|---|---|---|---|
| Çekirdek yön (≤ 5) | Sol / Sağ / Dur / Vardın / Rotadan çıktın | `. .` / `.  —` / `—` / `. — .` / `— . .` | Konuşmasız tanınır; çiftler arası pay ≥ 1,5 sağlam ipucu |
| Onay | Devam, tuş, okuma kabul, bekleme, ışık, şarjdan kalkma, tarama karesi çekildi (`ScanCaptured`) | tek kısa `.` | Anlamı zamanlamadan gelir |
| Bildirim | Dönüş öncesi, GPS zayıf, okunamadı, şarj, kapı zili, hatırlatma (`Reminder`) | `—  —` yumuşak | Ardından her zaman konuşma ("20 metre sonra sola") |
| Alarm ailesi | Düşme, SOS, duman, siren, korna, kopma | `— — —` güçlü (+ değişkeler) | Ses/konuşmayla birlikte; sessiz kipte de çalar |
| Tek başına tanınan (7 Aralık 2026) | Cam kırıldı (`AlertGlass`, alarm ailesinden) / Taramada parça görülmedi (`ScanNothing`) / Ses duydum (`SoundHeard`, ses kodunun işareti) | `. . . . .` hızlı, güçlü / `.  .  —  —` ağır / `. . . —` hızlı, orta | Sessiz kipte konuşma yoktur; her tactondan (alarm ailesi, onay ve bildirim dahil) ≥ 1,5 sağlam ipucu uzak olmalı (`mustStandAlone`) |

Sonuç: **55 → 0 karışan çift**. 7 Aralık 2026'da üç tacton eklendi (toplam 30), aynı gün ses tanıma için `SoundHeard` (toplam 31); yine **0 karışan çift**. 8 Aralık 2026'da hatırlatıcılar için `Reminder` eklendi (toplam 32). Yeni bir ritim değildir: bildirim ailesinin yumuşak `—  —` biçimidir, ne olduğunu ardından gelen "Hatırlatma zamanı." söyler. Konuşmasız ezberlenen desen sayısı değişmedi (10); yine **0 karışan çift**.

**Cam ve tarama tactonları.** Belirleyen kural: `AlertGlass` ve `ScanNothing` sessiz kipte (otobüste, derste) hiçbir sesle gelmez. Bu yüzden alarm ailesinin "aile içi ayrım sesle yapılır" muafiyeti ve bağlam ayrımı bunlara uygulanmaz. Model gevşetilmedi; bu ikisi için daha sıkı bir kural eklendi (`TactonPerception.h`, `mustStandAlone`):
- `AlertGlass` = beş hızlı, güçlü kısa vuruş: kırılan camın tıkırtısı gibi. Alarm ailesinin `— — —` başlangıcını bilerek kullanmaz. En yakın tactonlar Sol (`. .`) ve Vardın (`. — .`); ikisine de uzaklığı 2 sağlam ipucu. `SoundHeard` (`. . . —`) eklendiğinden beri en yakını odur: 1,5 ipucu (ayrım aşağıda, ses tanıma bölümünde). Güvenlik tactonudur: STOP dışında kesilmez, `AdaptiveHaptics.h`'de acil sınıftadır (≥ 900‰, sessiz kipte de çalar).
- `ScanNothing` = ağır tempoda iki kısa, iki uzun (`. . — —`, 1,56 sn). "Temiz" ya da "tamam" gibi hissettirmemeli: tek kısa onaydan ve Vardın'dan ≥ 2 ipucu uzak. Görmedim demek "yok" demek değildir; konuşma (sessiz kip kapalıysa) "saydam parçaları kaçırabilirim" der.
- `ScanCaptured` = tek kısa (40 ms) onay; LRA'lı yapıda `Tap::Click` ile çalınabilir.
- Konuşmasız ezberlenen desenler artık duruma göre sayılır (en çok 8; toplam 10). Karar ve gerekçe: aşağıda, "Kaç desen ezberleniyor?". `TactonPerception.h` modeli ve [tacton_perception_test.cpp](../../tests/media/tacton_perception_test.cpp) her yeni tactonu bir bağlama ve sınıfa atanmaya, mevcutlarla karışmamaya zorlar. Model bir tasarım denetimidir; gerçek tanıma oranı kullanıcı denemesinde ölçülmelidir (hedef ≥ %95, 15 dk eğitimle). Sağırkör kullanıcılar için bildirimlerin konuşma eşi işe yaramaz; onlar için ayrı bir genişletilmiş sözlük gerekir (açık konu).

Kişiye ve bağlama göre titreşim gücü (`AdaptiveHaptics.h`, v84 hissedilmez bileklik):
- `PerceptionStaircase`: 1 yukarı / 2 aşağı uyarlamalı merdiven (Levitt 1971). Kullanıcının titreşimi %70,7 olasılıkla hissettiği seviyeyi otururken bir kez bulur. En güçlü sürüş bile hissedilmezse `ceilingHit()` uyarır; `applyCalibration()` nöropati yedeğini açarak darbe süresini `1,5×` uzatır (`recommendedPulseScaleX100`) ve işitme destekli kulak tonu (`requiresAudioReinforcement`) ister.
- `AdaptiveTactonOutput`: `TactonOutput` sarmalayıcısıdır. Profil ölçeği (`setProfileScalePermille`) ve yazılı takton şiddetlerini kullanıcının `1,5 × eşik` tabanı ile tavan arasına eşler; yürürken 1,6 kata kadar güçlendirir. Sessiz saatlerde ortam taktonlarını susturur, normal taktonları tabana indirir. Bileklik takılı değilken yalnız acil taktonlar çalar. Güvenlik taktonları (`OffRoute`, `Stopped`, SOS, alarmlar, düşme, kopma) hiçbir durumda `900`'ün altına düşmez.
- `playAdaptive()` ve `playAdaptiveClock()`: bastırılan takton oynatıcıyı meşgul etmez; dokunsal saati takılı/sessiz bağlamıyla uyumlu çalar.
- Testler: [comfort_stack_test.cpp](../../tests/media/comfort_stack_test.cpp), [all_ages_assist_integration_test.cpp](../../tests/media/all_ages_assist_integration_test.cpp).

Sessiz dokunsal saat (`HapticClock.h`, 5 Aralık 2026): saati ses çıkarmadan titreşimle söyler (derste, toplantıda, gece).
- Kod: saat (12'lik) için uzun vuruş = 5 saat, kısa vuruş = 1 saat; duraklama; dakika (en yakın 5'e yuvarlanır) için uzun = 15 dakika, kısa = 5 dakika. Dakika vuruşu yoksa "tam saat". Örnek: 2:40 = kısa kısa | uzun uzun kısa kısa.
- Yaşa göre tempo önayarları: `ClockTiming::standard()`, `senior()` (yaşlı kullanıcılar için geniş aralıklı ve güçlü), `child()` (daha hafif şiddet) ve `fast()` (uzman, <4,5 sn).
- Grup başına en çok 5, toplam en çok 10 vuruş; standart/hızlı kipte 6 saniyeden kısa. Uzun/kısa süre oranı ≥3,3:1.
- `StepSequencePlayer`: değişken uzunluklu vuruş dizisini `TactonOutput` üzerinde çalar; bitince, `stop()`'ta ve 100 ms'den uzun yoklama boşluğunda motoru kapatır.
- Test: [daily_assist_test.cpp](../../tests/media/daily_assist_test.cpp) günün 1.440 dakikasının hepsini kodlayıp geri çözer.

### Taptic tıkları (`TapticEffects.h`, 7 Aralık 2026)

Apple Taptic Engine gibi keskin bir "tık" için iki şey gerekir: hareket eden kütlenin hızla kalkması ve hızla durması. Tek motorlu bileklikte iki tür titreşim vardır:
- **Takton (seviye):** çalışma zamanı her ~10 ms'de bir sürüş düzeyi gönderir (`setDrive`). Ritim taşır: sol, sağ, alarm, saat, yön kodu.
- **Tık (`Tap`):** tek, kısa, biçimli bir geçici titreşim. Biçimini ve süresini sürücü yonga verir; 10 ms döngü yalnız başlatır. Beş tür: `Tick` (en hafif, kadran tıkı), `Click`, `StrongClick`, `DoubleClick`, `Bump` (yumuşak).

DRV2605L'de her tık bir ROM etkisidir (TI SLOS854D §12.1.2 listesindeki adlarla): `Tick` = 24 "Sharp Tick", `Click` = 21 "Medium Click", `StrongClick` = 17 "Strong Click", `DoubleClick` = 27 "Short Double Click Strong" (LRA) / 10 "Double Click" (ERM: kısa çift durmayan motorda birleşir), `Bump` = 7 "Soft Bump". Her ailenin %100/80/60 (/30) türevleri vardır; `drv2605lEffectAt()` kullanıcının düzeyini karşılayan en zayıf türevi seçer, böylece kalibrasyonu bozmadan tıklar da kişiye göre güç alır.

Neden LRA + kapalı çevrim + fren: 10 mm'lik para ERM (310-103 sınıfı) 40 ms gecikme ve 87 ms yükselme ile kalkar, kendi hâlinde 115 ms'de durur. Böyle bir motorla 10 ms döngüden çizilen kısa darbe keskin olamaz. LRA tek frekansta (VG0832012: 235 Hz) çınlayan bir yaydır; DRV2605L geri-EMF'den rezonansı izler, ilk çevrimlerde aşırı sürüşle kaldırır ve ters fazla frenler. Ayrıntı ve kaynaklar: [poc-lra-taptic](../../hardware/v10/research/poc-lra-taptic/README.md).

Sürücüsüz yol (v82: BC337 + PWM, fren yok) için `fallbackPulse()` tıkları tam güçte kısa darbelere çevirir: `Tick` 20 ms, `Click` 30 ms, `StrongClick` 50 ms, `DoubleClick` 2 × 30 ms (90 ms arayla, toplam 150 ms), `Bump` 80 ms / %70. Her darbe ≤ 100 ms'dir, yani hiçbir zaman uzun vuruş sanılmaz. Fren olmadığı için bu yol keskin değildir; yalnız anlamı (hafif / sıkı / güçlü / çift / yumuşak) korur.

DRV2605L yazmaçları da burada, aktüatörün veri sayfasından hesaplanır (`drv2605l::setupFor`): LRA için `RATED_VOLTAGE` (SLOS854D denklem 5: Vrms, rezonans ve örnekleme süresinden), `OD_CLAMP` (denklem 9), `DRIVE_TIME` (yarım periyot); ERM için açık çevrim tam ölçeği (3 V → 136). TI'nin kendi örneği (SLOA189 Tablo 6: 2 Vrms, 175 Hz → `0x53`) testte birebir tutar.

### Sessiz yön kodu (`DirectionCode.h`, 7 Aralık 2026)

Saat yönü ("saat 3 yönünde") konuşmadan, yalnız titreşimle verilir (toplu taşıma, ders). Kod iki parçadır:
1. **Yön işareti** `. — — .` (kısa, uzun, uzun, kısa; 90 ms arayla): "şimdi bir YÖN geliyor".
2. Saatin grup arası (standart 900 ms), sonra **saat grubu**: dokunsal saatin saat grubunun aynısı (uzun = 5, kısa = 1). Saati titreşimle okuyan kullanıcı yeni bir sayı kodu öğrenmez.

Neden bu işaret:
- **Saat okumasının başı olamaz.** Saatte bir grubun içinde uzunlar hep kısalardan önce gelir (7 = uzun kısa kısa). İşarette ise kısanın hemen ardından uzun gelir. Kullanıcının kuralı tek cümledir: *kısa, hemen ardından uzun geldiyse saat değil, yöndür.* `isClockTime()` bu dilbilgisini denetler. `HapticClock.h`'deki `decodeTime()` bilerek hoşgörülüdür; yön 3'ü "12:15" diye okur, bu yüzden test sıkı denetimi kullanır.
- **Hiçbir tactona benzemez.** Algı modeline göre işaret, her yaş önayarında her tactondan ≥ 1,5 sağlam ipucu uzaktır. En yakınları Vardın (`. — .`) ve `— — —` alarm ailesidir. Daha kısa işaret bu payı tutturamıyor: saat dilbilgisini bozan 1–3 vuruşluk ritimlerin en iyisi 1,25 ipucunda kalıyor (test hepsini tarar; `. . .` gibi geçerli bir saat grubu zaten bir sayı okunur).
- İşaretin kısası sözlüğün kısasıdır (70 ms), uzunu saatin uzunudur. Böylece iki dilbilgisinde de açıkça kısa ya da uzundur.

`clockFromAzimuth(derece)`: saat yönünde artı açıyı saate çevirir (0° → 12, +90° sağ → 3, −90° → 9, ±180° → 6). Her açı sarılır. Dilimler 30°'dir ve saatlere ortalanır (`[h·30 − 15°, h·30 + 15°)`). Sonlu olmayan açı 0 verir; `encodeDirection(0)` boş desendir.

Standart tempoda (`ClockTiming::standard()`: uzun 420 ms, kısa 120 ms) bütün yönler:

| Saat | Titreşim | Süre |
|---|---|---|
| 1 | `. — — .` · `.` | 2,27 sn |
| 2 | `. — — .` · `. .` | 2,59 sn |
| 3 | `. — — .` · `. . .` | 2,91 sn |
| 4 | `. — — .` · `. . . .` | 3,23 sn |
| 5 | `. — — .` · `—` | 2,57 sn |
| 6 | `. — — .` · `— .` | 2,89 sn |
| 7 | `. — — .` · `— . .` | 3,21 sn |
| 8 | `. — — .` · `— . . .` | 3,53 sn |
| 9 | `. — — .` · `— . . . .` | 3,85 sn |
| 10 | `. — — .` · `— —` | 3,19 sn |
| 11 | `. — — .` · `— — .` | 3,51 sn |
| 12 | `. — — .` · `— — . .` | 3,83 sn |

En uzun kod (saat 9): standart 3,85 sn, hızlı 3,05 sn, çocuk 3,92 sn, yaşlı 4,63 sn. En çok 9 adım, `ClockPattern::kMaxSteps` (10) değişmedi. Kod `StepSequencePlayer` ile saat gibi çalınır (`playAdaptiveClock`).

Test: [taptic_direction_test.cpp](../../tests/media/taptic_direction_test.cpp).
- 12 saatin hepsi, 4 tempo önayarının hepsinde gidip geri döner.
- Hiçbir yön kodu saat sayılmaz. Günün 1.440 dakikasının hiçbiri yön sayılmaz.
- İşaret ve bütün kodlar hiçbir tactonla karışmaz.
- Süre sınırları: standart ve çocuk ≤ 4 sn, hızlı ≤ 3,5 sn, yaşlı ≤ 5 sn.
- Tık eşlemesi, yedek darbe sınırları ve yazmaç değerleri elle hesaplanmış veri sayfası örnekleriyle karşılaştırılır.

### Ses tanıma: "ses duydum" ve sessiz ses kodu (`SoundCode.h`, 7 Aralık 2026)

Bilgi sesleri (kapı zili, kapı tıklatma, bebek, öksürük, bip, çaydanlık, akan su, köpek, kedi; [SES_TANIMA.md](../../docs/architecture/SES_TANIMA.md) §3) iki biçimde bildirilir:
- **Sessiz kip kapalı:** `SoundHeard` titreşimi, ardından sesin adı söylenir ("Kapı tıklatılıyor.").
- **Sessiz kip ve sağırkör kullanıcı:** **ses kodu** = ses işareti, saatin grup arası, sesin numarası. `SoundHeard` ayrıca çalınmaz; işaret onun aynısıdır.

Güvenlik sesleri (duman, siren, korna, cam) numara almaz; alarm tactonlarıyla kalır.

**`SoundHeard` = ses işareti `. . . —`.** Üç hızlı kısa, sonra bir uzun: 70 ms kısa, 90 ms ara, 420 ms uzun, şiddet 700 (orta). Toplam 0,9 sn. "Ta-ta-ta-taaam" (Beşinci Senfoni'nin başı; Mors'ta V). Standart tempodaki kod işaretinin adım adım aynısıdır; diğer tempolarda uzunu saatin uzunudur.

Neden bu desen:
- **Her tactondan ≥ 1,5 sağlam ipucu uzak** (`mustStandAlone`; bağlam ve sınıf muafiyeti yok). En yakınları 1,5 ipucuyla Rotadan çıktın (`— . .`), Vardın (`. — .`), cam (`. . . . .`) ve parça yok (`. . — —`). Yön işaretinden (`. — — .`) 3 ipucu uzak: dört vuruşun üçü farklı.
- **Saat okumasının başı olamaz.** Kısadan hemen sonra uzun gelir; saatte bir grubun içinde uzunlar hep önce gelir.
- **Alarm gibi hissettirmez.** Hafif kısalarla başlar ve güçlü değildir; alarm ailesi güçlü `— — —` ile başlar. Kesilebilir ve `Normal` sınıftadır (`AdaptiveHaptics.h`): sessiz kipte düşürülmez, en düşük güvenilir şiddette çalar.
- **Başka seçenek yok denecek kadar az.** Saat dilbilgisini bozan 4 vuruşlu ritimlerden (3 tempo, 3 şiddet) kuralı tutturan yalnız iki ritim var. Diğeri `— — . —` ağır tempodadır: 2,2 sn sürer ve alarm gibi iki uzunla başlar. 1–3 vuruşlu hiçbir ritim kuralı tutturamaz (yön kodu testi). Test uygun ritimleri listeler.
- **Camla ilk üç vuruşu aynıdır.** Ayrım 4. vuruştadır: 420 ms uzun ile 70 ms kısa (6:1). Şiddet de farklıdır: cam her zaman ≥ 900, `SoundHeard` normal. Sessiz kipte işaretin ardından mutlaka bir numara gelir, camın ardından gelmez. Bu çift kullanıcı denemesinde ayrıca ölçülmelidir.

**Numaralar.** Numara, saatin saat grubuyla verilir (uzun = 5, kısa = 1). Saati ve yönü titreşimle okuyan kullanıcı yeni bir sayı kodu öğrenmez. Uzunların sayısı (0, 1 ya da 2; sağlam ipucu) sesin türünü söyler, kısalar hangi ses olduğunu. Bir kısa yanlış sayılsa bile tür doğru kalır. Süreler: işaret + ara + numara, saniye.

| No | Ses | Numara | Standart | Hızlı | Çocuk | Yaşlı |
|---|---|---|---|---|---|---|
| 1 | Kapı zili | `.` | 1,92 | 1,60 | 1,95 | 2,20 |
| 2 | Kapı tıklatma | `. .` | 2,24 | 1,84 | 2,29 | 2,62 |
| 3 | Bebek ağlaması | `. . .` | 2,56 | 2,09 | 2,63 | 3,04 |
| 4 | Öksürük | `. . . .` | 2,88 | 2,33 | 2,97 | 3,46 |
| 5 | Bip / çalar saat / cihaz | `—` | 2,22 | 1,82 | 2,23 | 2,54 |
| 6 | Çaydanlık | `— .` | 2,54 | 2,07 | 2,57 | 2,96 |
| 7 | Akan su | `— . .` | 2,86 | 2,31 | 2,91 | 3,38 |
| 10 | Köpek | `— —` | 2,84 | 2,29 | 2,85 | 3,30 |
| 11 | Kedi | `— — .` | 3,16 | 2,54 | 3,19 | 3,72 |
| 8, 9, 12 | boş | | | | | |

İşaretin tek başına süresi: standart 0,90, hızlı 0,80, çocuk 0,88, yaşlı 0,96 sn.

Sıranın gerekçesi:
- **Tür, uzun sayısındadır.** Uzunsuz kod kapı ve insan sesidir (1–4), bir uzunla başlayan cihaz ve sudur (5–7), iki uzunla başlayan hayvandır (10–11).
- **En kısa kod, varsayılan açık ve cevap isteyen seslere gider.** Kapıda biri olduğunda zil bir kısa, tıklatma iki kısadır. 1 ile 2 karışırsa anlam aynı kalır: kapı.
- **Bebek ağlaması 3'tür.** Kapıdan sonra en acil sestir. Öksürükle (4) karışırsa yine "insan sesi"dir.
- **Bip 5'tir, yani tek uzun.** En sık duyulan cihaz sesidir: çalar saat, mikrodalga, çamaşır makinesi.
- **Hiçbir grup 4 vuruşu geçmez.** 9 (`— . . . .`) boştur.
- **8, 9 ve 12 boş bırakıldı.** Yeni sesler (öğretilen ses, bağırma) bunlara gelir; öğrenilmiş numaralar değişmez.

Süre sınırları (test):
- Atanmış seslerde standart ve çocuk ≤ 3,2 sn, hızlı ≤ 2,6 sn, yaşlı ≤ 3,8 sn.
- Boş numaralar dahil her kod, yön kodunun sınırları içindedir (standart ve çocuk ≤ 4, hızlı ≤ 3,5, yaşlı ≤ 5 sn) ve aynı tempodaki en uzun yön kodundan kısadır.
- Atanmış kodlar en çok 8 adımdır, boş 9 numarası 9 adım. `ClockPattern::kMaxSteps` (10) değişmedi.

API (`SoundCode.h`): `soundCodeNumber(soundAlertDeğeri)` → 1–12, güvenlik ve bilinmeyen için 0; `soundAlertOfCode(no)`; `encodeSoundMarker(t)`; `encodeSoundCode(no, t)`; `decodeSoundCode(desen, t)`. Haptik katmanı `firmware/sensors`'a bağlanmasın diye `SoundAlert` değerleri sayı olarak yazılıdır; test onları enum'la karşılaştırır.

**Kapı zili (karar).** Bileklikteki tanımada kapı zili de bir bilgi sesidir: `SoundHeard` + ad, sessiz kipte kod 1.
- Bugünkü `AlertDoorbell` bir bildirimdir (`—  —`). Konuşmasız anlamı yoktur: okunamadı, şarj dolu ve saatin "10"u ile aynı ritimdedir.
- `AlertDoorbell` `Ambient` sınıfındadır; bu yüzden sessiz kipte hiç çalmaz. Bugün sessiz kipte kapı zili ne söylenir ne hissedilir.
- `AlertDoorbell` silinmez. Telefonun BLE komutu 14 (`BleAssistProtocol.h`), nRF52 bilekliği ve Android onu kullanır; o yolda konuşmayı telefon yapar.
- Gereken tek satır `firmware/sensors/SoundAlertDetector.h`'dedir (`soundAlertTacton`, değişikliği dosyanın sahibi yapar): `case SoundAlert::Doorbell:` artık `TactonId::SoundHeard` döndürür. Değişiklik gelene kadar test iki eşlemeyi de kabul eder ve bekleyen değişikliği yazdırır.

**Tık mı, titreşim mi?** Ne `SoundHeard` ne kod Taptic tıkıyla (`Tap`) çalınır. Tık tek ve ≤ 100 ms'dir; işaretin uzunu ve numaranın uzunları tıkla verilemez. Numaranın kısaları da saatteki gibi seviye darbesi kalır; saat, yön ve ses kodu aynı hissettirir. Çalışma zamanının `tapFor()` listesine eklenmez.

#### Kaç desen ezberleniyor? (karar)

Önceki sayım 8'di: 5 çekirdek yön, alarm ailesi, cam ve parça yok. Yön işareti bu sayıma girmemişti. Dürüst sayım artık **10**'dur: yön işareti ve ses işareti eklendi.

Araştırmanın ≈5–8 sınırı, kullanıcının o anda aralarından seçtiği kümeye aittir. Mutlak tanımada doğruluk seçenek sayısıyla düşer (Miller 1956; Brown, Brewster & Purchase, WHC 2005: 3 ritim %93, 3 × 3 ritim-pürüz tactonu %71). Model bağlam ayrımında (`contextsOf`) zaten bu fikri kullanır. Bu yüzden desenler, karşılaşılabildikleri duruma göre sayılır (`TactonPerception.h`: `StandAlone`, `situationsOf`, `standAloneCountIn`):

| Durum | Desenler | Sayı |
|---|---|---|
| Yol tarifi | Sol, Sağ, Dur, Vardın, Rotadan çıktın, alarm ailesi, cam, ses işareti | 8 |
| Tarama cevabı | Dur, alarm ailesi, cam, parça yok, yön işareti | 5 |
| Diğer (ev, okuma, bekleme) | Dur, alarm ailesi, cam, ses işareti | 4 |

- **Hiçbir durum 8'i geçmez** (`static_assert` ve test). Yol tarifi sınırdadır; oraya yeni bir tek başına desen eklenemez.
- **Toplam 10 bir mandaldır.** Yeni bir desen bir karardır; test ve bu belge birlikte değişir. Konuşmasız tanınması gereken her tacton listede olmak zorundadır, yoksa test kırılır.
- **İki kod işareti aynı durumda bulunmaz.** Kullanıcının kendi taramasından sonra gelen kod yöndür, başka zaman gelen kod sestir. Yine de işaretler 3 ipucu farklıdır.
- **Kodlar tek bir dilbilgisi paylaşır** (birleşik tactonlar; Brewster & Brown, AUIC 2004): "kısadan hemen sonra uzun geldiyse saat değil, koddur; aradan sonra saatin sayısı gelir". Numara kısmı yeni bir şey öğretmez.
- **Koşul, çalışma zamanının kuralıdır.** Bilgi sesleri tarama, yön kodu ve gösterge sürerken bekletilir (SES_TANIMA §5.2). Tarama yürürken değil, dururken yapılır.

İncelenip seçilmeyenler:
- **Bir deseni çıkarmak:** Aday olarak parça yok ya da cam düşünüldü. Biri tarama cevabı, öteki güvenlik için gerekli; çıkarılmadı.
- **Tek bir ortak "kod geliyor" işareti:** Yön ve ses aynı işareti kullanır, ayrımı bağlam yapardı. Taramadan hemen sonra gelen bir ses kodu yön sanılabilirdi; seçilmedi.
- **Daha uzun ses işareti `. . . — —`:** Her tactona 2 ipucu uzak olurdu, ama her bildirimi 0,5 sn uzatır. Seçilmedi.

Test: [sound_code_test.cpp](../../tests/media/sound_code_test.cpp), [tacton_perception_test.cpp](../../tests/media/tacton_perception_test.cpp).
- 12 numaranın hepsi, 4 tempo önayarının hepsinde gidip geri döner.
- Hiçbir ses kodu saat ya da yön okunmaz. 12 yön kodunun ve günün 1.440 dakikasının hiçbiri ses kodu okunmaz.
- Numara grubu, saatin saat grubunun adım adım aynısıdır. `SoundHeard`, standart işaretin adım adım aynısıdır.
- İşaret her tempoda her tactondan ≥ 1,5, yön işaretinden 3 ipucu uzaktır.
- Model tek grup okur: tempo ortalama aradır ve grup arası bu ortalamada kaybolur. Bu yüzden kodun bütünü tactonlardan yalnız ≥ 1 ipucu uzak olmak zorundadır (hızlı tempoda kod 1 ile cam: 1 ipucu). Ayrıca her kodda, hiçbir tactonda bulunmayan bir ara vardır: en uzun tacton arasının (300 ms) en az 2 katı.
- Süre sınırları ve adım oynatıcıda çalma da denenir.

### Sınırlar

- Hiçbiri donanımda ya da kullanıcıyla denenmedi. LRA, DRV2605L kalibrasyonu, ROM tıklarının gerçek süreleri, yedek darbelerin ERM'de hissedilip hissedilmediği ölçülmedi.
- Algı modeli bir tasarım denetimidir, tanıma oranı değildir. `AlertGlass`, `ScanNothing` ve yön kodunun konuşmasız tanınması kullanıcı denemesinde ölçülmelidir: hedef ≥ %95, 15 dk eğitimle, oturarak ve yürürken, ayrıca gürültülü toplu taşımada.
- Yön kodunu tanımak, dokunsal saati bilmeye dayanır. Saati hiç kullanmamış kullanıcı için kısa bir öğretim gerekir.
- Ses işareti ve ses kodu kullanıcıyla denenmedi. Hedef: 15 dk eğitimden sonra işaretin ve 9 numaranın konuşmasız tanınması ≥ %95; oturarak, yürürken ve gürültüde. Özellikle ölçülmesi gereken çiftler: cam ↔ ses işareti (ilk üç vuruş aynı) ve 3 ↔ 4 kısa (bebek ↔ öksürük).
- Sessiz saatlerde bilgi sesleri en düşük güvenilir şiddette çalar. Uyuyan bir anne-babayı bebek ağlamasında uyandırıp uyandırmadığı ölçülmedi.
- Saat yönü kolun başlangıç yönüne göredir (taramanın ilk karesi = saat 12). Jiroskop kayması ve kolun dönmesi yönü bozabilir.
