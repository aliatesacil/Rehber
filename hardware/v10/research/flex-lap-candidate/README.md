# Tam devrede dar pil bağlantısı adayı

**Güncel hedef 47 × 41 × 9,85 mm, tek asimetrik kordon dahil ≤60 g. Bu klasör inceleme adayıdır; tam yerleşim, üretim veya fiziksel çalışma doğrulanmadı.**

`rehber-pico1.kicad_sch` ve `rehber-pico1.kicad_pcb` KiCad 9'da açılır. Önceki WSON supervisor adayındaki **242 parça ve 784 bağlı pin–net** korunur. Yalnız J2 pil bağlantısı, üç temaslı özel lehimli bindirme alanına çevrilmiştir: **1 BAT_PACK, 2 GND, 3 BAT_NTC**. Diğer 241 footprint'in geometrisi, konumu ve netleri değişmez. Şema ERC: **0 hata / 0 uyarı**. Kart yolları tamamlanmamıştır; bu sonuç PCB DRC veya çalışır cihaz onayı değildir.

Bu J2, [iki katmanlı esnek devre incelemesindeki](../battery-flex-2layer/README.md) alt yüz temaslarıyla aynı koordinat sisteminde eşleşir. Ana kart konumu X=28,8078, Y=23,675 mm'dir. Soketli BM25 arayüzü bu adayda kullanılmaz; aktif/orijinal kartların J2'si değiştirilmedi. Hazır bir korumalı pil, üreticinin kabul ettiği lehim süreci veya bakım yöntemi seçilmiş değildir.

## Koridor ve montaj alanı

Kamera için önceki **provisional OV3660** gövde/boyun/uç alanları birbirlerine göre sabit tutularak Y yönünde **0,30 mm** kaydırıldı. Bu elektriksel kamera değişikliği değildir: mevcut devredeki OV2640/M0031 ile farklı adayın mekanik çiziminin eşdeğerliği hâlâ doğrulanmalıdır. Lens, pencere, odak, kamera çıkış kablosu ve J701 bağlantısı kesinleşmedi.

Pil esnek devresi Y yönünde **0,125 mm** kaydırıldı. 4,6 mm nominal genişlik, her kenarda 0,1 mm kesim ve her yönde 0,1 mm yerleştirme varsayımıyla **5,0 mm** olarak ayrıldı. Sadece J2'nin kutusu değil, bükülmüş kablonun tüm üst izdüşümü üst yüzde engeldir. Düz lehim ucu altında karşı yüzde ayrıca montaj desteği alanı ayrılmıştır.

| Alan / açıklık | Modeldeki değer |
|---|---|
| FPC tolerans zarfı | X=16,000…34,508; Y=21,175…26,175 mm |
| Alt yüz montaj destek alanı | X=28,057…34,508; Y=21,175…26,175 mm |
| FPC ile modem montaj rezervi | 0,050 mm |
| FPC ile kamera kuyruk rezervi | 0,100 mm |
| Kaydırılmış kamera rezervi ile mevcut kasa içi XY sınırı | en az 0,575 mm; yalnız nominal XY hesabı |
| Üst / alt yüzde sabit alanlardan sonra boş alan | 193,351 / 890,046 mm² |
| Taşınacak bütün parçaların gereken en küçük toplam alanı | 1074,530 mm² |
| Yalnız alan hesabındaki pay | **8,866 mm²**; yerleşebilirlik veya bakır yol alanı garantisi değildir |

Karşı yüz desteği varsayımsal ve zorunludur; montaj kuvveti, yalıtkan desteğin kalınlığı ve çıkarılabilmesi doğrulanmadı. Model bütün kablo izdüşümünün altında parça yerleşmesini engeller. Kasa içi Z toleransları, pil koruma devresi ve çıkış kökü, gerilim giderme ve gerçek montaj sırası tamamlanmadı. Bu aday, önceki 0,15 mm dar koridor sorununa koşullu bir çözüm gösterir; **cihazın tamamının sığdığını göstermez**.

## Bütün kart denemesi

`whole-board-cp/problem.json`: önceki 188 giriş / 55 zorunlu grup, sekiz işlevsel yakınlık kuralı, servis desteği, RF karşı yüz alanları, motor çıkış bölgeleri ve diğer kısıtlar korunur. J2 artık gerçek temas geometrisidir; J701 hâlâ kesinleşmemiş kutudur. Yazılımın “optional” dediği bağımsız R/C'ler devrede zorunludur; dışarıda kalmaları tam yerleşimin başarısız olduğu anlamına gelir.

- 1 µm koordinatlı, bütün parçaları yerleştirmeye çalışan 60 saniyelik arama: **UNKNOWN**, geçerli çözüm yok.
- Önce 55 zorunlu grubu yerleştiren 50 µm ızgaralı 60 saniyelik arama: **UNKNOWN**, geçerli çözüm yok.

Süre dolması olanaksızlık ispatı değildir. Çözücü çıktısından ana karta yerleşim uygulanmadı. Önceki 210 içeride / 32 dışarıda incelemesi de yeni kablo rezerviyle uyumlu kabul edilemez. Aynı değişmemiş aramayı yeniden çalıştırmak yerine kamera/pil/montaj arayüzlerinin gerçek boyutları ve daha küçük yerleşim grupları üzerinde çalışılmalıdır.

![Sabit alanların karşılaştırması](preview/corridor.png)

`reports/candidate-check.json` native 241 değişmez footprint'i, bütün pin/netleri, şema netlistini, kütüphaneleri, sabit alanları ve önceki işlevsel kuralları denetler. `manifest.json` ve problem dosyası kaynak SHA256 değerlerini kaydeder. Yeniden üretim: `source scripts/env.sh`; `python3 scripts/hardware/build_v11_flex_lap_candidate.py`; KiCad ile XML netlist ve ERC dışa aktarımı; `python3 scripts/hardware/check_v11_flex_lap_candidate.py`. Görsel: `python3 scripts/hardware/preview_v11_flex_lap_candidate.py`.

Pil, akım/ısıl dayanım, eSIM/IMEI, antenler, OCR, ağırlık ve çalışma süresi bu değişiklikle fiziksel olarak doğrulanmış değildir. Firmware pin dizilimi değişmemiştir; yeni firmware derlemesi gerektiren bir değişiklik yapılmadı.
