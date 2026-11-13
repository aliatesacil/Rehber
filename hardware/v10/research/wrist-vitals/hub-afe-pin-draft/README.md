# MAX32664C + MAX86141: pin seviyesinde sağlık alt devresi

[KiCad projesi](wrist-vitals-hub-afe.kicad_pro) iki alt sayfa içerir: AFE ve hub/I²C sınırı. Tüm özel semboller dosyalara gömülüdür. Ana310parçalıPCB değiştirilmedi; bu dosya üretim devresi değildir.

U1501 MAX86141ENP+; U1502 MAX32664GTGC+ (24TQFN, C/SPI profil adayı); U1503 TCA9406DCUR. Kaynaklar: [ADI hub veri sayfası](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX32664.pdf), Rev4 basılı18–19,29,31; [TI çevirici](https://www.ti.com/lit/ds/symlink/tca9406.pdf). Kaynak tabloları metinden okundu; PDF görsel çapraz kontrolü hâlâ bekliyor. Sipariş edilen hub'ın doğru algoritma/firmware profilini içerdiği ayrıca doğrulanmalı. EP sembolik pin adıdır; gelecekteki gerçek pad numarası/ayak iziyle eşleşmesi henüz yapılmadı.

[Native kontrol](native-check.json):53ICterminali, hub–AFE arasındaki beşSPI/kesme yolu, VCOREyalnız bypass, DNC/NCboşluğu ve19fiziksel referans doğrulandı. Mevcut devre XML'indeR15/R16pulluplarıMCU_3V3'e gider; hub/AFE1,8V seçildiği için doğrudan bağlantı kullanılmadı. TCA9406'nın Btarafı mevcutPWR_SCL/PWR_SDA; AtarafıHUB_SCL_1V8/HUB_SDA_1V8. Bu iki ağ kısa devre edilmedi. Çeviricinin iç pullupları mevcut pulluplara paralel gelir; kapasitans ve yükselme süresi henüz doğrulanmadı. OE100k ile varsayılan kapalı.

TCA9406 yalnız I²C içindir. Reset/MFIOveOEkontrol portları1,8V tarafında hâlâ hosta bağlanmadı. Reset/MFIO için gereken seviye arayüzü/MCUpin tahsisi tamamlanmadan3,3VGPIOdoğrudan bağlanmamalı. AnaI²C'nin mevcut tek sahibi kullanılmalı; ikinci bağımsız sürücü açılmamalı.

VCOREbir besleme çıkışı olarak AFE'ye dağıtılmaz; yalnız1µFbypass vardır. İkiVDDpinine1µF ve çevirici taraflarına100nF eklenir. Reset10Ω/100nF snubber proje değeridir, görsel referans/zamanlama kontrolü bekler. Kristal32,768kHz/CL6pF parametre taslağıdır; kesinSKU, yük/parazitikler ve osilatör başlangıcı doğrulanmadı. IMUportu uyumlu sensör/algoritma bağlantısı bekler; mevcut IMU otomatik olarak SPI'a çevrilmiş sayılmaz.

LED/fotodiyotlar dış port; modeller ve renk-kanal/optik geometri seçimi eksik. Regülatör, güç anahtarlama, ayak izleri, ESD, kontrol arayüzleri, gerçek firmware/protokol, optik pencere, tümPCBbirleşimi ve fiziksel ölçüm tamamlanmadı. Bu19sembol tamamlanmış BOM değildir. Sağlık donanımı mevcut57,4g pilot hesabına ve pil ömrüne dahil edilmedi.

Servo aktarımı/kavrama/tutma, kameraFPC, tüm örtü bağları, ergonomi ve fiziksel sıkışma/dayanıklılık da açık. Kaynak bağlantı kontrolü bu şartları veya tıbbi doğruluğu onaylamaz.
