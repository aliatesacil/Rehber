# Birleşik eSIM / besleme kartı — yerel yollar tamamlandı

[KiCad projesi](card/rehber-merged-sim-power-routing.kicad_pro) · [altı bakır katmanının çizimi](preview/merged-routed-review.png) · [bağımsız native kontrol](native-check.json).

16 × 6 × 0,4 mm hedefindeki aday, v43'ün aynı 15 bileşenini ve iki B-yüz portunu kullanır. 17 referansın değerleri, alanları ve footprint kimlikleri; 42 bileşen pad'i ve 20 port pad'inin kimlik/pin/ağ sözleşmeleri korunur. Hiçbir bileşen taşınmadı. Kaynak dört katmanlı yerleşimin bileşen geometrisi ve nominal 0,4 mm PCB kalınlığı korunurken yönlendirme altı bakır katmanına geçti.

**ERC 0, DRC 0, şema eşleşmesi 0, kopuk bağlantı 0.** Dolu bakır üzerinde bağımsız grafikte 11 işlevsel ağın her biri tek gruptur. Kaynaktaki üç kasıtlı NC pad izole kaldı; onlara bakır bağlanmadı. C930.1'in In1–In2 lazer geçişi çıkarılan hata örneğinde RST iki gruba ayrılır ve bir kopukluk yakalanır. Bu test gerçek cihaz ölçümü değildir.

Önceki aramada kapatılan C930.1 bölgesi ayrıca incelendi: kaydedilmiş In1 adasında 132 ızgara hücresi ve sıfır yeni büyük core-via iniş yeri vardı. Gereksiz tek tip delik payını düzeltmek bunu tek başına çözmedi. Yeni aday F–In1 ve In1–In2 lazer geçişlerini, In2–In3 gömülü geçişleri, In3–In4 ve In4–B lazer geçişlerini birlikte kullanır. Yeni geçişler yalnız gerçekten ortak olan katmanlardaki bakır/deliklerle karşılaştırılır. Uzun yollar gerçek portlardan başlar; gereksiz uzak merkezler kaldırıldı. Saat portunun In4 kısa yolu ve diğer dar çıkışlar uzun yollardan önce ayrıldı.

Son temizlikte 18 kullanılmayan bakır öğesi, bütün pad bağlantıları ve dolgu tekrar kontrol edilerek kaldırıldı. İki gerekli core geçişi lazer delikleriyle aynı noktadan ayrıldı: CLK [4,275; 3,825] → [4,2; 3,375], ana besleme [6,625; 0,85] → [6,7; 1,3] mm. Bu değişikliklerde 0,15 / 0,25 mm kısa izler kullanıldı. Son kart 467 iz/via öğesi içerir. Proje kuralları gevşetilmedi; 0,2 mm net aralığı, 0,5 mm bakır–kenar aralığı, 0,5/0,3 mm core ve 0,3/0,1 mm lazer boyutları korunur. Yeni bakır kimlikleri geometriden türetilir.

**Üretim veya tam ürün kabulü değildir.** Altı katmanda 0,4 mm HDI yapı, ardışık laminasyon, lazer yığınları, gömülü delikler, dolgu/kapama, lehim ve akım/ısı performansı üreticiyle doğrulanmadı. GND dolgularının native bağlantısı gerçek besleme empedansı ya da çalışma süresi ölçümü değildir.

v43'teki beş nominal mekanik sorgunun bütün kaynak hash'leri doğrulandı; mevcut bileşen pozları aynı mekanik girdiyle tek tek eşleşir. Bu nedenle değişmeyen bileşen rezervleri için önceki yerel sonuç kullanılabilir. Yeni üretim toleransı/katman yapısı veya tüm bilekliğin sığması bu yolla kanıtlanmaz.

Ana karttaki sekiz güç bileşeni henüz bu karta taşınmadı. Yeni SIM ve güç flexleri tasarlanmadı; eski F-yüz SIM flexi B-yüz portuna uymaz. Mevcut sistemin referans sayısına prototip eklenmez; varsayılan ana inceleme v41 olarak kalır.

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; kordon ve toka dahil kütle sınırı 60 g. Tam elektronik yerleşimi, ana PCB/kamera hareket çakışması, flex/montaj, hücre şişme payı, kütle/dengesi, güvenli kuvvet ve ömür, pil süresi, gerçek OCR/sağlık ölçümü ve Türkiye operatör/IMEI kabulü açık. Fiziksel numune test edilmedi; firmware bu adımda değişmedi.
