# Küçük dirençlerle ikinci yerleşim seçeneği

63 direnç için Panasonic ERJ1RH ailesinden **10 gerçek parça numarası** doğrulandı ve ayrı KiCad inceleme kartına işlendi. Dirençlerin nominal değerleri ve pin-net eşleşmeleri korundu. Aktif elektrik tasarımı değiştirilmedi; bu çalışma doğrulanmış üretim revizyonu değildir.

[KiCad inceleme kartı](joint-placement/joint-xy-review.kicad_pcb) · [Parça listesi](resistor-options.csv) · [Görsel](joint-placement/preview.png) · [Elektrik/geometri kontrolü](qualification-check.json).

## Seçilen parça numaraları

| Değer | Parça numarası | Adet |
|---|---|---:|
| 2 kΩ | ERJ1RHD2001C | 1 |
| 3,01 kΩ | ERJ1RHD3011C | 1 |
| 4,7 kΩ | ERJ1RHD4701C | 5 |
| 5,23 kΩ | ERJ1RHD5231C | 1 |
| 10 kΩ | ERJ1RHD1002C | 12 |
| 20 kΩ | ERJ1RHD2002C | 1 |
| 30,1 kΩ | ERJ1RHD3012C | 1 |
| 47 kΩ | ERJ1RHD4702C | 12 |
| 100 kΩ | ERJ1RHD1003C | 28 |
| 267 kΩ | ERJ1RHD2673C | 1 |

Her numara üreticinin kendi ürün sayfasında direnç, güç, tolerans ve sıcaklık katsayısıyla doğrulandı; kaynak URL ve indirilen sayfa SHA256 değerleri [sources.json](sources.json) içinde. Örnek: [ERJ1RHD1002C üretici sayfası](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ1RHD1002C). Stok, fiyat veya teslim süresi doğrulanmadı.

## Elektriksel sınama

[Panasonic ERJ veri sayfası](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf), 29 Mayıs 2025: ERJ1RH; 0201, 0,05 W/70 °C, 15 V eleman sınırı, ±%0,5, ±50 ppm/K. Üst kategori sıcaklığı 125 °C; güç 70 °C üzerinde azaltılır. Gövde en fazla 0,63 × 0,33 × 0,26 mm.

Her direnç için 5,5 V uçlar arası DC ve 85 °C ortam **hesap varsayımı** kullanıldı. Bu sıcaklık kullanıcı teni için çalışma hedefi değildir. İlk tolerans ve 20–125 °C aralığında 105 K sıcaklık farkı birlikte en düşük direnç hesabına katıldı. Azaltılmış güç sınırı 36,364 mW; seçilen mühendislik bütçesi bunun yarısıdır. En ağır aday 2 kΩ R401 için 15,281 mW bulundu; bütçenin altında. Bu hesap darbe, aşırı gerilim, uzun süreli sürüklenme, gerçek PCB termali veya tamamlanmamış besleme koruması testi değildir. NTC/ADC/şarj eşikleri sistemde ayrıca doğrulanmalıdır.

37 direnç yerinde bırakıldı. Özellikle R11/R305 yük boşaltma, RF bağlantıları, sıfır-ohm servis bağlantıları ve hızlı sinyal seri dirençleri yalnız DC güç hesabıyla küçültülmedi. R5 şarj izin bağlantısı önceki DNP durumunu korur.

## Üreticiye uygun ayrı ayak izi

[Panasonic lehim alanı önerisi](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf), 24 Aralık 2025, ilk sayfa: 0201 için iç açıklık a=0,3–0,4 mm, toplam bakır açıklığı b=0,8–0,9 mm, ped genişliği c=0,25–0,35 mm. Yeni footprint'te a=0,35, b=0,85, c=0,30 mm seçildi. İki ped 0,25 × 0,30 mm, merkezleri ±0,30 mm'dir. Maske genişlemesi 0,025 mm; stencil ve montaj süreci henüz onaylanmadı.

Stok KiCad 0201 geometrisi bu parçanın önerisiyle aynı olmadığı için doğrudan kullanılmadı. 0,25 mm çevre montaj payı ve courtyard çizgisiyle kutu 1,40 × 0,90 mm. Kitaplık `RehberCompact.pretty/Panasonic_ERJ1RH_0201.kicad_mod` içindedir. İnceleme kartındaki 63 footprint'in gizli `MPN` alanlarında gerçek parça numaraları bulunur.

## Yerleşimdeki sonuç

Aynı 80 sıralamalı arama ve aynı konnektör aday kutularıyla yeniden hesaplandı:

| Ölçüt | Önceki kutular | 63 küçük direnç |
|---|---:|---:|
| Gerçek footprint içeride | 143 | 148 |
| Gerçek footprint dışarıda | 109 | 104 |
| Kutuların alan açığı | 118,893 mm² | 78,9873 mm² |
| Bütün pah alanı geri verilse bile açık | 106,893 mm² | 66,9873 mm² |

Modelde **39,9057 mm²** alan kazanıldı. Bu, toplam gerekli montaj alanındaki farktır; kazanılan kesintisiz bir dikdörtgen veya yönlendirme alanı değildir. 252 footprint ve bütün pad-net eşleşmeleri korunur; yerleşen parçaların 729 pedi gerçek kart sınırında, ayrılmış kutular birbirine girmiyor. Önceki yollar yalnız inceleme kopyasında kaldırıldı. Genel optimum arama, kablo yolu, yükseklik, bypass mesafesi, RF ve tam devre yerleşimi doğrulanmadı.

Kondansatör incelemesi aşağıdadır. Küçük dirençler tek başına tam sığma sağlamadı.

## Kondansatör küçültme kararı — 3 Ekim 2026

Devredeki **41 adet nominal 100 nF** kondansatörün tamamı pin/net bilgisiyle [uygulama tablosuna](capacitor-applications.csv) alındı. Değerinde gerilim yazmayan MCU ve düğme kondansatörleri de kapsama dahildir. Diğer 52 kondansatör değiştirilmedi. [Makineyle okunabilir inceleme](capacitor-screen.json), [kaynak notları](capacitor-sources.json) ve [kontrol sonucu](capacitor-check.json) hazır.

[TDK C0603X5R1A104K030BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC) için 10 V, 100 nF ±%10 ve 0,60 × 0,30 × 0,30 mm nominal gövde doğrulandı. Üreticinin görüntülenen referans eğrisinde 2 V civarı yaklaşık 60–75 nF, 4 V civarı 35–45 nF okunuyor. Bunlar grafikten geniş aralıklarla okunmuş yaklaşık değerlerdir; parça toleransı veya garanti edilen alt sınır değildir. CSV indirmesi kullanılabilir bir dosya vermedi.

Aynı boyuttaki [25 V C0603X5R1E104K030BB](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1E104K030BB) eğrisinde 5 V civarı yaklaşık 40–50 nF ve 10 V civarı 15–25 nF görülüyor. Daha yüksek gerilim etiketi, çalışma geriliminde 100 nF kaldığını göstermiyor. İki adayın sıcaklık, AC genliği, yaşlanma ve üretim dağılımıyla birleşik kapasite alt sınırı doğrulanmadı. Bu sonuç başka bir üreticinin parçasına aktarılamaz.

Bu nedenle **toplu 0201 dönüşümü kabul edilmedi; ek alan kazancı sıfırdır**. Besleme bypass kondansatörleri için ilgili entegre ve yerleşimin gerektirdiği etkin kapasite/empedans; C614 için modem–eUICC öneri farkı; motor uçları için kablo geçicileri ve EMI ayrıca çözülmelidir. C25'in mevcut 50 V X7R gereksinimini bu iki X5R aday karşılamaz. Mevcut 0402 parçaların etkin kapasitesinin tamamı da henüz onaylanmış değildir.

C22/C23/C24 filtreleri gerçek netlistten yeniden hesaplandı: 47 kΩ / 47 kΩ bölücü için kaynak direnci 23,5 kΩ, nominal zaman sabiti 2,35 ms ve kutup frekansı 67,73 Hz. Yalnız 2 V bias örneğinde 60–75 nF kullanılırsa zaman sabiti 1,41–1,7625 ms olur. Bu, her hattın gerçek gerilim sınırı veya ADC doğruluk testi değildir; kapasite değişiminin gürültü süzmesini neden yeniden değerlendirmeyi gerektirdiğini gösterir. Düğme RC filtreleri de otomatik küçültmeden çıkarıldı.

Üreticinin [lehim alanı çizimi](https://product.tdk.com/system/files/dam/img/product/capacitor/ceramic/mlcc/010101_mlcc-a_la0402.png) incelendi: PA pedler arası boşluk, PB tek ped uzunluğu, PC ped genişliği. Ürün sayfalarının aralıkları içinden PA=0,30, PB=0,25 ve PC=0,30 mm seçilerek [KiCad aday ayak izi](RehberCompact.pretty/TDK_C0603_0201_REVIEW.kicad_mod) hazırlandı. Courtyard kutusu 1,35 × 0,90 mm; maske genişlemesi 0,025 mm. KiCad geri okuma kontrolü geçti. Lehim/stencil üretim onayı ve elektriksel uygunluk anlamına gelmez; aktif PCB'ye eklenmedi.

Murata GRM033R61A104KE15 için SimSurfing lisans kabulü yapılmadı; DC-bias değerlendirmesi açık kalır. Sonraki adım uygulamaya göre daha yüksek nominal kapasiteli adayları incelemek veya büyük servis bağlantılarının alanını azaltmaktır. Kamera/FPC gerçek şekli de çözülmelidir. Alan açığı hâlâ 78,9873 mm² olan mevcut dikdörtgen modelidir; 104 footprint dışarıdadır.

Yeniden üretim:

```sh
python3 scripts/hardware/build_v11_compact_resistors.py
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --trials 80 --compact-resistors
python3 scripts/hardware/check_v11_joint.py --compact-resistors
python3 scripts/hardware/check_v11_compact_resistors.py
python3 scripts/hardware/preview_v11_joint.py --compact-resistors
python3 scripts/hardware/screen_v11_compact_capacitors.py
python3 scripts/hardware/check_v11_compact_capacitors.py
```
