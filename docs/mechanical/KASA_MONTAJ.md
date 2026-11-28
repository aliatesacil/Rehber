# Kasa montaj ayrıntıları — v0.5.1

2 Ekim 2026. Kullanıcı henüz fiziksel numune üretemediğini belirtti. Aşağıdaki ölçüler tasarım girdisidir; su/toz testi, cilt uyumluluğu veya üretim kabul raporu değildir. Ana elektronik v0.5 ile aynıdır.

## Basınç membranı ve montaj araçları

Prototip adayı **GORE PE30509**: dış çap 9,4 mm, aktif iç çap 5 mm, nominal kalınlık 0,27 mm. Kapak içinden yerleşir. Üretici koruma derecesinin kasa tasarımına ve parça boyutuna bağlı olduğunu belirtir. Ayrıca bu serinin kullanımını endüstriyel uygulamalarla sınırlar ve tıbbi cihaz imalatını kapsam dışı bırakır. Bilekliğin amaçlanan kullanımının üretici tarafından kabulü veya uygun başka bir membran seçilmeden **nihai parça onayı verilmez**. [Üretici ürün ve ölçü tablosu](https://www.gore.com/products/pressure-vents-portable-electronics).

| Arayüz | CAD ölçüsü |
|---|---|
| Delik merkezi | X=46, Y=78 mm |
| Kasa deliği | Ø3 mm |
| İç hedef çemberi | İç Ø10,9 / dış Ø12,1; yükseklik 0,6 mm |
| Düz montaj alanı | 12,1 × 12,1 mm zarf |
| Yerleştirme hedefi | Merkez kaçıklığı en fazla 0,2 mm; optik ölçümle doğrulanmalı |
| Yumuşak baskı ucu | Dış Ø8,8; aktif alan boşluğu Ø5,8; yükseklik 6 mm |

Hedef çemberi tek başına 0,2 mm doğruluk sağlamaz. Membran dış çapıyla arasındaki nominal radyal boşluk 0,75 mm'dir. Baskı ucunun membrana göre de en fazla 0,2 mm kaçık olduğu varsayılırsa aktif alana kalan nominal pay 0,2 mm, dış kenara pay 0,1 mm olur. Üreticinin parça toleransları ve alınan numune ölçülmeden bu paylar seri üretim toleransı sayılmaz.

[Montaj araçları OpenSCAD](../../mechanical/v05/vent_tools.scad) ve [STL dosyaları](../../mechanical/v05/tooling): aynı kapak kalınlığında 30 × 30 × 5 mm yüzey numunesi, halka biçimli baskı ucu ve hedef çemberi için geçme mastarı. Numune sızdırmaz bir basınç kabı değildir; bağımsız bir test düzeneğine bağlanmalıdır. Mastar yalnız çember geçmesini kontrol eder, membranı ortalamaz ve membrana bastırılmaz.

Baskı ucunun temas eden kısmı **70 Shore A elastomer** olmalı; rijit baskı reçinesiyle membrana basılmaz. Düz yüzey temiz ve kuru olmalı, aktif alana temas edilmemeli, yanlış yerleştirilmiş membran yeniden kullanılmamalıdır. Üretici denemeden önce 24 saat bekleme önerir. Belgedeki küçük bir membrana ait kuvvet/süre örneği bu parçaya kopyalanmadı; PE30509 için ikisi de süreç denemesiyle belirlenmeli. [GORE montaj kılavuzu](https://www.gore.com/resources/installation-guide-install-and-handling-gore-portable-electronic-vents).

## Ses açıklığı

Mevcut kapakta 12 × 4 mm ses deliği, 20 × 12 mm GAW348 akustik membran rezervi korunur. Kesim ve yapıştırıcının kesin sipariş kodu henüz doğrulanmadı.

Alternatif olarak **PUI AS01508MS-SP15-WP-R** incelendi: 15 × 11 × 2,5 mm, 8 Ω, 0,7 W; ön yüzü IP67 olarak tanımlanır. Ön yüz özelliği hoparlör-kasa birleşimini kendiliğinden kapatmaz. Kenar montajı/contası ve amfinin çıkış gücü ayrıca çözülmelidir; bu nedenle doğrudan mevcut hoparlörün yerine onaylanmadı. [Ürün](https://puiaudio.com/product/speakers-and-receivers/as01508ms-sp15-wp-r) · [Üretici çizimi, sayfa 4](https://api.puiaudio.com/filename/AS01508MS-SP15-WP-R.pdf).

## Kordon ve kapama kararı

İlk oturuş numunesinde **iki takım BARTON Elite Silicone 24 mm standart boy** kullanılacak; kutudaki daha kısa kuyrukla başlanacak. Kendi metal tokası ve kilitli sabitleme halkası korunur. Üretici 24 mm bağlantının tokada 22 mm'ye daraldığını ve kasa geometrisinin bilek uyumunu etkilediğini belirtir. CAD'deki düz kordon ve toka, BARTON'un ölçülmüş modeli değildir; özel kordon çizimi kalıp başlangıcı olarak kalır. [BARTON tasarım ayrıntıları](https://www.bartonwatchbands.com/en-ca/pages/design-features-elite-silicone-quick-release).

Mevcut kulak açıklığı 24,2 mm ve uç delikleri Ø1,1 mm'dir. Satın alınan yaylı pimin gövde/uç çapları, serbest-sıkışmış uzunluğu ve kilitlenme derinliği ölçülmeden uyum kabul edilmez. Pim takılıyken kordon yanal sıkışmamalı; uçlar iki kulakta da kilitlenmeli. Tokayı veya pimi baskı reçinesiyle taklit ederek dayanıklı saymak doğru değildir.

Hazır kordonların tahriş testi belgesi doğrulanmadı. Özel kordon/altlık için SILPURAN 6000/40 A/B adayı korunur; üreticinin seçili biyolojik testleri bitmiş renkli kordonun tahriş etmediğini kanıtlamaz. [Malzeme ve diğer kordon adayları](KASA_KORDON.md). Numune için pigment, kür, son kür, temizleme ve parti bilgileri kaydedilmeli; cilt uyumluluğu değerlendirmesi bitmiş parçaya ait olmalıdır.

## Henüz kanıtlanamayan sonuçlar

Gerçek kasa ve kordon olmadan conta baskısı, membran yapışması, kapak eğilmesi, pim dayanımı, bilekte basınç ve cilt tepkisi doğrulanamaz. Bu nedenle su/toz dayanımı ve tahriş etmeme hedefleri açık kalır. Numune üretme imkânı bulunmadığı bilgisi kaydedildi; herhangi bir numune testi yapılmış gibi işaretlenmedi. [Hedefin kanıt durumu](../../release/v05/reports/goal-audit.json).
