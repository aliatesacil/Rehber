# REHBER rakip analizi ve tasarım kararları

5 Aralık 2026 · Soru: REHBER, görme engelliler için satılan cihaz ve uygulamalardan nerede iyi, nerede zayıf? Tasarım hangi yönde değişmeli?

Kaynaklar 5 Aralık 2026'da tarandı. Fiyatlar listedeki ya da çıkıştaki fiyatlardır. Bilinmeyen yerlerde tahmin yazılmadı. Kur, projenin diğer belgelerindeki gibi **1 $ = 49,94 TL** alındı.

## Kısa sonuç

- **"1000 kat daha iyi" diye tek bir ölçü yok.** Bu belge iddiayı ölçülebilir eksenlere böler.
- **Ölçülen en büyük fark güvenlikte.** Yanlış ilaç dozu, son kullanma tarihi ya da fiyatın kullanıcının kulağına ulaşma oranı, modelin cevabını doğrudan seslendiren sisteme göre **en az 3.671 kat** düşük (%95 alt sınır). Ölçüm 67.500 görülmemiş yanlış okumada, gerçek Tesseract'la yapıldı; model hatası benzetimdir. Bu sayı iki okuyucunun hatalarının bağımsız olduğunu varsayar; ikisinin aynı hatayı yaptığı en kötü durumda azalma, modelin hata oranına göre 3–141 kattır (e = %22,2'de 12–91 kat; bkz. [en kötü durum analizi](../tubitak-2204a/sekiller/SAYILAR.md)). Doz, SKT ve fiyatın her biri ayrı ayrı 1.000 katın üstünde. [Ölçüm](../incidents/2026-12-05-rakiplere-karsi-tasarim.md#7-ölçüm-yanlış-kritik-sayı-kulağa-ne-sıklıkla-ulaşıyor) Fiyat farkı ölçülebilir: PoC'nin parça maliyeti (rev8, 3.737,93 TL ≈ 75 $) OrCam MyEye 2 Pro'nun satış fiyatının (4.250 $) yaklaşık 57'de biri. Parça maliyeti satış fiyatı değildir; montaj, destek ve kâr eklenmelidir. Başka eksenlerde de kanıtlanabilir bir fark aranır: Türkçe, kesin olmayan cevapta susma, ağsız çalışma, eller serbest kullanım. Kullanıcıyla deneme yapılmadan "daha iyi" denemez (bkz. [Ölçülebilir hedefler](#6-ölçülebilir-hedefler-kullanıcı-denemesi-için)).
- **REHBER'in en güçlü yanları:**
  - Fiyat ve abonelik yokluğu.
  - Baştan Türkçe tasarım.
  - Ağsız hızlı cevaplar.
  - Önceden yürünüp doğrulanmış rota.
  - Titreşimle yönlendirme, kulak serbest kalır.
  - Düşme ve sağlık izleme. Taranan görme engelli ürünlerinin hiçbirinde yok.
- **Rakiplerin ortak zayıflıkları:**
  - Kendinden emin yanlış cevaplar. Modeller %22 oranında yanlış cevap veriyor ve güven bilgisi vermiyor.
  - Uzun sesli cevaplar.
  - Buluta bağımlılık.
  - Türkçe desteğin sığ olması.
  - Ürünlerin piyasadan kalkması: Sunu Band, Soundscape, Google Glass EE2.
- **REHBER'in zayıf yanları:**
  - İlk prototip toplandı (ekip beyanı, 26 Aralık 2026) ama ölçülmedi. Kullanıcı denemesi yok.
  - Baş hizasındaki engeller bilekten neredeyse hiç görülmüyor (benzetimde %7–12).
  - Yüz tanıma yalnız masa prototipinde ve isteğe bağlı: varsayılan kapalı, yalnız açık rızasıyla kaydedilen kişiler. Giyilebilir cihazda yok, kullanıcıyla denenmedi.
  - Kameranın bilekten hedeflenmesi kanıtlanmadı.
- **Bu çalışmada yapılan tasarım değişiklikleri** [4. bölümde](#4-bu-çalışmada-yapılan-tasarım-değişiklikleri). Kısaca:
  - Çift okuyuculu yapay zekâ açıklaması.
  - PoC'nin ilk cihaz yazılımı.
  - Bilekte engel algılama.
  - Türk lirası tanıma.
  - Gerçek acil durum akışı.
  - Karışmayan titreşim sözlüğü.

## 1. Rakipler

### Takılan ve elde taşınan görme cihazları

| Ürün | Nerede | Fiyat · Türkiye | Ne yapar | Bulut / ağsız | Türkçe | Pil · ağırlık |
|---|---|---|---|---|---|---|
| OrCam MyEye 3 Pro | Gözlük sapına mıknatısla | 4.399,99 £ (İngiltere bayisi); karşılaştırmalı çalışmadaki MyEye 2 Pro 4.250 $ ([Seiple 2025](https://pmc.ncbi.nlm.nih.gov/articles/PMC11721483/)) · Türkiye dağıtıcısı bulunamadı | Yazı, yüz, banknot, renk, "Just Ask" | Ağsız ([OrCam](https://www.orcam.com/en-us/orcam-myeye-lp-for-people-who-are-blind-or-visually-impaired)) | Doğrulanmadı | ≈ 2 sa etkin kullanım, 22,5 g |
| Envision Glasses | Google Glass EE2 | 1.899–2.499 $ + yılda 200 $ ([Envision](https://www.letsenvision.com/glasses)) | Yazı, sahne, yüz, para, renk, ışık, uzaktan yardım | Soru-cevap bulutta (GPT-5) | Tanıma listesinde var | 5–6 sa, < 50 g |
| Ally Solos (2025) | Gözlük | 399–699 $ + Ally Pro ayda 10–20 $ ([Envision](https://support.letsenvision.com/hc/en-us/articles/37256624543633-What-is-ally-s-pricing-model)) | Konuşarak okuma ve tarif | Bulut | Uygulamada var | 15 sa, < 50 g |
| Ray-Ban Meta Gen 2/3 | Kameralı gözlük | 379–449 $ · resmî satış 2026'da bekleniyor | Meta AI, Be My Eyes araması | Bulut | Yalnız çeviri (Temmuz 2026) ([ShiftDelete](https://shiftdelete.net/en/meta-smart-glasses-receive-update-including-turkish-translation-support)) | 8–9 sa, ≈ 50 g |
| Google Intelligent Eyewear | Gözlük | 395 $'dan · yalnız ABD ve G. Kore ([VR.org](https://vr.org/articles/google-intelligent-eyewear-395-preorders-december-10-compatible-phones-2026)) | Gemini "Guided Vision" | Bulut | Bilinmiyor | 9 sa |

### Uygulamalar ve hizmetler

| Ürün | Fiyat | Ne yapar | Türkçe | Not |
|---|---|---|---|---|
| Be My Eyes / Be My AI | Ücretsiz | Gönüllü görüntülü yardım + GPT-4 tabanlı görüntü tarifi | Arayüz Türkçe; yapay zekâ Türkçesi doğrulanmadı | Görüntüler üçüncü tarafta saklanabiliyor ([AppleVis](https://applevis.com/comment/190074)) |
| Microsoft Seeing AI | Ücretsiz | Yazı, belge, ürün, kişi, para, sahne | 2020'den beri Türkçe ([Microsoft](https://news.microsoft.com/en-xm/?p=19178)) | Telefonu elde tutmak gerekir |
| Google Lookout | Ücretsiz | Yazı, belge, para (yalnız USD/EUR/INR), etiket | Ayrıntılı tarif ve soru-cevap yalnız İngilizce ([Google](https://support.google.com/accessibility/android/answer/9031274?hl=en)) | Türk lirası yok |
| Aira | Ayda 26 $'dan | Profesyonel görüntülü tercüman | Türkiye hattı yok ([Aira](https://aira.io/offset-prices)) | |

### Hareket cihazları ve yön uygulamaları

| Ürün | Nerede | Fiyat | Algılama / yönlendirme | Durum |
|---|---|---|---|---|
| WeWALK Smart Cane 2 (Türk şirketi) | Baston sapı | 850 $ + ayda 4,99 $ ya da 1.150 $ ([Engadget](https://www.engadget.com/home/the-wewalk-smart-cane-2-could-be-one-of-ais-few-good-use-cases-at-ces-2025-182020074.html)) | Ultrasonik (göğüs ve baş hizası), sesli yol tarifi | Kullanıcılar yanlış alarm ve 180° yanlış yön bildiriyor ([AppleVis](https://applevis.com/comment/203561)) |
| Sunu Band | Bilek (sonar titreşim) | Son fiyat 380 $ | Engel mesafesi titreşimle | **Satıştan kalktı** ([APH](https://www.aph.org/product/sunu-band)) |
| WearWorks Wayband | Bilek | 179–249 $ | GPS; yalnız rotadan çıkınca titrer | Durumu belirsiz |
| .lumen | Başlık | 9.999 € | Saniyede 100 kez yol hesabı | Yalnız Romanya'ya gönderim |
| Strap Ara | Göğüs | 1.700–2.100 $ | Ultrasonik + lidar | |
| Glidance Glide | Tekerlekli robot | 1.499 $'dan | Kamera, direksiyon, fren | Sipariş kapalı |
| BlindSquare | iOS | 679,99 TL | OSM/Foursquare yer anonsları | Türkçe çevirisi kısmi |
| Soundscape → VoiceVista | iOS | Ücretsiz | 3B sesli yön | Soundscape 2023'te kapandı |

## 2. Pazardaki boşluklar ve REHBER'in cevabı

Sıra, kullanıcıya etkisine göredir. "Durum" sütunu bu çalışmadan sonraki durumdur.

| # | Boşluk | Kim zayıf | Kanıt | REHBER'in cevabı | Durum |
|---|---|---|---|---|---|
| 1 | Fiyat | OrCam MyEye 2 Pro 4.250 $, Envision 2.499 $, .lumen 9.999 €, WeWALK 850 $+ | Kullanıcılar fiyattan doğrudan şikâyetçi | PoC parça maliyeti 3.737,93 TL ≈ 75 $ (rev8); normal hedef 12.247 TL ≈ 245 $; abonelik yok | Bütçe modeli var, satın alma yapılmadı |
| 2 | Türkçe sığ | Lookout, Meta, Google Maps ayrıntılı rehber, Aira | Türk kullanıcılar Meta gözlüğü Türkçe yok diye almıyor ([forum](https://communityforums.atmeta.com/discussions/ai-captures/turkish-language-support-for-rayban-meta/1367142)) | Bütün sesli komutlar, okuma ve cevaplar Türkçe; SKT, doz, fiyat, otobüs hattı ayıklayıcıları Türkçe etiketlere göre | Var |
| 3 | Kendinden emin yanlış cevap | Bütün bulut modelleri | %22,2 yanlış cevap ([arXiv 2602.13469](https://arxiv.org/abs/2602.13469)); hiçbir ticari araç güven bilgisi vermiyor ([ASSETS'24](https://arxiv.org/html/2408.06546v1)) | **Çift okuyucu:** doz, SKT, fiyat, banknot, hat numarası iki bağımsız okuyucu (model + OCR) uyuşmadan söylenmez; doz hiç tahmin edilmez | Bu çalışmada |
| 4 | Kamerayı hedefleme | Be My AI (14 kullanıcının 8'i insana döndü), OrCam (baş ile hedefleme) | [arXiv 2502.16098](https://arxiv.org/html/2502.16098v1) | Bilekten el hizasıyla hedefleme, çekim öncesi kalite kapısı, ışık/bulanıklık koçu | Kısmen var; bilekten hedefleme denenmedi |
| 5 | Buluta bağımlılık ve gecikme | Be My AI, Ally, Meta, Gemini; GPT-4V tarif başına 8,78 sn ([WorldScribe](https://arxiv.org/html/2408.06627v1)) | | Saat/tarih/pil/konum ağsız; telefon uygulaması internete **yalnız kendi sunucumuzu yönetmek için** çıkar, kamera karesi göndermez; renk, ışık, para, yazı telefonda | Var; okuma ve görüntü modeli kendi sunucumuzda, internet gerekmez (sunucu GPU ister) |
| 6 | Güvenilmez yön tarifi | GPS şehirde 5 m–onlarca m sapar; WeWALK'ta 180° hata | [StreetNav](https://par.nsf.gov/servlets/purl/10608646) | Önceden yürünüp doğrulanmış rota; 12 m'den kötü konum, eski fix ya da hızda durup bekleme | Var (telefon); bileklikte kısmen |
| 7 | Ses yükü | Be My AI cevapları sorudan 10 kat uzun ([CHI 2026](https://www.arxiv.org/pdf/2602.16930)) | Sessiz ortamda titreşimli kemer sesli yönlendirmeden biraz daha yavaş ve hatalı; sokak gürültüsünde süre farkı azalıyor (12 görme engelli kişi, [Bharadwaj 2019](https://pmc.ncbi.nlm.nih.gov/articles/PMC6930908)) | Yön titreşimle; yapay zekâ cevabı profile göre en fazla 2 kısa cümle; bilgi cümlenin başında | Bu çalışmada (sınır) |
| 8 | Mahremiyet | Be My AI görüntü saklıyor; kameralı gözlük çevredekileri rahatsız ediyor | [arXiv 2210.12232](https://arxiv.org/pdf/2210.12232) | Görüntü yalnız kendi sunucumuzda işlenir, bulut servisine gitmez; EXIF silinir, görüntü saklanmaz; yüz tanıma varsayılan kapalı, yalnız açık rızayla kaydedilen kişiler, şablon yalnız cihazda, fotoğraf yok; kamerada dokunsal kapak | Bu çalışmada |
| 9 | Pil | OrCam ≈ 2 sa, Envision 5–6 sa | | Hedef 72 sa. v84 gövdesindeki 240 mAh ile hesap: günde 30 okuma ve arada derin uyku → beklenen 158, kötü 52 sa; sürekli dinleme 4,3 sa ([hesap](../../hardware/v12-hissedilmez/README.md)) | Hesap; ölçülmedi |
| 10 | Güvenlik ve sağlık izleme yok | Taranan görme engelli ürünlerinin hiçbiri | Görme kaybı olan yaşlılarda düşme olasılığı 3,49 kat ([PMC8855581](https://www.ncbi.nlm.nih.gov/pmc/articles/PMC8855581/)) | Önce soran düşme algılama; acil kişilere konumlu SMS; 112 için çevirme ekranı | Bu çalışmada |
| 11 | Ürünler kayboluyor | Sunu Band, Soundscape, Glass EE2 | | Hazır modüller, açık tasarım, yerelde onarım | Var |
| 12 | Abonelik birikiyor | WeWALK, Envision, Ally Pro, Aira | | Abonelik yok; yapay zekâ yerel, kendi sunucusunda (GPU'lu bilgisayar gerekir) | Var |
| 13 | Baş hizası engeller | Bilekteki kamera görmez; baston kaçırır | Görme engellilerin %40'tan fazlası baş hizası kazası bildiriyor ([GuideTouch](https://arxiv.org/html/2601.13813v2)) | **Bilekte ToF "dokunsal sonar"**: kol kaldırılınca ileriyi tarar. Bastonun yerine değil, yanında | **Benzetimde ölçüldü:** duvar %96, göğüs hizası %88,5, baş hizası yalnız %7–12, direk %43, cam %0. Baş hizası ve direk için ikinci sensör ya da farklı yer gerekir |

## 3. Araştırmadan çıkan tasarım kuralları

### Titreşim

- **Tek aktüatörde az örüntü.** Kullanıcılar tek bilek motorunda 8 varyasyonun en az 5'ini ayırt etti ([Learning Vibes, WHC 2021](https://research.facebook.com/file/678975890148536/Learning-Vibes-Communication-Bandwidth-of-a-Single-Wrist-Worn-Vibrotactile-Actuator.pdf)). 5 örüntü laboratuvarda %95,7, dışarıda ≈ %90 tanındı; tepki süresi 1,8 sn ([Wang 2018](https://arxiv.org/pdf/1811.03888)). Tasarım kuralı: **titreşimden tek başına tanınacak yön sayısı en fazla 5**. Diğer olaylar ya onay vuruşu ya da arkasından konuşma gelen bildirimdir.
- **Şiddete güvenme.** ERM'de şiddet ile frekans birlikte değişir. Ayrım vuruş sayısı ve kısa/uzun ritimle yapılmalı ([Jones & Sarter 2008](https://doi.org/10.1518/001872008X250638)).
- **Eğitim.** 15–40 dakikalık eğitimde %90–95 tanıma beklenir. Takma rehberine titreşim eğitimi eklenmeli.

### Yapay zekâ

- **Kesin olmayanda sus.** Soruların %38'i görüntüden cevaplanamıyor ([VizWiz-LF](https://arxiv.org/html/2408.06303v1)). Model "emin değilim" demeli ve nasıl tekrar çekileceğini söylemeli.
- **Kritik sayı iki kez okunmalı.** Kullanıcılar ilaç dozu önerisine bile güveniyor ([arXiv 2503.05899](https://arxiv.org/abs/2503.05899)).
- **Kısa cevap.** Sesle dinlemek okumaktan yavaştır; cevap 1–2 cümle, bilgi başta.
- **Güvenlik hükmü verme.** "Geçebilirsin" denmez; görülen söylenir, trafiği kulakla doğrulama hatırlatılır.

### Yön ve hareket

- Akıllı gözlükler birincil yön aracı olarak önerilmiyor; bunu Envision'ın CEO'su da söylüyor ([Tribune](https://tribune.com.pk/story/2585783/smart-glasses-find-purpose-among-blind-users)). REHBER beyaz bastonun **yanında** kullanılır: rota ve baş hizası uyarısı verir, bastonun yerine geçmez.

## 4. Bu çalışmada yapılan tasarım değişiklikleri

Ayrıntılar ve doğrulama sonuçları [5 Aralık rakip-üstünlüğü raporundadır](../incidents/2026-12-05-rakiplere-karsi-tasarim.md).

| Alan | Değişiklik | Kapattığı boşluk |
|---|---|---|
| Yapay zekâ | Açık uçlu görüntü sorusu ("Önümde ne var?") için yerel Gemma tabanlı tarif (11 Aralık 2026'ya kadar Claude); çift okuyucu, güvenlik süzgeci, rıza, ağsız geri dönüş | 3, 5, 7, 8 |
| Titreşim | Algısal karışma modeli (`TactonPerception.h`) ve yeniden tasarlanan sözlük: karışan çift 55 → 0 | 7 |
| Cihaz yazılımı | ESP32-CAM PoC için ilk gerçek hedef: tuş, okuma, bekleme, düşme, titreşim | Kanıtlanabilirlik |
| Engel algılama | Bilekte ToF dokunsal sonar modülü ve parça seçimi | 13 |
| Telefon | Ağsız Türk lirası tanıma, ağsız konuşma tanıma tercihi, acil kişilere SMS | 2, 5, 10 |

## 5. REHBER'in zayıf olduğu yerler

- **Kanıt düzeyi.** Fiziksel prototip, lehim, baskı ve kullanıcı denemesi yok. Rakiplerin hepsi gerçek kullanıcıların elinde. Bu en büyük açık.
- **Açık uçlu yapay zekâ sunucuya bağlı.** Sahne tarifi ve serbest soru, GPU'lu bir sunucudaki yerel Gemma ile çalışıyor; bileklik o sunucuya ulaşamazsa çalışmaz. Gözlüklerdeki gibi internetten her yerde kullanılan hazır bir hizmet yok.
- **Baş hizası ve direkler.** Benzetimde bilekteki ToF baş hizasındaki engellerin yalnız %7–12'sini, ince/koyu direklerin %43'ünü zamanında bildirdi; camı hiç görmedi. WeWALK (yukarı bakan ultrasonik) ve Ara bu konuda üstün. Çözüm donanımdadır: ikinci sensör ya da farklı takma yeri.
- **Yüz tanıma sınırlı.** OrCam ve Envision'da cihazda var. REHBER'de yalnız masa prototipinde, varsayılan kapalı ve yalnız açık rızasıyla kaydedilen kişiler için ([RehberUsbRead](../../firmware/esp32/RehberUsbRead/README.md)); tanımadığı kişiye ad koymaz. Giyilebilir cihazda yok; tanıma eşiği bu kamerada ayarlanmadı, kullanıcıyla denenmedi.
- **Harita rotası yok.** Yalnız önceden yürünmüş rotalar çalışıyor; adres arama ve yeniden rota çizme yok.
- **Kamera bilekte.** Kol açısı ve hedefleme kullanıcıda denenmedi.

## 6. Ölçülebilir hedefler (kullanıcı denemesi için)

"Daha iyi" iddiası ancak bu ölçümlerle savunulabilir. Her satır, rakiplerin yayımlanmış değeriyle karşılaştırılacak biçimde tanımlandı.

| Ölçü | Rakip değeri | REHBER hedefi | Nasıl ölçülür |
|---|---|---|---|
| Cihaz fiyatı | 379–9.999 $ | ≤ 80 $ (PoC), ≤ 245 $ (normal) | Fatura |
| Yıllık zorunlu ücret | 0–1.160 $/ay | 0 TL | — |
| Kritik sayıda yanlışın kulağa ulaşma oranı | Ölçülmüyor; genel yanlış cevap %22,2; model cevabı doğrudan seslendiriliyor | **Ölçüldü (benzetim + gerçek OCR):** %0,015, yani 67.500'de 10, ≥ 3.671 kat azalma. Doğru değerlerin %98,4'ü söylendi | `scripts/tests/benchmark_dual_reader.py`; gerçek fotoğraf ve gerçek modelle tekrarlanmalı |
| Yanlış cevaplarda "emin değilim" deme oranı | GPT-4 %82, diğerleri çok düşük | ≥ %80 | VizWiz tarzı cevaplanamaz soru seti |
| Kamerayı görmeden hedefleme | Be My AI kullanıcılarının 14'te 8'i hedefleyemeyip insana döndü; yön önerisi yok | **Ölçüldü:** yazı kesikken doğru yön %96,2 (3.000 görülmemiş görüntü), gereksiz öneri 600'de 0 | `scripts/tests/benchmark_framing.py`; gerçek bilek kamerasıyla tekrarlanmalı |
| Yapay zekâ cevabının uzunluğu | Sorudan 10 kat uzun | Standart profilde ≤ 220 karakter | Servis kaydı |
| İlk sese kadar süre (yerel soru) | Bulut: 2,9–8,8 sn | < 1 sn | Telefonda zaman damgası |
| Çekirdek yön titreşimi tanıma | %90–95 (4–5 örüntü) | ≥ %95, 15 dk eğitimle | `V84_KONFOR_DENEMESI.md` |
| Titreşim sözlüğünde karışan çift | Yayımlanmıyor | 0 (model) | `tests/media/tacton_perception_test.cpp` |
| Pil | 2–15 sa | ≥ 72 sa bekleme + günlük kullanım | Akım ölçümü |
| Engel uyarısı (zamanında) | WeWALK, Ara: var (yayımlanmış oran yok) | ≥ %95 yakalama, ≤ 1 yanlış alarm/10 dk. **Benzetim:** %49 genel (duvar %96), 0 yanlış alarm; tek bölgeli ToF ile ulaşılamaz (sensör tavanı %57–69) | `scripts/tests/benchmark_obstacle_sim.sh`, sonra parkur denemesi |

## Kaynaklar

Bütün bağlantılar yukarıdaki tablolarda, kullanıldıkları yerde verilmiştir. Doğrulanamayanlar: OrCam, Be My AI ve Meta AI'ın görsel özelliklerindeki Türkçe desteği, biped NOA fiyatı, Ray-Ban Meta'nın resmî Türkiye fiyatı.
