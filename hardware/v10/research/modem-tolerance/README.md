# EG800Q azami gövde toleransı ile yerleşim

**U601 çevresindeki montaj alanı büyütüldü ve dört çakışma giderildi.** Kamera güç gruplarındaki 16 kondansatör yakınlığı korunur. Yeni sonuç **226 gerçek footprint içeride / 28 dışarıda**. Bu dosya yolları çizilmemiş KiCad incelemesidir; üretim PCB'si veya tam sığma onayı değildir.

[KiCad proje](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Tüm kart görünüşü](joint-placement/preview.png) · [Kamera bakır görünüşü](closeup.png) · [Modem kontrolü](tolerance-check.json) · [Bütün kart kontrolü](joint-placement/readback-check.json)

## Yapılan değişiklik

[Quectel EG800Q Hardware Design V1.1](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf), basılı sayfa 56, gövdeyi 17,7 ±0,2 × 15,8 ±0,2 × 2,4 ±0,2 mm verir. Sayfa 58 anakart bileşenleriyle 3 mm açıklığı lehimleme ve bakım için önerir. Kaynak çizim ve SHA256 [önceki araştırmada](../raised-board/sources.json) kayıtlıdır.

Yeni ayak izinde azami **16,0 × 17,9 mm** gövde etrafında her kenarda **3 mm** bırakılır. Courtyard çizgisinin merkez ölçüsü 22,00 × 23,90 mm; 0,05 mm çizgi kalınlığını içeren dış sınırı 22,05 × 23,95 mm'dir. Önceki dış sınır 21,85 × 23,75 mm idi. Bu nedenle bu uygulamadaki toplam artış her eksende **0,20 mm**'dir. Önceki araştırmadaki 0,15 mm asgari sınır farkından fazlası çizgi kalınlığından gelir; boşluk küçültülmedi.

Kartta 90° döndürülmüş U601'in dış montaj kutusu `[21,875; −0,925; 45,825; 21,125]` mm olur. Modem konumu, açısı, **109 padin mutlak konumu, boyutu, neti, maske ve pasta ayarları** eski devreyle aynı kaldı. Ayrı `RehberTolerance` kütüphanesi bu düzeltmeyi içerir; mevcut aktif elektrik kartı ve kütüphanesi değiştirilmedi.

512 yerleşim tarandı; 444 numaralı sonuç seçildi. Daha önce modem sınırıyla kesişen **L3, R403, R404 ve R405** alt yüzde yeniden yerleştirildi. Bunların devre bağlantıları aynı; toprak, akım döngüsü ve sinyal yolları çizilmiş veya doğrulanmış değildir. L3'ün eski mekanik tahsisi 1,2 mm azami gövde +0,2 mm lehim =1,4 mm'dir; alt yüzün mevcut 1,4 mm sınırına eşittir ve ilave tolerans payı yoktur. Çekirdek altı bakır/via kısıtı ve ısıl uygunluk hâlâ çözülmelidir.

## Korunan kontroller

- 254 footprint ve mantıksal pin-net eşleşmeleri mevcut incelemeyle tutarlı; yerleşmiş parçaların **943 padinin köşeleri** gerçek L-kart sınırında.
- Parça montaj kutuları birbirleriyle çakışmıyor. **3 RF karşı yüz alanı, 3 delik boşluğu, 5 yükseklik kuralı ve 2 motor bağlantı bölgesi** korundu.
- Sekiz kamera entegresinin **16 kondansatör çifti** aynı yüzde ve seçilen mesafe sınırları içinde: TXU yaklaşık1,153 mm, LDO1,271 mm, SCCB1,395 mm. Bunlar pad merkezleri arası geometrik mesafelerdir; bakır yol/empedans garantisi değildir.
- Başarısız tek-denemeli arama mevcut PCB/raporu değiştirmiyor; 9 yerel kütüphane yolu çözülebiliyor. İki görsel incelendi.

28 dış footprint'in 25'i gerekli pasiflerdir: [liste](remaining-passives.csv). J2/J701/U604 ise yalnız aday montaj kutularıyla temsil edilir; eski gerçek footprint'leri dışarıda kalır. Önceki 229/25 sonucuna göre üç parça daha dışarıda: yeni montaj şartının maliyetidir, devreden çıkarılmadılar.

## Doğrulama sınırı

Courtyard kartın dışına taşar; kutuların kendi aralarında çakışmaması tam kasa/bakım erişimi onayı değildir. Modemin azami gövde yüksekliği 2,6 mm; ayrıca varsayılan 0,15 mm lehim kullanılırsa mevcut kart üstü3,2 mm referansında üst kot5,95 mm olur. [Sonraki mekanik güncelleme](../../../../mechanical/v11/modem-envelope/README.md) azami modem kutusunu kasa STL modeline aktardı ve kapak/pil açıklıklarını denetledi. Diğer parça kutuları bu PCB yerleşimiyle eşleşmiyor; bütün Z yığılması henüz kontrol edilmedi.

Kamera şekli hâlâ OV3660 mekanik adayı, aktif kamera beslemesi/firmware'i ise OV2640 içindir. FFC, pil paketi, antenler, düğme basıcıları, kablo tutucuları, hoparlör hacmi ve tam devre yönlendirmesi açık. Motor geçişlerinin önceki mekanik raporu daha eski `passive-pool` koordinatlarını kullanır. **47 × 41 × 9,85 mm / kordon dahil ≤60 g hedefi; gerçek ağırlık ve pil süresi henüz doğrulanmadı.**

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_modem_tolerance.py
python3 scripts/hardware/pack_v11_joint.py --modem-tolerance --trials 512
python3 scripts/hardware/check_v11_joint.py --modem-tolerance
python3 scripts/hardware/check_v11_camera_cells.py --modem-tolerance
python3 scripts/hardware/check_v11_modem_tolerance.py
python3 scripts/hardware/preview_v11_joint.py --modem-tolerance
python3 scripts/hardware/preview_v11_camera_cells.py --modem-tolerance
```
