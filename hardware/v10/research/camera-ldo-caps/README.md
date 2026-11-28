# Kamera LDO çıkışları için küçük kondansatör adayı

**C702, C705 ve C708 için ayrı KiCad denemesi hazır.** TDK C1005X5R1C225K050BC ile montaj kutularının toplamı koşullu olarak **7,8603 mm²** küçülür. Henüz yeniden yerleştirme yapılmadı: **226 footprint içeride / 28 dışarıda** kalır. Aktif elektrik PCB'si değişmedi; üretim için onaylanmış alan kazancı sayılmaz.

[KiCad proje](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Karşılaştırma](comparison.png) · [Kontrol](check.json) · [Kaynak kaydı](sources.json)

[TDK ürün sayfası](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1C225K050BC) 2,2 µF ±%10, 16 V, X5R ve azami 1,05 × 0,55 × 0,55 mm gövde verir. Ürün tablosu, lehim alanı çizimi ve DC-bias grafiği tarayıcıda incelendi. Grafik referans veridir; garanti edilmiş kapasite sınırı değildir. PDF/CSV dosyası elde edildiği iddia edilmez.

[TPS7A20 Rev. H](https://www.ti.com/lit/ds/symlink/tps7a20.pdf), sayfa 5, çıkış kararlılığı için etkin 0,47–200 µF ve en fazla 100 mΩ ESR ister. Girişte etkin 0,47 µF önerir. Bizim tarama bütçemiz 0,50 µF'dir; ESR ve geçici yük cevabı henüz doğrulanmadı.

| Çıkış | Nominal / LDO toleransıyla üst değer | Eğrinin incelendiği gerilim | Yaklaşık referans kapasite |
|---|---:|---:|---:|
| C702 / CAM_DOVDD | 1,80 / 1,83 V | 2,0 V | 1,2–1,5 µF |
| C705 / CAM_AVDD | 2,80 / 2,842 V | 3,0 V | 0,8–1,0 µF |
| C708 / CAM_DVDD | 1,30 / 1,33 V | 1,5 V | 1,4–1,8 µF |

Aralıklar geniş görsel okuma paylarıdır. Nominal tolerans için 0,90, sıcaklık için 0,85 ve **varsayılan** ilave yaşlanma payı için 0,90 çarpanlarıyla duyarlılık hesabı yapıldı. Sonuçlar sırasıyla 0,826–1,033 / 0,551–0,689 / 0,964–1,239 µF'dir. Bu çarpım, bias/sıcaklık/yaşlanma birleşimi için üretici garantisi değildir. Gerçek sıcaklık, AC genliği, parti dağılımı ve empedans ölçülmeden üretim onayı verilmez.

3,6 V giriş senaryosunda aynı hesap 0,448–0,585 µF verir; alt uç hem 0,50 µF bütçesinin hem 0,47 µF önerisinin altındadır. **C701/C704/C707 girişleri küçültülmedi.** Mevcut büyük parçaların kesin MPN ve etkin kapasite onayı da ayrı açık konudur. Diğer kamera bypass ve FFC kondansatörleri korunur.

Üreticinin aralıkları içinde PA=0,40 mm iç açıklık, PB=0,40 mm ped uzunluğu ve PC=0,50 mm genişlik seçildi. Ped merkezleri ±0,40 mm'dir. Azami gövde/bakır çevresine 0,25 mm tasarım payı ve 0,05 mm çizgiyle montaj kutusu **1,75 × 1,10 mm** olur. Lehim maskesi 0,025 mm aday genişlemedir; stencil/montaj prosesi onaylanmadı.

Kaydedilen KiCad kartı tekrar okunarak 254 referansın pin-net eşleşmesi denetlendi. Diğer 251 footprint'in konumu, pad geometrisi ve ayarları korunur. Üç yeni kutu eski kutularının içinde kalır; besleme padinin mutlak konumu ve regülatör çıkış padine **1,271 mm** mesafesi değişmez. Bu sayede önceki montaj çakışmalarına yeni bir kutu eklenmez; bakır döngüsü veya termal uygunluk bundan çıkarılamaz. Üç parçanın toprak pedleri yer değiştirdi; kopyada zaten bakır yol yoktur.

Bu kart önceki incelemenin OV3660 mekanik adayını taşır; aktif 1,3 V devre ve firmware OV2640 içindir. Bu çalışma kamera uyumsuzluğunu çözmez. Kasa, anten, güç koruması, tam yerleşim ve yönlendirme eksikleri sürer. Sonraki yerleşimde bu üç aday için yeni LDO grup şablonları oluşturulmalı; giriş kondansatörleri ve kalan 16 besleme çifti koşulları korunmalıdır.

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_ldo_caps.py
python3 scripts/hardware/check_v11_ldo_caps.py
python3 scripts/hardware/preview_v11_ldo_caps.py
```

Çeviricileri kaldırma ve sekiz kanallı seçenekler için [eleme notu](architecture-screen.md).


Sonraki [bütün kart yerleşimi](../camera-ldo-packing/README.md), bu adaylarla 232/22 sonucunu verdi. Bu klasördeki 226/28 dosyası yalnız ilk boyut karşılaştırması olarak korunur.
