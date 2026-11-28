# Sabit nötr uzunluklu spiral dinamik FPC bölümü

25 Ekim 2026. Önceki düz boyun/sabit kuyruk varsayımındaki uzama gereğini karşılamak üzere, menteşeX'e paralel6,5mm genişlikte, YZ düzleminde şekil değiştiren bir spiral bölüm oluşturuldu. **Nötr çizgi13,261343mm**; iç uç kapakla döner, dış uç sabittir, iki uç teğeti de bağlantı yönünü korur. Bu yalnız dinamik bölümdür; gerçek kameraya veya sokete bağlanmış tam kablo değildir.

![Gerçek STL kesiti](section.png)

[CAD kaynak](../../../../mechanical/v23-dynamic-flex/rehber_dynamic_flex.scad), [sayısal model](screen.json), [bağımsız integral/şekil denetimi](independent-check.json), [native çakışmalar](native-check.json).

## Şekil ve uzunluk

Proje koordinatları: X25,2–31,7mm; menteşeYZ25,1/6,35mm; iç/dış uç yarıçapı1,5/2,7mm. Varsayılan toplam kalınlık0,10mm; bakır, dielektrik, yapıştırıcı veya kaplama seçilmedi.

`t∈[0,1]`, `r=1,5+1,2(3t²−2t³)+c sin²(πt)`. Toplam açısal sarım `T=2π+π/8−θ`; iç ucun açısı kapaklaθ değişir, dış uç açısı sabittir. `r'(0)=r'(1)=0` sayesinde iki uç yönü azimut teğetidir. Herθ için c, nötr yay uzunluğu sabit kalacak biçimde çözülür.

c∈[−0,2734;+0,2734]mm aralığı yeterlidir. Pozitif `dr/dt` ve yay uzunluğunun c'ye göre pozitif türevi için analitik sınırlar denetlendi; sarıma göre uzunluk artar. Uç açıların uzunluk işaretleri, ara değer ve monotonlukla0–45° boyunca tek ve sürekli şekil kökü verir. Bu, yalnız örnek pozlarda farklı boylarda kablolar çizmek değildir. Sonlu duyarlık integral hesabı aralık sertifikalı bir mekanik kanıt değildir.

93 açıda Gauss integrali ve ayrı8192 aralıklı Simpson integrali karşılaştırıldı; fark<1e−9mm.0/11,25/22,5/33,75/45° için beş kapalı, pozitif hacimli mesh üretilir. Mesh kesit istasyonları eşit nötr yay uzunluğundadır; çokgen yaklaşımı analitik eğriden<0,0002mm kısadır. Yaklaşık8,6199mm³ hacim bir kütle değildir; malzeme yoğunluğu ve bütün kablo bilinmiyor.

Örneklenmiş en küçük yerel nötr bükülme yarıçapı **1,5443mm**. Bu tedarikçinin izin verdiği dinamik yarıçap veya bakır yorulma/gerinim sınırı değildir. Finite kalınlıkta bakır katmanlar gerinim taşır; yalnız nötr çizginin uzunluğu korunur. Malzeme ömrü, termal/ter/şarj etkileri, self-contact, minimum gerçek bakır yarıçapı, katmanlar ve tutucular ayrıca doğrulanmalıdır.

## Yerleşim kapsamı

`native-check.json`, beş pozda dört sınıfı ayrı karşılaştırır: sabit/servo/batarya/pim/kavrama/sensör/guard birleşimi; mevcut tüm-modül kamera kutusu; mevcut taşıyıcı; kam. **Pozitif kesişimler çözülmüş veya izin verilen temas sayılmaz.** Kamera kutusu esnek alanları da tam yüksekliğiyle kaplayan eski konservatif kutudur; yeni gerçek kamera/FPC datumları yokken bu kutu silinmedi. Taşıyıcıda olası port, mukavemet ve montaj tasarımı gerektirir. Bu pilotlar sürekli çakışmasız hareket kanıtı değildir.

| Beş pozdaki nominal pilot | Sonuç |
|---|---|
| Sabit/servo/batarya/pim/kavrama/sensör/guard birleşimi | 5 boş kesişim |
| Kam | 5 boş kesişim |
| Eski tüm-modül kamera kutusu | 5 malzeme çakışması;1,324–2,343mm³ |
| Değişmemiş taşıyıcı | 5 malzeme çakışması;1,746–1,907mm³ |
| Yeni portlu taşıyıcı | 5 boş kesişim |

Dinamik bölümün analitik küresel sınırı X25,2–31,7;Y22,35–27,85;Z3,60–9,10mm'dir; yalnız bu bölüm kapalı47×41×9,85mm sınırında kalır. Bütün montajın sığması bu sonuçtan çıkmaz.

## Taşıyıcı geçişi adayı

[`carrier-port.scad`](../../../../mechanical/v23-dynamic-flex/carrier-port.scad), eski taşıyıcıdan X25,05–31,85mm boyunca R1,3–2,9 halka geçişini çıkarır. Ayrı [portlu montaj incelemesi](../../../../mechanical/v23-dynamic-flex/assembly-ported.scad) eski tam kamera kutusunu kırmızı/şeffaf tutar. Kamera kutusuyla kalan çakışmalar görünür; gerçek modül sığdı sayılmaz.

Bölümün her noktası nötr çizgiden en çok0,05mm uzaktadır; nötr r1,5–2,7 ve sabitX genişliği sayesinde bu halka portun içinde sürekli hareket boyunca kalır.96kenarlı dış port apotemiyle nominal en küçük açıklık>0,148mm; bu üretim toleransı değildir. Export edilmiş taşıyıcı kapalı ve ortak kenarlar üzerinden tek bağlı yüzey bileşenidir. Cam bağlantısının X≥33,1mm bölgesi portun X≤31,85mm kesimiyle değiştirilmez. Port nominal olarak29,8605mm³ taşıyıcı hacmi kaldırır; malzeme/kütle kazancı iddiası değildir. Bu topoloji, mukavemet veya yorulma garantisi değildir. Sonuç `port-check.json` içindedir.

Native pilot, değişmemiş taşıyıcı ve kamera kutusuyla çakışmaları ayrıca saklar. Port yalnız taşıyıcı çakışmasını ele alır; kamera/flex gerçek datumlarını, tam bağlantı ve kasaya tüm sığmayı çözmez. Portlu kaynak, önceki v20/v22 taşıyıcılarını değiştirmez.

Uç kabloları,24 hattın dönüş yolları/empedansı/akımı, statik yön geçişleri, fan-out, soket girişi, takviye, kilit erişimi, strain relief ve PCB kesiti yoktur. Ana gövdenin altında gizli bir kablo/batarya çıkıntısı varsayılmadı. Önceki kamera/FPC alan rezervlerinden **0mm²** düşüldü. Aktif KiCad ve firmware korunur; kamera/taşıyıcı geometrisi bu aday için değiştirilmedi.

Tam358parça sığması,≤60g, sıkışma güvenliği, enerjisiz tutma, dayanıklılık, ergonomi, pil süresi ve gerçek nabız/SpO₂ ölçümü açık kalır. Bu aday yalnız önceki kablo sorununu çözmeye yönelik bir geometrik başlangıçtır.

## Tekrar üretme

NumPy/trimesh/CairoSVG Python ile sırasıyla:

```sh
.tools/placement-python/bin/python scripts/hardware/build_dynamic_flex_spiral.py
.tools/placement-python/bin/python scripts/hardware/audit_dynamic_flex_spiral.py
.tools/placement-python/bin/python scripts/hardware/render_dynamic_flex_spiral.py
.tools/placement-python/bin/python scripts/mechanical/check_dynamic_flex_spiral.py
```

Native denetleyici OpenSCAD2021.01 kullanır; çalışma zamanı pakete dahil değildir. Dondurulmuş kaynağı değiştirmeyin; tekrar üretim ayrı paket kopyasında yapılır.

Port mesh tekrar üretimi için OpenSCAD çalışma zamanı ve aynı kitaplık ortamıyla `mechanical/v23-dynamic-flex/carrier-port.scad` dosyasını `stl/carrier-ported.stl` olarak dışa aktarın. Sonra `scripts/hardware/clean_helical_carrier_stl.py` betiğine **bu yeni STL, yeni backup ve yeni report yollarını açıkça verin**; varsayılan yollar eski dondurulmuş aşamaya aittir. `scripts/mechanical/check_dynamic_flex_port.py` beş native port sorgusunu ve topolojiyi denetler. Arşivdeki mesh ve native cleanup kaydı korunur.
