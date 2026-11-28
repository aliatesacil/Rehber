# Dar pil esnek devresi — ayrı KiCad incelemesi

**47 × 41 × 9,85 mm / kordon dahil ≤60 g hedefi için adaydır. Tam cihaz yerleşimi veya üretim dosyası değildir. Ana kartın J2 soketi değiştirilmedi.**

`battery-flex-study.kicad_pcb` KiCad 9'da açılır. İki bakır katmanı, 6 temas alanı, düz uçlarda 12 kapalı via ve üç gerçek net içerir: **1 BAT_PACK, 2 GND, 3 BAT_NTC**. Artı ve eksi güç yolları farklı katmanlarda 3,3 mm genişliktedir; sıcaklık hattı 0,3 mm'dir. Yeni ana kart karşılığı `RehberBatteryFlex.pretty/BatteryFlex_Lap_3Net_REVIEW.kicad_mod` ayrı tutulur. Soket yerine lehimli bindirme bağlantısı araştırılmaktadır; bu özel arayüz hazır bir pil ürünü değildir.

| Kontrol | Sonuç |
|---|---|
| Açınım | 20,5482 × 4,6 mm |
| Önceki 8 mm genişliğe göre azalma | %42,5; cihaz ağırlığı için bir ölçüm değildir |
| Tasarlanan nominal / taranan en büyük kalınlık | 0,20 / 0,23048 mm; üretici onaylı katman dizilimi yok |
| İç bükülme yarıçapı | 3 mm; tarama sınırı 12 × 0,23048 = 2,76576 mm |
| Bükümde via / pad | Yok; hepsi 6 mm düz uçlarda |
| En dar temas pencereleri arası köprü | 0,225 mm; tarama sınırı 8 mil = 0,2032 mm |
| Yerel KiCad kontrolü | 0 ihlal, 0 açık bağlantı |
| Toleranslı geçiş ihtiyacı | 5,00 mm; mevcut modem/kamera arası 4,85 mm, **0,15 mm eksik** |

KiCad kontrolü bu özel FPC için 0,15 mm bakır açıklığı, 0,20 mm kenar açıklığı, 0,20 mm delik ve 0,50 mm via kurallarıyla yapıldı. Kütüphane/courtyard kontrolleri özel temas alanları için kapalıdır; bu rapor ana kart montaj veya üretici DFM onayı değildir. Bakırdan kenara en küçük temas açıklığı 0,275 mm'dir. Vialar iki yüzde kapalıdır. `B.Mask` burada üreticide ayrıca tanımlanması gereken coverlay pencerelerinin gösterimidir; paste katmanı yoktur.

`formed-flex-review.scad` ve `preview/formed-flex.stl`, aynı açınımın statik S bükümünü gösterir. Merkez hattı 5 mm iner; model X=16,2…34,3078, Y=21,25…25,85, Z=3,35…8,58048 mm aralığındadır. Varsayılan kapak altı Z=8,85 olduğunda 0,26952 mm kalır. OpenSCAD/CGAL katı hacmi bağımsız çokgen hesabıyla 0,001 mm³ içinde uyuşur. **Bu yalnız oluşturulan katının kontrolüdür; cihaz içindeki diğer parçalarla tam çakışma kontrolü değildir.**

Kalınlığa ek olarak her kenarda 0,10 mm kesim ve her yönde 0,10 mm yerleştirme payı varsayıldı. Toleranslı Y zarfı 21,05…26,05 mm'dir: hem modem montaj rezervine hem mevcut kamera kuyruğuna taşar. Alt düz uç ana PCB'nin yalnız 0,15 mm üzerinde başlar; altına parça yerleştirilemez. Lehim/strain relief/destek montaj payları ayrıca ayrılmalıdır. Eski U202 konumuyla veya önceki 210/32 yerleşimle uyum varsayılmaz. Bu nedenle tam yerleşim aramasındaki eski BM25 kutusunun yerine doğrudan eklenmemiştir.

Koruma devreli pilin gerçek boyutu, koruma devresi ve çıkış yeri seçilmedi. Pil üstü Z=8,3 mm, bağlama payı 0,05 mm ve lehim yüksekliği 0,15 mm çalışma varsayımlarıdır. Ham hücreye lehim önerilmez. Üreticide korunmuş paket bağlantısı, düz uç destekleri, gerilim giderme, sökülebilirlik/servis yöntemi ve montaj sırası çözülmelidir. 35 µm tavlanmış bakır ve bükümde ek kaplama olmaması istenir; katman dengesi ve akım/ısıl dayanım onaylanmamıştır. 3,244 A yalnız önceki sistem güç senaryosudur, bu FPC'nin veya viaların akım değeri değildir. Pil ömrü, kütle ve fiziksel çalışma ölçülmemiştir.

## Kaynaklar ve tel karşılaştırması

- [Alpha Wire 5854](https://www.alphawire.com/products/wire/hook-up-wire/premium/5854): 24 AWG, 19/36, dış çap 0,0445 ±0,0045 inç, bükülme yarıçapı 10×çap. En büyük çapla 12,446 mm yarıçap çıkar; bu kısa iniş için uygun kablo yolu gösterilemedi. Başka tellerin tamamı elenmiş değildir.
- [Minco Flex Circuits Design Guide](https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf), basılı sayfa 8/13: çift katmanda genel 12×kalınlık bükülme rehberi. Bu özel FPC için imalat onayı yerine geçmez.
- [PCBWay esnek PCB kabiliyetleri](https://www.pcbway.com/FPC-Rigid-Flex-PCB/Flex-PCB.html): ≤12 mil çift katmanda ±1,2 mil kalınlık toleransı ve 8 mil coverlay köprü tarama verisi. Belirli bir sipariş veya kabul edilmiş katman dizilimi yoktur.

Kaynak değerleri ve varsayımlar `design.json`, native geometri/net kontrolleri `reports/check.json`, KiCad sonucu `reports/drc.json`, katı modeli `reports/solid-check.json` içindedir. Tekrarlama: `source scripts/env.sh`, ardından `python3 scripts/hardware/build_v11_battery_flex2.py`, KiCad DRC ve `python3 scripts/hardware/check_v11_battery_flex2.py`.

Sonraki donanım adımı: gerçek korumalı paket/çıkış ve lehimli montaj zarfını kesinleştirip kamera/modem arasındaki toleranslı koridoru yeniden yerleştirmek; daha sonra ana kartın tüm parçalarını, karşı yüz desteklerini ve bükülmüş hacmi birlikte sınamak. Mevcut yetersiz koridoru veya destek paylarını kaldırarak sığma sonucu üretilmemelidir.
