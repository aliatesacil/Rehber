# Güç kartının ana karta taşınması — entegrasyon adayı

[v45 ana kart KiCad projesi](host/rehber-v45-power-host.kicad_pro) · [bağımsız kontrol](native-check.json) · [port yerleşimi](port-placement-check.json) · [nominal mekanik ekran](mechanical-check.json).

U3, R11, R12, C13, C14, C17, C18 ve C902 ana karttan çıkarıldı. Bu sekiz bileşen, yolları daha önce doğrulanan v44 birleşik eSIM/besleme kartında bulunur. Eski iki kartın toplam 299 referansı, yeni J2101/J2102 port çiftiyle 301 oldu. Önceki 1482 benzersiz pad kimliği ve pin/ağ sözleşmesi iki kart arasında tam bir kez korunur; yalnız iki yeni güç portunun 24 pad'i eklenir. Ana kart 284, birleşik kart 17 referanstır. Sağlık ve hareketli kamera kartları değiştirilmedi.

Yalnız tamamen taşınan CT ve QOD ağlarının eski 33 + 57 = 90 iz/via öğesi kaldırıldı. Bunların ana kartta kalan şematik düğümü yoktur. Diğer **704 eski bakır öğesinin UUID, geometri, genişlik, katman ve ağı aynıdır**. Kalan ana kart pad'lerinin dolu-bakır bağlantı gruplarında kaynakla karşılaştırıldığında bölünme veya birleşme bulunmadı. Yeni port henüz eski ağlara çizilmediği için bu sonuç iki kart arasında fiziksel bağlantı kurulduğu anlamına gelmez.

Yeni J2101 için ilk [25,8; 12,1] mm konumu eski besleme yollarıyla kısa devre yaptı ve reddedildi. Native bakır ve courtyard'ları kullanan 0,05 mm ızgarada 79 aday bulundu; seçilen konum **[27,7; 8,5] mm, F yüzü**. J2101 için native DRC 0; şema eşleşmesi 0. Küresel proje kuralları ve kaynak `.kicad_dru` kuralları değiştirilmedi.

**Ana kartın tamamı kabul edilmedi.** ERC 0 hata / aynı 4 eski uyarı. Doğru yerel kütüphaneler, aynı `.kicad_dru` ve yeniden dolgu ile kaynak DRC 356, yeni ana kart DRC 366. Farkta 7 yeni sarkık iz ve 3 yeni sarkık via uyarısı bulunur; native keepout raporundaki öğe listeleri de değişir. Yeni portun ihlali yoktur. Kaynak dolgu önbelleği karşılaştırma için kullanılmadı. Native ratsnest 724 → 735; DRC'nin açık bağlantı grubu sayısı iki durumda da 499. Bunlar farklı ölçütlerdir ve tamamlanmış routing sonucu değildir.

NRF_MAIN_3V8 üzerindeki yeni PWR_FLAG yalnız birleşik karttan teslim edilecek beslemeyi temsil eder; yeni bağımsız bir kaynak değildir. Port pin sırası J2102 ile elektriksel olarak eşleşir. Her güç temasının kart tarafı, ana kart temasına göre yaklaşık **[−6,05; +1,5; +1,8] mm** kayar. Ana kart temas normali +Z, birleşik kartın B-yüz normali −X'tir. Eski F-yüz SIM flexi uymaz; yeni, gerekirse birleşik 20 hatlı statik flex tasarlanmalıdır. Birbiriyle çakışan iki ayrı flex varmış gibi bir montaj iddiası yapılmaz.

Bare port için kaynak J2001 ile aynı Z = 2,26…2,71 mm proje rezervi kullanıldı. Kasa, servo/batarya/sağlık, kavrama/Hall ve mevcut eSIM tutucu için dört nominal kesişim sorgusu boş çıktı. Servo tabanına nominal Z farkı 0,24 mm. Bu, gerçek lehim/flex yığını, tolerans, akım, tutma veya montaj yeterliliği değildir. Ana PCB'nin kamera hareket alanındaki fiziksel çakışması ve kalan bileşenlerin tüm yerleşimi çözülmedi.

Varsayılan ana inceleme v41 korunur; v45 kaynak devreyi bölen ve port rezervini gösteren bir entegrasyon adayıdır. Batarya, servo ve kapalı kamera tamamen ana gövdede; kapalı hedef 47 × 41 × 9,85 mm ve kordon/toka dahil en fazla 60 g. Tam sığma, ağırlık/dengesi, pil, güvenli kuvvet/ömür, gerçek sağlık/OCR işlevleri ve Türkiye operatör/IMEI kabulü açık. Fiziksel numune test edilmedi; firmware değiştirilmedi.
