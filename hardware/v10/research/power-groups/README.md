# Dört güç devresinin birlikte yerleşimi

**Tarihsel çalışma:** [Yeni kompakt varyant](../power-groups-compact/README.md) dört grubun geometrisini yeniden düzenleyip tüm zorunlu grupları aynı ön yerleşime aldı: 200 içeride / 54 dışarıda. Aşağıdaki başarısız aramalar eski şablonlara aittir; tam devre yeni varyantta da henüz sığmadı.


47 × 41 × 9,85 mm hedefinde, güç elemanlarını birbirinden bağımsız kutular olarak yerleştirmek yeterli değildir. Bu çalışma U1–U4 ile 25 destek parçasını dört gruba toplar: **29 gerçek footprint, 30 pin yakınlık koşulu**. Her grup iki yüz ve dört dönüş için üretildi; 32 seçenek vardır. Ayak izleri, değerler ve netler küçültülmedi/değiştirilmedi.

**Bütün kart için geçerli yeni bir yerleşim bulunamadı.** Önceki LTE çalışmasının 233 içeride / 21 dışarıda sonucu korunur; bu dört yeni güç grubunu sağladığı anlamına gelmez. Aktif elektrik kartı, firmware ve kasa modeli değiştirilmedi. 60 g, pil ömrü, tam yönlendirme ve fiziksel çalışma hâlâ doğrulanmamıştır.

## KiCad'da incelenebilen çıktı

[29 parçalık güç grupları galerisi](gallery/power-groups-review.kicad_pcb), gerçek pedleri ve netleri içerir. Bu **tam devre veya 47 × 41 mm üretim PCB'si değildir**; yalnız dört grubun karşılaştırma görünümüdür. Üretim sınırı/Edge.Cuts, yollar ve bölgeler yoktur. C1 karşı yüzdedir. [Bağımsız galeri kontrolü](gallery/readback-check.json), 29 footprint'in kaynakla aynı olduğunu ve 30 pin koşulunu doğrular. On göreli kütüphane yolunu kullanır; paket içindeki kardeş araştırma klasörlerini birlikte tutun.

![Güç grupları](power-cells.png)

| Grup | Dahil edilen parçalar | Şablon kutusu (mm) |
|---|---|---|
| U1 / BQ25628 | L1, C1–C7, C25 | 10,189 × 9,464 |
| U2 / TPS63811 | L2, C8–C12 | 9,204 × 9,324 |
| U3 / TPS22992 | C13, C14, C18, R11, R12 | 6,094 × 4,934 |
| U4 / TPS62840 | L3, C19–C21, R14 | 7,544 × 5,709 |

Bunlar parçaların toplam gövde ölçüsü değil, seçilmiş göreli konumların kapsayan kutularıdır. Sayısal yakınlık hedefleri tasarım tercihidir; üretici garantisi değildir. Konum şablonları tek veya en küçük çözüm değildir.

## Üretici koşullarının uygulanması

[BQ25628, bölüm 11.1, sayfa 76](https://www.ti.com/lit/ds/symlink/bq25628.pdf): C25 küçük PMID bypass'ı C4'ten yakında tutuldu; C25'in GND pedi için de yakınlık kontrolü var. SYS, REGN, VBUS ve BAT kapasiteleri gruplanır. C1 bootstrap kondansatörü U1'in karşı yüzündedir. Üreticinin tarif ettiği iç katmandaki geniş SW bağlantısı, çoklu via ve toprak dönüşleri henüz çizilmedi.

[TPS63811, bölüm 11.1, sayfa 34](https://www.ti.com/lit/gpn/TPS63811): giriş/çıkış kapasiteleri ve L2 birlikte taşınır; küçük C12, diğer çıkış kapasitelerinden daha yakındır. [TPS22992, bölüm 12.1, sayfa 20](https://www.ti.com/lit/ds/symlink/tps22992.pdf) için giriş/çıkış ve kontrol pasifleri; [TPS62840, bölüm 11.1, sayfa 28](https://www.ti.com/lit/ds/symlink/tps62840.pdf) için giriş/çıkış, L3 ve VSET direnci birlikte tutulur.

Bu geometrik koşullar; kısa/geniş akım yollarını, düşük empedanslı GND dönüşünü, VOS'un SW'den ayrılmasını, termal tasarımı veya etkin kapasiteyi doğrulamaz. [Kaynak ve kapsam ayrımı](sources.json) · [Bütün şablonlar ve pin koşulları](cells.json).

## Bütün kart araması ve sınırları

1. İlk 512 deneme, her yüzde iki dönüşle tamamlandı; bir zorunlu ana grup yerleşmedi. Geçersiz PCB yayımlanmadı: [ilk sonuç](initial-search.json).
2. Dört dönüş ve karşı yüzdeki bootstrap boşluğundan türetilen ek yerleştirme noktalarıyla 512 deneme daha yapıldı. En iyi adayda U1 grubu eksikti: [sonuç](joint-placement/search-failure.json). Sonraki üç tanısal denemede U1'e öncelik verilince U1 yerleşti, başka zorunlu parçalar dışarıda kaldı. Güncel betikte bu öncelik bulunur; bu betikle 512 denemelik yeni bir sonuç iddia edilmez.
3. Yeni eşzamanlı CP-SAT modeli 202 hareketli giriş içerir: 53 zorunlu entegre/grup/arayüz ve 149 serbest R/C. Modem/kamera alanları, altı LTE kondansatörü, 16 kamera besleme çifti, RF/delik karşı yüz sınırları, motor bölgeleri ve önceki beş yükseklik/yüz kuralı korunur. Başlangıç denemesi 180 saniyede **UNKNOWN** döndü: [sonuç](whole-board-cp/solution.json).
4. Yalnız zorunlu grupları önce yerleştiren 120 saniyelik ara aşama da **UNKNOWN** döndü: [sonuç](whole-board-cp/solution-essential.json). Bu durum fiziksel imkânsızlık veya matematiksel INFEASIBLE kanıtı değildir; kullanılabilir koordinat dönmedi.

[Uygulama denetimi](whole-board-cp/apply-check.json) yeni çözüm uygulamadı. Mevcut LTE PCB dosyasının SHA-256 değeri korundu. Çözücünün karşı yüz çakışması, zorunlu bölgesi ve yerleşemeyen pasif davranışı iki küçük bağımsız örnekle sınandı: [kontrol](solver-smoke-check.json). Tam kart için başarılı çözüm uygulama dalı henüz çalıştırılmadı; bu dalın hazırlanmış olması doğrulanmış yeni bir PCB sayılmaz.

Bir sonraki adım, özellikle U1'in farklı göreli parça düzenlerini ve C1 için karşı yüz boşluğunu birlikte aramaktır. Sadece süreyi veya deneme sayısını artırmak yerine 10,189 × 9,464 mm sabit şablonun alternatiflerini değerlendirmek gerekir. Gerekli parçalar, montaj boşlukları ve üretici koşulları kaldırılmamalıdır.

## Yeniden üretme

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_power_cells.py
python3 scripts/hardware/build_v11_power_gallery.py
python3 scripts/hardware/check_v11_power_cells.py --gallery
python3 scripts/hardware/preview_v11_power_cells.py
python3 scripts/hardware/prepare_v11_ldo_packing.py --power-groups
python3 scripts/hardware/export_v11_power_solver.py
# OR-Tools 9.14.6206 kurulu ayrı Python ortamıyla:
python scripts/common/solve_v11_power_groups.py hardware/v10/research/power-groups/whole-board-cp/problem.json --seconds 180
# KiCad Python ortamıyla; çözüm yoksa mevcut dosyaları korur:
python3 scripts/hardware/apply_v11_power_solver.py
```

Bir FEASIBLE/OPTIMAL çözüm gerçekten uygulanırsa şu bağımsız kontroller ayrıca gereklidir:

```sh
python3 scripts/hardware/check_v11_joint.py --power-groups
python3 scripts/hardware/check_v11_camera_cells.py --power-groups
python3 scripts/hardware/check_v11_lte_bypass.py --power-groups
python3 scripts/hardware/check_v11_power_cells.py
```

Tam galeri bütün kartın yerini tutmaz; bütün kartın yalnız XY kontrolü de üretim onayı değildir.
