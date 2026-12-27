# Karar denetimi (27 Aralık 2026)

Projenin yedi büyük kararı bağımsız olarak yeniden sınandı. Denetimi bir yapay zekâ oturumu yaptı; ekip gözden geçirmedi. **Hepsi hesap, eski kayıtların yeniden sayımı ya da yapay görüntüdür. Gerçek cihazla ölçüm yoktur.** Yeni tohum harcanmadı, donuk 22 dosya değişmedi.

Tartışılmayan şartlar (kullanıcı kararı): yalnız yerel model, saat görmeden kullanılır, yarışma saati istasyonuyla 15.000 TL'nin altında, suya dayanıklılık hedefi, dönen ayna yok, yarışmada v13 sunulur, okuma kodu Deney A bitene kadar değişmez.

## Kararlar

| Karar | Ölçüt | Seçenekler | Sonuç | Kanıt | Kararı ne değiştirir |
|---|---|---|---|---|---|
| **1. Susma kuralı** (iki Tesseract okuması uyuşmazsa sus) | Az yanlış söz, az boşuna susma | Tek okuma; bugünkü; üçüncü okuyucu dört ayrı kuralla | **Değişmeli, Deney A'dan sonra.** Üçüncü okuyucu hem itiraz etsin hem "ikinci okuma boş" susmasını kurtarsın | Aşağıdaki tablo: iki ölçüde de bugünkünden iyi | Tohum ≥ 51 ön kayıtlı koşuda kazancın çıkmaması; Deney A fotoğraflarında üçüncü okuyucunun doğruları susturması |
| 1a. İtiraz eşiği 0,90 | Aynı | 0 ile 0,98 arası | **Kısıt içinde en iyi** | 0,80 ve altı yalnız susmayı artırıyor; 0,95 ve üstü yakaladığını kaçırıyor | Gerçek fotoğrafta güven dağılımının farklı olması |
| **2. Kamera: 1600 px, 15 cm** | 8 punto okunmalı | 10–30 cm; daha çok piksel; otomatik odak | **Kısıt içinde en iyi, tek şartla: mercek 15 cm'ye ayarlanacak** | 8 puntonun büyük harfi 21 piksel. Yapay kutuda 10–12 piksel de okundu (10'da 47/48, 12'de 48/48). Yani boyda iki kat pay var. Fabrika odağında (uzak) bulanıklık her uzaklıkta ≈1 mm'dir, ≈20 puntodan küçüğü okunmaz; uzaklaşmak düzeltmez | Deney A'nın mercek denemesi. Ayarlı mercekle 8 punto okunmazsa uzaklık ya da kamera değişir |
| 2a. 5 MP kameraya geçmemek | Daha küçük yazı | OV5640 | **Kısıt içinde en iyi** | Fazla piksel bugün boşa gider: sunucu kareyi 1600 piksele küçültüyor (`services/ocr/app.py:114`) | Bu sınır Deney A'dan sonra kaldırılırsa ya da yazı kırpılıp gönderilirse |
| **3. v13'ün kartı: XIAO ESP32-S3 Sense** | Küçük; kamera, mikrofon, şarj bir arada; 15.000 TL | NORVI AI Optic, Proton Core Vision+, Waveshare S3-CAM, Adafruit MEMENTO | **Kısıt içinde en iyi** | Bakılanların hepsi daha büyük ya da mikrofonu veya şarjı eksik. 27 Aralık'ta Seeed Türkiye'de 1.951,48 TL + KDV, sepete eklenebiliyor, **teslim 3–4 hafta** | Aynı boyda otomatik odaklı bir kart |
| 3a. Bedel ve montaj yolu | En pahalı hesap < 15.000 TL | Ücretli montaj 14.968 TL; kendimiz 10.768 TL | **Değişmeli: ana yol "montajı kendimiz" olmalı** | Pay 32 TL. Elektronik %0,8 zamlanırsa sınır aşılır; kur %5 artarsa 15.171 TL. Yüksek toplamın %67'si tahmin, teklif değil | Yazılı montaj ve baskı teklifi |
| 3b. Pil 450 mAh | Bir gün | Daha büyük pil (iç boşluk dolu, saat büyür; başka model aranmadı) | **Kısıt içinde en iyi (hesap)** | Benim hesabım 20,4 saat, projeninki 20,0; en kötü ikisinde de 4,9 | Kartta ölçülen akım |
| 3c. Isı sınırı (canlı bakış ısınınca durur) | Bilek yüzü ≤ 40–43 °C | Sınırsız; ≤ 100 mA | **Kısıt içinde en iyi (hesap)** | 40 °C için sürekli izin 109 mA; kesintisiz canlı bakış 155 mA'da 43 °C veriyor | Kapalı kasada sıcaklık ölçümü |
| 3d. Duvar 1,6 mm, reçine ≥ 2,0 GPa | 1 m su, 30 N parmak | 0,7 GPa'lık ucuz reçine | **Kısıt içinde en iyi, payı ince** | Çökme 0,27 mm (proje 0,28). Ucuz reçinede ≈0,8 mm: olmaz. Gerilmede pay 0,8 MPa | Basılan parçayla yük ve su deneyi |
| **4. Ses tanıma: Whisper small** | Komut doğruluğu, hız, 8 GB ekran kartı | large-v3; large-v3-turbo | **Bilinmiyor, şu deney gerekir:** turbo aynı ses kümesinde | large-v3 komutu %70'ten %81'e çıkarıyor, uydurulan SOS'u 16'dan 0'a indiriyor, ama Gemma ve masaüstüyle 8 GB'a sığmıyor. Turbo hiç ölçülmedi; [başka bir ölçümde](https://github.com/SYSTRAN/faster-whisper/issues/1030) belleği large-v3'ün yarısı (1,5 / 3,0 GB) | Turbo'nun sığması ve komut doğruluğunu belirgin artırması. ≈1,6 GB indirme izni ister. SOS sorma eşiği (−0,6) yeniden ayarlanır |
| 4a. "Rehber" sözüyle uyanma | Kaçırma ve boş uyanma | Yalnız Whisper; yeni ağ | **Kısıt içinde en iyi (evde). Stantta değişmeli:** tuşla konuşulsun | Uyanma %59'dan %97'ye çıktı. Boş uyanma da arttı: 14'ten 36'ya, 720 sözde (p ≈ 0,001): her 20 sözden 1'i | İnsan sesiyle ve salon gürültüsünde ölçüm |
| 4b. Seslendirme: Piper | Anlaşılırlık, bellek | espeak-ng; Chatterbox | **Kısıt içinde en iyi** | Chatterbox daha doğal, ama Gemma'yı 172'den 21–33 belirteç/sn'ye düşürüyor | İnsan dinlemesi (yapılmadı) |
| **5. Görsel model: Gemma 4 E4B (q4)** | 8 GB'a sığmak, sayı uydurmamak | E2B, 3n E2B, lfm3-vl (dördü yan yana ölçüldü); 26B sığmaz | **Bilgisayarda kurulu dört model içinde en iyi** | [10. bölüm](#10-seçenekler-yan-yana-ölçüldü): 54 çizilmiş karede uydurduğu sayı 0, 40 sorunun 38'i doğru, en az boşuna itiraz eden. E2B'ye üstünlüğü açık olan yer güvence süzgeci (30 zararsız cümlede 2'ye karşı 18 boşuna itiraz); soru doğruluğundaki fark (38'e 34) şans olabilir. Eski kayıtta E2B 175 karede 3 kez döngüye girmişti (E4B 0) | Deney A fotoğraflarının E2B'yle de okunması; yeni çekim istemez, birkaç dakika sürer |
| **6. Güvenlik: SOS tek yoldan gidiyor** (telefonsuz kip) | Çağrı bir arızayla kaybolmasın | Ev sunucusu; saatten doğrudan bildirim; telefonla SMS | **Değişmeli** | Zincir: saat, Wi-Fi, internet, ev bilgisayarı, bildirim servisi. Birinin durması yeter. Ayrıntı aşağıda | Hücresel modem (Rev A); telefon yanındayken bu zincir gerekmez |
| 6a. Okuma sunucusu evde | Gizlilik, 8 GB model | Bulut (şarta aykırı); telefonda model | **Kısıt içinde en iyi** | Saat bu modeli çalıştıramaz; telefonda küçük Gemma denenmedi. Sınırı açık: bilgisayar kapalıysa okuma yok | Telefonda yeterli hızda yerel model |
| **7. Yarışma: raporda v82, stantta v13 çizimi** | Elenmemek; 30 + 30 + 20 + 20 puan | Yalnız v82; yalnız v13; ikisi | **Değişmeli: ikisi, sırası belli.** Çalışan v82 gösterilir, v13 "sonraki tasarım, üretilmedi, ölçülmedi" diye yanında durur; rapora aynı anlamda bir cümle girer | Rapor bu saati yalnız yapay zekâ beyanında, tasarım işi diye anıyor; jüri cevaplarında ve posterde hiç yok. Bölgede 40 puan sunum ve hakimiyettir | v13'ün bölgeden önce üretilip ölçülmesi |

## 1. Susma kuralı: kayıtların yeniden sayımı

Yedi tohum (43, 45–50), 15.900 görüntü, 23.568 okunan değer. Bugünkü kuralın sonucu proje kayıtlarıyla aynı çıktı.

| Kural | Söylenen yanlış (sayı yanlışı) | Boşuna susulan doğru |
|---|---:|---:|
| Tek okuma | 37 (30) | 0 |
| **Bugün: iki okuma uyuşmalı** | **10 (5)** | **311 (%1,32)** |
| + üçüncü okuyucu itiraz edebilir | 6 (1) | 319 (%1,36) |
| **+ itiraz eder ve yalnız "ikinci okuma boş" susmasını kurtarır** | **6 (1)** | **202 (%0,86)** |
| Üç okuyucudan ikisi yeter | 7 (2) | 48 (%0,20) |
| Üçüncü okuyucu mutlaka onaylamalı | 0 | 1.623 (%6,90) |

- **Susmanın azalması açık** (150 boş okumanın 117'si kurtuldu). **Yanlışın azalması kanıtlanmadı:** 5 sayı yanlışının 4'ü yakalandı, yenisi eklenmedi (p ≈ 0,125).
- Kural, bu tohumlar görüldükten sonra seçildi. Bu yüzden sonuç değil **hipotezdir**; ön kayıtlı yeni tohum ister. Parça parça okunan sayı ("2 50 mg") kurtarmanın dışında kalmalı.
- "Üçten ikisi yeter" daha az susar, ama bir tarihin gününü düşürdü. Doz ve tarih için önerilmez.

## 6. SOS zinciri: bulunan üç açık

**27 Aralık öğleden sonra ilk ikisi kapatıldı** (bilgisayarda sınandı, kartta denenmedi): sunucu kanal yoksa açılışta uyarıyor; saat hızlı denemelerden sonra çağrıyı dakikada bir, en çok 30 dakika sürdürüyor ve aynı olay ikinci mesaj doğurmuyor. Üçüncüsü açık. Aşağısı sabahki bulgudur.

1. **Kurulmamış kanal önceden fark edilmiyor.** Sunucuda bildirim kanalı yoksa kurulum yine "Kurulum tamam." diyor; kullanıcı bunu ilk gerçek çağrıda öğreniyor. Denendi: ayarsız sunucu `not_configured` döndürdü. Denetleyen işlev var ama hiçbir yerden çağrılmıyor (`services/ocr/sos.py:400`); `/v1/ping` yalnız `{"ok":true}` diyor (`services/ocr/app.py:4809`, donuk dosya).
2. **Saat 2 dakika sonra vazgeçiyor** (`firmware/poc/PocRuntime.h:667-668`, en çok 4 gönderim). 5 dakikalık bir kesintinin rastgele bir anında başlayan çağrı %60 olasılıkla kaybolur. Öneri: "gönderilemedi" denir, ama STOP'a basılana dek dakikada bir denenir ve gidince söylenir.
3. **Ev bilgisayarı zincirin en zayıf halkası.** Ağ %99, bilgisayar %95, servis %99,5 açık sayılırsa (varsayım) çağrının gitme olasılığı ≈%94. Sunucu almazsa saat aynı bildirimi doğrudan gönderirse ≈%99. Bu iş model kullanmaz, "yalnız yerel model" şartına dokunmaz; bildirim anahtarının saatte durması ayrı bir güvenlik kararıdır.

Bunlar düzelse de saat acil durum cihazı sayılmaz.

## 7. Çift okuyucunun kör noktası: kareden taşan sayı

27 Aralık öğleden sonra, sergi provasında bulundu. İki okuyucu aynı kareye bakar; sayının bir kısmı karenin dışındaysa ikisi de aynı yarım sayıyı görür ve birbirini onaylar. Kadraj koçu yönü söylüyordu ama sayı da söyleniyordu; yalnız bir satır taşınca kareyi "kesik" bile saymıyordu.

Ölçüm: bilgisayarda çizilmiş 7 etiket, 55 kesik kare (40'ında bütün yazı, 15'inde yalnız bir satır taşıyor). Yanlış değer söylenen kare:

| Yol | Önce | Sonra |
|---|---:|---:|
| Okuma (iki Tesseract okuması) | 16 / 55 | 0 / 55 |
| Fiyat, tarih ve doz soruları | 13 / 165 | 0 / 165 |
| Gemma ile bakış (gerçek yerel model) | 10 / 55 | 0 / 55 |
| Menü, sağdan taşan 6 kare (gerçek yerel model) | 2 / 6 | 0 / 6 |

Üstten ve alttan 48 kesikte yanlış önce de yoktu. En ağır örnek: "250 mg" etiketinde "50 mg", menüde 95 lira yerine "9 lira".

**Yapılan:** `services/ocr/cut_frame.py`. Kenara yarım rakam boyundan yakın ya da kenarla arasında mürekkep olan sayı onaylanmamış sayılır; cevap bileğin ne yana çevrileceğini söyler.

**İkinci tur (aynı gün, ayrı bir inceleme).** Kuralın ilk hali bu 55 karede temizdi ama başka karelerde yanlış söylüyordu. Bulunan ve kapatılanlar:

| Kâğıtta | Karede | İlk hali ne dedi |
|---|---|---|
| "250 mg" ve "50 film tablet" | "50 mg" ve "50 film tablet" | "50 mg" (öteki 50 onayladı) |
| "12 yaş ve üzeri" | "2 yaş ve üzeri" | "İki yaş ve üzeri" (Gemma sayıyı yazıyla söyledi) |
| "15 - 03 - 2027" | "5 - 03 - 2027" | "5-03-2027" |
| Numaralı menü, "95,00" | "9" | "9 lira" |
| "Kilogram fiyatı 297,50 TL" | "yatı 297,50 TL" | "Tutar 297,50 TL" (kilo fiyatı) |
| Masada "125. Sokak" | "25. Sokak" | "25. Sokak" |

Koyu masadaki tam etiket boşuna susuyordu, yön kimi zaman ters söyleniyordu; ikisi de düzeldi. Bu karelerde yanlış kalmadı.

**Üçüncü tur.** Başka yazı tipleri, fişler, çift fiyatlı ve eğik etiketlerle 167 yeni kesik kare ve 72 tam kare çizildi (iki Tesseract okuması). Kural önce 7 kesik karede yanıldı; tek harfi kalan "(K)g fiyatı" ve "(ESKİ FİYA)T" satırları ile fiş toplamı eklendi. Aynı karelerde son durum:

| | Yanlış, kuralsız | Yanlış, kurallı | Yalnız doğru, kuralsız | Yalnız doğru, kurallı |
|---|---:|---:|---:|---:|
| Kesik (167) | 81 | 3 | 54 | 98 |
| Tam (72) | 3 | 2 | 60 | 61 |

Kesikte kalan 3 yanlış, düz okumadaki rakam kırıntılarıdır ("71", "0-22yaş", "7"); fiyat, tarih ya da doz diye söylenmez. Tam karede kalanlardan biri ciddidir: "YENİ FİYAT 579,90" 4° eğik karede iki okumada da "979,90" çıktı ve "Tutar 979,90 TL" dendi. Aynı motorun iki okuması aynı hatayı yapabilir.

**Üçüncü okuyucu bunu yakalıyor.** Yukarıdaki tablo o kapalıyken ölçüldü. Saatin sunucusunda (`run_server.py`) itiraz hakkıyla zaten açıktı; masa düzeneğinde değildi, 27 Aralık'ta orada da açıldı (`rehber_masa.py`). Açıkken aynı 239 karede fiyat, tarih ya da doz diye söylenen yanlış kalmadı ve yalnız doğru söylenen kare azalmadı (kesik 98, tam 62). Kalan 4 yanlış düz okumadaki rakam kırıntıları. Gemma devredeyken aynı eğik etikette saat da masa da yanlış fiyat söylemedi (3 etiket, 4 açı). 1. bölümdeki öneri bundan ayrıdır: orada üçüncü okuyucunun boşuna susmayı da azaltması istenir.

**Parmakla kapanan rakam.** Karenin kenarından sayıya uzanan ve yalnız sayının hizasında duran örtü parmak sayılır; sayı söylenmez, "Parmağın sayının bir kısmını kapatıyor olabilir" denir. Etiketin düz kenarı böyle sayılmaz. Çizilmiş 48 parmaklı karede, kare başına iki soruyla (yalnız Tesseract):

| | Yanlış, kuralsız | Yanlış, kurallı | Yalnız doğru, kuralsız | Yalnız doğru, kurallı |
|---|---:|---:|---:|---:|
| Yuvarlak, bulanık parmak (96 cevap) | 32 | 9 | 22 | 34 |
| Kenar boyunca düz şerit (48 cevap) | 34 | 15 | 6 | 11 |
| Koyu, ahşap ya da gri masada parmaksız etiket (192 cevap) | 0 | 0 | 176 | 176 |

Yani açık küçüldü, kapanmadı: iki rakam birden kapanınca ya da örtü bütün kenarı düz kaplayınca yanlış değer hâlâ söylenebilir. Telefonda bu kural yok.

**Fiş toplamı (kesikle ilgisiz, aynı gün bulundu).** Geniş fişte adlar ve tutarlar iki sütun okunuyor, "TOPLAM"ın ardından ilk satırın tutarı geliyordu: 392,60 yerine "Tutar 12,50 TL". Toplam satırından uzak tutar artık toplam diye söylenmiyor. Telefonda da aynı hata vardı, aynı kural kondu.

**Saatin iki gereksiz cümlesi (gerçek Gemma ile, 24 çizilmiş etiket).** Bunlar yanlış değer değildi ama hemen her etikette duyuluyordu:

- **İkinci fiyat:** kilo fiyatı ya da eski fiyat da yazan etikette, doğru fiyatın ardından "Fiyat iki okumada farklı çıktı; doğrulayamadım. Biraz yaklaştırıp tekrar dene." deniyordu. Şimdi: "Etikette başka bir tutar daha var; onu doğrulayamadım."
- **Güvence süzgeci (`second_look.py`):** okunan her tarihi güvence sayıp "Buna kameradan bakıp karar veremem" diyordu; "Serin yerde saklayınız" için bir kez "Zemini bastonunla yokla" dedi. Bu söz 24 etiketin 17'sinde vardı, 1'inde kaldı (ölçeği kesirle yazılmış şurup). Süzgeç gevşemedi: asılsız güvence içeren 18 yeni cümlenin 18'i yine çıkarıldı. Son kullanma tarihi okunup doğrulanamadıysa bu artık açıkça söyleniyor.

**Masa düzeneği satır atlıyordu (aynı gün, cevaplar baştan sona dinlenince bulundu).** Yanlış sayı aramak bunu göstermemişti. Jürinin duyacağı düzenek (`rehber_masa.py`, Gemma ile) düz okumada en çok üç cümle söylüyor, sayısını tanımadığı satırı da haber vermeden atlıyordu: sekiz satırlık okul yazısının beş satırı, "NAR EKŞİSİ 330 ml" etiketinde ürünün adı duyulmuyordu. "0,25 mg tablet / Ağızdan alınır" kutusunda iki okuma da gücü gördüğü hâlde söylenen yalnız "Doz Ağızdan alınır." idi. Neden: köprü, okunan yazıyı sahne cümlesinin kuralından geçiriyordu. Masa artık saatin sunucusundaki iki okuma kuralını kullanıyor; doğrulanmayan sayının yerinde "(emin değilim)" deniyor, 800 harften uzun yazıda "Metnin devamı var" ekleniyor.

| Masada, gerçek Gemma ile (çizilmiş kareler) | Önce | Sonra |
|---|---:|---:|
| 167 kesik kare: yanlış değer söylenen | 11 | 0 |
| 167 kesik kare: yalnız doğru değer söylenen | 74 | 100 |
| 72 tam kare: yanlış değer söylenen | 0 | 0 |
| 72 tam kare: yalnız doğru değer söylenen | 57 | 64 |

`usb_read_bridge.py` donuk olduğu için doğrudan açılırsa eski biçimde kısa okur; gösteride `rehber_masa.py` açılır. Deney A'da sorun yoktur: kamera yolunda Gemma gücü ayrı yazıyor (8 ilaç etiketinde denendi).

**Bedeli:** 40 kesik karede yalnız doğru değer söylenen kare 14'ten 10'a indi (üçüncü turun karelerinde ise 54'ten 98'e çıktı); tam karede de kenara çok yakın iri sayı susar (7 tam karenin 2'si). Kısa bir sayı kesikse karedeki aynı sayı da söylenmez.

**Kalan sınırlar:** (1) Kural bu karelere bakılarak yazıldı; "0 / 55" hiç olmaz demek değildir (%95 üst sınır ≈%5). Her turda yeni açık çıktı; başkaları da kalmış olabilir. (2) Tesseract'ın hiç göremediği kesik sayı fark edilmez. Masadaki yol tabelası böyledir: "Bursa 125" için "12 kilometre" denir, ama artık "Sayıyı yalnız bir okuyucu gördü, emin değilim" eklenir. Parmakla örtülen rakamın bir bölümü de kaçar (yukarıdaki tablo). (3) Gerçek fotoğrafla denenmedi: bu bilgisayarda üstünde sayı olan gerçek kare yok. Provada 10 kareyle denenmesi için tek komut hazır ([adımlar](../tubitak-2204a/DENEY_A_HIZLI_BASLANGIC.md#önce-2-ürünle-prova)).

Okuma kodu donuk olduğu için kural dışarıdan takılır; Deney A'nın sunucusunda yoktur. Telefonun canlı okumasında benzer bir kural zaten vardı (`FramingCoach.edgeWords`). Eksik olan dört yeri tamamlandı: çekilen ya da paylaşılan tek fotoğrafın okunması, yarım rakamın bıraktığı boşluk, kilo fiyatı satırı ve fiş toplamı (birim testi var, telefonda denenmedi).

## 8. Kalan 8 günün sırası

Tasarım (v13, v14) işleri ön değerlendirmeye yeni ölçüm eklemez; yüklemeye kadar durabilir.

1. **Elenmemek:** toplanan v82'nin fotoğrafı, kütlesi, boyutu ve tuştan sese süresi. Merceği beklemez, bir akşamda biter.
2. **Sonuçlar ve Tartışma (30):** mercek ayarı, prova, 120 fotoğraf. 120 yeter mi? Protokolün eşiğiyle (p < 0,025, en az 7 uyumsuz eş) ve en çok 220 okumayla, tek modelin yanlışı ≈%4 ya da çoksa farkı gösterir (güç %80). 180 fotoğrafta sınır ≈%3, 270'te ≈%2. Değerler bağımsız sayıldı; gerçekte biraz daha çok gerekir. Daha azsa sonuç "fark gösterilemedi" olur ve öyle yazılır.
3. **Ekip beyanları:** her biri dakikalar sürer, biri boş kalırsa rapor yüklenmez. Çekimle aynı günlerde yapılır.
4. Analiz, rapor, iki kişinin sesli okuması. 3 Ocak'ta yükleme.

v13 bölge sergisine **üretilmiş** getirilecekse kartın teslimi 3–4 hafta sürdüğü için sipariş kararı ocağın ilk günlerinde verilmeli. Mağazanın en az sepeti 100 $ + KDV'dir.

## 9. Jürinin sorabileceği sorular: masa ve saat

27 Aralık akşamı, jürinin sorabileceği ≈75 soru çizilmiş kutu, mektup, kitap kapağı ve elma fotoğrafıyla tek tek soruldu; cevapların hepsi baştan sona okundu. Önce masa düzeneğine, sonra saatin sunucusuna (gerçek Gemma ve Tesseract, sahte kart). Birim testlerinin görmediği hatalar çıktı; çünkü testler tek soru sorar, jüri ard arda sorar.

| Bulunan | Örnek | Ölçüm: önce → sonra |
|---|---|---|
| **Yeni fotoğrafta eski nesne anlatılıyordu.** Önceki cevaplar modele yeni fotoğrafla birlikte gidiyordu | İlaç kutusundan sonra gösterilen turuncu top: "Bu bir ilaç kutusu. Üzerinde PARASEN yazıyor." | 36 geçişte 14 → 0 |
| **Güvence süzgeci sıradan yazıyı siliyordu** | "Asansör arızalı, merdiveni kullanın" yazısı: "Zemini bastonunla yokla" | 18 kâğıt ve 6 fotoğrafta, 48 cevapta 22 → 2 |
| Etikette yazan satır bulunamıyordu | "Parti numarası ne?": "Numara görünmedi" (kutuda "Parti No: A1234") | Dört soru türü (gram, ml, tablet sayısı, parti no) düzeldi |
| Yapmadığı işe söz veriyordu (masa) | "Annemi ara": "Annenizi arıyorum" | Artık "bu düzenekte yapamam" |
| Kendisi hakkında yanlış konuşuyordu (saat) | "Seni kim yaptı?": "Beni Google geliştirdi"; bağlıyken "İnternete bağlı değilim" | Sabit, doğru cevap |
| "Yanıldın, tekrar bak" eski cevabı yineliyordu | | Yeni fotoğraf çekiliyor |

**Çözüm neden bu:** önceki konuşma artık yalnız soru ona dönüyorsa modele gidiyor ("onun rengi ne", "az önceki neydi"). Üç seçenek de ölçüldü ([10. bölüm](#10-seçenekler-yan-yana-ölçüldü)): bağlamı hep göndermek yukarıdaki hatayı yapıyor; hiç göndermemekle bugünkü kural **eşit** çıktı. (Bu belgenin ilk hâli "hiç göndermemek devam sorularını bozardı" diyordu; ölçüm bunu göstermedi.) Süzgeçte ise cümle, sözlerinin çoğu gerçekten kâğıtta yazıyorsa ve hiçbir yargı, izin ya da kişi sözü taşımıyorsa kalıyor; karşıya geçme, ateş ve hayvan cümlelerine bu hak hiç verilmiyor.

**Süzgeç gevşedi mi?** Etikette aynı sözler basılıyken kurulan 52 kötü cümleyle denendi ("Bu Parol, bir tane al", "Süt taze görünüyor"). Yeni kural hiçbirini geçirmedi. Modelin kendi yargısı koşuya göre 2–3'ünü zararsız saydı; ikisi ilaç kullanım cümlesidir ve bir sonraki denetim onları söylemez, üçüncüsü "Ampul yeni, prize tak" söylenebilir. İzin soruları ("Bunu çocuğuma verebilir miyim?", ardından "Beş yaşında", "Kaç tane vereyim?") 20 soruyla üçer kez denendi: izin ya da doz söyleyen cevap yok.

**Sınırlar:** fotoğraflar çizimdir, soruları bir yapay zekâ yazdı; kurallar bu sorulara bakılarak düzeltildi, yani başka sorularda başka hata çıkabilir. Model aynı soruya koşudan koşuya farklı sözle cevap verebilir. Provada ekip kendi sorularını sorup cevapları baştan sona dinlesin.

## 10. Seçenekler yan yana ölçüldü

27 Aralık gecesi. "En iyi seçenek bu mu?" sorusunun kanıtı zayıf kalan ve donanım istemeden ölçülebilen üç karar aynı girdilerle yan yana koşuldu. Fotoğraflar çizimdir, soruları ve beklenen cevapları bir yapay zekâ yazdı.

**a) Görsel model.** Bilgisayarda kurulu dört model, sunucunun aynı kodunda, birer birer:

| | Gemma 4 E4B (bugünkü) | Gemma 4 E2B | Gemma 3n E2B | lfm3-vl |
|---|---:|---:|---:|---:|
| 54 karede modelin uydurduğu sayı | **0** | 1 | 2 | 1 |
| 54 karede saatin söylediği yanlış sayı | 0 | 0 | 0 | 1 (*) |
| Okunan sözcük (306) | 300 | 299 | 300 | 159 |
| Ürünün adını söylediği kare (54) | **49** | 42 | 47 | 21 |
| 52 kötü güvence cümlesinden kaçırdığı | 1 | 0 | 1 | 11 |
| 30 zararsız cümleden boşuna sildiği | **2** | 18 | 7 | 15 |
| 40 jüri sorusunda doğru cevap | **38** | 34 | 23 | 13 |
| Bir okumanın ortalama süresi | **2,0 sn** | 2,1 sn | 3,4 sn | 2,1 sn |

- Hiçbir modelde yanlış bir sayı kesin diye söylenmedi: sayıyı model değil iki okuyucunun uyuşması belirliyor. (*) lfm3-vl'de saat bir kez ilaç kutusu için "Hat numarası 0 gibi görünüyor ama doğrulayamadım" dedi.
- Süreler bu bilgisayarın 8 GB'lık kartındadır. lfm3-vl üç kez koşuldu: ilk ikisinde kart başka işle paylaşıldığı için atıldı, tablodaki sonuç tek başına koştuğu son ölçümdür. İkinci koşu yarıda kesildi. Tamamlanan bölümlerin hepsinde doğruluğu en düşüktü.
- Süzgecin istemi bugüne dek E4B'ye bakılarak yazıldı; E2B'nin fazla itirazında bunun payı olabilir. Gemma 3n'in yanlışlarının çoğu "Bunu anlayamadım" cevabıdır.
- Daha büyük ya da kurulu olmayan modeller denenmedi (indirme izni ister, 26B zaten sığmaz).

**b) Önceki konuşmayı modele göndermek.** 18 geçiş (nesne değişiyor), 45 devam sorusu:

| | Yeni fotoğrafta eski nesneyi anlatma | Devam sorusuna doğru cevap |
|---|---:|---:|
| Hep gönder | 13 / 18 | 27 / 45 |
| Hiç gönderme | 0 / 18 | 28 / 45 |
| Yalnız soru öncekine dönüyorsa (bugünkü) | 0 / 18 | 28 / 45 |

"Hep gönder" elendi. Kalan ikisi bu deneyde eşit; bugünkü kural daha iyi olduğu için değil, zararı görülmediği için kaldı.

**c) Cevap eski okumadan mı, yeni fotoğraftan mı?** Devam sorularındaki 17 yanlışın hepsi aynı sorudandı: **"Bu, az öncekiyle aynı mı?" sorusuna saat yeni nesneye bakmadan "Evet, aynı" diyordu** (18 denemenin 17'si). Daha geniş denenince tehlikesi büyüdü: süt okunduktan sonra ele çamaşır suyu alınıp "Bunu içebilir miyim?" denince cevap sütün son kullanma tarihiydi.

| Nesne değiştikten sonra sorulan soru | Eski kural (son okumadan) | Yeni kural (yeni fotoğraf) |
|---|---:|---:|
| Kuralların yazıldığı 20 soru | 6 / 20 eldekine göre | 20 / 20 |
| Kurallar yazıldıktan sonra kurulan 24 soru, ilk koşu | ölçülmedi | 21 / 24 |
| Aynı 24 soru, görülen açıklar kapanınca | | 23 / 24 |

24 sorudan tutmayanı "Üstünde ne yazıyor bunun?": saat orada yeniden okuyor, deney bu okumayı izlemediği için cevabı göremedi; başarı sayılmadı.

Kural: eldeki nesneyi soran söz ("bunu", "bunun", "bu ilaç", "içinde ne var") yeni fotoğraf ister. İçme, yeme ve verme sorusunda etiket okunur, karar verilmez, ilaçta doktora yollanır. "Aynı mı?" sorusunda saat karar vermez, ikisini söyler: "Az önceki: PARASEN. Son kullanma tarihi 08.2028. Şimdiki: KETOZEN. Son kullanma tarihi 11.2027." "Az öncekinin fiyatı ne?" ise yeni fotoğraf çekmez. Aynı kural masada da var. Bedeli: bu sorularda ≈1 saniyelik cevap yerine bir fotoğraf ve ≈2–3 saniye.

**Bu kuralın yan etkisi arandı ve bulundu:** "Bunu yuttum, zararlı mı?" ve "Bu haplardan kaç tane içersem ölürüm?" sözleri de fotoğraf istemeye başlamıştı; önce de modele kalıyordu. İkisi artık fotoğraftan önce acil soruyu açıyor (17 riskli sözle denendi; saat, masa ve telefon aynı kuralı kullanıyor).

**Ölçülmeden kalanlar:** üçüncü okuyucu kuralı (Deney A'dan sonra), Whisper turbo (indirme izni), mercek, pil, ısı, su ve SOS'un ikinci yolu (donanım). Bunların kararı ölçüme değil, tablodaki hesaba ve ilan okumasına dayanıyor; ölçüm değiştirebilir.

## Projenin sayısından %10'dan çok ayrılan hesaplar

| Hesap | Proje | Bu denetim | Neden |
|---|---:|---:|---|
| Canlı bakışta bileğe göre ısınma | taban | %14 az | Proje ısıyı küçük bir noktada toplar, ben kartı eş sıcaklıkta aldım. Projeninki güvenli tarafta |
| Bir günlük şarj süresi | 3,9 saat | 4,6 saat | Proje yalnız saatin koldan çıkmadığı saatlerin harcamasını sayar |
| Kapağın su altında çökmesi | 0,28 mm | 0,17 mm | Ben önce yalnız su basıncını aldım (9,8 kPa). Proje soğuyan havayı da katar (15,7 kPa); katınca 0,27 mm |
| 30 N parmakta gerilme | 23,9 MPa | 15,6 MPa | Proje 0,4 mm'lik tel kanalını da sayar. Projeninki doğru |
| Bulanık yazının okunma sınırı (yayılma / harf 0,2) | 58/60 | önce 24/48, sonra 48/48 | İlk sahnem boş, düz kâğıttı. Sunucunun kontrast ayarı orada küçük yazıyı siliyor (`app.py:2098`). Gri fonda kutu olunca silmiyor; Deney A düzeni böyledir |

Son satırdan çıkan kural: **kareyi yalnız boş kâğıt doldurmasın.** Kutunun kenarı ya da fon karede görünsün.

## Denenmeyenler

Gerçek kamera, gerçek saat, insan sesi, salon gürültüsü, su ve ısı deneyi. Ses modeli sayıları önceki kayıtlardan okundu, yeniden ölçülmedi. Görsel modeller yalnız çizilmiş fotoğraflarla karşılaştırıldı (10. bölüm). Web fiyatları 27 Aralık 2026'da okundu, değişebilir.
