# İşlemci ve 16 kapasitörün gerçek KiCad yerleşimi — v48

[KiCad projesi](host/rehber-v48-core-cluster.kicad_pro) · [F/B çizimi](preview/host-core-cluster.png) · [16 parçalık BOM](core-bom.csv) · [güncel parça konumları](component-placement.json).

Bu adayda U201 ve 16 yerel kapasitör birlikte yerleştirildi. İşlemci **B yüzünde gövde XY 37,5 / 21,3 mm** konumunda. 12 adet 100 nF kapasitör 0201; iki adet 2,2 µF ve iki adet 1 µF kapasitör 0402 paketinde. Gerçek yerel kütüphane ayak izleri, nominal Fab çizimleri, MPN/değer/datasheet alanları hem PCB hem şemada uygulanmış durumda. Sadece hipotez PCB'si yeniden adlandırılmadı.

Seçili 17 footprint/pad için ayrıntılı native DRC **0**, şema eşleşmesi **0**; bütün şemada ERC **0 hata / 4 eski uyarı**. Bütün ana kart **334 DRC / 714 native ratsnest** içeriyor ve tamamlanmış değildir. Mevcut **512 bakır öğesi** aynen kaldı; bu aşama MCU güç yollarını tamamlamadı. Native ratsnest ile pad bağlantı grubu sayıları farklı metriklerdir; önceki 715 sayısına göre değişimden tamamlanmış bir devre sonucu çıkarılmadı.

## Korunan sözleşmeler

284 footprint, 1444 pad UUID/numara/net/fonksiyon/tip sözleşmesi korunur. Diğer 267 footprintin konumu ve alanları değişmedi. MCU'nun 90 bakır ball ve 180 mask/paste açıklığı geometrisi B yüzünde yalnız ötelenir. Bağımsız kontrol, 1021 atanmış netli fiziksel bakır padini UUID ile de izler; kaynak pad gruplarında bölünme bulunmadı. Tekrarlanan pin numaraları veya mask/paste açıklıkları bu UUID kontrolünde birbirine karıştırılmaz. Kurallar, dört katmanlı stack, keepout, zone sınırları ve kart kenarları korunur.

## Parça ve lehim alanı seçimi

| Adet | İşlev / nominal değer | Üretici adayı | Paket |
|---|---|---|---|
| 12 | 100 nF / 16 V / X5R | [TDK C0603X5R1C104K030BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC) | 0201 |
| 2 | 2,2 µF / 10 V / X5R | [TDK C1005X5R1A225K050BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1A225K050BC) | 0402 |
| 2 | 1 µF / 25 V / X5R | [TDK C1005X5R1E105K050BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1E105K050BC) | 0402 |

TDK ürün sayfasındaki ikinci görsel görsel olarak incelendi: **PA iç bakır aralığı, PB pad uzunluğu, PC pad genişliği**. 0201 için PA/PB/PC 0,30 / 0,30 / 0,25 mm; 0402 için 0,40 / 0,40 / 0,50 mm seçildi. Hepsi üreticinin verilen aralıkları içinde ve board ile yerel kütüphane geometrisi bağımsız karşılaştırmada eşleşiyor. 0402 courtyard çizgisi bakır/azami gövdeye 0,15 mm proje montaj payı bırakacak biçimde tanımlandı; bu pay montaj hattı yeterlilik onayı değildir. 0201 courtyard ile aynı yoğun montaj yaklaşımı kullanılır. MPN alanlarında elektriksel ve proses yeterliliğinin beklediği belirtilir.

ST [DS13737 Rev 10](https://www.st.com/resource/en/datasheet/stm32u575qi.pdf) ve [AN5373 güç şemaları](https://www.st.com/content/st_com/en/technical-documents/an5373-getting-started-with-stm32u5-mcu-hardware-development-stmicroelectronics_asset/chunk-002-topic-an5611-power-supply-schemes.html) incelendi. Nominal kapasite/gerilim seçimi, DC bias ve sıcaklık altında etkin kapasite, ESR ve gerçek güç dağıtım döngüsünü tek başına doğrulamaz. Özellikle VDD11 kapasitörleri ve LDO/SMPS yapılandırması için bu doğrulama açık.

## Gerçek yüksekliklerle yeniden yerleşim

İlk native DRC'si sıfır olan 2D aday, Hall rezervasyonuyla **0,3060445 mm³** örtüştüğü için reddedildi; [ilk ret kanıtı](initial-placement-rejection.json). Parça gövdeleri veya mekanik rezervasyonlar küçültülmedi. Yeni hesap Hall sensörü/kapasitör rezervasyonlarını ve sürekli kamera hareketini içeren 0,05 mm aday ızgarasıyla yapıldı. Sabit MCU konumu için bulunan çözüm, küresel optimum ya da diğer konumların imkânsızlığı iddiası değildir.

Azami üretici gövde ölçüleri kullanıldı: 0201 0,63 × 0,33 × 0,33 mm; 0402 1,05 × 0,55 × 0,55 mm. Kapasitörlerde ayrıca her XY yönünde 0,05 mm yerleşim ve Z'de 0,05 mm montaj payı; MCU'da önceki 0,10 mm pay kullanıldı. Bunlar **proje varsayımlarıdır**. B düzlemi 1,96–2,04 mm, F düzlemi 2,26–2,54 mm aralığında tarandı.

Kasa, servo/batarya/sağlık kartı, kavrama/Hall ve birleşik kart/tutucuya karşı **dört OpenSCAD kesişim sorgusu boş**. 17 gövde rezervasyonu, 68 kaynak kamera/taşıyıcı prizminin 0–45° hareketine karşı kontrol edildi. Her 1° aralık için uç dikdörtgenlerin dışbükey zarfı ve analitik köşe yayı sapma sınırı kullanıldı; bu yalnız açı noktalarında örnekleme değildir. YZ'deki konservatif süpürülmüş şekil ile X aralığının mesafesi birlikte hesaplandı. Toplam 52.020 aralık/prizma/parça kontrolünde sertifikalanan en küçük yerel yüzey aralığı **0,224447 mm**.

## Açık işler ve kapsam

Besleme, GND, VDD11, NRST, REQ/PG ve diğer MCU yolları tamamlanmadı. WLCSP iç ball çıkışları için gerçek HDI/via-in-pad prosesi ve katman kaçışı seçilmeli; mevcut yalnız pad çiftleri için olan kural, iz/via üretilebilirliğini doğrulamaz. Datasheet/üretici verileri ve native kontrol olmadan rota kuralları gevşetilmedi.

Alt buck beslemesi, fiziksel SIM/güç flexi, diğer ana kart parçalarının tam yerleşimi ve ana PCB/kamera çakışmaları da açık. Batarya, servo ve kapalı kamera tamamen ana gövdede; hedef 47 × 41 × 9,85 mm, tek asimetrik geniş kordon ve kordon/toka dahil ≤60 g. Yerel 17 parça kontrolü tam ürün sığması veya kütle onayı değildir. Gerçek sıkışma kuvveti, koruyucu/şerit kablo katlanması, dayanım/ömür, ergonomi, pil süresi, HR/SpO₂, OCR, GNSS ve Türkiye operatör/eSIM/IMEI kullanımı doğrulanmadı. Fiziksel test yapılmadı; hedef aktif. Varsayılan v41 inceleme projesi değiştirilmedi.

Güncel konumlar `component-placement.json` ve native PCB'dedir. `component-candidates.json` içindeki pose alanları ilk 2D planın girdileridir. `before-3d-placement` ve `attempts` dosyaları güncel kabul edilmiş yerleşim değildir.
