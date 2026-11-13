# J2 pil bağlantısı — DF65 adayı

**Yerleşim güncellemesi:** DF65 elektrik PCB'sinde korunuyor ancak mevcut iç yerleşimde uygun alan bulunamadı. Daha ince BM25 için mekanik aday alan ve yükseltilmiş esnek devre yolu eklendi; aşağıdaki DF65 pin dizilimi BM25'e aktarılamaz. Yeni bağlantının bakır yolları, pil çıkışı ve montajı henüz tamamlanmadı.

Kart soketi **Hirose DF65-3P-1.7V(21)**; kablo tarafı **DF65-3S-1.7C** ve üç **DF65-2428SCF** kontak. Güç çifti AWG24 olmalıdır: üretici sınırı 4 A; AWG26/28 sınırı 2,5 A. Yaklaşık 3,244 A hesaplanan yük altında ince kablo ikamesi kabul edilmez. Bu yük bir varsayım senaryosudur, ölçülmüş çalışma akımı değildir.

Üretici kaynakları: [ürün](https://www.hirose.com/product/p/CL0666-6004-5-21), [ELC4-351452-01 şartnamesi](https://www.hirose.com/en/product/document?clcode=CL0666-6004-5-21&documentid=0000379869&documenttype=SpecSheet&lang=en&productname=DF65-3P-1.7V%2821%29&series=DF65), [Hirose katalog kopyası, s. 2–4](https://static.chipdip.ru/lib/512/DOC016512068.pdf). Şartnamedeki UL/C-UL değerleri farklıdır; tasarımda genel 4 A sınırı kullanılır.

## Özel kablo dizilimi

| Pin | Hat | Kablo |
|---|---|---|
| 1 | BAT_PACK, korumalı paketin pozitif ucu | AWG24 |
| 2 | GND, korumalı paketin negatif ucu | AWG24 |
| 3 | BAT_NTC, paket termistörü | AWG28 adayı |

Bu dizilim hazır pillerle evrensel uyumluluk anlamına gelmez. Montajda pin numaraları esas alınır; karşıdan bakılan kablo soketinde görünüş aynalanabilir. Termistörün diğer ucu paket negatifine gider. Paket koruması ve gerçek NTC gerekir; şarj entegresi bunların yerine geçmez. R5 şarj izin direnci DNP kalır.

## PCB ve kasa

Katalogdaki üst görünüşten sinyal pedleri 0,6 × 1 mm, adım 1,7 mm alındı. Merkez pin (0,0); 1 solda, 3 sağda. İki mekanik lehim pedi 0,7 × 1,8 mm, merkezleri (±3,075; 5,05) mm; numarasız ve elektriksel olarak bağlantısızdır. Katalog önerisi 1 mm PCB içindir; bu projedeki 0,6 mm PCB'nin lehim ve çekme dayanımı doğrulanmalıdır.

Takılı yükseklik nominal 1,8 mm olduğundan alt yüzün 1,4 mm boşluğuna uygun sayılmaz. Footprint üst yüzde, kart dışında yerleşim bekler. Courtyard 8,3 × 7,4 mm geçici alan ayırır; kesin gövde toleransını, kablo bükümünü ve soket çıkarma erişimini kanıtlamaz. Katalog AWG24 için 1,11 mm yalıtım çapı ve 1,4–1,8 mm soyma boyu verir. Sıkma kalıbı, çekme dayanımı ve kabloyu kasaya sabitleyen parça henüz seçilmedi; lehim pedleri kablo gerilimini taşımamalıdır.

## Akım ve ısıl sınırlar

4 A ile 3,244 A arasındaki katalog payı 0,756 A'dır. İlk temas direnci üst sınırı her kontak için 10 mΩ kabul edildiğinde güç çiftinde yaklaşık 65 mV düşüm ve 0,210 W kayıp oluşur. Dayanım deneyi sonrası 20 mΩ/kontak sınırında bunlar yaklaşık 130 mV ve 0,421 W olur. Kablo, krimp, PCB ve paket direnci bu hesaba dahil değildir. Küçük kapalı kasada bu ısı ihmal edilemez; 4 A katalog değeri bilekte sürekli akım onayı değildir. Kalaylı bağlantı 30 takma/çıkarma çevrimiyle sınırlı bir servis bağlantısıdır.

[Otomatik kontrol](../electrical/reports/battery-port.json) yalnız pedleri, pin eşlemesini ve akım hesabını doğrular. Tam yerleşim, kablo tertibatı, paket, sıcaklık ve fiziksel çalışma doğrulanmadı. J1 şarj ve J202 RF bağlantıları hâlâ seçilmemiştir.

## 9,85 mm kasa için BM25 incelemesi

Mevcut parça konumları sabit tutularak üst yüz 0,1 mm aralıklarla, 0°/90° yönlerde tarandı. DF65'in 8,3 × 7,4 mm alanı için sıfır uygun konum bulundu. Bu sonuç başka bir yerleşimin olanaksız olduğunu göstermez. Alt yüzde 1,8 mm nominal yükseklik, ayrılan 1,4 mm'yi aşar.

**Hirose BM25** için 5,7 × 3,4 × 1,5 mm aday montaj alanı, CAD merkezinde (39,5; 23,75) mm konumuna eklendi. [Üretici kataloğu](https://www.hirose.com/product/series/catalogdownload?category=BM25) konnektör çiftini 0,7 mm, güç kontaklarını 10 A/pin, sinyal kontaklarını 0,3 A/pin olarak tanımlar. On takma/çıkarma çevrimiyle sınırlı servis bağlantısıdır. 1,5 mm tahsis; konnektör, esnek devre, 0,2 mm metal destek, yapışkan, lehim ve tutucu/tolerans payını içerir. Bu paylar seçilmiş ve doğrulanmış bir montaj takımı değildir.

3,244 A varsayımında, iki güç kontağının katalog üst sınırı toplam 10 mΩ alınırsa yaklaşık **0,105 W** temas kaybı çıkar. Esnek devre, lehimler, paket ve PCB kayıpları buna dahil değildir; katalog akımı kapalı kasada sürekli akım onayı sağlamaz.

Pile uzanan düz 5 mm esnek devre koridoru **SUP/U202 denetleyicisiyle çakışır**; C210/R202 alanlarına da girer. Destek, büküm, pil çıkışı, kutuplama, NTC ve tutucu çözülmeden bağlantı tamamlanmış sayılamaz. Ana elektrik PCB'sindeki J2 hâlâ DF65'tir. BM25 müşteri çizimi, ped ve eşleşme dizilimi doğrulanmadan bu bağlantıya elektriksel üretim izi eklenmedi.

[Yerleşim çizimi](../research/battery-interface-fit.svg), [tarama sonucu](../research/battery-interface-fit.json) ve [kaynak/varsayım kaydı](../research/battery-interface-sources.json) aynı ayrımı korur. Geometrik tarama bütün devrenin sığdığını veya esnek devrenin akım taşıyabildiğini kanıtlamaz.

## Yükseltilmiş esnek devre yolu

[Kesit çizimindeki](../research/battery-flex-section.svg) aday, pilin üst kenarından çıkar ve SUP denetleyicisinin üzerinden geçer. 5 mm genişlik ve 0,15 mm toplam kalınlık varsayılmıştır. İki ters yönlü, **3 mm merkez yarıçaplı** statik büküm, bağlantıyı BM25 tarafına indirir. İç yarıçap 2,925 mm, konnektör alanından önceki düz mesafe 3,57 mm'dir. [All Flex üretici kılavuzu](https://www.allflexinc.com/wp-content/uploads/2025/05/322822-PC-AllFlex-Circuit_Heater-Design-Guide-0408b.pdf) genel büküm başlangıç önerisini yaklaşık on kat devre kalınlığı olarak verir; bu tasarımın katmanları ve montajı için ayrıca üretici doğrulaması gerekir.

Modelde esnek devre üstü 8,45 mm, v11 kapak altı 8,85 mm: **nominal açıklık 0,40 mm**. SUP üzerinde en az 3,20 mm boşluk kontrol edildi. Esnek devrenin altına ayrılan 0,25 mm destek/yapışkan hacmi de modellenmiş parçalarla çakışmıyor; gerçek taşıyıcı, bağlantı ayakları ve konnektörü tutan parça henüz tasarlanmadı. C210 ve R202 için en fazla 1 mm monte yükseklik varsayımı kullanıldı. Bu varsayım kesin parça seçimi değildir.

Pil bağlantısının merkez çıkışı CAD (22,2; 23,75; 8,375) mm olmalıdır. Böyle bir korumalı paket, çıkış yönü veya hücre bağlantısı henüz seçilmedi. Elektrik PCB'sindeki J2 değişmedi. Bükümlerde via, lehim, destek levhası sınırı veya bakır daralması olmaması tasarım şartıdır; henüz bakır desen çizilmedi.

19,32 mm merkez çizgisi uzunluğundaki yol için 2 mm genişlik/70 µm bakır güç iletkenleriyle yapılan kayıp hesabı yalnız bir senaryodur; tam değer [raporda](../research/battery-flex-check.json) bulunur. Temas pedleri, daralmalar, kaplama, lehim, paket koruması ve sıcaklık artışı hesap dışındadır. Akım taşıma kapasitesi bu hesaptan onaylanamaz.

[Geometri kaydı](../research/battery-flex-path.json), [nominal çakışma kontrolü](../research/battery-flex-check.json) ve [kontrol çipini taşıma denemesinin sonucu](../research/battery-flex-options.json) saklanır. Çipin denenen konumu şarj devresinin geçiş delikleriyle çakıştığı için geri alındı; mevcut elektrik yerleşimi korunur.
