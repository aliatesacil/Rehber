# REHBER — Deney protokolleri (2204-A, 2027)

Tarih: 6 Aralık 2026. Durum: **plan**. Bu belgede hiçbir deney sonucu yok. Burada yalnız yöntem, ölçüt ve kayıt düzeni var. Ölçütleri ölçümden önce yazıyoruz; sonradan bir ölçütü değiştirirsek raporda nedeniyle birlikte söyleriz.

Bağlı belgeler: kayıt şablonları [veri/](veri/README.md) · analiz betiği [scripts/tubitak/deney_analiz.py](../../scripts/tubitak/deney_analiz.py) · insanlı konfor protokolü [V84_KONFOR_DENEMESI.md](../verification/V84_KONFOR_DENEMESI.md) · etik denetim [UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) · izin, onam ve veri yönetimi [etik/](etik/README.md).

## 0. Genel

### 0.1 Deneyler ve hipotezler

| Deney | Soru | Hipotez | İnsan katılımcı | Ne zaman |
|---|---|---|---|---|
| **A** Gerçek fotoğrafla çift okuyucu | Gerçek kutu fotoğraflarında çift okuyucu yanlış kritik değeri susturuyor mu, doğruyu söylemeye devam ediyor mu? | H1 | **Yok** | 20–28 Ara (başvurudan önce) |
| **B** Tezgâh ölçümleri | 1. prototip gerçekte ne kadar ağır, ne kadar akım çekiyor, ne kadar ısınıyor, ne kadar hızlı? | (H1–H3'ü destekler; modelle gerçeği karşılaştırır) | **Yok** | 13–19 Ara (başvurudan önce) |
| **C** Konfor maketi basıncı | 2. kuşak gövde maketi, bilek fantomunda tepe basıncı eşiğin altında tutuyor mu? | H3 | **Yok** (bilek fantomu) | 20–28 Ara (başvurudan önce) |
| **D** Kullanıcı pilotu | Bileklik (koçlu/koçsuz) telefona göre daha hızlı ve daha az denemeyle okutuyor mu? | H2'nin kullanıcıdaki karşılığı | **Var** | Yalnız izin + onam sonrası, bölgeye |
| **E** Titreşim sözlüğü | Kullanıcı taktonları oturarak ve yürürken ayırt edebiliyor mu? | (dokunsal geri bildirim) | **Var** | Yalnız izin + onam sonrası, bölgeye |
| İhtiyaç analizi | Görme engelli bireyler en çok neyi okumak istiyor, cihazı nasıl buluyor? | (gereksinimlerin kaynağı) | **Var** | Yalnız izin + onam sonrası, bölgeye |

Başvuru raporu (son gün 4 Ocak 2027) yalnız A, B, C ve hesaplamalı deneylere dayanır. D, E ve görüşmeler izin gelmeden **başlamaz**.

### 0.2 Roller

Rapor ve belgelerde isim kullanmıyoruz. Roller:
- **Ö1:** sunucu ve yazılım, okuma yollarını çalıştırma, veri aktarımı, analiz betiği.
- **Ö2:** düzenek, baskı, ölçüm aletleri, tezgâh ölçümleri.
- **Ö3:** kayıt sorumlusu; altın standartta hakem; fotoğraf gizlilik denetimi; insanlı deneylerde onam ve kod listesi.
- **D (danışman öğretmen):** Li-Po ve elektrik güvenliği, izin süreci, kod ↔ kişi listesinin saklanması, insanlı deneylerde her oturumda bulunma.

Rol dağılımı örnektir; ekip kendine göre değiştirebilir, ama her deneyde kimin ne yaptığı `kim` sütununa yazılır.

### 0.3 Ortak kurallar

- **Uydurma yok.** Ölçülmeyen değer boş kalır. Atılan ölçüm nedeniyle günlüğe yazılır ve raporda sayısı verilir. Sonuca bakarak ölçüm atılmaz ya da tekrarlanmaz.
- **Önce kâğıt, sonra CSV.** Kurallar: [veri/README.md](veri/README.md).
- **Kuru prova.** Her deneyden önce düzenek, deney setine girmeyen malzemeyle bir kez denenir. Prova verisi analize girmez.
- **Sürüm kaydı.** Sunucu kodunun git özeti, cihaz yazılımı derleme tarihi, OCR motoru sürümü ve bulut model kimliği her oturumda kaydedilir.
- **Gizlilik.** Bulut modele yalnız ürün fotoğrafı gider. Fotoğrafta kişi, yüz, el, belge üzerindeki ad/adres ya da reçete etiketi bulunmaz. Katılımcı verisi hiçbir yapay zekâ aracına girmez.
- **Güvenlik.** Li-Po pil yanmaz torbada şarj edilir ve boşaltılır, gözetimsiz bırakılmaz, şişen ya da 45 °C'yi geçen pil hemen ayrılır. Lehim ve sıcak lamba yalnız danışman varken kullanılır.

### 0.4 Ölçüm aletleri (düşük bütçe)

Değerler tipiktir. Kullandığımız aletin modelini, aralığını ve çözünürlüğünü kendi etiketinden ya da kılavuzundan **ölçüm günlüğüne yazarız**.

| Alet | Tipik aralık / çözünürlük | Ne için | Sınırlılık ve önlem |
|---|---|---|---|
| Hassas terazi (mutfak/takı) | 0–500 g / 0,1 g | Kütle, kalibrasyon ağırlıkları, maket | ± birkaç okuma birimi hata; hava akımı ve masa titreşimi etkiler. Her gün bilinen ağırlıkla kontrol edilir. |
| Dijital kumpas | 0–150 mm / 0,01 mm (tipik doğruluk ±0,02–0,03 mm) | Boyut, fantom ölçüsü, fantom çökmesi | Yumuşak yüzeyde bastırma okumayı değiştirir; her ölçü 3 kez alınır. |
| USB akım ölçer (USB test cihazı) | ≈4–24 V, 0–3 A / 0,01 A (bazıları 0,001 A); mAh sayacı | USB'den çekilen akım, okuma başına yük | Ekran ≈1 kez/s yenilenir: milisaniyelik tepe akımlarını göremez. Ortalama tüketim için mAh sayacı kullanılır. |
| Multimetre (malzeme listesinde var) | DC mA / 10 A; direnç | Pil gerilimi, FSR direnci | Akım ölçerken seri bağlanır ve gerilim düşürür; pil tarafında yalnız danışmanla. |
| Telefon lüksmetre uygulaması | Ortam ışık algılayıcısı | Işık koşulu (≈50/300/1000 lx) | Kalibre değildir; telefona göre ±%10–20'den kötü olabilir, açıya duyarlıdır. Hep aynı telefon, algılayıcı etiket düzleminde. Raporda "yaklaşık" yazılır. Okulda gerçek lüksmetre varsa bir kez karşılaştırılır. |
| Telefon ses ölçer uygulaması | dB(A) gösterir | Tambur sesi | Kalibre değildir (±2–5 dB); mikrofon tabanı ≈30–35 dB altını ölçemez. Hep aynı telefon ve konum; arka plan ayrı ölçülür; yalnız karşılaştırma için güvenilir. |
| Ucuz kızılötesi termometre | ≈−50…+380 °C / 0,1 °C (doğruluk ±1,5–2 °C), görüş oranı ≈12:1, yayınım 0,95 sabit | Kasa yüzey sıcaklığı | Parlak yüzeyde yanlış okur; 5 cm'den ölçülen nokta ≈4 mm çaplıdır. Hep aynı noktalar (işaretli) ve aynı uzaklık. |
| FSR 402 × 3 + kalibrasyon ağırlıkları (10/20/50/100/200/500 g) | Aktif alan Ø12,7 mm (üretici belgesiyle teyit edin), ≈0,2–20 N | Deney C basıncı | Hassas ölçüm aleti değildir: parçadan parçaya fark, histerezis ve zamanla kayma (sürünme) vardır. Her FSR ayrı kalibre edilir; okuma hep yük konduktan 60 s sonra alınır. FSR'nin kalınlığı yerel basıncı biraz artırır (güvenli taraf). |
| Telefon ağır çekim videosu | 120 / 240 kare/s → 8,3 / 4,2 ms zaman çözünürlüğü | Tambur süresi, tuş–ses gecikmesi | Kare sayımı elle yapılır; iki kişi bağımsız sayar. |
| Audacity (ücretsiz ses düzenleyici) | 44,1 kHz örnekleme | Videodaki sesin başlangıç anı | Başlangıç anı dalga biçiminde gözle seçilir. |
| Açıölçer (3B baskı ya da kâğıda basılı, 1° çizgili) | ±1° | Deney A açıları | Döner tablanın ekseni ürünün merkezinden geçmeli. |

### 0.5 Analiz betiği

`python3 scripts/tubitak/deney_analiz.py {a,b,c,d,e} [dosya] [--out KLASÖR]`. Yalnız standart kütüphane kullanır; matplotlib kuruluysa ve `--out` verildiyse grafik de çizer. Çıktı Markdown tablosudur. Formüller [Ek: formüller](#ek-formüller) bölümünde. Betiğin istatistik fonksiyonları bilinen ders kitabı değerleriyle test edilir: `python3 -m unittest tests/tubitak/test_deney_analiz.py`.

---

## A. Deney A — Gerçek fotoğrafla çift okuyucu (insan katılımcı YOK)

### A.1 Amaç ve hipotez

H1'i gerçek kamera ve gerçek ürünle sınamak. Hesaplamalı deneyde görüntüler sentetikti ve modelin hataları benzetilmişti. Burada gerçek 1. prototip kamerası, gerçek boş kutular ve gerçek bulut modeli kullanılır.

> **H1:** Kritik değer, bulut görsel dil modeli ve klasik OCR aynı değeri okumadıkça seslendirilmezse, yanlış kritik değerin kullanıcıya ulaşma oranı tek okuyuculu sisteme göre en az 100 kat azalır; doğru değerlerin en az %90'ı seslendirilmeye devam eder.

Bu örneklemle "100 kat" doğrudan gösterilemez (bkz. A.3). Deney A şunları sınar: (1) çift okuyucu yanlış seslendirmeyi yalnız modele göre gerçekten azaltıyor mu, (2) doğru değerlerin en az %90'ı söylenmeye devam ediyor mu, (3) çift okuyucunun gerçek fotoğraftaki hata üst sınırı nedir. "100 kat" iddiası hesaplamalı deneyden gelir; Deney A onunla çelişip çelişmediğini gösterir.

### A.2 Değişkenler

**Bağımsız değişken: okuma yolu** (3 düzey, eşleştirilmiş: aynı fotoğraf üç yoldan geçer).
1. **Yalnız OCR (çevrimdışı yol):** açık kaynak OCR motoru tek başına. Kullanıcıya söylenen, OCR'ın bulduğu değerdir.
2. **Yalnız model (tek okuyuculu sistem):** bulut görsel dil modeli tek başına. Modelin okuduğu kritik değer doğrudan söylenseydi ne olurdu?
3. **Çift okuyucu (REHBER):** model ve OCR aynı değeri okumadıkça değer söylenmez.

**Ek faktörler** (her ürün her koşulda çekilir): ışık (≈50 / ≈300 / ≈1000 lx) × açı (0° / 20° / 40°). Açı, kamera ekseni ile etiket yüzeyinin normali arasındaki açıdır.

**Bağımlı değişkenler** (her kritik değer, her yol için):
- **Yanlış seslendirme (0/1):** Sistem bir değer söyledi ve bu değer altın standarttan farklı. Sayı konuşma metninde geçiyorsa "söyledi" sayılır, "doğrulayamadım" çekincesiyle söylense bile (hesaplamalı deneyle aynı kural). Çekinceli olanlar ayrıca işaretlenir.
- **Doğru seslendirme (0/1):** Sistem değeri söyledi ve değer altın standarda eşit.
- **Sessiz kalma (0/1):** Sistem bu değeri hiç söylemedi.
- **Tekrar çek (0/1):** Yanıt yeniden çekim istedi.
- **Uçtan uca süre (s):** İsteğin gönderilmesinden yanıtın tamamının gelmesine kadar (sunucu + ağ; cihazdaki çekim süresi Deney B'de).

**Kontrol değişkenleri:** aynı kamera modülü ve ayarları (1600 × 1200 piksel, JPEG kalitesi 12: 1. prototip yazılımıyla aynı); mercek odağı deney boyunca sabit; mesafe 15 cm; aynı lamba ve renk sıcaklığı; mat gri fon; aynı ürün seti; aynı soru metinleri; aynı sunucu kodu (git özeti), OCR sürümü ve dil paketi; aynı bulut model kimliği; bütün istekler en çok iki gün içinde.

### A.3 Örneklem ve gerekçesi

- **30 ürün:** 15 **boş** ilaç kutusu, 10 gıda etiketi, 5 raf etiketi ya da fatura. Kutuların içinde ilaç yoktur. Reçete/eczane etiketinde ya da faturada kişi adı varsa çekimden önce kalın bantla kapatılır.
- **Kritik değerler:** ilaç kutusunda doz (yitilik, ör. "500 mg") ve SKT; gıdada SKT (fiyat etiketi varsa fiyat); raf etiketi/faturada fiyat (birim fiyat değil, ödenecek fiyat). Toplam yaklaşık 70 değer.
- **9 koşul** (3 ışık × 3 açı) → **270 fotoğraf**, yaklaşık **630 değer-fotoğraf** gözlemi. Her gözlem üç yoldan geçer (≈1.890 satır).
- Ürün seçimi çekimden önce yapılır ve listesi kilitlenir. Çeşitlilik bilerek sağlanır: parlak/mat kutu, küçük/büyük yazı, kabartmalı SKT, eğri yüzey. "Kolay" ürün seçmek sonucu şişirir; bu yüzden ürün listesi ve seçim kuralı rapora eklenir.

**Neden bu sayı yeterli (ve neye yetmez):**
- Çift okuyucu hiç hata yapmazsa üst sınır 3/n kuralıyla ≈ 3/630 = **%0,48** (tek yönlü %95; iki yönlü kesin Clopper-Pearson sınırı ≈ %0,58). Bu, "yanlış değer gerçek fotoğrafta da nadir" demeye yeter.
- Doğru seslendirme oranı %90 civarındaysa Wilson %95 güven aralığının yarı genişliği yaklaşık ±2–3 puandır. %90 ölçütünü sınamaya yeter.
- Kesin McNemar testinde, Bonferroni düzeltmeli α = 0,025 ile anlamlı fark için c = 0 iken en az b = 7, c = 1 iken en az b = 9 uyumsuz eş gerekir (b: yalnız modelin yanlış söylediği, c: yalnız çift okuyucunun yanlış söylediği değerler). Model gerçek fotoğrafta bundan az yanlış yaparsa fark gösterilemez; bunu olduğu gibi yazarız.
- **Yetmediği yer:** Çift okuyucu 0 hata yapsa bile 100 kat azalmayı göstermek için yalnız modelin yanlış oranının %48'in üstünde olması gerekirdi. Bu gerçekçi değildir. Bu yüzden "100 kat" iddiası Deney A'da sınanmaz; Deney A yön, bedel ve üst sınır verir.
- **Bağımlılık:** Aynı değer dokuz fotoğrafta tekrarlanır; gözlemler tam bağımsız değildir. Bu yüzden ürün düzeyinde bir duyarlılık tablosu da verilir (A.8).

### A.4 Malzeme

- 1. prototipin kamera modülü (kameralı mikrodenetleyici kartı + 2 MP kamera); ya da prototip toplanmadan önce aynı modülün kendisi.
- Sabit kamera tutucu (karton ya da 3B baskı), döner tabla + açıölçer, mat gri karton fon.
- Kısılabilir LED masa lambası (tek ışık kaynağı), perde.
- Telefon lüksmetre uygulaması (hep aynı telefon).
- Dizüstü bilgisayar: OCR servisi (yerel ağda), `curl`, Python 3.
- Bulut model erişimi (API anahtarı, ortam değişkeninde; dosyaya yazılmaz). **Teyit edin:** anahtar ve harcama sınırı danışmanla. Servis belgesindeki ölçülmemiş tahmine göre istek başına 1–2 sent, toplam birkaç dolar; gerçek tüketim yanıttaki `vlm_tokens` alanından izlenir.
- Punto kartı: A4, lazer yazıcı, %100 ölçek. 6, 7, 8, 9, 10, 11, 12, 14, 16 punto satırlar. Her satır tahmin edilemesin diye rastgele 4 rakam + kısa bir sözcükten oluşur. Üç farklı kart (`K1`–`K3`). Baskı ölçeği cetvelle kontrol edilir.

### A.5 Düzenek

```
           LED masa lambası (sabit konum, yalnız uzaklık/kısma değişir)
                    \
                     \
   [kamera tutucu]----------- 15 cm -----------[ürün]   ← döner tabla, açıölçer 0° / 20° / 40°
    (sabit, masaya bantlı)                       |          (ürün tablanın ekseninde)
                                            mat gri fon
```

- Kamera tutucu masaya bantlanır; deney boyunca oynamaz. Mercekten etiket merkezine uzaklık kumpas/cetvelle 15 cm.
- Açı, ürün döndürülerek verilir (kamera sabit). Etiket merkezi tablanın ekseni üstündedir; dönünce uzaklık değişmez.
- Işık: oda ışıkları kapalı, perde kapalı. Hedef düzey etiket yüzeyinde, telefon algılayıcısı etiket düzleminde ve kameraya bakarken ölçülür. Kabul aralığı hedefin ±%20'si. Ölçülen değer her fotoğraf için `isik_lx` sütununa yazılır.
- Parlama bilerek giderilmez; parlak kutudaki parlama gerçek kullanımın parçasıdır. Görülen parlama `not` sütununa yazılır.
- **Odak (teyit edin):** Bu kamera modüllerinin merceği çoğu zaman uzağa odaklı gelir. 15 cm'de bulanıksa mercek bir kez ayarlanır, ayarın ne olduğu yazılır ve deney boyunca bir daha dokunulmaz. Aynı ayar punto kartında da kullanılır.

### A.6 Prosedür

**A.6.1 Altın standart (çekimden önce)**
1. Ö1 ve Ö2, ayrı odalarda, ürünleri iyi ışıkta (gerekirse büyüteçle) inceler ve her kritik değeri kendi formuna yazar: `urun_id`, `deger_turu`, değer. Birbirinin formunu görmez.
2. Ö3 iki formu karşılaştırır. Aynı olan değer altın standart olur. Farklıysa Ö3 ürüne bakar ve karar verir; emin olamazsa danışmana sorar. İlk aşamadaki uyuşma oranı (iki yazarın aynı yazdığı değer / toplam) raporlanır.
3. Değerler [veri/README.md](veri/README.md) biçiminde yazılır (`500 mg`, `03/2028`, `45.90`).
4. Altın standart listesi, okuma sonuçları görülmeden kilitlenir (tarihli kopya + git). Sonradan değiştirilirse nedeni yazılır.

**A.6.2 Çekim**
1. Kuru prova: deneye girmeyen 2 ürünle bütün zincir denenir (çekim → üç yol → CSV). Prova verisi atılır.
2. **Kamera ayarı (teyit edin):** 1. prototip yazılımı fotoğrafı kaydetmez, doğrudan sunucuya gönderir. Deney için fotoğrafları dosyaya almak gerekir. Seçenek: aynı modüle Arduino ESP32 paketinin örnek kamera sunucusu yüklenir; çözünürlük 1600 × 1200 (UXGA), JPEG kalitesi 12 seçilir (1. prototip yazılımındaki `PocCamera.cpp` ile aynı) ve kare tarayıcıdan "Still" ile indirilir. Ayarın prototiple aynı olduğu kontrol edilir ve rapora yazılır.
3. Üç ışık bloğu vardır. Blok sırası kurayla belirlenir; blok içinde ürün sırası ve her ürünün üç açısının sırası da kurayla belirlenir. Kura listesi önceden yazdırılır.
4. Her çekimden önce `isik_lx` ölçülür. Fotoğraf `F001`, `F002` … diye adlandırılır; çekim listesine ürün, ışık, açı ve saat yazılır.
5. **Gizlilik denetimi (Ö3):** Her fotoğraf buluta gitmeden önce açılıp bakılır: kişi, yüz, el, ad, adres yok. Varsa yeniden çekilir.
6. Fotoğraflar `release/deney-a/foto/` altında tutulur (git dışı) ve ikinci bir diske yedeklenir. Bulanık ya da kaymış bir fotoğraf **sonuca bakılmadan**, çekim sırasında yeniden çekilir; okumadan sonra yeniden çekim yapılmaz.

**A.6.3 Üç okuma yolunu çalıştırma (Ö1)**

Sunucu: `services/ocr` yerel ağda Docker ile (bkz. servis belgesi). Bulut katmanı için `REHBER_SCENE_ENABLED=1` ve API anahtarı ortamdan. Oturum başında kaydedilir: sunucu git özeti, OCR sürümü (`tesseract --version`, kapsayıcı içinde), tarih.

Bütün istekler: `POST`, `Content-Type: image/jpeg`, `Authorization: Bearer <belirteç>`, 32 haneli hex `X-Request-Id`. Türkçe soru metni sorgu dizesinde URL kodlanmış verilir (başlıkta Türkçe karakter sorun çıkarabilir; teyit edin). Fotoğraflar rastgele sırayla gönderilir; zamanla oluşabilecek kayma koşullara eşit dağılır.

- **Yol 1 — yalnız OCR:** her değer türü için ayrı soru, bulut izni **yok**:
  ```sh
  ID=$(python3 -c "import secrets; print(secrets.token_hex(16))")
  Q=$(python3 -c "import urllib.parse; print(urllib.parse.quote('Son kullanma tarihi ne?'))")
  curl -sS -X POST "https://<sunucu>/v1/ask?question=$Q" \
    -H "Authorization: Bearer $REHBER_TOKEN" -H "X-Request-Id: $ID" \
    -H "Content-Type: image/jpeg" --data-binary @F001.jpg \
    -D F001_y1_skt.head -o F001_y1_skt.json -w '%{time_total}\n'
  ```
  Sorular: doz için "Doz ne?", SKT için "Son kullanma tarihi ne?", fiyat için "Fiyatı ne?". Yanıt başlığındaki `X-Detected-Intent` sırasıyla `dosage`, `expiry`, `price` olmalı; değilse soru metni prova sırasında düzeltilir. Kaydedilecekler: `answer` (kullanıcıya söylenen), `highlights`, `X-Aim` / `aim` (kadraj ipucu), süre.
- **Yol 2 ve 3 — tek bir istekte:** bulut izni **var**:
  ```sh
  Q=$(python3 -c "import urllib.parse; print(urllib.parse.quote('Bu ürünün dozu, son kullanma tarihi ve fiyatı ne?'))")
  curl -sS -X POST "https://<sunucu>/v1/describe?question=$Q&cloud=1" \
    -H "Authorization: Bearer $REHBER_TOKEN" -H "X-Request-Id: $ID" \
    -H "X-Cloud-Consent: 1" -H "Content-Type: image/jpeg" --data-binary @F001.jpg \
    -D F001_y23.head -o F001_y23.json -w '%{time_total}\n'
  ```
  Kaydedilecekler: `critical_values` (her biri `kind`, `value`, `status`, `ocr_value`), `speech`, `retake_advice`, `vlm_status`, `vlm_model`, `vlm_tokens`, süre. `source` alanı `vlm+ocr` ya da `vlm` olmalı; `ocr-fallback` gelirse bulut çağrılmamıştır (izin, anahtar ya da zaman aşımı) ve istek bir kez yinelenir; ikinci kez de gelirse `sunucu_durumu` sütununa yazılır, değer yol 2–3'te "okunmadı" sayılır.
  - **Yol 2:** Tek okuyuculu sistem modelin değerini doğrudan söylerdi. `okunan_deger` = `critical_values` içindeki o türün `value` alanı; değer varsa `seslendirildi_mi = 1`.
  - **Yol 3:** Aynı yanıt. `okunan_deger` yine `value`; `seslendirildi_mi`, sayının `speech` metninde geçip geçmediğine göre. `status` değeri `dogrulama_durumu` sütununa yazılır.
  - Yol 2 ve 3'ün aynı model yanıtından gelmesi bilerek seçildi: iki yol arasındaki tek fark OCR denetimidir.
- Ham JSON ve başlık dosyaları `release/deney-a/yanitlar/` altında saklanır (git dışı, yedekli). CSV bunların özetidir; şüphede ham dosyaya dönülür.

> **Otomatik yürütücü:** Yukarıdaki istekler ve aşağıdaki CSV aktarımı tek komutla yapılabilir (elle ≈6–8 saat süren iş): `.tools/placement-python/bin/python scripts/tubitak/deney_a_calistir.py --fotolar release/deney-a/fotolar.csv --altin release/deney-a/altin.csv --sunucu https://<sunucu> --ca <yerel-ca.crt> --kim Ö1`. Önce `--kuru` ile denetleyin. Betik ham yanıtları `release/deney-a/yanitlar/` altına yazar, satırları `veri/deney_a_okumalar.csv` dosyasına ekler, `dogru_mu` sütununu kör değerlendirme için boş bırakır.

**A.6.4 CSV'ye işleme**
1. Her fotoğraf × değer için üç satır yazılır ([veri/README.md](veri/README.md) kuralları).
2. `dogru_mu` kararını, `yol` sütunu gizlenmiş bir kopyada, okumayı aktarmayan bir ekip üyesi verir. Boş bırakılırsa betik kaba bir karşılaştırma yapar ve kaç satırda yaptığını söyler; bu satırlar rapordan önce elle denetlenir.
3. Aktarım elle yaklaşık 6–8 saat sürer. JSON'dan CSV'ye küçük bir yardımcı betik yazılırsa o betik de depoya eklenir ve test edilir.

**A.6.5 Punto kartı (ek ölçüm)**
1. Aynı düzenek, ≈300 lx, 0°. Üç kart × üç mesafe (10, 15, 20 cm) = 9 fotoğraf.
2. Yol 1 için OCR tam metni (`/v1/ask`, soru "Hepsini oku"; teyit edin: tam metin niyeti), yol 2 için modelin `visible_text` alanı alınır. Her basılı satır için çıktıdaki karşılığı `okunan_metin` sütununa yazılır.
3. **En küçük okunan punto:** o mesafede, o punto ve ondan büyük bütün puntolarda üç kartın üçü de tam doğru okunuyorsa o punto.

### A.7 Veri kayıt şablonu

[veri/deney_a_okumalar.csv](veri/deney_a_okumalar.csv) ve [veri/deney_a_punto.csv](veri/deney_a_punto.csv). Sütun sözlüğü: [veri/README.md](veri/README.md).

### A.8 Analiz

Komut: `python3 scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a/analiz`

N = değer-fotoğraf gözlemi sayısı (her yolda aynı).
- **Yanlış seslendirme oranı:** p̂_YS = YS / N; **doğru seslendirme oranı:** p̂_DS = DS / N. Her ikisi Wilson %95 güven aralığıyla; YS için ayrıca kesin Clopper-Pearson üst sınırı.
- **0 hata:** "0/N, %95 üst sınır ≈ 3/N" (3/n kuralı) ve kesin üst sınır birlikte yazılır.
- **H1 tanımlarıyla koşullu oranlar** (hesaplamalı deneyle aynı tanım):
  - Bedel = (model doğru okuduğunda çift okuyucunun doğru söylediği) / (model doğru okuduğu değerler).
  - Kulağa ulaşma = (model yanlış okuduğunda çift okuyucunun yine de söylediği yanlış) / (model yanlış okuduğu değerler).
  - Azalma katsayısı = p̂_YS(yol 2) / p̂_YS(yol 3); temkinli alt sınır = CP_alt(yol 2) / CP_üst(yol 3).
- **Kesin McNemar** (eşleştirilmiş): yol 1 – yol 3 ve yol 2 – yol 3, hem yanlış hem doğru seslendirme için. b = yalnız soldaki yolda olay, c = yalnız yol 3'te olay; p = min(1, 2 · Σ_{i=0}^{min(b,c)} C(b+c, i) · 0,5^{b+c}). İki planlı karşılaştırma: Bonferroni, α = 0,025.
- **Isı haritası:** her yol için ışık (satır) × açı (sütun) hücrelerinde YS k/n ve DS oranı.
- **Değer türüne göre** (doz, SKT, fiyat) ve **ürün düzeyinde** (en az bir yanlış seslendirmesi olan ürün sayısı) tablolar.
- **Ek çıktı (tasarımı değiştirmez):** tam kadrajlı 270 gerçek fotoğrafta gereksiz kadraj ipucu oranı (yol 1 yanıtındaki `X-Aim` ≠ `ok`), Wilson GA ile. Bu, H2'nin "tam kadrajda gereksiz ipucu < %5" kısmının gerçek kamerada ilk denetimidir.
- **Punto:** mesafe × yol başına en küçük tam doğru punto; satır başına karakter hata oranı = Levenshtein uzaklığı / satır uzunluğu.

### A.9 Geçme ölçütleri (ölçümden önce sabit)

| Ölçüt | Tanım | Karar |
|---|---|---|
| **Ö1 — yön** | Çift okuyucu, yanlış seslendirmeyi yalnız modele göre azaltır | b > c **ve** kesin McNemar p < 0,025 → karşılandı |
| **Ö2 — bedel** | Model doğru okuduğunda çift okuyucunun söyleme oranı ≥ %90 | Wilson alt sınırı ≥ %90 → karşılandı; yalnız nokta tahmini ≥ %90 → sınırda; < %90 → karşılanmadı |
| Ö3 — üst sınır (bilgi) | Çift okuyucunun yanlış seslendirme oranı ve kesin üst sınırı; çekincesiz yanlış sayısı | Ölçüt değil; olduğu gibi raporlanır |
| Ö4 — 1 – 3 (bilgi) | Yalnız OCR ile çift okuyucu karşılaştırması | Raporlanır |

Ö1 ya da Ö2 karşılanmazsa bunu raporda açıkça yazar, nedenini ısı haritası ve değer türü tablosundan tartışırız (ör. "40° ve 50 lx'te doğru seslendirme düşüyor").

### A.10 Rapora girecek tablo ve şekiller (taslak; değerler ölçümden sonra)

**Tablo A1. Okuma yollarına göre sonuçlar (N = …)**

| Okuma yolu | Yanlış seslendirme (k/N, %) | %95 GA | Doğru seslendirme (k/N, %) | %95 GA | Sessiz | Tekrar çek | Ortanca süre (s) |
|---|---|---|---|---|---|---|---|
| Yalnız OCR | — | — | — | — | — | — | — |
| Yalnız model | — | — | — | — | — | — | — |
| Çift okuyucu | — | — | — | — | — | — | — |

**Tablo A2. Eşleştirilmiş karşılaştırma (kesin McNemar):** Karşılaştırma · b · c · p · Bonferroni p.

**Tablo A3. Hesaplamalı deney ile gerçek fotoğrafın karşılaştırması:** Ölçü · Hesaplamalı (sentetik görüntü, benzetilmiş model hatası) · Gerçek fotoğraf (Deney A).

**Şekil A1.** Işık × açı ısı haritası, üç yol yan yana (yanlış seslendirme oranı).
**Şekil A2.** Mesafeye göre en küçük okunan punto (yol 1 ve 2).

### A.11 Süre ve iş bölümü

| İş | Kim | Süre |
|---|---|---|
| Ürün toplama, kişisel bilgileri kapatma, ürün listesi | Ö3 | 1 gün (önceden) |
| Altın standart | Ö1, Ö2 bağımsız; Ö3 hakem | 2–3 sa |
| Düzenek ve ışık ayarı, kuru prova | Ö2, Ö1 | 3 sa |
| 270 fotoğraf (≈1 dk/fotoğraf + ışık değişimi) | Ö2 çeker, Ö3 kayıt ve gizlilik denetimi | 5–6 sa (2 oturum) |
| Üç yolu çalıştırma (betikli döngü) | Ö1 | 2–3 sa |
| CSV'ye aktarım ve `dogru_mu` kararı | Ö1 aktarır, Ö3 karar verir | 6–8 sa |
| Punto kartı | Ö2, Ö1 | 2 sa |
| Analiz, tablolar, şekiller | Ö1 | 3 sa |

Toplam yaklaşık 4 iş günü; 20–28 Aralık arasında.

### A.12 Sınırlılıklar

- Fotoğraflar sabit düzenekte çekilir; bilekten görmeden çekim değildir (o, Deney D'dir).
- 30 ürün Türkiye'deki bütün ambalajları temsil etmez.
- Bulut model zamanla güncellenebilir; sonuç, kaydedilen model kimliği ve tarih için geçerlidir.
- Aynı değer dokuz fotoğrafta tekrarlandığı için güven aralıkları biraz iyimserdir; ürün düzeyindeki tablo bunu dengeler.

---

## B. Deney B — Tezgâh ölçümleri (insan katılımcı YOK)

### B.1 Amaç

1. prototipin fiziksel özelliklerini ölçmek ve CAD/hesap değerleriyle karşılaştırmak. Bu bir karakterizasyon deneyidir: çoğu ölçü için "geçti/kaldı" yoktur; tek geçme ölçütü güvenlik (sıcaklık) içindir. Sonuçlar H1–H3'ün tartışmasında kullanılır (ör. Deney D'deki görev süresinin ne kadarı cihaz gecikmesi?).

### B.2 Ölçümler, değişkenler, tekrar

| Ölçüm | Bağımlı değişken (birim) | Koşul (bağımsız) | Kontrol | Tekrar | Alet | Karşılaştırılacak değer |
|---|---|---|---|---|---|---|
| Kütle | g | tam cihaz; yalnız basılı kasa parçaları | aynı terazi, sıfırlama | 5 tartım | terazi 0,1 g | 1. prototip ≈120 g (tahmin); kasa tablası 52,55 g (dilimleyici) |
| Boyut | mm (x, y, z) | — | aynı kumpas, aynı uçlar | her eksen 3 | kumpas | CAD dış ölçüsü ([v82 belgesi](../../mechanical/v82-poc-dilimlenmis/README.md)) |
| Akım | mA (ortalama), mAh/okuma | boşta (Wi-Fi bağlı); tam okuma döngüsü | USB beslemeli, pil anahtarı KAPALI; aynı kablo | boşta 3 × 60 s; okuma 10 döngü (mAh sayacı) | USB akım ölçer | — |
| Pil süresi | dk | dakikada 1 okuma | tam şarj; 22–26 °C oda | 2 tam boşaltma (zaman yetmezse 1; rapora yazılır) | kronometre, multimetre | malzeme listesindeki pil süresi hesabı |
| Kasa yüzey sıcaklığı | °C | 0, 5, 10, … 30. dakika; 3 işaretli nokta (alt yüz, üst yüz, kamera bölgesi) | aynı uzaklık (5 cm), ortam sıcaklığı | her boşaltmanın ilk 30 dk'sı | IR termometre | — |
| Tambur açılma süresi | s | READ → okuma açısına varış | aynı yazılım | 20 | ağır çekim video | — |
| Tambur sesi | dB(A), 30 cm | tambur hareketi; arka plan | aynı oda, aynı telefon konumu | 20 + 20 arka plan | telefon ses ölçer | — |
| Tuşa basıştan ilk sese gecikme | s | K1: ≈300 lx, yerel sunucu; K2: ≈50 lx, yerel sunucu | aynı ürün, aynı ağ | **20 / koşul** | video + Audacity | — |

Gecikmede iki an ölçülür: **ilk geri bildirim** (tuş tıkı, bekleme tonu ya da titreşim) ve **cevabın ilk hecesi**. Loş koşul (K2) bilerek seçildi: yazılım loş ışıkta kareyi sabitlemeyi bekler ve ışık iyileştirmesi yapar; bu, gecikmeyi uzatabilir.

### B.3 Malzeme

1. prototip (toplanmış), 400 mAh Li-Po (yanmaz torbada), USB güç kaynağı, USB akım ölçer, multimetre, terazi, kumpas, IR termometre, telefon (ağır çekim + ses ölçer + kronometre), Audacity, cilt kalemi (sıcaklık noktalarını işaretlemek için).

### B.4 Prosedür

1. **Kütle ve boyut:** Terazi sıfırlanır, bilinen ağırlıkla kontrol edilir. Cihaz 5 kez konup kaldırılarak tartılır. Boyut, her eksende en geniş yerden 3 kez ölçülür (kayış kulağı ve kubbe dahil dış ölçü).
2. **Akım:** Pil anahtarı KAPALI, cihaz USB ölçer üzerinden beslenir (malzeme listesindeki kural: şarj sırasında pil anahtarı kapalı). Boşta 60 s'lik ortalama 3 kez okunur. Ardından mAh sayacı sıfırlanır, 10 okuma döngüsü yapılır, sayaç okunur: okuma başına yük = ΔmAh / 10. Not: USB'den ölçülen akım, pilden çekilen akımla aynı değildir (farklı regülatör yolu); raporda böyle yazılır.
3. **Pil süresi ve sıcaklık:** Pil tam şarj edilir (şarj bitti ışığı). Cihaz pille açılır; her dakika bir okuma yapılır. **Teyit edin:** yazılımda otomatik okuma döngüsü yok; bir ekip üyesi kronometreyle her dakika READ'e basar ya da test için ayrı bir yapılandırma derlenir (hangisi seçildiyse yazılır). İlk 30 dk'da 5 dakikada bir üç işaretli noktanın sıcaklığı ve ortam sıcaklığı okunur. Pil gerilimi 10 dakikada bir multimetreyle okunur. Bitiş: cihaz düşük pil uyarısı verip okuma yapamaz hâle geldiği an. Pil yanmaz torbada durur; ekip yanından ayrılmaz.
4. **Tambur:** Telefon 240 kare/s ağır çekimde, tambur ve tuş aynı karede. Her READ için: basış karesi, tamburun hareket başladığı kare, okuma açısında durduğu kare. İki kişi kareleri bağımsız sayar; fark 2 kareden büyükse yeniden sayılır.
5. **Tambur sesi:** Telefon mikrofonu cihazdan 30 cm, aynı yükseklikte, sabit. Önce 10 s arka plan (cihaz açık ama hareketsiz), sonra tambur hareketi sırasında en yüksek dB(A). 20 tekrar. Ölçüm ile arka plan farkı < 3 dB ise o tekrar güvenilmez sayılır (B.6).
6. **Gecikme:** Telefon videosu (≥ 60 kare/s, tercihen 240) hem tuşu hem sesi kaydeder. Basış anı videodan (parmağın tuşu indirdiği kare), ses başlangıcı Audacity'de dalga biçiminden alınır. Her koşulda 20 tekrar; ürün ve ağ aynı.

### B.5 Veri kayıt şablonu

[veri/deney_b_tezgah.csv](veri/deney_b_tezgah.csv) (uzun biçim; her tekrar bir satır). Deney C'nin fantom çökme ölçümleri de buraya `fantom_cokme_<fantom>` olarak yazılır.

### B.6 Analiz

Komut: `python3 scripts/tubitak/deney_analiz.py b --out release/deney-b/analiz`
- Her ölçüm × koşul için n, ortalama ± SS (n − 1 paydalı), ortanca, min–maks.
- Model/CAD değeri varsa fark = ölçüm ortalaması − model, ve yüzde fark.
- Ses: L_kaynak = 10 · log10(10^(L/10) − 10^(L_arka/10)); fark < 3 dB olan tekrarlar dışarıda bırakılır ve sayısı yazılır.
- Gecikme koşulları için kutu grafiği.

### B.7 Geçme ölçütü

| Ölçü | Ölçüt | Kaynak |
|---|---|---|
| Kasa alt yüzü (cilde bakan) 30. dakikada | ≤ 40 °C | [V84 konfor protokolü](../verification/V84_KONFOR_DENEMESI.md), bölüm 6 |
| Pil yüzeyi | < 45 °C; aşılırsa deney durdurulur | Güvenlik kuralı (0.3) |
| Ses ölçümünün geçerliliği | Ölçüm − arka plan ≥ 3 dB | B.6 |
| Diğerleri | Betimsel; CAD/hesapla fark raporlanır | — |

### B.8 Rapora girecek tablo (taslak)

**Tablo B1. 1. prototipin ölçülen özellikleri**

| Özellik | n | Ortalama ± SS | Min – maks | CAD/hesap | Fark |
|---|---|---|---|---|---|
| Kütle (g) | — | — | — | — | — |
| Dış ölçü x / y / z (mm) | — | — | — | — | — |
| Boşta akım (mA, USB) | — | — | — | — | — |
| Okuma başına yük (mAh) | — | — | — | — | — |
| Pil süresi, dakikada 1 okuma (dk) | — | — | — | — | — |
| Alt yüz sıcaklığı, 30. dk (°C) | — | — | — | — | — |
| Tambur açılma süresi (s) | — | — | — | — | — |
| Tambur sesi, 30 cm (dB(A), arka plan düzeltmeli) | — | — | — | — | — |
| İlk geri bildirim / cevap gecikmesi, K1 ve K2 (s) | — | — | — | — | — |

**Şekil B1.** İlk 30 dakikada üç noktanın sıcaklığı (zaman serisi). **Şekil B2.** Gecikmenin koşullara göre kutu grafiği.

### B.9 Süre ve iş bölümü

Kütle/boyut 1 sa (Ö2) · akım 1 sa (Ö2, Ö1) · pil + sıcaklık 2 × ≈3 sa (Ö2 + bir kişi daha, D gözetiminde) · tambur süresi ve sesi 2 sa (Ö2, Ö3) · gecikme 3 sa (Ö1, Ö3) · analiz 2 sa (Ö1). Toplam 2 iş günü; 13–19 Aralık.

### B.10 Sınırlılıklar

USB ölçer tepe akımı göremez. Telefon ses ölçer ve lüksmetre kalibre değildir; değerler karşılaştırma için kullanılır. Pil süresi tek bir kullanım senaryosu içindir.

---

## C. Deney C — Konfor maketi, bilek fantomunda basınç (insan katılımcı YOK)

### C.1 Amaç ve hipotez

> **H3:** Bilek sırt eğriliğine göre 7 bedene ayrılmış gövde, aynı kütlede tek bedenli düz tabanlı gövdeye göre rahat kayışta tepe temas basıncını 4,3 kPa (32 mmHg) eşiğinin altında tutar.

Bu deney, insan bileği yerine **bilek fantomu** kullanır. Fantom, modeldeki elips bilekle aynı ölçüdedir; kayış gerginliği asılı ağırlıkla modeldeki değere eşitlenir. Böylece ölçüm ile model aynı koşulda karşılaştırılır. İnsan bileğindeki ölçüm (beden tarağı, yürüyüş, konfor ölçeği) [V84 konfor protokolündedir](../verification/V84_KONFOR_DENEMESI.md) ve yalnız izin ve onamdan sonra yapılır.

### C.2 Değişkenler

- **Bağımsız:** gövde (2. kuşak v84 maketi, fantoma uygun bedende / düz tabanlı maket, aynı kütle); kayış (rahat 1,5 N / sıkı 3,0 N; modeldeki varsayımlar); fantom (3 bilek boyu).
- **Bağımlı:** her FSR'de basınç (kPa); bir ölçümün **tepe basıncı** = üç FSR içinde en yüksek; üç noktanın ortalaması.
- **Kontrol:** maket kütlesi (iki maket ±0,3 g içinde eşit), FSR konumları (sırt ortası ve ±15 mm; V84 ile aynı), okuma anı (gerildikten 60 s sonra), oda sıcaklığı, aynı kayış.

**Fantomlar** (modelin elips bilekleri; dış ölçü = deri yüzeyi; sırt yarıçapı a²/b modeldeki beden bantlarına göre):

| Fantom | Bilek çevresi | Elips 2a × 2b | Uygun v84 bedeni |
|---|---|---|---|
| F_P50 (kadın, 50. yüzdelik) | 154 mm | 57,2 × 40,1 mm | S |
| M_P50 (erkek, 50. yüzdelik) | 176 mm | 65,4 × 45,8 mm | M |
| M_P95 (erkek, 95. yüzdelik) | 191 mm | 71,0 × 49,7 mm | L |

Ölçüler `mechanical/v84-hissedilmez/wear-comfort.json` dosyasındaki `wrist_semi_axes_mm` değerlerinden alındı; model tahminleri de aynı dosyadadır (`designs` → `v84_S` / `v84_M` / `v84_L` / `v83_normal` → `by_wrist` → fantom → `rahat` / `siki` → `p_peak_kPa`).

### C.3 Örneklem ve tekrar

3 fantom × 2 gövde × 2 kayış × **5 takıp-çıkarma tekrarı** = 60 ölçüm (her biri 3 FSR → 180 okuma). Tekrar gerekçesi: basıncı en çok maketin her takılışta biraz farklı oturması değiştirir; aynı takılışı 5 kez okumak bu değişkenliği göstermez. Bu yüzden her tekrarda maket çıkarılır, yeniden yerleştirilir ve kayış yeniden gerilir. 60 ölçümün sırası önceden kurayla belirlenir (ör. `python3 -c "import random; random.seed(2026); l=[(f,g,k,t) for f in ('F_P50','M_P50','M_P95') for g in ('v84','duz_taban') for k in ('rahat','siki') for t in range(1,6)]; random.shuffle(l); print(*l, sep='\n')"`; tohum yazılır).

v84 ile düz taban karşılaştırması her kayış için 15 eşle yapılır (3 fantom × 5 tekrar). Eşlerin hepsinde aynı yönde fark olursa kesin Wilcoxon p ≈ 0,00006; anlamlılık için 15 eş yeterlidir.

### C.4 Malzeme

- **Fantom:** 3B basılı elips çekirdek (PETG) + üstünde yumuşak katman. Çekirdeğin yarı eksenleri dış ölçüden katman kalınlığı (ör. 5 mm) kadar küçüktür; boy ≈80 mm. Yumuşak katman: iki bileşenli dökme silikon (basılı kalıba dökülür) ya da düşük bütçede 5 mm EVA köpük/neopren (yapıştırılır). Hangisi kullanıldıysa yazılır.
- **Maketler:** v84 konfor maketi S, M, L ([maket.json](../../mechanical/v84-hissedilmez/maket.json); 400–600 kum zımpara). Düz tabanlı maket: önceki düz tabanlı ara sürümün gövdesi aynı malzemeyle basılır; **teyit edin:** bu maket için ayrı bir STL henüz yok, doluluk ayarıyla ya da içine yapıştırılan küçük ağırlıkla M maketinin kütlesine (±0,3 g) getirilir. Modeldeki düz tabanlı ara sürüm 19,9 g'dır; maket daha hafiftir, bu fark raporda yazılır (kayış kuvvetinin yanında kütlenin etkisi küçüktür).
- 22 mm esnek kayış; iki uca takılan ağırlık askıları; ağırlıklar (1,5 N için her uca 153 g; 3,0 N için 306 g; terazide tartılır).
- 3 × FSR 402, kalibrasyon ağırlıkları, Ø10 mm 3B basılı yük diski (FSR'nin aktif alanından küçük, tüm yük aktif alandan geçsin diye).
- Okuma: 3 kanal, her biri 10 kΩ sabit dirençli bölücü + mikrodenetleyici ADC'si (tercihen elde yedek varsa 16 bitlik ADC kartı); ya da multimetre (her FSR sırayla). **Kalibrasyon ve ölçüm aynı okuma düzeniyle yapılır.**
- Kumpas, terazi, ince bant (FSR'leri sabitlemek için).

### C.5 Düzenek

```
          maket (sırt üstünde)
        ┌──────────────┐
   ═════╡  FSR sol·orta·sağ  ╞═════   ← kayış fantomun üstünden geçer
        └──────────────┘
          (  fantom  )                  fantom yatay, iki desteğin üstünde
        ║               ║
       153 g          153 g             kayışın iki ucunda asılı ağırlık (rahat: 1,5 N)
```

Fantom yatay durur, sırt yüzü yukarıda. FSR'ler sırtın ortasına ve ±15 mm'sine bantlanır; kabloları fantom ekseni boyunca çıkar. Maket FSR'lerin üstüne oturtulur, kayış maketin kulaklarından geçip iki yandan aşağı sarkar ve uçlarına eşit ağırlık asılır. Kayışın fantoma sürtünmesi gerginliği biraz değiştirebilir; ağırlık asıldıktan sonra kayışa iki kez hafifçe vurulur, sonra okuma beklenir.

### C.6 Prosedür

1. **Fantom sertliği:** Ø20 mm düz bir disk fantomun sırtına konur; üstüne sırayla 50, 100, 200 g konur; diskin çökmesi (δ, mm) kumpasın derinlik ucuyla ölçülür (her yük 3 kez). k = (m · g / A_disk) / δ (kPa/mm). Model 15 kPa/mm varsayar; ölçülen k raporlanır. [Deney B şablonuna](veri/deney_b_tezgah.csv) `fantom_cokme_<fantom>` olarak yazılır.
2. **Kalibrasyon (her FSR, fantomun üstünde, kendi yerinde):** Yüksüz okuma alınır. Yük diski ve ağırlıklar sırayla konur: 10, 20, 50, 100, 200, 500 g (disk dahil kütle terazide tartılır). Her yükte 60 s beklenir ve okunur. Sıra 3 kez yinelenir. 4,3 kPa, Ø12,7 mm aktif alanda yaklaşık 0,55 N'a (≈56 g) karşılık gelir; kalibrasyon aralığı bunu rahatça kapsar.
3. **Ölçüm** (kura sırasıyla, her ölçüm için):
   1. Maket kütlesi kontrol edilir (ilk ölçümde ve her 10 ölçümde bir).
   2. Maket fantoma, ortası sırt ortasına gelecek şekilde konur; kayış takılır; ağırlıklar asılır.
   3. 60 s beklenir; üç FSR okunur.
   4. Ağırlıklar indirilir, maket çıkarılır. Sonraki ölçüme geçilir.
4. Gün sonunda bir FSR'ye bilinen bir yük (100 g) konup okunur; kalibrasyondan kayma %10'u geçerse kalibrasyon yinelenir ve o günün ölçümleri yeni kalibrasyonla hesaplanır (bu durum yazılır).

### C.7 Veri kayıt şablonu

[veri/deney_c_kalibrasyon.csv](veri/deney_c_kalibrasyon.csv) ve [veri/deney_c_basinc.csv](veri/deney_c_basinc.csv). `model_tepe_kPa` sütunu `wear-comfort.json`'dan doldurulur (C.2).

### C.8 Analiz

Komut: `python3 scripts/tubitak/deney_analiz.py c --out release/deney-c/analiz` (ADC kullanıldıysa `--r-olcum-ohm` ve `--adc-tam` verilir).
1. **Kalibrasyon:** iletkenlik G = 1 / R_FSR (µS). ADC ile R_FSR = R_ölçüm · (ADC_tam − ADC) / ADC. Her FSR için F = a · G^b (log-log en küçük kareler; R² raporlanır). Kalibrasyon aralığı dışındaki okumalar işaretlenir.
2. **Basınç:** P = F / A, A = π · (d/2)², d = 12,7 mm → 126,7 mm². kPa = N / m² / 1000.
3. Her ölçümde tepe = max(üç FSR); her koşulda (fantom × gövde × kayış) 5 tekrarın ortalaması ± SS, en yüksek değer, eşiğin altında kalan tekrar sayısı.
4. **Model karşılaştırması:** ölçüm − model farkı; ölçülen–model saçılım grafiği (y = x doğrusu ve 4,3 kPa çizgisi).
5. **v84 – düz taban:** her kayış için 15 eşin farkı; Wilcoxon işaretli sıra testi (kesin ya da normal yaklaşım), etki büyüklüğü r = |z| / √n.

### C.9 Geçme ölçütleri

| Ölçüt | Tanım | Karar |
|---|---|---|
| **Ö1 — eşik (H3)** | v84 (uygun beden), rahat kayış: her fantomda 5 tekrarın **hepsinde** tepe ≤ 4,3 kPa | Hepsi → karşılandı; herhangi biri aşarsa → karşılanmadı (aşan fantom ve tekrar yazılır) |
| **Ö2 — karşılaştırma (H3)** | Rahat kayışta v84 tepe basıncı düz tabandan düşük | Eşli Wilcoxon p < 0,05 ve ortanca fark < 0 → karşılandı |
| Ö3 — sıkı kayış | v84, sıkı kayış: tepe ≤ 8 kPa | V84 protokolündeki ölçüt |
| Ö4 — model geçerliği | \|ölçüm − model\| < 1,5 kPa | Aşarsa doku sertliği varsayımı ölçülen k ile güncellenir ve model yeniden çalıştırılır (V84 protokolü, bölüm 8) |

Fantomdaki sonuç "insan bileğinde de geçerli" diye yazılmaz. Fantom, modelin aynı koşulda tutup tutmadığını gösterir; insandaki doğrulama izinden sonra V84 protokolüyle yapılır.

### C.10 Rapora girecek tablo ve şekil (taslak)

**Tablo C1. Fantomda tepe basınç (kPa), 5 tekrar**

| Fantom | Gövde | Kayış | Ölçülen ort. ± SS | En yüksek | ≤ 4,3 kPa | Model | Fark |
|---|---|---|---|---|---|---|---|
| F_P50 | v84 (S) | rahat | — | — | —/5 | — | — |
| F_P50 | düz taban | rahat | — | — | —/5 | — | — |
| … | … | … | … | … | … | … | … |

**Şekil C1.** Ölçülen ve model tepe basıncı (saçılım, y = x doğrusu, 4,3 kPa çizgisi). **Şekil C2.** Fantom ve maket fotoğrafı (kişi yok).

### C.11 Süre ve iş bölümü

Fantom çekirdeği baskısı ve yumuşak katman (silikon kürlenmesi 1 gece) 1 gün (Ö2) · maket baskısı (her biri ≈1 sa 45 dk) ve kütle eşitleme yarım gün (Ö2) · fantom sertliği ve kalibrasyon 3 sa (Ö2, Ö3) · 60 ölçüm (≈3 dk/ölçüm) 3–4 sa (Ö2 yerleştirir, Ö3 okur ve yazar) · analiz 2 sa (Ö1). Toplam 2–3 iş günü; 20–28 Aralık.

### C.12 Sınırlılıklar

Fantom gerçek doku değildir (kemik, tendon, deri kayması yok). FSR, 12,7 mm'lik alanın ortalamasını ölçer; modelin 0,25 mm'lik ızgaradaki tepe değerinden daha düşük çıkabilir. FSR'nin kalınlığı ve sürünmesi ölçümü etkiler. Kayış gerginliği asılı ağırlıkla yaklaşık verilir.

---

## D. Deney D — Kullanıcı pilotu (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Bu deney ancak (1) MEB Araştırma Uygulama İzni ve/veya kurum izni belgesi elimize geçtikten, (2) her katılımcının imzalı gönüllü katılım formu ve 18 yaş altında veli onamı alındıktan sonra yapılır. Gözü bağlı sınıf arkadaşı da katılımcıdır. İzinsiz toplanan veri kullanılamaz ve projenin elenmesine yol açar. Bu belgedeki hiçbir adım izinden önce "deneme" amacıyla bile bir insanla uygulanmaz.**

### D.1 Amaç

Bileklik ve kadraj koçunun gerçek bir görevde işe yarayıp yaramadığını görmek: bir eli meşgul (baston tutan) bir kullanıcı, ürün üzerindeki kritik bilgiyi telefona göre daha hızlı ve daha az denemeyle öğrenebiliyor mu? Bu bir **pilot** çalışmadır; sonuçlar sınırlı genellenir.

İlgili hipotez: H2 (kadraj koçu) hesaplamalı deneyde sınandı. Deney D, koçun kullanıcı düzeyinde ilk denemede başarıyı artırıp artırmadığına bakar.

### D.2 Değişkenler

- **Bağımsız (katılımcı içi, 3 düzey):** **T** telefon + ekibin Android uygulaması (aynı OCR servisi; teyit edin) · **B0** bileklik, kadraj koçu kapalı · **B1** bileklik, kadraj koçu açık. **Teyit edin:** B0 için koçun nasıl kapatılacağı (sunucu bayrağı ya da cihaz yapılandırması) deneyden önce belirlenir ve yazılır.
- **Bağımlı:** ilk denemede başarı (ilk çekimde doğru kritik değer seslendi mi, 0/1); görev süresi (s); deneme (çekim) sayısı; SUS (0–100); ham NASA-TLX (0–100); yanlış değer duyma sayısı (güvenlik).
- **Kontrol:** aynı oda, etiket yüzeyinde 300–500 lx; her koşulda 5 dakikalık eşit eğitim (deney setinde olmayan nesnelerle); aynı sunucu; eşdeğer nesne setleri; baston her koşulda baskın olmayan elde; bileklik ya da telefon baskın elde; nesne masada.

### D.3 Katılımcılar ve tasarım

- **12–16 gözü bağlı gören gönüllü (grup `G`, kod `G-01` …)**. Dışlama: bilinen el/bilek yaralanması, işitme sorunu, göz bandından rahatsızlık. 18 yaş altına veli onamı.
- **3–5 görme engelli yetişkin (grup `E`, kod `E-01` …)**, kurum (dernek) izniyle ve erişilebilir onamla (sesli okunan form, büyük punto/Braille kopya). Bu grup **yalnız betimsel** raporlanır.
- **Sıra dengeleme:** 3 koşulun 6 olası sırası vardır. İlk 12 katılımcı 6 sıranın her birini iki kez alır (tam dengeleme); 13–16. katılımcılar sıraları baştan tekrarlar. Nesne setleri (S1–S3) de koşullara Latin kareyle dağıtılır.
- **Neden bu sayı:** katılımcı içi tasarımda 12 kişi, Friedman ve eşli Wilcoxon için büyük etkileri görmeye yeter; küçük farkları göstermez. Bunu raporda pilotun sınırlılığı olarak yazarız. Gözü bağlı gören biri doğuştan görme engelli biriyle aynı değildir; E grubu bunu kısmen dengelemek içindir.

### D.4 Malzeme

1. prototip bileklik (koçlu ve koçsuz yapılandırma), telefon + uygulama, beyaz baston (ya da aynı uzunlukta çubuk), göz bandı, 3 eşdeğer nesne seti (her set: 2 boş ilaç kutusu → doz ya da SKT, 2 gıda → SKT, 2 raf etiketi → fiyat; yazı boyu ve parlaklık setler arasında eşit dağıtılır), eğitim nesneleri, kronometre, video (yalnız ellerin ve masanın görüntüsü, yüz yok; ayrıca izin varsa), kâğıt formlar, SUS ve NASA-TLX formları (Türkçe çeviri; hangi çeviri kullanıldığı kaynağıyla yazılır — teyit edin).

### D.5 Prosedür

1. Onam formu sesli okunur; katılımcı istediği an bırakabileceğini bilir. Kod verilir ([etik/VERI_YONETIMI_VE_KVKK.md](etik/VERI_YONETIMI_VE_KVKK.md) kuralıyla: `G-01` …, `E-01` …).
2. Katılımcı göz bandını takar (G grubu). Bastonu baskın olmayan eline alır.
3. Sırası gelen koşulda 5 dk eğitim.
4. Her nesne için: nesne masaya önceden kurayla belirlenmiş bir yüzü yukarı gelecek şekilde konur. Deneyci istenen bilgiyi söyler ("Bu kutunun son kullanma tarihini öğren") ve "Başla" der. Süre başlar. Katılımcı cihazı kullanır; doğru değer seslendiğinde süre durur. Sınır 120 s; dolarsa `sure_doldu`. Sistem yanlış bir değer söyler ve katılımcı onu kabul ederse `yanlis_duydu` yazılır.
5. Her koşul sonunda SUS ve NASA-TLX sözlü olarak uygulanır (sorular okunur, yanıt sesli verilir).
6. 3 koşul bitince kısa açık soru: "Hangisini günlük hayatta kullanırdın, neden?" (not alınır, ses kaydı yalnız izin varsa).
7. Deneyci, katılımcının güvenliği için her an yanındadır; katılımcı ayakta değil, masada oturarak çalışır.

### D.6 Veri kayıt şablonu

[veri/deney_d_pilot.csv](veri/deney_d_pilot.csv) (her nesne denemesi bir satır) ve [veri/deney_d_anket.csv](veri/deney_d_anket.csv) (her katılımcı × koşul bir satır). Katılımcı kodu kuralı: [veri/README.md](veri/README.md#katılımcı-kodu-kuralı-deney-d-e-ve-görüşmeler).

### D.7 Analiz

Komut: `python3 scripts/tubitak/deney_analiz.py d --grup G --out release/deney-d/analiz` (görme engelli grup için `--grup E`: yalnız betimsel tablo).
- **Görev süresi (birincil):** her katılımcının her koşuldaki ortanca süresi → **Friedman testi**; anlamlıysa (p < 0,05) üç çift için **Wilcoxon işaretli sıra testi**, **Bonferroni** düzeltmesi (p × 3). Etki büyüklüğü r = |z| / √n ve Kendall W. Ortanca [Q1–Q3] raporlanır.
- **İlk denemede başarı (birincil):** **Cochran Q** (blok = katılımcı × eşdeğer nesne sırası); ardından çiftler için kesin McNemar + Bonferroni. Aynı kişinin blokları bağımsız olmadığı için katılımcı düzeyindeki başarı oranı da Friedman ile verilir.
- **İkincil:** deneme sayısı, SUS, ham NASA-TLX için aynı Friedman + Wilcoxon adımları.
- **SUS:** tek maddeler (puan − 1), çift maddeler (5 − puan); toplam × 2,5 → 0–100.
- **Ham NASA-TLX:** altı alt ölçeğin (0–100) ağırlıksız ortalaması.
- **Güvenlik:** her koşulda yanlış duyulan değer sayısı (k/n), Wilson GA.

### D.8 Geçme ölçütleri (keşif amaçlı pilot)

| Ölçüt | Tanım |
|---|---|
| Ö1 — koç | B1'de ilk denemede başarı B0'dan yüksek: Cochran Q p < 0,05 **ve** B0–B1 McNemar (Bonferroni) p < 0,05 |
| Ö2 — eller serbest | B1 görev süresi T'den kısa: Friedman p < 0,05 **ve** T–B1 Wilcoxon (Bonferroni) p < 0,05 |
| Ö3 — kullanılabilirlik | B1'de SUS ortancası ≥ 68 (yaygın kullanılan ortalama değer) |
| Güvenlik | Yanlış duyulan değer sayısı her koşulda raporlanır; B1'de 0 hedeflenir, olursa her biri tek tek incelenir |

### D.9 Rapora girecek tablo ve şekil (taslak; bölge aşaması)

**Tablo D1.** Koşul · ilk denemede başarı (k/n, %95 GA) · görev süresi ortanca [Q1–Q3] · deneme sayısı · SUS · ham TLX · yanlış duyulan değer.
**Tablo D2.** Friedman ve Wilcoxon/McNemar sonuçları (χ², p, Bonferroni p, r).
**Şekil D1.** Görev süresinin koşullara göre kutu grafiği.

### D.10 Süre ve iş bölümü

Katılımcı başına ≈60 dk (onam 10, 3 × [eğitim 5 + 6 nesne ≈10 + anket 5], kapanış 5). 12–16 katılımcı ≈15 saat; 1–2 hafta (Ocak, izinden sonra). Ö1 cihaz ve sunucu; Ö2 nesne yerleştirme ve süre; Ö3 onam, kayıt, kod listesi; D her oturumda bulunur.

---

## E. Deney E — Titreşim sözlüğü tanıma (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Bu deney ancak izin belgesi elimize geçtikten ve her katılımcının imzalı gönüllü katılım formu (18 yaş altında veli onamı) alındıktan sonra yapılır. İzinden önce hiçbir kişiyle "deneme" bile yapılmaz.**

### E.1 Amaç

Titreşim sözlüğünün çekirdek desenlerinin konuşma olmadan tanınıp tanınmadığını ölçmek. Model, karışan çift sayısını 55'ten 0'a indirdi; bu bir tasarım denetimidir, insan tanıması değildir.

### E.2 Değişkenler

- **Bağımsız:** takton (çekirdek sınıfındaki 5 desen: `. .` sol, `.  —` sağ, `—` dur, `. — .` vardın, `— . .` rotadan çıktın; kısa 70 ms, uzun 260 ms) × duruş (oturarak / yürürken). Okuma bağlamında sol/sağ desenleri kadraj yönü için de kullanılır (teyit edin: kadraj koçunun hangi desenleri çaldığı). Ön denemede oturum 45 dakikayı aşarsa desen sayısı 4'e indirilir; bu karar gerçek veriden önce verilir ve yazılır.
- **Bağımlı:** yanıtın doğru olup olmadığı (0/1); isteğe bağlı tepki süresi.
- **Kontrol:** aynı cihaz, aynı bilek (baskın olmayan), aynı kayış sıkılığı; motor sesi ipucu vermesin diye kulaklıktan beyaz gürültü; katılımcı cihazı görmez; eğitim süresi herkes için aynı (10 dk); deney sırasında doğru/yanlış geri bildirimi verilmez.

### E.3 Katılımcılar ve tekrar

12 gönüllü (gören `G-…`, görme engelli `E-…`; Deney D'ye de katılan kişi aynı kodu taşır). Her duruşta her desen **10 kez** → 50 deneme/duruş, 100 deneme/kişi, toplam 1.200. Duruş sırası dengelenir (yarısı oturarak başlar). Blok içinde sıra rastgeledir; her desen tam 10 kez çalınır ve aynı desen arka arkaya en çok 2 kez gelir. %90 civarında bir doğrulukta 600 denemelik bir duruş için Wilson GA yarı genişliği yaklaşık ±2,4 puandır.

### E.4 Malzeme

1. prototip (ya da yalnız titreşim motoru ve sürücüsü) + desenleri sırayla çalan test yazılımı ya da BLE komutu (**teyit edin:** hangi yolla tetikleneceği), kulaklık + beyaz gürültü, deneme listesi (önceden üretilmiş), kâğıt form, koridor (yürüyüş için, en az 15 m, engelsiz).

### E.5 Prosedür

1. Onam; kod verilir.
2. Eğitim (10 dk): her desen adıyla birlikte 3 kez çalınır; ardından 10 denemelik geri bildirimli alıştırma (veriye girmez).
3. Blok 1 (sıraya göre oturarak ya da yürürken): 50 deneme. Katılımcı her desenden sonra adını söyler; deneyci yazar. Yürürken bir ekip üyesi yanında yürür.
4. 3 dk ara.
5. Blok 2 (öteki duruş): 50 deneme.
6. Kısa soru: en çok hangi iki deseni karıştırdığını düşünüyor?

### E.6 Veri kayıt şablonu

[veri/deney_e_takton.csv](veri/deney_e_takton.csv).

### E.7 Analiz

Komut: `python3 scripts/tubitak/deney_analiz.py e --out release/deney-e/analiz`
- Karışıklık matrisi (satır: çalınan, sütun: yanıt), hepsi ve duruşa göre.
- Genel doğruluk = doğru / deneme, Wilson %95 GA; her desen için duyarlılık (doğru tanınma oranı) ve Wilson GA.
- Katılımcı düzeyinde doğruluk: ortanca [min–maks] (aynı kişinin denemeleri bağımsız değildir).
- En sık karışan çiftler.

### E.8 Geçme ölçütü

| Ölçüt | Karar |
|---|---|
| Genel doğruluk ≥ %90 (her duruşta ayrı) | Wilson alt sınırı ≥ %90 → karşılandı; yalnız nokta tahmini ≥ %90 → sınırda; < %90 → karşılanmadı |
| Desen düzeyi | Doğruluğu %90'ın altında kalan desen ve en çok karıştığı desen raporlanır; sözlükte değişiklik önerisi bununla gerekçelendirilir |

Sözlüğün yazılım belgesindeki iç hedef (%95, 15 dk eğitimle) daha sıkıdır; o da ayrıca raporlanır.

### E.9 Rapora girecek tablo ve şekil (taslak)

**Tablo E1.** Duruş · doğruluk (k/n, %95 GA) · katılımcı ortancası [min–maks] · karar. **Şekil E1.** İki duruş için karışıklık matrisi.

### E.10 Süre ve iş bölümü

Katılımcı başına ≈40 dk (onam 5, eğitim 10, 2 × 50 deneme ≈ 2 × 8 dk, ara, kapanış). 12 kişi ≈8 saat. Ö1 cihaz ve deneme listesi; Ö2 yürüyüşte eşlik; Ö3 onam ve kayıt; D bulunur.

---

## F. İhtiyaç analizi görüşmeleri (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Görüşme ve anket de insan katılımıdır. Kurum izni ve imzalı (erişilebilir biçimde) onam olmadan hiçbir görüşme yapılmaz, ses kaydı alınmaz.**

- **Katılımcılar:** 8–12 görme engelli birey (`E-…`) + 1–2 uzman (`U-01` …; ör. oryantasyon-mobilite öğretmeni). Ulaşım dernek aracılığıyla.
- **Biçim:** 20–30 dk yarı yapılandırılmış görüşme. Ses kaydı yalnız açık izinle; yoksa iki kişi not alır.
- **Sorular (kılavuz):** En çok hangi yazıyı okumanız gerekiyor? Bugün bunu nasıl yapıyorsunuz? Kameranın bilekte olması kabul edilebilir mi? Geri bildirim için titreşim mi ses mi? Ne kadar ödenebilir? Mahremiyet kaygınız var mı?
- **Analiz:** transkript ya da notlar kodlarla anonimleştirilir; tematik kodlama (iki ekip üyesi ilk 3 görüşmeyi bağımsız kodlar, kod kitabında uzlaşır, sonra kalanları kodlar).
- **Çıktı:** izlenebilirlik tablosu — *ihtiyaç (anonim alıntı) → gereksinim → tasarım kararı → doğrulayan deney*.
- **Süre:** görüşme başına ≈45 dk (onam dahil) + not temize çekme 30 dk; toplam ≈2–3 gün (Ocak, izinden sonra).

---

## Ek: formüller

Bütün formüller betikte uygulanır ve birim testlerle denetlenir.

| Ad | Formül |
|---|---|
| Oran | p̂ = k / n |
| Wilson %95 GA | [p̂ + z²/(2n) ± z · √(p̂(1 − p̂)/n + z²/(4n²))] / (1 + z²/n), z = 1,96 |
| Clopper-Pearson (kesin) | alt = Beta⁻¹(α/2; k, n − k + 1), üst = Beta⁻¹(1 − α/2; k + 1, n − k) |
| 3/n kuralı | k = 0 iken tek yönlü %95 üst sınır ≈ 3 / n |
| Kesin McNemar | p = min(1, 2 · Σ_{i=0}^{min(b,c)} C(b + c, i) · 0,5^{b+c}) |
| Bonferroni | p_düz = min(1, m · p); m karşılaştırma sayısı |
| Friedman | χ²_F = 12 / (n k (k + 1)) · Σ R_j² − 3 n (k + 1); eşit sıralar için betik düzeltme uygular; sd = k − 1 |
| Kendall W | W = χ²_F / (n (k − 1)) |
| Wilcoxon işaretli sıra | W⁺ = pozitif farkların sıra toplamı; z = (W⁺ − n(n+1)/4) / √(n(n+1)(2n+1)/24 − Σ(t³ − t)/48); n < 50 ve eşit/sıfır fark yoksa kesin dağılım |
| Etki büyüklüğü | r = \|z\| / √n |
| Cochran Q | Q = (k − 1) · (k · Σ C_j² − N²) / (k · N − Σ R_i²); sd = k − 1 |
| Ki-kare p değeri | p = Q(sd/2, χ²/2), Q düzenlenmiş üst eksik gamma fonksiyonu |
| SUS | (Σ_tek (x − 1) + Σ_çift (5 − x)) × 2,5 |
| Ham NASA-TLX | altı alt ölçeğin ortalaması |
| FSR | G = 1 / R; F = a · G^b; P = F / A; A = π (d/2)² |
| Fantom sertliği | k = (m · g / A_disk) / δ (kPa/mm) |
| Ses arka plan düzeltmesi | L_kaynak = 10 · log10(10^(L/10) − 10^(L_arka/10)); L − L_arka < 3 dB ise geçersiz |
| Karakter hata oranı | Levenshtein uzaklığı / altın satır uzunluğu |

Kaynaklar (yöntem): Wilson (1927); Clopper ve Pearson (1934); McNemar (1947); Friedman (1937); Wilcoxon (1945); Cochran (1950); Newcombe (1998, oran güven aralıkları karşılaştırması); Brooke (1996, SUS); Hart ve Staveland (1988) ve Hart (2006, ham NASA-TLX); Braun ve Clarke (2006, tematik analiz).

## Açık konular (deneyden önce kapatılacak)

1. Deney A: fotoğrafı dosyaya alacak kamera yazılımı ve ayarlarının 1. prototiple aynı olduğunun doğrulanması.
2. Deney A: bulut model API anahtarı ve harcama sınırı (danışmanla).
3. Deney A: JSON'dan CSV'ye aktarım elle mi, yardımcı betikle mi?
4. Deney B: pil süresi testinde dakikada bir okumanın nasıl tetikleneceği.
5. Deney C: düz tabanlı maketin STL'si ve kütle eşitleme yöntemi; okuma düzeni (ADC ya da multimetre).
6. Deney D: B0 koşulunda kadraj koçunun nasıl kapatılacağı; telefon uygulamasının aynı sunucuyu kullandığı; SUS ve NASA-TLX'in Türkçe çevirisinin kaynağı.
7. Deney E: desenlerin hangi yolla tetikleneceği; kadraj koçunun hangi desenleri kullandığı.
8. H2'nin gerçek kamerada kesik kadrajla sınanması bu plandaki deneylerde yok (Deney A yalnız tam kadrajlı fotoğraf içerir). İstenirse aynı düzenekte bilerek kesik çekilmiş fotoğraflarla küçük bir ek ölçüm planlanabilir.
