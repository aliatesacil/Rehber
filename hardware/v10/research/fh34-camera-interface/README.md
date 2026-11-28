# Kamera soketi — katalogdan KiCad incelemesi

**Bu galeri J701'in yerine takılabilir bir kamera arayüzü değildir. Ana devre değiştirilmedi; 47 × 41 × 9,85 mm / ≤60 g hedefinin tamamlandığı anlamına gelmez.**

`fh34-gallery.kicad_pcb` üst ve alt yüze yerleştirilmiş aynı FH34SRJ-24 temas geometrisini gösterir. `RehberCameraReview.pretty/FH34SRJ_24_CATALOG_REVIEW.kicad_mod` ayrı footprint dosyasıdır. Her görünümde **24 numaralı sinyal alanı, 2 numarasız mekanik lehim alanı ve 24 ayrı sinyal pasta açıklığı** vardır. Kamera netleri bağlanmamış, mekanik alanlara GND atanmamıştır. Dolayısıyla eski J701'in `MP=GND` bağlantısı burada otomatik olarak aktarılmış sayılmaz.

## Dayanak ve kontrol

Hirose'nin üretici tarafından yazılmış [FH34 kataloğunun okunabilir kopyası](https://orwintech.com/static/pdf/FH34D-8S-0.5SH%2850%29.pdf) indirildi. İçerik tarihi **Ağustos 2023**, kenar telif tarihi **1 Ağustos 2024**; 2026 müşteri çizimi değildir. Sayfa 4, 6, 8 ve 9 görsel olarak incelendi. PDF ve SHA256 kaydı bu klasördedir. [Güncel üretici ürün sayfasındaki](https://www.hirose.com/ja/product/p/CL0580-1255-6-99) 24 pin, 0,5 mm adım, 14 × 3,8 × 1 mm nominal gövde ve 0,3 mm kablo sınıfıyla karşılaştırıldı. Güncel 2D çizimin `0000990903` indirmesi HTTP403 verdi.

| Referans geometri | KiCad'deki karşılığı |
|---|---|
| Katalog PCB montaj görünümünde pin 1 | Sağ uç; X=+5,75 mm |
| Pin 24 | Sol uç; X=−5,75 mm |
| Sinyal bakırı | 0,30 × 0,80 mm; adım 0,50 mm |
| Sinyal pasta açıklığı | 0,25 × 0,65 mm; Y=−0,075 mm, bakırın üst kenarıyla hizalı |
| İki mekanik alan | 0,40 × 0,80 mm; merkezler X=±6,75, Y=2,50 mm |
| Bakırın toplam dış sınırı | 13,90 × 3,30 mm |
| Katalog stencil kalınlığı | 0,10 mm |

Numaraların alt yüze aktarımı, alan boyutları, pasta hizası ve net atanmaması KiCad'den yeniden okunarak kontrol edilir. `reports/native-check.json` iki görünümün denetimidir; kart DRC veya üretim onayı değildir. Alt görünüm üstten bakılan kart koordinatlarında aynalanır. Bu aynalama **kamera kablosunun hangi ucu hangi soket pinine gelecek** sorusunu çözmez.

`pin-order-hypotheses.csv`, mevcut 24 mantıksal kamera sinyali için düz ve ters sıra olasılıklarını ayrı gösterir. Hiçbiri seçilmedi. Örneğin mantıksal pin 2'deki GND, ters sırada soket 23'e gelir; doğrulanmadan bire bir numara aktarımı besleme/sinyal hatası oluşturabilir. Katalogdaki üst/alt temas şekli tek başına M0031 veya IADIY kablosunun doğrulanmış eşleşmesi değildir.

## Önceki kutuya etkisi

Bu incelemede montaj payı **proje varsayımıyla** X=±7,4 ve Y=−1…3,5 mm seçildi. Courtyard çizgi kalınlığı dahil KiCad sınırı **14,85 × 4,55 mm**. Eski 2,5 mm kablo erişim varsayımı ve 4 µm yerleşim payı korunursa ihtiyaç **14,854 × 7,054 mm** olur. Önceki J701 kutusu **14,8 × 6,8 mm** bunu içermez.

Aradaki **4,140116 mm² artış**, üreticinin zorunlu montaj alanı açıklaması değildir; yeni referans geometriyle seçilen proje paylarının sonucudur. Son `flex-lap-candidate` yalnız alan hesabındaki 8,866306 mm² pay, bu değişiklik tek başına uygulanırsa **4,726190 mm²** kalır. Bu kadar alanın bulunması, bütün parçaların veya yolların yerleşebileceğini kanıtlamaz. Ana problem dosyası ve J701 değiştirilmedi; uyumu kesinleşmeyen bu arayüzle yeni çözücü denemesi yapılmadı.

## Açık kalanlar

- M0031'in gerçek temas yüzü, pin 1, açık bakır ve takviye boyu; üretici M0031 için hâlâ F32R-1A7H1-11024 eş soketini belirtir.
- IADIY DCM3M120M7'nin seçilecek lensi ve kontrollü çizimi. Bölgesel `ca.iadiy.com` PDF bağlantısı 10 saniyede zaman aşımına uğradı; web PDF ekran görüntüsü incelenebilir görüntü vermedi. Önceki çizim belirsizlikleri giderilmiş sayılmadı.
- Kameradan alt yüzdeki J701'e kesintisiz kablo yolu, takviye bölgesinin düz kalması, bükülme yarıçapı, kilit erişimi ve montaj sırası. Mevcut 2,5 mm erişim kutusu bunların kanıtı değildir.
- Güncel müşteri çizimi, gerçek parça ve üretici montaj onayı; bu katalog referansı üretime bırakılmadı.

Yeniden üretim: `source scripts/env.sh`; `python3 scripts/hardware/build_v11_fh34_review.py`; `python3 scripts/hardware/check_v11_fh34_review.py`. Asıl devreyi veya firmware pinlerini değiştiren işlem yoktur.
