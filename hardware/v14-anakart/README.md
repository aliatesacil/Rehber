# v14 anakart: tek kart, eğik kamera, konum ve nabız

**Durum (26 Aralık 2026): kartların ve kasanın çizimi bitti, saat yok.** Kartlarda KiCad hatası 0, çekilmemiş bağlantı 0. Kasada iç içe geçen parça yok, bütün baskı dosyaları kapalı katı. Fabrikaya gidecek dosyalar [uretim/](uretim/SIPARIS.md) klasöründe. Hiçbir şey sipariş edilmedi, basılmadı, ölçülmedi; buradaki bütün sayılar hesap ya da benzetimdir. **Yarışmaya sunulacak saat bu değil, [v13](../v13-modullu/README.md)'tür.**

![Ana kartın üst yüzü](resim/ana-top.png)

İki saatin görünüşü: [dıştan](../gorseller/iki-saat-dis.png), [katman katman](../gorseller/iki-saat-ic.png). Kabuklar baskı dosyalarının kendisidir; renkler ve kayış temsilîdir (`scripts/hardware/watch_pictures.py`).

## Ne var?

| Parça | Ne yapar | Nerede |
|---|---|---|
| Ana kart | 48,6 × 35,4 mm, L biçimli, 0,8 mm, 4 katman, 105 yer (90'ını makine dizer) | Saatin ortasında, pilin üstünde |
| Nabız kartı | 10,4 × 6 mm, MAX30101 | Arka kapakta, deriye bakan pencerenin üstünde |
| Konum alıcısı | u-blox MAX-M10S | Ana kartın alt yüzünde |
| Kasa | Üst kabuk, arka kapak, silikon tuş zarı, iki saydam pencere | [kasa/](kasa/kasa.scad) |
| İstasyon | v13 istasyonunun v14'e göre yuvası | [kasa/istasyon.scad](kasa/istasyon.scad) |

Saatin dışı 59,4 × 40,0 × 13,8 mm; kayış kulaklarıyla 49,0 mm.

## Yer kararları

| Ne | Nerede | Neden |
|---|---|---|
| Kamera | Parmak ile başparmak arasındaki köşede, 50° eğik | Saat öbür koldayken 4 m'lik yolu bir anlık bakışta görme payı 0,32 (v13'ün düz kamerasında 0). Okuma zorluğu neredeyse aynı: 0,48 → 0,50 |
| Mikrofon | Başparmak kenarında (32; 3) | Kol ağza gelince ağza bakar; kol ve masa kapatmaz |
| Tuşlar | OKU (39,5; 29,3), DUR (50; 29,3) | Üst yüzde, kameradan uzakta |
| Wi-Fi anteni | Kartın dirsek yanındaki ucunda, karttan taşar | Altında bakır ve pil yok |
| Konum anteni | Kapağın altında L biçimli bakır şerit | Karşılaştırılan ve kasaya sığan biçimlerin en iyisi ([anten.md](arastirma/gps-nabiz/anten.md)) |

**Baston, saatin takılı olduğu koldaysa** yolu görme payı 0,32 değil **0,14**'tür. Saat baston tutmayan kola takılmalıdır.
Kameranın bedeli: tezgâhta yatan kutuyu okumak zorlaşır (0,73 → 1,77). Kutuyu öbür elde ya da dik tutmak gerekir.
Eksen: iç boşluğun köşesi sıfır, x parmağa, y başparmaktan uzağa, mm.

## Konum ve nabız

- **"Neredeyim?"** denince alıcı uyanır, konumu bulur, yeniden uyur. Acil çağrıda önce çağrı gider; konum sonra bulunursa ek ileti gider.
- **Karşıya geçme için kullanılmaz:** sokakta metrelerce yanılır.
- **Yol tarifi** (27 Aralık 2026 kullanıcı kararı): dönüşler titreşimle verilir, tek motor olduğu için sol ve sağ ritimle ayrılır. Sokakta ve kartta denenmedi: [YOL_TARIFI.md](../../docs/architecture/YOL_TARIFI.md). Sağ yana ikinci motor için kartta ne değişeceği: [öneri](../v13-modullu/YON_TITRESIMI.md#v14-için-öneri), çizilmedi.
- **"Nabzımı ölç"** 30 saniye sürer, yalnız sorulunca çalışır. Tıbbi cihaz olarak sunulmaz: sayıyı yorumlamaz, kaydetmez, hiçbir yere göndermez, acil çağrı başlatmaz. Yayımlanmış denemelerde bu tür algılayıcının hatası bilekte %4,6–9,3, parmakta %0,9–1,3.
- Konum bulma süresi, anten ve nabız hatası bu saatte **ölçülmedi**. Sözleşme: [TELEFONSUZ_AJAN.md §4.20](../../docs/architecture/TELEFONSUZ_AJAN.md).

## Sayılar

| Ne | Değer |
|---|---|
| İz | 1.615 mm; 442 geçiş; en dar boşluk 0,129 mm |
| Pilden çeviriciye gerilim kaybı | 46 mV (sınır 80) |
| Pil süresi (450 mAh) | beklenen 21, kötü 8 saat; her gün şarj gerekir, ama **gece ve başında kimse yokken şarj edilmez** ([risk belgesi](../../docs/tubitak-2204a/etik/RISK_DEGERLENDIRMESI.md), [guc.json](guc.json)) |
| Konum ve nabzın pile etkisi | günde ≈1,5 mAh; 10 dakikalık acil arama 2,2 mAh |
| Yazılım | 1,66 MB, bölümün %49'u; derleniyor, kartta denenmedi |

### Bedel

**Beş saat birlikte yapılırsa saat başına ≈16.000 TL, tek saat ≈38.700 TL.**

| Kaç saat yapılır? | Kart siparişi | Saat başına |
|---|---|---|
| **Beş** | ≈33.100 TL | **≈16.000 TL** (14.400–21.300) |
| İki | ≈24.700 TL | ≈23.600 TL (20.700–29.500) |
| Bir | ≈23.900 TL | ≈38.700 TL (33.200–45.700) |

- Siparişin yarısından fazlası sabit giderdir (kurulum, şablon, parça yükleme); saat sayısına bölünür. **15.000 TL'ye yakın olan yalnız beşli yapımdır.** Tek saat bu bedele hiçbir düzenle inmez.
- **Montajı ekip kendisi yaparsa** beşli yapımda ≈13.600 TL (12.000–17.100): yukarıdaki bedelde saat başına 2.000 TL ücretli lehim ve montaj var. İş zordur: konum alıcısı alttan lehimlenir, tuş zarı dökülür, kasa sızdırmaz kapatılır.
- Konum ve nabız çıkarılırsa, ücretli montajla, beşli yapımda ≈13.600 TL (12.500–18.800).
- KDV, montaj, istasyon, kargo ve %20 beklenmedik gider dahildir. Beş dizili kartın fiyatı 25 Aralık 2026'da jlcpcb.com'da okundu: **360,62 $** (kart 61,84 + dizgi 298,78; kargo, gümrük ve KDV hariç). Türkiye'deki satıcının buna ekleyeceği pay **tahmindir**; iki kartlık sipariş için teklif okunmadı ([maliyet.json](maliyet.json)). Teklif 47 çeşit parçayla alındı; TH1 çıkınca 46 çeşit kaldı, yeni teklif okunmadı.
- Dizili kart 4 Ocak 2027'den önce gelmez.
- **Ucuz sürüm:** konum ve nabız çıkar, montajı ekip yaparsa beşli yapımda ≈9.800 TL (8.800–12.100). Farklar, süre ve ayrı üretim dosyaları: [ekonomik/](ekonomik/README.md). Seçilmedi.

## Kasa

Çizim [kasa.scad](kasa/kasa.scad), ölçüler ve denetim `scripts/hardware/v14_case.py`, sonuç [kasa-sonuc.json](kasa/kasa-sonuc.json).

| Denetim (bilgisayarda) | Sonuç |
|---|---|
| Parçalar, kasa ve istasyon birbirine giriyor mu? | Hayır: 11 denemenin hepsinde 0,000 mm³ |
| Kamera yuvasına itilir mi, sonra kart düz iner mi? | Evet |
| Baskı dosyaları | Hepsi kapalı, tek parça katı; altısı da ayrı bir programda (PrusaSlicer) hatasız dilimlendi |
| En ince duvar | 0,8 mm; bilerek ince üç yer: vida deliği dibi 0,5, konnektör yarığının altı 0,6, nabız regülatörünün çukuru 0,6 mm |
| Kasanın yuvarlak kenarından dışarı taşan yer | Yok (kayış kulakları dışında). 25 Aralık'ta baskı sitesinin önizlemesinde 0,24 mm'lik keskin bir çıkıntı görüldü, düzeltildi |
| Kamera kablosu (21 mm modül) | 11,3 mm gerekir, 12,5 mm var |
| Su yükünde kapak çökmesi | 0,28 mm; altındaki boşluk 0,40 mm |
| Su, tuşu kendiliğinden basar mı? | Hayır: 0,75 N iter, anahtar 2,55 N ister |
| Paylar üst üste binerse tuş basılı kalır mı? | Hayır, **yalnız Shore A 40 silikonla** (hesap): kabuk, kalıp, anahtar ve yapıştırıcı payları aynı yöne binerse uç anahtarı 0,9 N iter; 1 m suda iki kapak da içe çökerken 1,9 N. Anahtar en az 2,06 N ister. Shore 50'de 2,5 N olurdu |
| Parmak ne kadar basmalı? | ≈4,6 N: anahtarın 2,55 N'una zarı esnetmek eklenir. Paylar ters yöne binerse 5,9 N (hesap; ilk zarda denenir) |
| En dar yapışma eni | 0,8 mm (kamera penceresi) |

Kasa bağımsız incelendi; bulduğu hatalar (şarj konnektörünün yarığı 2,4 mm çizilmişti, ucu 4 mm yüksek; kartın inişini kapatan çerçeve; anten şeridine binen tuş halkası) düzeltildi ve denetime eklendi. Düzeltilmiş çizime ikinci bir inceleme baktı: baskıyı durduran hata bulmadı.

**Takma sırası** (kabuk ters durur):

1. Kamera penceresini, ışığı, iki küçük zarı ve hoparlör zarını yapıştırın. Tuş zarını nötr silikonla, en çok 0,2 mm kalınlıkta yapıştırın (kalını ucu anahtara iter); **esneyen ince halkaya silikon sürmeyin** (kapakta halkanın üstü 0,4 mm boştur). Işığın bacaklarını 2 mm'ye kesin, telini yana yatırın: uzun bacak kartın inişini kapatır. Anten şeridini 0,3 mm aralıkla, dış duvara yaslayarak aynı silikonla tutturun; tuşun halkasına payı 0,2 mm'dir.
2. **Isı ölçeri pile yapıştırın.** ERTJ0ER103H'nin (10k NTC, B 4250 K, 1 × 0,5 mm) iki ucuna 8 cm yalıtımlı ince tel (30 AWG) lehimleyin; ölçü aleti 25 °C'de 10 kΩ, 20 °C'de ≈12,7 kΩ gösterir. Lehimleri epoksiyle kaplayın. Sertleşince pilin **başparmak yanındaki yüzüne**, hücrenin kendisine kapton bantla sarın: x 24–30, arka kapağın içinden 2,3–4,3 mm yukarıda (çıtanın üstü). Pilin telli ucuna yapıştırmayın: orada koruma kartı var, hücrenin ısısı ölçülmez. J2'ye **henüz lehimlemeyin**.
3. Kart dışarıdayken: hoparlör telini J3'e, öbür telleri [tabloya](#tel-tablosu) göre lehimleyin (J2 hariç: pil en son); ışık telini J5'e; kamera kablosunu J4'e takıp kapağını kapatın. Mikrofon kılıfını takın.
4. **Önce kamera, sonra kart.** Kamerayı kablosu takılıyken yuvasına sonuna kadar itin, ardından kartı düz indirin (araları en az 0,5 mm). Ters sırada kameranın arkası karta sürter. Üç M1.6 × 3 vidayı takın.
5. Şarj konnektörünü içeriden uç duvardaki yarığa itin, çevresini bantla kapatıp epoksiyle doldurun. Hoparlörü pilin yerinden yukarı koyun.
6. Nabız penceresini, nabız kartını ve motoru arka kapağa koyun; kart düz oturmazsa başparmak kenarına doğru itin. Kapaktaki takozun ucuna 0,8 mm yumuşak sünger yapıştırın: kamerayı o tutar, süngersiz 0,5 mm oynar. J9 ile J20 arasını ölçün.
7. Yazılımı J7'den yükleyin: arka kapak kapanınca bu uca ulaşılamaz. **Pili en son takın:** telli ucu (koruma kartı) parmak yönüne bakar. Teller pilin ucundan, nabız kartının üstünden J2'ye gelir. Sırayla lehimleyin: ısı ölçerin telleri (J2 **orta** ve **−**), pilin eksisi, en son artısı. Pilin iki telini aynı anda soymayın, kısa devre olur. Isı ölçerin yolu ≈4 cm'dir; artan teli pilin başparmak yanındaki boşluğa katlayın. Saati **kapatmadan önce** çalıştırıp deneyin.
8. Kapağı nötr silikonla yapıştırın; köşelerde basamak 0,4 mm'ye daralır, orada silikonu bol sürün. İlk gövde boş kapatılır ve su deneyinde kullanılır.

**Tuş zarı** yalnız **Shore A 40** (38–42) silikondan, iki parçalı reçine kalıpta dökülür. Daha serti paylarla tuşu basılı tutabilir, daha yumuşağında uç ezilir ve tuş ≈2 mm iner (hesap). Dökerken: üst kalıbın dört deliğini dıştan bantlayın, **iki yarıyı da** silikonla doldurun, çukurlardaki havayı iğneyle alın. Alt kalıp altta dururken üst kalıbı eğik başlayarak kapatın, bandı o anda açın. Platinli silikon reçinede sertleşmeyebilir; kalaylı (RTV-2) silikon kullanılır, önce artık bir parçada denenir.

## Bilinen eksikler

26 Aralık'ta masa başında kapatılabilenler kapatıldı; ölçüler ve sınırlar [STANDART_DENETIMI.md](STANDART_DENETIMI.md)'de. Kalanlar:

- **Kartta yazısı sığmayan yerler var:** J2'nin orta pedi (ısı ölçer) ve J9'un üçüncü pedi (DA); [tabloya](#tel-tablosu) göre lehimlenir. Kart dosyasında PIL ve T yazıları motor uçlarının, MOTOR pilin artı ucunun yanındadır; panelde düzeltildi. Kart dosyası tek başına bastırılmaz.
- **Üreticinin sınırları tutuyor, üç öneri tutmuyor:** geçiş halkası dar (IPC-2221 formülü 0,60 mm ped ister, bizde 0,45), delik bakırı ince (fabrikada ortalama 18 µm, IPC-6012 Sınıf 2'de 20 µm), çiplerin komşusu yakın (JLCPCB 1,0 mm önerir, en yakını 0,321 mm; 33 çift). Ayrıntı: [STANDART_DENETIMI.md](STANDART_DENETIMI.md).
- **Dört yol, kendi koyduğumuz sınırdan uzun** (en çok 0,9 mm); kartı durdurmaz. C4 ve C5'in toprak yolları 3,85 / 3,1 mm (sınır 3,0), C52 ve C53'ün alıcıya yolu 6,65 / 5,71 mm (6,0 / 5,0). Üreticiler sayı vermiyor: TI "olabildiğince yakın" diyor, u-blox uzaklık yazmıyor. C4 ve C5'in 0,3 mm yanında toprağa inen geçiş var, C53 alıcı bacağının tam arkasındadır. Düzeltmek yolları yeniden çekmeyi ister; yapılmadı. C53'ün 2,4 GHz'i kesmesi beklenmemeli.
- **Süzgecin girişi ile alıcıya inen geçiş arası 0,2 mm.** Üretici bunun için de sınır vermiyor; alıcının içinde ayrıca süzgeç var. Wi-Fi'nin bastırılması gerçek kartta ölçülmeli.
- **Isı pedlerindeki 19 geçişin üstü maske kapağıyla kapatıldı** (U1, U2, U7), ama en iyi yol olan dolgulu ve kaplamalı geçiş (IPC-4761 Tip VII) değildir. Fabrika kapakları silebilir: siparişte sorulur, röntgende en çok U7'ye bakılır, açık alanı en az olan odur (%61) ([SIPARIS.md](uretim/SIPARIS.md)).
- **Kasa hiç basılmadı, su deneyi yok.** Hedef IPX7'dir (1 m suda 30 dakika). Toz deneyi planda yoktur, toz için sınıf söylenmez. Kapak yapıştırılır: pil değişimi için kesilmesi gerekir.
- **Tuşlar.** DUR artık anahtarının tam üstünde (önce 1,0 mm kaçıktı), ama küçüldü: 3,8 × 6,4 mm. Zarın yapıştığı kapak 0,8'den 1,0 mm'ye çıktı; yalnız halkanın üstündeki 0,65 mm'lik kenar 0,8 kaldı. Kaburga sığmıyor: altında zar ve anten şeridi var. Uçla anahtar arası çizimde 0,2 mm, bütün paylarla −0,65…0,85 mm. İlk zarda basma kuvveti, aralık ve düşürme denenmeli.
- **Pilin belgesi yok; şarj sınırı pilin belgesine uymalı.** B 4250 K ısı ölçerle şarj ≈45 °C'de (41–50) ve ≈5 °C'de (2–7) durur; pay yongadan ve ölçerden gelir. Belgesini okuduğumuz Jauch LP503030JU 45 °C üstünde şarja izin vermiyor, 0–15 °C arasında en çok 90 mA istiyor; kart 189 mA (168–210) verir. Bu yüzden **saat 15 °C'nin altında, güneşte ya da sıcak arabada şarj edilmez**. 15 °C şartı ancak belgesi 0 °C'den başlayarak ≥0,5C şarja izin veren pille kalkar. Kart 5–15 °C arasında şarjı kesmez, akımı da kendiliğinden düşürmez; bunun yazılımı yazılmadı. Bugünkü aday [Sertec 503030](https://www.pilpaketi.com/sertec-503030) için de hücre belgesi bulunamadı: satıcı sayfası yalnız 30 × 30 × 5 mm, 450 mAh, korumalı ve 4,2 V yazıyor.
- **Kamera 21 mm kablolu ve otomatik odaklı olmalı;** uzun kablolusu kasaya sığmaz. Uygun modül [tek adet 10 $'a satılıyor](https://weinan8888.en.made-in-china.com/product/triRYzEgIPhd/China-5MP-1-4-0-Inch-Ov5640-Autofocus-24pin-Dvp-Camera-Module.html), ama başının yüksekliği ilanda yazmıyor: almadan önce çizimi istenmeli ([kamera notu](arastirma/kamera/OZET.md)). Bedelde Türkiye'deki eşinin fiyatı (1.484 TL) duruyor; aradaki pay kargo ve gümrük içindir.
- Kamera kablosu üstten çıktığı için görüntü ters gelir; yazılım yarım tur çevirir (`AnaKart14.h`). Bir fotoğrafla doğrulanmalı.
- Kartın mikrofonu ve ses yükselteci için denenmiş ikinci kaynak yok.

**Kalp pili uyarısı.** Şarj ucunda ve istasyonda mıknatıs var. Kalp pili ya da vücudunda başka elektronik cihaz olan kişi bunları cihazından **en az 15 cm** uzak tutar, göğüs cebine koymaz ([FDA](https://www.fda.gov/radiation-emitting-products/cell-phones/magnets-cell-phones-and-smart-watches-may-affect-pacemakers-and-other-implanted-medical-devices)). Saat ve istasyon kutusunda yazılı ve sesli söylenmelidir.

## Tel tablosu

Bakış: alt yüz, ped ortaları (x; y).

| Yer | 1 | 2 | 3 | 4 |
|---|---|---|---|---|
| J1 şarj | − (53,1; 25,5) | +5V (53,1; 28,0) | − (53,1; 30,5) | |
| J2 pil | + (42,1; 30,0) | ısı ölçer (44,6; 30,0) | − (47,1; 30,0), ısı ölçerin öbür ucu | |
| J5 ışık | + (41,0; 12,3) | − (43,6; 12,3) | | |
| J6 motor | (44,0; 33,0) | (46,6; 33,0) | | |
| J9 nabız | V (41,8; 27,0) | **− (44,3; 27,0)** | **DA (46,9; 27,0)** | CL (49,4; 27,0) |
| J3 hoparlör (üst yüz) | + (35,2; 34,0) | − (32,6; 34,0) | | |

- **J9'da köşeli çerçeve içindeki ped eksidir**, yanındaki yazısız ped DA'dır ([resim](resim/tel-pedleri.png)). Çerçeve yalnız üretim panelindedir, kart dosyasında yoktur. Yer değişirlerse nabız kartı bozulabilir: pil takılmadan önce J9 ile J20 arası yine tek tek ölçülür.
- **Pilin üç ucu (J2) tek çerçeve içindedir;** 0,8 mm yanındaki çerçevesiz iki ped (J6) motorundur. Pil oraya lehimlenirse motor sürücüsünün çıkışına 4,2 V gider.
- **J2'nin orta pedi ile eksisi arasına pile yapışık 10k NTC bağlanır.** TH1 bu yüzden boştur: kartın sıcaklığını ölçerdi, pilinkini değil. İkisi birden takılırsa şarj ≈30 °C'de durur. NTC'nin teli koparsa şarj başlamaz (güvenli taraf), ama şarj ışığı yine yanabilir. Pilin kendi sarı teli, pilin belgesi 50 °C'ye izin vermedikçe bağlanmaz.
- Saat açılmazsa istasyona konur.

## Dosyalar

- `kicad/`, `kicad-nabiz/`: şemalar ve kartlar. `sonuc.json`, `sonuc-nabiz.json`: KiCad denetimi. `bakir.json`: KiCad'den bağımsız ikinci ölçüm.
- [STANDART_DENETIMI.md](STANDART_DENETIMI.md), `standart.json`: ölçülerin üretici ve IPC sınırlarıyla karşılaştırması (`v14_standard.py`).
- `pinmap.json`, `yerlesim.json`, `bom.json`, `guc.json`, `maliyet.json`, `dizme.json`, `durus*.json`, `mikrofon.json`: girdiler ve hesaplar.
- `arastirma/inceleme/`: güç, işlemci, kamera, ses, kılıf ve [konum–nabız](arastirma/inceleme/konum-nabiz.md) bölümlerinin üretici belgelerine karşı incelenmesi. Kartı çalışmaz yapan hata bulunmadı.
- `kasa/stl/`: baskı dosyaları. `uretim/`: fabrikaya ve baskıcıya gidecek paket, sağlama toplamlarıyla.
- `scripts/hardware/v14_*`: şema → yerleşim → yol → ölçüm → parça listesi → kasa → panel → üretim klasörü. Klasör kaynaklarla aynı mı diye denetlenir:

```bash
.tools/placement-python/bin/python scripts/hardware/v14_release.py --check
```

Panel 70 × 70 mm'dir, iki kart birliktedir, denetimi temizdir ([resim](resim/panel.png)). **Üretime panel gider, kart dosyası değil:** maske kapakları, J2 ve J9'un çerçeveleri, PIL ve MOTOR yazılarının doğru yeri, U3'ün maske payı ve 0,15 mm'ye kalınlaştırılmış yazı çizgileri yalnız panelde eklenir (`v14_panel.py`), Gerber'de denetlenir. Kart dosyasında TH1 henüz "takılmaz" diye işaretli değildir; dizgi listesinde yoktur. Seçilen kartta C25 elle 0,07 mm kaydırılıp kameranın besleme yolu 22,9 mm'den 2 mm'ye indirildi; yollar baştan çekilirse bu düzeltme yinelenir. C5'in çıkışa üst yüzden bağlanan kısa parçası `v14_board.py --renew` ile eklenir.

## Sipariş vermeden önce (onay, para ya da parça ister; yapılmadı)

Ayrıntı: [uretim/SIPARIS.md](uretim/SIPARIS.md).

1. Kamera modülünü alıp uç yönünü 1:1 kâğıt maketle denemek. En pahalı hata burada olur.
2. MAX30102 deneme kartıyla bilekte nabız denemek; iyi değilse nabız kartını siparişten çıkarmak.
3. Dizgi fiyatı ve parça dönüşleri 25 Aralık'ta jlcpcb.com önizlemesinde görüldü: 9 çipin yönü ve 2 parçanın yeri fabrikanın çizimine uymuyordu, konum dosyası düzeltildi. Sipariş başka satıcıdan verilirse önizlemeye yeniden bakılmalı.
4. Üreticiye sormak: karttan taşan anten, ray ücreti. Kenar uzaklığı kuralı panelde karşılanıyor.
5. Önce kasayı basıp parçaları (kartın yerine 0,8 mm karton) içine dizmek; sonra kartı sipariş etmek. Her parçadan birinin fiyatı jlc3dp.com'da 2,96 $ + 12,25 $ kargo (gümrük hariç, 20–28 iş günü). Baskı reçineleri güneşe dayanıklı değildir: takılacak kasa vernik ya da boya ister.
6. Anten eşlemesini saat kapalı ve bilekteyken ölçtürmek.
