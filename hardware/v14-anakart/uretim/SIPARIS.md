# v14 üretim dosyaları ve sipariş notu

**Hiçbir şey sipariş edilmedi.** `kart-gerber.zip`, `parca-listesi.csv` ve `parca-konumlari.csv`, fiyat görmek için ekibin onayıyla 25 Aralık'ta jlcpcb.com'a, baskı dosyaları jlc3dp.com'a yüklendi; sepete eklenmedi. **26 Aralık'ta hepsi değişti: siteye yüklü olanlar eskidir, bu klasördekiler yeniden yüklenir.** Dosyalar bilgisayarda denetlendi: [icindekiler.json](icindekiler.json). Siparişi ekip verir.

## Dosyalar

| Dosya | Kime | Ne |
|---|---|---|
| `kart-gerber.zip` | Kart üreticisi | İki kartın birlikte durduğu 70 × 70 mm panel: Gerber ve delik dosyaları |
| `parca-listesi.csv` | Dizgi | Parça, yerleri, LCSC numarası |
| `parca-konumlari.csv` | Dizgi | Her parçanın yeri ve dönüşü |
| `baski-stl.zip` | 3B baskı | Kasa, kalıp, istasyon |
| `kesim.dxf` | Kendimiz | Kâğıda 1:1 basılıp kesilecek pencere, zar ve bakır şerit |

## Kart: seçilecekler

| Ayar | Değer |
|---|---|
| Katman / kalınlık | 4 / **0,8 mm** (JLC04081H-7628) |
| Yüzey | **Altın kaplama (ENIG)**; kurşunlu kalay seçilmez |
| Panel | "Panel by customer", 70 × 70 mm, içinde 2 ayrı tasarım |
| Adet | 5 panel. Beşi de dizilirse saat başına bedel en düşük |
| Dizgi | **Standard**, yalnız üst yüz |
| Şablon (macun kalıbı) | En çok **0,10 mm** kalın. U11 (oran 0,625) ve U4 (0,634) için **0,08 mm ya da nikel kalıp** istenir; ayrıntı [aşağıda](#macun-kalıbı) |
| Röntgen | U1, U2, U3, U4, U7, U9, U11, U20, FL1, MK1: altı görünmeyen lehimler. **U7'ye özellikle bakılır:** pedinin en az açık kalanı odur |
| Empedans denetimi | Yok |
| Geçiş kaplaması (via covering) | **Tented** (maskeyle örtülü). "Plugged" seçilmez: pedin içindeki geçişi mürekkeple doldurmuyorlar. Ayrıntı: [aşağıda](#isı-pedlerindeki-geçişler) |
| Üretim dosyasını onaylama (confirm production file) | **Evet**: fabrikanın düzenlediği dosyada maske kapaklarına bakılır |
| Elle lehimlenecekler | Alt yüzdeki MAX-M10S alıcısı (U10), C13 (22 µF, 6,3 V), pile yapışan 10k NTC (ERTJ0ER103H, iki ince telle) ve teller; dizgi listesinde yoktur, ayrıca alınır |
| Boş kalacak yerler | **TH1**, R31–R34, C56: fabrika sorarsa "takılmayacak" denir |

## Isı pedlerindeki geçişler

U1, U2 ve U7'nin altındaki pedde 13 + 3 + 3 açık geçiş var. Açık kalırsa lehimi emerler (hesap: U2'de pasta 0,09 mm³ lehim bırakır, üç deliğe 0,17 mm³ sığar).

- **Yapılan:** her geçişin üstüne Ø0,5 mm lehim maskesi kapağı çizildi (delik 0,3 mm). TI bunu öneriyor: kapak parça yüzünde, delikten en az 0,1 mm geniş ([SLUA271C §3.4.1](https://www.ti.com/lit/pdf/slua271), [SLMA002H](https://www.ti.com/lit/pdf/slma002)). Pedin açık kalan alanı: U1 %83, U2 %79, U7 %61.
- **Yapılmayan:** dolgulu ve kaplamalı geçiş (IPC-4761 Tip VII; standart, ped içindeki geçiş için bunu önerir). JLCPCB'de epoksi dolgulu olan [2 ve 4 katmanlı kartta 24 Aralık 2026'dan beri kapalı](https://jlcpcb.com/news/poxy-filled-capped-service-suspension-2026); bakır macunlu olan açık, ama 25 Aralık'ta +332,17 $ gösterdi. Seçilirse maske kapakları kalabilir, zararı yoktur.
- **Siparişe yazılacak not:** "The round solder-mask islands on the exposed pads of U1, U2 and U7 are intentional (they cap the thermal vias). Please keep them. Tented vias, do not remove."
- **Satıcıya sorulacak:** pedin içindeki 0,5 mm'lik maske adacıklarını basabiliyorlar mı? Sayfalarında bu yazmıyor. "Hayır" derlerse bakır macunlu dolgu ya da röntgende boşluk denetimi seçilir.

## Macun kalıbı

TI, açıklık/duvar oranı 0,66'nın altındaysa lazerle kesilen çelik yerine **nikel kalıp** istiyor; nikel 0,57'ye kadar basıyor ([SLUA271C](https://www.ti.com/lit/pdf/slua271)). 0,10 mm kalıpta U11 0,625, U4 0,634 (sınırın altında), FL1 0,673 (sınırda). 0,08 mm kalıpta üçü de 0,78'in üstüne çıkar.

**Satıcıya sorulacak:** dizgide 0,08 mm ya da nikel kalıp seçilebiliyor mu? JLCPCB'nin [kalıp sayfası](https://jlcpcb.com/capabilities/pcb-stencil-manufacturing) yalnız çelik yazıyor; 0,08 mm ek ücretli, nano kaplama var. Dizgi siparişindeki kalıp için bir şey yazmıyor. "Hayır" derlerse 0,10 mm kalır, U4 ve U11'in lehimine röntgende tek tek bakılır.

## Baskı: seçilecekler

| Dosya | Malzeme | Adet (beş saat için) |
|---|---|---|
| `ust-kabuk`, `arka-kapak` | Ölçü denemesi: 9600 reçine (beyaz). Takılacak saat: **JLC Black** reçine; dış yüzde destek izi istenmez | 6 (biri su deneyi) |
| `kalip-ust`, `kalip-alt` | Herhangi bir SLA reçine, düzgün yüzey. Dökülecek silikon: kalaylı (RTV-2), yalnız **Shore A 40** (38–42) | 1 |
| `istasyon-taban`, `istasyon-yuva` | SLA ya da PETG | saat başına 1 |

**Fiyat (jlc3dp.com, 25 Aralık 2026; gümrük ve KDV hariç, sipariş verilmedi):**

| Sipariş | Parçalar | Kargo (20–28 iş günü) |
|---|---|---|
| Ölçü denemesi: her parçadan bir, beyaz | **2,96 $** | 12,25 $ |
| Beş saat, hepsi beyaz | 13,15 $ | 19,63 $ |
| Beş saat, kabuklar JLC Black | **24,01 $** | 19,63 $ (beyaz takımın ağırlığıyla) |

- **Güneş:** satıcı, baktığımız beş reçine (9600, Black, JLC Black, Imagine Black, 8228) için "dış ortam ve güneş için uygun değil" (beyazda: "kapalı alanda kullanın, sararır") diyor. Takılacak kasanın dışı UV'ye dayanıklı mat vernik ya da boya ister; pencerelere, tuşlara ve yapıştırılacak kenarlara sürülmemeli. Güneş notu olmayan seçenek PA12 naylondur (üst kabuk 2,83 $), ama yüzü pürüzlü, ölçü payı ±0,3 mm; yapışması ve su tutması denenmedi.
- **Site üst kabukta "Thin walls detected" uyarısı verir.** En ince duvar 0,8 mm'dir (kamera çerçevesi, tuşların üstü), sitenin alt sınırı da budur. Şu üç yer bilerek daha incedir: vida deliklerinin dibi 0,5 mm, şarj yarığının altı 0,6 mm, nabız kartının çukuru 0,6 mm. İlk ikisi kaldırılmış bir deneme dosyasında da uyarı sürdü. Sipariş için risk kutusunu ekip işaretler; bu yüzden önce ölçü denemesi.
- Sitede yüklü `ust-kabuk.stl`, `ust-kabuk-2.stl`, `deneme-ince.stl` ve iki kalıp **kullanılmaz**: DUR tuşu ve kapak 26 Aralık'ta değişti. Fiyatlar eski dosyalarla okundu; ölçüler neredeyse aynıdır.

## Sipariş vermeden önce

1. **Kasayı önce bastırın.** Ucuzdur ve yanlışı gösterir. Kart yerine 0,8 mm karton kesip parçaları içine dizin.
2. **Kamera modülünü alın** (OV5640, otomatik odak, 24 uç, **21 mm kablo**). Uygun ilan: [WN-OV5640-VD V3, 10 $](https://weinan8888.en.made-in-china.com/product/triRYzEgIPhd/China-5MP-1-4-0-Inch-Ov5640-Autofocus-24pin-Dvp-Camera-Module.html). Önce satıcıdan ölçülü çizim isteyin: baş 8,5–8,8 mm, yükseklik en çok 5,3 mm olmalı. 1. ucun yerini kâğıt maketle, 15–23 ve 15–24 arasını ölçü aletiyle denetleyin. R31–R34 fabrikadan boş gelir; ölçülen aileye göre yalnız bir çifti takılır.
3. Sipariş günü önizlemede şu parçaların **dönüşüne ve yerine** yeniden bakın; pembe nokta (1. uç) karttaki beyaz işaretle aynı köşede olmalı. 25 Aralık'ta jlcpcb.com önizlemesinde U4, U5, U7, U8, U11, U21, Q1, Q2, Q3 dönük, U1 ve J4 kayık çıktı; `parca-konumlari.csv` düzeltilip yeniden yüklendi ve hepsi yerine oturdu. Düzeltme **jlcpcb.com'un** çizimlerine göredir, başka dizgicide farklı olabilir:
   - U1, U2, U3, U4, U5, U6, U7, U8, U9, U11, U20, U21
   - Q1, Q2, Q3, D1, D2, FL1, MK1, J4, J8
   - **D1 ters takılırsa 5 V girişi kısa devre olur.** Önizlemede "−" işareti beyaz çizginin kapalı kenarında, yani solda olmalı; 25 Aralık'ta öyleydi.
4. Üreticiye sorun: karttan taşan işlemci anteni, ray ücreti. Kenar kuralı panelde karşılanıyor: [koşullar](https://jlcpcb.com/help/article/Terms-and-Conditions-of-JLCPCB-Assembly-Service) en az 2,5 mm istiyor, panelin dış kenarına en yakın lehim yeri 8 mm. [Ray ve işaret kuralları](https://jlcpcb.com/help/article/how-to-add-edge-rails-fiducials-for-pcb-assembly-order) da tutuyor: ray 5 mm (en az 5), işaret kenara 3,85 mm (en az 3,35). Siparişte "Edge Rails: Added by Customer" seçilir.
5. Fiyat (jlcpcb.com, 25 Aralık 2026, 5 dizili kart): kart 61,84 $ + dizgi 298,78 $ = **360,62 $**; 47 parça çeşidinin hepsi stokta. Bugünkü listede TH1 yok, 46 çeşit var; yeni fiyat okunmadı. Kargo, gümrük ve KDV hariçtir. Doğrudan siparişte 30 avro üstü gönderi tam gümrük beyannamesi ister, bedeli okunmadı; bu yüzden bizim hesabımız Türkiye'deki satıcı yoludur: ≈33.100 TL (26.400–34.500), satıcının payı tahmin.
6. Kartları panelden **bükmeden**, köprüleri yan keskiyle keserek ayırın: nabız kartında kondansatörler köprüye 0,6 mm uzakta, bükülürse çatlayabilir.
7. Kart gelince pil takmadan önce [tel tablosundaki](../README.md#tel-tablosu) J9–J20 denetimini yapın. J9'un eksi pedi ve pilin üç ucu (J2) köşeli çerçeve içindedir ([resim](../resim/tel-pedleri.png)).
8. **Isı ölçeri alın:** 10k NTC, B25/50 4250–4300 K. Bu değerle şarj ≈45 °C'de (41–50) ve ≈5 °C'de (2–7) durur. Hazır telli olanını bu değerde bulamadık; küçük parçaya tel lehimlenir ([takma sırası](../README.md#kasa), 2. adım). Stoklar LCSC'de 26 Aralık'ta okundu:

   | Parça | B25/50 | Stok | Fiyat |
   |---|---|---|---|
   | **Panasonic ERTJ0ER103H** (1 × 0,5 mm, [C236281](https://www.lcsc.com/product-detail/C236281.html)) | 4250 K | 7.730 | 10 adet 0,58 $ |
   | Yedek: Panasonic ERTJ1VR103H (1,6 × 0,8 mm, lehimi kolay, [C178743](https://www.lcsc.com/product-detail/C178743.html)) | 4250 K | 10 (en az 10 alınır) | 10 adet 0,74 $ |
   | Telli Murata NXFS15XV103FEAB025 ([C3975066](https://www.lcsc.com/product-detail/C3975066.html)): yalnız pilin belgesi 52 °C'ye kadar şarja izin veriyorsa | 3936 K: 47 °C (43–52) | 1 | 0,70 $ |
9. **Pili belgesiyle alın.** Belge 45 °C'ye kadar şarja ve 0 °C'den başlayarak en az 0,5C'ye (225 mA) izin vermeli. İkincisi yoksa (Jauch LP503030JU 0–15 °C'de en çok 90 mA diyor, kart 189 mA verir) **saat 15 °C'nin altında şarj edilmez**. Bugünkü aday [Sertec 503030](https://www.pilpaketi.com/sertec-503030): satıcı sayfasında akım ve sıcaklık sınırı yok, belgesini almadan önce isteyin. Koruma kartıyla boyu en çok 31, eni 30 mm olmalı; teller 30 mm'lik kenardan çıkmalı.

Yenilemek: `v14_release.py` (KiCad ister). Denetlemek: `v14_release.py --check`.
