# Yerleştirme aramasının kontrol varyantı

Bu klasör, aynı iki yükseklik kuralıyla arama yöntemini karşılaştırır. **Güncel montaj çalışması değildir:** üç düğmenin üst yüz zorunluluğu burada uygulanmaz. Bunun için [beş yükseklik kurallı güncel incelemeyi](../switch-clearance/README.md) kullanın.

Arama dört köşeyi değerlendirir, yalnız üst yüze ayrılmış parçaları öne alır ve bir yerleşimi seçerken entegre/düğme/bağlantıların dışarıda bırakılmasını önceler. İlk denemelerde daha yüksek toplam parça sayısı iki entegreyi dışarıda bıraktığı için bağımsız kontrol sonucu reddedildi; toplam sayı tek başına iyileşme sayılmaz.

[Karşılaştırma raporu](comparison.json), boyut ve fiziksel kısıtların bu kontrol varyantında değiştirilmediğini denetler. [KiCad okuma kontrolü](joint-placement/readback-check.json) net, pad ve alan denetimidir; bütün yükseklikleri kapsamaz. Varsayılan önceki inceleme korunur.

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --search-corners --trials 160
python3 scripts/hardware/check_v11_joint.py --search-corners
python3 scripts/hardware/check_v11_assembly_clearance.py --search-corners
python3 scripts/hardware/compare_v11_corner_search.py
python3 scripts/hardware/preview_v11_joint.py --search-corners
```
