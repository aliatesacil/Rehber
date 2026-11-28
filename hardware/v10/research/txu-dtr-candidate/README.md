# TXU0104DTRR kamera çeviricisi adayı

Bu klasör, 47 × 41 × 9,85 mm hedefi için küçük paket incelemesidir. **Aktif devredeki U704–U707 hâlâ TXU0104RUTR'dir.** Aday ayak izi aktif kitaplık tablosuna bağlanmadı; satın alma veya üretim onayı verilmedi.

KiCad PCB Editor ile `txu-dtr-review.kicad_pcb` açılabilir. Bu dosya yalnız bir referans footprint içerir; tamamlanmış bir kart değildir. `RehberCandidates.pretty` ayrıca Footprint Editor'da açılabilir. Bakır ve maske numaralı 12 pedde, lehim pastası ise ayrı ve numarasız 12 açıklıktadır. [Görsel](preview.png), KiCad'dan tekrar okunan gerçek geometriden çizildi.

## Boyut ve elektriksel karar

[TI TXU0104 veri sayfası](https://www.ti.com/lit/ds/symlink/txu0104.pdf), SCES937B, pin tablosunda DTR ve RUT için aynı pin sırasını verir: 1 VCCA, 2–5 A1–A4, 6 GND, 7–10 B4Y–B1Y, 11 VCCB, 12 OE. DTR'nin nominal gövdesi 1 × 1,7 mm; gövde azami 1,1 × 1,8 mm ve yükseklik en fazla 0,4 mm. RUT nominal 1,7 × 2 mm ve en fazla 0,55 mm yüksekliktedir. Dört gövde için nominal alan farkı 6,8 mm² olur. Bu fark yol, bypass, montaj veya bütün kart alanı kazancı değildir. Güç tüketiminin azaldığı varsayılmadı.

Çizim: DTR0012A, 4226527/B, 04/2021; PDF 40. sayfa paket, 41. sayfa bakır, 42. sayfa stencil. Paket, pin tablosu ve iki land çizimi görsel incelendi. Bakırdaki iç elmas biçimleri, dıştaki kesik köşeler ve ayrı stencil açıklıkları korundu. Sayfadaki `0,2 TYP` gibi çapraz açıklık ölçüleri bütün iç pedlerin kare boyutu olarak yorumlanmamalıdır.

Kaynak vektör çizgileri 40:1 ölçekten mm'ye çevrildi; kübik eğriler 16 parçaya bölündü. PDF vektör koordinatları çizim yuvarlaması içerir; bu yöntem ölçü sertifikalı üretici CAD'i değildir. Tekrarlanabilir kaynak izi, SHA256 ve konturlar [source-geometry.json](source-geometry.json) içindedir. Maske genişlemesi 0,025 mm, çevre montaj sınırı 1,95 × 2,65 mm aday tahsisleridir. TI stencil örneği 0,10 mm kalınlığa dayanır; montajcı onayı gerekir.

KiCad tekrar okuma kontrolünde 12 elektrik pedi, 12 pasta açıklığı, pin1 yönü, anchorların şekil içinde olması ve kontur sınırları denetlendi. En dar bakır aralığı yaklaşık 0,174089 mm; pasta aralığı 0,174098 mm. Dolayısıyla bu referans şeklin iç aralıkları mevcut 0,15 mm kuralını daraltmayı gerektirmez. [Kontrol sonucu](geometry-check.json) yalnız geometridir; lehim, gerçek parça veya devre çalışması testi değildir.

Kamera çeviricilerini tamamen kaldırmak kabul edilmedi. [OV2640 Rev2.2](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf) IO beslemesi için 1,71–3,3 V aralığı verse de yayımlanmış sabit mantık seviyeleri ve DOVDD=1,8 V zamanlama karakterizasyonu, mevcut ESP32-S3'e doğrudan bağlantıyı tek başına doğrulamaz. Seviye, zamanlama ve kapalı beslemeye geri akım davranışı birlikte çözülmelidir. Mevcut 1,8 V kamera IO alanı, OE ve güç kesildiğinde ayırma işlevi korunur.

Sonraki teknik adım, DTR land/stencil ölçülerini üretici CAD'i veya montajcının ölçülü çizimiyle uzlaştırıp kamera bypass ve sinyal yollarıyla birlikte yerleştirmektir. Bütün kartın sığması, pil ömrü ve toplam 60 g henüz doğrulanmadı.

Yeniden üretim:

```sh
source scripts/env.sh
python3 scripts/hardware/build_txu_dtr_candidate.py
python3 scripts/hardware/check_txu_dtr_candidate.py
```

PDF'den yeni iz almak istenirse `pdftocairo -f 41 -l 41 -svg` ve 42. sayfa çıktılarıyla oluşturma betiğinin `--land-svg`, `--paste-svg`, `--source-pdf` seçenekleri kullanılır. Varsayılan oluşturma internete veya kaynak PDF'ye ihtiyaç duymaz.
