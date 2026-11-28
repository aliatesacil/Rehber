# Servis delikleri ve alt yüz yüksekliği düzeltmesi

**Sonraki denetim:** Bu incelemenin üç düğmesi de alt yüzde kalmıştı. [Güncel beş yükseklik kurallı çalışma](../switch-clearance/README.md) bu eksikliği giderir; 223 içeride / 31 dışarıda sonucu verir. Aşağıdaki 221/33 sonucu geçmiş karşılaştırmadır.

Önceki OV3660 şekil denemesindeki **230 içeride / 24 dışarıda** sonucu eksik montaj kuralları içeriyordu. Servis bağlantısı J201'in üç deliği karşı yüzdeki LTE montaj alanına geliyordu. U202 ve U501 alt yüze konmuştu; bu iki paketin montaj yüksekliği mevcut alt yüz bütçesine uymuyor.

Yeni incelemede **221 gerçek footprint içeride, 33 dışarıda**. Toplam 254 eleman korunur. Bu daha düşük sayı, iki yeni fiziksel kısıtın uygulanmasının sonucudur; önceki sayı tamamlanmış yerleşim olarak kullanılmamalıdır.

- [KiCad projesi](joint-placement/joint-xy-review.kicad_pro), [PCB](joint-placement/joint-xy-review.kicad_pcb), [görünüş](joint-placement/preview.png).
- [Önce/sonra bağımsız kontrol](before-after.json), [kurallar](constraints.json), [pin/net, alan ve pad kontrolü](joint-placement/readback-check.json).

## Uygulanan kurallar

J201'in üç adet 0,9906 mm deliği gerçek KiCad padlerinden okunur. Her deliğin etrafında 0,25 mm pay içeren kare kutu karşı yüzde ayrılır. Pay mevcut proje dosyasının delik açıklığı kuralından alınır. Çevrim, döndürme ve yüz değiştirme gerçek KiCad geometrisiyle hesaplanır; denetleyici kaydedilmiş PCB'den yeniden okur. Bu kutularda karşı yüzde parça veya kamera rezervi bulunamaz. İnceleme kartı yolsuzdur; bu çalışma bütün katmanların yönlendirilmiş bakır açıklığı kontrolü değildir.

[TPS3808 veri sayfasındaki](https://www.ti.com/lit/ds/symlink/tps3808.pdf) U202 DBV0006A ve [TPS7A02 veri sayfasındaki](https://www.ti.com/lit/ds/symlink/tps7a02.pdf) U501 DBV0005A paketleri azami 1,45 mm yüksekliktedir. 0,15 mm varsayımsal lehim/montaj payıyla 1,60 mm tahsis gerekir. PCB alt düzlemi 2,60 mm, kasa tabanı üstü 1,00 mm ve varsayılan boşluk payı 0,20 mm olduğundan alt yüzde bileşene 1,40 mm kalır. İki parça bu nedenle yalnız üst yüzde aranır. Bu hesap gerçek montaj toleransının onayı değildir.

## Kontrol sonucu

80 sıralama denendi; en iyi sonuç 22 numaralı denemedir. 933 padin sınır köşeleri, bütün elektrik net eşleşmeleri, üç RF ve üç delik karşı yüz rezervi denetlendi. Önceki kartta üç delik-rezerv çakışması ve iki yükseklik ihlali bulundu; yeni kartta bu beş ihlal yoktur. Yeni kuralların delik alanı maliyeti yaklaşık 6,678 mm²'dir. Toplam alan açığı hâlâ sıfırdır; boş alanın dağılımı kalan parçaların yerleşimini sağlamaz.

J201 artık üst yüzde, sol kolun iç ucundadır. Servis fikstürünün gövdesi, pinlerinin kartın öteki tarafına uzanması, kasaya erişimi ve kullanım kuvveti henüz modellenmedi. Kare delik rezervi bunların yerine geçmez. KiCad'da inceleme PCB'sinin bakır yolları yoktur; aktif elektrik kartı değiştirilmedi.

**Bütün parçaların yükseklik denetimi tamamlanmadı.** Bu ek yalnız iki doğrulanmış paket yüksekliği kuralını uygular. Kapasitörlerin kesin parça kodu, lehim/tolerans yığını, kablolar, antenler, düğme aktüatörleri, şarj tutucusu ve ses haznesi açık kalır. OV3660 adayının mevcut 1,3 V devre ve kamera firmware'iyle uyumsuzluğu da devam eder. J2, J701 ve U604 hâlâ elektrik parçası yerine alan kutularıyla incelenir. Tam kasa sığması, kullanılabilirlik veya üretim hazırlığı iddia edilmez.

## Yeniden üretme

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --assembly-clearance --trials 80
python3 scripts/hardware/check_v11_joint.py --assembly-clearance
python3 scripts/hardware/check_v11_assembly_clearance.py
python3 scripts/hardware/preview_v11_joint.py --assembly-clearance
```

Önce/sonra kontrolü önceki OV3660 inceleme dosyasını da okur. Eski sonuç karşılaştırma için tutulur; daha sonraki yerleşim çalışması yeni delik ve yükseklik kurallarını kullanmalıdır.
