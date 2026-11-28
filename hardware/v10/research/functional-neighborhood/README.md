# Koşulları koruyan bölgesel PCB yerleşimi

**47 × 41 × 9,85 mm kasa hedefi için yönlendirilmemiş KiCad incelemesidir. Üretim kartı değildir.** Kristal/GNSS koşullu önceki 199/55 yerleşimi, aynı problem ve parça geometrileriyle **205 gerçek footprint içeride / 49 dışarıda** olacak şekilde iyileştirildi.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Görünüş](joint-placement/preview.png) · [Kalan parçalar](remaining-parts.csv).

254 footprint'in değerleri, yerel pad geometrileri, netleri ve montaj sınırları korundu. İçerideki 901 padin kart sınırı kontrolü geçti. C101, C208, C211, R106, R107, R204 ve R302 içeri alındı; C604 dışarıya taşındı. Net kazanç altı parçadır. C604 dahil dışarıdaki 46 R/C tam devre için gereklidir. Diğer üç dış footprint J2/J701/U604, içeride yalnız aday montaj kutularıyla temsil edilir; kesin arayüzler tamamlanmış değildir.

## Arama yöntemi

[Önceki problem](../clock-gnss-placement/whole-board-cp/problem.json) baytları değiştirilmeden kopyalandı. Bir bölgeye dokunan gruplar serbest bırakıldı; başlangıçta yerleşmiş diğer grupların konumları/yönleri sabitlendi. Serbest bırakılan gruplar özgün kurallar içinde her yere hareket edebilir. Daha önce dışarıda kalan R/C'ler de yer aramaya katılır. Algoritmadaki “optional” ifadesi BOM'dan çıkarılabilecek parça anlamına gelmez.

| Arama | Sabit / serbest giriş | Yerleşen ek R/C | Süre sınırı |
|---|---:|---:|---:|
| Her iki yüzde alt bölge | 87 / 63 | 93 → 94 | 120 s |
| Alt yüzde üst-sağ bölge | 81 / 70 | 94 → 99 | 120 s |

Her iki sonuç `FEASIBLE`; optimum kanıtlanmadı. İkisi de 1 µm hesaplama ızgarası kullanır; bu üretim toleransı değildir. İkinci sonuç KiCad'e aktarıldı. 57 zorunlu giriş iki aramada da korunur. Kaynak, başlangıç çözümü, sabit girişler ve sonuç SHA-256 değerleri [arama dosyalarında](whole-board-cp) saklanır. Aynı süre sınırı başka çalıştırmada aynı sonucu garanti etmez.

## Denetimler ve sınırları

- [Native KiCad kontrolü](joint-placement/readback-check.json): 205/49, 901 pad, sıfır montaj kutusu çakışması; RF ve deliklerin karşı yüz alanları, beş yükseklik/yüz ve iki motor çıkış kuralı.
- [Önceki kartla karşılaştırma](refinement-check.json): 254 parçanın geometrisi ve netleri, dokuz sabit native parça, 30 güç çifti, 16 kamera çifti ve altı LTE kondansatörü korunur.
- [Kristal/GNSS kontrolü](functional-check.json): yedi aynı yüz pin çifti ve 2 mm montaj sınırı açıklığı korunur. Sayısal yakınlık eşikleri projenin varsayımıdır; gerçek iz uzunluğu değildir. [Yakın görünüş](functional-preview.png) kesikli ölçü çizgileri gösterir, bakır yollar göstermez.
- [Alt bölge](neighborhood-bottom-check.json) ve [üst-sağ bölge](neighborhood-back-upper-check.json): aynı problem, değiştirilmemiş sabit koordinatlar ve azalmayan yerleşen parça sayısı.

Kamera rezervi önceki koşullu çizime dayanır; IADIY kamera adayı için onay değildir. Tam devre, kalan bypass/RTC/RF yerleşimi, bağlantı yolları, antenler, tüm yükseklikler, kasa ile güncel eşleşme, 60 g ve pil ömrü henüz doğrulanmadı. Aktif elektrik PCB'si, firmware ve mekanik CAD bu çalışmada değiştirilmedi.

Yeniden denetleme:

```sh
source scripts/env.sh
python3 scripts/hardware/check_v11_neighborhood.py --name bottom
python3 scripts/hardware/check_v11_neighborhood.py --name back-upper
python3 scripts/hardware/check_v11_functional_placement.py --review-folder functional-neighborhood
python3 scripts/hardware/check_v11_joint.py --compact-power --review-folder functional-neighborhood
python3 scripts/hardware/check_v11_power_cells.py --compact-power --review-folder functional-neighborhood
python3 scripts/hardware/check_v11_camera_cells.py --compact-power --review-folder functional-neighborhood
python3 scripts/hardware/check_v11_lte_bypass.py --compact-power --review-folder functional-neighborhood
python3 scripts/common/check_v11_refinement.py --baseline clock-gnss-placement --review-folder functional-neighborhood
```

Sonraki yerleşim çalışmaları için [doğrulanmış başlangıç çözümü](whole-board-cp/verified-feasible-hint.json) 57 zorunlu + 99 R/C girişi içerir. 46 R/C ve üç kesin arayüz footprint'i henüz dışarıdadır.
