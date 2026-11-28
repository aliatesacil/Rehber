# Daha küçük işlemci için koşullu pin ve gerilim planı

Aktif hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **en fazla 60 g**. Yeni STM32U575 mimarisi bu hedefi sağladığı kanıtlanmış bir ürün değildir. Önceki tam 238 parçalı kart, ESP32/Nordic ikilileri ve Android uygulaması korunur.

[KiCad işlemci referansı](native-reference/rehber-v11-u575-pin-reference.kicad_pro), [şema](native-reference/rehber-v11-u575-pin-reference.kicad_sch), [PCB](native-reference/rehber-v11-u575-pin-reference.kicad_pcb), [pin tablosu](pin-allocation.csv), [görünüş](pin-overview.png). Bu kartta **yalnız bir işlemci footprint'i** vardır; besleme kaynağı, bypass, saat, reset, çevre devreleri ve bakır yollar yoktur. İnceleme projesidir; üretim dosyası değildir.

STM32U575OI ailesi 160 MHz Cortex-M33, 2 MB flash, 786 KB SRAM, DCMI, SAI ve USB arayüzleri sunar. WLCSP90 paketinin gövdesi nominal **4,20 × 3,95 mm**, azami yüksekliği **0,59 mm**. `STM32U575OIY6Q` sipariş kodu adaydır; belirli SKU'nun güncel bulunabilirliği doğrulanmadı. [ST ürün sayfası](https://www.st.com/en/microcontrollers-microprocessors/stm32u575oi.html), [DS13737 Rev10](https://www.st.com/resource/en/datasheet/stm32u575oi.pdf).

## Ne doğrulandı?

Üreticinin üstten görünüşündeki **90 bacağın tamamı**, veri sayfasının bağımsız pin tanım tablosuyla eşleşti. Paket şaşırtmalı dizilim kullanır: A satırında A1/A3/…/A17, B satırında B2/B4/…/B18 bulunur. Düz 9 × 10 numaralı ızgara kullanılmadı. Fiziksel dizilim ve numaralandırma üretici sayfaları 94, 318 ve 319 üzerinden görsel olarak kontrol edildi.

**46 ayrı işlev pini**, aynı anda çakışmadan ayrılabiliyor. Kamera 8 bit DCMI, piksel saati ve senkron hatları; 20 MHz için aday TIM1 kamera saati; ayrı I2C3 SCCB; modem için CTS/RTS'li USART2; SAI2 ses; USB; güç I2C1; üç ADC; READ/STOP; güç kontrolü; SWD ve harici saat pinleri birlikte eşleştirildi. AF hücreleri PDF metninin fiziksel hücre koordinatlarından okundu. Eski işlemcinin uygulama sinyalleri işlev düzeyinde hesapta; bu, tam devrenin pin-netlerinin korunduğu anlamına gelmez. [Kaynak/pin denetimi](pin-domain-check.json).

Native KiCad dosyası **90 numaralı bakır pedi**, ayrıca 90 maske ve 90 pasta dairesi içerir. Bakır çapı 0,225 mm, maske 0,290 mm, pasta 0,250 mm; üretici stencil örneği 0,100 mm. Ön/arka yüz ve dört dönüşte **720 bakır, 720 maske, 720 pasta** kontrolü geçti. 66 bağlı pin-neti şema XML'iyle eşleşti; kalan 24 pin NC. **PCB DRC 0 / 14 açık bağlantı**: güç/toprak padleri birbirine henüz çizilmemiştir. Şemada **23 sürülmeyen giriş hatası ve 46 açık arayüz etiketi uyarısı** vardır; dış sürücü/devreler eksik olduğu için bu bulgular korunur. ERC temiz veya tamamlanmış devre iddiası yoktur. [Native kayıt](native-reference-check.json), [bağımsız seçenek kontrolü](native-options-check.json).

Paket içi ped-ped kuralı nominal 0,4 − 0,225 = **0,175 mm** aralığı temel alır; KiCad 1 nm koordinat yuvarlaması için denetim eşiği 0,174 mm'dir. Bu kural yalnız U1101 içindeki ped çiftlerine uygulanır; dış yollar ve diğer parçalar için 0,2 mm korunur. Kural kaldırıldığında **226 gerçek 0,2 mm ihlali** oluştu. Üreticinin footprint tavsiyesi, seçilecek PCB üreticisinin HDI, maske, stencil veya montaj kabulü değildir. Kaçış yolları ve mikrovia boyutları bu referansta çözülemedi.

## Alan potansiyeli ve açık koşullar

İşlemcinin yalnız avlu/strok/2 µm dış pay rezervi eski modelde **64,866916 → 21,552336 mm²**: fark **43,314580 mm²**. Bu **yalnız işlemci footprint rezervi** farkıdır; yeni bypass, regülatör, saat, reset, seviye tamponları ve HDI kaçış alanı dahil değildir. Tüm kartta kazanılmış boş alan değildir.

Mevcut devrede dört kamera veri/kontrol çeviricisi U704–U707 ve sekiz bypass kondansatörü vardır: **12 parça**. SCCB çeviricisi U708 ve iki bypass kondansatörüyle toplam **15 parça** doğrudan 1,8 V mimaride kaldırılmaya adaydır. Üç kamera regülatörü U701/U702/U703 ve kondansatörleri korunur. Eski modelin bu beş çevirici grubu için toplam kutu rezervi yaklaşık **50,35 mm²**; bu değer de koşullu yerel rezervdir. Önceki güç yolları/karşı yüz rezervleri yeni tasarıma uygulanmış veya boş alan olarak kazanılmış sayılmaz.

Ana MCU I/O beslemesi 1,8 V; PG9–PG14 için bağımsız VDDIO2 3,3 V planlandı. Böylece ses, güç I2C ve IOX reset 3,3 V kalır. USB PHY ve analog ADC beslemeleri ayrı 3,3 V'dur. UART'ın iki mevcut çeviricisi ve bağımsız açma-kapama hatları korunur; yeni VCCA/OE koşulları doğrulanmalıdır. Motor ve diğer güç kontrol çıkışlarının 1,8 V sürüşü/tampon ihtiyacı henüz çözülmedi.

Kamera veri sayfasının nominal DOVDD = 1,8 V tablosuyla muhafazakâr MCU eşikleri karşılaştırıldığında kamera → MCU için 0,36 V, MCU → kamera için 0,14 V yüksek/düşük pay hesaplanır. Kamera tablosu ön sürüm, tipik besleme, belirli sıcaklık/yük koşuludur; tam besleme toleransı, frekans, kapasitif yük, modül SKU ve güç rampalarının onayı değildir. **Kamera kapalıyken MCU çıkışlarından geri besleme yolu**, GPIO reset/fault davranışı ve SCCB pullup'ları çözülmeden çeviriciler kaldırılmamalıdır. Nominal DC uyumu kapalı durum izolasyonu sağlamaz.

SRAM3 için 384 KiB JPEG + 128 KiB rezerv yalnız bellek bütçesidir. Gerçek linker/DMA düzeni, sınır aşan görüntülerin güvenli reddi, MP3/SAI, USB, kalıcı ayarlar ve güç denetimi ARM hedefinde henüz uygulanmadı veya derlenmedi. Bu işlemciye ait firmware ikilisi üretilmedi. Eski çalışan hedef derlemeleri yeni MCU'ya aitmiş gibi etiketlenmedi.

**Sonraki somut iş:** kamera kapalı durum izolasyonunu ve 1,8 V kontrol eşiklerini çözmek; bu koşulları sağlayan tam besleme/tampon/BOM'u kurmak; gerçek HDI kaçışlarıyla tam devreyi birlikte yerleştirmek; mevcut uygulamayı ARM'a taşımak. Tam kasa/pil/FPC/RF uyumu, gerçek ≤60 g, ölçülmüş pil ömrü, Türkiye eSIM/IMEI ve şebeke kabulü açık. Genel hedef tamamlanmadı.

## Kaynaklar ve yeniden denetim

[Kaynak durumu](sources/provenance.json), [üretici DS13737 Rev10 belgesinin yerel dağıtıcı kopyası](sources/st-ds13737-rev10-mirror.pdf), [OV3660 ön sürüm veri sayfası](sources/ov3660.pdf). ST indirme uçları HTTP/2 hatası/zaman aşımı verdi; dağıtıcı kopyasının üretici belge kodu, Rev10, 346 sayfa ve kullanılan tabloları resmî ST web kaydıyla karşılaştırıldı. Resmî PDF ile bayt bazında eşitlik doğrulanmadı. Görsel kontrol sayfaları kaynak klasöründe korunur.

```sh
python3 scripts/hardware/screen_v11_stm32u575_domain.py
source scripts/env.sh
.tools/placement-python/bin/python scripts/hardware/build_v11_stm32u575_reference.py
.tools/placement-python/bin/python scripts/hardware/check_v11_stm32u575_reference.py
```
