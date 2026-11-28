# Sabit ana yerleşimde pasif parçaları yeniden dağıtma

Önceki [motor bağlantı yerleşimindeki](../motor-egress/README.md) büyük parçalar ve bütün RF/delik rezervleri aynı konumda tutuldu. 193 direnç/kondansatör sökülüp geometrik kutu modeliyle yeniden dağıtıldı. Hiçbir parça küçültülmedi veya devreden çıkarılmadı. 8 mm² eşiği mevcut 193 pasifin tamamını kapsıyor; 32 mm² eşik ek parça getirmedi ve sonucu değiştirmedi.

48 deterministik denemede 5 numaralı seçim, dışarıdaki pasif sayısını **34’ten 19’a** indirdi. Gerçek KiCad footprint sayısı **232 içeride / 22 dışarıda**: 19 zorunlu pasif ve yalnız aday kutuyla temsil edilen J2/J701/U604 için 3 eski footprint. Sayı, devrenin tamamlandığını göstermez. Eşit boyuttaki parçaların sıra seçimi geometriktir; özellikle kamera bypass parçalarının dışarıda kalması işlevsel bir tercih değildir.

[KiCad](joint-placement/joint-xy-review.kicad_pro) · [Görsel](joint-placement/preview.png) · [Bağımsız karşılaştırma](comparison-check.json) · [955 pad kontrolü](joint-placement/readback-check.json).

254 footprint’in pin/net, değer ve pad geometrisi karşılaştırması geçti. Kaynak yerleşimdeki bütün pasif dışı konumlar, 3 RF gölgesi, 3 servis deliği boşluğu, 5 yükseklik kuralı ve 2 motor bölgesi korundu. Courtyard çakışması veya kart dışında yerleşmiş pad köşesi bulunmadı. Tam yükseklik, bypass yakınlığı, bakır yollar, kablo, FPC ve montaj doğrulanmadı. Aktif elektrik PCB’si değişmedi.

Bu çalışma bir kontrol varyantıdır. Daha geniş ana yerleşim araması [passive-pool](../passive-pool/README.md) altında tutulur.

Yeniden üretim:

```sh
source scripts/env.sh
python3 scripts/hardware/repack_v11_passives.py --trials 48
python3 scripts/hardware/check_v11_joint.py --passive-repack
python3 scripts/hardware/check_v11_passive_repair.py
python3 scripts/hardware/preview_v11_joint.py --passive-repack
```
