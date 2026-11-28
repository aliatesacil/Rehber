# 47 × 41 × 9,85 mm için daha küçük güç grupları

**Daha yeni çalışma:** [Grupları birlikte hareket ettiren varyant](../power-groups-refined/README.md) 210 içeride / 44 dışarıda sonucuna ulaştı. Buradaki 200/54 dosyası karşılaştırma başlangıcı olarak korunur.

**200 gerçek footprint içeride, 54 dışarıda; tam devre henüz sığmadı.** Şarj, üç diğer güç grubu, kamera beslemeleri, modem beslemeleri ve servis bağlantısı aynı KiCad ön yerleşiminde birlikte bulunuyor. Bu inceleme, gerekli parça gruplarının birlikte yerleşmesi açısından ilerlemedir; önceki 233/21 çalışması dört güç grubunun yeni koşullarını içermediğinden sayılar doğrudan başarı karşılaştırması değildir.

[KiCad ön yerleşimi](joint-placement/joint-xy-review.kicad_pcb) · [Proje](joint-placement/joint-xy-review.kicad_pro) · [Dışarıdaki 51 R/C](remaining-passives.csv). Diğer üç gerçek footprint J2, J701 ve U604'tür; içerideki turuncu kutular bunların henüz elektriksel olarak uygulanmamış aday arayüzleridir. Paket klasörlerini birlikte tutun; on göreli ayak izi kütüphanesi denetlendi.

![İki yüzün yerleşimi](joint-placement/preview.png)

## Değişiklik

29 güç parçasının ayak izleri, netleri, değerleri ve 30 yakınlık sınırı korunarak göreli konumları yeniden hesaplandı. C1, U1'in karşı yüzünde; C25 küçük PMID ve C12 küçük çıkış kondansatörleri ilgili büyük kondansatörlerden daha yakındır. [Bağımsız karşılaştırma](comparison-check.json) gerçek KiCad pedlerini ve montaj avlularını okur.

| Grup | Önceki çevre kutusu (mm) | Yeni çevre kutusu (mm) |
|---|---:|---:|
| U1 / BQ25628 | 10,189 × 9,464 | 9,679 × 7,554 |
| U2 / TPS63811 | 9,204 × 9,324 | 8,314 × 6,854 |
| U3 / TPS22992 | 6,094 × 4,934 | 4,119 × 3,859 |
| U4 / TPS62840 | 7,544 × 5,709 | 6,454 × 4,439 |

Kutuların toplam alanı 255,383284 → 174,643849 mm² oldu. **Fiziksel parça alanı azalması sıfırdır.** Bu fark kullanılabilir bağlantı alanı veya bütün PCB için kazanç garantisi değildir. Eski U2'nin yuvarlanmış rezervi gerçek avludan 1 µm büyüktür; karşılaştırma bunu açıkça kaydeder.

![Gerçek pedlerle dört grup](power-cells.png)

Üretici kaynakları ve sayısal tasarım tercihlerinin ayrımı [önceki güç grubu çalışmasında](../power-groups/README.md#üretici-koşullarının-uygulanması) korunur. Yollar, via'lar, düşük empedanslı toprak dönüşleri ve bobin akım/ısı yeterliliği henüz doğrulanmadı.

## Arama ve doğrulama kapsamı

Yerel CP-SAT araması, her grubun genişlik + yüksekliğini; değişmeyen avlular, 10 µm merkez ızgarası, dört dönüş ve 30 mesafe koşuluyla küçültür. Öklid mesafeleri içte kalan 16 kenarlı çokgen ve 2 µm ek payla kısıtlandı; gerçek uzaklıklar sonradan KiCad'dan tekrar ölçüldü. Yerel OPTIMAL yalnız bu sınırlı ayrık modele aittir; fiziksel minimum alan veya yönlendirilmiş kart optimumu değildir.

Tam kart modelinde 53 zorunlu giriş ve 149 ayrıca gerekli R/C bulunur. 512 denemelik ilk birleşik aramada servis bağlantısı dışarıda kaldı. Kısmi başlangıçtan alınan 52 yüz/dönüş seçeneği sabitlenerek ve grup konumları 100 µm ızgarasına sınırlandırılarak zorunlu 53 girişin tamamı 21,97 saniyede yerleşti: [sonuç](whole-board-cp/solution-essential-grid.json). Bu aşamanın sabit sıfır amaç fonksiyonunda OPTIMAL olması, tam parça listesinin en iyi yerleşimi demek değildir. Daha önceki 1 µm/120 saniye UNKNOWN ve ilk başarısız denemeler korunur; imkânsızlık kanıtı değildir.

102 gerçek yerleşmiş parça ve toplam 108 zarf sabit tutularak kalan R/C arandı. Süre sınırlı CP-SAT 71, altı deterministik sezgisel sıralama 98 R/C yerleştirdi. Sonuncusu bağımsız çakışma/pad kontrolünden sonra uygulandı; [sonuç](cp-sat/heuristic-result.json), [uygulama](cp-sat/apply-check.json), [önce/sonra denetimi](solver-readback-check.json). Yeniden çalıştırma 98 koordinatı ve 51 eksik parçayı aynen üretti. `joint-xy.json` içindeki tarihsel `passive_cp_sat` alanı gerçek yöntem adını ayrıca taşır; uygulanan R/C çözümü CP-SAT sonucu değildir.

Son kaydedilen PCB'de 254 footprint'in pin/net ve pad geometrisi korunur. 891 yerleşmiş pad gerçek L biçimli kart sınırındadır; aynı yüz kutu çakışması yoktur. 30 güç yakınlığı, 16 kamera çifti, altı LTE kondansatörü, 109 sabit modem pedi, üç RF karşı yüz alanı, üç servis deliği karşı yüz alanı, beş yükseklik/yüz kuralı ve iki motor çıkış bölgesi kontrol edildi. [Genel kontrol](joint-placement/readback-check.json) · [Güç](power-pair-check.json) · [Kamera](bypass-check.json) · [LTE](lte-bypass-check.json).

Tam 9,85 mm Z yığını ve mekanik model son konumlarla eşleşmez. U201 merkezi artık (36,827; 16,627) mm'dir. Kamera adayı/aktif kamera devresi uyuşmazlığı, üç arayüzün gerçek pin/land eşleşmeleri, antenler, tam bakır bağlantıları, 60 g ve pil ömrü açık kalır. Bu dosya üretim PCB'si değildir. Aktif elektrik PCB'si, firmware ve kasa CAD'i bu incelemede değiştirilmedi.

## Yeniden denetleme

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_power_compaction.py
python3 scripts/hardware/check_v11_joint.py --compact-power
python3 scripts/hardware/check_v11_camera_cells.py --compact-power
python3 scripts/hardware/check_v11_lte_bypass.py --compact-power
python3 scripts/hardware/check_v11_power_cells.py --compact-power
python3 scripts/hardware/check_v11_ldo_packing.py --compact-power --result heuristic-result.json
python3 scripts/common/solve_v11_passive_heuristic.py hardware/v10/research/power-groups-compact/cp-sat/problem.json --output heuristic-reproduction.json
```

Yerel çözüm problemleri/sonuçları `../power-groups/charger-compaction` ve `u2-compaction`–`u4-compaction` klasörlerindedir. OR-Tools 9.14.6206 kullanıldı. İlk `repair_hint` denemesi OR-Tools içinde abort verdi; log saklandı, PCB yazılmadı ve bu seçenek kaldırıldı. Başarılı bütün-kart uygulamasında KiCad'ın oluşturduğu geçici `.kicad_pro` dosyası temizlemeyi engelledi; PCB/JSON zaten kaydedilmişti. Denetim dosyası yeniden oluşturulup bağımsız kontroller tamamlandı; olay [uygulama kaydında](whole-board-cp/apply-check.json) belirtilir.

Bir sonraki yerleşim adımı, zorunlu grupların şu anki yüz/dönüş/konumlarını birlikte serbestleştirerek kalan R/C için alan açmaktır. Yakınlık ve montaj koşulları korunmalı; count artışı tek başına elektriksel yeterlilik sayılmamalıdır.
