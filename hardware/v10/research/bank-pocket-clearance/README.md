# v35 — kapasitör cep payı ve C902 besleme bağlantısı

28 Ekim 2026. **KiCad inceleme adayı; üretime hazır değildir.** [Proje](rehber-v35-bank-clearance.kicad_pro), [PCB](rehber-v35-bank-clearance.kicad_pcb), [şema](rehber-v35-bank-clearance.kicad_sch).

Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve tokayla toplam hedef 60 g. Bu hedeflerin tamamı henüz doğrulanmadı. Firmware değişmedi.

## Düzeltilen iki sorun

v34'te C902.1, eski v33 filtre izinin pedle teması kaldırılınca NRF_MAIN_3V8 besleme grubundan ayrılmıştı. Önceki 14 seçili sinyal kontrolü C902'yi kapsamıyordu. Yeni **2,849 mm açık bağlantı** C902.1'i C17.1'e bağlar. Çizilmemiş bağlantı sayısı 730'dan **729**'a döndü.

Yeni [bağlantı grubu denetimi](connectivity-audit.json), v33→v34 kaybının C902.1 olduğunu yeniden üretir. Ardından v33→v35 için 1462, v34→v35 için 1466 ortak pad UUID'sinin bağlı bileşenlerini karşılaştırır. Kullanılan grafikte önceki ortak pad grupları bölünmez; v34'te ayrı kalan C902 grubu tekrar birleşir. Yöntem gerçek pad/iz/via komşuluğunu ve dolu GND bakır bileşenlerini kullanır. Via içermeyen doğrudan SMD–düzlem temasları bağımsız modellenmedi; bu bir CAD bağlantı denetimidir, elektriksel/empedans ölçümü değildir.

Arka yüzdeki **C903, C934 ve C935 +0,10 mm X** kaydırıldı. Merkezler artık [25,545; 11,30], [25,545; 13,30], [25,545; 15,30] mm. Diğer parça konumları v34 ile aynıdır. RF modülü [32,40; 11,50], ferrit [25,18; 7,40], C904 [24,60; 9,75] mm konumunu korur.

## Cep payı ile courtyard aralığı farklıdır

Önceki kapasitörler için kullanılan Murata GRM158R61A226ME15D referansının üst gövde boyutları 1,2 × 0,7 × 0,8 mm'dir. Değerler ve MPN değişmedi; üç adet 22 µF/10 V adayının toplam nominal kapasitesi 66 µF. Etkin kapasite ve besleme uygunluğu henüz doğrulanmadı. [Önceki üretici/varsayım kaydı](../parallel-bulk-candidate/manufacturer-evidence.json) geçerlidir.

Gerçek native merkez konumlarından hesaplanan X sınırları:

| Kontrol | Hesaplanan değer |
|---|---|
| Kapasitörün sol sınırı: 25,545 − 0,35 − 0,04 | 25,155 mm |
| Cep sol kenarının proje toleransıyla üst sınırı: 25,00 + 0,04 | 25,040 mm |
| Koşullu sol cep payı | **0,115 mm**; v34'te 0,015 mm |
| Kapasitör ile RF gövdesi, iki parçaya ayrı ±0,04 mm proje XY payıyla | **0,325 mm** |
| En küçük standart courtyard aralığı | **0,020 mm**; önceki 0,120 mm |

Courtyard aralığı daraldı; courtyard'lar kesişmiyor. Karar, yalnızca bu aralığa dayanmaz: üst gövde boyutları ve açık proje yerleştirme paylarıyla kasa/RF gövde boşlukları ayrıca kontrol edilir. Önceki 0,10 mm courtyard hedefi bir üretici şartı değildi; bu türevde gerçek gövde/cep hesabı için 0,10 mm proje alt sınırı kullanılır. **±0,04 mm paylar tedarikçi tarafından kabul edilmiş montaj/kasa toleransları değildir.** 0,115 mm üretilebilirlik garantisi sayılmaz. Ferritin gerçek azami yüksekliği hâlâ bilinmiyor.

Kasa cebi ve yapışma flanşı değiştirilmedi. [Hacim raporundaki](geometry-check.json) altı sınırlı sorgu boş: üç kapasitörün kasa, RF, servo, batarya ve sağlık rezervleriyle; ayrıca RF rezervinin kasayla kesişimi. RF rezervi bu sürümde ±0,04 mm proje XY payını içerir. RF kalınlık/montaj rezervi önceki doğrulanmamış modelden gelir. Ferrit, tüm elektronik parçalar, kablo ve tam hareket bu altı sorgunun kapsamına girmez.

## Native doğrulama

[Kontrol raporu](native-check.json), [arka yüz çizimi](preview/B-native-body.png), [üretici ve belirsizlik kaydı](../parallel-bulk-candidate/manufacturer-evidence.json).

- 297 ana kart referansı; sağlık ve kamera kartlarıyla toplam 407. Önceki pin ağları ve kapasitör değerleri/MPN'leri korunur.
- Seçili **15 sinyal bağlantısı ve 10 GND dönüşü** bağlı. Bunlara ek olarak yukarıdaki ortak pad grubu karşılaştırması yapılır.
- ERC 0 hata / 4 devralınan uyarı; şema–PCB eşleşmesi 0 sorun. DRC **159**; v33'e göre yeni tür/nesne ihlal çifti yok.
- **729 çizilmemiş bağlantı** kalır. Bu sayı bitmiş PCB anlamına gelmez.
- Değişen altı parçanın courtyard'ları önerilen mekanik kesimde en az 0,60 mm içeridedir; yeni bakır için kenar payı ayrıca denetlenir. Native Edge.Cuts henüz bu mekanik kesime dönüştürülmedi.

Kaynak ve ZIP'ten üretici betikler, native kontroller, bağlantı grubu karşılaştırması, altı hacim sorgusu ve dört katman çizimi tekrar çalıştırılır. Bu kanıtlar fiziksel numune veya üretici onayı yerine geçmez.

Gerilim altındaki kapasitans/ESR, ferrit MPN ve yüksekliği, kaynak dönüştürücü beslemesi ve geçici yük, kalan yerleşim/yönlendirme, hareketli bağlantı, servo sıkışma güvenliği, dayanıklılık, gerçek kütle/pil süresi ve gerçek HR/SpO₂ ölçümü açık. Hedef tamamlanmadı. Sonraki değişiklikler yeni türevde yapılmalıdır.
