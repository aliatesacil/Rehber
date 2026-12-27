**Proje Ana Alanı:** Teknolojik Tasarım

**Proje Tematik Alanı:** Erişilebilir Yaşam Teknolojileri

**Proje Adı (Başlığı):** REHBER: Görme Engelli Bireyler İçin Kritik Bilgiyi Doğrulayarak Okuyan Giyilebilir Bileklik

## Yapay Zeka Araçları Kullanım Beyanı

**Kullanılan araçlar:** *Geliştirme ve yazımda:* Claude Code. Asıl işi iki model yaptı: Claude Opus 5.5 (1 Kasım–20 Aralık 2026) ve Claude Opus 5.6 (21–27 Aralık 2026). Claude Fable 5.2 (14 Kasım–5 Aralık 2026 arasında üç gün) gömülü yazılımın ve telefon uygulamasının küçük bir bölümünü yazdı. Claude Sonnet 5.5 (5–18 Aralık 2026), Claude Sonnet 5.6 (22 Aralık 2026) ve Claude Haiku 5.5 (21 Kasım–23 Aralık 2026) alt görevlerde dosya ve web sayfası okudu. *Ürünün içinde çalışan hazır modeller:* Gemma 4 E4B (görsel dil modeli, Ollama ile), Whisper small (konuşma tanıma), Piper (metinden sese) ve Tesseract 5.5 (yazı tanıma); bunlar kendi bilgisayarımızda, yerel çalışır. Telefon uygulamasında Google ML Kit (yazı ve karekod tanıma) telefonun içinde çevrimdışı çalışır. ⟦DOLDUR: Başka araç kullandıysanız (ör. bir kod asistanı ya da sohbet aracı) adını, sürümünü ve tarihini ekleyin; kullanmadıysanız bu yer tutucuyu silin.⟧

**Kullanım amacı:** Kodlama yardımı (cihaz yazılımı, telefon uygulaması ve okuma sunucusunun önemli bir bölümünün ilk taslağı ve hata ayıklaması), otomatik test, ölçüm ve şekil betiklerinin yazımı, kaynak künyelerinin doğrulanması, deney protokolü ve iş planının taslağı, rapor metninin taslak yapılandırması ve dil düzenlemesi. 21–22 Aralık'ta okuma kurallarını kırmaya çalışan bağımsız denemeleri, tohum 47–50 ölçümlerini, ön kayıtlarını ve tohum 49'dan sonra kodu değiştirme kararını yapay zekâ oturumları yürüttü. ⟦DOLDUR: ekip onayı: bu ölçümleri ve kararı gözden geçirdiniz mi?⟧ Oturum kayıtlarına göre 3B tasarım dosyalarının, konfor modelinin, poster taslağının ve jüri cevap taslağının yazımında da yapay zekâ kullanıldı. ⟦DOLDUR: ekip onayı: bu cümle doğru mu; bu işlerde ekibin yaptığı bölümleri ekleyin.⟧ 23–26 Aralık'ta şu işleri de yapay zekâ oturumları yürüttü: 2. kuşak kart yerleşimi ve gövde denemeleri, modüllü ve tek kartlı saat tasarımları (kart ve kasa çizimi), sesle alarm ve sipariş, telefon uygulamasının yeni düzeni, uyandırma sözü ve çevre sesi modellerinin eğitimi. Bunların sonuçları Bulgular bölümünde kullanılmadı; bir bölümü Ek 7'deki günlükte yazılıdır. 26–27 Aralık'ta yapay zekâ oturumları raporu kaynaklarla, kılavuzla ve ham sonuçlarla yeniden karşılaştırdı. Giriş'teki kaynak cümlelerinin bir bölümü, Yöntem 3, 5 ve 7, Tablo 4'teki iş adları, Bulgular 2–5, Sonuç ve Tartışma, Öneriler'in 4. ve 6. maddeleri, Ek 6'daki formlar, günlüğün son satırları ve bu beyan değiştirildi; eklere atıflar ile bazı tablo ve şekil yazıları yazıldı.

**Kullanım kapsamı:** Yöntem bölümündeki yazılım bileşenleri ve ölçüm betikleri; Giriş bölümünde kaynakların künye ve içerik doğrulaması; raporun bütününde taslak ve dil düzenlemesi. Araştırma sorusu, hipotezler, kapsam ve tasarım kararları (çift okuyucunun susma kuralı, geliştirme ve değerlendirme verisinin ayrılması, beden tarağı, kamera konumu), prototip üretimi ve fiziksel ölçümler ekibimize aittir. ⟦DOLDUR: ekip onayı: bu cümledeki kararların ve işlerin hangilerinin gerçekten ekibe ait olduğunu tek tek doğrulayın; yapılmamış işi (ör. basılmamış prototip) silin.⟧ Okuma sunucusundaki yerel modeller yazım aracı değil, ürünün bileşenidir; işleyişleri Yöntem bölümünde anlatılmıştır.

**İnsan müdahalesi:** Üretilen her kod parçası otomatik testlerden geçirildi. ⟦DOLDUR: ekip onayı: testleri kendiniz çalıştırıp sonucu gördünüz mü?⟧ Ölçümleri kendimiz çalıştırdık ve rapordaki sayıları ham sonuç dosyalarından otomatik olarak yeniden hesapladık. ⟦DOLDUR: ekip onayı: ölçümleri hanginiz, ne zaman çalıştırdı?⟧ Bütün kaynakları DOI ve yayıncı sayfalarından tek tek doğruladık. ⟦DOLDUR: ekip onayı: her kaynağı bir ekip üyesi açıp okudu mu?⟧ Rapor metnini kendi cümlelerimizle yeniden düzenledik. ⟦DOLDUR: ekip onayı: yapılmadıysa önce yapın, sonra bu cümleyi bırakın.⟧ ⟦DOLDUR: Yapay zekâ çıktısının yaklaşık ne kadarını değiştirdiğinizi ve hangi bölümleri tamamen kendiniz yazdığınızı dürüstçe belirtin.⟧ Hiçbir katılımcı verisi ya da kişisel veri yapay zekâ araçlarına girilmedi. ⟦DOLDUR: ekip onayı.⟧

## Özet

Görme engelli bireyler ilaç kutusundaki doz ve son kullanma tarihi gibi kritik bilgileri okumak için çoğunlukla başkasına ya da telefona ihtiyaç duyar. Telefon bir eli meşgul eder; yapay zekâ asistanları ise sayıları yanlış okuyup emin bir sesle söyleyebilir. Bu projenin amacı, bileğe takılan düşük maliyetli bir kamerayla kritik bilgiyi elleri serbest bırakarak ve yanlış bilgi söylemeden okuyan REHBER bilekliğini tasarlamak ve sınamaktır. Mühendislik tasarım sürecini izledik: gereksinimleri belirledik, dört alternatifi karar matrisiyle karşılaştırdık, hazır modüllerle bir prototip ve bilek eğriliğine göre bedenlenen giyilebilir bir gövde tasarladık. Üç yenilik geliştirdik: iki ayrı okuma aynı değeri vermedikçe kritik sayıyı söylemeyen çift okuyucu, yazının kesildiği yönü söyleyen kadraj koçu ve tek motorla ayırt edilebilen titreşim sözlüğü. Gerçek bir yazı tanıma motoruyla ve daha önce kullanılmamış sentetik etiket görüntüleriyle yaptığımız ölçümde 67.500 benzetilmiş yanlış okumanın yalnız 10'u kullanıcıya ulaştı; doğru değerlerin %98,4'ü söylenmeye devam etti. İki okuyucunun aynı hatayı yaptığı en kötü durumda bile bu risk, yazı tanıma motorunun kendi hata oranıyla (%0,24–1,07) sınırlı kalmaktadır. Kadraj koçu kesik yazıda %96,2 doğru yön verdi ve tam kadrajlı 600 görüntünün hiçbirinde gereksiz uyarı vermedi. Konfor modelinde bedenlendirme, basıncı eşiğin altında tutulan bilek sayısını 20/45'ten 45/45'e çıkardı. ⟦DOLDUR: Deney A'nın tek cümlelik sonucu.⟧ Sonuç olarak hesaplamalı ölçümler, kritik bilgiyi telefonsuz ve doğrulayarak okuyan bir bilekliğin uygulanabilir olduğunu göstermektedir.

**Anahtar Kelimeler:** görme engelli, giyilebilir teknoloji, optik karakter tanıma, dokunsal geri bildirim, yapay zekâ güvenliği

## Amaç

Bu projenin amacı, görme engelli bireylerin ilaç ve ürün etiketlerindeki kritik bilgiyi (doz, son kullanma tarihi, fiyat) **elleri serbestken**, **görmeden hedefleyerek** ve **yanlış bilgi duymadan** okuyabileceği, okul atölyesinde üretilebilen bir bileklik geliştirmek ve bunu ölçülebilir hedeflerle sınamaktır. Somut hedeflerimiz şunlardır:

1. Yanlış kritik değerin kullanıcıya söylenme oranını, tek okuyuculu bir yapay zekâ sistemine göre **en az 100 kat** azaltırken doğru değerlerin **en az %90**'ını söylemeye devam etmek (H1).
2. Görmeden çekilen fotoğrafta yazı kesildiğinde **en az %95** doğru yön ipucu vermek, yazı tam kadrajdayken gereksiz ipucu oranını **%5'in altında** tutmak (H2).
3. Bileklik gövdesinin tepe temas basıncını rahat kayışta **4,3 kPa** (32 mmHg) eşiğinin altında tutmak ve bunu farklı bilek biçimlerinde sağlamak (H3).
4. Bütün bunları ticari ürünlerin çok altında bir parça maliyetiyle, Türkçe çalışan ve okumak için internete ihtiyaç duymayan bir prototipte gerçekleştirmek.

Projenin Ar-Ge içeriği; çift okuyucu doğrulama algoritması, OCR kelime kutularından kadraj yönü çıkaran kadraj koçu, algısal mesafe modeliyle denetlenen titreşim sözlüğü, bilek sırt eğriliğine göre bedenleme ve bunların ölçüm düzenekleridir.

## Giriş

### 1. Problem

Dünyada 2020 yılında tahminen 43,3 milyon kör ve 295 milyon orta-ağır görme bozukluğu olan birey yaşamaktadır (GBD 2019 Blindness and Vision Impairment Collaborators, 2021). Türkiye'de nüfusun %1,4'ü (yaklaşık 1.039.000 kişi) gözlükle bile görmekte çok zorlandığını ya da hiç görmediğini bildirmiştir (Aile ve Sosyal Hizmetler Bakanlığı [ASHB], 2023). Sağlık kurulu raporuyla kayıtlı görme engelli sayısı 209.180'dir (ASHB, 2026). Bu iki sayı farklı tanımlara dayandığı için ayrı verilmiştir.

Basılı bilginin en kritik olduğu yer ilaçtır. Optik yardımcı kullanan görme engelli yaşlıların yalnızca %3'ü ilaç bilgisini net okuyabilmiş, %29'u ilaç yönetiminde yardıma ihtiyaç duymuştur (McCann vd., 2012). Türkiye'de görme engelli bireylerle yapılan nitel bir çalışmada en sık sorunların ilaç kullanırken yardıma ihtiyaç duymak ve son kullanma tarihini yardımsız takip edememek olduğu bulunmuştur (Doğan ve Durmaz, 2024). İlaç ambalaj kılavuzu dış ambalajda yalnızca ürün adı ve yitiliğin Braille ile yazılmasını zorunlu tutar; son kullanma tarihi için Braille yalnızca önerilir (Türkiye İlaç ve Tıbbi Cihaz Kurumu [TİTCK], 2024). Kısacası son kullanma tarihi, doz ayrıntısı ve fiyat dokunarak erişilebilir değildir.

### 2. Literatür Taraması

**Ticari cihazlar ve telefon uygulamaları.** Yirmi beş görme engelli katılımcıyla yapılan çapraz desenli bir çalışmada iki akıllı gözlük ve iki telefon uygulaması, günlük yaşama ait 14 görevde sınanmıştır. Cihazsız başlangıçta ilaç şişesi görevini 25 kişiden yalnızca 4'ü yapabilmiş; araçların doğruluğu görev başarısıyla her zaman örtüşmemiştir. Gözlüklerin fiyatı 2.499 $ ile 4.250 $ arasındadır (Seiple vd., 2025). Telefon uygulamaları ücretsiz olsa da bir eli sürekli meşgul eder; baston kullanan biri için bu, ya bastonu ya da ürünü bırakmak demektir. Elektronik yardımcı cihazların benimsenmesinde ağırlık, eller serbestliği ve bilişsel yük belirleyicidir (Dakopoulos ve Bourbakis, 2010; Bhowmick ve Hazarika, 2017). Yardımcı cihazların %29,3'ünün tamamen terk edildiği ve kullanıcının görüşünün alınmamasının terkin başlıca nedenlerinden olduğu bilinmektedir (Phillips ve Zhao, 1993).

**Yapay zekâ asistanları ve yanlış bilgi.** Büyük görsel dil modelleri fotoğraftaki yazıyı okuyup açıklayabilir, ancak hata yapar. İki hafta boyunca böyle bir uygulamayı kullanan 20 görme engelli katılımcının takip sorularına verilen 549 yanıtın 122'si (%22,2) yanlış bilgi içermiş, metin ve grafik okuma yanıtlarının %34,6'sında uydurma bilgi (halüsinasyon) görülmüştür; örnekler arasında 100 mg ile 200 mg'ın karıştırılması vardır. Buna rağmen kullanıcılar uygulamayı güvenilir bulmuştur (ortalama 3,76/5) (Gonzalez Penuela vd., 2026). Benzer biçimde, görme engelli kullanıcıların halüsinasyonu ve bağlamın yanlış yorumlanmasını en temel sorun olarak gördüğü bildirilmiştir (Xie vd., 2025). Çok kipli modellerin özellikle anlamsız karakter ve rakam dizilerinde (lot numarası, tarih, doz gibi) zayıf olduğu gösterilmiştir (Liu vd., 2024). Bu bulgular, kritik bir sayının tek bir yapay zekâ okumasına dayanarak söylenmesinin riskli olduğunu göstermektedir.

**Görmeden fotoğraf çekmek.** Görme engelli kişilerin sorduğu 31.173 görsel sorunun %28,63'ü yanıtlanamamıştır; başlıca nedenler bulanıklık, kötü ışık ve kötü kadrajdır (Gurari vd., 2018). Kalite kusuru olan görüntülerde en sık kusur uygunsuz kadrajdır (%55,6) (Chiu vd., 2020). Sesli kadraj yönlendirmesinin görme engelli kullanıcıların daha iyi fotoğraf çekmesini sağladığı gösterilmiştir (Jayant vd., 2011). Parmağa takılan bir kamerayla satır satır okuma yapan çalışmalar, kameranın ele yakın olmasının hedeflemeyi kolaylaştırdığını ancak satırı takip etmenin yorucu olduğunu göstermiştir (Shilkrot vd., 2015).

**Dokunsal (titreşimli) iletişim.** Bilekte üç titreştiriciyle oluşturulan 24 desen 40 dakikalık eğitimden sonra %99'a varan doğrulukla ayırt edilmiş, en kolay ayırt edilen özellik zamansal desen (ritim) olmuştur (Lee ve Starner, 2010). Görme engelli katılımcılarda dört motorlu bilek geri bildirimi sekiz motorlu düzenden daha hızlı ve doğru bulunmuştur (Hong vd., 2017). Sessiz ortamda sesli yönlendirme titreşimli kemerden biraz daha iyidir; sokak gürültüsünde süre farkı azalır, ancak büyük yön hataları iki ortamda da kemerle daha çoktur (Bharadwaj vd., 2019). Başka bir titreşimli kemer, sesli yönlendirmeye göre yolun daha yakından izlenmesini sağlamış ama yürüyüşü yavaşlatmıştır (Flores vd., 2015). Dokunsal arayüz tasarımında uyaranların ayırt edilebilirliği ve kanal aşırı yükünden kaçınma temel ilkelerdir (Jones ve Sarter, 2008).

**Önceki öğrenci projeleri ve patentler.** Görme engelliler için daha önce kameralı gözlükle nesne tanıyan (Anadolu Ajansı, 2022) ve sesli yön tarifi veren (Millî Eğitim Bakanlığı, 2025) öğrenci projeleri geliştirilmiştir; haberlerinde metin okuma ve kritik sayı doğrulaması anlatılmamaktadır. Yerli literatürde nesne tanıyan ve yazı okuyan sesli asistanlar (Yalçınkaya vd., 2024) ve konuma göre uyarı veren uygulamalar (Ünal ve Yüce, 2017) bulunmaktadır. Yönelime göre titreşim deseni üreten bir bileklik patentlidir (Yoo, 2025); bizim katkımız titreşimli yönlendirmenin kendisi değil, Türkçe okumayla, kritik sayı doğrulamasıyla ve kadraj koçuyla birleşmesidir.

### 3. Araştırmanın Gerekliliği ve Araştırma Sorusu

Literatürde üç boşluk görüyoruz: (i) Mevcut okuma araçları ya pahalı gözlüklerdir ya da bir eli meşgul eden telefonlardır. (ii) Yapay zekâ asistanları kritik sayıları doğrulamadan söylemektedir; bu riski ölçen ve azaltan bir tasarım bulamadık. (iii) Görmeden hedeflemeye yönelik çalışmalar telefona odaklanmıştır; bileğe takılı bir kameranın kadraj sorununu ele alan bir çalışma bulamadık. Bu nedenle araştırma sorumuz şudur:

> *Bileğe takılan düşük maliyetli bir kamera; kadraj yönlendirmesi ve iki ayrı okuyucunun karşılaştırılmasıyla, görme engelli bir kullanıcının ilaç ve ürün etiketlerindeki kritik bilgiyi elleri serbestken ve yanlış bilgi duymadan okumasını sağlayabilir mi?*

### 4. Hipotezler

- **H1 (Güvenlik):** Kritik bir değer, görsel dil modeli ve klasik yazı tanıma (OCR) aynı değeri okumadıkça seslendirilmezse, yanlış kritik değerin kullanıcıya ulaşma oranı tek okuyuculu sisteme göre en az 100 kat azalır; doğru değerlerin en az %90'ı seslendirilmeye devam eder.
- **H2 (Kadraj):** OCR'ın bulduğu kelime kutularından üretilen yön ipucu, kesik kadrajlı görüntülerde en az %95 doğru yön verir; tam kadrajlı görüntülerde gereksiz ipucu oranı %5'in altında kalır. (Bu hedefler ölçüm betiğine ölçümden önce yazılmıştır.)
- **H3 (Konfor):** Bilek sırt eğriliğine göre bedenlendirilmiş gövde, tek bedenli gövdeye göre rahat kayışta tepe temas basıncı 4,3 kPa eşiğinin altında kalan bilek oranını artırır (hedef: taranan yetişkin bilek biçimlerinin en az %95'i).

### 5. Özgün Değer

1. **Çift okuyucu:** Kritik sayı iki ayrı okuma uyuşmadan söylenmez. Açık uçlu sorularda görsel dil modeli ile OCR karşılaştırılır; doğrudan sorulan doz, tarih ve fiyatta aynı OCR motorunun iki farklı ayarı. Uyuşmazlıkta cihaz susar ve kullanıcıyı yeniden çekmeye yönlendirir. Yanlış söylemek yerine susmak bilinçli bir tasarım kararıdır.
2. **Kadraj koçu:** Kamera görüntüsünde yazının hangi kenardan kesildiği, OCR'ın zaten ürettiği kelime kutularından çok küçük bir ek işlem maliyetiyle çıkarılır ve sesle söylenir.
3. **Titreşim sözlüğü:** Tek titreşim motoruyla ritim kodlu uyarılar kullanılır; sözlüğe eklenen her yeni uyarı algısal bir mesafe modeliyle sınanır, karışma riski varsa otomatik testler başarısız olur.
4. **Görmeden bedenleme:** Gövdenin alt yüzü bilek çevresine değil bilek sırtının eğriliğine göre yedi bedene ayrılmıştır; kullanıcı dokunarak ayırt edilen bir "beden tarağı" ile bedenini kendisi seçer.
5. **Mahremiyet:** Giyilebilir gövdenin tasarımında kamerayı kapatan sürgülü bir kapak vardır; kullanıcı kapalı olduğunu parmağıyla doğrulayabilir. 1. prototipte kamerayı örten bir parça yoktur. Yazı tanıma da görsel dil modeli de kendi sunucumuzda çalışır; fotoğraf okunmak için dışarıdaki bir servise gönderilmez.

## Yöntem

### 1. Araştırma Deseni

Projede mühendislik tasarım süreci (problemi tanımlama, araştırma, gereksinim belirleme, alternatif üretme ve seçme, prototip, test ve yeniden tasarım) izlenmiştir. Hipotezler deneysel ve hesaplamalı yöntemle sınanmıştır. Tasarım kararları tek seferde verilmemiş; her test sonucu bir önceki adıma geri bildirim olarak dönmüştür (bkz. Tablo 3).

### 2. Gereksinimler

Literatürden ve rakip ürün incelemesinden çıkan ihtiyaçları ölçülebilir gereksinimlere dönüştürdük (Tablo 1).

**Tablo 1.** İhtiyaç, gereksinim ve doğrulama yöntemi eşlemesi

| İhtiyaç | Gereksinim (ölçüt) | Doğrulama |
| :--- | :--- | :--- |
| Yanlış doz ve tarih duymamak | Yanlış kritik değer riski tek okuyucuya göre ≥100 kat az; doğru değer söyleme ≥%90 | H1 hesaplamalı deney, Deney A |
| Görmeden hedeflemek | Kesik yazıda doğru yön ≥%95; tam kadrajda gereksiz ipucu ≤%5 | H2 hesaplamalı deney |
| Elleri serbest okumak | Tek tuşla okuma; tuşa basıştan ilk sese kadar geçen süre ölçülür | Deney B |
| Gün boyu takabilmek | Rahat kayışta tepe basınç ≤4,3 kPa | H3 modeli, Deney C |
| Mahremiyet | Kamera kullanılmadığında fiziksel olarak kapalı ve dokunarak doğrulanabilir (2. kuşak gövde; 1. prototip karşılamaz) | Tasarım incelemesi |
| Düşük maliyet ve yerel üretim | Okul atölyesinde temin edilebilen hazır modüller ve 3B baskı | Malzeme listesi |
| Türkçe ve internetsiz kullanım | Türkçe tarih, doz ve fiyat biçimleri; bütün modeller yerel sunucuda; sunucu yoksa telefonda çevrimdışı OCR | Otomatik testler |
| Basit etkileşim | İki fiziksel tuş (OKU, DUR); dokunmatik ekran yok | Tasarım incelemesi |

### 3. Alternatiflerin Karşılaştırılması

Kamerayı nereye yerleştireceğimizi dört alternatif üzerinden karşılaştırdık (Tablo 2). Ağırlıklar ve puanlar ekibimizin literatüre dayalı değerlendirmesidir. Bileklik en yüksek puanı aldı: okunacak nesne aynı elle tutulduğu için kamera nesneye kendiliğinden yakın durur. Fark küçüktür; ancak bütün ağırlıklar eşit alındığında da bileklik ilk sıradadır (bileklik 24, telefon 23, boyuna asılı kamera 22, gözlük 19 puan).

**Tablo 2.** Kamera konumu alternatiflerinin karar matrisi (1 = kötü, 5 = iyi)

| Ölçüt (ağırlık) | Telefon uygulaması | Kameralı gözlük | Boyuna asılı kamera | Bileklik |
| :--- | :---: | :---: | :---: | :---: |
| Eller serbest (3) | 1 | 5 | 5 | 4 |
| Düşük maliyet (3) | 5 | 2 | 4 | 4 |
| Hedefleme kolaylığı (2) | 3 | 5 | 2 | 4 |
| Mahremiyet ve sosyal kabul (2) | 4 | 2 | 3 | 4 |
| Konfor (2) | 5 | 3 | 4 | 4 |
| Okulda yapılabilirlik (2) | 5 | 2 | 4 | 4 |
| **Ağırlıklı toplam** | **52** | **45** | **53** | **56** |

### 4. Sistem Tasarımı

Sistem dört parçadan oluşur (Şekil 1). Bileklik fotoğrafı çeker ve kablosuz ağ üzerinden şifreli bağlantıyla okuma sunucusuna gönderir. Sunucu kendi bilgisayarımızdır. Önce görüntünün karanlık, bulanık ya da parmakla kapalı olup olmadığını denetler. Ardından açık kaynak bir OCR motoruyla (Tesseract 5.5, Türkçe ve İngilizce dil verisi) yazıyı okur, kadraj ipucunu hesaplar ve cevabı Türkçe ses dosyası olarak geri gönderir. Kullanıcı soru sorduysa (ör. "Son kullanma tarihi ne?") son kullanma tarihi, doz ve fiyatı Türkçe biçim kurallarıyla ayıklayıp cevabın başına koyar. Açık uçlu sorularda aynı sunucuda yerel çalışan bir görsel dil modeli de (Gemma 4 E4B) kullanılır; modelin söylediği kritik sayılar çift okuyucu denetiminden geçer. Yalnız OCR ile cevaplanan kritik sayı sorularında aynı kare ikinci bir OCR ayarıyla yeniden okunur ve iki okuma uyuşmazsa sayı söylenmez. Bu düzende okuma için internet gerekmez; bilekliğin sunucuyla aynı ağda olması yeterlidir. İlaç kutusunun karekodu kareye girmişse son kullanma tarihi doğrudan karekoddan alınır. Sunucu yoksa kullanıcı telefon uygulamasını açıp telefonun kamerası ve çevrimdışı OCR ile okuyabilir; bileklik okumayı günlük kullanımda kendiliğinden telefona devretmez.

![Şekil 1](sekiller/sekil_sistem.png)

**Şekil 1.** REHBER sistem mimarisi (1. prototip).

**Çift okuyucu algoritması.** Görsel dil modeli kritik değerleri (tür ve değer olarak) ayrı bir alanda döndürür ve bunları kendi konuşma metnine yazmaz. Her değer OCR'ın okuduğu metinle karşılaştırılır. Karşılaştırmadan önce iki değer de aynı biçime getirilir: "500mg", "500 mg" ve "500 miligram" aynı sayılır; tarih "03/2028", "03.2028" ya da "Mart 2028" biçiminde olabilir. Dozda modelin okuduğu doz, OCR metninde geçen dozlardan biriyle aynı olmalıdır. Son kullanma tarihinde yalnızca etiketli alan (SKT) kabul edilir. Fiyatta etiketli alan önceliklidir; etiket yoksa OCR'ın okuduğu tutarlara bakılır. Üretim tarihi ve birim fiyat doğrulama için kullanılamaz. Değer iki okuyucuda aynıysa söylenir. Farklıysa ya da OCR değeri bulamadıysa doz, son kullanma tarihi, fiyat ve banknot değeri hiçbir biçimde söylenmez. Kullanıcıya örneğin "Doz bilgisini doğrulayamadım, bu yüzden söylemiyorum." denir ve ardından bir yeniden çekim ipucu verilir (Şekil 2). Hat numarası ise "gibi görünüyor ama doğrulayamadım, şoföre de sor" çekincesiyle söylenir. Ayrıca "güvenle geçebilirsin" gibi kesin güvenlik ifadeleri kurallı bir süzgeçle silinir.

![Şekil 2](sekiller/sekil_cift_okuyucu.png){12cm}

**Şekil 2.** Çift okuyucu karar akışı.

**Kadraj koçu.** OCR motoru her kelime için bir kutu (konum ve boyut) üretir. Kutuların görüntü kenarına %1,5'ten yakın olması o kenarda yazının kesildiğini gösterir. İki yandan kesilme "uzaklaş", ortanca kelime boyunun görüntünün %1,2'sinden küçük olması "yaklaş" anlamına gelir. Yarım kesilmiş harfleri OCR kelime saymadığı için kenar şeridinde koyu-açık geçiş sıklığına da bakılır. Sonuç "Yazının sağı kadraj dışında kalmış; bileğini biraz sağa çevir." gibi tek bir öneriye dönüştürülür.

**Titreşim sözlüğü.** Prototipte tek bir titreşim motoru vardır. Uyarılar kısa (70 ms) ve uzun (260 ms) vuruşların ritimleriyle kodlanmıştır. Literatürde ritmin bilekte en iyi ayırt edilen özellik olduğu gösterildiği için (Lee ve Starner, 2010) şiddet farkı yerine ritim farkı kullanılmıştır. Aynı anda karşılaşılabilecek ve konuşma ya da sesle ayrılmayan her uyarı çifti için vuruş sayısı, süre ve aralık farklarından bir algısal mesafe hesaplanır; mesafe eşiğin altındaysa otomatik test başarısız olur.

**Prototipler.** İki prototip hattı geliştirdik (Şekil 3). **1. prototip**, hazır modüllerle kurulan bir kanıt cihazıdır: kameralı mikrodenetleyici kartı, kamerayı ±45° çeviren mikro servolu tambur, ses yükselteci ve hoparlör, titreşim motoru ve sürücü transistörü, ivmeölçer, uydu konum alıcısı, iki tuşlu analog giriş ve 400 mAh lityum polimer pil (Ek 1). Kasası PETG malzemeden 3B yazıcıda tek tablada basılacak biçimde tasarlanmıştır (Ek 2). **2. kuşak giyilebilir gövde** ise 16,9 g'lık, bilek eğriliğine oturan, yedi alt yüz bedenli bir tasarımdır; bu gövde için önce aynı kütle ve ağırlık merkezine sahip bir **konfor maketi** basılır.

![Şekil 3](sekiller/sekil_prototipler.png){9.5cm}

**Şekil 3.** Prototiplerin bilgisayar destekli tasarım görünümleri: (a) 1. prototip kasası, (b) 2. kuşak gövde, (c) beden tarağı, (d) dokunsal mahremiyet kapağı. ⟦DOLDUR: Basılan ve monte edilen 1. prototipin fotoğrafını bu şeklin yanına ya da yerine ekleyin.⟧

**Yinelemeli tasarım.** Tasarımı kendi testlerimizin sonuçlarına göre değiştirdik (Tablo 3).

**Tablo 3.** Testlerin tasarımı değiştirdiği başlıca yinelemeler

| Ne bulduk | Nasıl bulduk | Ne değiştirdik |
| :--- | :--- | :--- |
| Giyilebilir gövdede kamera tamburunun motoru kabukla 33,8 mm³ çakışıyor ve 0,45 mm dışarı taşıyordu | Parça çakışma testi | Hareketli parçayı kaldırıp sabit kamera, sürgülü mahremiyet kapağı ve kapak algılayıcısına geçtik |
| Düz tabanlı gövdede tepe basınç 13,1–14,3 kPa çıktı | Konfor modeli | Alt yüzü bilek eğriliğine göre kavisli yaptık ve 7 bedene ayırdık |
| Herkese tek beden verildiğinde 45 bilekten yalnız 20'si eşik altında kaldı | Konfor modeli | Beden tarağıyla görmeden beden seçimi ekledik |
| Çift okuyucunun ilk ölçümünde 900 yanlış okumanın 54'ü (%6) sese ulaştı | Geliştirme ölçümü | Birim fiyatın fiyat sanılması gibi 5 hatayı düzelttik; aynı koşulda 9.000'de 3'e indi |
| Kadraj koçu üst kenar kesiklerini %5, alt kenar kesiklerini %23 yakalıyordu | Geliştirme ölçümü | Kenar şeridinde yarım harf izi aramayı ekledik |
| Eski 27 uyarılık titreşim sözlüğünde 55 karışabilir çift vardı | Algısal mesafe modeli | Sözlüğü yeniden tasarladık; karışabilir çift 0'a indi (konuşma ya da sesle ayrılanlar hariç) |
| Mesafe algılayıcıyla engel uyarısı hedefi tutmadı (%48,9) | Benzetim | Engel uyarısını kapsam dışına aldık; bastonun yerine geçmediğini açıkça belirttik |

### 5. Deneyler ve Ölçümler

Hipotezleri iki tür deneyle sınadık: **hesaplamalı deneyler** (gerçek yazılım ve gerçek OCR motoru, sentetik görüntüler) ve **fiziksel deneyler** (prototip ve gerçek ürünlerle). Başvuru aşamasındaki deneylerin hiçbirinde insan katılımcı yoktur. Ham sonuçlar Ek 3 (hesaplamalı) ve Ek 4'te (fiziksel) verilmiştir.

**Deney H1 (hesaplamalı, çift okuyucu).** Türkçe ilaç kutusu, raf fiyat etiketi ve gıda etiketi görüntüleri, doğru değerleri bilinerek bilgisayarda üretildi. Her etikette tuzak sayılar da vardı: üretim tarihi, lot numarası, birim fiyat ve adet. Görüntüler üç zorluk düzeyinde bozuldu: temiz; orta (hafif bulanıklık ve düşük kontrast); zor (loş, bulanık, eğik, gürültülü, küçük ve sıkıştırılmış). Görsel dil modelinin yanlış okuması benzetildi; model bu deneyde çalıştırılmadı: rakam görsel olarak benzer bir rakamla değiştirildi (ör. 8→3), sıfır eklendi veya silindi, ondalık kaydırıldı ya da etiketteki başka bir sayı (ör. üretim tarihi) okundu. En kötü durumu sınamak için model, yanlış sayıyı cevabın içine de yazdı. Her görüntü sunucunun gerçek OCR ve doğrulama kodundan geçti. *Bağımsız değişken:* okuma yolu (tek okuyucu ya da çift okuyucu) ve görüntü zorluğu. *Bağımlı değişkenler:* yanlış değerin sese ulaşma oranı ve doğru değerin söylenme oranı. *Kontrol değişkenleri:* aynı görüntüler, aynı OCR sürümü ve ayarları, aynı doğrulama kodu.

**Tekrarlanabilirlik ve aşırı uyumdan kaçınma.** Ölçümler rastgele sayı üreteci "tohum" numarasıyla yeniden üretilebilir. Geliştirme sırasında kullandığımız tohumlarla (1–5) hata bulup düzelttik; raporlanan sonuçlar ise geliştirmede hiç kullanılmamış tohumlardan (6, 7, 8; toplam 4.500 görüntü) gelir. Sonucu ayrıca hiç görülmemiş bir tohumla (21; 1.500 yeni görüntü) yeniden ürettik.

**İstatistik.** Oranlar için %95 Wilson güven aralığı verdik. "En az kaç kat azalma" sonucunu, daha tutucu olan Clopper-Pearson kesin üst sınırından hesapladık. Aynı etiket alanına yapılan 10 yanlış okuma denemesi aynı OCR okumasını paylaştığı için bağımsız değildir; bu yüzden sonucu etiket alanı düzeyinde de (küme önyüklemesi ve tutucu küme sınırı) hesapladık. İki okuyucunun hatalarının bağımsız olmayabileceğini hesaba katmak için ayrıca bir **duyarlılık analizi** yaptık. En kötü durumda iki okuyucu her seferinde aynı hatayı yapar. O zaman çift okuyucunun riski, OCR'ın o alandaki kendi hata oranıyla (o) sınırlıdır: risk ≤ e·p + min(e, o). Burada e modelin hata oranı, p ise ölçülen bağımsız sızma oranıdır.

**Deney H2 (hesaplamalı, kadraj koçu).** Aynı türde etiket metinleri, yazı bloğunun konumu bilinerek büyük bir tuvale çizildi ve yedi senaryoda kırpıldı: sol, sağ, üst veya alt kenardan kesik; iki yandan kesik ("uzaklaş"); yazı çok küçük ("yaklaş"); tam kadraj. Her senaryoda tohum başına 300 deneme yapıldı (görülmemiş tohumlar 12 ve 13; yeniden üretim tohumu 22). *Bağımlı değişken:* önerilen yönün doğru olma oranı. Hedefler (≥%95 doğru yön, ≤%5 gereksiz ipucu) ölçüm betiğine ölçümden önce yazılmıştı.

**Deney H3 (model, konfor).** Gövdenin gerçek 3B modeli 0,25 mm'lik ızgarada bilek modeli üzerine oturtuldu. Bilek kesiti elips kabul edildi. Yetişkin bilek çevresi aralığını kapsayan 9 değer (142–191 mm) ile 5 kesit biçimi (derinlik/genişlik oranı 0,62–0,78) birleştirilerek 45 bilek biçimi tarandı; bu bir nüfus örneklemi değil, parametre ızgarasıdır. Yumuşak doku, birim çökmede basınç üreten yaylar olarak (Winkler modeli, 15 kPa/mm) modellendi. Kayış gerginliği 1,5 N kabul edildi. *Bağımsız değişken:* bedenlendirme (eğriliğe göre beden ya da herkese tek beden) ve gövde biçimi. *Bağımlı değişken:* tepe ve ortalama temas basıncı. Eşik olarak, basınç yarası literatüründe kılcal damar basıncının üst ucu diye yaygın kullanılan 32 mmHg (≈4,3 kPa) tasarım ölçütü olarak alındı (Kruger vd., 2013). Aynı kaynağın verdiği aralığın (12–32 mmHg) alt ucu çok daha katı bir eşik olurdu; bu yüzden sonuçlarımızı karşılaştırma amaçlı yorumluyoruz. Doku sertliği ve kayış gerginliği varsayımdır; bu yüzden hesap daha sert doku (25 kPa/mm) ve sıkı kayışla (3,0 N) da yinelendi. Bütün varsayımlar ve 45 bileğin sonuçları Ek 5'tedir.

**Deney A (fiziksel, gerçek fotoğrafla çift okuyucu).** 30 gerçek ürün kullanılır: 15 boş ilaç kutusu, 10 gıda etiketi, 5 raf etiketi veya fiş. Her ürün sabit bir aparatta, üç ışık düzeyinde (yaklaşık 50, 300 ve 1000 lüks; telefon ışık ölçer uygulamasıyla) ve üç açıda (0°, 20°, 40°), 1. prototipte kullanılan kartla aynı model kamera kartıyla, flaşsız çekilir. Böylece 270 fotoğraf elde edilir. Doğru değerleri iki ekip üyesi birbirinden bağımsız yazar; uyuşmazlıkta üçüncü üye bakar. Aynı fotoğraflar üç yoldan geçirilir: yalnız OCR (tek okuma), yalnız yerel görsel dil modeli ve çift okuyucu (eşleştirilmiş tasarım). Yollar kesin McNemar testiyle karşılaştırılır. Aynı ürünün fotoğrafları birbirinden bağımsız olmadığı için sonuç ürün düzeyinde de verilir. Geçme ölçütleri ölçümden önce yazılmıştır: çift okuyucu yalnız modelden anlamlı biçimde az yanlış söylemeli (iki karşılaştırma için düzeltilmiş eşik p < 0,025) ve modelin doğru okuduğu değerlerin en az %90'ını söylemelidir. Deney A'nın amacı yaklaşık 500 kritik değer okumasıyla 100 katlık azalmayı yeniden göstermek değildir; duyarlılık analizinin iki girdisini, modelin hata oranını (e) ve OCR'ın hata oranını (o), gerçek fotoğraflarda tahmin etmektir. Örneklem küçük farkları göstermeye yetmez: modelin yanlış oranı yaklaşık %2'nin altındaysa farkı gösterme olasılığı %80'in altına iner; okumalar birbirinden bağımsız olmadığı için bu sınır gerçekte daha yüksektir. Hiç yanlış çıkmazsa gerçek oran için yalnız yaklaşık %0,6'lık bir üst sınır verilebilir. Ayrıca 6–16 punto arası yazılar içeren bir test kartıyla 10, 15 ve 20 cm uzaklıkta okunabilen en küçük punto belirlenir. Protokolün ilk taslağındaki bulut modeli, ölçümden önce (11 Aralık 2026) yerel modelle değiştirildi; hipotez eşikleri değişmedi.

**Deney B (fiziksel, tezgâh ölçümleri).** 1. prototipin kütlesi (0,1 g duyarlıklı terazi) ve boyutları ölçülür. Okuma döngüsündeki akım USB akım ölçerle, tam dolu pilin boşalma süresi ise tekrarlı okuma döngüsüyle ölçülür. 30 dakikalık çalışmadan sonra kasa yüzey sıcaklığı kızılötesi termometreyle ölçülür. Tamburun 45° dönme süresi, 30 cm'deki ses düzeyi (arka plan gürültüsü ayrı ölçülerek) ve tuşa basıştan ilk sese kadar geçen süre de kaydedilir. Zaman ölçümlerinde her koşul 20 kez tekrarlanır.

**Deney C (fiziksel, konfor maketi basınç ölçümü).** İnsan bileği yerine silikon veya köpükten bir bilek benzeri (fantom) kullanılır. Üzerine bilinen ağırlıklarla kalibre edilmiş üç ince kuvvet algılayıcı direnç yerleştirilir. Kavisli konfor maketi ile aynı kütlede düz tabanlı bir maket, rahat ve sıkı kayışta karşılaştırılır. Ölçülen basınç modelin tahminiyle aynı grafikte gösterilir.

**Yazılım güvencesi.** Okuma sunucusu, telefon uygulaması ve gömülü yazılım otomatik testlerle denetlenir. Bu testler araştırma bulgusu değildir; ölçüm düzeneğimizin doğru çalıştığını gösterir.

### 6. Araçlar

3B tasarım için açık kaynak OpenSCAD, dilimleme için PrusaSlicer 2.9.2, ölçüm ve analiz için Python kullanıldı. Gömülü yazılım C++ ile yazıldı; telefon uygulaması Android için Java ile geliştirildi. Kullanılan ölçüm aletleri: ⟦DOLDUR: Deney A–C'de kullandığınız terazi, akım ölçer, termometre, ışık ölçer ve ses ölçerin model adlarını, ölçüm aralıklarını ve duyarlılıklarını yazın. Ardından deneylerin nerede, hangi günlerde ve kaç ekip üyesiyle yapıldığını ekleyin (ad yazmadan).⟧

### 7. Etik ve Güvenlik

Bu rapordaki deneylerin hiçbirinde insan katılımcı yoktur. Görüşmeler ve kullanılabilirlik denemeleri yalnız kurum izinleri, Millî Eğitim Bakanlığı araştırma izni (gerekirse), imzalı gönüllü katılım formları ve 18 yaş altı için veli onamı alındıktan sonra yapılacaktır. Onam formları (Ek 6) sesli okunacak, büyük punto ve isteğe göre Braille biçimde verilecektir. Deneylerde gerçek ilaç değil boş kutular kullanılır. Lityum polimer pil için koruma devreli hücre kullanılır, şarj akımı ilk denemeden önce düşük bir değere ayarlanır ve pil yanmaz torbada saklanır. REHBER tıbbi cihaz olarak sunulmamaktadır; ürüne dönüşürse hangi sınıfa girdiği yetkili kuruma sorulacaktır. Doz bilgisi yalnızca doğrulandığında söylenir, cihaz doz önermez; ne kadar ilaç alınacağı sorulursa eczacıya ya da doktora yönlendirir. Görüntüler sunucuda saklanmaz ve hiçbir bulut servisine gönderilmez; içlerindeki konum ve kamera bilgileri (EXIF) silinir.

## Proje İş-Zaman Çizelgesi

İş paketleri ve zamanlaması Tablo 4'te, seçilmiş tasarım kararları Ek 7'dedir.

**Tablo 4.** İş-zaman çizelgesi (✓ tamamlandı, ● sürüyor/planlandı)

| İş paketi | Başarı ölçütü | Tem | Ağu | Eyl | Eki | Kas | Ara | Oca |
| :--- | :--- | :-: | :-: | :-: | :-: | :-: | :-: | :-: |
| 1. Problem tanımı, literatür ve rakip incelemesi | Gereksinim tablosu | ✓ | ✓ | | | | ✓ | |
| 2. Alternatifler, sistem ve bileşen seçimi | Karar matrisi ve malzeme listesi | | ✓ | ✓ | | | | |
| 3. 1. prototip kasası tasarımı ve dilimleme | Tek tablada basılabilir kasa | | | ✓ | ✓ | ✓ | | |
| 4. Okuma sunucusu, uygulama ve gömülü yazılım | Otomatik testlerin tamamı geçer | | | ✓ | ✓ | ✓ | ✓ | |
| 5. Çift okuyucu, kadraj koçu, titreşim sözlüğü | H1 ve H2 deneyleri | | | | | ✓ | ✓ | |
| 6. 2. kuşak giyilebilir gövde ve konfor modeli | H3 modeli, 7 beden | | | | | ✓ | ✓ | |
| 7. Malzeme, baskı, montaj | Çalışan 1. prototip | | | | | | ● | |
| 8. Deney A, B, C | Ölçüm tabloları ve şekiller | | | | | | ● | |
| 9. İzinler, görüşme ve deneme hazırlığı | İzin belgeleri | | | | | | ● | ● |
| 10. Rapor ve başvuru | Rapor yüklenir | | | | | | ● | ● |

⟦DOLDUR: Ay aralıklarını kendi çalışma kayıtlarınızla karşılaştırıp gerekirse düzeltin.⟧

## Bulgular

### 1. Çift Okuyucu (H1, hesaplamalı deney)

Görülmemiş üç tohumda 4.500 görüntü üzerinde 67.500 benzetilmiş yanlış model okuması ve 20.250 doğru okuma denendi (Tablo 5).

**Tablo 5.** Çift okuyucunun sonuçları (tohum 6–8)

| Ölçü | Değer | %95 güven aralığı |
| :--- | :--- | :--- |
| Yanlış kritik değerin sese ulaşması (tümü) | 10 / 67.500 (%0,015) | üst sınır %0,027 |
| — Doz / Son kullanma tarihi / Fiyat | 5 / 22.500 · 1 / 33.750 · 4 / 11.250 | — |
| — Temiz ve orta görüntüler | 0 / 45.000 | — |
| — Zor görüntüler | 10 / 22.500 | — |
| Tek okuyucuya göre azalma (her denemeyi bağımsız sayan hesap) | en az 3.671 kat | Clopper-Pearson |
| Sızan etiket alanı / küme düzeyinde azalma | 4 / 6.750 alan; en az ≈3.070 kat (önyükleme), en az ≈1.650 kat (tutucu küme sınırı) | — |
| Doğru değerin söylenme oranı (bedel) | 19.935 / 20.250 (%98,4) | %98,3–98,6 |
| Yalnız OCR'ın yanlış değer çıkarma oranı: doz / tarih / fiyat | 12/2.231 (%0,54) · 8/3.325 (%0,24) · 12/1.120 (%1,07) | — |
| Yeniden üretim (tohum 21, 1.500 yeni görüntü): yanlış sese ulaşan / doğru söylenen | 0 / 22.500 · 6.675 / 6.750 (%98,9) | %98,6–99,1 |

Sese ulaşan 10 yanlış değerin tamamında iki okuyucu aynı hatayı yapmıştı ve hepsi yalnızca 4 etiket alanından geliyordu. Üç etikette iki okuyucu aynı rakamı aynı biçimde karıştırdı (6 sızma; ör. 250 mg yerine 280 mg). Bir etikette ise ikisi de birim fiyatı fiyat sandı (4 sızma). Hepsi zor görüntülerdeydi. Doğru değerin söylenme oranı zor görüntülerde %97,0'a düştü (Şekil 4).

![Şekil 4](sekiller/sekil_zorluk.png)

**Şekil 4.** Görüntü zorluğuna göre doğru değerin söylenme oranı (Wilson %95 güven aralığıyla) ve sese ulaşan yanlış değer sayısı.

Duyarlılık analizinde (Şekil 5, Tablo 6) iki okuyucunun her zaman aynı hatayı yaptığı en kötü durum varsayıldı. Bu durumda yanlış söyleme riski, OCR'ın o alandaki kendi hata oranını (%0,24–1,07) aşamaz. Literatürdeki %22,2'lik yanlış yanıt oranı varsayılırsa çift okuyucu riski doz için 41, tarih için 91, fiyat için 21 kat azaltır. OCR hata oranının %95 üst sınırı kullanıldığında bu değerler 24, 47 ve 12 kattır.

![Şekil 5](sekiller/sekil_duyarlilik.png)

**Şekil 5.** Modelin hata oranına göre yanlış kritik değerin söylenme riski: tek okuyucu, bağımsız hatalı çift okuyucu ve en kötü durumda çift okuyucu (logaritmik eksenler).

**Tablo 6.** En kötü durumda (tam bağımlı hata) çift okuyucunun risk azaltması (parantez içinde: OCR hata oranının %95 üst sınırıyla)

| Modelin hata oranı (e) | Doz | Son kullanma tarihi | Fiyat |
| :--- | :---: | :---: | :---: |
| %5 | 9 kat (5) | 21 kat (11) | 5 kat (3) |
| %22,2 | 41 kat (24) | 91 kat (47) | 21 kat (12) |
| %34,6 | 64 kat (37) | 141 kat (72) | 32 kat (19) |

**Modelsiz yolda ikinci okuma (sonraki iyileştirme).** Bu ölçümden sonra, görsel dil modelinin kullanılmadığı yola aynı kareyi farklı bir ayarla ikinci kez okuyan bir OCR kanalı ekledik. Bu yolu altı görülmemiş tohumda (her biri 2.400 yeni görüntü) birer kez ölçtük ve gördüğümüz hataları tohumlar arasında düzelttik. Tek okumanın toplam 48 yanlış cevabından 11'i denetimi geçti (sırasıyla 1/9, 0/13, 1/8, 2/6, 7/9, 0/3): 5'inde sayı yanlıştı, 6'sında güç okunamamış ve bu söylenmemişti. 21.289 doğru değerin 302'si (%1,4) söylenmedi. Beşinci tohumda "75 mg" yerine "5 mg" söylendi: OCR 7 rakamını eğik çizgi okumuştu. Sonuç ne olursa olsun kodu değiştirmeyeceğimizi yazmıştık; 15 kat doz hatasını bırakmamak için bu karardan döndük, kuralı ekledik ve yeni kodu altıncı tohumda ölçtük (0/3). Altıncı tohumda böyle bir okuma çıkmadı; bu kuralın kanıtı yalnız otomatik testlerdir. Aynı altı tohumda görsel modelli çift okuyucuda 216.000 benzetilmiş yanlışın 5'i geçti (ör. "850 mg" yerine "860 mg"). Daha küçük bir ara ölçüm (tohum 46, 1.500 görüntü; modelsiz yolda 1/8) bu toplamların dışındadır. İki kanal aynı motoru paylaştığı için ikisi aynı yanlışı okuyabilir (ör. "2,5 mg" yerine "2,9 mg"); bu denetim, birbirinden farklı iki okuyucunun yerini tutmaz.

### 2. Kadraj Koçu (H2, hesaplamalı deney)

Kesik yazı senaryolarında 3.000 denemenin 2.885'inde doğru yön önerildi (%96,2; %95 GA %95,4–96,8). Tam kadrajlı 600 görüntünün hiçbirinde gereksiz ipucu verilmedi (0/600; Wilson üst sınırı %0,64). Kesik senaryolardaki 115 hatanın 64'ünde hiç ipucu verilmedi. Kalan 51 hata "uzaklaş" senaryosundaydı: yazı iki yandan kesikken koç yalnız bir kenarı söyledi (44 kez sol, 7 kez sağ). Tek kenardan kesik yazıda yanlış yön hiç söylenmedi. Yeniden üretimde (tohum 22) doğru yön oranı %96,7 (1.450/1.500), gereksiz ipucu 0/300 oldu. Tek tek bakıldığında "uzaklaş" senaryosu %89,0 (534/600) ile hedefin altında kaldı. Çok küçük yazıda "yaklaş" önerisi ise yalnız %13,8 (83/600) doğru çıktı (Şekil 6). Bu ölçümden sonra kelime kutusu yokken yazı satırı izini doğrudan görüntüde arayan bir kural ekledik. Görülmemiş tohum 44'te aynı karelerde "yaklaş" doğruluğu %11,7'den (35/300) %85,3'e (256/300) çıktı; yazısız karelerde yanlış "yaklaş" 1/300'den 7/300'e yükseldi, kesik yazıda doğru yön oranı değişmedi (1.447/1.500; %96,5).

![Şekil 6](sekiller/sekil_kadraj.png)

**Şekil 6.** Kadraj koçunun senaryolara göre doğru öneri oranı (Wilson %95 güven aralığıyla).

### 3. Konfor ve Bedenlendirme (H3, model)

Eğriliğe göre beden seçildiğinde 45 yetişkin bileğinin 45'inde tepe basınç 4,3 kPa'nın altında kaldı (en kötü 4,22 kPa). Herkese tek beden (M) verildiğinde bu sayı 20/45'e düştü (en kötü 10,2 kPa); öteki yetişkin bedenlerinin hiçbiri tek başına 20'yi geçmedi (Şekil 7). Gövde biçimlerinin karşılaştırması Tablo 7'dedir. İki çocuk bedeni eklenince 115–140 mm'lik 30 çocuk bileğinde eşik altında kalan bilek sayısı 16'dan 27'ye çıktı.

Sonuç varsayımlara duyarlıdır. Doku daha sert alınırsa (25 kPa/mm) aynı kayışla 45 bileğin 37'si eşiğin altında kalır (en kötü 4,95 kPa); kayış 1,0 N'a gevşetilince sayı yeniden 45'e çıkar. Kayış sıkılırsa (3,0 N) yalnız 3 bilek eşiğin altında kalır.

![Şekil 7](sekiller/sekil_konfor.png)

**Şekil 7.** 45 model bileğinde tepe temas basıncı: eğriliğe göre beden ile herkese tek beden.

**Tablo 7.** Gövde tasarımlarının konfor modeli sonuçları (rahat kayış; ilk üç satır 4 referans bilekte: küçük ve ortanca kadın, ortanca ve büyük erkek)

| Gövde | Kütle | Tepe basınç | Sallanma güvenlik katsayısı (≥5 iyi) | Önkol boyunca uzunluk |
| :--- | :---: | :---: | :---: | :---: |
| 1. prototip (düz taban) | ≈120 g (tahmin) | 5,7–5,9 kPa | 0,2 | 63 mm |
| Ara sürüm (düz taban, ince) | 19,9 g | 13,1–14,3 kPa | 3,6–4,0 | 47 mm |
| 2. kuşak gövde, tek beden (M) | 16,9 g | 2,6–5,8 kPa | 18,8–27,9 | 35 mm |
| 2. kuşak gövde, eğriliğe göre beden (45 bilek biçimi) | 16,2–17,1 g | 2,3–4,2 kPa | — | 35 mm |

### 4. Titreşim Sözlüğü ve Engel Uyarısı (model)

Algısal mesafe modelinde eski 27 uyarılık sözlükte karışabilir 55 uyarı çifti vardı; yeniden tasarlanan sözlükte, konuşma ya da sesle ayrılan uyarılar dışında bu sayı 0'dır. Bileğe takılan tek bölgeli mesafe algılayıcıyla yapılan engel uyarısı benzetiminde zamanında uyarı oranı %48,9 oldu ve %95 hedefi karşılanmadı. Duvarlar %96, göğüs hizasındaki kapı kanatları %88,5, direkler %42,7 oranında zamanında yakalandı. Baş hizasındaki kapı ve tabelalar %6,9–11,5, cam yüzeyler %0 oranında yakalanabildi. Benzetilen 12 saatlik yürüyüşte hiç yanlış acil uyarı görülmedi. Cam kırılması uyarısının ilk ölçümü yetersiz çıkmıştır (16 kırılmanın 4'ü); bu özellikler Öneriler bölümünde gelecek çalışma olarak ele alınmıştır.

### 5. Prototip Üretimi ve Fiziksel Ölçümler (Deney A, B, C)

Birinci prototip toplanmıştır: kasası basılmıştır ve kamera kartı kasanın içinde okuma yapmaktadır. Parça maliyeti 23–26 Kasım 2026 tarihli mağaza fiyatlarıyla 3.737,93 TL'dir (3.287,93 TL parça ve 450 TL kargo); alet ve sarf malzemesi dahil toplam 7.201,41 TL'dir. Okuma sunucusu olarak kullandığımız ekran kartlı bilgisayar bu tutara dahil değildir. Dilimleyici hesabına göre kasa tek tablada 52,55 g PETG ile 6 saat 29 dakikada basılır. Cihaz yazılımı prototip için seçilen karta uyarısız derlenmiştir; son derlemede program alanının yaklaşık %75'ini ve çalışma belleğinin yaklaşık %35'ini kullanmaktadır.

Gerçek fotoğraflarla yapılan Deney A'nın sonuçları Tablo 8'de, tezgâh ölçümleri (Deney B) Tablo 9'da verilmiştir.

**Tablo 8.** Deney A: gerçek fotoğraflarda okuma yollarının karşılaştırması

| Okuma yolu | Yanlış kritik değerin söylenmesi | Doğru değerin söylenmesi | "Tekrar çek" oranı |
| :--- | :---: | :---: | :---: |
| Yalnız OCR | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ |
| Yalnız model | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ |
| Çift okuyucu | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ | ⟦DOLDUR⟧ |

⟦DOLDUR: Işık × açı ısı haritası şekli, McNemar p değerleri ve 10/15/20 cm'de okunan en küçük punto.⟧

**Tablo 9.** Deney B: 1. prototipin tezgâh ölçümleri (ortalama ± standart sapma, n = 20)

| Ölçü | Sonuç |
| :--- | :--- |
| Kütle / boyut | ⟦DOLDUR⟧ |
| Okuma döngüsünde ortalama ve tepe akım | ⟦DOLDUR⟧ |
| Tam dolu pille okuma sayısı ve süre | ⟦DOLDUR⟧ |
| 30 dakika sonra kasa yüzey sıcaklığı | ⟦DOLDUR⟧ |
| Tamburun 45° dönme süresi ve 30 cm'de ses düzeyi | ⟦DOLDUR⟧ |
| Tuşa basıştan ilk sese kadar geçen süre | ⟦DOLDUR⟧ |

⟦DOLDUR: Deney C, konfor maketi ve bilek fantomunda ölçülen basınç ile modelin karşılaştırma grafiği.⟧

## Sonuç ve Tartışma

**H1 desteklendi (hesaplamalı deney düzeyinde).** Hedefimiz yanlış değer riskini en az 100 kat azaltmak ve doğru değerlerin en az %90'ını söylemekti. Benzetilen hatalarda risk her denemeyi bağımsız sayan hesapla en az 3.671 kat, aynı etiket alanındaki denemelerin bağımlılığını hesaba katan tutucu küme hesabıyla en az ≈1.650 kat azaldı; doğru değerlerin %98,4'ü söylendi. Sonuç, hiç görülmemiş bir tohumla yeniden üretildi. Ancak bu sayıları tek başına sunmak yanıltıcı olur, çünkü iki okuyucu aynı bulanık rakamda birlikte yanılabilir. Nitekim sese ulaşan 10 hatanın tamamı bu türdendi.

En kötü durumda risk azalması modelin hata oranına ve alana bağlıdır: literatürdeki %22,2–34,6'lık hata oranlarında nokta tahminiyle 21–141 kat (OCR hata oranının %95 üst sınırıyla 12–72 kat), model daha az hata yapıyorsa (%5) 5–21 kattır (3–11 kat). Model OCR'dan daha az hata yaparsa en kötü durumda kazanç kaybolur; bu yüzden en sağlam sonucumuz bir kat sayısı değil, mutlak üst sınırdır: en kötü durumda bile yanlış söyleme riski OCR'ın kendi hata oranını aşamaz. Doğru değerler için %90 hedefi her durumda karşılanırken, 100 kat hedefi en kötü durumda yalnız son kullanma tarihinde ve modelin hata oranı yüksekken karşılanmaktadır. Bu nedenle H1'in en kötü durumda kısmen desteklendiğini söylüyoruz. Literatürde bir asistanın takip yanıtlarının %22,2'sinin yanlış olduğu düşünülürse (Gonzalez Penuela vd., 2026), en kötü durumda bile 100 kritik okumada yaklaşık 22 yanlış yerine 0,2–1,1 yanlış beklenir. Çift okuyucunun bedeli, zor görüntülerde doğru değerlerin %3'ünün söylenmemesidir; tasarımımızda bu durumda kullanıcıya "tekrar okut" dendiği için bilgi kaybolmaz, yalnızca gecikir. H1 yalnız görsel dil modeli ile OCR'ın karşılaştırıldığı yol için sınanmıştır. Aynı OCR motorunun iki ayarla okuduğu modelsiz yolda koruma çok daha zayıftır: 48 yanlış cevabın 11'i denetimi geçmiştir.

Görüntülerin sentetik olması ve modelin hatalarının benzetilmesi en önemli sınırlılıktır; Deney A, modelin ve OCR'ın gerçek fotoğraflardaki hata oranlarını ölçerek bu sınırlılığı azaltmak için tasarlanmıştır. Duyarlılık analizimizin bir yararı, gerçek fotoğraflarda yalnızca OCR'ın hata oranını ölçmenin bile en kötü durum riskine üst sınır koymaya yetmesidir.

**H2 desteklendi (hesaplamalı deney düzeyinde).** Kesik yazıda doğru yön oranı %96,2 ile (güven aralığının alt sınırı %95,4) %95 hedefini, tam kadrajda gereksiz ipucu oranı 0/600 (üst sınır %0,64) ile %5 hedefini karşıladı. Ancak "uzaklaş" senaryosu tek başına %89,0'da kaldı. Görüntülerin temiz bir zemin üzerine üretilmesi ve kullanıcının ipucuna göre bileğini doğru çevirip çevirmediğinin ölçülmemesi bu sonucun sınırlarıdır; ikincisi, izinler alındıktan sonra yapılacak kullanıcı denemesinde ölçülecektir (Öneriler, madde 1). Literatürde görme engelli kullanıcıların sorunlu fotoğraflarında en sık kusurun uygunsuz kadraj olduğu bildirildiği için (Chiu vd., 2020), bu özellik doğrudan gerçek bir soruna yöneliktir. Çok küçük yazıda "yaklaş" önerisinin yalnız %13,8 doğru çıkması önemli bir olumsuz sonuçtur. Bunun nedeni, OCR'ın çok küçük yazıda hiç kelime kutusu üretmemesidir. Bu durumda sistem "yazı görünmedi, ürünü 25 cm'de tut" yönlendirmesine geri döner. Kelime kutusuna değil yazı satırı izine bakan kural bu oranı ayrı bir görülmemiş tohumda %85,3'e çıkardı; kural asıl ölçümden sonra eklendiği için H2 sonucuna katılmamıştır.

**H3 desteklendi (model düzeyinde).** Bedenlendirme, eşiğin altında kalan bilek biçimi sayısını 20/45'ten 45/45'e çıkardı. En kötü bilek biçimi (4,22 kPa) 32 mmHg sınırının hemen yanındadır; daha sert doku varsayımında ya da sıkı kayışta %95 hedefi karşılanmaz. Bu nedenle sonucu "sınırda geçti" olarak değerlendiriyoruz. Kavisli 2. kuşak gövdenin tepe basıncı, aynı amaçla tasarladığımız düz tabanlı ara sürümün yaklaşık üçte biridir. Model; doku sertliği, kayış gerginliği ve elips bilek kesiti varsayımlarına dayandığı için mutlak bir konfor kanıtı değildir. Deney C bilek fantomuyla bu karşılaştırmayı fiziksel olarak sınar. İnsan bileğindeki ölçüm ise izinler alındıktan sonra yapılacaktır.

**Olumsuz sonuçlardan çıkardıklarımız.** Tek bölgeli mesafe algılayıcıyla engel uyarısının hedefi tutmaması, cihazın bastonun yerine geçemeyeceğini sayısal olarak göstermiştir. Bu yüzden engel uyarısını kapsam dışına aldık. Kamera tamburunun giyilebilir gövdede çakışma yaratması da bizi daha az hareketli parçalı bir tasarıma yönlendirmiştir. Bu iki örnek, testlerin tasarımı nasıl değiştirdiğini göstermektedir.

**Rakiplerle karşılaştırma.** Ticari giyilebilir okuyucuların satış fiyatı 2.499–4.250 $'dır (Seiple vd., 2025). Prototipimizin parça maliyeti 3.737,93 TL'dir. Parça maliyeti satış fiyatı değildir; montaj, kalite kontrol, destek, kâr ve okuma sunucusunun bilgisayarı eklenmelidir. Yine de aradaki fark, düşük gelirli kullanıcılar için de erişilebilir bir çözümün mümkün olduğunu düşündürmektedir. Taradığımız ticari ürünlerin hiçbirinde kritik sayıların ikinci bir okuyucuyla doğrulandığına dair yayımlanmış bir bilgi bulamadık.

**Sınırlılıklar.** (i) H1 ve H2 sentetik görüntülerle, H3 modelle sınanmıştır. (ii) Görsel dil modelinin hataları benzetilmiş, gerçek model bu deneylerde çağrılmamıştır. (iii) Kullanıcılarla görüşme ve kullanılabilirlik denemesi henüz yapılmamıştır. (iv) 2. kuşak giyilebilir gövde henüz elektronikle üretilmemiştir; pil ömrü hedefi ölçülmemiştir. ⟦DOLDUR: 1. prototip monte edilmediyse bunu ve Deney A'nın masa düzeneğinde yapıldığını burada açıkça yazın; monte edildiyse bu yer tutucuyu silin.⟧ (v) Düz okumada ve doğrudan sorulan doz, tarih ve fiyatta sayılar iki OCR okumasıyla denetlenir. İki okuma aynı motoru kullandığı için aynı hatayı yapabilir; H1'in sonucu bu yolu kapsamaz. İlaç etiketi dışındaki sözcükler denetlenmez. (vi) Birden çok doz içeren ambalajlar (ör. "875 mg / 125 mg") sentetik veride yoktu; en kötü durum sınırı bunları kapsamaz ve bu durum Deney A'da gerçek ürünlerle sınanmalıdır. "875/125 mg" gibi kısaltılmış yazım söylenmez. (vii) Yerel görsel dil modeli yaklaşık 6,6 GB bellek kaplar ve kullanılabilir hız için 8 GB bellekli bir ekran kartı ister; bileklik bu bilgisayara ağ üzerinden ulaşmak zorundadır. (viii) H1'in 100 kat ve H3'ün %95 hedefi ilk hesaplamalı sonuçlardan sonra yazılmıştır; ölçümden önce yazılan ölçütler H2'nin hedefleri ve Deney A'nın geçme ölçütleridir. (ix) İki okuyucu aynı fotoğrafa baktığı için kareden taşan bir sayıyı ikisi de aynı biçimde eksik okuyabilir ("48,75" yerine "8,75"). H1'in görüntüleri tam kadrajlıdır ve bu durumu ölçmez. Yazılıma sonradan, kenara değen sayıyı söylemeyen bir kural eklenmiştir; kural gerçek fotoğrafla sınanmamıştır ve Deney A'da ölçülen kodda yoktur.

## Öneriler

1. **Kullanıcı denemesi:** İzinler alındıktan sonra görme engelli bireylerle ihtiyaç analizi görüşmeleri yapılmalıdır. Ardından gözü bağlı gören gönüllülerle ve görme engelli yetişkinlerle "telefon, koçsuz bileklik, koçlu bileklik" koşulları dengeli sırayla karşılaştırılmalıdır. Ölçüler ilk denemede başarı, süre, kullanılabilirlik ölçeği ve iş yükü olmalıdır.
2. **Titreşim sözlüğünün insanla sınanması:** Uyarıların oturarak ve yürürken tanınma oranları ölçülmeli, karışıklık matrisi çıkarılmalıdır.
3. **Gerçek ortak hata oranı:** Çift okuyucunun en kötü durum riski gerçek fotoğraflarda ölçülen OCR hata oranına bağlıdır. Daha büyük ve çeşitli bir gerçek ürün setiyle ölçüm yapılmalıdır.
4. **Giyilebilir sürüm:** 2. kuşak gövde elektronikle üretilmeli; pil ömrü, cilt sıcaklığı ve kayış oturuşu ölçülmelidir. Hazır modüllerle kurulacak saat biçimli bir sonraki tasarım da çizilmiştir; bu tasarım henüz üretilmemiş ve ölçülmemiştir.
5. **Benzer çalışmalar yapacaklara:** Bir yapay zekâ çıktısının doğruluğunu ölçerken geliştirme ve test verisini ayırmak ve iki okuyucunun hatalarının bağımsız olmayabileceğini en kötü durum analiziyle göstermek, sonuçları çok daha güvenilir kılar.
6. **Çevre seslerini duyurma ve sessiz yön bildirimi:** Bilekliğin cam kırılmasını sesinden tanıması, yerdeki parçaların saat yönünü kamerayla araması ve yönü titreşimle bildirmesi için yazılım hazırlanmıştır. Cam kırılması kuralı, geliştirmede kullanılmayan kayıtlarda 16 kırılmanın 4'ünü bulmuş, 784 başka seste bir kez yanlış uyarı vermiştir. Bu oran güvenlik uyarısı için yetersizdir. Özellikler bilekte ve kullanıcılarla denenmemiştir; bilekten alınan ses kayıtlarıyla yeniden geliştirilip ölçülmelidir.

## Kaynaklar

Aile ve Sosyal Hizmetler Bakanlığı Engelli ve Yaşlı Hizmetleri Genel Müdürlüğü. (2023). *Engelli ve yaşlı istatistik bülteni: Ekim 2023*. https://www.aile.gov.tr/media/151724/eyhgm_istatistik_bulteni_ekim_23.pdf

Aile ve Sosyal Hizmetler Bakanlığı. (2026, 12 Ocak). *Bakanımız Göktaş: "Kamuda 13 bin 385 görme engelli vatandaşımız istihdam edildi"*. https://aile.gov.tr/haberler/bakanimiz-goktas-kamuda-13-bin-385-gorme-engelli-vatandasimiz-istihdam-edildi/

Anadolu Ajansı. (2022, 22 Haziran). *Lise öğrencileri görme engelliler için akıllı gözlük tasarladı*. https://www.aa.com.tr/tr/bilim-teknoloji/lise-ogrencileri-gorme-engelliler-icin-akilli-gozluk-tasarladi-/2619795

Bharadwaj, A., Shaw, S. B., & Goldreich, D. (2019). Comparing tactile to auditory guidance for blind individuals. *Frontiers in Human Neuroscience, 13*, Article 443. https://doi.org/10.3389/fnhum.2019.00443

Bhowmick, A., & Hazarika, S. M. (2017). An insight into assistive technology for the visually impaired and blind people: State-of-the-art and future trends. *Journal on Multimodal User Interfaces, 11*(2), 149–172. https://doi.org/10.1007/s12193-016-0235-6

Chiu, T.-Y., Zhao, Y., & Gurari, D. (2020). Assessing image quality issues for real-world problems. In *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition* (pp. 3643–3653). IEEE. https://doi.org/10.1109/CVPR42600.2020.00370

Dakopoulos, D., & Bourbakis, N. G. (2010). Wearable obstacle avoidance electronic travel aids for blind: A survey. *IEEE Transactions on Systems, Man, and Cybernetics, Part C (Applications and Reviews), 40*(1), 25–35. https://doi.org/10.1109/TSMCC.2009.2021255

Doğan, A., & Durmaz, N. (2024). Görme engelli bireylerin ilaç kullanımında karşılaştıkları sorunların değerlendirilmesi. *İstanbul Gelişim Üniversitesi Sağlık Bilimleri Dergisi*, (24), 1200–1212. https://doi.org/10.38079/igusabder.1437312

Flores, G., Kurniawan, S., Manduchi, R., Martinson, E., Morales, L. M., & Sisbot, E. A. (2015). Vibrotactile guidance for wayfinding of blind walkers. *IEEE Transactions on Haptics, 8*(3), 306–317. https://doi.org/10.1109/TOH.2015.2409980

GBD 2019 Blindness and Vision Impairment Collaborators, & Vision Loss Expert Group of the Global Burden of Disease Study. (2021). Trends in prevalence of blindness and distance and near vision impairment over 30 years: An analysis for the Global Burden of Disease Study. *The Lancet Global Health, 9*(2), e130–e143. https://doi.org/10.1016/S2214-109X(20)30425-3

Gonzalez Penuela, R. E., Jung, C., Lin, S. Y., Hu, R., & Azenkot, S. (2026). How multimodal large language models support access to visual information: A diary study with blind and low vision people. In *Proceedings of the 2026 CHI Conference on Human Factors in Computing Systems* (pp. 1–24). Association for Computing Machinery. https://doi.org/10.1145/3772318.3793266

Gurari, D., Li, Q., Stangl, A. J., Guo, A., Lin, C., Grauman, K., Luo, J., & Bigham, J. P. (2018). VizWiz Grand Challenge: Answering visual questions from blind people. In *Proceedings of the IEEE/CVF Conference on Computer Vision and Pattern Recognition* (pp. 3608–3617). IEEE. https://doi.org/10.1109/CVPR.2018.00380

Hong, J., Pradhan, A., Froehlich, J. E., & Findlater, L. (2017). Evaluating wrist-based haptic feedback for non-visual target finding and path tracing on a 2D surface. In *Proceedings of the 19th International ACM SIGACCESS Conference on Computers and Accessibility* (pp. 210–219). ACM. https://doi.org/10.1145/3132525.3132538

Jayant, C., Ji, H., White, S., & Bigham, J. P. (2011). Supporting blind photography. In *Proceedings of the 13th International ACM SIGACCESS Conference on Computers and Accessibility* (pp. 203–210). ACM. https://doi.org/10.1145/2049536.2049573

Jones, L. A., & Sarter, N. B. (2008). Tactile displays: Guidance for their design and application. *Human Factors, 50*(1), 90–111. https://doi.org/10.1518/001872008X250638

Kruger, E. A., Pires, M., Ngann, Y., Sterling, M., & Rubayi, S. (2013). Comprehensive management of pressure ulcers in spinal cord injury: Current concepts and future trends. *The Journal of Spinal Cord Medicine, 36*(6), 572–585. https://doi.org/10.1179/2045772313Y.0000000093

Lee, S. C., & Starner, T. (2010). BuzzWear: Alert perception in wearable tactile displays on the wrist. In *Proceedings of the SIGCHI Conference on Human Factors in Computing Systems* (pp. 433–442). ACM. https://doi.org/10.1145/1753326.1753392

Liu, Y., Li, Z., Huang, M., Yang, B., Yu, W., Li, C., Yin, X.-C., Liu, C.-L., Jin, L., & Bai, X. (2024). OCRBench: On the hidden mystery of OCR in large multimodal models. *Science China Information Sciences, 67*(12), Article 220102. https://doi.org/10.1007/s11432-024-4235-6

McCann, R. M., Jackson, A. J., Stevenson, M., Dempster, M., McElnay, J. C., & Cupples, M. E. (2012). Help needed in medication self-management for people with visual impairment: Case–control study. *British Journal of General Practice, 62*(601), e530–e537. https://doi.org/10.3399/bjgp12X653570

Millî Eğitim Bakanlığı. (2025, 8 Ocak). *Liselilerin geliştirdiği yazılım görme engellilerin "gören gözü" olacak*. https://www.meb.gov.tr/liselilerin-gelistirdigi-yazilim-gorme-engellilerin-goren-gozu-olacak/duyuru/35984/tr

Phillips, B., & Zhao, H. (1993). Predictors of assistive technology abandonment. *Assistive Technology, 5*(1), 36–45. https://doi.org/10.1080/10400435.1993.10132205

Seiple, W., van der Aa, H. P. A., Garcia-Piña, F., Greco, I., Roberts, C., & van Nispen, R. (2025). Performance on activities of daily living and user experience when using artificial intelligence by individuals with vision impairment. *Translational Vision Science & Technology, 14*(1), Article 3. https://doi.org/10.1167/tvst.14.1.3

Shilkrot, R., Huber, J., Ee, W. M., Maes, P., & Nanayakkara, S. C. (2015). FingerReader: A wearable device to explore printed text on the go. In *Proceedings of the 33rd Annual ACM Conference on Human Factors in Computing Systems* (pp. 2363–2372). ACM. https://doi.org/10.1145/2702123.2702421

Türkiye İlaç ve Tıbbi Cihaz Kurumu. (2024). *Beşeri tıbbi ürünlerin ambalaj bilgileri ve kullanma talimatına ilişkin kılavuz* (İRD-KLVZ-07, Rev. 11). https://titck.gov.tr/storage/Archive/2024/legislation/AMBALAJKILAVUZU260220241_e5082e63-49bc-4f58-836c-99fc87cc6e0e.pdf

Ünal, E., & Yüce, H. (2017). Görme engelli bireyler için mobil uyarı ve yönlendirme sisteminin geliştirilmesi. *Marmara Fen Bilimleri Dergisi, 29*(3), 102–110. https://doi.org/10.7240/marufbd.298380

Xie, J., Yu, R., Zhang, H., Billah, S. M., Lee, S., & Carroll, J. M. (2025). Beyond visual perception: Insights from smartphone interaction of visually impaired users with large multimodal models. In *Proceedings of the 2025 CHI Conference on Human Factors in Computing Systems* (pp. 1–17). ACM. https://doi.org/10.1145/3706598.3714210

Yalçınkaya, M. A., Işık, M., Kaşçıoğlu, E., & Kaya, H. N. (2024). Görme engelli bireylerin günlük yaşamda karşılaştıkları zorluklara yenilikçi bir çözüm: Derin öğrenme tabanlı akıllı asistan tasarımı ve geliştirilmesi. *Dicle Üniversitesi Mühendislik Fakültesi Mühendislik Dergisi, 15*(3), 595–606. https://doi.org/10.24012/dumf.1472285

Yoo, K. (2025). *System and method for haptic navigation* (U.S. Patent No. 12,203,770 B1). U.S. Patent and Trademark Office. https://patents.google.com/patent/US12203770B1/en

## Ekler

Raporun 20 sayfa sınırını aşmamak için Ek 1–7 başvuru sistemindeki EK BELGELER bölümüne tek bir PDF olarak yüklenmiştir:

- **Ek 1.** 1. prototipin malzeme listesi (kalem, adet, fiyat, tarih).
- **Ek 2.** 1. prototip kasasının montaj rehberi ve dilimleme özeti.
- **Ek 3.** Hesaplamalı deneylerin ham sonuç tabloları (tohum bazında) ve ölçüm yöntemi ayrıntısı.
- **Ek 4.** Deney A, B ve C ham veri tabloları.
- **Ek 5.** Konfor modeli varsayımları ve 45 bilek sonuç tablosu.
- **Ek 6.** Kullanıcı görüşmesi formu, gönüllü katılım ve veli onam formu şablonları; alınan izin belgeleri (varsa).
- **Ek 7.** Proje günlüğünden seçilmiş tasarım kararları.
