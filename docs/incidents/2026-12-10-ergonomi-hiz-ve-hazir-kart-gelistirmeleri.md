# 2026-12-10 — Hissedilmez Ergonomi, En Hızlı Cevap, Bekleme Deneyimi ve Hazır Kart / Arayüz Geliştirmeleri

Tarih: 10 Aralık 2026 · Kapsam: Ergonomi (`v84-hissedilmez` ve PoC `v82`/`v85`), yazılım denetimi, soru-cevap hızı ve bekleme deneyimi, az ışık + her yaştan görme engelli günlük yaşam araçları, hazır ESP32-CAM (`RehberUsbRead`) + masa köprüsü (`usb_read_bridge.py`) + web arayüzü (`bridge_page.html`).

> **Denetim geçişi (10 Aralık 2026 gece, beşinci geçiş):** Bu belgenin ilk sürümündeki her iddia kodla satır satır karşılaştırıldı. Sayıların çoğu doğru çıktı; ama 2 iddia yanlış, birkaç düzeltme eksik ya da hatalıydı. OV3660'ta az ışık kazancı karanlığı artırıyordu, iptal edilen cevap yine karta gidiyordu, banknot tanıma fiyat etiketini para sanıyordu, beşik 14–16 g değil 24 g geliyor ve destek istiyor. Hepsi düzeltildi ve aşağıdaki bölümler güncel sonuçlarla yeniden yazıldı. Bulunan ve giderilen hataların listesi [§7](#7-denetim-geçişinde-bulunan-ve-giderilen-hatalar)'dedir.

---

## 1. Hissedilmez Bileklik Ergonomisi

Önceki `v84-hissedilmez` çalışması (4–6 Aralık 2026) yetişkin 45 bilekte (9 çevre × 5 kesit) beden eşleşmesiyle 45/45 kılcal kapanma sınırı (`≤ 4,3 kPa`, en kötü `4,27 kPa`), 16,1–17,1 g kütle, 35 mm önkol boyu, 77° serbest bilek ekstansiyonu (bir parmak kuralı) ve gömülü parlama-önleyici LED difüzörü sağlamıştı. Bu geçişte üç somut ergonomi boşluğu kapatıldı:

1. **İnce cilt (ileri yaş) ve soğuk temas — mikro-kaburgalı LSR cilt arayüzü (`wear_comfort_check.py` → `lsr_skin_interface`):**
   - Sert PC alt yüze `k_pad = 30 kPa/mm` eşdeğeri ince mikro-kaburgalı yumuşak LSR cilt arayüz pedi eklendiğinde (seri Winkler yay varsayımı):
     - Yetişkin 45 bilekte en kötü tepe basınç **`4,27 → 3,82 kPa`**, en kötü ortalama basınç **`2,69 kPa`** (2,70 kPa günlük hedefin altında).
     - İnce doku (ileri yaş, `25 kPa/mm`) normal `1,5 N` kayışta **`37/45` (4,95 kPa) → `45/45` (4,16 kPa)** düzeyine iner; kayış gevşetmeden sınır içinde kalır.
     - Çocuk 30 bilekte (yetişkin genişliğiyle) **`26/30` (5,35 kPa) → `29/30` (4,73 kPa)**.
     - **Soğuk temas:** Ped soğukluk açısından PC ile pratikte aynıdır. Yeni 25–30 Shore A ped için ayrı ısıl malzeme sabiti girilmedi; mevcut 40 Shore A LSR PPG zarı kaydı vekil alındı (efüzivite `513,8` / mat PC `536,7 W·s^0.5/(m²·K)`). İlk temas sıcaklığı farkı yalnız **≈0,12 °C**, yani algılanamaz (`lsr_skin_interface.thermal_first_contact`). Pedin kazancı basınçtadır; ilk sürümdeki "LSR daha sıcak hissedilir" ifadesi abartılıydı.
2. **Küçük çocuklar (115–140 mm bilek) için dar gövde kavram çalışması (`wear_comfort_check.py` → `narrow_child_chassis`):**
   - Mevcut `v84` 3XS/XXS gövdesinin cilde değen kirişi ≈42 mm'dir (3XS 41,81 / XXS 42,73 mm; dış kutu 52,08 mm). Bu yüzden 115 mm bilekte yanlardan taşar (`+0,4 mm`, yalnız 1/30 bilekte; kenar yüksekliği `11,2 mm` kadar). Mevcut `v84` için acil çözüm önkola `+25 mm` takma (`30/30` taşmasız, `4,26 kPa`) + `15–25 N` hızlı ayrılan (breakaway) çocuk kayışıdır.
   - Ayrı dar çocuk gövdesi kavramı (sentetik `36 mm` cilt kirişi × `31 mm` boy, `13,5 g`, `18 mm` kayış, 4 eğrilik `R 26/30/35/42 mm`) 115–140 mm tüm bileklerde **sıfır taşma** (`-2,5 mm`) verir. Dar temas alanı nedeniyle yetişkin `1,5 N` kayışta `21/30` (5,13 kPa) kalır; hafif çocuk gövdesine uygun `1,0 N` kayışta ise **`30/30` sınır içinde ve taşmasızdır**: en kötü tepe 3,73 kPa, en kötü ortalama 2,68 kPa, en düşük sallanma SF 13,3, en düşük dönme SF 18,8, PPG adası 30/30 temasta.
3. **Eldeki PoC kasası (`v82`/`v85`) için basılabilir kavisli önkol beşiği (`mechanical/v85-poc-ses/poc_ergo_cradle.scad` → `stl/poc85-ergo-cradle.stl`):**
   - 70 × 63 mm düz tabanlı PoC kutusunu değiştirmeden önkol sırtına oturtur (bilek çizgisinin 6–8 cm üstü). `r_arm = 46 mm`; 36–56 mm parametriktir, bu aralığın dışını SCAD'deki `assert` reddeder. Beşikte 3 sığ yarı-eliptik ter kanalı (≈0,40 mm derin, ≈2,7 mm geniş), orta 24 × 28 mm nefes penceresi, alçak teğet 23 mm örgü kayış yuvaları ve 0,35 mm geçme paylı kasa dudağı var. Yan pah yatayla ≈49°.
   - **Otomatik denetim** (`scripts/mechanical/check_poc_ergo_cradle.py --strict` → `cradle-check.json`):
     - **Ağ:** STL OpenSCAD'den yeniden üretilir; tek gövde, kapalı manifold, 0 açık/nonmanifold kenar, hacim `28,51 cm³`.
     - **Parametre uçları:** `r_arm` 36 ve 56 mm'de de tek gövde ve kapalı.
     - **Model ↔ CAD:** konfor modelinin cilt yüzü STL ile en çok 0,5 mm farklı (sınır 1 mm).
   - **Kütle ve baskı (PrusaSlicer 2.9.2, proje profili %25 gyroid):** **24,16 g**, 2 sa 13 dk. %20 gyroid'de 23,8 g. İlk sürümdeki "≈14–16 g" doğrulanamadı.
     - **Destek gerekir:** baskı yönünde 4,8 mm yükseklikte ≈3964 mm²'lik tavan kalıyor. Otomatik destekle uyarısız, 25,45 g.
   - **Analitik Winkler karşılaştırması** (`wear-comfort.json` → `poc_ergo_cradle`, önkol oranı 0,78, `1,5 N`). Model artık SCAD ölçülerinden türetiliyor: 64,5 mm alt kemer, yuvarlak köşeler, kanallar sığ oyuk olarak. Eski model 68,5 mm kemer ve tamamen kaldırılmış kanal şeritleri kullanıyordu.
     - **`195 mm` önkol:**
       - Temas oranı `%16,9 → %40,7`.
       - Tepe basınç **`5,96 → 2,81 kPa` (−%52,9)**.
       - Boşluk P95 `18,75 → 1,23 mm`.
       - Sallanma SF `0,23 → 0,35` (1,52×).
     - **`175 mm` önkol:**
       - Temas oranı `%18,1 → %32,4`.
       - Tepe basınç **`6,10 → 4,59 kPa` (−%24,8)**: hâlâ 4,3 kPa sınırının üstünde.
       - Boşluk P95 `16,57 → 3,25 mm`.
       - Sallanma SF `0,21 → 0,33` (1,57×).
     - **Sallanma çözülmedi:** katsayı iki önkolda da **1'in altında** (`rock_sf_below_1: true`). Beşik basıncı dağıtır ama 33 mm yüksek, ≈144 g kasanın devrilmesini durdurmaz.
4. **Belge eşitleme:** [mechanical/v84-hissedilmez/README.md](../../mechanical/v84-hissedilmez/README.md) güncel `check*.json` (7/7 bedende **9/9 parça** [`diffuser` dahil], **23/23 prob** `0,000 mm³` çakışma, güncel kütleler 16,1–17,1 g) ile eşitlendi; [mechanical/v85-poc-ses/README.md](../../mechanical/v85-poc-ses/README.md) beşik bölümü yukarıdaki sayılarla yeniden yazıldı.
5. **Sayılar artık sessizce kayamaz:** `wear_comfort_check.py --check`, kayıtlı `wear-comfort.json` dosyasını bellekte yeniden hesaplar ve birebir karşılaştırır (dosya yazmaz, ≈42 sn). `wear_comfort_oracle.py` (78 kontrol, SCAD sabitleri dahil) ile birlikte `scripts/check.sh` içinde koşar. `--help` artık çalışmayı başlatmıyor.

---

## 2. Yazılım Denetimi ve Bulunan Gerçek Hatalar

İlk geçişte 7 hata saptanıp giderildi. Denetim geçişi bunlardan 4'ünün eksik ya da hatalı kaldığını buldu; ikinci sütun son durumu gösterir.

| # | Hata | Son durum |
|---|---|---|
| 1 | **OV3660 sağ-sol ayna** ([RehberPoc/PocCamera.cpp](../../firmware/esp32/RehberPoc/PocCamera.cpp), [RehberPocKasaTest.ino](../../firmware/esp32/RehberPocKasaTest/RehberPocKasaTest.ino), [RehberGimbalTest.ino](../../firmware/esp32/RehberGimbalTest/RehberGimbalTest.ino)): `set_hmirror` yalnız `OV3660_PID` için. | Tamam. `RehberGimbalTest` sabit `1` yerine artık `REHBER_CAM_OV3660_HMIRROR` makrosunu kullanıyor. Gimbal yönü çift çevrilmiyor: `GimbalAim` görüntü sağını montajdan alıyor. |
| 2 | **`RehberPoc.ino` `CapturePlan` boşa düşüyordu**: düşük ışık artırımı uçtan uca bağlandı. | **Hatalıydı, düzeltildi.** OV3660 sürücüsü `set_gainceiling`'e ham 10 bitlik tavanı (×16) yazar; `GAINCEILING_16X` (= 3) orada 3/16× demektir. Ayrıca her çekimde `applyLowLight(false)` tavanı `GAINCEILING_4X` = 1/16×'e indiriyordu. İlk okumadan sonra kazanç çöküyordu. Ayar önizleme ve zemin taraması karelerine de sızıyordu. Şimdi [firmware/poc/SensorGain.h](../../firmware/poc/SensorGain.h) sensöre göre değer veriyor: OV3660'ta artırım 31× (`0x1F0`), geri dönüş açılışta okunan varsayılan (15,5×); OV2640'ta 16× / 8×. Artırım yalnız loş çekimde açılıyor, 3 kare oturma sonrası kare alınıyor ve çekimden hemen sonra geri alınıyor. `sensor_gain_test.cpp` 123 kontrol. |
| 3 | **Türkçe ünsüz yumuşaması** ([services/ocr/app.py](../../services/ocr/app.py)): `"Oda ışığı açık mı?"` için `isig\w*`. | Tamam, genişletildi. `light` kuralı ilk sırada olduğu için `"Bu ilaç ışığa duyarlı mı, son kullanma tarihi ne?"` oda ışığıyla cevaplanıyordu. Kesin SKT/doz/fiyat sözleri artık önce bakılıyor (`test_critical_intents_win_over_light_and_colour_words`). |
| 4 | **Görsel sorularda çift VLM çağrısı** ([usb_read_bridge.py](../../scripts/hardware/usb_read_bridge.py)): tek `ask()` + paralel CPU Tesseract. | Tamam, testli (`len(calls) == 1`). |
| 5 | **İş parçacığı güvenliği, canlı `luma`, `current_read` temizliği.** | **Eksikti, düzeltildi.** Seri yazma hata atarsa (kablo çekilirse) `current_read` ve `reads[id]` kalıyordu; `_read_once` artık tümüyle `try/finally` içinde (`test_a_pulled_cable_does_not_leave_the_read_behind`). |
| 6 | **`_call_voice` `slow`/`rate_wpm` iletimi** (`inspect.signature`). | Tamam, genişletildi: `**kwargs` alan sağlayıcılara da iletiliyor; `rate_wpm` testi eklendi. |
| 7 | **`nocam` durumunda `who` etkin kalıyordu** ([bridge_page.html](../../scripts/hardware/bridge_page.html)). | **Eksikti, düzeltildi.** Klavye kısayolları `disabled`'a bakmıyordu (K, Boşluk, Q/P/R/M kamera yokken çalışıyordu). `nocam` yalnız hiç kare gelmemişse açılıyordu. Artık görüntü 4 sn kesilince açılıyor, görüntü gelince kapanıyor. Meşgul bitince düğmeler buna uyuyor. Kamera tuşları "Kamera görüntüsü yok." diyor. |

---

## 3. En Hızlı Soru-Cevap ve Bekleme Deneyimi

| Katman | Örnek soru / eylem | Yol | Hedef / ölçülen süre |
|---|---|---|---|
| **0 — Anlık yerel** | `Saat kaç?`, `Bugün günlerden ne?`, `Işık açık mı?` (canlı `luma`; yalnız son 3 sn'de canlı kare varsa), `Tekrar et`, `Yavaş tekrar et`, `Flaş aç/kapat/oto`, `Yaşlı profiline geç`, `Yardım` | Kamera ve VLM hiç çalışmaz (`bridge_tools.try_instant_answer`). **Güvenlik:** `"Son kullanma tarihi ne?"` ürün tarihi koruyucusuyla asla bugünün tarihine düşmez. | hedef **< 20 ms** |
| **1 — VLM'siz yerel** | `Işığı bul` (sürekli tarama), hızlı renk (`color`), çevrimdışı Karekod (`qr` — OpenCV `QRCodeDetector` + CLAHE) | VLM sıfır çağrı. Karekod ve renk önce 1 sn'den yeni **canlı VGA karesine** bakar. Karekod orada bulunmazsa tam UXGA kare istenir. | Karekod canlı karede: bu dizüstünde medyan **15 ms** (kod var) / **35 ms** (kod yok). Tam kareye düşerse çekim + kablo ≈1 s (8 Ara ölçümü) + çözüm, toplam ≈1,5–2,5 s. |
| **2 — Tek VLM + paralel OCR** | `"Bu ne renk?"`, `"Bu ne?"` | Tek Gemma `ask()` + aynı anda CPU'da Tesseract (kritik sayı doğrulaması korunur) | okuyucu süresi, bu geçişte ölçülmedi |
| **3 — Çift doğrulamalı metin** | `"Son kullanma tarihi ne?"`, `"Dozu ne?"`, `"Fiyatı ne?"` | Gemma metin + paralel Tesseract + `verify_critical_values` (çift okuyucu yalnız `--vlm` ile) | okuyucu süresi, bu geçişte ölçülmedi |

Katman 2–3'e UXGA çekim + kablo (≈1 s) ve sabit an bekleyişi (≤ 0,5 s) eklenir. Dizüstü pildeyken Gemma 4 E4B çok yavaşlar: VGA girişte 4,3 s (10 Ara ölçümü).

**Aşamalı bekleme deneyimi (`WaitCoach`, [bridge_page.html](../../scripts/hardware/bridge_page.html)):**
- `0 ms`: Anında Web Audio onay bip'i (kullanıcı düğmenin algılandığını hemen duyar).
- `0 – quiet_ms` (Çocuk `700 ms`, Kıdemli `800 ms`, Standart/Uzman `1000 ms`): Sessiz pencere; hızlı cevap gelirse gereksiz dolgu sözü çalmaz.
- `filler_ms` (Çocuk `1,6 s`, Kıdemli `1,8 s`, Standart `2,5 s`): Yerel Piper `/cue?name=filler_*` kısa Türkçe sözü ("Okuyorum." / "Bakıyorum.").
- `still_ms` (4,5–7 s): `"Hâlâ çalışıyorum, az kaldı."` + yumuşak periyodik tık.
- `slow_ms` (8,5–12 s): `"Bu biraz uzun sürdü. İptal etmek için Durdur düğmesine ya da Escape tuşuna basın."`
- **Uzman:** dolgu ve "hâlâ çalışıyorum" sözleri kapalı, yalnız yumuşak tık çalar. Yalnız `slow_ms` sözü konuşulur, çünkü iptal yolunu söyler.
- **Anında kesme (Barge-in):**
  - **Sayfadan:** kırmızı `Durdur` düğmesi ya da `Escape` (soru kutusu odaktayken de ilk basışta) → `AbortController` + `POST /cancel` + ses durdurma.
  - **Karttan:** GPIO13 uzun basışı → `#BTN STOP` → köprü tarafında aynı iptal.
  - **İptalin kapsamı:** iptal edilen okumanın cevabı artık **karta da (RTXT) gitmez, seslendirilmez**. Süren Ollama isteği `--vlm` yolunda gerçekten kesilir. Tesseract ve sunucu yolunda sonuç yalnız atılır.

---

## 4. Az Işık, Her Yaştan Kullanıcı ve Hazır Kart / Arayüz Yenilikleri

### Hazır ESP32-CAM (`RehberUsbRead`) — Ek Parça Gerektirmeden
- **GPIO 4 yerleşik beyaz flaş LED'i:**
  - **Donanım:** LEDC kanal 4. Zamanlayıcıyı çekirdek 3.x kendisi seçer; kamera XCLK'si kanal 0 / zamanlayıcı 0'da (düşük hız grubu) olduğundan zamanlayıcı paylaşılmaz.
  - **Komutlar:** yumuşak rampa (`FLASH <0..255>`), çekim flaşı (`READ <id> F<0..255>`), karanlıkta yürüyüş görünürlük ışığı (`BEACON 0|1`, 60 ms / 1 s nabız).
  - **`FlashGuard` ısıl koruma** ([firmware/poc/UsbBenchControl.h](../../firmware/poc/UsbBenchControl.h)):
    - **Fener:** en çok `180` görev (parlama yumuşak tavanı). Süre sınırları: >160 görev 5 s, >60 görev 15 s, ≤60 görev 45 s; ardından 6 s soğuma.
    - **Çekim flaşı:** sızdıran ısı kovasına sayılır. Ortalama ¼ görev oranını aşan hızlı okuma dizisi aynı soğumayı başlatır; soğumada istenen flaş atlanır, kart `#FLASH 0 cooling` yazar. Isıl sınırlar mühendislik varsayımıdır, kartta ölçülmedi.
- **Çekim flaşında pozlama oturması (kartta bulundu, 10 Ara 23:40):**
  - **Sorun:** flaşlı okuma karesi LED açıldıktan iki kare sonra alınıyordu. Otomatik pozlama o anda henüz tepki vermediği için kare beyaza kırpılıyordu: aydınlık masada F120'de piksellerin %49–70'i, F255'te %72–100'ü.
  - **Çözüm:** sketch artık flaş açıkken her UXGA kareyi 1/8 ölçekte çözüp ortalama parlaklığını `FlashSettle`'a ([UsbBenchControl.h](../../firmware/poc/UsbBenchControl.h)) veriyor. Üç ardışık kare 6 birimden az değişince ve ortalama 215'in altındayken o kare gönderiliyor; 1,5 sn'de oturmazsa son kare gidiyor.
  - **Sonuç:** kırpılma %0, ortalama luma ≈150.
  - **Bedel:** flaşlı okuma 1,0 sn yerine 2,4–2,9 sn sürüyor. Kart `#READ <id> sent … flash=<duty> settle=<ms> frames=<n> luma=<l>` yazar.
- **GPIO 33 yerleşik kırmızı durum LED'i (aktif düşük):** Çekim ve `RTXT` onayında kısa görsel geri bildirim.
- **OV3660 az ışık sensör komutları:**
  - **`NIGHT 0|1`:** `aec2`, sensöre göre kazanç tavanı, `ae_level +1`. OV3660'ta 31×, kapatınca açılıştaki 15,5× varsayılan; OV2640'ta 16×. Kart `#NIGHT 1 gain=0x1f0` yazar.
  - **Diğerleri:** `AE <-2..2>`, `WB <0..4>`, `awb_gain=1`.
  - **Düzeltilen hata:** önceki `GAINCEILING_32X` / `_4X` OV3660'ta 4/16× ve 1/16× demekti; gece kipi görüntüyü karartıyordu.
- **Yetenek bildirimi (`CAP` → `#CAP flash=1 night=1 beacon=1 btn=13 pid=0x...`):** Köprü eski firmware'li kartlarla geriye dönük uyumlu çalışır. Flaş, gece kipi, yürüyüş ışığı ve düğme yalnız `#CAP` görüldüğünde açılır. Önceden düğme kapısızdı. `#CAP` yoksa "Bu kartta flaş yok." denir.
- **İsteğe bağlı 1 düğme (GPIO 13 → GND, `INPUT_PULLUP`):**
  - **Olaylar:** tek basış `#BTN READ`, çift basış (≤360 ms) `#BTN LIGHT`, uzun basış (≥700 ms) `#BTN STOP`.
  - **Örnekleme ayrı görevde:** düğme ve beacon artık çekirdek 0'daki ayrı bir FreeRTOS görevinde 5 ms'de bir örneklenir. Önceden `loop()` önizleme ya da okuma karesini kablodan yazarken (0,1–2 s) donuyor; kısa basışlar kaçıyor, beacon nabzı uzuyordu. Görev Serial'a hiç yazmaz, olayları `loop()` kareler arasında basar; JPEG çerçevesi bozulmaz.
  - **Uyarı:** AI-Thinker ESP32-CAM'de **GPIO 0 kameranın 20 MHz XCLK pinidir**; kart üstündeki `IO0` BOOT düğmesi kamera çalışırken asla düğme olarak kullanılmaz.

### Masa Köprüsü ve Web Arayüzü ([usb_read_bridge.py](../../scripts/hardware/usb_read_bridge.py), [bridge_tools.py](../../scripts/hardware/bridge_tools.py), [bridge_page.html](../../scripts/hardware/bridge_page.html))
- **4 yaş ve kullanım profili (`POST /profile`, `--profile`):** Komut satırında `--profile` verilmişse tarayıcıda kalmış eski profilin önüne geçer.
  - **Çocuk:** 150 wpm, işitme koruması **0,75 ses tavanı**, erken `700 ms` bekleme koçu, sade dil.
  - **Standart:** 165 wpm, dengeli.
  - **Kıdemli:** 140 wpm, presbikuzi güvenli **500–2000 Hz** earcon bandı, ilaç/para odaklı hızlı sorular.
    - **Yazı ve kontrast:** **20 px yazı**, yüksek kontrast.
    - **56 px düğmeler:** araç çubuğu, hızlı sorular, Dinle/Yavaş, profil seçici ve Kısayollar dahil. Telefonda profil seçici 2 × 2 dizilir.
  - **Uzman:** 220 wpm, konuşmasız tık bekleme (yalnız iptal yolunu söyleyen `slow_ms` sözü konuşulur).
- **Günlük yaşam tek dokunuş çubuğu + klavye kısayolları:**
  - **Kısayol kuralları:** Ctrl/Alt/Cmd ile basılınca kısayollar yok sayılır. Yalnız metin kutusuna yazarken kapalıdır. Kamera yokken kameralı tuşlar "Kamera görüntüsü yok." der.
  - `Karekod (Q)`: Çevrimdışı OpenCV `QRCodeDetector` + CLAHE, önce canlı kareden. URL'de yalnız alan adı okunur; Wi-Fi parolası ve 2FA OTP gizli anahtarı asla seslendirilmez (`services/ocr/qr.py`).
  - `Para TL (P)`: TCMB E9 çift ipuçlu banknot tanıma (`5, 10, 20, 50, 100, 200 TL`). Tutar ancak renk bandı ile yazı/rakam **aynı tutarı** gösterirse söylenir. Şu durumlarda tahmin etmez:
    - tek ipucu (yalnız yazı ya da yalnız renk);
    - çelişen tutar;
    - karanlık (luma < 35);
    - fiyat etiketi: iki sırada da `₺50`, `50 TL`, `20,00 TL`; `İNDİRİM`, `FİYAT`, `KDV` sözleri ya da kuruşlu tutar.
  - `Renk (R)`: Sıcak ampul telafili hızlı renk tanıma (`app.classify_color`), yalnız taze canlı kareden.
  - `İlaç SKT (M)`: SKT ve doz birlikte sorulur ve birlikte cevaplanır (Ollama ve yalnız-Tesseract yolunda). Çift okuyucu doğrulaması `--vlm` ile.
  - `Işığı bul (I)`: Canlı parlaklığı perde + sıklık ile aktaran gerçek zamanlı ışık tarayıcı; **3 ayrı karede** kararlı olunca sesli bildirir (önceden aynı kare 3 kez sayılabiliyordu). Presbikuzi frekans sınırına uyar.
  - `Saat & Tarih (T)`: saati ve tarihi birlikte söyler.
  - `Yavaş (Y)`: `GET /speech?id=N&slow=1`, Piper `--length_scale` ile yavaş tekrar.
  - `Flaş: Oto/Açık/Kapalı (F)`: yalnız **çekim flaşıdır**. Açık her okumada, Oto yalnız loşken, Kapalı hiç yanar. Sesli "Flaş aç/kapat/oto" ve `--flash on|off|auto` da aynı anlamdadır; köprü sürekli fener (`FLASH > 0`) hiç göndermez. `Durdur` ve `#BTN STOP` LED yanıyorsa `FLASH 0` gönderir. Kartın `#FLASH`, `#NIGHT`, `#BEACON` satırlarıyla köprü kartla eşit kalır; ısıl kesme sayfada duyurulur.
  - Ayrıca `Gece kipi`, `Yürüyüş görünürlük ışığı` ve `Kısayollar (?)` penceresi.

---

## 5. Doğrulama Sonuçları

Denetim geçişinden sonra, 10 Aralık 2026 gecesi:

- **`bash scripts/check.sh`:** Çıkış kodu **0** (tümü geçti, ≈2 dk):
  - 8 rota yükleme testi + 3 C++ entegrasyon testi
  - **342** OCR/yapay zekâ servis testi (`-W error`)
  - 41 TÜBİTAK deney analizi testi
  - **Giyim konforu:** `wear_comfort_check.py --check` "birebir aynı" + `wear_comfort_oracle.py` **78/78** kontrol
  - 18 PoC ses/kurulum testi
  - **228** köprü/araç/görüntü testi (`-W error`): `usb_read_bridge_test.py` 115 + `bridge_tools_test.py` 26 = 141 test
  - `check_poc_voice_fit.py` GEÇTİ
  - **26** C++ ASan/UBSan konak testi:
    - `usb_bench_control_test.cpp` **596** kontrol, ısı kovası, fener tavanı ve kartta ölçülen dizilerle `FlashSettle` dahil
    - yeni `sensor_gain_test.cpp` **123** kontrol
  - Android `testDebugUnitTest` + `lintDebug` + `assembleDebug` BUILD SUCCESSFUL
- **Firmware derlemesi (Arduino ESP32 çekirdeği `esp32:esp32@3.3.2`, `--fqbn esp32:esp32:esp32cam --warnings all`):** dördü de hatasız, proje dosyalarında sıfır uyarı.

  | Sketch | Program | Global RAM |
  |---|---|---|
  | `RehberUsbRead` | 405 347 B (%12) | 34 924 B (%10) |
  | `RehberPoc` | 2 023 075 B (%64) | 110 896 B (%33) |
  | `RehberPocKasaTest` | 1 099 563 B (%34) | 62 732 B (%19) |
  | `RehberGimbalTest` | 1 078 643 B (%34) | 59 228 B (%18) |
- **Kartta doğrulama** (10 Aralık 2026, 23:30–23:55; AI-Thinker ESP32-CAM + OV3660, `/dev/ttyUSB0`):
  - **Hazırlık:**
    - **Yedek:** karttaki yazılım önce yedeklendi: `.tools/esp32cam-backup/before_audit_usbread_2026-12-10.bin`. 9 Aralık'taki eski `RehberUsbRead` çıktı; `#CAP` özellikleri kartta hiç yoktu.
    - **Yükleme:** yeni sürüm yüklendi; tüm bölümlerin özeti doğrulandı.
  - **Açılış:** `#sensor PID 0x3660`, `#ORIENT mirror=1`, `#CAP flash=1 night=1 beacon=1 btn=13 pid=0x3660`. Kamera takılmadı; canlı görüntü ≈15 kare/sn (19 kare/sn'ye kadar).
  - **Gece kipi:** loş odada aynı sahnede okuma karesi luma 8,9 → 21,1 ve 11,0 → 20,6. Canlı görüntüde 92,7 → 157. `NIGHT 0`, sürücünün açılışta okuduğu `0xf8`'e (15,5×) döner; ham yazmaç açıklaması kartta da doğrulandı.
  - **Fener tavanı:** `FLASH 255` → `#FLASH 180`.
  - **LED ve pozlama:** LED açılınca canlı luma 140'tan 200–250'ye sıçrıyor; pozlama 0,4–1,4 sn'de geri çekiyor. Kullanıcı LED'in yanıp söndüğünü gözle doğruladı.
  - **Flaşlı okuma:** `FlashSettle`'dan önce %49–100 kırpılma, sonra %0 (yukarıda).
  - **Isı kovası:** tam güçte (255) art arda flaşlı okumada 5. okumadan sonra (9,6 sn) `#FLASH 0 cooling`. Köprünün kullandığı 100–160 görevde (⅓ ağırlık) kova dolmaz.
  - **Yürüyüş ışığı:** kart sürekli canlı kare gönderirken 8 sn'de 8 nabız, aralar ≈1,0 sn. Bench IO görevi kare yazımından bağımsız çalışıyor.
  - **Düğme:** GPIO13'e düğme bağlı değil; denemelerin hiçbirinde sahte `#BTN` olayı çıkmadı.
  - **Köprü + gerçek kart:**
    - `#CAP` ile özellikler açıldı.
    - "Saat kaç?" / "Işık açık mı?" / "Bugün günlerden ne?" anında cevaplandı.
    - Renk canlı kareden geldi; karekod canlı karede yoksa tam kareye düştü (1,6 sn).
    - Flaş "Açık"ta okuma `flash=140 settle=1708ms luma=153` ile geldi (toplam 2,9 sn).
    - Gece kipi aç/kapa karta ulaştı.
- **PoC önkol beşiği:** `check_poc_ergo_cradle.py --strict` geçti (OpenSCAD 2021.01 + `trimesh` + PrusaSlicer 2.9.2); sonuçlar §1.3'te.
- **Arayüz doğrulaması** (masaüstü uygulamasının tarayıcı panesi; gerçek `Bridge` + testlerin `FakeDevice`'ı ve yavaş sahte okuyucu):
  - **Konsol ve dış kaynak:** sıfır JS hatası; dış kaynak yüklemesi 0 (ayrıca `test_the_page_loads_nothing_from_outside`).
  - **Telefon genişliği:** 375 px'te dört profilde de yatay kaydırma yok.
  - **Kıdemli:** 56 px'in altında görünür düğme yok.
  - **Kısayollar:** `Ctrl+F` flaş kipini değiştirmedi, `F` değiştirdi.
  - **Kamera kopması:** canlı kare kesilince 4 sn sonra Oku/Karekod/Para kapandı, `Q` hiçbir araç isteği göndermedi; Saat ve Sor açık kaldı. Kare dönünce düğmeler kendiliğinden açıldı.

---

## 6. Doğrulanmayanlar ve Sınırlar (Mühendislik Dürüstlüğü)

1. **Kartta denenmeyenler:**
   - **Denenen:** `RehberUsbRead` karta yüklenip denendi (§5). Diğer üç sketch (`RehberPoc`, `RehberPocKasaTest`, `RehberGimbalTest`) yalnız derlendi, karta yüklenmedi.
   - **`RehberPoc` loş çekimi:** 3 karelik oturma süresi kartta ölçülmedi. `RehberUsbRead`'in flaşında pozlama 0,4–1,4 sn sürdüğüne göre 3 kare az kalabilir.
   - **Düğme:** GPIO13'te düğme olmadığı için tek/çift/uzun basış ayrımı gerçek düğmeyle denenmedi.
   - **LED sıcaklığı:** ölçülmedi; ısıl sınırlar varsayımdır.
   - **OV2640 tavanı:** 8× varsayılanı esp32-camera `ov2640_settings.h`'den alındı; kaynağı bu depoda yok, OV2640'lı kart da denenmedi.
2. **Ergonomi modelleri analitik ve CAD düzeyindedir:**
   - **Neye dayanır:** LSR cilt pedi (`k_pad = 30 kPa/mm`), dar çocuk gövdesi kavramı (`36 × 31 mm`, henüz PCB/CAD çizilmedi) ve PoC önkol beşiği sonuçları Winkler yatak modeline dayanır.
   - **Yapılmayan:** fiziksel 3B baskı, basınç filmi ve insanlı giyim denemesi.
   - **Açık kalanlar:** beşik modelde kasanın sallanmasını çözmüyor. Destek gerektirmeyen bir baskı yönü tasarlanmadı. İnce önkol için küçük `r_arm` çeşitlerinin basıncı hesaplanmadı.
3. **Banknot ve karekod doğrulaması yapay görüntülerle yapıldı:** `bridge_tools_test.py` sentetik renkli banknot ve `segno` karekod görüntüleriyle geçti; gerçek yıpranmış/katlı TL banknotları ve OV3660 gerçek kamera kareleriyle saha ölçümü yapılmadı. Karekod süresi (15/35 ms) bu dizüstünde VGA canlı karede ölçüldü.
4. **Katman 2–3 süreleri bu geçişte ölçülmedi** (gerçek Gemma ile uçtan uca süre ölçümü yapılmadı).
5. **`kicad-cli` kurulu değil:** `scripts/check.sh` içindeki şema/PCB ERC/DRC adımları otomatik atlandı (bu geçişte şema/PCB değiştirilmedi).

---

## 7. Denetim Geçişinde Bulunan ve Giderilen Hatalar

Önem sırasıyla. Her biri için önce başarısız olan bir test yazıldı ya da mevcut test güncellendi.

1. **OV3660 kazanç tavanı** (`PocCamera.cpp`, `RehberUsbRead.ino` `NIGHT`): enum değeri ham yazmaca yazılıyordu, gece/loş çekim görüntüyü karartıyordu. → `SensorGain.h` + `sensor_gain_test.cpp`.
2. **İptal edilen cevap karta gidiyordu** (`_read_once` kaydı silince `_answer` iptali göremiyordu). → İptal edilen kimlikler ayrı tutuluyor; RTXT'den ve seslendirmeden hemen önce bakılıyor. Ollama isteği kesiliyor. Zaman aşımına uğramış okumanın geç cevabı da artık karta gitmiyor.
3. **Firmware döngüsü düğme ve beacon'ı kaçırıyordu.** → Ayrı FreeRTOS görevi (§4).
4. **Banknot tanıma:**
   - Turuncu zemindeki "50 TL" / "İNDİRİM 50 TL" fiyat etiketi 50 TL sanılıyordu.
   - Gri zeminde tek "ELLİ TÜRK LİRASI" yazısı kabul ediliyordu.
   - → İki ipucu zorunlu; fiyat kalıbı iki sırada da reddediliyor.
5. **Beacon çekim flaşıyla çakışıyordu:** çekim başında beacon'ın açık evresi "temel görev" sanılıyor, LED çekimden sonra 140'ta kalıyordu. → Çekim LED'i sahipleniyor, sonra fenere ya da 0'a dönüyor.
6. **Flaş tutarsızlıkları:**
   - Sayfadaki "Açık" sürekli fener yakıyordu; `--flash on` ise yalnız çekim flaşıydı.
   - "Flaş oto" anlaşılmıyordu.
   - `#CAP` yokken "Flaş açıldı." deniyordu.
   - Isıl kesme köprüde görülmüyordu.
   - `kFlashSoftCap` kullanılmıyordu ve çekim flaşı ısı bütçesine sayılmıyordu.
   - → §4'teki tek anlam, fener tavanı ve ısı kovası.
7. **`_read_once` kablo hatasında okuma kaydı kalıyordu;** çöken okuyucu 60 sn bekletiyordu. → `try/finally`, okuyucu hatası hemen raporlanıyor.
8. **Niyet sırası:** "ışığa duyarlı mı + SKT" sorusu ışık yoluna gidiyordu.
9. **Sayfa:**
   - kısayollar `nocam`'ı ve Ctrl/Alt'ı yok sayıyordu;
   - soru kutusunda ilk Escape iptal etmiyordu;
   - Kıdemli 56 px her düğmede değildi;
   - Uzman'da "hâlâ çalışıyorum" konuşuluyordu;
   - M dozu, T tarihi söylemiyordu;
   - tarayıcıda kalan profil `--profile`'ı eziyordu;
   - Işığı bul aynı kareyi 3 kez sayabiliyordu;
   - 375 px'te Kıdemli profil seçicisi taşıyordu.
10. **Flaşlı okuma karesi beyaza kırpılıyordu** (kartta bulundu): kare, LED açıldıktan pozlama oturmadan alınıyordu. → `FlashSettle` (§4).
11. **Ergonomi belgesi:**
    - efüzivite yorumu abartılıydı;
    - "52 mm genişlik" dış kutuydu, kiriş değildi;
    - beşik modeli SCAD'den sapmıştı (68,5 / 64,5 mm kemer, kanallar);
    - beşik kütlesi ve "desteksiz" notu yanlıştı;
    - SCAD yorumları çelişiyordu (pah 38°/45°, yarıçap 36–56 / 38–54, takma yeri 5–8 / 6–8 cm);
    - konfor sayıları CI'da korunmuyordu.
