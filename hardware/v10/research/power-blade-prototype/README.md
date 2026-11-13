# Besleme kartı prototipi — elektrik denetimi geçti, mekanik yerleşimler reddedildi

[9 referanslı KiCad elektrik prototipi](card/rehber-power-blade.kicad_pro) · [çakışma çizimi](preview/power-blade-review.png) · [native denetim](native-check.json) · [mekanik denetim](mechanical-check.json)

**Bu kart ana sisteme benimsenmedi. Ana kart üzerindeki sekiz kaynak parça ve mevcut bakır değiştirilmedi.** Varsayılan ana inceleme v41; önceki v42 yalnız üç SIM direncinin yerleşim adayıdır. Bu prototip sistemdeki referans sayısına eklenmez ve eski ana kartın kopuk bağlantılarını gidermiş sayılmaz.

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm, kordon/toka dahil en fazla 60 g. Tam sığma, ağırlık, denge, pil süresi, sıkışma kuvveti, dayanıklılık ve gerçek sağlık/iletişim işlevleri doğrulanmadı. Numune yok.

## Elektrik kapsamı

Mevcut U3, R11, R12, C13, C14, C17, C18, C902 korunarak ayrı 12 × 6,2 × 0,4 mm / dört katmanlı KiCad prototipi kuruldu. 22 orijinal pad kimliği, değer, alan, ayak izi ve pin–ağ işlevleri korundu. Yeni J2102 on iki bare lap kontağı ekler; toplam dokuz referans/34 pad vardır. Yeni kartta PRE_3V8, NRF_MAIN_3V8, NRF_MAIN_REQ, NRF_MAIN_PG, NRF_MAIN_CT, NRF_MAIN_QOD ve GND olmak üzere yedi ağ bağlıdır.

Native ERC **0**, DRC **0**, şema–PCB eşleşme hatası **0**, çizilmemiş **0**. Bağımsız pad/iz/via ve dolgu bileşeni grafiği yedi ağın tamamını tek bağlı grup olarak bulur. Mevcut kurallar ve net sınıfları gevşetilmedi; yalnız proje dosya adı metaverisi farklıdır. Güç izleri 0,25 mm, kontrol izleri 0,15 mm; port kaçışları yerel olarak 0,3 mm kullanır. Bunlar akım/ısı veya LTE geçici yük onayı değildir.

U3.4 GND dönüşü 0,5/0,3 mm delikli via ile alt düzlemlere bağlanır. Bunun yerine yalnız F–In1 lazer via kullanılıp dolgular yenilendiğinde GND grubu ayrılır; negatif kontrol kopmayı yakalar. **Bu delikli via U3 GND pasta arazisiyle örtüşür; dolgu/kapama ve lehim süreci onaysızdır.** Diğer lazer vialar 0,3/0,1 mm, geçiş viaları 0,5/0,3 mm. HDI yığını, toprak dönüşü/EMI, bakır kalınlığı, termal davranış, statik güç flex’i ve lap lehimi üreticiyle doğrulanmadı.

J2102 pinleri: 1–2 PRE_3V8, 3–4 GND, 5–6 NRF_MAIN_3V8, 7–8 GND, 9 NRF_MAIN_REQ, 10 GND, 11 NRF_MAIN_PG, 12 GND. **Ana kart karşı portu veya güç flex’i yapılmadı.**

## Mekanik kapılar

| Aday | Sonuç |
|---|---|
| 14,8 mm enine kart, servo ile kamera arası | Kavrama/Hall hareket rezerviyle **22,131 mm³** kesişim; reddedildi. |
| 12 mm yan kart, batarya ile ana kart arası | Korunan kasayla **14,128 mm³**; koruyucu/coil/rijit montaj birleşik sorgusunda beş pilot açıda **0,139–0,169 mm³**; reddedildi. |
| 12 × 7,8 mm boş çentikli kontur | Korunan menteşe ayağıyla **7,208 mm³** kesişim; reddedildi. Bu boş konturda devre/parça yoktur. |

Kamera rijit kutularının yan karta X ayrımı 0,25 mm olması, bütün mekanizmanın sığdığına kanıt olmadı: kasa muhafazası ve koruyucu bu kutuların dışına taşar. Bu nedenle bütün retained-case/clutch/Hall/guard/coil sorguları ayrı tutuldu. Beş pilot guard/coil pozu sürekli veya fiziksel güvenlik kanıtı değildir. MCU/ana kartın eski kamera çakışmaları sürer.

`mechanical/v41-power-blade` ilk iki adayın, `mechanical/v42-collar-power-contour` üçüncü adayın native geometriye dayalı kaynaklarını içerir. Mekanik betikler uygunluk kapısını geçemedikleri için **beklenen şekilde sıfırdan farklı sonuçla durur**; bu başarısızlık paket içinde korunur. Kesit/holder, tutma kuvveti, malzeme yorulması, bilek ergonomisi ve montaj toleransı onaylanmadı. Kasa, muhafaza veya koruyucu yer açmak için kesilmedi; 1,35 mm eski yükseklik ekranları düşürülmedi.

## Sonraki aday

Ayrı bir kart için bu boşlukları kullanmak yerine mevcut dik eSIM kartı ile besleme devresinin **tek 16 × 6 mm kartta**, iki yüzlü bare portlarla birleştirilmesi araştırılacak. Bu yalnız sıradaki öneridir: 15 orijinal parçanın ortak yerleşimi/yolları henüz yapılmadı; sığma iddiası yoktur. Amaç ikinci bir büyük kart ve yeni mekanik çatışma eklemeden ana karttaki kamera hareket alanını boşaltmak. MFF2, güç/return, port yönleri, statik flex, iki komşu bypassın gerçek yüksekliği ve ön tutucu yeniden doğrulanmalıdır.

`height-research.json` yalnız üç üretici kaynağından yükseklik bilgisi kaydeder: mevcut TPS22992RXP için 0,8 mm maksimum paket; C13/C18 için iki TDK 25 V alternatifi 0,55 mm maksimum gövde. Lehim yükselmesi ayrı varsayımdır; alternatifler BOM’a işlenmedi ve bu çalışmadaki 1,35 mm rezervler değiştirilmedi. Diğer beş parça, land paternleri, DC bias/ESR ve gerçek güç/ısıl davranış açık.

Hiçbir yerel ERC/DRC sonucu çalışan cihaz, güvenli kapak, ≤60 g, gerçek nabız/SpO₂ veya Türkiye eSIM/IMEI kabulü anlamına gelmez. Hedef aktiftir.
