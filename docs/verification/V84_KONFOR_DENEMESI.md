# v84 "hissedilmez" bileklik — bilekte doğrulama protokolü

Hedef: "Kullanıcı bilekliğin kolunda olduğunu hissetmemeli." Bu hedef CAD ve hesapla gösterilemez. [2026-12-04 raporundaki](../incidents/2026-12-04-hissedilmeyen-bileklik-ergonomisi.md) model sonuçlarına göre (6 Aralık 2026 yeniden koşumu, `wear-comfort.json`) 45 bileğin 45'inde de tepe basınç 4,3 kPa altında (en kötü 4,27 kPa; 4 Aralık ara sonucu 44/45 idi). Bu sonuçların bilekte, insanlarla ölçülmesi gerekir. Bu belge o denemenin adımlarını, aletlerini ve geçme ölçütlerini verir.

Deneme iki aşamalıdır:

1. **Konfor maketiyle (elektronik gelmeden).** Bu aşama biçimi, basıncı, kütleyi, sallanmayı, takıp çıkarmayı ve beden seçimini sınar.
2. **Çalışan prototiple.** Bu aşama sıcaklığı, titreşimi ve kayış oturuşu uyarılarını sınar.

## 0. Etik ve izin (denemeden önce)

- İnsan katılımcı olduğu için okulun etik/izin süreci tamamlanmalı. 18 yaşından küçük katılımcılar için veli onamı alınmalı.
- Onam formu sesli okunur ve büyük punto/Braille kopyası verilir. Katılımcı istediği an bırakabilir; veriler adsız tutulur (katılımcı kodu).
- Bilinen cilt alerjisi, açık yara, dolaşım sorunu veya nöropati nedeniyle bilekte his kaybı olan katılımcılar basınç aşamasına alınmaz. Nöropati titreşim eşiği için ayrıca kaydedilir.
- Her oturumdan sonra cilt kontrol edilir. 10 dakikada geçmeyen kızarıklık veya iz görülürse o katılımcının denemesi durdurulur.

## 1. Malzeme

| Malzeme | Ayrıntı |
|---|---|
| Konfor maketi (7 beden: 3XS, XXS çocuk + XS–XL) | [maket.json](../../mechanical/v84-hissedilmez/maket.json): STL yolu ve dilimleyicinin doğruladığı doluluk. PETG, `REHBER-PETG-0.4mm.ini`, proksimal uç tablada, desteksiz. Basılan maket tartılır; gerçek bileklik kütlesine ±0,3 g eşit olmalı. |
| Kayış | 22 mm standart yaylı pim; esnek örgü cırtlı kayış ("sport loop"). Metal toka yok (klavyede bilek altı sert çıkıntı 0 mm). Çocuk bedenlerinde (3XS/XXS) 15–25 N hızlı ayrılan (breakaway) güvenlik bağlantısı dinamometreyle doğrulanır. |
| Beden tarağı | [stl/beden_taragi.stl](../../mechanical/v84-hissedilmez/stl/beden_taragi.stl): her bedenin kendi alt yüz kirişine uyumlu yedi plaka (çocuk plakaları çizgili: 1 çizgi XXS, 2 çizgi 3XS), anahtarlık halkası. |
| Şarj beşiği | Her bedenin kendi "bilek kolu" beşiği (`dock84.scad`, `stl/<beden>/dock.stl`): 150 g çelik bilye balast + kaymaz silikon altlık, konik görmeden geçirme ucu. 3XS/XXS kapalı çocuk kayışı (115 mm) kolun üstünden geçer. |
| Kumpas | Bilek genişliği (kemikten kemiğe) ve derinliği için. |
| Basınç algılayıcı | 3 × FSR 402 (Ø12,7 mm, ≈0,45 mm kalınlık), ESP32 ADC ile okunur; bilinen ağırlıklarla (50/100/200/500 g) kalibre edilir. FSR kalınlığı yerel basıncı artırır; ölçüm bu yüzden güvenli tarafta kalır. |
| Sıcaklık (aşama 2) | 0,1 mm K tipi ısıl çift veya ince NTC; alt yüz ile cilt arasına bantlanır. Ortam sıcaklığı ayrıca kaydedilir. |
| Kayıt şablonu | [v84_konfor_kayit.csv](v84_konfor_kayit.csv) |

Maket notları:
- FDM katman çizgileri cildi tahriş edebilir. Alt yüz ve kenarlar 400–600 kum zımparayla düzeltilir; boya ve kaplama sürülmez.
- Maketin kütlesi (±0,2 g) ve ağırlık merkezi (±0,2 mm) hesapta gerçek bileklikle eşittir ([maket.json](../../mechanical/v84-hissedilmez/maket.json)). Basınç, sallanma ve farkındalık ölçümleri bu yüzden doğrudan gerçek bilekliği temsil eder.

## 2. Beden seçimi

1. Katılımcı beden tarağını kendisi kullanır. Plakaları bilek sırtına, kemiğin bir parmak eni yukarısına sırayla bastırır ve tam oturan plakayı söyler. Süre ve seçilen beden kaydedilir.
2. Refakatçi aynı yerde bilek genişliğini (G) ve derinliğini (D) kumpasla ölçer. Model sırt yarıçapı (G/2)² / (D/2) olarak hesaplanır. Bu yarıçap [v84 README](../../mechanical/v84-hissedilmez/README.md) beden tablosundaki bantla karşılaştırılır.
3. **Ölçüt:** Tarağın seçtiği beden ile modelin bedeni katılımcıların en az %80'inde aynı ya da komşu beden olmalı. Komşu bedende basınç ölçümü iki bedenle de yapılır.

## 3. Basınç (maket)

1. Üç FSR cilde bantlanır: bilek sırtının ortası ve bunun 15 mm sağı ile solu. Maket üstüne takılır.
2. Kayış "altından bir parmak sıkışmadan geçer" sıkılığında kapatılır (rahat). Ardından bir kademe daha sıkılır (sıkı).
3. Her durumda kol masada dinlenirken 60 saniye ortalama ve tepe değeri kaydedilir. Ardından bilek 10 kez bükülüp açılır ve aynı ölçüm tekrarlanır.
4. **Ölçüt (rahat kayış):** Her noktada tepe ≤ 4,3 kPa (32 mmHg), ortalama ≤ 2,7 kPa (20 mmHg). Sıkı kayışta tepe ≤ 8 kPa olmalı ve katılımcı ağrı bildirmemeli.

## 4. Sallanma, kayma, bilek bükümü, tek elle takma ve yaş grupları (maket)

- **Yürüyüşte kayma:** 5 dakika koridorda normal ve hızlı yürüyüş yapılır. Maketin kenarına cilt kalemiyle çizgi çekilir; kayma milimetre olarak ölçülür. **Ölçüt:** ≤ 3 mm.
- **Bilek ekstansiyonu, ulna başı ve beyaz baston / klavye:** Bileklik "bir parmak eni" (yetişkin 15 mm) proksimalde takılır. Katılımcı (a) 2 dakika beyaz baston tutuşu ve ulnar sapmalı tarama, (b) 2 dakika klavyede yazı yazma (bilek altı sert toka baskısı olmamalı), (c) sandalyeden elleriyle kalkma (tam ekstansiyon) yapar. **Ölçüt:** Ulna başı kemiğine ve el sırtına değmemeli; katılımcı "batıyor" dememeli.
- **Yen/kazak takılması:** Kazak ve ceket kolu 10 kez giyilip çıkarılır (eğimli mahremiyet kapağı ve proksimal yön işareti dahil). **Ölçüt:** Yen takılmamalı.
- **Görmeden tek elle yön bulma, takma ve şarj beşiği:** Katılımcı bilekliği bakmadan eline alır, proksimal yön işaretini ve distal kamera/kapak burnunu tanıyarak tek elle doğru yönde bileğine takar (çocuk ve artritli yaşlı için cımbız kuvveti 0 N), çıkarıp kapalı kayışla şarj beşiğine tek elle geçirip geri alır. **Ölçüt:** Yön tanıma ≤ 5 sn (sıfır ters takma); tek elle beşikten alma kuvveti ≤ 5 N, beşik masada kaymamalı.
- **Çocuk (3XS/XXS) ek denetimi:** Bilek çevresi ≤ 125 mm çocuklarda maket bilek çizgisinin +25 mm yukarısında (önkol konik bölgesi) de denenir; taşma ve kenar yüksekliği kaydedilir. Hızlı ayrılan (breakaway) kayış mekanizması el dinamometresiyle çekilerek 15–25 N aralığında açıldığı doğrulanır (insan bileğinde değil, tezgâhta).
- **İleri yaş / ince cilt ek denetimi:** 65+ katılımcılarda 1 kademe gevşek kayış (~1,0 N) koşulu ayrıca kaydedilir; 10 dk sonra cilt izi sıfır olmalıdır.

## 5. Konfor ve farkındalık (maket, sonra prototip)

Konfor Değerlendirme Ölçeği (CRS; Knight ve Baber 2005) altı boyutu sorar: duygu, bağlanma, zarar, algılanan değişim, hareket, kaygı. Her boyut 0–20 arası puanlanır (0 = hiç) ve sesli sorulur. Ölçüm 15. dakikada, 1. saatte ve 4. saatte yapılır.

Ek olarak farkındalık sorusu sorulur. Katılımcı başka bir işle (okuma, yürüme, sohbet) meşgulken, önceden bildirilmemiş rastgele anlarda "Az önce bilekliği düşünüyor muydunuz ya da hissediyor muydunuz?" diye sorulur. Her oturumda 4 kez sorulur.

Karşılaştırma koşulları dengeli sırayla uygulanır:
- (a) v84 maket,
- (b) aynı kütlede düz tabanlı v83 biçimli maket (isteğe bağlı),
- (c) katılımcının kendi saati ya da bandı (varsa).

**Ölçütler (1. saat ve sonrası):**
- CRS her boyutta ortanca ≤ 2.
- Farkındalık sorusuna "hayır" yanıtı ≥ %80.
- Hiçbir katılımcı ağrı ya da uyuşma bildirmemeli.
- Çıkarıldıktan 10 dakika sonra cilt izi kalmamalı.

## 6. Sıcaklık (çalışan prototip)

1. Isıl çift alt yüz ile cilt arasına, nabız adasının 5 mm yanına bantlanır.
2. Ortam 22–26 °C'de 30 dakikalık senaryo çalıştırılır: her dakika bir okuma (kamera + ışık + OCR yüklemesi), 5 dakikada bir LTE konum gönderimi, sürekli BLE.
3. `ComfortGuard` seviyeleri ve bildirimleri kayıtla karşılaştırılır.
4. **Ölçüt:** Cilt tarafı ≤ 40 °C. 41 °C'ye yaklaşırsa `ComfortGuard` kamerayı kapatmış olmalı. Bilekte şarj başlamamalı.

## 7. Titreşim, akustik ve az ışık parlama denetimi (çalışan prototip)

1. `PerceptionStaircase` her katılımcıda otururken çalıştırılır; eşik kaydedilir. Eşik 1000'de kalıyorsa (`ceilingHit`) kayış, yer ve nöropati durumu kontrol edilir.
2. Kişiye ayarlı taktonlar 5 dakikalık yürüyüşte 20 kez rastgele çalınır. Aynı sırada sessiz odada (30 cm mesafeden) tuş kapağı veya mahremiyet kapağı kaynaklı zırıltı/tıkırtı dinlenir.
3. **Az ışık ve parlama-önleyici difüzör:** Loş odada (< 20 lüks) parlak kaplamalı Türkçe ilaç kutularında 15–25 cm mesafeden 10 okuma yapılır; buzlu difüzör + gömülü siperle ayna parlaması (overexposed/glare) oranı ve `VisibilityBeacon` görünürlüğü kaydedilir.
4. **Ölçüt:** Güvenlik taktonlarının %100'ü, yön taktonlarının ≥ %95'i fark edilmeli; katılımcı ≥ 4/5 puanla "irkiltmedi" demeli; tuş/kapak zırıltısı olmamalı; parlak ilaç kutusunda parlama kaynaklı okuma başarısızlığı ≤ %10 olmalı.

## 8. Kayıt ve rapor

- Her katılımcı ve koşul [v84_konfor_kayit.csv](v84_konfor_kayit.csv) dosyasına bir satır olarak işlenir.
- Sonuçlar modelle karşılaştırılır: ölçülen tepe basınç ile `wear-comfort.json` içindeki aynı bedenin tahmini.
- Model ile ölçüm arasındaki fark ≥ 1,5 kPa ise doku sertliği varsayımı (15 kPa/mm) güncellenir ve `wear_comfort_check.py` yeniden çalıştırılır.
- Pilot için en az 8 katılımcı önerilir. Küçük ve büyük bileklerin ikisi de temsil edilmeli; en az 3 katılımcı görme engelli olmalı.

## Geçme ölçütleri özeti

| Ölçü | Ölçüt | Aşama |
|---|---|---|
| Tepe basınç, rahat kayış | ≤ 4,3 kPa | Maket |
| Ortalama basınç, rahat kayış | ≤ 2,7 kPa | Maket |
| Yürüyüşte kayma | ≤ 3 mm | Maket |
| Bilek ekstansiyonu, beyaz baston, klavye | Ele ve ulna başına değmez | Maket |
| Görmeden tek elle yön tanıma ve beşik | ≤ 5 sn, 0 ters takma, beşik kaymaz (≤ 5 N) | Maket |
| Çocuk breakaway kayış ayrılma (tezgâh) | 15–25 N | Tezgâh (3XS/XXS) |
| CRS (6 boyut, 1. saat) | Ortanca ≤ 2 | Maket ve prototip |
| Farkında olmama | ≥ %80 | Maket ve prototip |
| Cilt izi (10 dk sonra) | Yok | Hepsi |
| Cilt tarafı sıcaklık | ≤ 40 °C | Prototip |
| Güvenlik taktonu fark edilme / zırıltı | %100 fark edilme, tuş/kapak zırıltısı yok | Prototip |
| Az ışık parlak ilaç kutusu parlaması | Parlama kaynaklı başarısızlık ≤ %10 | Prototip |
| Beden tarağı – model uyumu | ≥ %80 aynı/komşu | Maket |

Hepsi geçerse hedef bilekte gösterilmiş olur. Biri bile geçmezse ilgili satırın aracı (biçim, beden, yazılım eşiği) düzeltilip deneme tekrarlanır.
