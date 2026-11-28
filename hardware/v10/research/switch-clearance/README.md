# Düğme yüksekliği düzeltilmiş yerleşim

Sonraki [motor bağlantısı incelemesi](../motor-egress/README.md), sol/sağ lehim pedlerine kenar konumu kısıtı ekler. Aşağıdaki sonuç bu ek kısıttan önceki karşılaştırmadır.

**Güncel sonuç: 223 gerçek footprint içeride, 31 dışarıda.** Hedef 47 × 41 × 9,85 mm ve kordon dahil en fazla 60 g. Bu çalışma üretim PCB'si veya tamamlanmış devre değildir.

- [KiCad projesi](joint-placement/joint-xy-review.kicad_pro), [PCB](joint-placement/joint-xy-review.kicad_pcb), [görünüş](joint-placement/preview.png).
- [Önce/sonra delik ve yükseklik kontrolü](before-after.json), [bağımsız PCB kontrolü](joint-placement/readback-check.json).
- [Beş yükseklik kuralı](constraints.json), [düğme çizimi kaydı](source.json).

## Fiziksel düzeltme

Önceki 221/33 çalışmasında SW1, SW201 ve SW202 alt yüzdeydi. [Omron B3U-1000P çizimi](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf), sayfa 2, düğmenin basılmamış toplam yüksekliğini 1,60 +0,15/−0,10 mm verir. Gövdenin ayrı 1,20 mm ölçüsü tüm düğmenin yüksekliği değildir. Bu kural elektrik arayüzü belgesinde zaten yazılıydı; yerleştirme aramasına aktarılmamıştı.

Azami 1,75 mm yüksekliğe varsayımsal 0,15 mm lehim payı ekleyince 1,90 mm tahsis gerekir. Alt yüzdeki 1,40 mm bütçeyi 0,50 mm aşar. Yeni incelemede üç düğme yalnız üst yüzde aranır. Önceki U202/U501 kuralları, üç servis deliğinin karşı yüz rezervleri ve üç RF rezervi korunur. Kasa tabanında bu düğmeler için bir çıkıntı/delik istisnası tanımlanmadı.

## Yerleştirme ve kontrol

Arama, yalnız üst yüze sığabilen parçaları önce yerleştirir; ardından servis/RF bağlantıları ve diğer parçalar gelir. Boş dikdörtgenlerin dört köşesi ve dört sıralama ölçütü denenir. Seçimde önce bütün entegre, düğme ve bağlantıların içeride olması aranır. Dışarıda kalan direnç/kondansatörler de devrenin zorunlu parçalarıdır; kaldırılmadılar.

160 denemede seçilen sonuç 124 numaralıdır. 254 footprint ve bütün mevcut pin/net eşleşmeleri korunur; 937 padin köşeleri gerçek PCB sınırına göre kontrol edildi. Montaj kutusu çakışması ve kontrol edilen beş parçanın alt yüz ihlali yoktur. Önceki çalışmadaki üç düğme ihlali bağımsız KiCad okumasıyla gösterilir.

31 dış footprint'in 28'i yerleşemeyen pasiflerdir. J2, J701 ve U604 ise mevcut büyük pinli parçaları dışarıda tutulan, kart üzerinde yalnız daha küçük aday kutularla temsil edilen arayüzlerdir. Bu kutular elektriksel bağlantı çözümü değildir. Aktif elektrik kartı ve firmware değiştirilmedi; inceleme kopyasının eski bakır yolları kaldırılmıştır.

## Açık işler

Düğmelerin üst yüze alınması, kasa basıcılarını tasarlamaz. Basıcı erişimi, yanlışlıkla basılma, strok/durdurucu, kuvvetin PCB'ye aktarılması ve conta henüz modellenmedi. Mevcut kasa STL'si bu yeni XY düğme konumlarıyla eşlenmiş değildir. Diğer bütün parçaların yükseklikleri, antenler, kablolar, hoparlör haznesi, bypass yakınlığı ve yollar da tamamlanmalıdır. Kamera şekli hâlâ önceki OV3660 araştırma adayına aittir; A182 bu karta geçirilmedi. Fiziksel numune, gerçek ağırlık veya pil ömrü ölçümü yoktur.

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --switch-clearance --trials 160
python3 scripts/hardware/check_v11_joint.py --switch-clearance
python3 scripts/hardware/check_v11_assembly_clearance.py --switch-clearance
python3 scripts/hardware/preview_v11_joint.py --switch-clearance
```
