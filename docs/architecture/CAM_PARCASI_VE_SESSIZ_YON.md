# Cam kırılması, kırık parça bulma ve sessiz yön titreşimleri — tasarım

7 Aralık 2026. Durum: **geliştiriliyor**; host testleri ve benzetim geçti, donanımda ve insanla denenmedi (§5).

## 1. Amaç

Kullanıcı isteği (7 Ara 2026):
- Yerde cam kırılınca bileklik kullanıcıyı uyarır.
- Kırık parçaların nerede olduğunu söyler.
- Titreşim Apple Taptic Engine gibi keskin ve hassas olur.
- Titreşim, sessiz bilgi kanalıdır: toplu taşıma gibi konuşmanın uygun olmadığı yerlerde yön de titreşimle verilir.

Sınırlar:
- Bileklik hiçbir zaman "yer temiz" ya da "güvenli" demez. Saydam parçalar kameradan kaçabilir.
- Ses kaydedilmez, gönderilmez. Kırılma sesi bileklikte algılanır (`SoundAlertDetector`).
- Görüntüler yalnız kişinin kendi sunucusundaki yerel modele (Gemma) gider. Bulut yolu 11 Aralık 2026'da silindi; `X-Cloud-Consent` başlığı eski kurulumlarla uyum için kalır, yerel modelde aranmaz.
- TÜBİTAK 2204-A raporunun araştırma sorusu değişmez; raporda yalnız "geliştiriliyor, sonra güncellenecek" notu bulunur.

## 2. Parçalar ve yaklaşımlar

| Parça | Seçilen yol | Neden diğerleri değil |
|---|---|---|
| Kırılmayı duymak | Bileklikteki çevre sesi dinleyicisine 5. ses: `SoundAlert::GlassBreak`. Darbe + geniş bantlı yüksek frekans + çok sayıda kısa tıkırtı + sönüm birlikte aranır. ESC-50'nin gerçek kayıtlarıyla ayarlanır ve ayrı bir test dilimiyle ölçülür. | Tek mikrofon sesin yönünü bulamaz. Sunucuya ses göndermek gizlilik kuralına aykırı. |
| Parçaları bulmak | **Kol feneri taraması:** kullanıcı kolunu yere doğru tutup yavaşça bir yandan öbür yana çevirir. Bileklik kol durdukça en çok 3 kare çeker ve her karenin kamera duruşunu (ivmeölçer + jiroskop) kaydeder. Kareler tek istekle `/v1/glass`'a gider. Görüntü modeli parçaları kutu olarak işaretler. Sunucu kutuyu duruşla zemine izdüşürür ve saat yönü ile adım cinsinden uzaklık bulur. | Tek mikrofonla yön yok. Cihazda saydam parça tanıyacak model yok. Tek kare dar kalıyor (≈54°). |
| Taptic hissi | **LRA + DRV2605L kapalı çevrim:** rezonans izleme, otomatik aşırı sürüş ve aktif fren. Kısa "tık"lar sürücünün ROM etkileriyle çalınır (`Tap`), zamanlamayı yonga tutar. Uzun vuruşlar gerçek zamanlı oynatmayla (RTP) verilir. ERM'li yapılarda aynı yol ERM kütüphanesiyle çalışır. v82'nin BC337'li ERM'inde fren yoktur; tık kısa darbeye düşer. | ERM yavaş kalkar ve yavaş durur; 10 ms döngüyle çizilen kısa darbe keskin olamaz. |
| Sessiz yön | (1) **Yön kodu:** saat yönü, dokunsal saatin saat dilbilgisiyle (uzun = 5, kısa = 1) ve onu saatten ayıran bir başlangıç işaretiyle çalınır. (2) **Dokunsal işaretçi:** kullanıcı kolunu çevirdikçe her saat diliminde hafif bir tık (kadran gibi) duyar; hedef yöne gelince güçlü tık, hedef yakınsa çift tık. | Tek motorla uzamsal yön verilemez. Çok motorlu kayış yeni pin ve kasa ister. |
| Ajan cevabındaki yön | Sunucu, kamera turu cevabındaki ilk "saat N yönünde" ifadesini `dir=N` eylemi olarak da gönderir. Bileklik konuşmadan sonra yön kodunu titreştirir. | Konuşma toplu taşımada duyulmayabilir. |

## 3. Kullanım akışı

1. **Uyarı.** Mikrofonlu PoC'de "alarm dinle" açıksa kırılma sesi `AlertGlass` titreşimini çalar. Bu titreşim konuşmasız da tanınacak biçimdedir. Sessiz kipte değilse "Dikkat! Cam kırılma sesi duydum…" de söylenir.
2. **Arama teklifi.** Uyarıdan sonraki 60 s içinde kısa READ basışı normal okuma yerine cam taramasını başlatır. Tarama şu yollarla da başlar:
   - Ajana "cam ara" ya da "kırık parça var mı" demek (`glass` eylemi).
   - Mikrofonsuz kartta menüdeki "Yerde kırık cam var mı" seçeneği.
3. **Tarama.** Sessiz kipte değilse "Kolunu yere doğru tut, yavaşça bir yandan öbür yana çevir." söylenir. Kol ≥ 0,4 s sabit kalıp önceki karelerden ≥ 35° uzaklaşınca kare çekilir ve `ScanCaptured` tıkı çalar. Tarama 3 karede ya da 12 s'de biter (en az 1 kare). İlk karenin yatay yönü "saat 12"dir.
4. **Sonuç.**
   - Parça bulunduysa: sessiz kip kapalıysa konuşma çalar. Ardından en yakın kümenin yönü yön koduyla titreşir. Sonra dokunsal işaretçi 20 s çalışır; STOP bitirir.
   - Parça görülmediyse: `ScanNothing` çalar. Sessiz kip kapalıysa "Bu taramada kırık parça göremedim. Saydam parçaları kaçırabilirim…" söylenir.
   - Hata, karanlık ya da model kapalıysa: `ReadFailed` titreşimi ve açıklama.

## 4. Arayüzler

### 4.1 C++ (host'ta test edilir)

| Dosya | Sahip | Ne |
|---|---|---|
| `firmware/sensors/SoundAlertDetector.h` | ses | `SoundAlert::GlassBreak` (enum'un sonuna), Türkçe mesaj, `AlertGlass` eşlemesi |
| `firmware/haptics/TactonHaptic.h`, `TactonPerception.h` | titreşim | `AlertGlass`, `ScanCaptured`, `ScanNothing` desenleri. `AlertGlass` ve `ScanNothing` konuşmasız tanınmalı (alarm ailesi dahil herkesten ayrışır). |
| `firmware/haptics/TapticEffects.h` | titreşim | `enum class Tap` (ortak), DRV2605L kütüphane eşlemesi, yedek darbe |
| `firmware/haptics/DirectionCode.h` | titreşim | `encodeDirection(hour 1..12, ClockTiming)` → `ClockPattern`; `clockFromAzimuth(deg)`; kod çözücü (test) |
| `firmware/sensors/AttitudeFilter.h` | duruş | Jiroskop + ivmeölçer (Mahony, manyetometresiz), durağanken jiroskop sapması öğrenme, `bodyToWorld()`, `azimuthDeg(axis)`, `elevationDeg(axis)`, `zeroHeading(axis)` |
| `firmware/sensors/CameraMount.h` | duruş | Tambur açısında kamera → gövde döndürmesi (kamera: x sağ, y aşağı, z optik eksen) |
| `firmware/haptics/HapticPointer.h` | duruş | Hedef listesi + o anki kol azimutu → `Tap` (kadran tıkı, hedef tıkı, yakın hedef çift tıkı) |
| `firmware/poc/AgentLink.h` | entegrasyon | `glass`, `dir` eylemleri; `X-Glass-Targets` ayrıştırma; `X-Glass-Pose` / `X-Glass-Camera` biçimleme |
| `firmware/poc/PocRuntime.h` | entegrasyon | Tarama durumu, işaretçi kipi, uyarıdan sonra arama teklifi, `dir` eylemi |

Dünya ekseni: X = taramanın başındaki ileri yön, Y = sol, Z = yukarı. Azimut saat yönünde artıdır: sağ = +90°, `az = atan2(-Y, X)`. Saat: `round(az / 30)`; 0 → 12.

### 4.2 HTTP: `POST /v1/glass`

İstek (ortak başlıklar §4 TELEFONSUZ_AJAN.md):
- `Content-Type: image/jpeg`. Gövde, 1–3 JPEG'in arka arkaya eklenmiş hâlidir; toplam ≤ 600 KB.
- `X-Glass-Frames: <bayt>,<bayt>,…`: her karenin uzunluğu. Toplamı `Content-Length` olmalı ve her kare `FFD8` ile başlamalı.
- `X-Glass-Pose: <r00,r01,…,r22>;…`: kare başına kameradan dünyaya 3×3 döndürme, satır sırasıyla, 4 ondalık.
- `X-Glass-Camera: hfov=<derece>,vfov=<derece>,h=<cm>`: görüş açıları ve kameranın yerden yüksekliği.

Cevap `200 audio/mpeg`. Model hatası 5xx üretmez. Başlıklar:
- `X-Glass-Status: found|none|no_floor|dark|no_consent|unavailable`
- `X-Glass-Targets: <az>:<cm>:<s|l>;…`: en çok 4 hedef, en yakın önce. `az` tam sayı −180…180; `cm` 0–999, 0 = bilinmiyor.

`Accept: application/json` gönderilirse JSON döner.

### 4.3 Ajan eylemleri (§5'e ek)

| Ad | Değer | Tür | Bileklikte |
|---|---|---|---|
| `glass` | — | akış | Cam taraması (§3) |
| `dir` | `1`–`12` | akış | Konuşmadan sonra saat yönünü yön koduyla titreştir |

`/v1/agent/look` cevabı yalnız `dir` içeren bir `X-Agent-Actions` başlığı taşıyabilir.

## 5. Durum ve ölçülenler (7 Aralık 2026)

Hepsi host testleri, benzetim ve hazır veri kümesiyle elde edildi. Donanımda, bilekte ve insanla hiçbiri denenmedi.

| Parça | Yapılan | Ölçülen | Ayrıntı |
|---|---|---|---|
| Kırılma sesi | `SoundAlert::GlassBreak`. Birinci fark enerjisi, 1 ms blok enerjileri, LPC tonallık ölçüleri, zarf kapıları ve 11 öznitelikli doğrusal puan kullanır. Ek maliyet ≈0,06–0,08 ms/kare (derlenmiş koddan tahmin). | ESC-50'nin ayrılmış dilimlerinde (4–5) **4/16 kırılma bulundu** (%95 GA %10–49). 784 başka seste 1 yanlış alarm (`train`, 0,92/sa). Gürültüde çok düşer: motor gürültüsü 10 dB SNR'de 3/64. Ayar dilimlerinde (1–3) 12/24. | [sensors README](../../firmware/sensors/README.md), `scripts/tests/eval_glass_break.py` |
| Taptic | DRV2605L için `Tap` → ROM etkisi (keskin tık, tık, güçlü tık, çift tık, yumuşak vuruş). LRA kapalı çevrim ve otomatik kalibrasyon (`REHBER_POC_HAPTIC_LRA`, varsayılan 0). Yazmaç değerleri veri sayfası formüllerinden hesaplanıp test edilir. Tek vuruşlu onaylar ve işaretçinin tıkları `Tap` olarak çalar. | Seçilen LRA: Vybronics VG0832012 (Ø8 × 3,2 mm, 235 Hz, 1,8 Vrms). v85 kasasındaki ERM yerine 1 mm kaydırılarak sığar; dikey pay yalnız 0,05–0,15 mm, kumpasla ölçülmeli. | [poc-lra-taptic](../../hardware/v10/research/poc-lra-taptic/README.md), [haptics README](../../firmware/haptics/README.md) |
| Titreşim sözlüğü | `AlertGlass` = `. . . . .`, `ScanCaptured` = tek 40 ms vuruş, `ScanNothing` = `. . — —` (yavaş). `AlertGlass` ve `ScanNothing` alarm ailesi dahil her tactondan en az 1,5 sağlam ipucu uzakta. | Algısal modelde 0 karışan çift. Konuşmasız tanınması gereken desen sayısı 8, araştırmanın üst sınırında. | `tacton_perception_test` |
| Yön kodu | İşaret `. — — .`, grup arası, sonra dokunsal saatin saat grubu (uzun = 5, kısa = 1) | 12 yön × 4 tempo gidiş-dönüş çözülüyor. Hiçbir yön kodu saat gibi okunmuyor, hiçbir saat de yön gibi. En uzun kod (saat 9) standart tempoda 3,85 s. | `taptic_direction_test` |
| Duruş ve işaretçi | Mahony filtresi (manyetometresiz) ve durağanken jiroskop sapması öğrenme. Kamera bağlantı matrisi. Kadran tıklı `HapticPointer`. | Benzetimde 90° dönüşte yaw hatası ≤ 0,57°. 1,5 °/s sapmayla 20 s sonunda yön kayması ≤ 0,71°. Yürürken eğim hatası ≤ 2,2°. Gerçek sınır MPU6050'nin ±%3 ölçek hatası olabilir (90° dönüşte ≈3°). | `attitude_pointer_test` |
| Sunucu | `/v1/glass`: tek model çağrısı, bütün kareler (11 Aralık 2026'dan beri yerel Gemma, `OllamaGlassFinder`; tespit doğruluğu ölçülmedi). Kutular piksel olarak istenir, sunucuda normalleştirilir. Yere izdüşüm, kümeleme ve Türkçe konuşma. `glass` ve `dir` eylemleri. | Yalnız sahte istemciyle test edildi: 225 servis testi (`glass_test` 48). Görüntü modelinin gerçek parça bulma oranı, gecikmesi ve maliyeti ölçülmedi. | [services/ocr/README.md](../../services/ocr/README.md) |
| Cihaz | `PocRuntime`: uyarı ve 60 s teklif, tarama durumları, sonuç, yön kodu, işaretçi, `dir`, `Tap` yönlendirmesi; kol kare sırasında 6°'den çok dönerse kare yeniden çekilir. `AgentLink`: `glass`, `dir`, `X-Glass-*`. | `poc_runtime_test` 115 senaryo / 4.681 kontrol, `agent_link_test` 12 / 375, cihaz–sunucu uyum testi geçti. | [firmware/poc/README.md](../../firmware/poc/README.md) |
| Çizim (ESP32-CAM) | Jiroskop vektörü, SVGA tarama kareleri PSRAM'de (≤ 200 KiB/kare, ≤ 600 KiB toplam), `/v1/glass` isteği (kareler tek gövdede, kopyasız), look cevabındaki `X-Agent-Actions`, `Tap` → DRV2605L, LRA kalibrasyonu NVS'te (`hcal`). | Üç derleme uyarısız: v82 %64 program, IRAM 2.100 bayt boş; mikrofonlu %64, 700 bayt; mikrofonlu + LRA %64, 700 bayt. | [RehberPoc README](../../firmware/esp32/RehberPoc/README.md) |

## 6. Dürüstlük ve sınırlar

- **Kırılma sesi algılayıcısı zayıf.** Ayrılmış veride kırılmaların yalnız dörtte birini buldu. Bozuk para ya da çatal bıçak dökülmesi gibi sesleri cam sanabilir (sentetik denemede). Uyarı gelmemesi yerin temiz olduğu anlamına gelmez. Eşiği düşürmek (2,43 → 1,80) ayar verisinde duyarlılığı yaklaşık iki katına çıkardı ama yanlış alarmı 3–4 katına çıkardı. Bu ayar ayrılmış veride sınanmadı. Bir sonraki adım: bilek mikrofonuyla gerçek kayıtlar ve daha büyük bir veri kümesi (ör. FSD50K'nin "Glass" / "Shatter" sınıfları).
- Görüntü modelinin saydam parçaları bulma oranı ölçülmedi. Konuşma her zaman "kaçırabilirim" der.
- Uzaklık, kameranın yerden yüksekliği tahminine (profil başına sabit) ve duruşa dayanır. Yalnız "yaklaşık adım" olarak söylenir.
- Kameranın IMU'ya göre eksenleri, görüntü yönü, görüş açısı ve servo yönü `Config.h`'de tahmindir; masa testinde ölçülmeli. Yanlış eksen bütün yönleri kaydırır. Sağ bilekte kasa ters takılıyorsa kol ekseninin yönü de denetlenmeli.
- Tarama sırasında PSRAM'de ≈600 KiB kare tutulur. Çalışma anında kare boyutu değiştirmek, kamera yeniden açılışı ve ≈600 KB'lık TLS yüklemesinin 20 s bekleme içinde bitmesi ölçülmedi.
- Jiroskop sapması durağanken öğrenilir. İşaretçi 20 s ile sınırlıdır; daha uzun sürede yön kayar.
- LRA, DRV2605L kalibrasyonu, tık süreleri ve yön kodunun kullanıcıda tanınma oranı ölçülmedi (hedef ≥ %95).
