# 47 × 41 × 9,85 mm için ortak yerleşim incelemesi

Hedef gövde 47 × 41 × 9,85 mm, tek geniş asimetrik kordon ve toka dahil ≤60 g. Bu aşama tam kartı tamamlamaz. [Korunan 238 parçalı KiCad projesi](../nrf9151-compact-complete/full-candidate/rehber-v11-ground-microvia.kicad_pro) hâlâ 88 doğrulanmış konum ve 150 taslak parça içerir: 770 pin–ağ, ERC 0, DRC 286 ve 499 açık bağlantı. Ayrı 88 parçalık alt kart DRC 0 / 220 açık alır. Firmware, APK, kasa ve bu iki kart değiştirilmedi.

## Mevcut 88 konumu koruma engeli

Bütün mevcut konumları sabit tutan, aynı kamera/FPC, pil, kenar, karşı yüz, çakışma, yakınlık ve elektriksel aralık kurallarını kullanan zorunlu 88-girdi / 141-parça alt modeli `INFEASIBLE` aldı. Bütün 183 girdili / 236 hareketli parçalı model de aynı sabit konumlarla `INFEASIBLE`. Kalan iki ürün parçası ayrıca sabit rezervlerle temsil edilir. Sonuç **bu 88 konumun değişmeden genişletilemeyeceğini** gösterir. Bütün mimarilerin ya da bütün serbest konumların olanaksızlığı değildir. Alt kartın yerel DRC başarısı, tam karta genişletilebileceğini garanti etmez.

İkinci kontrol, alan ve simetri yardımcı kısıtları olmadan, tek iş parçacığıyla ve ek enerjik/zaman çizelgesi çıkarımları kapalıyken aynı zorunlu modeli yeniden çözdü: yine `INFEASIBLE` (2,28 s). İlk kontrolde 4,03 s, tam modelde 11,20 s. Bir sonraki yerleşim adımı mevcut parçalardan bazılarını **birlikte taşımaktır**; birer birer ekleme yolu bu sabit konumlarla kapalıdır.

| Arama | Sonuç | Kapsam |
|---|---|---|
| Zorunlu model, mevcut 88 parça sabit | INFEASIBLE | 88 girdi / 141 parça, iki yapılandırmada |
| Tam model, mevcut 88 parça sabit | INFEASIBLE | 183 girdi / 236 hareketli parça + iki rezerv |
| Zorunlu model, 21 / 26 eski girdi serbest | UNKNOWN / 120 / 90 s | Geçerli konum bulunamadı; ikinci aramada radyo çekirdeği ve iki yeni mikrovia grubu da serbest |
| Tam model, 21 eski girdi serbest | UNKNOWN / 120 ve 180 s | İki eşdeğer gösterim |
| Tam model, bütün 183 girdi serbest | UNKNOWN / 240 s | Sabit önceki parça konumu yok |

`UNKNOWN`, süre içinde çözüm ya da olanaksızlık kanıtı bulunmadığı anlamındadır. Çözüm olmayan arama kayıtları PCB'ye uygulanmadı. [Arama kayıtları](reports/), [doğrulama özeti](validation.json).

Kamera, motor, güç ve ses eksik grupları ayrı ayrı yerleşebilir. Sekiz küçük radyo alt grubu da tek tek yerleşebilir; 21 girdili radyo grubu birlikte 10 saniyede sonuç vermedi. Bu ayrı çözümler birbirleriyle çakışabilir. Tam yerleşim olarak birleştirilmedi, yeni doğrulanmış parça sayısına eklenmedi.

## Fiziksel rezervleri koruyan çözücü gösterimi

Üst üste gelmeyen kutuların tam birleşimi, bitişik eşdeğer dikdörtgenler olarak ifade edildi. **512 küçük şekil ve gerçek modelin 1.174 seçeneği**, bütün sınır hücreleri üzerinde aynı örtülen alanı verdi. Seçenek kutuları 2.618'den 2.246'ya indi. Sabit kutu birleşimleri de üç gerçek senaryoda her sınır şeridi üzerinde eşit çıktı. Örneğin 88 parça sabitken ön yüz kutuları 163 → 53, arka yüz 529 → 82. Bu işlem fiziksel alan kazancı, üretim kuralı gevşetmesi veya parça küçültmesi değildir.

Yalnız toplam alan/yüz seçimi gevşetmesi, bütün girdiler serbestken %88,77 en yüksek yüz doluluğunda çözüm verdi. Bu model konumların birbirleriyle çakışmasını ve bütün yakınlık/aralık kurallarını çözmez. Dolayısıyla kalan toplam alanın yeterli görünmesi **sığma kanıtı değildir**. Sabit 88 konumun oluşturduğu boşlukların biçimi de belirleyicidir.

## Küçük tek kanallı kontrol çipi için ayrı KiCad referansı

[TXU0101 DTQ inceleme kartı](dtq-reference/dtq-coex-reference.kicad_pro), [görünüş](dtq-reference/preview.png), [altı pedin ağ eşlemesi ve sınırlar](dtq-reference/reference-check.json). U909'un mevcut tek kullanılan LNA kontrol kanalı için değerlendirilir; ikinci eski kanal kullanılmaz. **Ana şema/BOM/model/firmware değiştirilmedi.** İki UART çipinin ayrı açma-kapama hatları korunur; ortak OE'li tek çipe birleştirilmedi.

TI paket çiziminin 4224056/B, 07/2024 sürümündeki düzensiz maske ve pasta şekilleri PDF vektörlerinden ayrı ayrı izlenmiştir. Bakır şekli kesik mavi çizimden birebir çıkarılmadı: izlenen maske çevresine belirtilen en az 0,05 mm metal payı eklenen **öneri**dir. Eğriler 32 adımla örneklenir. Üretici örneği 0,07 mm pasta şablonu kullanır. Özel footprint altı numaralı bakır ped, altı ayrı maske ve altı ayrı pasta şekli içerir. Pin 1/5 NRF_GPIO_3V3, 2 GND, 3 LNA_EN_IN, 4 LNA_EN_1V8, 6 LNA_1V8.

Ayrı kart **DRC 0 / 1 açık** aldı; iki aynı besleme pedi henüz birbirine bağlanmadı. Yalnız bu çipin kendi pedleri arasında 0,1 mm bakır aralığı kuralı kullanılır; diğer ürün kuralları korunur. DRC sonucu montaj kabulü değildir. Bypass/kaçış yolları, sinyal yükü, güç sıralaması, üretici onayı ve tüm 238 parçalı devre değişikliği açık. **Alan, ağırlık veya pil ömrü kazancı sayılmadı.**

Kaynaklar: [TI TXU0101 ürün sayfası](https://www.ti.com/product/TXU0101), [yerel veri sayfası](sources/txu0101.pdf), [yerel DTQ paket çizimi](sources/dtq0006a.pdf). Dosya SHA256 değerleri referans kaydında korunur. Nordic'in [bileşen yerleşim rehberi](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_054/component_placement.html?contentId=3E8oK~tifrynDUlBCCG3Qw) RF ve gürültü kaynaklarının yerleşiminin önemini açıklar; projedeki sayısal 2/3 mm rezervlerin üretici tarafından tüm ürüne onaylandığı iddia edilmez. Bu aralıklar değiştirilmedi.

Tam yerleşim ve yollar, 0,6 mm HDI yığını/akım/ısı/RF, kamera kablosu, gerçek ≤60 g, pil ömrü ve Türkiye eSIM/IMEI/şebeke doğrulaması hâlâ açık. Fiziksel numune/test yok. Genel hedef tamamlanmadı.
