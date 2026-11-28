# Küçük hoparlör: AS01208MS-SC12-WP-R

**Koşullu aday; aktif hoparlör değiştirilmedi.** Hedef 47 × 41 × 9,85 mm, kordon dahil en fazla 60 g. Daha küçük hoparlör önceki küçük direnç/RF/DTR/J1/eSIM seçenekleriyle ayrı KiCad incelemesinde birleştirildi. Tam yerleşim ve işitilebilirlik doğrulanmadı.

- [KiCad inceleme PCB’si](joint-placement/joint-xy-review.kicad_pcb)
- [Yerleşim görünüşü](joint-placement/preview.png)
- [Kaynak, güç ve hacim değerlendirmesi](screen.json)
- [Bağımsız pin/net ve geometri kontrolü](joint-placement/readback-check.json)

## Kaynak ve boyut

[PUI üretici PDF’si](https://api.puiaudio.com/file/3227349b-f609-45d7-8701-506dd10fd557.pdf) indirildi; 2–4. sayfalardaki akustik koşullar, mekanik çizim ve temas alanları görsel incelendi. Kaynak SHA256 kaydedildi; PDF dağıtılmaz. Gövde 12 × 5,5 × 3 mm, nominal kütle 0,8 g, empedans 8 Ω ±%15, anma/azami güç 0,3/0,5 W. Serbest toplam yükseklik 3,6 ±0,2 mm, çalışma yüksekliği 3,1 ±0,1 mm. Parçanın IPX8 ifadesi bütün bilekliğin su dayanımı değildir.

İki temas landı 1,5 × 1,5 mm, merkez aralığı 10,55 mm; lehim pastası yoktur. Üretici çiziminin gövdeye göre pad başlangıç noktası ve fiziksel polarite işareti kesinleştirilmedi. İnceleme ayak izinde y=2 mm pad merkezi, pin1=SPK_P ve pin2=SPK_N **proje varsayımıdır**. Her iki uç amplifikatör çıkışıdır; GND'ye bağlanmaz. Bu ayak izi üretime verilmemelidir.

13 × 8 mm çevre kutusu gövde toleransı ve ölçüsü açıklanmamış conta uzantısı için geçici 2 mm pay içerir. Bu pay üretici ölçüsü değildir. Serbest yüksekliği ve ek payı kapsamak için 4 mm tahsis önerilir. Yay ön yükü, conta basılması, tutucu ve ses çıkış kanalı tasarlanmadı. PDF'deki yay grafiğinin birim etiketi belirsiz olduğundan ondan onaylı kuvvet sınırı çıkarılmadı.

## Yerleşim sonucu

80 sıralama sonunda **192 gerçek footprint içeride, 62 dışarıda** kaldı (toplam 254). Önceki birleşik denemede 175/79 idi. Sabit hoparlör kutusunun kart içinde kapladığı alan 31,95 mm² azaldı; diğer adaylar korununca model alan açığı **32,264 → 0,314 mm²** oldu.

Alan açığının küçülmesi tam sığma değildir. Boşlukların şekli ve dağılımı nedeniyle 62 parça hâlâ dışarıdadır. Pahların alanını hesaba katmak toplam alan alt sınırını sıfırlayabilir; parçalara geçerli konum vermez. Bütün pin/net eşleşmeleri, 875 padin sınır kutusu köşeleri ve üç karşı yüz RF yasağı denetlendi. Kutular arasında çakışma yoktur; sinyal/güç yolları henüz çizilmedi.

Önceki küçük eSIM, pil ve kamera soketleri hâlâ alan kutularıdır; eski elektrik footprint'leri dışarıda tutulur. Şarj temasının üst tutucusu ve mühürleme alanı da eksiktir. Dolayısıyla bu çalışma bütün cihazın montaj alanı hesabı değildir.

## Ses için ayrılmamış hacim

[Sonraki bağlı boşluk incelemesi](../../../../mechanical/v11/acoustic-study/README.md): kaba CAD'de 0,25 mm yüzey payında 2,893 cm³ bağlantılı hacim bulunuyor; 0,50 mm payda hoparlör yanındaki bölge 0,558 cm³'e ayrılıyor. Gerçek arka menfez ve kapalı hazne tasarlanmadığından bu sonuç katalog koşulunun sağlandığını göstermez.

PUI'nin 87,5 ±3 dB verisi 2 kHz, 1,55 Vrms, 10 cm ve **2 cm³** kutu koşulundadır; verilen frekans aralığı 800–20.000 Hz'dir. Bu sonucu bilekliğin henüz tasarlanmamış boşluğuna aktaramayız.

Sol PCB kolunun üzerinde x=2..23, y=31..39, z=3,2..8,85 mm bölgesi yalnız **0,9492 cm³ brüt hacim** sağlar. Hoparlör, duvarlar ve diğer parçalar çıkarılmadan bile katalogdaki 2 cm³ burada bulunamaz. Aynı ölçüm koşulunu sağlamak için başka bir hacme bağlantı ve kapalı arka hazne gerekir. Daha küçük hazne kullanılabilir, ancak ses seviyesi/frekans tepkisi yeniden ölçülmelidir. Bu çalışmada 2 cm³ boşluk ayrılmadı; konuşmanın dış ortamda anlaşılabildiği iddia edilmez.

## Elektrik gücü ve yazılım

Mevcut MAX98357A, 3 dB donanım kazancı ve yazılımdaki 0,5 tam ölçek tepe sınırıyla korunur. [ADI veri sayfasının](https://www.analog.com/media/en/technical-documentation/data-sheets/MAX98357A-MAX98357B.pdf) 2,1 dBV referansı ve 3,6 dB üst kazancı kullanıldı. +0,2 dB tepki payı, varsayılan %1 DAC payı ve 6,8 Ω direnç modeliyle sinüste yaklaşık 0,146 W; aynı tepeye sahip en yüksek RMS dalgada 0,292 W hesaplanır. Bu, 0,3 W anma değerine çok yakındır.

Küçük hoparlör donanıma alınırsa, ilk devreye alma için **0,4 tepe sınırı adayı** aynı modelde yaklaşık 0,187 W verir. Bu değer firmware'e uygulanmadı; aktif hoparlör de değiştirilmedi. Hesap empedansın frekansla değişimini, bobin DC direncini, diyafram hareketini, ısınmayı veya gerçek DAC hata üst sınırını doğrulamaz. Gerçek çıkış gerilimi ve ses ölçümü gerekir. Yalnız ses gücünü azaltarak yardımcı işlevin yeterli kaldığını varsaymak doğru olmaz.

Nominal parça kütlesi farkı 0,7 g'dır; yeni hazne/tutucu ağırlığı bilinmediğinden toplam cihaz ağırlığına otomatik kazanç yazılmadı.

## Yeniden üretme

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --compact-speaker --trials 80
python3 scripts/hardware/check_v11_joint.py --compact-speaker
python3 scripts/hardware/preview_v11_joint.py --compact-speaker
python3 scripts/hardware/screen_v11_speaker.py
```

Aktif elektrik kartı, fiziksel kasa ve firmware aynı kaldı. Akustik hazne, pad/gövde referansı, polarite, conta, ön yük, sınırlama ve konuşma anlaşılabilirliği çözülmeden bu aday nihai seçim değildir.
