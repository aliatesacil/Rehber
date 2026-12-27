# REHBER — 2204-A Uyumluluk ve Etik Kontrol Listesi (2027)

Başvuruyu yüklemeden önce her maddeyi işaretleyin. Köşeli parantezdeki kısaltmalar kuralın kaynağını gösterir:

| Kısaltma | Kaynak |
|---|---|
| [R] | 2204-A Proje Rehberi 2027 (basılı sayfa no), yerel kopyası [kaynaklar/](kaynaklar/2204A_proje_rehberi_2027.pdf) |
| [Ç] | 2026-2027 Çağrı Duyurusu |
| [Ş] | Proje Yazım Şablonu 2026-2027 |
| [K-ÖD], [K-BF] | Ön değerlendirme ve bölge/final değerlendirme formları |
| [ÜYZ] | TÜBİTAK Üretken Yapay Zekâ Rehberi |
| [F26] | 2026 final sergisi açıklamaları (26 Aralık'ta yeniden açılamadı; 2027 açıklaması yayımlanınca maddeler yenilenir) |
| [TYBS] | TYBS Başvuru Kılavuzu 2026-2027 |

Resmî metinler 26 Aralık 2026'da tubitak.gov.tr'den yeniden okundu: [çağrı](https://tubitak.gov.tr/sites/default/files/2026-10/2204_A_cagri_duyurusu_2026-2027.pdf) · [rehber](https://tubitak.gov.tr/sites/default/files/2026-10/2204A_proje_rehberi_2027.pdf) (yerel kopyayla aynı) · [şablon](https://tubitak.gov.tr/sites/default/files/2026-09/proje_yazma_sablonu_2026-2027.docx) · [TYBS kılavuzu](https://tubitak.gov.tr/sites/default/files/2026-09/tybs_basvuru_kilavuzu_2026-2027.pdf) · [yapay zekâ rehberi](https://tubitak.gov.tr/sites/default/files/2026-01/UYZ_Rehberi_v04_TR.pdf). Bu okumayı yapay zekâ oturumu yaptı; danışman şüpheli maddeyi kaynağından okur.

`[x]`: belgelerde sağlandı, son kontrol yine yapılmalı · `[ ]`: ekibin yapması gereken.

Otomatik denetim:

```sh
.tools/report-python/bin/python scripts/tubitak/rapor_docx.py
python3 scripts/tubitak/rapor_denetle.py --son --ad "Ad Soyad" --ad "Okul Adı" --pdf release/tubitak-2204a/REHBER_rapor.pdf
```

`--pdf`: **sisteme yüklenecek dosyanın kendisi** (Word'den kaydettiyseniz onun yolu). `--ad`: bütün üyelerin, danışmanın ve okulun adı; hiçbir yere kaydedilmez. `--son` 27 Aralık'tan beri şunları da yakalar: metinden sonra yenilenmemiş rapor ya da ekler PDF'i, formdan farklı özet, anahtar kelime ve proje adı, PDF üstverisindeki yazar adı, 25 karakteri ya da 10 MB'ı aşan dosya, kaynakçada olmayan atıf. Cümlenin doğruluğunu ve resmin içindeki adı ya da yüzü **görmez**; onlara siz bakın.

---

## 1. Elenme sebepleri (biri bile olursa proje elenir)

- [ ] **Proje tamamlanmış:** Prototip üretildi ve fiziksel ölçümler raporda. (27 Aralık: ekip prototipin toplandığını bildirdi; fotoğrafı ve ölçümü henüz yok. B planı ve en geç karar günleri [YOL_HARITASI.md](YOL_HARITASI.md) 1.2'de.) Fikir aşamasındaki ya da süren projeler elenir. [Ç 4.1.7]
- [x] **Marka yok:** Kurum, kuruluş, firma, ticari ürün ya da marka öne çıkarılmıyor. Başlıkta ve özette marka yok (denetleyici bunu tarar). [Ç 4.1.11]
- [ ] **İzinsiz insan verisi yok:** İnsan katılımı gerektiren her çalışma için gerekli izinler alındı. Bu rapordaki deneylerin hiçbirinde insan katılımcı yok. [Ç 4.1.12; R s.63]
- [x] **Uydurma veri yok:** Raporun her sayısı bir ölçüm dosyasından üretiliyor ([sekiller/SAYILAR.md](sekiller/SAYILAR.md)). [K-ÖD]
- [ ] **Sahiplik:** Proje ekip tarafından geliştirildi ve her öğrenci bunu anlatabiliyor. Yapay zekâ beyanı eksiksiz. [K-ÖD; K-BF; ÜYZ]
- [ ] **Başka yarışma yok:** Proje bu ya da benzer içerikle başka bir yarışmaya başvurmadı. [Ç 4.1.9]
- [ ] **Benzerlik/intihal yok:** Her alıntının kaynağı gösterildi. Taslakta yapay zekâ yardımı var; metni ekip kendi cümleleriyle yeniden düzenledi mi, **ekip işaretler**. İntihal tespit edilirse 3 yıl men cezası var. [R s.59]
- [ ] **Güvenlik:** Halk sağlığı ve güvenliği için risk yok (Li-Po pil, sergi kuralları). [Ç 4.1.10; F26 md.20]
- [x] **Saygılı dil:** Ayrımcı ya da rencide edici ifade yok; "görme engelli birey" kullanılıyor. [Ç 4.1.11; R s.95]

**Başvuru sahipleri (danışman denetler; betik bakamaz):**

- [ ] En çok 3 öğrenci; her öğrenci yalnız bir projede. [Ç 4.1.2]
- [ ] En çok bir danışman (zorunlu değil). [Ç 4.1.3]
- [ ] Danışman ile öğrenciler arasında birinci derece yakınlık yok. [Ç 4.1.4]
- [ ] Öğrenciler yaş şartını sağlıyor: 20 yaşından gün almamış. [Ç 4.1.6]
- [ ] Bu proje önceki yıllarda bu yarışmaya sunulmadı. [Ç 4.1.8]
- [ ] Bütün öğrenciler ve varsa danışman ARBİS'e kayıtlı, bilgileri güncel. [Ç 4.2.1]

## 2. Rapor biçimi

- [x] Rapor şablona uygun, Türkçe ve tek PDF. [Ç 4.2.4; Ş]
- [ ] **2–20 sayfa, ekler dahil.** Şu anki taslak 19 sayfa (27 Aralık). Uydurma sonuçlarla dolu denemede 20 sayfa çıktı; gerçek sonuçlardan sonra yeniden ölçülecek. [Ç 4.2.4]
- [ ] Yüklenecek PDF Word'de üretildi. Bu bilgisayarda Times New Roman yok; LibreOffice yerine Liberation Serif koyuyor. [Ş]
- [x] DOCX'te Times New Roman 12 punto, her kenarda 2,5 cm boşluk, tek satır aralığı, iki yana yaslı (DOCX üreticisi uygular). Tabloların içi 10 punto: şablon yalnız "12 punto" der, kendi iş-zaman çizelgesinde 9 ve 12 kullanır. 11 ve 12 punto denendi (27 Aralık): doldurulmuş rapor 20 sayfa sınırını aşabiliyor. [Ş]
- [x] Proje adı 11 kelime (sınır 15) ve tek cümle. [Ç 4.2.6]
- [ ] Özet 150–250 kelime; şu an 205 kelime, deney cümlesi eklenince yeniden sayılacak. Özette kaynak, tablo ve şekil yok. [Ç 4.2.4; R s.69]
- [x] Anahtar kelime sayısı 5 (sınır 5). [R s.69] TYBS sözcük sayarsa yedek liste [başvuru formunda](OZET_VE_BASVURU_FORMU.md). [TYBS s.8]
- [x] Bölüm sırası şablondaki gibi. Yapay Zeka Araçları Kullanım Beyanı en başta. [Ş]
- [ ] Yapay zekâ beyanındaki `⟦DOLDUR⟧` alanları dürüstçe dolduruldu; "ekip onayı" yazan her cümle doğrulandı ya da düzeltildi ([KALAN_ISLER.md](KALAN_ISLER.md)). [Ş; ÜYZ s.11–12]
- [x] Beyanda her aracın adı, sürümü, kullanıldığı aşama ve kullanımın niteliği var; ürünün içindeki yerel modeller ayrı yazıldı. Raporda yapay zekâyla üretilmiş görsel yok, şekiller ölçüm dosyalarından ve çizimlerden çıkıyor. [ÜYZ s.9–12]
- [ ] `yz_kullanim.py` yükleme günü yeniden koşuldu, "Beyan kayıtlarla uyuşuyor" dedi.
- [x] Tablo ve şekiller sıralı numaralı ve metinde "Tablo 2'de görüldüğü gibi" diye anılıyor; "aşağıdaki tablo" denmiyor. [R s.72]
- [x] Ekler metinde sırayla anılıyor (Ek 1'den Ek 7'ye) ve Ekler bölümünde listeleniyor. [R s.72–73]
- [ ] Ölçüm aletlerinin adı, aralığı ve duyarlılığı; deneyin nerede, ne kadar sürede ve kaç kez yapıldığı yazıldı. [R s.71]
- [ ] İş paketlerinin sorumlusu ve başarı ölçütü Tablo 4'te görünüyor. Başarı ölçütü var, **sorumlu yok**: ekip rolleri ad yazmadan ekler (ör. "1. öğrenci"). [R s.96]
- [x] Kaynaklar APA 7 biçiminde; metin içi atıflar ile kaynakça iki yönde eşleşiyor; kaynakçada "vd." kısaltması kullanılmadı (denetleyici tarar). [R s.73]
- [ ] Her kaynağı bir ekip üyesi açıp okudu; künye ve alıntılanan sayı doğru. (26 Aralık'ta yapay zekâ oturumu künyeleri denetledi, üç cümle düzeldi; dört kaynağın içeriği doğrulanamadı: [KALAN_ISLER §4a](KALAN_ISLER.md#4a-kaynak-denetimi-26-aralık).)
- [x] Raporda öğrenci, okul ya da danışman adı, dosya yolu, kod biçimi ve iç sürüm kodu yok (denetleyici tarar).
- [ ] Raporda hiç `⟦DOLDUR⟧` kalmadı (`--son` denetimi 0 hata).
- [ ] EK BELGELER tek PDF; en çok 10 MB; dosya adı en çok 25 karakter ve kişisel bilgi içermiyor. Rapordaki Ekler bölümü yüklenenleri listeliyor. [Ç 4.2.5]
- [ ] Tanıtım videosu (isteğe bağlı): en çok 3 dakika, en çok 10 MB, mp4. [Ç 4.2.10]
- [ ] Öğrenciler farklı illerdeyse gerekçesi yazıldı. [Ç 4.2.11]
- [ ] Yüklenen her dosya sistemden geri indirilip açıldı. [Ç 4.2.12]
- [ ] Onaydan sonra değişiklik yapıldıysa onay yeniden verildi. [Ç 4.2.13]
- [ ] Başvuru 4 Ocak 2027, 17.30'dan önce tamamlandı. [Ç 4.2.14]
- [ ] Onaylı başvuru formu saklandı (gönderilmez, istenince verilir). [Ç 4.2.15]

## 3. Bilimsel dürüstlük

- [x] Her sonucun türü belirtildi: hesaplamalı deney (sentetik görüntü), model ya da fiziksel ölçüm.
- [x] Görsel dil modelinin hatalarının benzetildiği ve gerçek modelin bu deneylerde çağrılmadığı açıkça yazıldı.
- [x] "En az 3.671 kat" sonucu tek başına verilmedi; her zaman en kötü durum analiziyle birlikte veriliyor.
- [x] Geliştirme verisi (tohum 1–5) ile değerlendirme verisi (tohum 6–8) ayrıldı; sonuç yeni bir tohumla (21) yeniden üretildi.
- [x] Olumsuz sonuçlar raporda: "yaklaş" ipucu %13,8; engel uyarısı %48,9; sert doku ya da sıkı kayış varsayımında H3 hedefi tutmuyor (37/45 ve 3/45).
- [x] Eşiği sonuçtan sonra yazılan hipotezler (H1'in 100 kat, H3'ün %95 hedefi) Sınırlılıklar (viii)'de açıkça söylendi.
- [x] Parça maliyetinin satış fiyatı olmadığı yazıldı.
- [x] Cihaz "tıbbi cihaz olarak sunulmamaktadır" diye yazıldı; doz yalnız doğrulandığında söyleniyor. "Tıbbi cihaz değildir" kesin sözü 26 Aralık'ta kaldırıldı: [Tıbbi Cihaz Yönetmeliği](https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.38657.htm) m. 3'ün tanımında "sakatlığın kompanse edilmesi" de var.
- [x] Hiçbir yerde "IP67", "CE'li", "IEC'ye uygun" denmiyor; yalnız [masa başı denetim](../verification/STANDARTLAR.md) yapıldı.
- [x] Deney A protokolündeki değişiklikler (yerel model, masa düzeneği, Yol 1 tanımı) ölçümden önce tarihli olarak yazıldı ([DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md)).
- [ ] Yapılmayan deney raporda "yapılmadı" diye yazıldı; masa düzeneği "prototip" diye sunulmadı.
- [ ] Deney A, B ve C'nin ham verileri saklanıyor ve EK BELGELER'de özetleniyor.

## 4. İnsan katılımı, izin ve kişisel veri

- [ ] Kurum izni (dernek, federasyon) başvurusu yapıldı. [Ç 4.2.9; R s.63]
- [ ] Okulda öğrenci, veli ya da öğretmenle çalışılacaksa MEB Araştırma Uygulama İzni alındı ve belge TYBS'ye yüklendi. [Ç 4.2.7; R s.63]
- [ ] Bölge Koordinatörlüğüne rehberdeki "etik kurul yazılı izni" ifadesinin kapsamı yazılı olarak soruldu. [R s.62]
- [ ] İmzalı gönüllü katılım formları alındı; 18 yaş altı katılımcılar için ayrıca imzalı veli onamı alındı. Formlar sesli okundu, büyük punto ve isteğe göre Braille biçimde verildi. [Ç 4.2.8; R s.62–63]
- [ ] Katılımcı kayıtlarında ad yerine kod var; imzalı formda kod yok; ad–kod listesi ayrı zarfta (liste silinene kadar kayıtlar kişisel veridir). Yüz fotoğrafı ve video çekilmedi. Ses kaydı yalnızca açık izinle alındı. Katılımcı verisi yapay zekâ araçlarına girilmedi. [R s.62; ÜYZ s.15–17]
- [x] Formlar ve veri yönetim planı hazır: [etik/](etik/).
- [x] Aydınlatma metni ile açık rıza ayrı başlıkta ve ayrı imzada; metinde veri sorumlusu, amaç, aktarım, toplama yolu, hukuki sebep ve m. 11'deki dokuz hak var. ([6698 sayılı Kanun](https://www.mevzuat.gov.tr/MevzuatMetin/1.5.6698.pdf) m. 10–11; [Aydınlatma Tebliği](https://www.resmigazete.gov.tr/eskiler/2018/03/20180310-5.htm) m. 4 ve 5/1-f; [Kurul ilke kararı 2026/347](https://www.kvkk.gov.tr/Icerik/8710/veri-sorumlulari-tarafindan-acik-riza-ve-aydinlatma-metinlerinin-ayri-ayri-duzenlenmesi-gerektigi-hakkinda-kisisel-verileri-koruma-kurulunun-18-02-2026-tarihli-ve-2026-347-sayili-ilke-kararina-iliskin-kamuoyu-duyurusu), özeti okundu)
- [ ] Veri sorumlusunun adını ve hukuki sebebi **okul idaresi** (gerekirse hukukçu) yazdı. Ekip ya da yapay zekâ bunu onaylayamaz.
- [x] Veri ihlalinde Kurula en geç 72 saat, kişiye en kısa sürede bildirim planda. (m. 12/5; Kurul kararı 2019/10)
- [ ] Cihaz takılmadan önce kalp pili ve benzeri cihaz soruldu; varsa cihaz en az 15 cm uzakta tutuldu. ([FDA](https://www.fda.gov/radiation-emitting-products/cell-phones/magnets-cell-phones-and-smart-watches-may-affect-pacemakers-and-other-implanted-medical-devices))

## 5. Sergi, poster ve sunum (bölge ve final)

- [ ] Poster 95 + 195 + 95 cm × 120 cm. Başlık 80 punto. İki zorunlu logo var (Sanayi ve Teknoloji Bakanlığı, TÜBİTAK). Okul adı, sponsor ve reklam yok. [R s.49; F26 md.5]
- [ ] Sunum en çok 10 dakika ve yalnız öğrenciler tarafından yapılıyor. Slayt başına en çok 8 satır, en çok 2 yazı tipi; en önemli bilgi sol üstte. [R s.49–50, s.74]
- [ ] Bütün öğrenciler sunumda ve sergide hazır. Danışman sorulara müdahale etmiyor. [R s.49, s.62]
- [ ] Okul bayrağı ve flaması yok. Jüri değerlendirmesi sırasında ses ya da görüntü kaydı yapılmıyor. [R s.51; Ç 5.2.9]
- [ ] Li-Po pil konusu Bölge Koordinatörlüğüne önceden yazılı soruldu. Yanmaz torba var; sergide şarj yapılmıyor; kablolu ya da güç bankalı yedek demo hazır. [F26 md.20]
- [ ] Sergide gerçek ilaç yok, yalnız boş kutular var.
- [ ] **Cihazın üstünde etiket, yanında büyük puntolu kart var; metin aynı:** "Deneme prototipidir; yalnız sunum, tanıtım ve uygulamalı anlatım içindir. İlgili yönetmeliklere uygun hâle getirilinceye kadar piyasaya arz edilmeyecek, piyasada bulundurulmayacak, hizmete sunulmayacaktır." ([Telsiz Ekipmanları Yönetmeliği](https://www.resmigazete.gov.tr/eskiler/2020/11/20201105-6.htm) m. 11/2: işaret cihaza iliştirilir; [Tıbbi Cihaz Yönetmeliği](https://www.mevzuat.gov.tr/MevzuatMetin/yonetmelik/7.5.38657.htm) m. 21/3: işaret, cihazın yalnız sunum ve anlatım için olduğunu ve uygun hâle getirilinceye kadar piyasada bulundurulamayacağını söyler)
- [ ] Telsiz için parazit önlemi alındı: telsiz yalnız gösterim sırasında açık, anteni ve gücü değiştirilmedi, parazit görülürse kapatılacak. (Aynı madde 11/2)
- [ ] Mıknatıs ve kalp pili uyarı kartı var.
