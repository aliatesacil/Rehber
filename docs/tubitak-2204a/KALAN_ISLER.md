# Kalan işler: doldurulacak yerler ve ekip onayları

21 Aralık 2026'da çıkarıldı, 27 Aralık'ta güncellendi. **Raporda 29 yer kaldı: 19 ölçüm** (özet 1, ölçüm aletleri 1, Tablo 8 ve altı 10, Tablo 9 ve altı 7), **1 fotoğraf** (Şekil 3), **9 ekip beyanı**. İlk günkü 32 yerden üçünü ekip 26 Aralık'ta cevapladı: prototip toplandı, testler görüldü, kaynaklar okundu. Kalanların hiçbiri masa başında doldurulamaz. Bir satırı bitirince kutusunu işaretleyin ve tarih atın.

## Bu hafta (yalnız ekibin yapabileceği işler, öncelik sırasıyla)

1. **27 Ara:** Toplanan prototipin fotoğrafı, 5 tartımı, 3 × 3 boyutu (≈30 dk; merceği beklemez) (Ö1, Ö3).
2. **27 Ara:** Fotoğraf sayısı kararı günlüğe yazılır; öneri 120. Kuradan önce (hepsi).
3. **27 Ara:** Masa şablonu ve kartlar %100 basılır; mercek N kartıyla `DEVAM` diyene kadar ayarlanır (Ö1, Ö2).
4. **27–28 Ara:** 30 ürün toplanır; kişi adı olan etiket bantla kapatılır (Ö3).
5. **27–29 Ara:** Saat okuyorsa tuş–ses süresi (20 basış), akım, 30 dakikalık sıcaklık (Ö1; pil için D).
6. **28 Ara:** `services/ocr` git'e kaydedilir, 2 ürünle prova (içinde 5 dakikalık [kenar kuralı denemesi](DENEY_A_HIZLI_BASLANGIC.md#önce-2-ürünle-prova)), altın standart, kura (Ö2; üçü birlikte).
7. **29–30 Ara:** 120 fotoğraf, iki akşam; her akşam ikinci diske yedek (Ö1, Ö3). 30 Ara gecesi okuma (Ö2).
8. **31 Ara:** Kör değerlendirme (Ö3), analiz (Ö2), punto kartı.
9. **Her akşam:** 9 ekip beyanından ikisi ([2. bölüm](#2-rapor-ekibin-onaylayacağı-cümleler)); biri boş kalırsa rapor yüklenmez (hepsi).
10. **1–2 Oca:** Sonuçlar rapora, sesli okuma, danışman okuması; ARBİS ve başvuru şartları (hepsi, D).
11. **3 Oca:** Yükleme, geri indirip açma, okul onayı (D). 4 Ocak 17.30 yalnız tampon.
12. **Ocağın ilk günleri:** Yarışma saati (v13) bölgeye üretilmiş gidecekse kart siparişi kararı; teslim 3–4 hafta (hepsi).

Gün gün plan ve neyin feda edileceği: [YOL_HARITASI.md](YOL_HARITASI.md) 1.1. Bu bir öneridir, kararı ekip verir.

**Ölçüm yetişmezse** yalnız yer tutucular değil, bazı cümleler de değişmeli. Hiç ölçüm yoksa tek komut yapar: `.tools/report-python/bin/python scripts/tubitak/olcumsuz_rapor.py` ([OLCUM_YETISMEZSE.md](OLCUM_YETISMEZSE.md)). 20 ölçüm ve fotoğraf yeri kapanır, ekibin cevaplamadığı yerler (bugün 9) açık kalır. Bu yalnız yedektir, elenme riskini kaldırmaz; asıl hedef Deney A'dır.

**Üç kural:**
1. Sayı yalnız ölçümden gelir. Ölçülmediyse "yapılmadı" yazılır, tahmin yazılmaz.
2. "Ekip onayı" satırlarını yalnız öğrenciler doldurur. Doğru değilse cümle silinir ya da düzeltilir.
3. Raporda tek bir `⟦DOLDUR⟧` kalırsa yükleme yapılmaz: `rapor_denetle.py --son` 0 hata vermelidir.

Roller: **Ö1** donanım · **Ö2** yazılım ve Deney A · **Ö3** kayıt, rapor, baskı · **D** danışman. Takvim: [YOL_HARITASI.md](YOL_HARITASI.md).

## 1. Rapor: ölçümle dolacak yerler

| ✓ | Rapordaki yer | Ne yazılacak | Kim, ne ölçerek | En geç | Ölçülemezse |
|:-:|---|---|---|---|---|
| ☐ | Özet, deney cümlesi | Deney A'nın tek cümlelik sonucu (en çok 40 kelime); başvuru formunda birebir aynısı. Deney B yapıldıysa ardına ayrı, kısa bir cümle | Ö2 analiz çıktısından; kalıplar [DENEY_A_SONUC_SABLONLARI.md](DENEY_A_SONUC_SABLONLARI.md) | 1 Oca | Yer tutucu silinir, cümle eklenmez |
| ☐ | Tablo 8 (9 hücre) | Üç yol için yanlış söyleme, doğru söyleme, tekrar çek oranı ve %95 güven aralığı | Ö1 çeker, Ö2 okutur: 120 fotoğraf (öneri; karar 27 Aralık'ta, ekibin), `deney_a_calistir.py`, sonra `deney_analiz.py a`; `dogru_mu` sütununu yol sütununu görmeyen biri doldurur | 31 Ara | Yalnız Yol 1 ölçüldüyse diğer iki satır "yapılmadı". Hiç ölçüm yoksa tablo silinir |
| ☐ | Tablo 8'in altı | Işık × açı ısı haritası, McNemar p değeri, en küçük okunan punto | Ö2: aynı analiz; punto için 9 fotoğraf (3 kart × 10/15/20 cm) | 31 Ara | Yalnız ısı haritası ve punto çıkar. Yalnız Yol 1 ölçüldüyse p değeri de yazılmaz (karşılaştıracak ikinci yol yok) |
| ☐ | Tablo 9 (6 hücre) | Kütle/boyut, akım, pille okuma sayısı ve süre, sıcaklık, tambur süresi ve sesi, tuş–ses gecikmesi | Ö1: toplanmış 1. prototip; 0,1 g terazi, kumpas, USB akım ölçer, termometre, telefon videosu ([bir akşamlık sıra](DENEY_PROTOKOLLERI.md#b9-süre-ve-iş-bölümü)) | Kütle ve boyut 27 Ara, kalanı 29 Ara | Ölçülmeyen satıra "yapılmadı". USB'den ölçülen akım "kamera kartı ve algılayıcılar" diye yazılır: ses, tambur ve titreşim pilden beslenir |
| ☐ | Tablo 9'un altı | Deney C: ölçülen basınç ile modelin karşılaştırması | Ö3: konfor maketi, düz maket ve bilek fantomu ([baskı dosyaları](../../mechanical/deney-c/README.md); küçük sürüm ≈9 saat baskı), kalibre edilmiş 3 FSR | 31 Ara | "Fiziksel basınç ölçümü yapılmadı" |
| ☐ | Şekil 3 | Basılan ve monte edilen prototipin fotoğrafı (yüz ve okul adı yok); [hazır satır](DENEY_A_SONUC_SABLONLARI.md#5-görseller-hazır-satırlar), şeklin **yanına** | Ö1 + Ö3 | 27 Ara | Masa düzeneğinin fotoğrafı, altında "masa düzeneği" yazısıyla |
| ☐ | Yöntem 6, ölçüm aletleri ve yer | Kullanılan aletlerin adı, aralığı, duyarlılığı; deneyin nerede, hangi günlerde ve kaç üyeyle yapıldığı (ad yazılmaz) [R s.71] | Ö1; aletlerin üstünden ya da kılavuzundan, günlükten | 31 Ara | Kullanılmayan alet yazılmaz |

## 2. Rapor: ekibin onaylayacağı cümleler

Bu cümleler ekibin kendi beyanıdır. Rapordaki 12 beyan yerinin 3'ü cevaplandı (☑), 9'u bekliyor. Cevap rapora değil [veri/ekip_beyani.csv](veri/ekip_beyani.csv) dosyasına yazılır; iki rapor da oradan okur ([nasıl](OLCUM_YETISMEZSE.md#3-yalnız-ekibin-kapatabileceği-12-yer)). Kalanlar: `python3 scripts/tubitak/ekip_beyani.py`.

| ✓ | Rapordaki yer | Onaylanacak iddia | Nasıl doğrulanır | Kim |
|:-:|---|---|---|---|
| ☐ | Beyan, araçlar | Claude Code dışında başka yapay zekâ aracı kullanıldı mı | Her üye kendi kullandığını yazar | Hepsi |
| ☐ | Beyan, araçlar | Altı Claude modelinin adı ve tarihleri güncel mi (27 Aralık'ta kayıtlardan yenilendi: Opus 5.6, 21–27 Aralık) | **Yükleme günü yeniden koşulur**, çünkü araç o güne kadar kullanılırsa tarih eskir: `python3 scripts/tubitak/yz_kullanim.py`; "Beyan kayıtlarla uyuşuyor" demeli. Kayıtlar yalnız bu bilgisayarı ve 1 Kasım'dan sonrasını gösterir; daha önce ya da başka bilgisayarda kullandıysanız ekleyin | Ö2 |
| ☐ | Beyan, araçlar | Claude Haiku 5.5'in ilk günü: beyanda **21 Kasım**, 26 Aralık'taki kayıtta **6 Aralık** | Aynı betik 23 ve 25 Aralık'ta "21 Kasım" yazmıştı; eski kayıt arada silinmiş görünüyor. Bu yüzden beyan değiştirilmedi. Ekip doğrular; betik bu farkı hata saymaz | Ö2 |
| ☐ | Beyan, amaç | 3B tasarım, konfor modeli, poster ve jüri hazırlığında yapay zekâ kullanıldı (oturum kayıtlarından yazıldı) | Doğruysa bırakın; bu işlerde sizin yaptığınız bölümleri ekleyin | Hepsi |
| ☐ | Beyan, amaç | 21–22 Aralık'taki kırmızı takım denemelerini, tohum 47–50 ölçümlerini, ön kayıtlarını ve tohum 49'dan sonra kodu değiştirme kararını yapay zekâ oturumları yürüttü. Ekip bunları gözden geçirdi mi | `.tools/datasets/dual-reader/SAPMA-seed49.md` ve `ON_KAYIT-seed49.md`, `ON_KAYIT-seed50.md` okunur; en az bir ölçüm yeniden çalıştırılır | Ö2 |
| ☐ | Beyan, amaç | 23–26 Aralık'ta yapay zekâ oturumlarının yaptığı işler beyana yazıldı (saatin ve kartın tasarımı, telefon ve sunucu yazılımı, kaynak ve kılavuz denetimi) ve o gün raporda değişen yerler sayıldı. Eksik ya da yanlış var mı | Günlükteki karar satırlarıyla karşılaştırın | Hepsi |
| ☐ | Beyan, kapsam | "Araştırma sorusu, hipotezler, kapsam, tasarım kararları, prototip üretimi ve fiziksel ölçümler ekibimize aittir" | Her kararın yanına kimin, ne zaman verdiğini yazın; yapılmamış işi cümleden çıkarın | Hepsi |
| ☑ | Beyan, insan müdahalesi | "Her kod parçası otomatik testlerden geçirildi" | 26 Aralık'ta ekip "evet" dedi. Son satırı günlüğe de yapıştırın; jüri sorarsa gösterirsiniz | Ö2 |
| ☐ | Beyan, insan müdahalesi | "Ölçümleri kendimiz çalıştırdık" | Kim, hangi gün, hangi komut. Çalıştırmadıysanız en az birini şimdi yeniden çalıştırın ya da cümleyi değiştirin | Ö2 |
| ☑ | Beyan, insan müdahalesi | "Bütün kaynakları tek tek doğruladık" | 26 Aralık'ta ekip "evet" dedi. Yapay zekâ oturumunun dört kaynakta açık bıraktığı soru sürüyor: [§4a](#4a-kaynak-denetimi-26-aralık) | Ö3 |
| ☐ | Beyan, insan müdahalesi | "Metni kendi cümlelerimizle yeniden düzenledik" | Önce yapın, sonra cümleyi bırakın | Hepsi |
| ☐ | Beyan, insan müdahalesi | Yapay zekâ çıktısının ne kadarını değiştirdiniz, hangi bölümleri siz yazdınız | Dürüst bir tahmin yeter | Hepsi |
| ☐ | Beyan, son cümle | "Katılımcı verisi ya da kişisel veri yapay zekâ araçlarına girilmedi" | Her üye kendisi için onaylar | Hepsi |
| ☐ | Tablo 4'ün altı | Ay aralıkları gerçek çalışma tarihleriyle uyuşuyor mu; "tamamlandı" işaretleri doğru mu | Kâğıt günlük, fotoğraf tarihleri. Prototip toplandığı için 7. satır (malzeme, baskı, montaj) da gözden geçirilir | Ö3 |
| ☑ | Sınırlılıklar (iv) | Prototip monte edildi mi | 26 Aralık'ta ekip "toplandı" dedi (`veri/ekip_beyani.csv`); yer tutucu silindi | — |
| ☐ | Öneriler, madde 6 ve Bulgular 4'ün son cümlesi | 26 Aralık'ta hazır metin **rapora işlendi**; "sonra güncellenecektir" notları kalmadı. Metin yapay zekâ taslağıdır | Okuyun, kendi cümlelerinizle yeniden yazın. Sayılar değişmez (aşağıda) | Hepsi |

## 2a. Öneriler, madde 6: işlenen metin

7 Aralık'taki "sonra güncellenecektir" notunun yerine 26 Aralık'ta iki yer birlikte değişti: Öneriler madde 6 (çevre sesleri ve sessiz yön bildirimi "gelecek çalışma" olarak anlatıldı) ve Bulgular 4'ün son cümlesi (cam kırılması kuralının ilk ölçümü yetersiz). Özelliği rapordan tamamen çıkarmak isterseniz **ikisini birlikte** silin.

Sayılar [CAM_PARCASI_VE_SESSIZ_YON.md](../architecture/CAM_PARCASI_VE_SESSIZ_YON.md) ile karşılaştırıldı, aynı: 16 kırılmanın 4'ü (%95 güven aralığı %10–49), 784 başka seste 1 yanlış alarm (ESC-50'nin 4. ve 5. dilimleri).

## 3. Diğer belgeler

| ✓ | Belge | Yer tutucu | Kim, ne ile | Ne zaman |
|:-:|---|---|---|---|
| ☐ | [OZET_VE_BASVURU_FORMU.md](OZET_VE_BASVURU_FORMU.md) | 1: özet deney cümlesi (raporla birebir aynı) | Ö3, rapordan kopyalar | 1 Oca |
| ☐ | [PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md](PROJE_GUNLUGU_VE_IS_ZAMAN_CIZELGESI.md) | 17: son iki satırın tarihi (baskı/montaj, Deney A/B/C) ve roller. Tarihi doldurulmayan satır Ek 7'ye **alınmaz**, betik uyarır. 23–26 Aralık satırları yapay zekâ oturumlarının işi diye yazıldı; ekip kontrol eder | Ö3, kâğıt günlükten | 1 Oca |
| ☐ | EK BELGELER PDF'i, Ek 4 | Deney A–C ham tabloları. Veri girilince `ek_belgeler.py` kendisi doldurur. `rapor_denetle.py --son` bu PDF'e de bakar (10 MB sınırı, eksik ek, eskimiş dosya). Resmin **içindeki** yazıyı görmez: ad ve okul adı için gözle de bakın | Ö2 | 1 Oca |
| ☐ | [etik/](etik/) formları | Okul, danışman, tarih, izin sayısı, sorumlu adları (toplam 108). **Veri sorumlusunu ve hukuki sebebi okul idaresi (gerekirse hukukçu) yazar.** 26 Aralık'ta gönüllü ve veli formunda aydınlatma metni ile açık rıza ayrıldı, iki ayrı imza var; imzalı forma katılımcı kodu yazılmaz. Şablonlar Ek 6'ya **boş** girer; kişisel bilgi yazılmış sürüm eke konmaz | Okul idaresi, D ve Ö3 | İzin başvurusunda |
| ☐ | [JURI_SORU_CEVAP.md](JURI_SORU_CEVAP.md) | 44: Deney A–E sonuçları 38, görüşme bulgusu 3, izin belgesinin tarihi (D), gerçek fatura toplamı (Ö1), Bölge Koordinatörlüğünün pil cevabı (D). Birim maliyet (hesap) ve patent ön taraması 26 Aralık'ta yazıldı | Ölçümden sonra; önce SAYILAR ve rapor, sonra bu belge | Bölgeden önce |
| ☐ | [POSTER_VE_SUNUM_TASLAGI.md](POSTER_VE_SUNUM_TASLAGI.md) | 49: Deney A–D sonuçları, montaj fotoğrafı, baskı günlüğü, öğrenci adları, proje numarası. Hepsi ölçüm, fotoğraf ya da ekip bilgisi | Ölçümden sonra | Bölgeden önce |
| ☐ | [ENGLISH_SUMMARY.md](ENGLISH_SUMMARY.md) | 6: Deney A cümlesi, gerçek fotoğraf ve tezgâh sonuçları | Rapordan sonra | Finalden önce |

Deney D ve E ile görüşme sonuçları insan katılımı ve izin gerektirir; bu başvuruda **boş kalmaları doğaldır** ve raporda yer tutucuları yoktur.

Roller 27 Aralık'ta bütün belgelerde aynı yapıldı (Ö1 donanım, Ö2 yazılım ve Deney A, Ö3 kayıt, rapor, baskı). Hangi üyenin hangi rol olduğunu ekip seçer.

## 4. Ölçüm dışı işler

- [ ] Bölge Koordinatörlüğüne iki yazılı soru: etik kurul ifadesinin kapsamı, Li-Po pilin sergiye getirilmesi (D).
- [ ] Bütün çalışma klasörünün ikinci diske yedeği (Ö2). Çok sayıda değişiklik henüz git'e kaydedilmedi.
- [x] Bilgisayarda yer: 27 Aralık'ta diskte 25 GB boş (23 Aralık'ta 1,6 GB idi). Çekimden önce bir kez daha bakın.
- [ ] Özet ile TYBS alanının aynı olduğunu ikinci bir kişi karşılaştırır (D). 26 Aralık'ta betikle bakıldı, aynıydı.
- [ ] **ARBİS:** her öğrencinin ve varsa danışmanın kaydı var ve güncel (hepsi, D) [Ç 4.2.1].
- [ ] **Başvuru şartları:** en çok 3 öğrenci, tek danışman, kişi başı tek proje, birinci derece yakınlık yok, yaş sınırı, önceki yıllarda başvurulmamış proje: [kontrol listesi, 1. bölüm](UYUMLULUK_VE_ETIK_KONTROL_LISTESI.md) (D).
- [ ] **PDF'i Word'de üretin** (Ö3). Bu bilgisayarda Times New Roman yok; LibreOffice PDF'inde yerine Liberation Serif var. `REHBER_rapor.docx` Word'de açılır, yazı tipine bakılır, PDF kaydedilir, sayfa sayısı (≤ 20) yeniden okunur. Provada doldurulmuş rapor 20. sayfada bitiyor, ≈18 satır pay kalıyor. Word 21. sayfaya taşırsa DOCX `rapor_docx.py --tablo-punto 9` ile yeniden üretilir (≈11 satır kazandırır).
- [ ] **Hangi rapor yüklenecek?** `release/tubitak-2204a/` içinde iki ayrı rapor var: `REHBER_rapor` (bu paket) ve ekibin `REHBER_ornek_rapor` dosyası. Özetleri ve anahtar kelimeleri farklı; TYBS'deki özet yüklenen raporla aynı olmalı. Örnek rapor seçilirse düzeltilecek cümleler var ("en sık bildirilen sorun", "100 mg yerine 200 mg", yapay zekâ beyanının son tarihi) (hepsi).
- [ ] **Sergide hangi cihaz?** Rapor kısmı 27 Aralık'ta kapandı: Öneriler 4, saat biçimli sonraki tasarımın üretilmediğini ve ölçülmediğini söylüyor. Açık kalan yalnız stant düzeni. Öneri: çalışan 1. prototip (v82) gösterilsin; modüllü saat (v13) yanında "sonraki tasarım, üretilmedi, ölçülmedi" yazısıyla dursun. Karar ekibin (hepsi).
- [ ] **Yarışma saati üretilecek mi?** v13 bölge sergisine üretilmiş gidecekse sipariş kararı ocağın ilk günlerinde verilir: 27 Aralık'ta kartın teslimi 3–4 hafta görünüyordu ([karar denetimi, 8. bölüm](../verification/KARAR_DENETIMI.md)). Siparişi ekip verir (hepsi). 1 Ocak'ta yeniden bakıldı: kart stokta, süre aynı; [alım listesi](../../hardware/v13-modullu/SIPARIS.md) hazır.
- [ ] **Sergi hazırlığı** (prova, yedekler, çanta, sabah sırası): [SERGI_GUNU.md](../guides/SERGI_GUNU.md). Liste yalnız orada tutulur (hepsi).
- [ ] **Tablo 4, iş paketleri:** rehber her iş paketinin sorumlusunu ve başarı ölçütünü de istiyor [R s.96]. Sorumlu, ad yazılmadan "1., 2., 3. öğrenci" diye eklenebilir; kimin ne yaptığını ekip bilir (hepsi).
- [ ] **Patent:** 26 Aralık'ta yapay zekâ oturumu 7 sorguluk ön tarama yaptı, yalnız başlıkları okudu ([jüri belgesi, F5](JURI_SORU_CEVAP.md)). Listedeki 8 belgeyi bir üye açıp okur; TÜRKPATENT ve Espacenet'te aynı arama yapılır (Ö3). "Patent yok" denmez.
- [ ] **Anahtar kelime:** TYBS kılavuzu "5 kelimeden çok anahtar kelime girilememektedir" diyor (s. 8). Sistem her sözcüğü ayrı sayarsa yedek liste [başvuru formunda](OZET_VE_BASVURU_FORMU.md), 3. bölümde; o zaman rapordaki satır da değişir (Ö3).
- [ ] **Ek 1'deki mağaza adları:** malzeme listesinde fiyat kaynağı olarak mağaza adları duruyor. Kural "ticari ürün ya da marka öne çıkarılmaz" diyor [Ç 4.1.11]. Kaynak göstermek öne çıkarmak değildir, ama kararı ekip verir; istenirse sütun "mağaza 1, 2…" yapılır (Ö3, D).
- [ ] **Sergi etiketi ve kartları** basılır: "Deneme prototipidir…" metni hem cihaza iliştirilen etikette hem yanındaki kartta; ayrıca mıknatıs uyarısı. Telsiz paraziti önlemi [risk belgesinde](etik/RISK_DEGERLENDIRMESI.md), 4. bölümde ([poster belgesi, 5.1](POSTER_VE_SUNUM_TASLAGI.md)) (Ö3, Ö1).

### 4a. Kaynak denetimi (26 Aralık)

Yapay zekâ oturumu kaynakçadaki her kaydın künyesine baktı; DOI'li 23 kayıt Crossref ile uyuştu. Raporda üç cümle kaynağına göre düzeltildi (Doğan ve Durmaz, Gonzalez Penuela'daki "100 mg ile 200 mg", Yalçınkaya). Ekip 26 Aralık'ta bütün kaynakların okunduğunu bildirdi. Oturumun tam metnini açamadığı dört kaynakta cümlenin gerçekten geçtiğini bir üye teyit eder; metin cümleyi desteklemiyorsa cümle değişir:

- [ ] Dakopoulos ve Bourbakis: rapordaki "ağırlık, eller serbestliği ve bilişsel yük belirleyicidir" sözü özetinde yok.
- [ ] Bhowmick ve Hazarika: aynı cümlenin ikinci kaynağı; özetine ulaşılamadı.
- [ ] Jones ve Sarter: yalnız özeti okundu.
- [ ] Shilkrot vd.: "satırı takip etmek yorucu" sözü özetinde yok. Tam metin [MIT deposunda](https://dspace.mit.edu/handle/1721.1/95971) açık; site insan doğrulaması istediği için tarayıcıdan bir üye açmalı.

## 5. Karar bekleyenler (27 Aralık)

Deney A'dan önce:
- [ ] `services/ocr` git'e kaydedilir. Okuma kodu tohum 50'yle donduruldu; deney bitene kadar dondurulan 22 dosya değişmez (`.tools/datasets/dual-reader/frozen-seed50.sha256`). Alarm, sipariş ve öteki asistan özellikleri bu dosyaların dışındadır; 26 Aralık'ta 22'si de aynıydı.
- [ ] [Masa şablonu](duzenek/masa_sablonu.pdf) ve [punto kartları](duzenek/punto_kartlari.pdf) %100 ölçekte basılır, 100 mm çizgileri cetvelle ölçülür.
- [ ] Kamera merceği 15 cm'de N kartıyla netlenir (8 punto okunmalı); 19 Aralık'taki denemede yazı bulanıktı.
- [ ] Deneye girmeyen 2 ürünle gerçek kart provası yapılır.
- [ ] Fotoğraf sayısı kuradan önce seçilir: 270 / 180 / 120. Öneri **120**; her sayının süresi ve neyi gösterebileceği: [YOL_HARITASI](YOL_HARITASI.md) 1.2. Rapor, jüri, poster ve İngilizce özet bugün 270 yazıyor; 120 ya da 180 seçilirse değişecek yerlerin hazır metni: [OLCUM_YETISMEZSE, 5. bölüm](OLCUM_YETISMEZSE.md#5-deney-a-120-ya-da-180-fotoğrafla-yapılırsa). Ürün seçerken: "1 g" ve "%2" yazan kutularda Yol 3 dozu söylemez.
- [ ] Provada her karede kutunun kenarı ya da gri fon görünüyor mu, bakılır: kareyi yalnız boş kâğıt doldurursa sunucu küçük yazıyı silebilir.

Deney B'den önce (sıra ve komutlar: [protokol B.4](DENEY_PROTOKOLLERI.md#b4-prosedür)):
- [ ] Fotoğraf, kütle ve boyut hiçbir şeyi beklemez.
- [ ] Pille READ'e basılır. "Okumak için bağlantı yok" diyorsa saatin Wi-Fi'si ve sunucusu kurulmamıştır; okuma isteyen ölçümler (gecikme, okuma akımı, sıcaklık) o kurulum olmadan yapılamaz.
- [ ] Tezgâh sürümü `REHBER_POC_WEAR_GATE 0` ile derlenip yüklenir; yoksa masadaki cihaz takılı sayılmaz ve akım düşük çıkar.
- [ ] Akım ölçümünden önce pil tam doldurulur; dolmamış pilin şarj akımı ölçüme karışır.
- [ ] Önce sunucu 27 Aralık'taki yazılımla açılır, sonra saate yüklenir (SOS tuşunda hata düzeltildi; SOS artık bağlantı gelene kadar, en çok 30 dakika sürüyor, bunun için ikisi de yeni olmalı) ve [sabah denetimi](../../firmware/esp32/RehberPoc/README.md#deneme-saati-v82-ilk-açılış-ve-sabah-denetimi) bir kez yapılır. Çalışan eski yazılım önce yedeklenir. SOS yalnız **kayıtlı kişi yokken** denenir.
- [ ] Tuş dirençleri %1 mi? Kasa testinde STOP'a basılıyken ölçülen gerilim, hiçbir tuşa basılmazkenkine bölünür: 0,0871'den büyük olmalı. Küçükse uzun tutulan STOP, SOS sayılabilir; saat takılmaz.
- [ ] Masada ayrı kamera kartı var mı? Yoksa önce Deney B biter, sonra aynı karta Deney A'nın masa yazılımı yüklenir.

Sonra karar verilebilir:
- [ ] Etiket sorularında ("SKT ne?") Gemma da ikinci okuyucu olsun mu. Bugün bu sorularda aynı OCR iki ayarla okuyor; Gemma yalnız açık uçlu soruda ya da OCR yazı bulamayınca çalışıyor. Öneri: Deney A'nın Yol 3 sonucuna bakıp karar verin; bedeli cevap başına birkaç saniye.
- [ ] 1. prototipte kamerayı örten bir parça yok (tambur kamerayı kapatmıyor). Takılıp çıkarılan bir [kapak çizildi](../../mechanical/kamera-kapagi/README.md) (≈16 dk baskı, isteğe bağlı). Basın, takın, kapalıyken bir kare çekip karanlık olduğuna bakın; olursa jüri cevaplarına "takılıp çıkarılan kapak" diye ekleyin. Basılmazsa metinler bugünkü gibi kalır.
- [ ] Deney A bitince: masa köprüsü "acil yardım menüsünü aç" sözüne "112'yi ara" diyor. Kural donuk dosyada (`bridge_tools.py`) olduğu için deney bitmeden değiştirilmedi; sunucuda ve telefonda düzeltildi.
- [ ] Üçüncü okuyucu açılsın mı (öneri: evet, Deney A'dan sonra; tohum 47–50'de geçen 5 yanlış sayının 4'ünü yakaladı).
- [x] Deney D'nin B0 koşulu (koç kapalı): 26 Aralık'ta `scripts/tubitak/deney_d_sunucu.py --koc kapali` eklendi; donuk kod değişmedi, testi geçti. Bileklikle denenmedi (protokol D.2).
- [ ] Deney D'den önce: SUS-TR için yazarlardan izin istenir; NASA-TLX'in geçerliği sınanmış Türkçe sürümü bulunamadı, ekip çevirisi ya da ölçeği çıkarma kararı verilir (protokol D.2, D.4).
- [x] Telefon hızlı komutta cümlenin sonunu bekliyor (26 Aralık): "Saat kaç? Göğsüm çok ağrıyor" sözü sonuna kadar dinleniyor, "dur" yine hemen susturuyor. Emülatörde sahte tanıyıcıyla denendi; gerçek telefonda ve gerçek konuşmayla denenmedi.
- [ ] Gerçek telefonla dene: telefon dinlerken düşme uyarısı gelsin, aynı anda "göğsüm çok ağrıyor" ya da "ambulans çağır" de. Uygulamanın kendi "Durdur" sözü araya karışırsa bu iki söz kaybolabilir (koddan görüldü, denenmedi); uygulama "baştan söyle" der. "İmdat" ve "yardım edin" kaybolmuyor.
- [ ] Kendine zarar sözlerinde söylenen metinler bir uzmana okutulur.
- [ ] Şüpheli sözden sonra cevap gelmezse ne olsun? Bugün "başım dönüyor" denince cihaz "Yakınlarına haber vereyim mi?" diye soruyor; cevap gelmezse haber gitmiyor (sunucuda ve telefonda aynı). Kişi o sırada bayılırsa çağrı kaçar. Cevapsızlıkta geri sayım başlatmak bunu kapatır, bedeli daha çok yanlış haberdir. Açık sözde ("düştüm, yardım edin") geri sayım zaten kendiliğinden başlar.
- [ ] Final ürün: kamera modülünün satıcısından çizim (istek listesi hazır, gönderilmedi), pil (uygun hücre bulunamadı; önce Wi-Fi akımı ölçülmeli), mikrofon ve titreşim motoru kararı, gövdenin tek seferde düzeltilmesi (tuş kubbesi ve şarj teması bugünkü gövdeye sığmıyor), şemanın elektronik bilen birine inceletilmesi ([FINAL_URUN.md](../architecture/FINAL_URUN.md)). Yarışma için gerekmez.

## Kalanları saymak

```sh
python3 scripts/tubitak/ekip_beyani.py                              # ekipten bekleyen cevap; yüklemeden önce 0
# yüklemeden önce: rapor + ekler PDF'i, ad ve okul adı araması (yazdığınız adlar kaydedilmez); yer tutucu 0 olmalı
python3 scripts/tubitak/rapor_denetle.py --son --ad "Ad Soyad" --ad "Okul Adı" --pdf release/tubitak-2204a/REHBER_rapor.pdf
```
