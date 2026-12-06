# REHBER — 2204-A Kazanma Yol Haritası (ön değerlendirme → bölge → final)

Hazırlanma: 6 Aralık 2026. **Son başvuru: 4 Ocak 2027, saat 17:30.** Sistem bu saatte kendiliğinden kapanır. Biz **3 Ocak**'ta yükleriz; bir gün tampon bırakırız.

Bu belge kimin ne zaman ne yapacağını söyler. Kuralların kaynağı ve sayfa numaraları [UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) dosyasındadır.

---

## 0. Durum: neredeyiz, ne eksik?

| Alan | Durum (6 Ara) | Kazanmak için gereken |
|---|---|---|
| Fikir ve özgünlük | Güçlü: çift okuyucu, kadraj koçu, titreşim sözlüğü, eğriliğe göre beden | Rapora taşındı. Standda **gösterilmeli** |
| Hesaplamalı kanıt | Güçlü. Görülmemiş verideki sonuçlar yeni tohumla yeniden üretildi. En kötü durum analizi yapıldı | Hazır ([sekiller/SAYILAR.md](sekiller/SAYILAR.md)) |
| **Fiziksel prototip** | **YOK.** Parçalar sipariş edilmedi, kasa basılmadı | **En büyük risk.** Şartnameye göre "tamamlanmamış/fikir aşamasındaki proje elenir". Bu ay üretilmeli |
| **Fiziksel ölçüm** | **YOK** | Deney A, B ve C başvurudan önce yapılmalı (insan katılımcı gerektirmez) |
| Kullanıcı kanıtı | Yok | İzin alınınca bölgeye kadar: görüşmeler, Deney D ve E |
| Rapor | Şablon sırasında yeniden yazıldı, 18 sayfa, biçim denetimi temiz | 23 yer tutucu deney sonuçlarıyla doldurulacak |
| Sunum/poster/stant | Taslak hazır | Gerçek fotoğraf ve grafikler eklenecek, 3 tur prova yapılacak |
| Etik | Formlar hazır ([etik/](etik/)) | İzin başvurusu **bu hafta** yapılmalı |

**Puan nereden gelir?** Ön değerlendirmede *Yaratıcılık ve Etki* 30, *Sonuçlar ve Tartışma* 30, *Problem* 20, *Yöntem* 20 puandır. Bölge ve finalde **Sunum ve Projeye Hakimiyet 40 puandır**; ön değerlendirme puanının %30'u bölgeye taşınır. Bu yüzden iki şeye yükleniyoruz: (1) prototip ve fiziksel ölçümler, (2) her öğrencinin projenin her parçasını kendi cümleleriyle anlatabilmesi.

---

## 1. Ön değerlendirmeye kadar: haftalık plan

Roller (ekip 1–3 kişiyse görevleri birleştirin): **Ö1** donanım ve montaj · **Ö2** yazılım, sunucu ve Deney A · **Ö3** mekanik, konfor, rapor ve izinler. Danışman yönlendirir; işi öğrenciler yapar.

### Hafta 1 — 6–12 Aralık: sipariş, izin, baskı
- [ ] **Ö1:** Malzeme listesindeki parçaları sipariş edin. Stok ve fiyatı yeniden kontrol edin; fiyat değiştiyse rapordaki maliyeti güncelleyin. Siparişe test için yedek kamera ve yedek servo ekleyin.
- [ ] **Ö3:** İzin başvurularını yapın ([etik/README.md](etik/README.md)):
  - Kurum izni için görme engelliler derneği ya da federasyon il temsilciliğine dilekçe verin.
  - Okulda sınıf arkadaşlarıyla deneme yapılacaksa MEB araştırma izni başvurusunu yapın.
  - Bölge Koordinatörlüğüne yazılı olarak iki şey sorun: (a) etik kurul ifadesinin bizim durumumuzda neyi kapsadığı, (b) Li-Po pilin sergiye getirilip getirilemeyeceği.
- [ ] **Ö3:** Kasa için deneme tablasını (4,1 g, 37 dk), ardından tam tablayı (52,55 g PETG, 6 sa 29 dk) basın. Konfor maketini (bir beden, yaklaşık 1 sa 45 dk) basın.
- [ ] **Ö2:** Okuma sunucusunu kendi bilgisayarınızda çalıştırın. Bulut modeli için bir API anahtarı edinin (Deney A için yaklaşık 270 istek gerekir). Anahtar yoksa Deney A'yı yalnız OCR yolu ile yapın (bkz. Deney A'nın B planı).
- [ ] **Hepsi:** Kâğıt bir **proje günlüğü** tutmaya başlayın: tarih, ne yaptık, ne çıktı, fotoğraf. Jüri sorduğunda en güçlü sahiplik kanıtı budur.
- [ ] Bu belgelerin kopyasını kendi dilinizle yeniden okuyun. Anlamadığınız her terimi [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) sözlüğünden çalışın.

### Hafta 2 — 13–19 Aralık: montaj ve Deney B
- [ ] **Ö1:** Montaj rehberini izleyerek kurulumu yapın. İlk enerjiyi pilsiz ve akım sınırlı USB ile verin. Şarj akımı direncini ilk pilli denemeden **önce** değiştirin.
- [ ] **Ö1:** Cihaz yazılımını karta yükleyin. Sırasıyla tuşları, tamburu, titreşimi, sesi ve okumayı sınayın.
- [ ] **Ö1 + Ö3:** **Deney B**'yi yapın (kütle, akım, pil süresi, sıcaklık, tambur süresi ve sesi, tuşa basıştan ilk sese kadar geçen süre). Her adımın fotoğrafını çekin.
- [ ] **Ö2:** Deney A için 30 ürünü toplayın: **boş** ilaç kutuları, gıda etiketleri, raf etiketleri. Doğru değer tablosunu iki kişi birbirinden bağımsız doldursun.
- [ ] **Ö3:** Bilek fantomunu (silikon ya da köpük) ve kuvvet algılayıcılı düzeneği hazırlayın. Algılayıcıları bilinen ağırlıklarla kalibre edin.

**Karar noktası (19 Aralık):** Prototip okuma yapıyor mu?
- **Evet:** Planla devam edin.
- **Hayır:** **B planına** geçin. Kamera kartını kasasız, açık devre (masa düzeneği) olarak kullanıp Deney A'yı yine yapın. Kasayı ayrı olarak gösterin. Raporda bunu açıkça yazın. Çalışan bir masa düzeneği hiç prototip olmamasından çok daha iyidir.

### Hafta 3 — 20–28 Aralık: Deney A ve C
- [ ] **Ö2:** **Deney A**'yı yapın: 270 fotoğraf, 3 okuma yolu, punto kartı. İstekleri ve CSV aktarımını `scripts/tubitak/deney_a_calistir.py` otomatik yapar (önce `--kuru`). Analiz için `python3 scripts/tubitak/deney_analiz.py a …` komutunu kullanın ([DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md)).
  - **B planı (bulut erişimi yoksa):** Yalnız OCR yolunu ölçün. Gerçek fotoğraflardaki OCR hata oranı, duyarlılık analizindeki en kötü durum riskinin üst sınırıdır. Yani bu ölçüm tek başına H1 için anlamlıdır.
- [ ] **Ö3:** **Deney C**'yi yapın (fantom üzerinde kavisli maket ile düz maket, rahat ve sıkı kayış).
- [ ] **Hepsi:** Bütün ham verileri `docs/tubitak-2204a/veri/` altındaki CSV dosyalarına girin. Fotoğrafları tarih sırasıyla klasörleyin.

### Hafta 4 — 29 Aralık–3 Ocak: rapor, video, yükleme
- [ ] Rapordaki bütün `⟦DOLDUR⟧` yer tutucularını doldurun. Prototip fotoğrafını Şekil 3'e, Deney A ısı haritasını ve Deney C karşılaştırma grafiğini Bulgular'a ekleyin.
- [ ] Özetteki deney cümlesini yazın. Özet 150–250 kelime arasında kalmalı.
- [ ] Yapay zekâ kullanım beyanını **dürüstçe** tamamlayın: hangi araç, ne için, ne kadar, nasıl doğruladınız. Beyan eksik olursa ya da standda anlatamazsanız "ekip tarafından geliştirilmedi" kuşkusu doğar; bu bir elenme sebebidir.
- [ ] Şu komutları çalıştırın:
  ```sh
  .tools/report-python/bin/python scripts/tubitak/rapor_sekilleri.py      # şekiller ve SAYILAR.md
  .tools/report-python/bin/python scripts/tubitak/rapor_docx.py           # DOCX + PDF + sayfa sayısı (≤ 20)
  python3 scripts/tubitak/rapor_denetle.py --son --pdf release/tubitak-2204a/REHBER_rapor.pdf   # 0 HATA olmalı
  ```
- [ ] DOCX'i Word'de açıp son göz kontrolünü yapın (yazı tipi Times New Roman 12). Ardından PDF olarak kaydedin.
- [ ] **EK BELGELER PDF'i** hazırlayın (`.tools/report-python/bin/python scripts/tubitak/ek_belgeler.py` → `release/tubitak-2204a/REHBER_ekler.pdf`; 6 Ara taslağı 74 sayfa, 3,1 MB): tek dosya, 10 MB'tan küçük, dosya adı en çok 25 karakter ve kişisel bilgi içermeyen. Ör. `REHBER_ekler.pdf`. İçerik: malzeme listesi, montaj özeti, ham veri tabloları, konfor modeli tablosu, boş form şablonları, izin belgeleri (varsa).
- [ ] **Tanıtım videosu** (isteğe bağlı ama güçlü öneri): mp4, en çok 3 dakika, en çok 10 MB. Senaryosu [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) dosyasındadır. Çalışan prototip videoda görünmeli.
- [ ] TYBS alanlarını [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) dosyasından doldurun. **Proje adı BÜYÜK HARFLE yazılır ve başvurudan sonra değiştirilemez.**
- [ ] **3 Ocak:** Yükleyin, ardından sistemden indirip açarak kontrol edin.
- [ ] Danışman ve okul onayının zamanında verildiğini kontrol edin.

### Başvurudan önce elenme kontrolü (hepsi "evet" olmalı)
- [ ] Prototip var ve en az bir fiziksel ölçüm raporda.
- [ ] Raporda, posterde ve videoda okul adı, kişi adı, marka ya da sponsor yok.
- [ ] İnsan katılımcıdan izinsiz toplanmış hiçbir veri yok.
- [ ] Bütün sayılar ölçüm dosyalarından geliyor; tahmin ya da hedef "ölçüldü" gibi yazılmadı.
- [ ] Her kaynak metinde anılıyor ve kaynakçada yer alıyor (`rapor_denetle.py` bunu denetler).
- [ ] Proje bu içerikle başka bir yarışmaya (TEKNOFEST, bilim fuarı vb.) başvurmadı.
- [ ] Yapay zekâ beyanı eksiksiz ve doğru.

---

## 2. Ön değerlendirme → bölge (Ocak–Şubat)

2026'da ön değerlendirme sonucu 28 Ocak'ta açıklandı, bölge sergisi 9–12 Şubat'ta yapıldı. 2027 takvimi henüz yayımlanmadı; tarihleri yarışma sayfasından takip edin. **Sonucu beklemeden** aşağıdakilere başlayın. Bölgede puanın %40'ı sunum ve hakimiyetten gelir.

- [ ] **İzin geldiyse:**
  - 8–12 görme engelli bireyle **ihtiyaç analizi görüşmesi** yapın ([etik/GORUSME_FORMU.md](etik/GORUSME_FORMU.md)).
  - "İhtiyaç → gereksinim → tasarım kararı → doğrulayan deney" izlenebilirlik tablosunu çıkarın.
  - Görüşmeden çıkan en az **iki somut tasarım değişikliği** yapın. Jüri "dediler, değiştirdik, ölçtük" hikâyesine bayılır.
- [ ] **Deney D** (kadraj koçu ve eller serbest kullanıcı pilotu) ile **Deney E**'yi (titreşim tanıma) izin ve onamla yapın.
- [ ] Bölge sunumuna ve posterine Deney D/E sonuçlarını ve görüşmelerden 1–2 anonim alıntıyı ekleyin.
- [ ] Posteri bastırın: 95 + 195 + 95 cm × 120 cm. İki zorunlu logo (Sanayi ve Teknoloji Bakanlığı, TÜBİTAK) olsun; okul adı olmasın.
- [ ] **Stant demosunu** 20 kez prova edin. Jüri rastgele bir boş kutu seçer, cihaz okur. Kötü bir kutuda cihaz "Doz doğrulanamadı" der. İnternet kapalıyken çevrimdışı yol gösterilir. Ayrıntı [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) dosyasında.
- [ ] **3 tur sahte jüri** yapın: öğretmenler; aile ve arkadaşlar; mümkünse görme engelli bir danışman. Her turdan sonra [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) dosyasındaki zayıf soruları işaretleyin.
- [ ] Her öğrenci **her alt sistemi** anlatabilmeli. Danışman sorulara müdahale edemez; tüm öğrenciler stantta olmak zorundadır.
- [ ] Yedekler: ikinci cihaz ya da yedek kamera kartı, USB güç bankası ile kablolu besleme, çalışmazsa oynatılacak video, basılı veri tabloları.

## 3. Bölge → final (Mart–Nisan)

2026'da final 27–30 Nisan'da Ankara'da yapıldı.

- [ ] Bölge jürisinin sorularını ve eleştirilerini **o gün yazın**. Finalde bu soruların cevabını yeni veriyle getirin.
- [ ] Kullanıcı pilotunu genişletin. Daha çok görme engelli katılımcı daha dar güven aralığı demektir.
- [ ] Mümkünse 2. kuşak giyilebilir gövdenin elektronikli bir ilk örneğini ya da en azından konfor maketiyle insan bileğinde ölçümü (izinle) yapın.
- [ ] 100 adetlik üretim için birim maliyet tahmini yapın: parça + kasa + montaj + kalite kontrol + pay. Bunu tek bir dürüst tabloyla gösterin.
- [ ] Posteri, sunumu ve videoyu güncelleyin. Yineleme duvarına bölgeden sonra yapılan değişiklikleri ekleyin.
- [ ] Finalde uluslararası yarışmalar (ISEF, EUCYS) için seçim yapılır. İngilizce bir sayfalık özet ve 2 dakikalık İngilizce anlatım hazır olsun.

---

## 4. Jürinin hoşuna gidecek şeyler (ve neden)

| Ne | Neden işe yarar | Nerede |
|---|---|---|
| **Yanlış söylemek yerine susan cihaz** | Güvenliği ve olgunluğu tek sahnede gösterir; yapay zekâ halüsinasyonunu herkes duymuştur | Stant demosu, Şekil 2 |
| **En kötü durum analizi** (Şekil 5) | "Bağımsızlık varsayımın yanlışsa ne olur?" sorusunu jüri sormadan cevaplar; bilimsel olgunluk gösterir | Rapor, poster |
| **Görülmemiş veri + yeniden üretim** | Aşırı uyum (kendi testine göre ayar) kuşkusunu giderir | Rapor Yöntem |
| **Dürüst olumsuz sonuçlar** ("yaklaş" %13,8; engel uyarısı %48,9) | Bilimsel tutum göstergesidir; jüri "her şey mükemmel" diyen projeye güvenmez | Rapor, sunum |
| **Yineleme duvarı** | Basılmış eski parçalar, kırılanlar ve "neden değiştirdik" etiketleri emeği ve sahipliği gösterir | Stant |
| **Dokunulabilir beden tarağı ve konfor maketi** | Görme engelli bakış açısıyla tasarlandığını eliyle gösterir | Stant |
| **Kullanıcıdan gelen alıntı → tasarım değişikliği** | Kullanıcı merkezli tasarımın en güçlü kanıtıdır | Poster (izinle, anonim) |
| **Maliyet şeffaflığı** | "Parça maliyeti satış fiyatı değildir" demek güven verir | Sunum |
| **Erişilebilir poster** (Braille başlık, sesli özet QR'ı) | Projenin ruhuyla tutarlıdır, akılda kalır | Poster |
| **Kâğıt proje günlüğü** | "Bunu siz mi yaptınız?" sorusunun en iyi cevabıdır | Stant masası |
| **Gizlilik ilkesi** (varsayılan çevrimdışı, istek başına rıza, görüntü saklamama) | Kişisel veri sorusunu önceden kapatır | Sunum, broşür |
| **Sürdürülebilir Kalkınma Amaçları bağlantısı** (SKA 3 sağlık, SKA 10 eşitsizlikleri azaltma) | Etki boyutunu tek cümlede gösterir | Poster sağ panel |

## 5. Riskler ve önlemler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Parçalar geç gelir | Orta | Yüksek | Bu hafta sipariş verin; kritik parçaları iki satıcıdan alın; B planı masa düzeneği |
| Prototip çalışmaz | Orta | Yüksek | Adım adım güç verme; yedek kart; B planı |
| İzin gelmez | Orta | Orta | Başvuru raporu insan verisi içermez; insanlı deneyler bölgeye kalır |
| Bulut model erişimi yok | Orta | Düşük | Deney A'nın B planı (yalnız OCR yolu, en kötü durum üst sınırı) |
| Li-Po sergiye alınmaz | Orta | Orta | Kablolu ya da güç bankası beslemeli demo; pil çıkarılabilir |
| "Bunu öğrenci mi yaptı?" kuşkusu | **Yüksek** | **Çok yüksek** | Dürüst yapay zekâ beyanı, kâğıt günlük, her öğrencinin her parçayı anlatabilmesi, 3 tur prova |
| 20 sayfa aşımı | Düşük | Orta | `rapor_docx.py` sayfa sayısını ölçer; ayrıntılar EK BELGELER'e |
| Benzerlik taraması | Düşük | Çok yüksek | Metin kendi cümlelerimizle; alıntılar kaynaklı; eski taslaklar internette yayımlanmadı |

## 6. Kanıt güvenliği

- Ham verileri, fotoğrafları ve ölçüm JSON'larını tarihli olarak saklayın. Ölçüm dosyaları `release/` altında, git dışında duruyor; bunları ayrıca yedekleyin.
- Önerimiz: Kod ve belgelerdeki değişiklikleri başvurudan önce git'e kaydedin. Tarih damgası, işin ne zaman yapıldığının kanıtıdır.
