# Ortak yerleşim ve koşullu küçük LNA kontrol çipi

Güncel gövde hedefi **47 × 41 × 9,85 mm**, kordon ve toka dahil ağırlık hedefi **≤60 g**. Bu aşamada tasarım tamamlanmadı. [Yeni 238 parçalı KiCad adayı](dtq-full-candidate/rehber-v11-dtq-candidate.kicad_pro), [şema](dtq-full-candidate/rehber-v11-dtq-candidate.kicad_sch), [koşullu BOM](dtq-full-candidate/BOM-CONDITIONAL.csv).

U909, tek kullanılan LNA kontrol kanalı için TXU0101DTQR adayıyla değiştirildi. Önceki 237 parçanın konumları, pad geometrisi ve ağları korunur. Yeni şema/PCB **238 parça / 769 bağlı pin–ağ / ERC 0 / DRC 286 / 499 açık** aldı. Eski kullanılmayan ikinci kanalın topraklı girişi kaldırıldığı için bağlı pin sayısı bir azalır. **88 doğrulanmış konum korunur, 150 parça hâlâ taslaktır.** Eski TXU0102'li 238/770 aday ve gerçek ESP32/Nordic/Android ikilileri korunur; firmware pinleri veya UART'ın ayrı açma-kapama hatları değiştirilmedi. Bu yeni aday üretim için seçilmiş değildir.

U909'un avlu/strok/2 µm dış pay rezervi **5,198616 → 2,881116 mm²**. **2,3175 mm² yalnız yerel avlu farkıdır**; tam kartta kazanılmış boş alan, ağırlık ya da pil ömrü kazancı değildir. Sekiz yüz/dönüş seçeneğinin 48 gerçek bakır ped kutusu ve 16 besleme ankrajı native KiCad ile kontrol edildi. Modelde yalnız U909 geometrisi ve iki besleme pininin numara/konumları değişir; diğer 182 girdi, kamera/FPC, pil, kenar, boşluk ve bütün elektriksel yakınlık bütçeleri aynı kalır. [Model farkı](dtq-model-check.json), [tam devre pin kontrolü](dtq-integration-check.json).

## Gerçek bypass ve güç yolları

[Üç parçalı ön yüz kartı](dtq-bypass/dtq-bypass-front.kicad_pro), [arka yüz kartı](dtq-bypass/dtq-bypass-back.kicad_pro), [görünüş](dtq-bypass/front-preview.png), [bağımsız native denetim](dtq-bypass/native-check.json).

Her kartta U909, C921, C922 ve beş 0,25/0,1 mm dış–komşu katman lazer mikrovia vardır. Ön yüzde F.Cu–In1, arka yüzde In4–B.Cu kullanılır. Gerçek bakır/dolgu grafiğinde GND'nin üç, NRF_GPIO_3V3'ün üç, LNA_1V8'in iki pedi kendi ortak ağına ulaşır: **sekiz gerçek güç/toprak pad yolu**. İki native besleme ankrajı da değişmeyen 1,498 mm sınırını sağlar: **0,955 ve 1,355 mm**. Her iki kart **DRC 0 / açık 0** aldı. A/B sinyal pedleri dış devre arayüzüdür; tam karta ait giriş/çıkış yolları burada yoktur.

**Koşullu üretim kuralı:** orta üçgen pedlere bağlı yalnız iki kısa yatay iz için pedle aralık en az **0,1 mm**. Bu, mevcut DTQ iç ped–ped bakır kuralıyla aynı minimumdur. Diğer izler **0,2 mm**, delik–bakır aralığı **0,25 mm** olarak korunur; mikrovia halkası 0,075 mm koşuludur. Via konumları delik aralığını sağlamak için taşındı. Kural kaldırıldığında iki gerçek ihlal, iz 25 µm yaklaştırıldığında 0,1 mm kuralı ihlali, via eski yakın konuma taşındığında delik aralığı ihlali oluşur. Üç olumsuz native örnek reddedildi. Kurallar ihlalleri gizleyen genel bir gevşetme değildir; iki iz için ek bir **100 µm bakır üretim koşulu**dur. Üretici kabulü yoktur.

0,6 mm HDI yığını, dış dielektrik/laser süreci, doldurma-düzleme, lehim maskesi/pasta ve montaj kabulü açık. DTQ bakırı önceki kayıtta maskenin 0,05 mm dış payından türetilmiş öneridir; kesik mavi üretici çiziminin birebir kopyası değildir. **Bu güç hücresi tüm kartın konumlarına/yollarına veya tam modelin kaçış rezervlerine uygulanmadı.** Yerel avlu farkını tüm devre sığma kanıtı olarak kullanmayın.

## Ortak yerleşim sonuçları

| Model / koşul | Sonuç |
|---|---|
| Eski devrede zorunlu 88 girdi / 141 parça, bütün konumlar serbest | UNKNOWN / 180 s |
| Aynı modelde 12 doğrulanmış yerel düzeni birlikte öteleyen sınırlı dal | UNKNOWN / 120 s |
| Yeni DTQ devresi, eski 88 parça sabit, zorunlu model | INFEASIBLE / 4,42 s |
| Yeni DTQ devresi, bütün 183 girdi / 236 hareketli parça serbest | UNKNOWN / 180 s |

İki ürün parçası ayrıca sabit rezervle temsil edilir. `INFEASIBLE` yalnız o sabit 88 konumu koruma koşulunu reddeder; genel mimarinin sığmazlığı değildir. `UNKNOWN` süre içinde geçerli çözüm veya olanaksızlık kanıtı bulunmadığı anlamındadır. Yerel düzen dalı seçenek/yakın konumları ek olarak sınırlar; bütün serbest modelle karıştırılmamalıdır. Sayısal yeni yerleşim bulunmadı ve mevcut konumlara uygulanmadı. [Arama kayıtları](reports/).

## Elektriksel seçim kapıları

[Koşullu hesap](dtq-electrical-gates.json): aynı LNA beslemesine bağlı çıkışın VOH/VOL koşulları, toplam çıkış yükü en fazla 100 µA olduğunda 0,2 V açma/kapatma payı verir. 100 kΩ / %1 R917 yaklaşık 18,889 µA bütçe tüketir; kalan 81,111 µA **LNA giriş akımının doğrulandığı anlamına gelmez**. SKY65943-11 VEN azami giriş akımı veri sayfasında bulunmadı. Giriş eşikleri, toplam COEX kapasitesi, gerçek ray düşümleri/rampaları, açılış/kapanış ve üretim kabulü hâlâ açık. RF tabloları tam sıcaklık performans onayı değildir.

Kaynaklar: [TI TXU0101](https://www.ti.com/product/TXU0101), [veri sayfası / SCES940A](../nrf9151-ground-capacity/sources/txu0101.pdf), [DTQ kaynak geometrisi ve sınırlar](../nrf9151-ground-capacity/dtq-reference/reference-check.json), [Skyworks 204404H veri sayfası](https://www.skyworksinc.com/-/media/SkyWorks/Documents/Products/2801-2900/SKY65943-11_204404H.pdf). TI elektrik tablosunun 7. sayfası ayrıca görsel olarak kontrol edildi.

Tam yerleşim/yollar, kamera/FPC ve anten eşleşmesi, gerçek ≤60 g, uzun pil ömrü, Türkiye eSIM/IMEI/şebeke kabulü ve fiziksel test açık. Genel hedef tamamlanmadı.
