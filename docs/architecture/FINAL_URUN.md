# Final ürün: kararlar ve kapılar

21 Aralık 2026.

> **Önce TÜBİTAK.** 2204-A başvurusu 4 Ocak 2027 saat 17:30'da kapanıyor (hedef yükleme 3 Ocak). O güne kadar ekibin ve bilgisayarın zamanı prototipe, Deney A'ya ve rapora aittir. Bu belgedeki işler o tarihten önce ekipten süre, para ya da sipariş istemez.
>
> **Raporda yeri:** Bu çalışma "yapılacak iş"tir. Final ürünün kartı, giyilebilir örneği ve ölçümü yoktur. Raporda yapılmış prototip gibi anılamaz.

## Karar

**Sunulacak saat (kullanıcı kararı, 23 Aralık 2026):** [hazır modüllü saat](../../hardware/v13-modullu/README.md). Yürürken yola kendiliğinden bakan dönen ayna denendi ve bırakıldı; [yol uyarısı ve menü okuma](../../hardware/v13-modullu/BAKIS.md) aynasız sürer. Şartları: görme engelli kullanıcıya göre düşünülmüş olması, şarj istasyonuyla birlikte tek adedinin 15.000 TL'nin altında kalması ve suya dayanması. Hesapta 10.051–14.968 TL (KDV, kargo, ücretli montaj ve %20 beklenmedik gider dahil; işlemci kartını satan mağazanın en az 100 $'lık sepet şartı hariç); Rev A'nın tek adedi ≈26.000 TL. Karşılığı: daha kalın (14,1 mm, kamerada 19,8) ve daha uzun gövde. Su dayanımı IPX7 hedefidir, deney yok. Kasa ve kamera kapağı 26 Aralık'ta çizildi; parça alınmadı, hiçbir şey basılmadı. Bu yüzden "tasarım" diye sunulur, yapılmış gibi değil.

**Tek kartlı saat (25 Aralık 2026):** [v14 anakartının](../../hardware/v14-anakart/README.md) çizimi bitti: eğik kamera, konum alıcısı, nabız kartı. Rev A'nın yerine geçmesi kararlaştırılmadı. Kasası ve [üretim dosyaları](../../hardware/v14-anakart/uretim/SIPARIS.md) hazır, saat üretilmedi. Hesapta beş saat birlikte yapılırsa saat başına ≈16.000 TL, tek saat ≈38.800 TL. Konum ve nabız çıkar, montajı ekip yaparsa beşli yapımda ≈9.800 TL ([ucuz sürüm](../../hardware/v14-anakart/ekonomik/README.md); seçilmedi). Rev A için aşağıda yazan "GPS yoktur" bu kart için geçerli değildir, acil durum cihazı olmadığı ise geçerlidir.

Aşağıdaki maddeler ondan sonraki ince sürüm (Rev A + v84) içindir:

1. **Gövde:** [v84-hissedilmez](../../mechanical/v84-hissedilmez/README.md) (35 mm boy, ortada 9,5 mm, ≈17 g).
2. **Rev A önce yapılır:** Wi-Fi/BLE'li, LTE'siz. Okuma, bas-konuş, titreşim, sunucu üzerinden SOS. Parçalar v84'e geometrik olarak diziliyor (kart doluluğu %82). [İz denemesinde](../../hardware/v12-hissedilmez/yerlesim-denemesi/README.md) bütün bağlantılar 6 katmana sığdı; bu, üretilecek kart değildir.
3. **Rev B (LTE/GNSS) v84'e sığmıyor.** Parça alanı kartın %110'u. Kartın 13,6 mm uzaması gerekir. Rev B'nin gövdesi Rev A kartı çalıştıktan sonra ayrıca kararlaştırılır.
4. **Rev A tuşla uyanır.** Sürekli dinleme pili 4,3 saatte bitirir (hesap); hedef 72 saat. Wi-Fi'ye bağlı beklemek de bugünkü yazılımla ≈9 saat verir; bu yüzden bileklik derin uykuda bekler, okurken bağlanır.
5. **Bugün kart sipariş edilemez (SİPARİŞ ENGELİ).** Kamera FPC yönü çizildi ve şemaya işlendi, ama kamera modülünün satıcı çizimi görülmedi. Farklı gelirse modül ters beslenir ve büyük olasılıkla bozulur.

Hesaplar, şema ve malzeme listesi: [hardware/v12-hissedilmez](../../hardware/v12-hissedilmez/README.md).

### Rev A'nın sınırı

- Rev A yalnız **tanıdığı bir Wi-Fi ağı** varken okur, konuşur ve SOS gönderir. Dışarıda telefonun internet paylaşımı gerekir.
- Bu yüzden Rev A **acil durum cihazı değildir** ve öyle tanıtılmaz. 112'yi arayamaz.
- GPS yoktur; yol tarifi için telefon gerekir. "Telefonsuz" sözü Rev A'da yalnız Wi-Fi olan yer için doğrudur.

## Sunucu gerçeği

Bileklik okumayı kendisi yapmaz. Model işleri yerel Gemma'dadır ve GPU ister (≈6,6 GB model; 8 GB'lık RTX 3070'te tamamı GPU'da çalıştı).

| Seçenek | Çalışan | Çalışmayan ya da bilinmeyen |
|---|---|---|
| **Evdeki bilgisayar** (8 GB GPU) | Her şey: okuma, sahne, serbest soru, konuşma | Bilgisayar açık kalmalı. Ev dışından erişim için HTTPS'li adres gerekir. Elektrik kesilirse okuma durur; ev dışındayken internet de gerekir |
| **Kurum sunucusu** (okul, dernek) | Her şey, birden çok kullanıcı | GPU, bakım ve kişisel veri sorumluluğu kurumda. Aynı anda kaç kullanıcı taşıdığı ölçülmedi |
| **Küçük kutu** (GPU yok) | Tesseract çift kanal okuma; konuşma tanıma işlemcide | Sahne tarifi, serbest soru, cam taraması yok. Doz, tarih ve fiyat ancak iki kanal aynı değeri okursa söylenir, yani daha sık "emin değilim" der. Küçük kutuda hız ölçülmedi |

**Öneri:** Rev A evdeki bilgisayarla geliştirilir. Ürün olarak verilecekse kurum sunucusu gerekir; bu, kullanıcının kararıdır. Sunucusuz bir okuma sözü verilmez.

## Gereksinim, kanıt, boşluk

| Gereksinim | Bugünkü kanıt | Boşluk | Kapatacak iş |
|---|---|---|---|
| Etiket ve belge okuma | PoC yazılımı ESP32-CAM'de; okuma hatası yalnız yapay görüntüde ölçüldü | Gerçek ilaç kutusu, gerçek ışık | Deney A (G0) |
| Emin olunmayan doz ve tarih söylenmez | Çift okuyucu ve testleri | Gerçek fotoğrafta kaçırma oranı | Deney A (G0) |
| Hissedilmeyen gövde | v84 CAD ve basınç hesabı, 7 beden | Bilekte ölçüm; baskı alınmadı | Konfor maketi, sonra G4 |
| Elektronik gövdeye sığar | Bütçe ve dizme kanıtı (Rev A) | İz, anten, esnek devreler | G2 |
| Pil ≥ 72 saat | Hesap: 30 okuma/gün ve derin uykuyla beklenen 158, kötü 52 saat (3XS–L; XL 132 ve 43) | Akımların hiçbiri bizde ölçülmedi, hücre seçilmedi | Geliştirme kartında akım ölçümü (G1), G4 |
| Okurken sıfırlanmama | Hesap: soğukta ya da zayıf pilde **FAIL**; `L100`'ün direnci eklenince eski koşullar (3,60 V kesme) da 2,997 V ile **FAIL**; kesme 3,66 V olursa 3,0 V sınırını geçer (yük sırası ve hücre ≤ 0,50 Ω ile birlikte 3,057 V; kart bakırı ve boş pildeki anahtarla 3,029 V) | Hücre seçilmedi; yazılım kuralı yazıldı ([RevAPower.h](../../firmware/system/RevAPower.h)) ama kartta denenmedi | G1 hücre seçimi, G3 |
| Donunca kurtulma | Şemada: gerilim denetçisi ve STOP uzun basışla besleme kesme | Denenmedi | G3 |
| Bas-konuş | Sunucu tarafı ve PoC yazılımı | v84'ün mikrofonu karar bekliyor (PDM parça ya da gövde değişikliği) | G1 parça seçimi, G3 |
| Titreşimle yön ve uyarı | Sürücü yazılımı ve testleri | v84'teki motorun bilekte ayırt edilmesi | G4, sonra izinli Deney E |
| SOS | Sunucu bildirimi, testleri | Ev dışında bağlantı yok | Rev B kararı |
| Telefonsuz dış mekân | Yok | LTE/GNSS sığmıyor | Rev B gövde kararı |
| Su dayanımı | Hesapta IP67 üst sınırı | Deney yok | G4 (önce boş gövde) |
| Güvenli şarj | Şemada varsayılan kapalı | Hücre, koruma devresinin yeri, ikinci hücrenin sıcaklığı | G1 |

## Kapılar

Bir kapı geçilmeden sonrakine para harcanmaz. Ölçütler hedeftir; hiçbiri henüz ölçülmedi.

| Kapı | Geçme ölçütü | Durum |
|---|---|---|
| **G0** Yarışma prototipi | PoC toplandı ve montaj testi geçti; Deney A kaydı var ya da raporda "yapılmadı" yazıyor; başvuru yüklendi | Açık, **öncelikli** |
| **G1** Rev A şeması | ERC 0 hata; taslak sembol ve "seçilecek" yonga, mikrofon, hücre kalmadı; **kamera FPC yönü çizili ve `pinmap.json`'da kanıtıyla yazılı; modülün satıcı çizimi depoda ve bizim çizimle karşılaştırılmış; ancak ondan sonra şemadaki SİPARİŞ ENGELİ notu kaldırılmış**; her parçanın veri sayfası depoda; hücre ≥ 3C darbe, soğukta iç direnci ≤ 0,50 Ω, koruma devreli; hesapta işlemci bacağı koşullarla ≥ 3,05 V; geliştirme kartında uyku, Wi-Fi ve hoparlör akımı ölçüldü; şemayı elektronik bilen bir insan inceledi | Taslak: ERC 0 hata, 0 uyarı. Bağımsız yapay zekâ incelemesi yapıldı (21 Aralık) ve bulguları işlendi; **insan incelemesi hâlâ gerekli**. Kamera FPC'sinin yolu ve yönü çizildi (22 Aralık; hesap). MOSFET, diyot, kristal, ferrit, LED, anten konnektörü ve kondansatörler üretici belgesinden [seçildi](../../hardware/v12-hissedilmez/README.md#seçilen-parçalar) (22 Aralık; denenmedi). Açık: SİPARİŞ ENGELİ (satıcı çizimi), 2 taslak mikrofon sembolü, hücre, anten, **titreşim motoru (yuvaya uyan LRA bulunamadı)**, tuş kubbeleri ve şarj teması, veri sayfalarının depoya konması, ölçümler |
| **G2** Yerleşim | DRC 0 hata, 0 çekilmemiş bağlantı; kart ≤ 16,6 × 24,4 mm; kart, parçalar ve gövde arasında 0,000 mm³ çakışma; anten çevresinde ≥ 3 mm metalsiz bölge | **Başladı, geçilmedi.** [Sığma denemesi](../../hardware/v12-hissedilmez/yerlesim-denemesi/README.md) (23 Aralık): DRC 0 hata; yeni 10 tohumun 9'unda bütün bağlantılar çekildi, sıkılaşan ölçütle 5'i bütün kuralları birden tutuyor; anten kuralı (üst katman, geçişsiz, altı toprak) hepsinde tamam. Seçilen şarj yayının gerçek yeri ayrıldı. Ölçülen 26 gövde parçasıyla çakışma 0,000 mm³ (7 beden). **Anten ölçütü tutmuyor:** kablonun yolu 0,3 mm payla açıldı, ama `J5`'in fişine uyan iki anten metale en çok 2,3 ve 2,6 mm uzak durabiliyor ([ölçüm](../../mechanical/v84-hissedilmez/anten-yeri-denemesi/README.md)). Eksik: anten kararı, anten izinin üreticinin katman dizilimiyle 50 Ω hesabı, düşürücü girişi ve kristal yerleşimi, dört geçici kılıf, insan incelemesi |
| **G3** İlk kart | Akım sınırlı kaynakta açılır; 3,2 V hattı 505 mA'da ±%3 içinde; pil yerine 3,66 V kaynakta Wi-Fi gönderirken işlemci bacağı ≥ 3,0 V; STOP uzun basış beslemeyi keser; derin uyku ≤ 0,1 mA; şarj varsayılan kapalı; kamera, ses, titreşim ve Wi-Fi testleri geçer; arka arkaya 100 okumada sıfırlanma yok | Başlamadı |
| **G4** Giyilebilir ilk örnek | Kütle ≤ 18 g; günde 30 okuma düzeniyle ≥ 72 saat; elektroniksiz gövde 1 m suda 30 dakika kuru; şarjda ve okumada cilde değen yüzün sıcaklığı ölçülü ve sınırı standarttan teyitli | Başlamadı |
| **G5** İnsanlı deneme | Etik kurul/il izni, onam ve veli onamı tamam; danışman öğretmen oturumda; G4 geçmiş örnekle Deney D ve E protokolleri | İzin olmadan başlamaz |

İlk deneme gövdeyi büyütmeyi gerektirmedi. Gerçek kılıflarla iz yine de çekilemezse sıra şudur: kartı 3–4 mm uzat (gövde de uzar), sonra gövdeyi yeniden tasarla. Nabız adası Rev A hesabında zaten yok.

## Kullanıcının karar vereceği noktalar

| Karar | Ne zaman | Not |
|---|---|---|
| Rev A'nın LTE'siz çıkması | G1'den önce | Öneri: evet. Tersi, v84 gövdesinden vazgeçmektir |
| Nabız adası Rev A'da takılsın mı? | G2'den önce | Öneri: hayır; %82 yerine %86 doluluk |
| Eller serbest dinleme | G1'den önce | Öneri: Rev A'da yok. Günde 2 saati bile pili ≈27 saate indiriyor |
| Mikrofon: PDM parça mı, büyük I2S parça mı? | G1'den önce | Öneri: PDM; gövde değişmez. I2S parça gövdeyi değiştirir |
| Kamera modülünün FPC sırası | Modül siparişinden önce | Öneri: satıcıdan simetrik besleme sırası istemek; yanlış yön o zaman modülü bozmaz. İstek listesi [hazır](../../hardware/v12-hissedilmez/README.md#satıcıya-istek-listesi-gönderilmedi), gönderilmedi |
| Yazılımı ESP-IDF'ye taşımak | Rev A yazılımından önce | Yalnız Wi-Fi'ye bağlı bekleme istenirse gerekir (hesap 77 saat, XL'de 64; bugünkü yazılımla 9 saat) |
| Sunucu: ev mi, kurum mu? | G4'ten önce | Kurumsa kişisel veri sorumlusu belirlenmeli |
| Kart ve parça siparişi | G2 geçince | Teklif alınmadı. Benzer v64 kartında 2 dizili kart için tahmin KDV dahil ≈14.800 TL idi (modem dahil); özel kamera modülü numunesi ≈30 $ (tahmin) |
| Akım ölçümü için ESP32-S3 geliştirme kartı | Başvurudan sonra | **Pil seçimini de bu ölçüm belirler:** şartları yayımlanmış değerlerle sağlayan hücre bulunamadı ([12 aday](../../hardware/v12-hissedilmez/HUCRE_ADAYLARI.md)); Wi-Fi tepesi 399 mA'nın altında çıkarsa küçük düğme piller akım şartını karşılar. Kartın fiyatı teyit edilmedi |
| Anten nasıl bağlansın? | Kart yeniden yerleştirilmeden önce | Öneri: en küçük anten (5,9 × 4,1 mm), özel kısa kablo ve MHF4 fişle; deneme kartında kablosu geçiyor. Ötekiler: karttan tavandaki antene basan yaylı temas ya da kayıştaki anten ([karşılaştırma](../../mechanical/v84-hissedilmez/anten-yeri-denemesi/README.md#seçenekler)) |
| Titreşim motoru: LRA mı, ERM mi? | G2'den önce | Yazılı yuvaya (Ø7 × 2,0 mm) yalnız fırçalı VC0720B001F giriyor (kalkışta 120 mA). Rev A'da üstü boş olduğundan daha keskin vuran LRA VG0625001U (Ø6 × 2,6 mm) da 7 bedende sığıyor; numunesi [sipariş listesinde](../../hardware/v12-hissedilmez/SIPARIS_LISTESI.md) |

## Gövdenin bir sonraki düzeltmesi (v84'ten sonra)

22 Aralık'ta parçalar gerçek ölçüleriyle seçilince bugünkü gövdeye sığmayanlar ortaya çıktı. Hepsi aynı gövdeyi değiştirir; bu yüzden **tek seferde**, pil seçildikten ve yarışma başvurusundan sonra yapılır. Her değişiklikten sonra yedi beden yeniden denetlenir.

| Ne | Bugün | Gereken | Dayanak |
|---|---|---|---|
| Pil yuvası | 12,4 × 30,4 × 4,95 mm | Seçilecek hücre ve koruma devresi | Uygun hücre bulunamadı ([adaylar](../../hardware/v12-hissedilmez/HUCRE_ADAYLARI.md)) |
| Tuş kubbesinin yeri | 0,33 mm kalıyor | ≥ 2,5 N kubbeler 0,43–0,46 mm; `STACK_T` 0,60 → 0,75 mm | Snaptron F06300, F07320. Esnek devrenin 0,12 mm'si varsayım |
| Şarj pedlerinin iç ucu | Ortada 1,60, yanlarda 1,84–2,08 mm boşluk | Üçünde de 1,55 mm: ped uçları z = 1,05'te düz | Bugünkü boşluklara tek bir yay uymuyor; öneri Harwin S7271-45R. Kartta yeri ayrıldı; kesim ayrı dosyada çizildi ve yedi bedende ölçüldü ([deneme](../../mechanical/v84-hissedilmez/ped-ucu-denemesi/README.md)), ana çizime işlenmedi. Kesilmeden yan yaylar yeterli kuvvetle basmaz |
| Kartın tutturulması | Çizilmemiş | Tabandan 2 kanca ve 4 dayanak, kapaktan 2 baskı; vida ve yapıştırıcı yok | Üç şarj yayı kartı en az 1,2 N ile yukarı iter. Ayrı dosyada çizildi, yedi bedende ölçüldü ([deneme](../../mechanical/v84-hissedilmez/kart-tutucu-denemesi/README.md)). Kart kalınlığı ±%10 saparsa en kötü durumda yayın payı 0,03 mm aşılıyor: kart ±0,05 mm istenmeli ya da ölçülmeli |
| Kapak mıknatısı | Cebi çizilmemiş | Ø5 × 0,5 mm N52 cebi | Hesap; hoparlör ve motor mıknatısı hesapta yok |
| Titreşim motoru | Ø7 × 2,0 mm | ERM kabul edilmezse daha büyük yuva | Kullanıcı kararı |
| Tuşların ayırt edilmesi | İki tuş aynı biçimde; yalnız üstlerindeki çubuk ve nokta farklı; yüzeyden 0,35 mm dışarıda | Öneri: STOP'un biçimi de farklı olsun, tuşların çevresinde koruyucu kenar bulunsun | Tasarım görüşü, ölçüm değil. Önce konfor maketiyle denenmeli |

## En büyük beş risk

1. **Kart alanı.** %82 doluluk, %70 kuralının epey üstünde; inceleme düzeltmeleri ve gerçek şarj yayı %77'den buraya çıkardı. Denemede izler sığdı (6 katman, ped içi dolgulu geçiş), ama yer bol değil: mikrofon, hoparlör ya da tuş bağlantısı büyürse yeniden denenmeli.
2. **Pil ve gerilim.** Rev A tepede 2,9C ister; benzer ince hücreler 1C veriyor. Soğukta ya da zayıf pilde işlemci gerilimi 3,0 V'un altına iniyor (hesapta FAIL): yük sırası, düşük dirençli hücre ve 3,66 V kesme birlikte şart. Kesme 3,60 V kalırsa hesap yine FAIL. **Bakırın direnci bu hesapta yok:** ince izle 55 mV düşüm çıktı ve 57 mV'luk payın neredeyse tamamını bitirdi; pil hattı besleme düzlemine alınınca 21 mV'a indi. Düşürücü anahtarının boş pilde artan direnciyle birlikte işlemciye 3,025 V kalır. 3,05 V hedefi için kesme en az 3,70 V olmalı; henüz değiştirilmedi. Koruma devresinin yeri de çizilmedi. Yanlış hücre hem kapanma hem güvenlik sorunudur.
3. **Anten.** Yeri ve kablo yolu 23 Aralık'ta yedi bedende [ölçüldü](../../mechanical/v84-hissedilmez/anten-yeri-denemesi/README.md): deneme kartında kablo yedi bedenin hepsinde yalnız en küçük antene ulaşıyor (yanındaki pay 0,3 mm), o anten bile metale en çok 3,2 mm uzak. Okunan üretici belgeleri 10–20 mm istiyor; birinin ölçümünde 5 mm'de verim %64–70'ten %11–24'e düşüyor. Yani Wi-Fi menzilinin belirgin biçimde kısalması beklenir; ne kadar, ancak kart gövdedeyken ve bilekteyken ölçülerek bilinir. Kart üstündeki hat kurala uyduruldu (üst katman, geçişsiz) ama 50 Ω yalnız varsayılan katman dizilimiyle hesaplandı.
4. **Kamera modülü.** 6 × 6 mm OV3660 özel siparişle gelir. [FPC çizildi](../../hardware/v12-hissedilmez/kamera-fpc.svg) ve sığıyor, ama en dar yerinde yalnız 0,2 mm boşluk var ve FPC tek katmanlı, en çok 0,14 mm olmalı. Rev B'de nRF9151 bu yolu kapatır. En az sipariş, bacak sırası ve lens netliği satıcıya bağlıdır.
5. **Bağlantı ve sunucu.** Wi-Fi ya da sunucu yoksa okuma ve SOS da yoktur. Kullanıcı bunu bilmeli, bileklik de bağlantı yokken bunu açıkça söylemelidir.
