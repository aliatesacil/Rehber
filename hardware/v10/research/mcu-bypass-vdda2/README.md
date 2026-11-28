# MCU saat ve beslemesini birlikte yerleştirme adayı

**12 parçalık saat/besleme grubu KiCad'de doğrulandı; bütün kartın bu koşullarla sığması henüz doğrulanmadı.** U201 işlemci, yedi besleme kondansatörü, Y201 kristal, L202 seri eleman ve kristalin iki kondansatörü birlikte yerleşir.

[KiCad projesi](gallery/mcu-clock.kicad_pro) · [PCB](gallery/mcu-clock.kicad_pcb) · [Görünüş](gallery/mcu-clock-preview.png) · [Native kontrol](gallery/functional-check.json) · [Model farkı kontrolü](model-check.json).

## Neden ayrı bir aday?

[İlk MCU incelemesinde](../mcu-bypass-placement/README.md) yedi besleme kondansatörü tek başına sığıyordu. Saat devresi aynı modele eklendiğinde, önceki işlemci konumu/yönü sabitken çözüm çıkmadı. İşlemci serbestken 30 saniyelik arama `UNKNOWN` döndü: **1,5 mm hedeflerinin her konumda olanaksız olduğu kanıtlanmış değildir.**

Bu ayrı aday yalnız **C204 ve C205 için proje L1 hedefini 1,5 mm'den 2,0 mm'ye** değiştirir. Aynı işlemci konumuyla saat ve beslemenin birlikte sığdığı çözüm bulundu. Diğer yedi MCU pin koşulu, beş saat koşulu, GNSS koşulları ve 2 mm işlemci/kristal montaj sınırı açıklığı değiştirilmez. Footprint'ler, değerler ve netler aynıdır.

[Espressif kılavuzu](https://docs.espressif.com/projects/esp-hardware-design-guidelines/en/latest/esp32s3/pcb-layout-design.html#power-supply) besleme pinlerinde yakın kondansatör ve kısa toprak dönüşü ister; buradaki 1,5/2/3 mm sayıları **proje varsayımlarıdır, üretici onayı değildir**. Sayı değişikliği üretici gereksinimini karşıladığı veya sinyal/besleme kalitesinin uygun olduğu anlamına gelmez. Gerçek bakır yollar, dönüş döngüsü ve çalışma testi açık kalır.

## Kontrol kapsamı

- 12 native footprint'in değeri, pad geometrisi, yönü ve netleri kaynak kartla aynı.
- Galerideki 14 pin çifti aynı yüz ve doğru net üzerindeki mesafe kontrolünü geçer.
- Montaj sınırları çakışmaz; işlemci/kristal açıklığı en az 2 mm.
- Tam problemde 64 zorunlu giriş ve 16 saat/GNSS/MCU çifti vardır. Önceki güç/kamera/LTE grupları, sabit nesneler, RF/delik alanları, seçenekler ve diğer yakınlık koşulları korunur.
- Galeri **242 başka parçayı göstermez**. Bu parçalar tam tasarımdan çıkarılmadı. Galerideki `OPTIMAL`, sabit amaçlı alt problem içindir; bütün kartın optimumu veya fiziksel sığma kanıtı değildir.

[Arama kaydı](search-history.json) tam kart denemelerinin son durumunu içerir. Belirli komşu parçaları sabitleyen `INFEASIBLE` sonucu yalnız o sabitlemeler içindir. Izgara veya sabitleme kullanılan aramaların sonuçları daha genel tasarıma taşınamaz.

Önceki [206/48 PCB](../front-middle-placement/README.md) yalnız önceki yedi saat/GNSS koşulunu sağlar; bu yeni besleme incelemesinin tamamlanmış hâli değildir. Aktif elektrik kartı, firmware ve mekanik CAD değiştirilmedi. Tam devre, yönlendirme, tüm yükseklikler, antenler, 60 g ve gerçek çalışma hâlâ açık.

Yeniden denetleme:

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_mcu_vdda2.py
python3 scripts/hardware/check_v11_mcu_clock_gallery.py
python3 scripts/hardware/preview_v11_mcu_clock.py --gallery
```

`prepare_v11_mcu_vdda2.py`, ilk tam MCU probleminden yalnız iki sayısal hedefi değiştirir ve ayrı dosya üretir. Özgün 1,5 mm problemi ve bütün başarısız/belirsiz aramalar korunur.
