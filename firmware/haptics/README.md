# Haptik ortak kütüphanesi

ERM/LRA tek motor sürüşü ve görme engelli kullanıcılar için ritmik takton sözlüğü (`TactonHaptic.h`): anında `15 ms` tuş tepkisi (`KeyClick`), yön/okuma taktonları, ultra-yumuşak bekleme nabzı (`WorkingTick`, `220/1000`) ve aşama adımı (`WaitStageStep`), ışık bulucu darbesi (`LightFinderPing`), gözsüz şarj geri bildirimleri (`ChargeStarted`, `ChargePoorContact`, `ChargeFull`, `ChargeDisconnected`), çevre sesi uyarı taktonları (`AlarmSmoke`, `AlertSiren`, `AlertHorn`, `AlertDoorbell`) ile düşme (`FallWarning`) ve çocuk kayış kopma (`BreakawayAlert`) güvenlik taktonları. Yaşam güvenliği alarmları (`isSafetyAlarmTacton`) kesintisiz yön/şarj taktonlarını her zaman keser; `Stopped` her şeyi koşulsuz keser.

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
| Onay | Devam, tuş, okuma kabul, bekleme, ışık, şarjdan kalkma | tek kısa `.` | Anlamı zamanlamadan gelir |
| Bildirim | Dönüş öncesi, GPS zayıf, okunamadı, şarj, kapı zili | `—  —` yumuşak | Ardından her zaman konuşma ("20 metre sonra sola") |
| Alarm ailesi | Düşme, SOS, duman, siren, korna, kopma | `— — —` güçlü (+ değişkeler) | Ses/konuşmayla birlikte; sessiz kipte de çalar |

Sonuç: **55 → 0 karışan çift**. `TactonPerception.h` modeli ve [tacton_perception_test.cpp](../../tests/media/tacton_perception_test.cpp) her yeni tactonu bir bağlama ve sınıfa atanmaya, mevcutlarla karışmamaya zorlar. Model bir tasarım denetimidir; gerçek tanıma oranı kullanıcı denemesinde ölçülmelidir (hedef ≥ %95, 15 dk eğitimle). Sağırkör kullanıcılar için bildirimlerin konuşma eşi işe yaramaz; onlar için ayrı bir genişletilmiş sözlük gerekir (açık konu).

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
