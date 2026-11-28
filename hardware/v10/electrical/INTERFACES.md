# Düğmeler ve servis temas alanı

SW1, SW201 ve SW202 için **Omron B3U-1000P** seçildi. Gövde yüksekliği ile basma çıkıntısı karıştırılmadı: azami çıkıntı yüksekliği **1,75 mm** olduğu için üst yüzde yerleşim gerekir. Kasa basıcıları, conta, fazla basmayı sınırlayan mekanik durdurucu ve erişilebilirlik testi tamamlanmadı.

[Omron A162-E1-07](https://omronfs.omron.com/en_US/ecb/products/pdf/en-b3u.pdf) sayfa 2 üzerinden yerel footprint oluşturuldu. Temas pad'leri 0,8 × 1,7 mm, merkez aralığı 3,4 mm; çıplak gövde tolerans dahil 3,2 × 2,7 mm, uçlarla toplam genişlik en fazla 4,2 mm. Boss ve üçüncü toprak terminali olmayan sürümdür. Üretici çizimindeki 1 numaralı uç sağdadır; parça üzerinde pin numarası yoktur ve kontak kutupsuzdur. Basma kuvveti 1,50 ± 0,49 N, kontak sıçraması en fazla 5 ms, koruma sınıfı IP40'tır; bilekliğe su geçirmezlik kazandırmaz.

Okuma ve durdurma girişlerinde mevcut 10 kΩ pullup / 100 nF filtresi korunur. Eklenen R230/R231 330 Ω seri dirençleri kondansatörün kontağa doğrudan boşalmasını sınırlar. Nominal başlangıç akımı 10 mA, basılı GPIO gerilimi yaklaşık 0,105 V ve sürekli kontak akımı 0,32 mA'dır. Yazılım debounce'u yine gerekir. Omron'un 10 µA/1 V minimum yük bilgisi referans değerdir; kullanım ömrü ölçümü yerine geçmez.

SW1, BQ25628 QON pinini toprağa çeker. Dahili tipik 5 V / 250 kΩ pullup yaklaşık 20 µA verir. QON, ship modundan uyanmayı ve koşullu sistem sıfırlamasını sağlar; shutdown modundan uyandırmaz. Düğme kullanıcıya kazara uzun basılmayacak şekilde yerleştirilmeli. Tam cihazda basma süresi ve reset davranışı doğrulanmadı.

## Servis bağlantısı

J201, [TC2030-IDC-NL Rev B](https://www.tag-connect.com/wp-content/uploads/bsk-pdf-manager/2019/12/TC2030-IDC-NL-Datasheet-Rev-B.pdf) temas geometrisidir. Kartta takılı konnektör yoktur; J201 satın alma BOM'undan çıkarıldı. Altı temasta lehim pastası yoktur. Üç hizalama deliği 0,9906 mm, pad çapı 0,7874 mm ve grid 1,27 mm'dir. Delik toleransı, son yüzey kaplaması, prob erişimi ve 0,6 mm kartın desteklenmesi montajda doğrulanmalıdır.

| Pin | Hat | Fikstür davranışı |
|---|---|---|
| 1 | GND | Ortak referans |
| 2 | MCU_3V3 | Yalnız yüksek empedanslı hedef gerilim algılama |
| 3 | USB_SERVICE_DM | USB D− |
| 4 | USB_SERVICE_DP | USB D+ |
| 5 | MCU_BOOT_N | Açık drenajla düşük yapılabilir |
| 6 | MCU_MR_N | Açık drenajla reset isteği |

Bu pin dizilimi **projeye özeldir; standart SWD kablo eşlemesi değildir**. Pin2'ye harici 3,3 V veya 5 V uygulanmamalı; kart kendi beslemesini kullanır. USB ESD, fikstürün 12 Mbit/s sinyal bütünlüğü, takma sırası ve gerçek programlama testi tamamlanmadı.

Üretici, merkezdeki gölgeli bölgede yol/via istemez. Stock KiCad footprint'indeki izin verilen yol ayarı kapatıldı. Çevredeki bakır için `.kicad_dru` kuralı **0,508 mm** açıklık uygular. Üreticinin altı temas pad'i kendi grid'inde 0,4826 mm aralıklı olduğundan bu altı pad'in birbirleri arasındaki mesafe çizimdeki gibi korunur. Kural çevredeki farklı netli bakıra uygulanır; tam yönlendirme ve maskeli çıkış geometrisi incelemesi ayrıca gerekir.

`scripts/hardware/check_v10_interfaces.py`, pinleri, pad/delik ölçülerini, pasta yokluğunu, seri dirençleri ve düşük giriş gerilimi hesabını kontrol eder. Geçici bir kartta yasak bölgeye ve pad'e fazla yakın iki yol ekleyerek hem keepout hem 0,508 mm kuralının hatayı yakaladığını sınar. Gerçek PCB'ye deneme yolu yazılmaz.

Pil J2, şarj J1 ve RF J202 fiziksel bağlantıları hâlâ eksiktir. Bu dört yeni footprint, bütün kasanın sığdığı veya cihazın üretime hazır olduğu anlamına gelmez. Kaynak kimlikleri [interface-sources.json](interface-sources.json) içindedir.

## J1 şarj teması — ayrı inceleme

[İki düz pad ve Harwin dış deney düzeneği](../research/charge-contacts/README.md) için pinli KiCad inceleme kopyası hazır. J1 aktif kartta hâlâ eksik; inceleme kopyasında dışarıda bekler. 7 × 4 mm kutu yalnız pad arayüzüdür; üst PCB tutucusu, kasa açıklığı/mühürleme, anahtarlama, ESD ve ters polarite koruması tamamlanmadı. J201 servis arayüzü yerine kullanılamaz.
