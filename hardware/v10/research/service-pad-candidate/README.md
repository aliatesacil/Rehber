# Küçük servis temasları — inceleme adayı

47 × 41 × 9,85 mm hedefi için J201 programlama/servis alanı küçültüldü. **242 parçalı tam devre şeması ve PCB adayı vardır; tam yerleşim ve bakır yollar tamamlanmamıştır.** Bu değişiklik tek başına kasa uyumunu, 60 g ağırlığı veya pil ömrünü kanıtlamaz.

[KiCad projesi](rehber-pico1.kicad_pro), [şema](rehber-pico1.kicad_sch), [PCB](rehber-pico1.kicad_pcb) ve [yerel footprint](RehberService.pretty/Fixture_2x3_P1p27_D0p9_REVIEW.kicad_mod). Yerel kütüphaneler için arşivi klasör yapısını koruyarak açın. PCB'de J201 inceleme amacıyla dışarıda durur; diğer 241 parça önceki PICO-1 devre adayındaki konumlarındadır. Bu dosya önceki 210 içeride / 32 dışarıda yerleşimin yerine geçmez.

## Temas düzeni

Eski J201, üç hizalama deliği bulunan Tag-Connect TC2030-IDC-NL PCB temaslarıydı. Yeni seçenek, 1,27 mm aralıklı altı adet 0,9 mm bakır pad kullanır; delik, lehim pastası ve cihaz üzerinde takılı servis konektörü yoktur. Pin 1 kare, diğerleri dairedir. Lehim maskesi genişlemesi 0,025 mm'dir. **Tag-Connect ile uyumlu değildir; yönü mekanik olarak sabitlenen özel üretim fikstürü gerekir.**

| Pin | Hat | Fikstür görevi |
|---|---|---|
| 1 | GND | Ortak referans |
| 2 | MCU_3V3 | Yüksek empedanslı hedef gerilim algılama; harici besleme uygulanmaz |
| 3 | USB_SERVICE_DM | USB D− |
| 4 | USB_SERVICE_DP | USB D+ |
| 5 | MCU_BOOT_N | Programlama seçimi |
| 6 | MCU_MR_N | Reset |

Aday dış fikstür probu [INGUN GKS-050 291 050 A 1000 / GKS-050-0012](https://ingun.com/en/products/GKS-050-series/GKS-050-0012): üretici ürün verisinde 1,27 mm grid, 0,5 mm uç, 0,78 mm gövde ve çalışma strokunda 1 N kuvvet belirtilir. Altı probun nominal toplamı 6 N'dur. Problar bilekliğe takılmaz. Kesin prob/yuva çizimi, tolerans, aşınma, temas kaplaması, ESD ve USB sinyal bütünlüğü henüz doğrulanmadı.

0,6 mm PCB'ye uygulanan prob yükü için temas alanının **karşı yüzünde aynı boyda, yalıtkan destek için boş alan** ayrıldı. Yalnız pad alanına bakarak kazanç hesaplanmadı. Proje hizalama hedefi toplam radyal hata ≤0,15 mm; 0,9 mm pad ve 0,5 mm uç arasında bu hatadan sonra 0,05 mm nominal pay kalır. Bu bir üretim toleransı doğrulaması değildir.

![Eski ve yeni servis alanı](preview/service-comparison.png)

## Geometrik kazanç ve doğrulama

- Native courtyard: 4,09 × 2,82 mm; çözümleyicide sınır başına 0,002 mm sayısal pay ile 4,094 × 2,824 mm.
- Eski temas alanı ve üç karşı yüz delik rezervi: 35,275108 mm².
- Yeni temas alanı ve tam karşı yüz destek rezervi: 23,122912 mm².
- İki yüzün modeldeki toplam rezerv farkı: **12,152196 mm²**. Bu değer tek bir sürekli boş alanın veya başarılı bütün kart yerleşiminin ölçüsü değildir.
- [Devre kontrolü](reports/candidate-check.json): 242 parça, 783 bağlı pin-net eşleşmesi, 241 değişmeyen footprint geometrisi/konumu; servis altı hattı ve firmware pin dizilimi korunur. KiCad ERC: 0 hata, 0 uyarı.
- [Yerleşim modeli](whole-board-cp/model-check.json): 189 giriş, 55 zorunlu giriş; gerçek MFF2 grubu, önceki yedi pin yakınlığı kuralı ve diğer 188 giriş korunur. Servis temaslarının sekiz yüz/yön seçeneğinde karşı destek de kontrol edildi.
- [Hata denemeleri](reports/negative-check.json): yanlış algılama hattı, eksik GND pedi, eklenmiş lehim pastası, eksik destek ve yanlış yüzde destek ayrı ayrı reddedildi.
- [Önceki yerleşim regresyonu](reports/prior-placement-regression.json): önceki 210/32 kartın kontrolleri geçer; dosyası değiştirilmedi.

[120 saniyelik serbest bütün kart araması](whole-board-cp/search-history.json) `UNKNOWN` ile bitti: geçerli çözüm bulunamadı ve imkânsızlık kanıtlanmadı. Yeni yerleşmiş PCB üretilmedi. Aynı aramayı değiştirmeden tekrarlamak yerine kamera/FFC ve pil bağlantısının gerçek geometrisi ile yükseklik düzeninin çözülmesi gerekir.

## Yeniden kontrol

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_service_candidate.py
python3 scripts/hardware/check_v11_service_model.py
python3 scripts/tests/test_v11_service_candidate.py
```

İlk oluşturma aracı `scripts/hardware/build_v11_service_candidate.py`, yerleşim model aracı `scripts/hardware/prepare_v11_service_placement.py`, görsel aracı `scripts/hardware/preview_v11_service_candidate.py` dosyalarındadır. Yeniden üretim sonrası netlist/ERC ve ilgili hash raporları yeniden alınmalıdır. Şema servis sayfası ve karşılaştırma görseli ekranda incelendi. Fiziksel numune, fikstür, USB aktarımı veya baskı kuvveti testi yapılmadı.
