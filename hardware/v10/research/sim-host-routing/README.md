# eSIM seri direnç yerleşimi — v42 inceleme adayı

Batarya, servo ve kapalı kamera **tamamen ana gövdede** kalacak. Kordonda batarya bölmesi yok. Kapalı gövde hedefi **47 × 41 × 9,85 mm**, kordon/toka dahil kütle hedefi **en fazla 60 g**. Tam sığma, ağırlık, pil süresi ve güvenli mekanik hareket henüz doğrulanmadı.

[KiCad projesini aç](host/rehber-v42-sim-host.kicad_pro). Bu sürüm yalnız üç seri direncin yerleşimini ilerletir; varsayılan ana inceleme v41 olarak kalır. eSIM alt kartı ve statik flex önceki vertical-esim çalışmasında korunur. Yazılım değiştirilmedi.

| Parça | Eski merkez X/Y (mm) | Yeni merkez X/Y (mm) | Yüz | Değer |
|---|---|---|---|---|
| R922 / CLK | 31 / −29 | 24,50 / 4,85 | B | 0 Ω |
| R921 / IO | 28 / −29 | 26,30 / 4,85 | B | 0 Ω |
| R920 / RST | 25 / −29 | 28,15 / 4,85 | B | 0 Ω |

Koordinatlar gövde koordinatıdır; KiCad koordinatında her eksene 100 mm eklenir. Üç parça daha önce kart dışında bekliyordu. 291 referans, 1454 pad kimliği ve pin ağları korunur; diğer pad geometrileri ve mevcut 794 bakır öğesinin geometrisi değişmez. Kurallar gevşetilmedi. Native ERC **0 hata / 4 eski uyarı**, şema–PCB eşleşme hatası **0**, toplam DRC **352**; taşınan üç parçanın/padlerinin yeni ihlali **0**. Kaynaktaki dolgu önbelleğiyle çizilmemiş bağlantı sayısı **720**; bu tamamlanmış bir PCB değildir.

## Dolgular yeniden hesaplanınca görülen eski eksik

Kamera hareket yasağı korunarak gerçek dolgu hesabı yapıldığında çizilmemiş bağlantı sayısı **724** olur. Eski bir GND grubu üçe ayrılır: C13/C14/C18, U3.4 ve modem/besleme toprak grubu. R920–R922 bu toprak ağlarına bağlı değildir; taşıma tek başına bağlantı grubunu değiştirmez. `host/refilled-before-routing.kicad_pcb` bu sorunu saklamadan korur. **Eski dolgu önbelleği üretim kanıtı değildir.** Bu parçaların kamera hareket alanıyla birlikte yerleşim/toprak dönüşü çözülmelidir.

## Yol denemeleri kabul edilmedi

`attempts/` altındaki yerel yol aramaları ve ilk native denetimde reddedilen aday korunur. İlk aday 401 toplam ihlal, yeni besleme kısa devreleri/kenar sorunları içerir; kullanılmamalıdır. Bu geçmiş denemelerin bütün ara betik sürümleri korunmadı; tarihsel dosyalar için yeniden üretilebilirlik iddiası yoktur.

`scripts/hardware/attempt_sim_host_routing.py` son denemenin ayrı betiğidir; varsayılan sırada ESIM_CLK için yerel `NO_PATH` ile durur. Bu, genel olarak çözüm olmadığı anlamına gelmez. Betik inceleme PCB'sini güncellemez. Yeni eSIM yolları, HDI katman yapısı, mikrovia/lap lehimi ve dönüş yolları **kabul edilmedi**.

## Koşullu düşük profil parça araştırması

[Panasonic ERJ1GN0R00C ürün sayfası](https://industrial.panasonic.com/jp/products/pt/general-purpose-chip-resistors/models/ERJ1GN0R00C) 0 Ω, 0,6 × 0,3 mm ve parça başına tipik 0,15 mg verir. [Üretici kataloğu, sayfa 3](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C302.pdf) ERJ1G için 0,23 ± 0,03 mm gövde kalınlığı verir. Maksimum 0,26 mm + varsayımsal 0,05 mm lehim yükselmesiyle 0,31 mm monte yükseklik ekranı kullanılır. Ana kart alt yüzü için proje alt sınırı Z=1,96 mm alınırsa alt uç 1,65 mm, 1 mm kasa tabanına nominal boşluk 0,65 mm olur. Bu yalnız yerel yükseklik hesabıdır; gerçek lehim, land paterni, tolerans, parça kabulü veya tam mekanik çakışma kanıtı değildir. **MPN henüz BOM'a işlenmedi.**

`native-check.json` yerleşim, bağlantı grubu ve native kural denetimlerini içerir. Sağlık, kamera ve servis yazılımları bu aşamada değiştirilmedi. Fiziksel numune/test yok; hedef tamamlanmış sayılmaz.
