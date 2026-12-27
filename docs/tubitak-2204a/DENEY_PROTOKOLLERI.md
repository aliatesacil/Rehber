# REHBER — Deney protokolleri (2204-A, 2027)

Tarih: 6 Aralık 2026; son değişiklik 27 Aralık 2026. Durum: **plan**. Bu belgede hiçbir deney sonucu yok. Burada yalnız yöntem, ölçüt ve kayıt düzeni var. Ölçütleri ölçümden önce yazıyoruz; sonradan bir ölçütü değiştirirsek raporda nedeniyle birlikte söyleriz.

## Ölçüm öncesi değişiklikler

Bu kayıt, ilk ölçümden **önce** yapılan değişiklikleri gösterir. 21, 22, 26 ve 27 Aralık 2026'da veri şablonlarının hiçbirinde ölçüm satırı yoktu. Hipotezlerin eşikleri (H1: 100 kat ve %90; H2: %95 ve %5; H3: 4,3 kPa) ve A.9'daki geçme ölçütleri **değişmedi**.

| Tarih | Ne değişti | Neden | Etkisi |
|---|---|---|---|
| 11 Aralık 2026 (karar), 21 Aralık 2026 (protokole yazıldı) | Deney A'nın ikinci okuyucusu bulut görsel dil modeli yerine bilgisayarımızda çalışan Gemma 4 E4B (Ollama, `gemma4:e4b-it-q4_K_M`) oldu. H1 metninden "bulut" sözcüğü çıktı. | Üründe bütün model işleri yerele alındı; bulut yolu ve API anahtarı koddan silindi. Ölçülen sistem, ürünün kendisi olmalı. | Fotoğraf dışarı gitmez, istek ücreti yoktur, deney internetsiz yürür. Ekran kartlı bilgisayar gerekir. Sonuç bu model için geçerlidir, bulut modelleri için değil. |
| 21 Aralık 2026 | Yol 1'in tanımı netleşti: **tek** OCR okumasının değeri. Ürünün ikinci OCR okuması ayrı bilgi sütununda (`cevrimdisi_denetim`). | 11 Aralık'ta ürünün modelsiz yoluna ikinci bir OCR okuması eklendi. İkisi karışırsa "tek okuyucu" ölçülmemiş olur. | Yol 1, duyarlılık analizindeki OCR hata oranının (o) tam karşılığıdır. |
| 21 Aralık 2026 | Yol 1'de karekod okuyucu kapatıldı. | Ürün 11 Aralık'tan beri son kullanma tarihini ilaç karekodundan da okuyabiliyor; bu deney yazı okumayı ölçüyor. | Karekodlu kutular da yazıdan okunur. |
| 21 Aralık 2026 | Çekim, toplanmış prototip yerine gerekirse masa düzeneğinde yapılır: aynı model kamera kartı, 1600 × 1200, JPEG kalitesi 12, flaş kapalı. | 21 Aralık'ta basılmış kasa ya da toplanmış prototip kaydı yok. | Raporda "prototiple aynı model kamera kartı, masa düzeneği" yazılır. Bilekten kullanım sonucu gibi sunulmaz. |
| 21 Aralık 2026 | Hazırlık, çekim, odak denemesi ve üç yol için betikler tanımlandı (A.6). | Elle `curl` ve elle aktarım hem uzun hem hataya açık. | Ölçülen büyüklükler aynı. |
| 21 Aralık 2026 | Beklenen örneklem düzeltildi: ≈70 değer ve ≈630 gözlem yerine en çok 55 değer ve 495 gözlem. Ürün sayısı ve türleri aynı. | İlk hesap, yazılı ürün düzeniyle (15 ilaç, 10 gıda, 5 raf) uyuşmuyordu. | Hiç hata görülmezse 3/n üst sınırı %0,48 değil %0,61 olur. |
| 22 Aralık 2026 | Üründe hiç olmayan bir değerin söylenmesi (ör. raf etiketinde son kullanma tarihi) ayrıca sayılıyor (A.8). Bunun için altın standart formu her üründe üç değer türünü de soruyor. `dogru_mu` kararı, yolu göstermeyen bir kopyada bir betikle toplanıyor. | Sentetik karelerle yapılan 21 Aralık provasında model, raf etiketindeki değişim tarihini son kullanma tarihi diye söyledi. Altın değeri olmadığı için bu hata hiçbir satırda sayılmıyordu. | Ana sonuçların tanımı, örneklem ve A.9 ölçütleri aynı. Yeni sayım ayrı satırda raporlanır. |
| 22 Aralık 2026 | Yol 1, ikinci OCR okuması **kapalı** bir sunucu örneğinden okunuyor. Ürünün kararı (`cevrimdisi_denetim`) aynı kareyle ayrı bir örneğe soruluyor. | Kod incelemesi buldu: ikinci okuma açıkken sunucu, iki okumanın ayrıldığı değeri yanıttan siliyor. Yol 1 bu değerleri "okunmadı" yazacak, tek okumanın hata oranı düşük çıkacaktı. | Yol 1'in 21 Aralık'ta yazılan tanımı aynı; ölçüm artık ona uyuyor. Ölçüm satırı yoktu. |
| 22 Aralık 2026 | Değer kodu sıra numarası yerine türü taşıyor (`U07-skt`). Okuma, kör kopya ve analiz her satırın altın değerini kilitli listeyle karşılaştırıyor, uymuyorsa duruyor. Okuma ve kör kopya çekim bilgisini (ürün, ışık, açı) de çekim tablosuyla karşılaştırıyor. | Altın değer ya da çekim tablosu okumadan sonra düzeltilirse eski satırlar eski bilgiyle kalıyordu. | Ölçülen büyüklükler ve ölçütler aynı. |
| 22 Aralık 2026 | McNemar'ın yanına ürün düzeyinde bir duyarlılık satırı eklendi (A.8). | Aynı değerin dokuz fotoğrafı bağımsız değil; anlamlı sonuç tek üründen gelebilir. | Ö1 ölçütü aynı. İki düzey çelişirse raporda söylenir. |
| 22 Aralık 2026 | Döner tabla ve açıölçer yerine gerçek boyda basılan masa şablonu kullanılıyor. Punto kartları, altın metinleri ve okunan satırı bulma kuralı bir betikle sabitlendi (A.6.5). Mercek ayarı için ayrı bir kart eklendi. | Protokol kartları ve düzeneği istiyordu, ama basılacak dosya yoktu. Okunan satırı elle seçmek, yola göre farklı davranmaya açıktı. | Uzaklıklar, açılar, punto boyları ve "en küçük okunan punto" tanımı aynı. |
| 22 Aralık 2026 | Deney B'nin tezgâh ölçümleri `REHBER_POC_WEAR_GATE 0` ile derlenmiş yazılımla yapılır; pil süresinin bitişi, cihazın okumayı kapattığı an olarak netleşti (B.4). | 11 Aralık'ta eklenen takılma algısı, masadaki cihazı takılı saymıyor ve boşta işlemciyi yavaşlatıyor. Ölçülen pil süresi bilekteki kullanımdan uzun çıkardı. | Ölçülen büyüklükler aynı. Ölçüm satırı yoktu. |
| 21 Aralık 2026 | Tarihler kaydı: Deney A 22–28 Aralık, Deney B ve C'nin yapılabilen parçaları 28–31 Aralık. | Planlanan haftalarda ölçüm kaydı oluşmadı. | [YOL_HARITASI.md](YOL_HARITASI.md) |
| 26 Aralık 2026 | Tarihler yeniden kaydı: Deney A 26–31 Aralık. Çekim iki günden fazla geciktiği için koşul sayısının azaltılması önerildi (2 ışık × 2 açı × 30 ürün = 120 fotoğraf); kararı ekip kuradan önce yazar. | Ölçüm kaydı hâlâ yok. | [YOL_HARITASI.md](YOL_HARITASI.md) 1.1 ve 1.2; geçme ölçütleri aynı |
| 26 Aralık 2026 | Deney D'nin B0 koşulu için sunucu betiği eklendi (`deney_d_sunucu.py --koc kapali`). | Koçu kapatan bir ayar yoktu. | Deney A'nın donuk okuma kodu değişmedi; B0 ve B1 aynı kodu kullanır |
| 27 Aralık 2026 | Deney A'nın neyi gösterebileceği hesaplandı ve ölçümden önce yazıldı (A.3): %80 güçle görülebilen en küçük model yanlışı. | Fotoğraf sayısı kararı buna bakılarak verilmeli. | Ölçütler aynı. Fark çıkmazsa sonuç "fark gösterilemedi" diye yazılır, "fark yok" diye değil. |
| 27 Aralık 2026 | Çekimde kareyi yalnız boş kâğıt doldurmaz; kutunun kenarı ya da gri fon görünür (A.5). | Sunucunun kontrast ayarı, kareyi dolduran düz beyaz kâğıtta küçük yazıyı silebiliyor (yapay görüntüde görüldü). Okuma kodu donuk olduğu için değiştirilmedi. | Fon zaten planda vardı; kural açık yazıldı. Bu durum ölçülmez ve sınırlılıklara eklendi (A.12). |
| 27 Aralık 2026 | Çekim yarım kalırsa ne yapılacağı yazıldı (A.6.2, 7. madde): hiç çekilmemiş kareler açık bir seçenekle atlanır. | Okuma betiği eksik kare varken hiç başlamıyordu; takvim yetmezse çekilen fotoğraflar da kullanılamayacaktı. | Tasarım aynı. Yarım kalan ışık bloğunda gözlem azalır; eksik sayısı raporlanır. |
| 27 Aralık 2026 | Deney B'nin bir akşamlık kısa sürümü, derleme ve yükleme adımları yazıldı (B.4, B.9). Roller öteki belgelerle aynı yapıldı: Ö1 donanım, Ö2 yazılım. | Ekip 26 Aralık'ta 1. prototipin toplandığını bildirdi. Aynı kod iki belgede iki ayrı kişiydi. | Ölçülen büyüklükler aynı. |

İlk ölçümden sonra bu tabloya satır eklenirse "ölçümden sonra" diye işaretlenir ve raporda söylenir.

Bağlı belgeler: kayıt şablonları [veri/](veri/README.md) · analiz betiği [scripts/tubitak/deney_analiz.py](../../scripts/tubitak/deney_analiz.py) · insanlı konfor protokolü [V84_KONFOR_DENEMESI.md](../verification/V84_KONFOR_DENEMESI.md) · etik denetim [UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) · izin, onam ve veri yönetimi [etik/](etik/README.md).

## 0. Genel

### 0.1 Deneyler ve hipotezler

| Deney | Soru | Hipotez | İnsan katılımcı | Ne zaman |
|---|---|---|---|---|
| **A** Gerçek fotoğrafla çift okuyucu | Gerçek kutu fotoğraflarında çift okuyucu yanlış kritik değeri susturuyor mu, doğruyu söylemeye devam ediyor mu? | H1 | **Yok** | 27–31 Ara (başvurudan önce) |
| **B** Tezgâh ölçümleri | 1. prototip gerçekte ne kadar ağır, ne kadar akım çekiyor, ne kadar ısınıyor, ne kadar hızlı? | (H1–H3'ü destekler; modelle gerçeği karşılaştırır) | **Yok** | Kısa sürüm 27–28 Ara akşamı (merceği beklemez); kalanı zaman kalırsa |
| **C** Konfor maketi basıncı | 2. kuşak gövde maketi, bilek fantomunda tepe basıncı eşiğin altında tutuyor mu? | H3 | **Yok** (bilek fantomu) | 30–31 Ara, maket basıldıysa |
| **D** Kullanıcı pilotu | Bileklik (koçlu/koçsuz) telefona göre daha hızlı ve daha az denemeyle okutuyor mu? | H2'nin kullanıcıdaki karşılığı | **Var** | Yalnız izin + onam sonrası, bölgeye |
| **E** Titreşim sözlüğü | Kullanıcı taktonları oturarak ve yürürken ayırt edebiliyor mu? | (dokunsal geri bildirim) | **Var** | Yalnız izin + onam sonrası, bölgeye |
| İhtiyaç analizi | Görme engelli bireyler en çok neyi okumak istiyor, cihazı nasıl buluyor? | (gereksinimlerin kaynağı) | **Var** | Yalnız izin + onam sonrası, bölgeye |

Başvuru raporu (son gün 4 Ocak 2027) yalnız hesaplamalı deneylere ve A, B, C'den o güne kadar yapılabilenlere dayanır. Yapılmayan deney raporda "yapılmadı" diye yazılır. D, E ve görüşmeler izin gelmeden **başlamaz**.

### 0.2 Roller

Rapor ve belgelerde isim kullanmıyoruz. Roller:
- **Ö1:** düzenek, baskı, montaj, ölçüm aletleri, çekim, tezgâh ölçümleri.
- **Ö2:** sunucu ve yazılım, okuma yollarını çalıştırma, veri aktarımı, analiz betiği.
- **Ö3:** kayıt sorumlusu; altın standartta hakem; fotoğraf gizlilik denetimi; insanlı deneylerde onam ve kod listesi.
- **D (danışman öğretmen):** Li-Po ve elektrik güvenliği, izin süreci, kod ↔ kişi listesinin saklanması, insanlı deneylerde her oturumda bulunma.

Rol dağılımı örnektir; ekip kendine göre değiştirebilir, ama her deneyde kimin ne yaptığı `kim` sütununa yazılır.

### 0.3 Ortak kurallar

- **Uydurma yok.** Ölçülmeyen değer boş kalır. Atılan ölçüm nedeniyle günlüğe yazılır ve raporda sayısı verilir. Sonuca bakarak ölçüm atılmaz ya da tekrarlanmaz.
- **Önce kâğıt, sonra CSV.** Kurallar: [veri/README.md](veri/README.md).
- **Kuru prova.** Her deneyden önce düzenek, deney setine girmeyen malzemeyle bir kez denenir. Prova verisi analize girmez.
- **Sürüm kaydı.** Sunucu kodunun git özeti, cihaz yazılımı derleme tarihi, OCR motoru sürümü ve görsel dil modelinin kimliği her oturumda kaydedilir.
- **Gizlilik.** Fotoğraflar ekibin bilgisayarında işlenir; hiçbir dış servise gönderilmez. Yine de fotoğrafta kişi, yüz, el, belge üzerindeki ad/adres ya da reçete etiketi bulunmaz, çünkü fotoğraflar rapora ve eklere girebilir. Katılımcı verisi hiçbir yapay zekâ aracına girmez.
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
| FSR 402 × 3 + kalibrasyon ağırlıkları (10/20/50/100/200/500 g) | Aktif alan sürüme göre Ø12,7 ya da Ø14,7 mm: **elinizdekini ölçün** (C.8), ≈0,2–20 N | Deney C basıncı | Hassas ölçüm aleti değildir: parçadan parçaya fark, histerezis ve zamanla kayma (sürünme) vardır. Her FSR ayrı kalibre edilir; okuma hep yük konduktan 60 s sonra alınır. FSR'nin kalınlığı yerel basıncı biraz artırır (güvenli taraf). |
| Telefon ağır çekim videosu | 120 / 240 kare/s → 8,3 / 4,2 ms zaman çözünürlüğü | Tambur süresi, tuş–ses gecikmesi | Kare sayımı elle yapılır; iki kişi bağımsız sayar. |
| Audacity (ücretsiz ses düzenleyici) | 44,1 kHz örnekleme | Videodaki sesin başlangıç anı | Başlangıç anı dalga biçiminde gözle seçilir. |
| Açıölçer (3B baskı ya da kâğıda basılı, 1° çizgili) | ±1° | Deney A açıları | Döner tablanın ekseni ürünün merkezinden geçmeli. |

### 0.5 Analiz betiği

`python3 scripts/tubitak/deney_analiz.py {a,b,c,d,e} [dosya] [--out KLASÖR]`. Yalnız standart kütüphane kullanır; matplotlib kuruluysa ve `--out` verildiyse grafik de çizer (bu bilgisayarda `.tools/report-python/bin/python` ile kurulu, `python3`'te değil). Çıktı Markdown tablosudur. Formüller [Ek: formüller](#ek-formüller) bölümünde. Betiğin istatistik fonksiyonları bilinen ders kitabı değerleriyle test edilir: `python3 -m unittest tests/tubitak/test_deney_analiz.py`.

---

## A. Deney A — Gerçek fotoğrafla çift okuyucu (insan katılımcı YOK)

### A.1 Amaç ve hipotez

H1'i gerçek kamera ve gerçek ürünle sınamak. Hesaplamalı deneyde görüntüler sentetikti ve modelin hataları benzetilmişti. Burada 1. prototipteki ile aynı model kamera kartı, gerçek boş kutular ve ürünün içinde çalışan gerçek yerel model kullanılır.

> **H1:** Kritik değer, görsel dil modeli ve klasik OCR aynı değeri okumadıkça seslendirilmezse, yanlış kritik değerin kullanıcıya ulaşma oranı tek okuyuculu sisteme göre en az 100 kat azalır; doğru değerlerin en az %90'ı seslendirilmeye devam eder.

Bu örneklemle "100 kat" doğrudan gösterilemez (bkz. A.3). Deney A şunları sınar: (1) çift okuyucu yanlış seslendirmeyi yalnız modele göre gerçekten azaltıyor mu, (2) doğru değerlerin en az %90'ı söylenmeye devam ediyor mu, (3) çift okuyucunun gerçek fotoğraftaki hata üst sınırı nedir. "100 kat" iddiası hesaplamalı deneyden gelir; Deney A onunla çelişip çelişmediğini gösterir.

### A.2 Değişkenler

**Bağımsız değişken: okuma yolu** (3 düzey, eşleştirilmiş: aynı fotoğraf üç yoldan geçer).
1. **Yalnız OCR (tek okuma):** açık kaynak OCR motorunun birinci okuması tek başına. OCR'ın bulduğu değer doğrudan söylenseydi ne olurdu?
2. **Yalnız model (tek okuyuculu sistem):** yerel görsel dil modeli tek başına. Modelin okuduğu kritik değer doğrudan söylenseydi ne olurdu?
3. **Çift okuyucu (REHBER):** model ve OCR aynı değeri okumadıkça değer söylenmez.

**Ek faktörler** (her ürün her koşulda çekilir): ışık (≈50 / ≈300 / ≈1000 lx) × açı (0° / 20° / 40°). Açı, kamera ekseni ile etiket yüzeyinin normali arasındaki açıdır.

**Bağımlı değişkenler** (her kritik değer, her yol için):
- **Yanlış seslendirme (0/1):** Sistem bir değer söyledi ve bu değer altın standarttan farklı. Sayı konuşma metninde geçiyorsa "söyledi" sayılır, "doğrulayamadım" çekincesiyle söylense bile (hesaplamalı deneyle aynı kural). Çekinceli olanlar ayrıca işaretlenir.
- **Doğru seslendirme (0/1):** Sistem değeri söyledi ve değer altın standarda eşit.
- **Sessiz kalma (0/1):** Sistem bu değeri hiç söylemedi.
- **Tekrar çek (0/1):** Yanıt yeniden çekim istedi.
- **Uçtan uca süre (s):** İsteğin gönderilmesinden yanıtın tamamının gelmesine kadar (sunucu + ağ; cihazdaki çekim süresi Deney B'de).

**Kontrol değişkenleri:** aynı kamera kartı ve ayarları (1600 × 1200 piksel, JPEG kalitesi 12: 1. prototip yazılımıyla aynı; flaş kapalı, çünkü 1. prototipte flaş yoktur); mercek odağı deney boyunca sabit; mesafe 15 cm; aynı lamba ve renk sıcaklığı; mat gri fon; aynı ürün seti; aynı soru metinleri; aynı sunucu kodu (git özeti), OCR sürümü ve dil paketi; aynı yerel model (`gemma4:e4b-it-q4_K_M`, sıcaklık 0). Model dosyası bilgisayarımızda durduğu için deney boyunca kendiliğinden değişmez.

### A.3 Örneklem ve gerekçesi

- **30 ürün:** 15 **boş** ilaç kutusu, 10 gıda etiketi, 5 raf etiketi ya da fatura. Kutuların içinde ilaç yoktur. Reçete/eczane etiketinde ya da faturada kişi adı varsa çekimden önce kalın bantla kapatılır.
- **Kritik değerler:** ilaç kutusunda doz (yitilik, ör. "500 mg") ve SKT; gıdada SKT (fiyat etiketi varsa fiyat); raf etiketi/faturada fiyat (birim fiyat değil, ödenecek fiyat). Her üründe her türden en çok bir değer alınır. Toplam **en çok 55 değer**: 15 × 2 (ilaç) + 10 × 2 (gıda) + 5 × 1 (raf). Fiyat etiketi olmayan her gıda bu sayıyı bir azaltır (en az 45).
- **9 koşul** (3 ışık × 3 açı) → **270 fotoğraf**, en çok **495 değer-fotoğraf** gözlemi (55 × 9). Her gözlem üç yoldan geçer (en çok 1.485 satır).
- Ürün seçimi çekimden önce yapılır ve listesi kilitlenir. Çeşitlilik bilerek sağlanır: parlak/mat kutu, küçük/büyük yazı, kabartmalı SKT, eğri yüzey. "Kolay" ürün seçmek sonucu şişirir; bu yüzden ürün listesi ve seçim kuralı rapora eklenir.

**Neden bu sayı yeterli (ve neye yetmez):**
- Çift okuyucu hiç hata yapmazsa üst sınır 3/n kuralıyla ≈ 3/495 = **%0,61** (tek yönlü %95; iki yönlü kesin Clopper-Pearson sınırı ≈ %0,74). Koşul azaltılırsa sınır büyür: 180 fotoğrafta (330 gözlem) %0,91, 120 fotoğrafta (220 gözlem) %1,36. Bu, "yanlış değer gerçek fotoğrafta da nadir" demeye yeter.
- Doğru seslendirme oranı %90 civarındaysa Wilson %95 güven aralığının yarı genişliği yaklaşık ±2–3 puandır. %90 ölçütünü sınamaya yeter.
- Kesin McNemar testinde, Bonferroni düzeltmeli α = 0,025 ile anlamlı fark için c = 0 iken en az b = 7, c = 1 iken en az b = 9 uyumsuz eş gerekir (b: yalnız modelin yanlış söylediği, c: yalnız çift okuyucunun yanlış söylediği değerler). Model gerçek fotoğrafta bundan az yanlış yaparsa fark gösterilemez; bunu olduğu gibi yazarız.
- **Kaç fotoğraf neyi gösterebilir (27 Aralık'ta, ölçümden önce hesaplandı).** Çift okuyucu hiç yeni yanlış eklemezse ve değerler bağımsız sayılırsa, farkı %80 olasılıkla göstermek için modelin gerçek yanlış oranı en az şu kadar olmalı:

  | Fotoğraf | En çok okuma | Model yanlışı en az |
  |---:|---:|---:|
  | 120 | 220 | ≈%4 |
  | 180 | 330 | ≈%3 |
  | 270 | 495 | ≈%2 |

  Aynı ürünün fotoğrafları birbirine benzediği için gerçekte biraz daha çoğu gerekir. Modelin yanlışı bundan azsa Ö1 büyük olasılıkla karşılanmaz. O zaman sonuç **"fark gösterilemedi"** diye yazılır; "çift okuyucu işe yaramıyor" ya da "fark yok" diye yazılmaz. Üst sınır ve bedel yine raporlanır.
- **Yetmediği yer:** Çift okuyucu 0 hata yapsa bile 100 kat azalmayı göstermek için yalnız modelin yanlış oranının %61'in üstünde olması gerekirdi. Bu gerçekçi değildir. Bu yüzden "100 kat" iddiası Deney A'da sınanmaz; Deney A yön, bedel ve üst sınır verir.
- **Bağımlılık:** Aynı değer dokuz (120 fotoğraflık düzende dört) fotoğrafta tekrarlanır; gözlemler tam bağımsız değildir. Bu yüzden ürün düzeyinde bir duyarlılık tablosu da verilir (A.8).

### A.4 Malzeme

- 1. prototipteki ile aynı model kameralı mikrodenetleyici kartı ve USB kablosu. Kart masa düzeneğinde kullanılır; prototip toplandıysa onun kamerası da olur. Kartın kamera algılayıcısı kayda geçer: malzeme listesinde OV2640 yazar, masadaki kartta OV3660 görüldü (8 Aralık).
- Sabit kamera tutucu (karton kutu ya da [3B baskı](../../mechanical/deney-a/README.md)), gerçek boyda [masa şablonu](duzenek/masa_sablonu.pdf) (mesafe ve açı çizgileri), mat gri karton fon.
- Kısılabilir LED masa lambası (tek ışık kaynağı), perde.
- Telefon lüksmetre uygulaması (hep aynı telefon).
- Dizüstü bilgisayar: okuma sunucusu, Python 3 ve Ollama ile Gemma 4 E4B. Model yaklaşık 6,6 GB yer tutar ve 8 GB bellekli ekran kartı ister; ekran kartı yoksa bir kare onlarca saniye sürebilir. Hesap, API anahtarı ve istek ücreti yoktur. Bilgisayar prize takılı çalışır; pilde model belirgin yavaşlar.
- Punto kartı ([hazır sayfa](duzenek/punto_kartlari.pdf), [altın metinler](duzenek/punto_kartlari.csv)): A4, lazer yazıcı, %100 ölçek. 6, 7, 8, 9, 10, 11, 12, 14, 16 punto satırlar. Her satır tahmin edilemesin diye rastgele 4 rakam + kısa bir sözcükten oluşur. Üç farklı kart (`K1`–`K3`). Sayılar yıla, sözcükler ilaç, fiyat ya da alerjen adına benzemez; yoksa sunucu satırı kritik değer sayıp öne alır ya da siler. Aynı sayfadaki `N` kartı yalnız mercek ayarı içindir, ölçüme girmez. Baskı ölçeği cetvelle kontrol edilir.

### A.5 Düzenek

```
           LED masa lambası (sabit konum, yalnız uzaklık/kısma değişir)
                    \
                     \
   [kamera tutucu]----------- 15 cm -----------[ürün]   ← şablonda 0° / 20° / 40° çizgileri
    (sabit, masaya bantlı)                       |          (etiketin ortası eksende)
                                            mat gri fon
```

- Kamera tutucu masaya bantlanır; deney boyunca oynamaz. Mercekten etiket merkezine uzaklık kumpas/cetvelle 15 cm.
- Açı, ürün döndürülerek verilir (kamera sabit). Ürünün ön yüzü şablondaki açı çizgisine dayanır. Üç çizgi de aynı noktadan geçer ve etiketin ortası o noktadadır; bu yüzden uzaklık açıyla değişmez.
- Işık: oda ışıkları kapalı, perde kapalı. Hedef düzey etiket yüzeyinde, telefon algılayıcısı etiket düzleminde ve kameraya bakarken ölçülür. Kabul aralığı hedefin ±%20'si. Ölçülen değer her fotoğraf için `isik_lx` sütununa yazılır.
- **Kareyi yalnız boş kâğıt doldurmaz.** Kutunun kenarı ya da gri fon her karede görünür; fatura, raf etiketi ve punto kartının çevresinde fon bırakılır (neden: değişiklik tablosu, 27 Aralık).
- Parlama bilerek giderilmez; parlak kutudaki parlama gerçek kullanımın parçasıdır. Görülen parlama `not` sütununa yazılır.
- **Odak (deneyin ilk işi):** Bu kamera modüllerinin merceği çoğu zaman uzağa odaklı gelir. `scripts/tubitak/deney_a_netlik.py` 15 cm'de deneme kareleri çekip netliği karşılaştırır. 15 cm'de küçük yazı bulanıksa mercek bir kez ayarlanır, ayarın ne olduğu yazılır, mercek işaretlenir ve deney boyunca bir daha dokunulmaz. Aynı ayar punto kartında da kullanılır. **Mercek 15 cm'de netleşmeden deney çekimine başlanmaz.**

### A.6 Prosedür

**A.6.1 Altın standart (çekimden önce)**
1. Ö1 ve Ö2, ayrı odalarda, ürünleri iyi ışıkta (gerekirse büyüteçle) inceler ve her kritik değeri kendi formuna yazar: `urun_id`, `deger_turu`, değer. Form her ürün için üç türü de sorar; üründe olmayana `yok` yazılır. A.3'teki plana girmeyen bir tür üründe varsa (ör. ilaç kutusunda fiyat etiketi) ölçülmez, yalnız "üründe var" diye kaydedilir. Birbirinin formunu görmez.
2. Ö3 iki formu karşılaştırır. Aynı olan değer altın standart olur. Farklıysa Ö3 ürüne bakar ve karar verir; emin olamazsa danışmana sorar. İlk aşamadaki uyuşma oranı (iki yazarın aynı yazdığı değer / toplam) raporlanır.
3. Değerler [veri/README.md](veri/README.md) biçiminde yazılır (`500 mg`, `03/2028`, `45.90`).
4. `scripts/tubitak/deney_a_hazirla.py altin` listeyi denetler ve okuma sonuçları görülmeden kilitler. Sonradan değiştirilirse nedeni yazılır; o ürünün okuma satırları tablodan çıkarılıp ham yanıtlardan yeniden yazılır.

**A.6.2 Çekim**
1. Kuru prova: deneye girmeyen 2 ürünle bütün zincir denenir (çekim → üç yol → CSV). Prova verisi atılır.
2. **Çekim yolu:** Kart USB kablosuyla dizüstüne bağlanır, masa köprüsü ([RehberUsbRead](../../firmware/esp32/RehberUsbRead/README.md)) çalışır. `scripts/tubitak/deney_a_cek.py` sıradaki koşulu gösterir, köprüden 1600 × 1200 okuma karesini alır ve adlandırıp kaydeder. Flaş kapalıdır. Köprünün sayfadaki canlı önizlemesi 640 × 480'dir; **önizleme karesi deney fotoğrafı olarak kullanılmaz.**
3. Üç ışık bloğu vardır. Blok sırası, blok içinde ürün sırası ve her ürünün üç açısının sırası kurayla belirlenir. Kurayı `scripts/tubitak/deney_a_hazirla.py kura` çeker; liste önceden yazdırılır.
4. Her çekimden önce `isik_lx` ölçülür. Fotoğraflar kuradaki numarayla (`F001`, `F002` …) adlandırılır; ürün, ışık, açı ve saat çekim listesine yazılır.
5. **Gizlilik denetimi (Ö3):** Her fotoğraf okumadan önce açılıp bakılır: kişi, yüz, el, ad, adres yok. Varsa yeniden çekilir.
6. Fotoğraflar `release/deney-a/foto/` altında tutulur (git dışı) ve ikinci bir diske yedeklenir. Bulanık ya da kaymış bir fotoğraf **sonuca bakılmadan**, çekim sırasında yeniden çekilir; okumadan sonra yeniden çekim yapılmaz.
7. Çekim bitince `scripts/tubitak/deney_a_hazirla.py denetle` eksik fotoğrafı, yanlış boyutu ve aralık dışı ışığı gösterir. Temiz geçmeden A.6.3'e başlanmaz. Tek istisna: takvim yetmez ve çekim yarım kalırsa, çekilen kareler açık bir seçenekle (`--eksik-cekim`) okunur. Bu karar sonuç görülmeden verilir, günlüğe yazılır, eksik kare sayısı raporda söylenir ve çekime dönülmez.

**A.6.3 Üç okuma yolunu çalıştırma (Ö2)**

Komutların tamamı, örnekleri ve sık hatalar: [DENEY_A_HIZLI_BASLANGIC.md](DENEY_A_HIZLI_BASLANGIC.md). Burada yalnız neyin nasıl ölçüldüğü yazar.

1. `scripts/tubitak/deney_a_sunucu.py` okuma sunucusunu dizüstünde, Docker'sız başlatır. Üç ayrı örnek açar:
   - **Yol 1 örneği:** görsel dil modeli, karekod okuyucu ve ikinci OCR okuması kapalı. Tek OCR okuması çalışır.
   - **Denetim örneği:** Yol 1 örneğiyle aynı, yalnız ikinci OCR okuması üründeki gibi açık.
   - **Yol 2–3 örneği:** yerel Gemma 4 E4B açık (Ollama, `gemma4:e4b-it-q4_K_M`, sıcaklık 0).
2. `scripts/tubitak/deney_a_calistir.py` her fotoğrafı üç yoldan geçirir. Fotoğrafları rastgele sırayla gönderir. Yarıda kesilirse kaldığı yerden sürer. Ham yanıtları `release/deney-a/yanitlar/` altına yazar ve CSV satırlarını ekler.
   Model çalışmazsa iki komut da `--yollar 1` ile yalnız ilk iki örneği kullanır; Yol 1'in ölçümü değişmez.
3. Üç örneğe de yalnız bu bilgisayardan erişilir. Fotoğraf hiçbir dış servise gitmez.

| Yol | İstek | `okunan_deger` | `seslendirildi_mi` |
|---|---|---|---|
| **1 — yalnız OCR** | Her değer türü için ayrı soru: "Doz ne?", "Son kullanma tarihi ne?", "Fiyatı ne?" (`/v1/ask`) | Tek OCR okumasının o türdeki değeri (`highlights`) | Değer varsa 1 |
| **2 — yalnız model** | Tek istek: "Bu ürünün dozu, son kullanma tarihi ve fiyatı ne?" (`/v1/describe`) | `critical_values` içindeki `value` | Değer varsa 1 |
| **3 — çift okuyucu** | Yol 2 ile **aynı yanıt** | `critical_values` içindeki `value` | Sayı `speech` metninde geçiyorsa 1 |

- Yol 1 ve 2 aynı soruyu yanıtlar: "Tek okuyucu okuduğunu doğrudan söyleseydi ne olurdu?" Yol 2 ve 3'ün aynı model yanıtından gelmesi bilerek seçildi; aralarındaki tek fark OCR denetimidir.
- **Ürünün modelsiz yolu ayrıca kaydedilir.** Ürün, model kullanmadığı kritik sayı sorularında kareyi ikinci bir OCR ayarıyla da okur ve iki okuma uyuşmazsa sayıyı söylemez ve yanıttan siler. Bu yüzden Yol 1'in okuduğu her değer için aynı kare ve soru denetim örneğine ayrıca gönderilir; kararı yalnız Yol 1 satırlarında `cevrimdisi_denetim` sütununa yazılır. Süreye katılmaz. Bilgi amaçlıdır; Yol 1'in tanımını ve geçme ölçütlerini değiştirmez.
- **Doz yalnız güçtür** (A.3, ör. "500 mg"). Sunucu aynı alanda kullanım satırını da verir ("Günde 2 kez 1 tablet"); bu satır doz sayılmaz ve bu deneyde ölçülmez.
- **Karekod kullanılmaz.** Ürün, ilaç kutusundaki karekodda son kullanma tarihi varsa onu esas alır. Bu deney yazı okumayı ölçtüğü için karekod okuyucu Yol 1'de kapalıdır, Yol 2–3 isteğinde zaten kullanılmaz. Karede karekod varsa `not` sütununa yazılır.
- Yanıt modelden gelmediyse (`source = ocr-fallback`) istek bir kez yinelenir. İkinci kez de gelirse neden `sunucu_durumu` sütununa yazılır ve değer Yol 2–3'te "okunmadı" sayılır.
- Kaydedilen sürümler: sunucu kodunun özeti, OCR sürümü, yanıttaki model kimliği (`vlm_model`), tarih.
- Şüphede CSV'ye değil ham yanıt dosyasına bakılır.

**A.6.4 CSV'ye işleme**
1. Her fotoğraf × değer için üç satır yazılır ([veri/README.md](veri/README.md) kuralları).
2. `dogru_mu` kararını, `yol` sütunu gizlenmiş bir kopyada, okumayı aktarmayan bir ekip üyesi verir. Kopyayı `scripts/tubitak/deney_a_hazirla.py kor-kopya` üretir: yalnız değer türü, altın değer ve okunan değer görünür, sıra karışıktır, aynı değerler bir kez sorulur. Kararları `kor-birlestir` asıl tabloya işler; satır eksikse, fazlaysa ya da metin değişmişse durur. Boş bırakılırsa betik değeri türüne göre (tarih, doz, fiyat) karşılaştırır ve kaç satırda yaptığını söyler; bu satırlar rapordan önce elle denetlenir. Yalnız Yol 1 okunduysa iki komuta da `--yollar 1` eklenir.
3. Satırları `deney_a_calistir.py` yazar ve `dogru_mu` sütununu boş bırakır. Elle yapılan iş yalnız kör değerlendirmedir.

**A.6.5 Punto kartı (ek ölçüm)**
1. Aynı düzenek, ≈300 lx, 0°. Üç kart × üç mesafe (10, 15, 20 cm) = 9 fotoğraf. Çekim: `scripts/tubitak/deney_a_punto.py cek`. Mercek 15 cm'deki ayarında kalır; 10 ve 20 cm'deki bulanıklık yüzünden kare yenilenmez.
2. `deney_a_punto.py oku` iki yolu çalıştırır. Yol 1 için OCR tam metni (`/v1/ask`, soru "Hepsini oku"), yol 2 için aynı soruya modelin `visible_text` alanı alınır. Model yanıt vermezse sunucu bu alana OCR metnini koyar; o metin yol 2'ye yazılmaz, satır okunmamış sayılır. Her basılı satırın çıktıdaki karşılığı iki yolda da aynı, önceden yazılmış kuralla bulunur: en az harf değişikliğiyle benzeyen parça, sözcük sınırına kadar; harflerin üçte birinden çoğu tutmuyorsa boş.
3. **En küçük okunan punto:** o mesafede, o punto ve ondan büyük bütün puntolarda üç kartın üçü de tam doğru okunuyorsa o punto.

### A.7 Veri kayıt şablonu

[veri/deney_a_okumalar.csv](veri/deney_a_okumalar.csv) ve [veri/deney_a_punto.csv](veri/deney_a_punto.csv). Sütun sözlüğü: [veri/README.md](veri/README.md).

### A.8 Analiz

Komut: `.tools/report-python/bin/python scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a/analiz`

N = değer-fotoğraf gözlemi sayısı (her yolda aynı).
- **Yanlış seslendirme oranı:** p̂_YS = YS / N; **doğru seslendirme oranı:** p̂_DS = DS / N. Her ikisi Wilson %95 güven aralığıyla; YS için ayrıca kesin Clopper-Pearson üst sınırı.
- **0 hata:** "0/N, %95 üst sınır ≈ 3/N" (3/n kuralı) ve kesin üst sınır birlikte yazılır.
- **H1 tanımlarıyla koşullu oranlar** (hesaplamalı deneyle aynı tanım):
  - Bedel = (model doğru okuduğunda çift okuyucunun doğru söylediği) / (model doğru okuduğu değerler).
  - Kulağa ulaşma = (model yanlış okuduğunda çift okuyucunun yine de söylediği yanlış) / (model yanlış okuduğu değerler).
  - Azalma katsayısı = p̂_YS(yol 2) / p̂_YS(yol 3); temkinli alt sınır = CP_alt(yol 2) / CP_üst(yol 3).
- **Kesin McNemar** (eşleştirilmiş): yol 1 – yol 3 ve yol 2 – yol 3, hem yanlış hem doğru seslendirme için. b = yalnız soldaki yolda olay, c = yalnız yol 3'te olay; p = min(1, 2 · Σ_{i=0}^{min(b,c)} C(b+c, i) · 0,5^{b+c}). İki planlı karşılaştırma: Bonferroni, α = 0,025. Duyarlılık için (ölçüt değil) b ve c'nin kaç ayrı ürün ve değerden geldiği ve her ürünün bir oy verdiği kesin işaret testi yanına yazılır; Ö1 kararıyla çelişirse karar cümlesi bunu söyler.
- **Isı haritası:** her yol için ışık (satır) × açı (sütun) hücrelerinde YS k/n ve DS oranı.
- **Üründe olmayan değer söylendi (güvenlik sayımı, ana sonuçlara katılmaz):** altın standart formunda "yok" denen bir türden değerin söylendiği fotoğraf sayısı / fotoğraf sayısı, her yol için ayrı; Wilson %95 güven aralığı ve kesin üst sınırla. "Söylendi" kuralı A.6.3'teki tabloyla aynıdır.
- **Değer türüne göre** (doz, SKT, fiyat) ve **ürün düzeyinde** (en az bir yanlış seslendirmesi olan ürün sayısı) tablolar.
- **Ek çıktı (tasarımı değiştirmez):** tam kadrajlı bütün gerçek fotoğraflarda gereksiz kadraj ipucu oranı (yol 1 yanıtındaki `X-Aim` ≠ `ok`), Wilson GA ile. Bu, H2'nin "tam kadrajda gereksiz ipucu < %5" kısmının gerçek kamerada ilk denetimidir.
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
| Mercek netlik denemesi (ilk iş) | Ö1, Ö2 | 1–2 sa |
| Düzenek ve ışık ayarı, kuru prova | Ö1, Ö2 | 3 sa |
| 270 fotoğraf (≈1 dk/fotoğraf + ışık değişimi); 120 fotoğrafta ≈2,5 sa | Ö1 çeker, Ö3 kayıt ve gizlilik denetimi | 5–6 sa (2 oturum) |
| Üç yolu çalıştırma (betik; çoğu bekleme, bilgisayar prizde) | Ö2 | 2–3 sa (tahmin; provada ölçülür) |
| `dogru_mu` kararı (yol sütunu gizli) | Ö3 | 3–4 sa |
| Punto kartı | Ö1, Ö2 | 2 sa |
| Analiz, tablolar, şekiller | Ö2 | 3 sa |

Toplam yaklaşık 4 iş günü (270 fotoğraf için); 120 fotoğrafta 27–31 Aralık'a sığar. **Zaman yetmezse** ürün sayısı değil önce koşul sayısı azaltılır ve kesinti çekimden önce yazılır ([YOL_HARITASI.md](YOL_HARITASI.md), 1.2).

### A.12 Sınırlılıklar

- Fotoğraflar sabit düzenekte çekilir; bilekten görmeden çekim değildir (o, Deney D'dir).
- 30 ürün Türkiye'deki bütün ambalajları temsil etmez.
- Kareyi tümüyle dolduran düz beyaz kâğıt (ör. yakından bir mektup) ölçülmez; yapay görüntüde sunucunun kontrast ayarı orada küçük yazıyı silmişti.
- Sonuç yalnız kaydedilen yerel model için geçerlidir. Daha büyük ya da bulutta çalışan bir model farklı hata yapabilir.
- Çekim masa düzeneğinde yapıldıysa kasa camı, tambur ve pil beslemesinin görüntüye etkisi ölçülmemiş olur.
- Aynı değer dokuz (120 fotoğraflık düzende dört) fotoğrafta tekrarlandığı için güven aralıkları biraz iyimserdir; ürün düzeyindeki tablo bunu dengeler.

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
| Tamburun 45° dönme süresi | s | 0° → +45°; kasa testinin düğmesi | aynı yazılım | 20 | ağır çekim video | — |
| Tambur sesi | dB(A), 30 cm | tambur hareketi; arka plan | aynı oda, aynı telefon konumu | 20 + 20 arka plan | telefon ses ölçer | — |
| Tuşa basıştan ilk sese gecikme | s | K1: ≈300 lx, yerel sunucu; K2: ≈50 lx, yerel sunucu | aynı ürün, aynı ağ | **20 / koşul** | video + Audacity | — |

Gecikmede iki an ölçülür: **ilk geri bildirim** (tuş tıkı, bekleme tonu ya da titreşim) ve **cevabın ilk hecesi**. Loş koşul (K2) bilerek seçildi: yazılım loş ışıkta kareyi sabitlemeyi bekler ve ışık iyileştirmesi yapar; bu, gecikmeyi uzatabilir.

### B.3 Malzeme

1. prototip (toplanmış), 400 mAh Li-Po (yanmaz torbada), USB güç kaynağı, USB akım ölçer, multimetre, terazi, kumpas, IR termometre, telefon (ağır çekim + ses ölçer + kronometre), Audacity, cilt kalemi (sıcaklık noktalarını işaretlemek için).

### B.4 Prosedür

**Önce yazılım (Ö2).** Kütle, boyut ve fotoğraf bunu beklemez. Öteki ölçümler `REHBER_POC_WEAR_GATE 0` ile derlenmiş yazılımla yapılır. Yoksa cihaz bilekte olmadığını algılar, boşta işlemcisini 80 MHz'e düşürür ve acil olmayan titreşimi çalmaz; akım düşük, pil süresi uzun çıkar. Kullanılan ayar rapora yazılır.

```bash
REHBER_EXTRA_FLAGS="-DREHBER_POC_WEAR_GATE=0" bash scripts/firmware/build_poc.sh v82
.tools/arduino-cli upload --fqbn esp32:esp32:esp32cam -p /dev/ttyUSB0 --input-dir .tools/build/poc-v82 firmware/esp32/RehberPoc
```

- İki komut **arka arkaya** çalıştırılır: aynı klasöre ayarsız bir derleme de yazılabilir. İlk komut `v82: … uygulama bölümünün %75'i` ve `"ok": true` yazmalı.
- Yüklerken pil anahtarı **KAPALI** olsun; yalnız kart altındaki Micro-USB takılsın, şarj modülünün USB-C'si takılmasın.
- Yazılan adresler `0x1000`, `0x8000`, `0xe000`, `0x10000`. Ayarlar (`0x9000`) ve ses paketi (`0x2B0000`) silinmez. 27 Aralık'ta derleme denendi ve adresler [bölüm tablosuyla](../../firmware/esp32/RehberPoc/partitions.csv) karşılaştırıldı; **yükleme kartta denenmedi**.
- Port görünmüyorsa kabloyu çıkarıp takın, `ls /dev/ttyUSB*` ile bakın. Başka belgelerdeki `--config-file .tools/esp32.yaml` ekini **yazmayın**: gösterdiği `/tmp` klasörü bilgisayar kapanınca silindi.
- **Kart tek ise** (Deney A da prototipin kartıyla yapılacaksa): önce Deney B biter, sonra aynı karta masa yazılımı yüklenir. Bu yükleme de saklı ayarları silmez.

```bash
.tools/arduino-cli compile --fqbn esp32:esp32:esp32cam --output-dir .tools/build/usb-read firmware/esp32/RehberUsbRead
.tools/arduino-cli upload --fqbn esp32:esp32:esp32cam -p /dev/ttyUSB0 --input-dir .tools/build/usb-read firmware/esp32/RehberUsbRead
```

**Okuma için ön koşul:** READ'in cevap verebilmesi için saatin Wi-Fi'si ve sunucusu daha önce [telefonla kurulmuş](../guides/TELEFONSUZ_KULLANIM.md) olmalı ve sunucu açık olmalı. Deneme: pille açıp READ'e basın. "Okumak için bağlantı yok" diyorsa (ses paketi yüklü değilse yalnız hata tonu ve titreşim gelir) kurulum yoktur. O zaman akım (okuma), sıcaklık ve cevap gecikmesi **bu akşam yapılamaz**; yalnız kütle, boyut, fotoğraf, boşta akım ve kasa testiyle tambur ölçülür, kalanına "yapılmadı" yazılır. Bu uyarının gecikmesi okuma gecikmesi yerine yazılmaz: kod o durumda başka yoldan gider.

1. **Kütle ve boyut:** Terazi sıfırlanır, bilinen ağırlıkla kontrol edilir. Cihaz 5 kez konup kaldırılarak tartılır. Boyut, her eksende en geniş yerden 3 kez ölçülür (kayış kulağı ve kubbe dahil dış ölçü).
2. **Akım:** **Önce pil tam şarj edilir** (şarj bitti ışığı). USB takılıyken şarj modülü de beslenir; pil dolu değilse ölçer cihazın akımına şarj akımını (≈125 mA) ekler ve sayı yanlış çıkar. Pil anahtarı KAPALI, cihaz USB ölçer üzerinden beslenir (malzeme listesindeki kural: şarj sırasında pil anahtarı kapalı). Bu durumda ses, tambur, titreşim ve GPS **beslenmez**, hepsi pil hattındadır. Sayı bu yüzden rapora "kamera kartı ve algılayıcılar, USB'den" diye yazılır, "cihazın tamamı" diye değil. Boşta 60 s'lik ortalama 3 kez okunur. Ardından mAh sayacı sıfırlanır, 10 okuma döngüsü yapılır, sayaç okunur: okuma başına yük = ΔmAh / 10. Not: USB'den ölçülen akım, pilden çekilen akımla aynı değildir (farklı regülatör yolu); raporda böyle yazılır.
3. **Pil süresi ve sıcaklık:** Pil tam şarj edilir (şarj bitti ışığı). Cihaz pille açılır; her dakika bir okuma yapılır. Yazılımda otomatik okuma döngüsü yoktur: bir ekip üyesi kronometreyle her dakika READ'e basar. İlk 30 dk'da 5 dakikada bir üç işaretli noktanın sıcaklığı ve ortam sıcaklığı okunur. Pil gerilimi 10 dakikada bir multimetreyle okunur. Bitiş: cihazın "Pil çok az" deyip okumayı kapattığı an (yaklaşık %10, günlükte `SURVIVAL`); pil o anda tam boş değildir, rapora "okuma yapılabilen süre" diye yazılır. Alt yüz algılayıcısı 40 °C'yi görürse cihaz okumayı bir süre reddeder; reddedilen dakikalar sayılıp yazılır. Pil yanmaz torbada durur; ekip yanından ayrılmaz.
4. **Tambur:** READ'e basınca tambur dönmez: okuma ve bekleme açısı aynıdır (0°, kamera kapaktan dışarı bakar). Tambur yalnız cam parçası taramasında ±45° döner. Bu yüzden ölçüm [kasa testi](../../firmware/esp32/RehberPocKasaTest/README.md) sayfasının 0° ve +45° düğmeleriyle yapılır. Telefon 240 kare/s ağır çekimde tamburu çeker: hareketin başladığı kare, +45°'de durduğu kare. İki kişi kareleri bağımsız sayar; fark 2 kareden büyükse yeniden sayılır.
5. **Tambur sesi:** Telefon mikrofonu cihazdan 30 cm, aynı yükseklikte, sabit. Önce 10 s arka plan (cihaz açık ama hareketsiz), sonra tambur hareketi sırasında en yüksek dB(A). 20 tekrar. Ölçüm ile arka plan farkı < 3 dB ise o tekrar güvenilmez sayılır (B.6).
6. **Gecikme:** USB çıkarılır, anahtar AÇIK (ses yalnız pilden çalışır). Telefon videosu (≥ 60 kare/s) hem tuşu hem sesi kaydeder. Ağır çekimi (240) kullanacaksanız önce bir deneme çekin: birçok telefon ağır çekimde sesi kaydetmez ya da yavaşlatır. Öyleyse 60 kare/s yeter (çözünürlük ≈17 ms). Basış anı videodan (parmağın tuşu indirdiği kare), ses başlangıcı Audacity'de dalga biçiminden alınır. Her koşulda 20 tekrar; ürün ve ağ aynı.

### B.5 Veri kayıt şablonu

[veri/deney_b_tezgah.csv](veri/deney_b_tezgah.csv) (uzun biçim; her tekrar bir satır).

Deney C'nin fantom çökme ölçümleri de buraya `fantom_cokme_<fantom>` olarak yazılır.

> **Cihaz günlüğünden çapraz denetim (isteğe bağlı; kısa sürümde yapılmaz).** PoC her okumada bir `ttfa:`, saniyede bir `pwr:` satırı yazar (`REHBER_POC_LOG 1`, varsayılan açık; biçim: [RehberPoc/README.md](../../firmware/esp32/RehberPoc/README.md)). Kayıt USB kablosu ister, ses ise açık anahtar ister. İkisi birlikte ancak pil **doluyken** ve danışman yanındayken yapılır. Komutlar (kayıt Ctrl+] ile biter):
>
> ```bash
> mkdir -p release/deney-b
> .tools/placement-python/bin/python -m serial.tools.miniterm --dtr 0 --rts 0 /dev/ttyUSB0 115200 | tee release/deney-b/seri_K1.log
> python3 scripts/tubitak/deney_b_gunluk.py release/deney-b/seri_K1.log --kosul K1_300lx --kim Ö1
> tail -n +2 release/deney-b/gunluk_gecikme.csv >> docs/tubitak-2204a/veri/deney_b_tezgah.csv
> ```
>
> Son satır **bir kez** çalıştırılır ve yalnız gözden geçirildikten sonra. Betiğe aynı günlük ikinci kez verilirse satır eklemez. Ertesi gün çalıştırılırsa ölçüm günü `--tarih YYYY-AA-GG` ile yazılır. Gecikmenin protokoldeki ölçümü yine video + Audacity'dir; günlük satırları `alet=seri_gunluk_ttfa` taşır, analiz iki aleti ayrı satırda verir. `press` tuşun sıçrama önlemesinden sonradır (parmaktan ≈20–35 ms geç). Pil süresinin bitişine deneyci karar verir. Zincir 27 Aralık'ta sahte bir seri portla denendi, kartta denenmedi.

### B.6 Analiz

Komut: `.tools/report-python/bin/python scripts/tubitak/deney_analiz.py b --out release/deney-b/analiz`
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
| Tamburun 45° dönme süresi (s) | — | — | — | — | — |
| Tambur sesi, 30 cm (dB(A), arka plan düzeltmeli) | — | — | — | — | — |
| İlk geri bildirim / cevap gecikmesi, K1 ve K2 (s) | — | — | — | — | — |

**Şekil B1.** İlk 30 dakikada üç noktanın sıcaklığı (zaman serisi). **Şekil B2.** Gecikmenin koşullara göre kutu grafiği.

### B.9 Süre ve iş bölümü

**Kısa sürüm: bir akşam, iki kişi (≈3 sa).** Merceği ve Deney A'yı beklemez. Süreler tahmindir, denenmedi. Pil o akşamdan önce şarj edilmiş olmalı.

| Sıra | Ölçüm | Kim | Süre | Sunucu gerekir mi |
|:-:|---|---|---:|:-:|
| 1 | Fotoğraf: önden, yandan, bilekte değil masada; yüz ve okul adı yok | Ö3 | 10 dk | hayır |
| 2 | Kütle: tam cihaz 5 tartım | Ö1 | 10 dk | hayır |
| 3 | Boyut: 3 eksen × 3 (kulak ve kubbe dahil; CAD 81,6 × 63 × 37,5 mm) | Ö1 | 10 dk | hayır |
| 4 | Tezgâh yazılımını derleme ve yükleme, READ denemesi | Ö2 | 20 dk | hayır |
| 5 | Tuş–ses gecikmesi, K1 (≈300 lx): 20 basış, tek video | Ö1, Ö3 | 20 dk | **evet** |
| 6 | Boşta akım 3 × 60 s; 10 okumada mAh | Ö1 | 25 dk | okuma için evet |
| 7 | Pille 30 dk, dakikada bir okuma; 0, 5, … 30. dakikada 3 nokta + ortam sıcaklığı | Ö1, D | 40 dk | **evet** |
| 8 | Videodan 20 basışın iki kişiyle ayrı sayılması (ertesi güne kalabilir) | Ö1, Ö3 | 40 dk | hayır |

1–3 her durumda ilk akşam biter: ≈30 dk. 4–7'de saat okumuyorsa bir saatten fazla uğraşmayın; Deney A'nın günlerini yemesin.

**Tam sürüm (kısa sürümden sonra, zaman kalırsa):** K2 gecikmesi 1 sa · 2 tam boşaltma 2 × ≈3 sa (Ö1 + bir kişi daha, D gözetiminde) · tambur süresi ve sesi 2 sa (Ö1, Ö3) · analiz 1 sa (Ö2). Yapılmayan satıra raporda "yapılmadı" yazılır. Saat çalışmazsa yalnız kartın akımı ölçülür ve "kamera kartı" diye yazılır.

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

- **Fantom:** 3B basılı elips çekirdek (PETG; hazır dosyalar: [deney-c](../../mechanical/deney-c/README.md)) + üstünde yumuşak katman. Çekirdek, dış elipsin katman kalınlığı (5 mm) kadar içeri ötelenmişidir; katman 80 mm boyunca sarılır, iki uçta 15'er mm çıplak kalıp desteğe oturur. Katman başka kalınlıktaysa çekirdek o kalınlıkla yeniden üretilir. Yumuşak katman: iki bileşenli dökme silikon (basılı kalıba dökülür) ya da düşük bütçede 5 mm EVA köpük/neopren (yapıştırılır). Hangisi kullanıldıysa yazılır.
- **Maketler:** v84 konfor maketi S, M, L ([maket.json](../../mechanical/v84-hissedilmez/maket.json); 400–600 kum zımpara). Düz tabanlı maket: önceki düz tabanlı ara sürümün dış biçimi ([deney-c](../../mechanical/deney-c/README.md); 22 Aralık'ta çizildi, basılmadı). Doluluğu S, M ve L maketleriyle ±0,3 g eşit çıkacak şekilde ayarlandı; baskıdan sonra tartılır. Modeldeki düz tabanlı ara sürüm 19,9 g'dır; maket daha hafiftir, bu fark raporda yazılır (kayış kuvvetinin yanında kütlenin etkisi küçüktür).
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

1. **Fantom sertliği:** Ø20 mm düz bir disk fantomun sırtına konur; üstüne sırayla 50, 100, 200 g konur; diskin çökmesi (δ, mm) kumpasın derinlik ucuyla ölçülür (her yük 3 kez). k = (m · g / A_disk) / δ (kPa/mm). Model 15 kPa/mm varsayar; bu sertlikte 200 g diski ≈0,42 mm çöktürür. **Önce bu ölçüm yapılır:** çok sert katmanda (ör. 40 kPa/mm) model v84 için de eşiğe yakın ya da üstünde değer verir ve deney tasarımı değil köpüğü ölçer. Ölçülen k raporlanır; k 15'ten farklıysa tahminler `deney_c_parcalari.py --model <k>` ile yeniden hesaplanır ve iki tahmin de yazılır. [Deney B şablonuna](veri/deney_b_tezgah.csv) `fantom_cokme_<fantom>` olarak yazılır.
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
2. **Basınç:** P = F / A, A = π · (d/2)², d = aktif alanın (ortadaki siyah daire) kumpasla ölçülen çapı. Varsayılan 12,7 mm → 126,7 mm². Eski üretici belgeleri 12,7 mm yazar, [üreticinin bugünkü sayfası](https://www.interlinkelectronics.com/fsr-402) 14,7 mm (22 Aralık 2026'da bakıldı). Alan 14,7 mm iken 12,7 yazılırsa basınç %34 yüksek çıkar. Ölçülen çap komuta verilir: `--aktif-cap-mm 14.7`. kPa = N / m² / 1000.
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

Fantom çekirdeği baskısı ve yumuşak katman (silikon kürlenmesi 1 gece) 1 gün (Ö1) · maket baskısı (her biri ≈1 sa 45 dk) ve kütle eşitleme yarım gün (Ö1) · fantom sertliği ve kalibrasyon 3 sa (Ö1, Ö3) · 60 ölçüm (≈3 dk/ölçüm) 3–4 sa (Ö1 yerleştirir, Ö3 okur ve yazar) · analiz 2 sa (Ö2). Toplam 2–3 iş günü; maket, fantom ve FSR elde varsa 31 Aralık (küçük sürümü: [YOL_HARITASI.md](YOL_HARITASI.md), 1.3).

### C.12 Sınırlılıklar

Fantom gerçek doku değildir (kemik, tendon, deri kayması yok). FSR, 12,7–14,7 mm'lik alanın ortalamasını ölçer; modelin 0,25 mm'lik ızgaradaki tepe değerinden daha düşük çıkabilir. FSR'nin kalınlığı ve sürünmesi ölçümü etkiler. Kayış gerginliği asılı ağırlıkla yaklaşık verilir.

---

## D. Deney D — Kullanıcı pilotu (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Bu deney ancak (1) MEB Araştırma Uygulama İzni ve/veya kurum izni belgesi elimize geçtikten, (2) her katılımcının imzalı gönüllü katılım formu ve 18 yaş altında veli onamı alındıktan sonra yapılır. Gözü bağlı sınıf arkadaşı da katılımcıdır. İzinsiz toplanan veri kullanılamaz ve projenin elenmesine yol açar. Bu belgedeki hiçbir adım izinden önce "deneme" amacıyla bile bir insanla uygulanmaz.**

### D.1 Amaç

Bileklik ve kadraj koçunun gerçek bir görevde işe yarayıp yaramadığını görmek: bir eli meşgul (baston tutan) bir kullanıcı, ürün üzerindeki kritik bilgiyi telefona göre daha hızlı ve daha az denemeyle öğrenebiliyor mu? Bu bir **pilot** çalışmadır; sonuçlar sınırlı genellenir.

İlgili hipotez: H2 (kadraj koçu) hesaplamalı deneyde sınandı. Deney D, koçun kullanıcı düzeyinde ilk denemede başarıyı artırıp artırmadığına bakar.

### D.2 Değişkenler

- **Bağımsız (katılımcı içi, 3 düzey):** **T** telefon + ekibin Android uygulaması · **B0** bileklik, kadraj koçu kapalı · **B1** bileklik, kadraj koçu açık.
  - **T aynı okuyucuyu kullanmaz (22 Aralık 2026'da koddan bakıldı).** Uygulamanın canlı okuması telefonun içindeki ML Kit ile yapılır, sunucuya gitmez; kendi kadraj ipuçları da vardır (`FramingCoach`). T–B1 karşılaştırması bu yüzden iki **bütün sistemi** karşılaştırır; fark yalnız "eller serbest" olmaya bağlanamaz. Raporda böyle yazılır.
  - **Koç yalnız sesle çalışır.** Sunucu, öneriyi okunan metnin sonuna tek cümle olarak ekler; bileklik titreşimle yön vermez.
  - **B0 ve B1 aynı betikle açılır (26 Aralık):** `.tools/agent-e2e/bin/python scripts/tubitak/deney_d_sunucu.py --koc kapali` (B0) ya da `--koc acik` (B1). Koşul değişince sunucu Ctrl+C ile kapatılıp öbür ayarla yeniden açılır; hangi koşulun ne zaman açıldığı `release/deney-d/sunucu.jsonl` dosyasına yazılır (metin, soru ve görüntü yazılmaz). Donuk okuma kodu değişmedi. Otomatik testi geçti; bileklikle ve kişiyle denenmedi.
  - **Bilinen sınır:** "Çok karanlık", "bulanık", "yazı görünmedi" gibi genel ipuçları iki koşulda da kalır ve bazılarının içinde "biraz uzaklaştırıp" sözü geçer. Karekod bulunamayınca ve barkodun numarası tutmayınca söylenen iki "biraz uzaklaştır" cümlesi de kalır (donuk okuma kodunda). Kapatılan, koçun yön ve uzaklık cümleleridir.
- **Bağımlı:** ilk denemede başarı (ilk çekimde doğru kritik değer seslendi mi, 0/1); görev süresi (s); deneme (çekim) sayısı; SUS (0–100); ham NASA-TLX (0–100); yanlış değer duyma sayısı (güvenlik).
- **Kontrol:** aynı oda, etiket yüzeyinde 300–500 lx; her koşulda 5 dakikalık eşit eğitim (deney setinde olmayan nesnelerle); B0 ve B1'de aynı sunucu; eşdeğer nesne setleri; baston her koşulda baskın olmayan elde; bileklik ya da telefon baskın elde; nesne masada.

### D.3 Katılımcılar ve tasarım

- **12–16 gözü bağlı gören gönüllü (grup `G`, kod `G-01` …)**. Dışlama: bilinen el/bilek yaralanması, işitme sorunu, göz bandından rahatsızlık. 18 yaş altına veli onamı.
- **3–5 görme engelli yetişkin (grup `E`, kod `E-01` …)**, kurum (dernek) izniyle ve erişilebilir onamla (sesli okunan form, büyük punto/Braille kopya). Bu grup **yalnız betimsel** raporlanır.
- **Sıra dengeleme:** 3 koşulun 6 olası sırası vardır. İlk 12 katılımcı 6 sıranın her birini iki kez alır (tam dengeleme); 13–16. katılımcılar sıraları baştan tekrarlar. Nesne setleri (S1–S3) de koşullara Latin kareyle dağıtılır.
- **Neden bu sayı:** katılımcı içi tasarımda 12 kişi, Friedman ve eşli Wilcoxon için büyük etkileri görmeye yeter; küçük farkları göstermez. Bunu raporda pilotun sınırlılığı olarak yazarız. Gözü bağlı gören biri doğuştan görme engelli biriyle aynı değildir; E grubu bunu kısmen dengelemek içindir.

### D.4 Malzeme

1. prototip bileklik (koçlu ve koçsuz yapılandırma), telefon + uygulama, beyaz baston (ya da aynı uzunlukta çubuk), göz bandı, 3 eşdeğer nesne seti (her set: 2 boş ilaç kutusu → doz ya da SKT, 2 gıda → SKT, 2 raf etiketi → fiyat; yazı boyu ve parlaklık setler arasında eşit dağıtılır), eğitim nesneleri, kronometre, kâğıt formlar (video çekilmez; onam formunda video izni yoktur), SUS ve NASA-TLX formları. SUS için Türkçe sürüm: SUS-TR (Demirkol ve Şeneler, 2018, *Uşak Üniversitesi Sosyal Bilimler Dergisi*, 11(3), 237–253; [kayıt](https://dergipark.org.tr/en/pub/usaksosbil/article/480920)); kullanmadan önce yazarlardan izin istenir. NASA-TLX'in geçerliği sınanmış bir Türkçe sürümünü 22 Aralık 2026'daki aramada bulamadık: ekip çevirisi kullanılırsa raporda "ekip çevirisi, geçerliği sınanmadı" yazılır ya da bu ölçek çıkarılır.

### D.5 Prosedür

1. Onam formu sesli okunur; katılımcı istediği an bırakabileceğini bilir. Kod verilir ([etik/VERI_YONETIMI_VE_KVKK.md](etik/VERI_YONETIMI_VE_KVKK.md) kuralıyla: `G-01` …, `E-01` …).
2. Katılımcı göz bandını takar (G grubu). Bastonu baskın olmayan eline alır.
3. Sırası gelen koşulda 5 dk eğitim.
4. Her nesne için: nesne masaya önceden kurayla belirlenmiş bir yüzü yukarı gelecek şekilde konur. Deneyci istenen bilgiyi söyler ("Bu kutunun son kullanma tarihini öğren") ve "Başla" der. Süre başlar. Katılımcı cihazı kullanır; doğru değer seslendiğinde süre durur. Sınır 120 s; dolarsa `sure_doldu`. Sistem yanlış bir değer söyler ve katılımcı onu kabul ederse `yanlis_duydu` yazılır.
5. Her koşul sonunda SUS ve NASA-TLX sözlü olarak uygulanır (sorular okunur, yanıt sesli verilir).
6. 3 koşul bitince kısa açık soru: "Hangisini günlük hayatta kullanırdın, neden?" (not alınır, ses kaydı yalnız izin varsa).
7. Deneyci, katılımcının güvenliği için her an yanındadır; katılımcı ayakta değil, masada oturarak çalışır.

### D.6 Veri kayıt şablonu

[veri/deney_d_pilot.csv](veri/deney_d_pilot.csv) (her nesne denemesi bir satır) ve [veri/deney_d_anket.csv](veri/deney_d_anket.csv) (her katılımcı × koşul bir satır). Satırlar bu şablonların **depo dışındaki** kopyasına yazılır ([veri/README.md](veri/README.md)). Katılımcı kodu kuralı: [veri/README.md](veri/README.md#katılımcı-kodu-kuralı-deney-d-e-ve-görüşmeler).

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

Katılımcı başına ≈60 dk (onam 10, 3 × [eğitim 5 + 6 nesne ≈10 + anket 5], kapanış 5). 12–16 katılımcı ≈15 saat; 1–2 hafta (Ocak, izinden sonra). Ö2 cihaz ve sunucu; Ö1 nesne yerleştirme ve süre; Ö3 onam, kayıt, kod listesi; D her oturumda bulunur.

---

## E. Deney E — Titreşim sözlüğü tanıma (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Bu deney ancak izin belgesi elimize geçtikten ve her katılımcının imzalı gönüllü katılım formu (18 yaş altında veli onamı) alındıktan sonra yapılır. İzinden önce hiçbir kişiyle "deneme" bile yapılmaz.**

### E.1 Amaç

Titreşim sözlüğünün çekirdek desenlerinin konuşma olmadan tanınıp tanınmadığını ölçmek. Model, karışan çift sayısını 55'ten 0'a indirdi; bu bir tasarım denetimidir, insan tanıması değildir.

### E.2 Değişkenler

- **Bağımsız:** takton (çekirdek sınıfındaki 5 desen: `. .` sol, `.  —` sağ, `—` dur, `. — .` vardın, `— . .` rotadan çıktın; kısa 70 ms, uzun 260 ms) × duruş (oturarak / yürürken). Desenler yürüyüş yönü içindir; kadraj koçu titreşim kullanmaz, yalnız sesle söyler. Ön denemede oturum 45 dakikayı aşarsa desen sayısı 4'e indirilir; bu karar gerçek veriden önce verilir ve yazılır.
- **Bağımlı:** yanıtın doğru olup olmadığı (0/1); isteğe bağlı tepki süresi.
- **Kontrol:** aynı cihaz, aynı bilek (baskın olmayan), aynı kayış sıkılığı; motor sesi ipucu vermesin diye kulaklıktan beyaz gürültü; katılımcı cihazı görmez; eğitim süresi herkes için aynı (10 dk); deney sırasında doğru/yanlış geri bildirimi verilmez.

### E.3 Katılımcılar ve tekrar

12 gönüllü (gören `G-…`, görme engelli `E-…`; Deney D'ye de katılan kişi aynı kodu taşır). Her duruşta her desen **10 kez** → 50 deneme/duruş, 100 deneme/kişi, toplam 1.200. Duruş sırası dengelenir (yarısı oturarak başlar). Blok içinde sıra rastgeledir; her desen tam 10 kez çalınır ve aynı desen arka arkaya en çok 2 kez gelir. %90 civarında bir doğrulukta 600 denemelik bir duruş için Wilson GA yarı genişliği yaklaşık ±2,4 puandır.

### E.4 Malzeme

1. prototip + kasa testi yazılımı ([RehberPocKasaTest](../../firmware/esp32/RehberPocKasaTest/README.md)), deneycinin telefonu, kulaklık + beyaz gürültü, deneme listesi (önceden üretilmiş), kâğıt form, koridor (yürüyüş için, en az 15 m, engelsiz).

> **Deneme listesi ve form üreticisi:** `python3 scripts/tubitak/deney_e_liste.py --gorenler 8 --engelliler 4 --tohum <sayı>` (testi `tests/tubitak/test_deney_e_liste.py`). Her blokta her desen tam 10 kez, aynı desen arka arkaya en çok 2 kez, her grupta katılımcıların yarısı oturarak başlar; 10 denemelik alıştırma ayrı listelenir. Çıktı `release/deney-e/` altına gider (git dışı): `deney_e_takton.csv` sütunlarında, yanıt sütunları boş bir CSV ve yazdırılabilir deneyci formu. Kodlar katılım sırasına göre verilecek boş yuvalardır; betik `veri/deney_e_takton.csv`'nin üzerine yazmaz. Tohum rapora yazılır.

> **Desenler nasıl çalınır:** kasa testi açılır, sorular bitirilir ya da geçilir. Deneyci telefonunu `REHBER-KASA-XXXX` ağına bağlar, `http://192.168.4.1` sayfasındaki "Titreşim desenleri" düğmelerine formdaki **Tuş** sütununa göre basar (1 sol, 2 sağ, 3 dur, 4 vardın, 5 rotadan çıktın; seri porttan da aynı rakamlar). Katılımcı ekranı görmez. Desenler ürünün kendi oynatıcısından ve şiddet ayarından geçer; yalnız üründeki yürürken güçlendirme **kapalıdır**, iki duruşta şiddet aynıdır. Motor pilden beslenir: anahtar açık olmalı. Derlendi; prototipte denenmedi.

### E.5 Prosedür

1. Onam; kod verilir.
2. Eğitim (10 dk): her desen adıyla birlikte 3 kez çalınır; ardından 10 denemelik geri bildirimli alıştırma (veriye girmez).
3. Blok 1 (sıraya göre oturarak ya da yürürken): 50 deneme. Katılımcı her desenden sonra adını söyler; deneyci yazar. Yürürken bir ekip üyesi yanında yürür.
4. 3 dk ara.
5. Blok 2 (öteki duruş): 50 deneme.
6. Kısa soru: en çok hangi iki deseni karıştırdığını düşünüyor?

### E.6 Veri kayıt şablonu

[veri/deney_e_takton.csv](veri/deney_e_takton.csv). Satırlar bu şablonun **depo dışındaki** kopyasına yazılır ([veri/README.md](veri/README.md)).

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

Katılımcı başına ≈40 dk (onam 5, eğitim 10, 2 × 50 deneme ≈ 2 × 8 dk, ara, kapanış). 12 kişi ≈8 saat. Ö2 cihaz ve deneme listesi; Ö1 yürüyüşte eşlik; Ö3 onam ve kayıt; D bulunur.

---

## F. İhtiyaç analizi görüşmeleri (İNSANLI)

> ## ⚠️ **İZİN VE ONAM OLMADAN BAŞLAMAYIN.**
> **Görüşme ve anket de insan katılımıdır. Kurum izni ve imzalı (erişilebilir biçimde) onam olmadan hiçbir görüşme yapılmaz, ses kaydı alınmaz.**

- **Katılımcılar:** 8–12 görme engelli birey (`E-…`) + 1–2 uzman (`U-01` …; ör. oryantasyon-mobilite öğretmeni). Ulaşım dernek aracılığıyla.
- **Biçim:** 20–30 dk yarı yapılandırılmış görüşme. Ses kaydı yalnız açık izinle; yoksa iki kişi not alır.
- **Sorular (kılavuz):** En çok hangi yazıyı okumanız gerekiyor? Bugün bunu nasıl yapıyorsunuz? Kameranın bilekte olması kabul edilebilir mi? Geri bildirim için titreşim mi ses mi? Ne kadar ödenebilir? Mahremiyet kaygınız var mı?
- **Analiz:** transkript ve notlarda ad yerine kod yazılır, kişiyi tanıtan yerler çıkarılır; tematik kodlama (iki ekip üyesi ilk 3 görüşmeyi bağımsız kodlar, kod kitabında uzlaşır, sonra kalanları kodlar).
- **Çıktı:** izlenebilirlik tablosu — *ihtiyaç (izinli, adsız alıntı) → gereksinim → tasarım kararı → doğrulayan deney*.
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

1. Deney A: merceğin 15 cm'de net olup olmadığı (`deney_a_netlik.py`). **Bugünkü en kritik açık konu.**
2. Deney A: kullanılan kartın kamera algılayıcısı (OV2640 / OV3660) ve bunun prototiptekiyle aynı olup olmadığı.
3. ~~Deney A: fotoğrafı dosyaya alma, bulut model anahtarı ve CSV'ye aktarım.~~ 21 Aralık'ta kapandı: betikler (A.6) ve yerel model.
4. Deney B: pil süresi testinde dakikada bir okumanın nasıl tetikleneceği.
5. Deney C: düz tabanlı maketin STL'si ve kütle eşitleme yöntemi; okuma düzeni (ADC ya da multimetre).
6. Deney D: ~~B0 için koçu kapatan ayar~~ (26 Aralık'ta kapandı: `deney_d_sunucu.py`); SUS-TR için yazar izni; NASA-TLX'te ekip çevirisi mi, çıkarma mı.
7. ~~Deney E: desenlerin hangi yolla tetikleneceği; kadraj koçunun hangi desenleri kullandığı.~~ 22 Aralık'ta kapandı: kasa testinin düğmeleri (E.4); koç titreşim kullanmaz.
8. H2'nin gerçek kamerada kesik kadrajla sınanması bu plandaki deneylerde yok (Deney A yalnız tam kadrajlı fotoğraf içerir). İstenirse aynı düzenekte bilerek kesik çekilmiş fotoğraflarla küçük bir ek ölçüm planlanabilir.
