# REHBER — 2204-A Kazanma Yol Haritası (ön değerlendirme → bölge → final)

Hazırlanma: 6 Aralık 2026; yenilenme: 27 Aralık 2026. **Son başvuru: 4 Ocak 2027, saat 17:30.** Sistem bu saatte kendiliğinden kapanır. Biz **3 Ocak**'ta yükleriz; bir gün tampon bırakırız.

Bu belge kimin ne zaman ne yapacağını söyler. Kuralların kaynağı ve sayfa numaraları [UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) dosyasındadır.

---

## 0. Durum: neredeyiz, ne eksik?

Bu tablo **27 Aralık 2026** içindir. "Kayıt yok" demek, depoda ve veri dosyalarında bir iz bulunmadığı anlamına gelir. Ekip işi yapmış ama yazmamış olabilir; yaptıysanız tarihini ve fotoğrafını bugün günlüğe işleyin.

| Alan | Durum (27 Ara) | Kazanmak için gereken |
|---|---|---|
| Fikir ve özgünlük | Güçlü: çift okuyucu, kadraj koçu, titreşim sözlüğü, eğriliğe göre beden | Rapora taşındı. Standda **gösterilmeli** |
| Hesaplamalı kanıt | Güçlü. Görülmemiş verideki sonuçlar yeni tohumla yeniden üretildi. En kötü durum analizi yapıldı | Hazır ([sekiller/SAYILAR.md](sekiller/SAYILAR.md)) |
| **Fiziksel prototip** | **26 Aralık: ekip 1. prototipin (v82) toplandığını ve kartın kasanın içinde okuduğunu bildirdi.** Depoda fotoğrafı ve ölçümü henüz yok | Fotoğraf, kütle, boyut ve tuş–ses süresi. Merceği ve Deney A'yı beklemez; ilk akşamın işi |
| **Fiziksel ölçüm** | **Kayıt yok:** `veri/*.csv` dosyalarında ölçüm satırı yok | Deney B'nin kısa sürümü ve Deney A (öneri 120 fotoğraf) |
| Görsel dil modeli | Yerel (Gemma 4 E4B). API anahtarı, hesap ve internet gerekmez | Ekran kartlı bilgisayar prizde ve elde olmalı |
| Kullanıcı kanıtı | Yok | İzin alınınca bölgeye kadar: görüşmeler, Deney D ve E |
| Rapor | Şablon sırasında; biçim denetimi 0 hata | 29 yer tutucu: 19 ölçüm, 1 fotoğraf, 9 ekip beyanı ([KALAN_ISLER.md](KALAN_ISLER.md)) |
| Sunum/poster/stant | Taslak hazır | Gerçek fotoğraf ve grafikler eklenecek, 3 tur prova yapılacak |
| Etik | Formlar hazır ([etik/](etik/)); başvuru yapıldığına dair **kayıt yok** | İzinler insanlı deneyler içindir; başvuru raporunu geciktirmez |

**Puan nereden gelir?** Ön değerlendirmede *Yaratıcılık ve Etki* 30, *Sonuçlar ve Tartışma* 30, *Problem* 20, *Yöntem* 20 puandır. Bölge ve finalde **Sunum ve Projeye Hakimiyet 40 puandır**; ön değerlendirme puanının %30'u bölgeye taşınır. Bu yüzden iki şeye yükleniyoruz: (1) prototip ve fiziksel ölçümler, (2) her öğrencinin projenin her parçasını kendi cümleleriyle anlatabilmesi.

---

## 1. Kalan 8 gün: 27 Aralık – 3 Ocak

**27 Aralık'ta yeniden yazıldı; bu bir öneridir, kararı ekip verir.** Eski "B planı" (prototip yok) kalktı, çünkü prototip toplandı. Deney A yine masa düzeneğinde yapılır: fotoğrafların uzaklığı, açısı ve ışığı ancak orada sabit tutulur. Yaptığınız adım varsa atlayın ve tarihini günlüğe yazın.

Varsayım: okul günlerinde akşam 2–3 saat, hafta sonu ve 1 Ocak'ta 5–6 saat. Roller: **Ö1** donanım · **Ö2** yazılım ve Deney A · **Ö3** kayıt, rapor, baskı · **D** danışman. Tek kişiyseniz yalnız **kalın** satırları yapın; altın standart ve kör değerlendirme için yine ikinci bir kişi (ör. danışman) gerekir.

### 1.1 Gün gün plan

| Gün | İş | Bitti sayılır | Yetişmezse ne feda edilir |
|---|---|---|---|
| **27 Ara Paz** (bugün) | **1. Prototip, ≈30 dk:** fotoğraf, kütle, boyut ([protokol B.9](DENEY_PROTOKOLLERI.md#b9-süre-ve-iş-bölümü)). **2. Karar 1** (aşağıda), günlüğe. **3. Masa düzeneği:** iki sayfa %100 ölçekte basılır; tutucu, lamba, gri fon. **4. Mercek:** N kartı 15 cm'de `DEVAM` diyene kadar. 5. 30 ürün toplanır, kodları yazılır. 6. Saat okuyorsa tuş–ses gecikmesi | 5 kütle, 9 boyut satırı ve fotoğraf var; karar günlükte; `deney_a_netlik.py` **DEVAM** dedi | Gecikme pazartesiye kayar. Mercek ertelenmez |
| **28 Ara Pzt** | **2 ürünle prova** (çekim → üç yol → analiz). **Altın standart:** iki kişi ayrı yazar, Ö3 karşılaştırır. **Kura.** D: Bölge Koordinatörlüğüne iki yazılı soru | Prova klasöründe üç yolun satırları var; `Kilitlendi`; basılı çekim listesi | Altın standart salı akşamının ilk yarısına kayar |
| **29 Ara Sal** | **Çekim, 1. ışık bloğu** (60 kare). Deney B'nin kalan kısa ölçümleri (akım, 30 dk sıcaklık) | 60 kare var, hepsine bakıldı; ikinci diskte yedek | Deney B'nin kalanı "yapılmadı" olur |
| **30 Ara Çar** | **Çekim, 2. blok** (60 kare), `denetle`. Gece **okuma** (bilgisayar prizde). **Karar 2** | `Denetim temiz`; 120 fotoğrafın satırları yazıldı | Model çalışmazsa yalnız Yol 1 |
| **31 Ara Per** | **Kör değerlendirme** (Ö3). **Analiz.** Punto kartı (9 kare) | Boş `dogru_mu` yok; analiz tabloları ve ısı haritası var | Punto kartı "yapılmadı" olur |
| **1 Oca Cum** (tatil) | **Raporu bitirin:** özet cümlesi, Tablo 8 ve 9, tartışma ([kalıplar](DENEY_A_SONUC_SABLONLARI.md)), beyanlar, ekler PDF'i. Her öğrenci raporu baştan sona sesli okur | `rapor_denetle.py --son` 0 hata; ikinci kişi sayıları analiz çıktısıyla karşılaştırdı | Video |
| **2 Oca Cmt** | **Son denetim:** danışman okur; aşağıdaki elenme kontrolü; TYBS alanları bir belgeye hazır | Elenme kontrolündeki her satır işaretli ya da nedeni yazılı | Poster ve sunum işi (bölgeye kalır) |
| **3 Oca Paz** | **Yükleyin.** Sistemden geri indirip açın. Danışman ve okul onayını denetleyin | İndirilen dosya doğru sürüm; onaylar tamam | Hiçbir şey |
| 4 Oca Pzt | Tampon. Sistem **17.30**'da kapanır | — | — |

**Kart tek ise** (masada ayrı kamera kartı yoksa) sıra değişir: önce Deney B'nin okuma isteyen ölçümleri, sonra karta masa yazılımı ve mercek ayarı ([protokol B.4](DENEY_PROTOKOLLERI.md#b4-prosedür)). Ekip beyanlarının (9 yer) her biri dakikalar sürer; her akşam ikisini kapatın.

### 1.2 İki karar noktası

**Karar 1 — bugün (27 Aralık), kuradan önce: kaç fotoğraf?** Kararı çekimden **önce** günlüğe yazın. Sonuç görüldükten sonra kesinti yapılmaz. Kura bir kez çekilir.

| Koşullar | Kura komutuna eklenen | Fotoğraf | Tahminî çekim | Hiç hata çıkmazsa üst sınır | Farkı gösterebilmek için modelin yanlışı en az |
|---|---|---:|---:|---:|---:|
| 3 ışık × 3 açı × 30 ürün | (yok) | 270 | 5–6 sa | %0,61 | ≈%2 |
| 2 ışık × 3 açı × 30 ürün | `--isik 50,300` | 180 | 3,5–4 sa | %0,91 | ≈%3 |
| **2 ışık × 2 açı × 30 ürün (öneri)** | `--isik 50,300 --aci 0,40` | **120** | 2,5–3 sa | %1,36 | ≈%4 |

Öneri **120**: üç akşamlık çekim takvime sığmaz, sığdırılırsa kör değerlendirme ve rapor kalır. Bedeli son sütunda: modelin gerçek yanlışı %4'ten azsa sonuç büyük olasılıkla "fark gösterilemedi" olur ve öyle yazılır ([protokol A.3](DENEY_PROTOKOLLERI.md#a3-örneklem-ve-gerekçesi)). Ürün sayısı 30 kalır; aynı ürünün fotoğrafları birbirine benzer, bilgi asıl farklı ürünlerden gelir. 120 seçilirse raporda ve öteki belgelerde değişecek yerler hazır: [OLCUM_YETISMEZSE, 5. bölüm](OLCUM_YETISMEZSE.md#5-deney-a-120-ya-da-180-fotoğrafla-yapılırsa).

**Bilgisayar ya da model çalışmazsa:** Yalnız Yol 1'i (OCR) ölçün. Gerçek fotoğraftaki OCR hata oranı, duyarlılık analizindeki en kötü durum riskinin üst sınırıdır; tek başına da anlamlıdır. Sunucu, okuma ve kör değerlendirme komutlarına `--yollar 1` eklenir ([4. adım](DENEY_A_HIZLI_BASLANGIC.md#4-okuma)). Yol 2 ve 3 raporda "yapılmadı" diye yazılır; raporun değişecek cümleleri: [OLCUM_YETISMEZSE.md](OLCUM_YETISMEZSE.md), Durum 2.

**Karar 2 — 30 Aralık akşamı: rapora ne giriyor?**
- Deney B'den ölçülen satırlar ve prototip fotoğrafı: Tablo 9 ve Şekil 3'e. Ölçülmeyen satıra "yapılmadı".
- Çekim bitmediyse: 31 Aralık akşamı son gündür. O da yetmezse çekilen kareler okuma komutuna `--eksik-cekim` eklenerek okunur; eksik sayısı günlüğe ve rapora yazılır, sonra çekime dönülmez.
- Hiç ölçüm yoksa: ölçümsüz yedek rapor tek komuttur ([OLCUM_YETISMEZSE.md](OLCUM_YETISMEZSE.md)). **Elenme riski burada yüksektir**; danışmanla konuşup karar verin.

### 1.3 Deney B ve C'den 31 Aralık'a kadar yapılabilecekler

| Elde ne varsa | Ölçülebilen | Süre |
|---|---|---|
| Toplanmış prototip, terazi, kumpas | Fotoğraf, kütle, boyut | ≈30 dk |
| Ayrıca saat okuyor (Wi-Fi'si ve sunucusu kurulu) | Tuş–ses gecikmesi (20 basış), akım, 30 dakikalık sıcaklık | ≈2,5 sa |
| Maket + fantom + kalibre edilmiş 3 FSR ([baskı dosyaları](../../mechanical/deney-c/README.md)) | Deney C'nin küçük sürümü: 1 fantom × 2 gövde × 2 kayış × 5 tekrar = 20 ölçüm | 4–5 sa, ayrıca fantom için 1 gün |

Adım adım tablo ve yazılımın yüklenmesi: [protokol B.4 ve B.9](DENEY_PROTOKOLLERI.md#b4-prosedür). FSR, silikon ve ağırlıklar bugün elde değilse Deney C bu başvuruya yetişmez. Raporda "fiziksel basınç ölçümü yapılmadı" yazılır ve ölçüm bölge aşamasına kalır.

### 1.4 Yükleme öncesi komutlar

```sh
.tools/report-python/bin/python scripts/tubitak/rapor_sekilleri.py      # şekiller ve SAYILAR.md
.tools/report-python/bin/python scripts/tubitak/rapor_docx.py           # DOCX + PDF + sayfa sayısı (≤ 20)
.tools/report-python/bin/python scripts/tubitak/ek_belgeler.py          # tek ek PDF'i (≤ 10 MB)
python3 scripts/tubitak/rapor_denetle.py --son --ad "Ad Soyad" --ad "Okul Adı" --pdf release/tubitak-2204a/REHBER_rapor.pdf   # 0 HATA olmalı; ekler PDF'ine de bakar
```

- [ ] DOCX'i Word'de açıp son göz kontrolünü yapın (yazı tipi Times New Roman 12). Ardından PDF olarak kaydedin.
- [ ] Ekler tek dosyadır: 10 MB'tan küçük, dosya adı en çok 25 karakter, kişisel bilgi yok.
- [ ] Yapay zekâ kullanım beyanını **dürüstçe** tamamlayın: hangi araç, ne için, ne kadar, nasıl doğruladınız. Beyan eksik olursa ya da standda anlatamazsanız "ekip tarafından geliştirilmedi" kuşkusu doğar; bu bir elenme sebebidir.
- [ ] Tanıtım videosu isteğe bağlıdır: mp4, en çok 3 dakika, en çok 10 MB. Senaryosu [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) dosyasındadır. Yalnız gerçekten çalışan şey gösterilir.
- [ ] TYBS alanlarını [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) dosyasından doldurun. **Proje adı BÜYÜK HARFLE yazılır ve başvurudan sonra değiştirilemez.**

### 1.5 6 Aralık'ta yazılan eski plan ve durumu

Eski plan silinmedi; yalnız geçmişi gösterir, bugün 1.1 geçerlidir. Montaj satırları 26 Aralık'taki ekip bildiriminden eskidir. Aşağıdaki işaretler 21 Aralık'ta depoya bakılarak kondu:
**[kayıt yok]** yapıldığına dair kayıt yok (yapılmadığı kesin değildir) · **[kayıt var]** · **[gerekmiyor]** karar değişti.

#### Hafta 1 — 6–12 Aralık: sipariş, izin, baskı
- **[kayıt yok]** **Ö1:** Malzeme listesindeki parçaları sipariş edin. Stok ve fiyatı yeniden kontrol edin; fiyat değiştiyse rapordaki maliyeti güncelleyin. Siparişe test için yedek kamera ve yedek servo ekleyin.
- **[kayıt yok]** **Ö3:** İzin başvurularını yapın ([etik/README.md](etik/README.md)):
  - Kurum izni için görme engelliler derneği ya da federasyon il temsilciliğine dilekçe verin.
  - Okulda sınıf arkadaşlarıyla deneme yapılacaksa MEB araştırma izni başvurusunu yapın.
  - Bölge Koordinatörlüğüne yazılı olarak iki şey sorun: (a) etik kurul ifadesinin bizim durumumuzda neyi kapsadığı, (b) Li-Po pilin sergiye getirilip getirilemeyeceği.
- **[kayıt yok]** **Ö3:** Kasa için deneme tablasını (4,1 g, 37 dk), ardından tam tablayı (52,55 g PETG, 6 sa 29 dk) basın. Konfor maketini (bir beden, yaklaşık 1 sa 45 dk) basın.
- **[kayıt var]** **Ö2:** Okuma kodunu kendi bilgisayarınızda çalıştırın. (Kamera kartı ve masa köprüsü 8 Aralık'ta yerel modelle çalıştırıldı; Deney A sunucusu için ayrı kayıt yok.)
- **[gerekmiyor]** **Ö2:** Bulut modeli için API anahtarı edinin. (11 Aralık kararı: model yerel.)
- **[kayıt yok]** **Hepsi:** Kâğıt bir **proje günlüğü** tutmaya başlayın: tarih, ne yaptık, ne çıktı, fotoğraf. Jüri sorduğunda en güçlü sahiplik kanıtı budur.
- **[kayıt yok]** Bu belgelerin kopyasını kendi dilinizle yeniden okuyun. Anlamadığınız her terimi [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) sözlüğünden çalışın.

#### Hafta 2 — 13–19 Aralık: montaj ve Deney B
- **[kayıt yok]** **Ö1:** Montaj rehberini izleyerek kurulumu yapın. İlk enerjiyi pilsiz ve akım sınırlı USB ile verin. Şarj akımı direncini ilk pilli denemeden **önce** değiştirin.
- **[kayıt yok]** **Ö1:** Cihaz yazılımını karta yükleyin. Sırasıyla tuşları, tamburu, titreşimi, sesi ve okumayı sınayın.
- **[kayıt yok]** **Ö1 + Ö3:** **Deney B**'yi yapın (kütle, akım, pil süresi, sıcaklık, tambur süresi ve sesi, tuşa basıştan ilk sese kadar geçen süre). Her adımın fotoğrafını çekin.
- **[kayıt yok]** **Ö2:** Deney A için 30 ürünü toplayın: **boş** ilaç kutuları, gıda etiketleri, raf etiketleri. Doğru değer tablosunu iki kişi birbirinden bağımsız doldursun.
- **[kayıt yok]** **Ö3:** Bilek fantomunu (silikon ya da köpük) ve kuvvet algılayıcılı düzeneği hazırlayın. Algılayıcıları bilinen ağırlıklarla kalibre edin.

**Karar noktası (19 Aralık) — geçti; ekip 26 Aralık'ta prototipin toplandığını ve okuduğunu bildirdi:** Prototip okuma yapıyor mu?
- **Evet:** Planla devam edin.
- **Hayır:** **B planına** geçin. Kamera kartını kasasız, açık devre (masa düzeneği) olarak kullanıp Deney A'yı yine yapın. Kasayı ayrı olarak gösterin. Raporda bunu açıkça yazın. Çalışan bir masa düzeneği hiç prototip olmamasından çok daha iyidir.

#### Hafta 3 — 20–28 Aralık: Deney A ve C
- **[yeni plana taşındı, 1.1]** **Ö2:** **Deney A**'yı yapın: 270 fotoğraf, 3 okuma yolu, punto kartı. İstekleri ve CSV aktarımını `scripts/tubitak/deney_a_calistir.py` otomatik yapar (önce `--kuru`). Analiz için `python3 scripts/tubitak/deney_analiz.py a …` komutunu kullanın ([DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md)).
  - **B planı (o gün "bulut erişimi yoksa" diye yazılmıştı; bugün "yerel model çalışmazsa"):** Yalnız OCR yolunu ölçün. Gerçek fotoğraflardaki OCR hata oranı, duyarlılık analizindeki en kötü durum riskinin üst sınırıdır. Yani bu ölçüm tek başına H1 için anlamlıdır.
- **[yeni plana taşındı, 1.3]** **Ö3:** **Deney C**'yi yapın (fantom üzerinde kavisli maket ile düz maket, rahat ve sıkı kayış).
- **[yeni plana taşındı, 1.1]** **Hepsi:** Bütün ham verileri `docs/tubitak-2204a/veri/` altındaki CSV dosyalarına girin. Fotoğrafları tarih sırasıyla klasörleyin.

#### Hafta 4 — 29 Aralık–3 Ocak: rapor, video, yükleme
- **[yeni plana taşındı, 1.1 ve 1.4]**

### Başvurudan önce elenme kontrolü (hepsi "evet" olmalı)
- [ ] Çalışan bir donanım var (toplanmış prototip ya da masa düzeneği) ve en az bir fiziksel ölçüm raporda. Rapor hangisi olduğunu açıkça söylüyor.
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
- [ ] Bölge sunumuna ve posterine Deney D/E sonuçlarını ve görüşmelerden 1–2 adsız alıntıyı (izin verenden) ekleyin.
- [ ] Posteri bastırın: 95 + 195 + 95 cm × 120 cm. İki zorunlu logo (Sanayi ve Teknoloji Bakanlığı, TÜBİTAK) olsun; okul adı olmasın.
- [ ] **Stant demosunu** 20 kez prova edin. Açılış komutu, sıra, yedekler ve çanta: [SERGI_GUNU.md](../guides/SERGI_GUNU.md); liste yalnız orada tutulur. Ana yol internetsizdir: prototip dizüstüne USB kablosuyla bağlanır.
- [ ] **3 tur sahte jüri** yapın: öğretmenler; aile ve arkadaşlar; mümkünse görme engelli bir danışman. Her turdan sonra [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) dosyasındaki zayıf soruları işaretleyin.
- [ ] Her öğrenci **her alt sistemi** anlatabilmeli. Danışman sorulara müdahale edemez; tüm öğrenciler stantta olmak zorundadır.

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
| **Kullanıcıdan gelen alıntı → tasarım değişikliği** | Kullanıcı merkezli tasarımın en güçlü kanıtıdır | Poster (izinle, adsız) |
| **Maliyet şeffaflığı** | "Parça maliyeti satış fiyatı değildir" demek güven verir | Sunum |
| **Erişilebilir poster** (Braille başlık, sesli özet QR'ı) | Projenin ruhuyla tutarlıdır, akılda kalır | Poster |
| **Kâğıt proje günlüğü** | "Bunu siz mi yaptınız?" sorusunun en iyi cevabıdır | Stant masası |
| **Gizlilik ilkesi** (bütün modeller kendi bilgisayarımızda, fotoğraf dışarı gitmez, görüntü saklanmaz) | Kişisel veri sorusunu önceden kapatır | Sunum, broşür |
| **Sürdürülebilir Kalkınma Amaçları bağlantısı** (SKA 3 sağlık, SKA 10 eşitsizlikleri azaltma) | Etki boyutunu tek cümlede gösterir | Poster sağ panel |

## 5. Riskler ve önlemler

| Risk | Olasılık | Etki | Önlem |
|---|---|---|---|
| Mercek 15 cm'de netleşmez | Bilinmiyor | **Çok yüksek** | 27 Aralık'ta denemek; merceği bir kez çevirip işaretlemek; olmazsa yakın çekim merceği ya da netleştiği en yakın uzaklık (değişiklik protokole yazılır) |
| Model bu fotoğraflarda çok az yanlış yapar, fark gösterilemez | Bilinmiyor | Orta | Sınır ölçümden önce yazıldı (1.2). "Fark gösterilemedi" de geçerli bir sonuçtur; üst sınır ve bedel raporlanır |
| Çekim takvimden kayar | Orta | **Çok yüksek** | 120 fotoğraf; 31 Aralık akşamı son gün; ölçülmeyen "yapılmadı" yazılır |
| Saat sergide ya da ölçümde okumaz | Orta | Yüksek | Fotoğraf, kütle ve boyut önce alınır (okuma istemez); yedek kart; masa düzeneği |
| Tek bilgisayar bozulur ya da disk dolar | Orta | **Çok yüksek** | Her akşam ikinci diske yedek; çekimden önce boş yere bakın (27 Aralık'ta 25 GB) |
| İzin gelmez | Orta | Orta | Başvuru raporu insan verisi içermez; insanlı deneyler bölgeye kalır |
| Yerel model çalışmaz ya da çok yavaş kalır (ekran kartı, pil) | Orta | Düşük | Bilgisayarı prize takın; olmazsa yalnız OCR yolu (en kötü durum üst sınırı) |
| Li-Po sergiye alınmaz | Orta | Orta | Kablolu ya da güç bankası beslemeli demo; pil çıkarılabilir |
| "Bunu öğrenci mi yaptı?" kuşkusu | **Yüksek** | **Çok yüksek** | Dürüst yapay zekâ beyanı, kâğıt günlük, her öğrencinin her parçayı anlatabilmesi, 3 tur prova |
| 20 sayfa aşımı | Orta (bütün sonuçlar ve görseller girince 20. sayfa doluyor) | Orta | Görselleri [hazır satırlardaki](DENEY_A_SONUC_SABLONLARI.md#5-görseller-hazır-satırlar) boyutlarla koyun; `rapor_docx.py` sayfa sayısını ölçer; ayrıntılar EK BELGELER'e |
| Benzerlik taraması | Düşük | Çok yüksek | Metin kendi cümlelerimizle; alıntılar kaynaklı; eski taslaklar internette yayımlanmadı |

## 6. Kanıt güvenliği

- Ham verileri, fotoğrafları ve ölçüm JSON'larını tarihli olarak saklayın. Ölçüm dosyaları `release/` altında, git dışında duruyor; bunları ayrıca yedekleyin.
- Önerimiz: Kod ve belgelerdeki değişiklikleri başvurudan önce git'e kaydedin. Tarih damgası, işin ne zaman yapıldığının kanıtıdır.
