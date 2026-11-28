# Güç gruplarıyla birlikte hareket eden tam kart yerleşimi

47 × 41 × 9,85 mm gövde hedefindeki ön yerleşim **200 → 210 gerçek footprint** oldu. **44 footprint hâlâ dışarıda:** 41 gerekli R/C ve gerçek ayak izleri henüz uygulanmamış J2/J701/U604. Tam devre, bağlantı yolları, yükseklik ve 60 g doğrulanmış değildir.

[KiCad PCB](joint-placement/joint-xy-review.kicad_pcb) · [KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [Dışarıdaki parçalar](remaining-parts.csv). Önceki [200/54 dosyası](../power-groups-compact/joint-placement/joint-xy-review.kicad_pcb) korunur. Göreli kütüphane yolları için paket klasörlerini birlikte tutun.

![Güncel yerleşim](joint-placement/preview.png)

## Nasıl değişti

Önceki çözümde zorunlu gruplar sabitti; kalan direnç ve kondansatörler aradaki boşluklara yerleştiriliyordu. Bu çalışmada 53 zorunlu grup/giriş ve 149 ayrıca gerekli R/C aynı problemde ele alındı. Önceki 151 yerleşmiş giriş başlangıç olarak verildi; gerçek ayak izi dönüşleri, genişletilmiş grup kutuları, karşı yüz RF/delik bölgeleri ve tüm zorunlu girişler bağımsız olarak eşleştirildi.

| Aşama | Serbest R/C içeride | Toplam gerçek footprint içeride | Durum |
|---|---:|---:|---|
| Önceki sabit grup düzeni | 98 / 149 | 200 / 254 | Korunan başlangıç |
| Konumlar birlikte hareketli; başlangıçtaki yüz/dönüşler sabit | 107 / 149 | 209 / 254 | 180 s, FEASIBLE |
| Konum, yüz ve dönüş seçenekleri serbest | 108 / 149 | 210 / 254 | 180 s, FEASIBLE |

İki aşamada da konum birimi 1 µm'dir; önceki 100 µm ızgarası kaldırıldı. Bu matematiksel çözüm birimi üretim hassasiyeti iddiası değildir. İlk aşamada başlangıçtaki 151 seçeneğin sabitlenmesi, içerideki 98 R/C'yi de tutar. İkinci aşama en az 107 R/C sayısını korur; kimliklerini sabitlemez. Sonuçta başlangıca göre **11 parça içeri girdi, R4 dışarı çıktı; net kazanç 10**. R4 devreden çıkarılmadı, dışarıdaki gerekli parçalar listesinde durur.

[Birinci çözüm](whole-board-cp/solution-refinement.json) · [Son çözüm](whole-board-cp/solution-refinement-free.json) · [Uygulama kaydı](whole-board-cp/apply-check.json). İkisi de süre sınırında FEASIBLE döndü; optimum veya tam sığma kanıtı yoktur. Her zorunlu grup hâlâ içeridedir; J2/J701/U604 için içeride yalnız aday montaj kutusu bulunur.

## Kaydedilen KiCad dosyasındaki kontroller

[Önce/sonra karşılaştırması](refinement-check.json), 254 parçanın normalize edilmiş ped konumlarını, boyutlarını, şekillerini, deliklerini, montaj avlularını, değerlerini ve netlerini karşılaştırır. 179 önceden içerideki gerçek parçanın konumu/yüzü/dönüşü değişti. Sabit U601/U301/LS401 ve altı LTE kondansatörünün gerçek pad konumları değişmedi.

911 yerleşmiş pad gerçek L biçimli PCB sınırında; aynı yüz kutu çakışması yok. 30 güç yakınlığı, 16 kamera çifti, altı LTE kondansatörü, üç RF karşı yüz bölgesi, üç servis deliği karşı yüz bölgesi, beş yükseklik/yüz kuralı ve iki motor çıkış bölgesi kontrol edildi. [Genel geometri](joint-placement/readback-check.json) · [Güç](power-pair-check.json) · [Kamera](bypass-check.json) · [LTE](lte-bypass-check.json).

Bu sayısal yakınlık hedefleri tasarım tercihleridir; akım döngüsü, etkin kapasite/ESR veya üretici onayı sayılmaz. [Güç grubu boyutları ve kaynakları](../power-groups-compact/README.md) değişmedi. Aktif elektrik PCB'si, firmware ve kasa CAD'i aynı kaldı. 179 parça taşındığı için eski mekanik kutular bu düzenin tam 9,85 mm Z yığınını kanıtlamaz. Kamera devresi/optik aday uyuşmazlığı, üç arayüzün gerçek pin eşlemesi ve anten yerleşimi de açık kalır.

## Yeniden denetleme ve devam

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_joint.py --compact-power --review-folder power-groups-refined
python3 scripts/hardware/check_v11_power_cells.py --compact-power --review-folder power-groups-refined
python3 scripts/hardware/check_v11_camera_cells.py --compact-power --review-folder power-groups-refined
python3 scripts/hardware/check_v11_lte_bypass.py --compact-power --review-folder power-groups-refined
python3 scripts/common/check_v11_refinement.py
python3 scripts/common/export_v11_feasible_hint.py --review-folder power-groups-refined
```

OR-Tools 9.14.6206 ile iki aşamalı arama:

```sh
python scripts/common/solve_v11_power_groups.py hardware/v10/research/power-groups-compact/whole-board-cp/problem.json --seconds 180 --hint hardware/v10/research/power-groups-compact/whole-board-cp/current-feasible-hint.json --lock-hint-options --min-passives 98 --output solution-refinement.json
python scripts/common/solve_v11_power_groups.py hardware/v10/research/power-groups-compact/whole-board-cp/problem.json --seconds 180 --hint hardware/v10/research/power-groups-compact/whole-board-cp/solution-refinement.json --min-passives 107 --output solution-refinement-free.json
```

Dört işçili süre sınırlı arama aynı koordinatları yeniden üretme garantisi vermez; kaydedilen sonuçlar ve SHA-256 ile bağlı girdiler denetlenir. Başlangıç dosyası daha sonra `verified-feasible-hint.json` ile bağımsız eşleştirildi. Son yerleşim için de [161 eşleşmiş giriş](whole-board-cp/verified-feasible-hint.json) sonraki aramaya hazırdır. `--review-folder` yalnız ayrı çıktı/denetim klasörünü seçer; geometriyi değiştirmez.

Sonraki aşama, kalan 41 R/C'ye yer açacak bölgesel yerleşim değişiklikleri ve eksik işlevsel gruplardır. Örneğin kristal C212/C213, GNSS ve diğer bypass elemanları hâlâ dışarıdadır veya gerekli elektriksel yakınlıkları gruplanmamıştır. Sadece yerleşmiş parça sayısı üzerinden yönlendirmeye veya üretime geçilmemelidir.
