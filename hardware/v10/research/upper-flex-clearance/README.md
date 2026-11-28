# Üst FPC alanının gerçek KiCad yerleşimi — v53

[v53 KiCad projesi](host/rehber-v53-upper-flex.kicad_pro), v49'dan türetilen yeni araştırma adayıdır. Üst esnek bağlantı kanadındaki üç courtyard örtüşmesi giderildi. **Gerçek FPC uçları, kart ayrımı veya çalışan bağlantı henüz yoktur.** Batarya, servo ve kapalı kamera ana gövdede; 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g koşulları korunur.

![Native F/B katman çizimi](preview/upper-flex-clearance.png)

## Uygulanan değişiklikler

| Referans | Kaynak konum/yüz (mm) | Yeni konum/yüz (mm) | Değişiklik |
|---|---|---|---|
| U101 | 25,382 / 21,984 B | 25,482 / 21,984 F | PCAL6416AEX1Z ön yüze alındı |
| R403 | 30,745 / 20,325 B | 27,400 / 22,500 F | Mevcut 33 Ω footprint ön yüze taşındı, 90° |
| C23 | 24,735 / 20,815 F | 27,400 / 23,650 B | 100 nF / 16 V TDK C0603X5R1C104K030BC, gerçek 0201 ayak izi |

C23 nominal 100 nF değerini korur; gerilim sınıfı 10'dan 16 V'a yükseltilmiştir. Şema, gerçek footprint, üretici/parça numarası ve datasheet bilgileri birlikte güncellendi. Kartta zaten kullanılan RehberCore48 TDK ayak izi, aynı üretici ölçüleriyle yeniden kullanıldı; pad UUID'leri/netleri korunur. [Üretici verisi](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC): azami gövde 0,63 × 0,33 × 0,33 mm. DC bias altında ADC filtre cevabı ve montaj prosesi doğrulanmadı.

U101 için [NXP SOT1895-1](https://www.nxp.com/docs/en/package-information/SOT1895-1.pdf) azami 2,1 × 2,1 mm ve oturma yüksekliği 0,4 mm kullanıldı. R403'ün gerçek üretici yüksekliği henüz atanmadı; tam courtyard XY +0,05 mm ve ihtiyatlı 0,7 mm yükseklik sınırıyla tarandı. Bu sınır üretici onayı değildir.

FPC üst kanadı X=33,7'den **33,6 mm** sınırına kısaltıldı. Yeni katı, önceki v52 rezervinin alt kümesidir. Böylece C1107'nin courtyard'ı ile izdüşüm örtüşmesi kalmadı. Bu kesme, kontak veya bakır iz tasarımı değildir.

## Doğrulanan kapsam

[native-check.json](native-check.json):

- Seçilen üç parça/pad için ayrıntılı native DRC: **0**.
- Diğer **281 footprint bloğu byte düzeyinde aynı**; bütün **545 iz/via öğesi aynı**.
- Bütün şema netlerinin ref/pin sözleşmeleri aynı; fiziksel pad UUID bağlantı gruplarında bölünme yok.
- Kaynaktaki **334 DRC'nin tip/öğe imzaları aynı**. Bütün kart hâlâ **334 DRC / 705 ratsnest** içerir.
- ERC **0 hata / 4 önceki uyarı**; şema–PCB paritesi **0**.

[mechanical-check.json](mechanical-check.json):

- Üç parça için kasa, servo/batarya/sağlık, kavrama/Hall, birleşik kart/tutucu ve FPC toplam beş CAD sorgusunda kesişim yok.
- 68 kamera rezervi × 45 sürekli açı aralığı × 3 parça = **9.180** kontrol. Köşe yayları analitik sapma +1 nm ile dıştan çevrelendi.
- En küçük garantili kamera yüzey payları U101 **0,865447**, R403 **0,444447**, C23 **0,506618 mm**. Bunlar kaynak rezervlere ve belirtilen montaj varsayımlarına göre hesaplanmıştır.
- C23 azami gövde + XY montaj payıyla FPC ucuna en az **0,235 mm** ayrılır.
- Üst kanat courtyard örtüşmesi **0**, alt kanatta **13** devam ediyor.

İlk yüz değiştirme ve büyük C23 adayları gerçek native kısa devre/kenar boşluğu ve kamera rezervi kontrollerinden geçmedi; `attempts/` altında reddedilmiş sonuçlar korunur. Kurallar gevşetilmedi, başarısız adaylar kabul edilmiş gibi sunulmadı.

## Konektör araştırması ve sonraki işler

[connector-screen.json](connector-screen.json) iki alçak profil adayı kaydeder. [Hirose FH64MA-25S](https://www.hirose.com/en/product/p/CL0580-4642-0-00) 25 kontaklıdır; ilk 26-net ayrımına yetmez ve 0,12 mm FPC ucu ister. [Molex 5050703022](https://www.molex.com/en-us/products/part-detail/5050703022) 30 devreli, 0,6/0,7 mm eşleşme yüksekliğine sahiptir; sayfadaki 0,3/3 A değerleri bütün kontakların 3 A taşıdığı anlamına gelmez. Tam eş/parça çizimi ve güç kontak haritası alınamadığından footprint veya pin dağılımı atanmadı. Katalog özeti özel land/mating onayı yerine kullanılmadı.

Alt kanattaki 13 alan çatışması, işlevsel üst/alt kart ayrımı ve gerekli net sayısının azaltılması, gerçek uçlar ve bakır, güç/ısı/gerinim, düzlem toleransları, yalıtım/tutma ve montaj sırası sıradaki işlerdir. Yerel C23 azaltımı alt bölgede bir parçayı kaldırmış sayılmaz; 26-net ilk envanteri hâlâ ilk fiziksel merkez ayrımına aittir.

**Kart 0,4 mm kaynak katman yapısını korur ve HDI üretim onayı yoktur.** 0,6 mm mekanik çalışmanın tam ürün uyumu kanıtlanmadı; bu yeni yerleşim o kanıtı sağlamış sayılmaz. Bütün elektronik sığması, toplam ağırlık/denge, servo sıkışma kuvveti/kavrama ömrü, pil süresi, kalp atışı/SpO₂ ve gerçek kullanım işlevleri açık.

Tekrar çalıştırma:

```sh
/tmp/rehber-python scripts/hardware/place_upper_flex_clearance_v53.py
/tmp/rehber-python scripts/hardware/check_upper_flex_clearance_v53.py
/tmp/rehber-python scripts/hardware/render_upper_flex_clearance_v53.py
```

CAD: [upper_flex_clearance.scad](../../../../mechanical/v49-upper-flex-clearance/upper_flex_clearance.scad). Fiziksel test yapılmadı; goal tamamlanmadı.
