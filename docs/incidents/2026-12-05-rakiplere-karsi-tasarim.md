# REHBER — rakiplere karşı tasarım: yapay zekâ, titreşim, PoC yazılımı, engel algılama, telefon

5 Aralık 2026 · İstek: Projenin tasarımını donanım, yazılım ve yardımcı yapay zekâ dahil rakiplerinden çok daha iyi yapmak.

Bu rapor [rakip analizine](../competition/RAKIP_ANALIZI.md) dayanır. Analiz OrCam, Envision, Ally Solos, Ray-Ban Meta, Be My Eyes, Seeing AI, Lookout, Aira, WeWALK, Sunu Band, .lumen, Ara, Glide ve yön uygulamalarını karşılaştırır. Aynı günün [soru-cevap ve günlük yaşam raporunun](2026-12-05-soru-cevap-bekleme-ve-gunluk-yasam.md) devamıdır.

## Kısa cevap

"1000 kat daha iyi" tek bir sayıyla ölçülemez. Ama yardımcı yapay zekânın en tehlikeli hatası ölçülebilir: yanlış ilaç dozu, son kullanma tarihi ya da fiyatın kullanıcının kulağına ulaşması. Gerçek Tesseract ile 4.500 görülmemiş etiket görüntüsü ve 67.500 benzetilmiş yanlış model okumasında bu oran, modelin cevabını doğrudan seslendiren sisteme göre **en az 3.671 kat** (%95 alt sınır) azaldı. Doz, SKT ve fiyatın her biri ayrı ayrı 1.000 katın üstünde. Doğru değerlerin %98,4'ü yine söylendi (bkz. [7. bölüm](#7-ölçüm-yanlış-kritik-sayı-kulağa-ne-sıklıkla-ulaşıyor)). Fiyatta ölçülen fark 53 kattır (PoC ≈ 80 $, OrCam MyEye 2 Pro 4.250 $). Diğer eksenler için hedefler tanımlandı (bkz. [ölçülebilir hedefler](../competition/RAKIP_ANALIZI.md#6-ölçülebilir-hedefler-kullanıcı-denemesi-için)). Bu çalışma iddiayı ölçülebilir eksenlere böldü (bkz. [ölçülebilir hedefler](../competition/RAKIP_ANALIZI.md#6-ölçülebilir-hedefler-kullanıcı-denemesi-için)). Rakiplerin belgelenmiş zayıflıklarını kapatan altı tasarım değişikliği yapıldı:

1. **Yapay zekâ "önümde ne var?" sorusuna cevap veriyor; kritik sayıyı iki okuyucu uyuşmadan söylemiyor.** Ticari araçlar yaklaşık %22 oranında yanlış cevap veriyor ve güven bilgisi vermiyor. REHBER doz, SKT, fiyat, banknot ve hat numarasını hem Claude hem Tesseract okumadan söylemez. Doğrulanmayan doz hiç söylenmez. "Geçebilirsin" gibi güvenlik hükmü süzülür. Bulut yalnız istek başına rızayla kullanılır ve hata olursa OCR cevabına düşer.
2. **Kadraj koçu.** Kullanıcı görmeden hedeflediği için yazının kesildiğini bilemez. Servis artık "Yazının sağı kadraj dışında; bileğini biraz sağa çevir" diyor ve yönü cihaza `X-Aim` başlığıyla veriyor. Be My AI kullanıcılarının 14'te 8'i hedefleyemedikleri için insana dönmüştü.
3. **Karışmayan titreşim sözlüğü.** Algısal model eski 27 taktonluk sözlükte 55 karışan çift buldu. Örneğin düşme uyarısı "vardın" ile aynı ritimdeydi, dönüş öncesi uyarı dönüşün yalnız yumuşak kopyasıydı. Yeni sözlükte karışan çift kalmadı; çekirdek yön kümesi ≤ 5 örüntü.
4. **PoC'nin ilk gerçek cihaz yazılımı.** Testte kalan bütün yardımcı modüller ESP32-CAM'e bağlandı: tuşlar, okuma akışı, bekleme ipuçları, düşme, saat, BLE olayları. Gerçek kart için uyarısız derleniyor.
5. **Bilekte engel algılama.** ToF "dokunsal sonar" eklendi. Benzetimde duvarların %96'sını, göğüs hizasının %88,5'ini zamanında bildiriyor ve yanlış alarm vermiyor. Ama baş hizasını yalnız %7–12, camı hiç göremiyor; bu yüzden ≥ %95 hedefi bu tek sensörle karşılanamıyor (bkz. bölüm 5).
6. **Telefonda ağsız Türk lirası tanıma, karekod, ağsız konuşma tercihi ve gerçek acil durum akışı.** Acil durumda kişilere konumlu SMS gider; 112 numarası çevirme ekranına yazılır ama aranmaz. Lookout Türk lirasını tanımıyor. Taranan görme engelli ürünlerinin hiçbirinde düşme sonrası otomatik bildirim yok.

Hiçbiri gerçek kullanıcıyla ya da gerçek donanımda denenmedi. Kanıtlar host testleri, gerçek kart derlemesi, Android birim testleri ve emülatör denemesidir (bkz. [doğrulanmayanlar](#doğrulanmayanlar-ve-sonraki-adımlar)).

## 1. Yapay zekâ: açık uçlu görüntü sorusu (`/v1/describe`)

**Rakip sorunu:**
- Bulut modelleri cevapların %22,2'sinde yanlış, %10,8'inde cevapsız kalıyor; kullanıcı güveni yine de yüksek ([Gonzalez Penuela vd., CHI 2026](https://arxiv.org/abs/2602.13469)).
- Cevaplar sorudan 10 kat uzun.
- Kullanıcılar ilaç dozu önerisine bile güveniyor.

**REHBER tasarımı** ([scene.py](../../services/ocr/scene.py), [README](../../services/ocr/README.md#sahne-betimleme-v1describe-yerel-gemma)):

| Karar | Neden |
|---|---|
| Model `claude-opus-5-5`, uyarlanabilir düşünme, `effort: low` | Kısa, gerçek zamanlı sesli cevap; düşünme bu modelde kapatılamaz |
| Yapılandırılmış JSON şeması | `speech`, `hazards`, `visible_text`, `critical_values`, `confidence`, `retake_advice` alanları; serbest metin ayrıştırılmaz |
| Önce tehlike | Basamak, çukur, araç, baş hizası engeli ilk cümlede |
| Kişi tanıma yasak | Ad, yaş, köken, duygu söylenmez; "bir kişi kapıda duruyor" |
| **Çift okuyucu** | Doz, SKT, fiyat, banknot, hat: Claude ve Tesseract paralel okur. Uyuşursa söylenir. Çelişirse sayı hiç söylenmez. İkinci okuyucu okuyamadıysa "doğrulayamadım" diye çekinceli söylenir. Doz için çekinceli söyleme de yok. Model kuralı çiğneyip sayıyı cümleye koyarsa o cümle silinir |
| Güvenlik süzgeci | "Güvenle geç", "yol boş" gibi kalıplar deterministik olarak değiştirilir; trafik ışığında her zaman "trafiği kulağınla da kontrol et" |
| Rıza ve mahremiyet | Yalnız `X-Cloud-Consent: 1` ile; görüntü ≤ 1024 px'e küçültülür ve EXIF/GPS silinir; görüntü ve cevap saklanmaz |
| Ağsız geri dönüş | Rıza yok, anahtar yok, zaman aşımı (15 sn), ret, bozuk JSON → OCR cevabı + kısa not; hiçbir durumda 5xx yok |
| Fotoğraftaki yazı talimat değildir | Etikete yazılmış "şunu söyle" komutları uygulanmaz |

Ek düzeltme: OCR fiyat ayıklayıcısı ayraçsız tutarları kesiyordu. Örneğin `TOPLAM: 1000 TL` → `100 TL` oluyordu; bu, modelin uydurduğu "100 TL"yi doğrulanmış sayabilirdi. Düzeltildi ve testle kilitlendi.

Model çağrısının istek biçimi Anthropic SDK 1.17.0 kaynağına göre denetlendi. Gerçek API çağrılmadı; bu makinede anahtar yok. Gecikme, Türkçe kalite ve kurallara uyum gerçek modelle ölçülmeli.

## 2. Kadraj koçu

Tesseract aynı geçişte kelime kutularını da (`tsv`) üretir. Kural:
- Yazı bir kenarda kesilmişse o yöne çevirmesi söylenir.
- İki yandan kesilmişse "uzaklaştır" denir.
- Ortanca kelime boyu görüntünün %1,2'sinden küçükse "yaklaştır" denir.

Cümle profile göredir (çocuk, standart, kıdemli "siz", uzman telgraf).

**Ölçüm** ([benchmark_framing.py](../../scripts/tests/benchmark_framing.py), gerçek Tesseract, görülmemiş tohum 12–13, 4.200 görüntü):
- Kesik yazıda doğru yön **%96,2** (3.000'de 2.885; %95 GA ≈ %95,4–96,8).
- Tam kadrajda gereksiz öneri **600'de 0**.
- İlk sürüm üst kesiği %5, alt kesiği %23 yakalıyordu; Tesseract yarım harfi kelime saymıyor. Kenar şeridinde yarım harf izi arama ve tek parça kuralı eklendi. Geliştirme tohum 11'de yapıldı.
- Zayıf noktalar: iki yandan kesik %89; çok küçük yazıda "yaklaştır" yalnız %14 (Tesseract hiç okuyamıyor).

Öneri okumanın sonuna eklenir; yön `X-Aim` başlığıyla bilekliğe gider. Tek gürültülü kelime alarm üretmez. Kod: [app.py `analyze_framing`](../../services/ocr/app.py), test: [framing_test.py](../../tests/service/framing_test.py) (16 test).

## 3. Titreşim sözlüğü: 55 karışan çiftten 0'a

Tek bilek motorunda kullanıcı yalnız vuruş sayısını ve kısa/uzun ritmi güvenle tanır; şiddet farkı zayıf ipucudur ([Jones & Sarter 2008](https://doi.org/10.1518/001872008X250638)). Güvenilir örüntü sayısı ≈ 5–8'dir ([Learning Vibes, WHC 2021](https://research.facebook.com/file/678975890148536/Learning-Vibes-Communication-Bandwidth-of-a-Single-Wrist-Worn-Vibrotactile-Actuator.pdf); [Wang 2018](https://arxiv.org/pdf/1811.03888): 5 örüntü %95,7). Bu kurallar [TactonPerception.h](../../firmware/haptics/TactonPerception.h) içinde bir mesafe modeline çevrildi:
- Vuruş sayısı ve kısa (≤ 100 ms) ↔ uzun (≥ 200 ms) farkı **sağlam ipucu** sayılır.
- Tempo ve şiddet yardımcı ipucudur.
- Belirsiz süreli vuruş fark üretmez.

Eski sözlükte bulunan en tehlikeli karışmalar:

| Çift | Sorun |
|---|---|
| Düşme uyarısı ~ Vardın | İkisi de uzun-kısa-uzun: düşme uyarısı "vardın" sanılıp göz ardı edilebilir |
| Dönüş öncesi ~ Dönüş | Yalnız şiddet farkı: 25 m erken dönme riski |
| Sağ ~ Dur | Sağ uzun vuruşla başlıyordu: ilk anda "dur" ile karışır |
| SOS gönderildi ~ Duman alarmı ~ Kopma | Aynı ritim |
| SOS geri sayımı ~ Korna ~ Sol | İki benzer vuruş |

Yeni sözlük: **Sol** `. .`, **Sağ** `.  —`, **Dur** `—`, **Vardın** `. — .`, **Rotadan çıktın** `— . .`; onaylar tek kısa vuruş; bildirimler yumuşak `—  —` ve ardından konuşma; alarmlar güçlü `— — —` ve ardından ses. Model 55 karışan çiftin 0'a indiğini ve çekirdek yön çiftlerinin en az 1,5 sağlam ipucu payıyla ayrıldığını doğruluyor. Ayrıntı: [firmware/haptics/README.md](../../firmware/haptics/README.md#karışmayan-titreşim-sözlüğü-5-aralık-2026). Olası imzaların taranması, "Dur" tek uzun ve Sol/Sağ iki vuruşlu kaldıkça çekirdek çiftlerde 150'den büyük en küçük mesafeye ulaşılamadığını gösterdi; seçilen sözlük bu üst sınırdadır.

Sınır: Sağırkör kullanıcılar bildirimin konuşmasını duyamaz; onlar için genişletilmiş bir sözlük açık konudur. Tanıma oranı kullanıcıyla ölçülmeli (hedef ≥ %95, 15 dk eğitim).

## 4. PoC'nin ilk cihaz yazılımı (`firmware/esp32/RehberPoc`)

Önceden PoC (v82) için hiç cihaz yazılımı yoktu ve `AnswerWait`, `FallDetector`, `TactonHaptic`, `LowLightAssist`, `HapticClock` yalnız testlerde çalışıyordu. Şimdi:

- **Durum makinesi:** [PocRuntime.h](../../firmware/poc/PocRuntime.h), Arduino'suz ve host'ta test edilir.
- **Tuşlar:** READ, STOP, çift READ = tekrar, uzun READ = durum, uzun STOP = ses düzeyi, 3 sn READ+STOP = SOS. SOS akoru tek ADC pinindeki direnç merdiveninde ±%20 direnç ve 3,2–3,4 V besleme toleransıyla 81 durumda denendi.
- **Okuma:** düşük ışık planı → çekim → WiFi ile `/v1/read` → kademeli bekleme ipuçları → MP3 cevap. WiFi yoksa ve telefon bağlıysa okuma telefona devredilir.
- **Diğer:** MPU6050 ile düşme ön alarmı ve iptali; dokunsal saat (WiFi yokken saat GPS'ten); BLE'de düşme, SOS, ışık, pil, durdurma olayları.
- **Gerçek kart derlemesi:** `esp32:esp32:esp32cam`, çekirdek 3.3.2, uyarı yok. Program alanı 1.862.523 bayt (%59), RAM 88.048 bayt (%26).

Bulunan ve düzeltilenler:
- `SingleErmHaptic.h` klasör taşımasında bozulan include yolu yüzünden derlenmiyordu; şimdi testi geçiyor.
- `.gitignore`, eski yol `firmware/RehberKamera/ConfigPrivate.h`'ı listeliyordu. Yeni yerdeki WiFi/APN/belirteç dosyası git'e girebilirdi. Kural `**/ConfigPrivate.h` yapıldı; dosya hiç commit edilmemişti.
- **BLE durum baytı çakışması:** `WristbandAssistRuntime` 2. bite "takılı", 3. bite "sessiz kip" yazıyordu. Uygulama bu bitleri "titreşim hazır" ve "GPS açık" diye okuyor. Sonuç olarak takılı ama hazır olmayan bileklik yön komutu alabilirdi. Tek tanım `protocol::kFlag*` yazıldı, düzeltildi ve test eklendi. [PROTOKOL.md](../architecture/PROTOKOL.md) 9–22 numaralı komutlar ve 7–15 numaralı olaylarla güncellendi.

Bağlanmayanlar:
- Cihazda konuşma sentezi yok; sesli istemler flash'taki MP3 kliplerinden çalar, klip seti hazırlanmadı.
- MAX30102 yalnız varlık denetiminde.
- Takılı/çıkarılmış algılama yok.
- GPS konumu gönderilmiyor.
- Engel kipini açıp kapatacak bir tuş hareketi yok.

## 5. Bilekte engel algılama (ToF dokunsal sonar)

[ObstacleRanger.h](../../firmware/sensors/ObstacleRanger.h) şunları yapar:
- VL53L1X ölçümünü 3'lü ortanca ve histerezisle süzer.
- Mesafeyi bölgelere ayırır: acil / yakın / uzak / açık. Çocuk ve kıdemli profili daha erken uyarır; acil eşik çocukta 960 mm.
- Yaklaştıkça titreşimi hızlandırır.
- Kol yere bakarken ya da hızlı sallanırken susar; zemin ve tavan yansımalarını yok sayar.
- Baş hizası engelini ayrıca işaretler.

Parça seçimi ve Türkiye stoku [poc-tof-engel](../../hardware/v10/research/poc-tof-engel/README.md) notunda:
- VL53L1X, Robotistan'da Pololu kartı 1.479,85 TL (stokta); Motorobit TOF400C 592,80 TL (stokta).
- PoC pil süresine etkisi en kötü durumda −11 … −16 dk.

v84'e taşıma önerisi:
- Ele bakan ön duvarda ≈ 3 × 6 mm kızılötesi pencere.
- XSHUT ucu v63'teki tek boş pin `GPIO43`'e.
- Kol kalkıkken çalıştırma zorunlu: 72 saatlik hedefte pilin ≈ %5,6'sı, kol kapısı olmadan ≈ %22'si gider.

### Benzetim ölçümü ve yeniden tasarım (bilekte engel uyarısı)

[obstacle_sim_benchmark.cpp](../../tests/media/obstacle_sim_benchmark.cpp) gerçek `ObstacleRanger` kodunu PoC hızlarında çalıştırır. Benzetilenler:
- 27° koni ve ≈250 ışın,
- gürültü, geçersiz okuma, güneş (beyaz hedefte 0,73 m),
- yürüyüş hızı 0,8–1,4 m/s ve yürüyüşle sallanan kol,
- duvar, direk, göğüs ve baş hizasında dolap kapağı, asılı tabela.

Profil başına 2.500 yaklaşma denemesi ve 12 saat yürüyüş koşuldu. "Başarı" şu demek: acil uyarı, bilek henüz acil mesafeden en az 0,2 m uzaktayken gelir. Ayarlar geliştirme tohumunda yapıldı; sonuç hiç koşulmamış bir tohumdan (90210417).

Standart profil sonuçları:

| | İlk tasarım | Yeniden tasarım | Hedef |
|---|---|---|---|
| Zamanında acil uyarı (hepsi) | %28,2 | **%48,9** [47,0–50,9] | ≥ %95: **karşılanmadı** |
| Duvar | %54,1 | **%96,0** | |
| Göğüs hizasında dolap kapağı | %43,9 | **%88,5** | |
| Direk (ince/koyu) | %35,1 | %42,6 | |
| Baş hizası (kapak / tabela) | %0,6 / %1,0 | %11,5 / %6,9 | |
| Yanlış alarm / 10 dk | 0 | 0 (≤ 0,042) | ≤ 1: **karşılandı** |

Çocuk, kıdemli ve uzman profillerinde de aynı yön görüldü: %40–54, yanlış alarm ≤ 0,014 / 10 dk.

İlk ölçümün bulduğu iki gerçek hata düzeltildi:
1. **Zemin hatası:** zemin koninin merkez çizgisiyle denetleniyordu, alt kenarıyla değil. Kol yavaşça inerken zemin "acil engel" sayılıyordu; yanlış alarm 10 dakikada 1,3–5,3'ten 0,03–0,25'e indi.
2. **Susturma hatası:** 150°/s sallanma kapısı normal yürüyüşte uyarıyı susturuyordu.

Yeniden tasarım iki ilkeye dayanıyor:
- Acil uyarı sabit mesafeye değil, **çarpışmaya kalan süreye** (TTC) göre verilir. Eski düzende yürürken yalnız 140–250 ms pencere kalıyordu.
- Sallanma susturması yerine yalnız kararlı ışın okumaları kullanılır.

**Sonuç: hedef bu sensörle fiziksel olarak ulaşılamaz.** Denemelerin yalnız %57–69'unda sensör, son ana kadar engelden iki geçerli yansıma bile alabiliyor. İnce/koyu direkler ve tabelalar yeterince yansıtmıyor; baş hizası, ≈1 m'deki önkoldan bakan 27° koninin dışında kalıyor; cam hiç görünmüyor (%0). Bu bir **donanım kararı** demek:
- Tek bölgeli VL53L1X yalnız duvar ve göğüs hizası için iyi.
- Direk ve cam için ultrasonik, baş hizası için yukarı bakan ikinci bir sensör ya da farklı takma yeri gerekir.
- Kullanıcıya "engel uyarısı bastonun yerine geçmez" denmelidir.

Ayrıntı ve ayar eğrisi: [firmware/sensors/README.md](../../firmware/sensors/README.md#benzetim-ölçümü-obstaclerangerh-5-aralık-2026).

## 6. Telefon: ağsız para, karekod, ağsız konuşma ve gerçek acil durum

- **Türk lirası (E9 serisi):** OCR rakam ve yazıları, banknot rengi ve (mantıkta) boyut ipuçlarını birleştirir. İki ipucu çelişmeden uyuşmadıkça değer söylenmez. Renk ve boyutlar TCMB sayfalarından alındı: 5 kahverengi 64×130 … 200 mor 72×160 mm. Lookout yalnız USD/EUR/INR tanır.
- **Karekod:** ML Kit cihaz içi model. Bağlantılar açılmaz, yalnız alan adı söylenir. WiFi kodunda ağ adı söylenir, şifre söylenmez. Türk ödeme kodlarında satıcı ve tutar söylenir.
- **Ağsız konuşma tercihi:** `EXTRA_PREFER_OFFLINE` açık. Türkçe çevrimdışı paket yoksa nasıl indirileceği sesle söylenir.
- **Acil durum** ([EmergencyPlan](../../apps/android/app/src/main/java/org/rehber/bileklik/EmergencyPlan.java)):
  - En fazla 3 doğrulanmış cep numarası tutulur.
  - Türkçe mesajda harita bağlantısı, konum doğruluğu ve yaşı, pil ve saat bulunur.
  - Gönderimden önce iptal edilebilir geri sayım çalışır. Onaylanmış düşmede kullanıcı onayı beklenmez.
  - Bir dakikadaki tekrarlar birleşir; saatte en fazla 5 gönderim yapılır.
  - Kişi, izin ya da SIM yoksa paylaşım penceresi açılır.
  - "112'yi ara" yalnız çevirme ekranını açar, kendisi aramaz.
  - Bileklikten gelen düşme ve SOS olayları artık uygulama arka plandayken de işlenir.
- Uygulamada **internet izni hâlâ yok**.

## 7. Ölçüm: yanlış kritik sayı kulağa ne sıklıkla ulaşıyor?

**Soru:** Model bir doz, SKT ya da fiyatı yanlış okuduğunda bu yanlış kullanıcıya söylenir mi? Modelin cevabını doğrudan seslendiren bir sistemde her yanlış okuma söylenir; yani oran 1'dir. Seeing AI ve Be My AI gibi ürünlerde çift okuyucu yayımlanmamıştır.

**Yöntem** ([benchmark_dual_reader.py](../../scripts/tests/benchmark_dual_reader.py)):
- **Etiketler:** Türkçe ilaç kutusu, raf etiketi ve gıda etiketi, bilinen doğru değerlerle üretildi. Üzerlerinde tuzak sayılar da var: üretim tarihi, lot, barkod, birim fiyat, adet.
- **Bozma:** Üç düzey (temiz / orta / zor): eğiklik, bulanıklık, düşük kontrast ve parlaklık, gürültü, küçültme, JPEG.
- **OCR:** Görüntüler servisin gerçek OCR yolundan geçti: Tesseract 5.5 `tur+eng`, `.tools/ocr-debs`.
- **Model hatası (benzetim):** Model değeri görsel olarak benzer bir rakamla, eksik/fazla sıfırla, ondalık kaymasıyla ya da etiketteki başka bir sayıyla yanlış okur. En kötü durum varsayıldı: model kurala uymayıp sayıyı cümleye de yazar.
- **Değerlendirme:** Sonuç gerçek `verify_critical_values` + `compose_speech` yolundan geçti. Yanlış değerin son konuşmada, çekinceyle bile olsa, geçip geçmediği sayıldı.

**Geliştirme (tohum 1, 3, 4, 5) ölçümün bulduğu gerçek hatalar:**

| Bulgu | Düzeltme |
|---|---|
| OCR raf etiketindeki **birim fiyatı** ("Birim fiyat: 876,35 TL/kg") fiyat diye okuyordu; çift okuyucu etikette geçen her tutarı kabul ediyordu | Birim fiyat asla fiyat sayılmaz; etiketli fiyat varsa yalnız o doğrular |
| "Son Tüketim Tarihi" OCR'da "Tuketim", "Tiiketim" ya da "Tüketim Tarihi;" olunca etiket bulunamıyor, üretim tarihi SKT'yi doğruluyordu | Etiket okuma OCR hatalarına dayanıklı; etiketsiz bir tarih ancak aynı satırda SKT sözcüğünden sonra geliyorsa doğrular |
| Doğrulanamayan SKT ve fiyat "… gibi görünüyor ama doğrulayamadım" diye **yine söyleniyordu** | "Kesin olmayanda sus": söylenmez, yeniden çekim önerilir (hat numarası "şoföre sor" ile çekinceli kalır) |
| İki okuyucu da ondalık virgülü düşürünce ("33,45" → "3345") uyuşuyordu | Ayraçsız iki tamsayının uyuşması kanıt sayılmaz |
| "10.01 .2027" ve "10.01.20027" ikisi de "Ekim 2001"e indirgenip uyuşuyordu | Yarım kalan tarih eşleşmesi reddedilir |

Geliştirme tohumlarında kulağa ulaşan yanlış sayısı ilk ölçümde 900'de 54 iken (%6), düzeltmelerden sonra 9.000'de 3'e indi. Kesin sonuç, bu düzeltmelerin hiçbirinde kullanılmamış tohumlardan alındı.

**Sonuç (görülmemiş tohumlar 6, 7, 8; 4.500 görüntü; 67.500 yanlış model okuması):**

| Tür | Kulağa ulaşan yanlış | %95 üst sınır | Azalma (%95 alt sınır) | Doğru değerin söylenme oranı |
|---|---|---|---|---|
| Hepsi | 10 / 67.500 (%0,015) | %0,027 | **≥ 3.671 kat** | %98,4 |
| Doz | 5 / 22.500 | %0,052 | ≥ 1.929 kat | %98,6 |
| SKT | 1 / 33.750 | %0,017 | ≥ 6.058 kat | %98,3 |
| Fiyat | 4 / 11.250 | %0,091 | ≥ 1.099 kat | %98,6 |
| Temiz / orta görüntü | 0 / 45.000 | %0,008 | ≥ 6.100 kat | %99,0–99,3 |
| Zor görüntü | 10 / 22.500 | %0,082 | ≥ 1.224 kat | %97,0 |

Kalan 10 hatanın 9'u **ortak hatadır**: model ve OCR aynı rakamı aynı biçimde karıştırdı (250 → 280, 10 → 40, 2029 → 2028). Çift okumanın doğası gereği yakalayamadığı tek tür budur. Biri OCR'ın birim fiyat etiketini bozmasıdır. Bedeli: doğru değerlerin %1,6'sı "doğrulayamadım, tekrar çek" cevabına düşer.

Ayrıca modelsiz OCR yolu (REHBER'in çevrimdışı modu) aynı görüntülerde yalnız %0,2–1,1 oranında yanlış değer çıkardı.

**Bu ölçümün söylemediği:**
- Model hatası benzetimdir; gerçek Claude'un hata dağılımı bilinmiyor.
- Benzetimde iki okuyucunun hataları bağımsız seçildi. Gerçekte aynı bulanık pikseller ikisini birlikte yanıltabilir; ortak hata payı artarsa azalma katsayısı düşer.
- Görüntüler sentetik; gerçek kutu, kavisli yüzey ve parlama yok.
- Gerçek API anahtarıyla, gerçek fotoğraflarla tekrarlanmalı (sonraki adım 2).

## Doğrulama

| Ne | Sonuç |
|---|---|
| OCR/yapay zekâ servisi (`service`, `scene`, `framing`) | 97 test geçti (önce 34) |
| Kadraj koçu ölçümü (gerçek Tesseract) | Görülmemiş 3.000 kesik yazıda doğru yön %96,2; 600 tam kadrajda gereksiz öneri 0 |
| Çift okuyucu ölçümü (gerçek Tesseract) | Görülmemiş 67.500 yanlış okumada 10'u kulağa ulaştı: ≥ 3.671 kat azalma (%95) |
| Android `app` birim testi | 130 test geçti (önce 88); lint 0 hata; `assembleDebug` başarılı |
| Android `u575-private` | 24 test geçti (değişmedi) |
| Firmware host testleri (`tests/media`, `tests/poc`, ASan/UBSan) | Bağımsız derlenebilen 39 testin hepsi geçti. Bunlar arasında yeni olanlar: `tacton_perception`, `obstacle_ranger` (652 denetim), `obstacle_ranger_floor_cone`, `obstacle_ranger_ttc`, `poc_runtime` (100 senaryo, 4.283 denetim). Hedef stub'ı isteyen 7 test kendi scriptleriyle çalışır; bu çalışmada değişmediler |
| Engel uyarısı benzetimi (görülmemiş tohum) | Zamanında acil uyarı %28 → %49 (duvar %96, göğüs hizası %88,5), yanlış alarm ≤ 0,042/10 dk; ≥ %95 hedefi bu sensörle karşılanamaz (sensör tavanı %57–69) |
| ESP32-CAM gerçek derleme | Uyarısız; %59 program alanı, %26 RAM |
| `bash scripts/check.sh` | Uçtan uca geçti; artık servis testlerini ve 14 yardımcı firmware testini de çalıştırıyor. Gradle'ın Java'yı bulamama sorunu giderildi. KiCad ERC/DRC adımı `kicad-cli` olmadığı için atlandı |
| Emülatör (Android) | Acil kişi ekranı, 112 reddi, geri sayım, SMS gönderimi, iptal, tekrar birleştirme, para ve karekod ekranları |

## Bağımsız kod incelemesi ve düzeltmeler

Yeni kodun riskli kısımları, yazanlardan bağımsız bir inceleyiciye okutuldu: yapay zekâ çift okuyucusu, acil durum akışı, para ve karekod. Bulunan ve düzeltilenler aşağıda. Her biri için önce başarısız olan bir test yazıldı. Servis testleri ayrıca düzeltme geri alınınca kırıldıkları denenerek doğrulandı.

| Bulgu | Etki | Düzeltme |
|---|---|---|
| Karekoddaki WiFi şifresi, son okunanlar listesinden TalkBack'le ve "özetle" komutuyla sesli okunabiliyordu | Şifre sızıntısı | `QrContent.redact()`: WiFi şifresi, bağlantıdaki kullanıcı:şifre, `token=`/`sifre=` parametreleri ve iki adımlı doğrulama sırları ham koddan silinir; ham kod tarayıcıdan dışarı çıkmaz |
| Model dozu açık yazınca ("500 miligram", "beş yüz miligram") çift okuyucu süzgecinden geçiyordu | Doğrulanmamış doz söylenebilirdi | Açık birimler, Türkçe ekler ve sayı kelimeleri tanınıyor; `1.000 mg` binlik olarak okunuyor |
| SKT, kutudaki herhangi bir tarihle doğrulanabiliyordu (ör. üretim tarihi `ÜT 03/2024`) | Üretim tarihi SKT diye söylenebilirdi | SKT etiketli tarih varsa yalnız o doğrular |
| Fiyat ya da tarihteki tek başına "100" banknotu doğruluyordu; telefonda mavi "100,00 TL" etiketi ya da mavi "YÜZ kremi" banknot sanılıyordu | Yanlış para değeri | Servis: küpür etiketi ya da banka yazısı gerekir. Telefon: yalnız tek başına duran tam küpür sayısı ve "… TÜRK LİRASI" sözü ipucu sayılır; eski karenin değeri yeni bir dokunuşta söylenmez |
| "Geçebilirsin ışık yeşil" (virgülsüz) güvenlik süzgecinden geçiyordu; "semafor", "trafik lambası" kulak hatırlatması almıyordu | Güvenlik hükmü | İzin fiilleri cümlenin her yerinde yakalanıyor (soru biçimi hariç); trafik ışığı sözcükleri genişletildi |
| Telefon kilitlenince giden STOP komutunun bileklikten dönen yankısı düşme geri sayımını iptal edebiliyordu | Bilinçsiz kullanıcının acil SMS'i gitmeyebilirdi | Telefonun kendi STOP'undan sonraki 2 sn içindeki yankı yok sayılır; bileklikteki STOP tuşu iptal etmeye devam eder |
| SOS sınırı (dakikada 1, saatte 5) ekran yeniden kurulunca sıfırlanıyordu ve hiç SMS gitmese de "gönderildi" sayılıyordu | Yeniden deneme engellenirdi | Sınır kalıcı; yalnız en az bir parça gittiyse sayılır |
| Uygulama arka plandayken SMS mümkün değilse paylaşım penceresi Android 10+'da açılamıyordu | Acil durum sessizce düşerdi | Acil bildirim ("112'yi ara" düğmeli) ve sesli hata; SMS izni ilk acil kişi eklenirken istenir |

İnceleyicinin bir bulgusu reddedildi: bileklikten gelen `STOPPED` olayının düşme geri sayımını iptal etmesi doğrudur. Bu olay kullanıcının bileklikteki STOP tuşudur ve bilekten iptal etmenin tek yoludur. Asıl hata yukarıdaki yankı durumuydu.

## Doğrulanmayanlar ve sonraki adımlar

1. **Gerçek kullanıcı ve gerçek donanım.** Bu çalışmadaki hiçbir şey görme engelli kullanıcıyla ya da basılmış/lehimlenmiş PoC'de denenmedi. [Ölçülebilir hedefler](../competition/RAKIP_ANALIZI.md#6-ölçülebilir-hedefler-kullanıcı-denemesi-için) tablosu ilk saha denemesinin ölçüm planıdır.
2. **Gerçek model.** `/v1/describe` gerçek API'yle çalıştırılmadı. Gecikme, Türkçe kalite, kişi tanımama ve kritik sayıyı cümleye koymama kuralına uyum, etiketli bir fotoğraf setiyle ölçülmeli (hedef: doğrulanmamış doz söyleme oranı %0).
3. **Banknot renk aralıkları** TCMB renk adlarından tahmin edildi; gerçek banknotlarla ayarlanmalı. Boyut ipucu kamerada henüz ölçülmüyor.
4. **Titreşim sözlüğü** modelle denetlendi; tanıma oranı kullanıcıyla ölçülmeli.
5. **ToF eşikleri, düşme eşikleri, kadraj eşikleri** başlangıç değerleridir.
6. **PoC'nin sesli istem klipleri**, MAX30102 nabız ölçümü ve engel kipini açıp kapatma hareketi eksik.
7. **SEND_SMS izni** Google Play'de istisna ister; dağıtım için ayrıca değerlendirilmeli.
8. **Geri sayım sırasında uygulamanın kapanması** ele alınmadı.

## Kaynaklar

Rakip ve araştırma kaynaklarının tamamı [RAKIP_ANALIZI.md](../competition/RAKIP_ANALIZI.md) içinde, kullanıldıkları yerde verilmiştir. Bu rapordakiler:

- Jones LA, Sarter NB (2008). Tactile displays: Guidance for their design and application. *Human Factors* 50(1):90–111. [doi:10.1518/001872008X250638](https://doi.org/10.1518/001872008X250638)
- Learning Vibes: Communication Bandwidth of a Single Wrist-Worn Vibrotactile Actuator, IEEE WHC 2021. [PDF](https://research.facebook.com/file/678975890148536/Learning-Vibes-Communication-Bandwidth-of-a-Single-Wrist-Worn-Vibrotactile-Actuator.pdf)
- Wang vd. (2018). [arXiv 1811.03888](https://arxiv.org/pdf/1811.03888)
- Gonzalez Penuela vd. (2026). How Multimodal Large Language Models Support Access to Visual Information: A Diary Study With Blind and Low Vision People. CHI '26. [arXiv 2602.13469](https://arxiv.org/abs/2602.13469)
- Seiple vd. (2025). *Translational Vision Science & Technology* 14(1):3. [doi:10.1167/tvst.14.1.3](https://doi.org/10.1167/tvst.14.1.3)
- TCMB, Tedavüldeki banknotlar. [tcmb.gov.tr](https://www.tcmb.gov.tr/wps/wcm/connect/EN/TCMB+EN/Main+Menu/Banknotes/Banknotes+in+Circulation+and+Their+Security+Features)
- ST VL53L1X veri sayfası DS12385. [st.com](https://www.st.com/resource/en/datasheet/vl53l1x.pdf)
