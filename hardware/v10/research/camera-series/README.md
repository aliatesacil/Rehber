# Kamera seri dirençleri: 0201 adayı ve kullanım sınırı

R702–R713 için **Panasonic ERJ1GNF22R0C** bulundu: 22 Ω, ±%1, ±200 ppm/K, 0,05 W, 0,60 × 0,30 mm (0201). [Üretici parça sayfası](https://industrial.panasonic.com/ww/products/pt/general-purpose-chip-resistors/models/ERJ1GNF22R0C). Önceki hassas ERJ1RH ailesi 1 kΩ’dan başladığı için 22 Ω numarası o aileden türetilmedi.

**Mevcut 0402 dirençler korundu.** Ortalama güç incelemesi tek başına darbe uygunluğunu göstermediğinden aktif PCB’ye veya güncel kamera-bypass incelemesine ikame yapılmadı. Olası courtyard kazancı 12 parçada **7,5708 mm²**; tasarıma yazılan kazanım **0 mm²**. Bu toplam küçük alan farkıdır, kullanılabilir tek parça boşluk veya tam sığma kanıtı değildir.

[Hesap raporu](screen.json) · [12 gerçek bağlantı](series-connections.csv) · [24 yük/hız senaryosu](power-envelope.csv) · [Bağımsız kontrol](check.json) · [KiCad aday footprint](RehberSeries.pretty/Panasonic_ERJ1GN_0201_REVIEW.kicad_mod).

## Hesap ve eksik kanıt

Varsayımsal 85 °C ortamda katalog eğrisiyle azaltılmış güç 36,364 mW; seçilen yarı güç bütçesi 18,182 mW. Bu sıcaklık ten temas hedefi veya ölçüm değildir. Tolerans ve 105 K sıcaklık farkıyla direnç alt sınırı 21,32262 Ω olarak alındı.

İdeal, yığılmış kapasitif yük modelinde tam şarj/deşarj için ortalama üst sınır `C × V² × f` olur; f tam çevrim sayısıdır. Çevrimdeki iki kenar ayrıca ikinci kez çarpılmaz. Sürücü iç direnci, gerçek hat empedansı, çınlama ve arıza bu modelde yoktur.

| Varsayım | Ortalama üst sınır | 18,182 mW bütçesi |
|---|---:|---|
| 3,6 V, 25 pF, 20 MHz | 6,48 mW | Altında |
| 3,6 V, 25 pF, 50 MHz | 16,20 mW | Altında |
| 3,6 V, 25 pF, 100 MHz | 32,40 mW | Üstünde |

25 pF / 3,6 V için bu ortalama bütçenin sınırı yaklaşık 56,12 MHz. Bu değer **onaylanmış kamera hızı değildir**. Aynı ideal modelde 50 MHz örneğinin anlık tepe gücü yaklaşık 608 mW çıkar; ortalama güç ile darbe sınırı farklıdır. 25 V eleman gerilim sınırı da düşük ohmlu direncin sürekli güç sınırını ortadan kaldırmaz.

[Üretici teknik kılavuzu](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/DMA0000COL11.pdf), PDF sayfa 16 / basılı sayfa 15, darbe hesabı için paket ailesine bağlı K ve VPmax kullanır. Tabloda ERJ1GN/0201 yoktur; daha büyük paketin katsayısı buraya taşınmadı. Parçanın bu tekrarlanan darbelere uygunluğu açık kalır.

Firmware’de XCLK **20 MHz** tanımlıdır; bu giriş saati sensörün çıkardığı PCLK frekansının kanıtı değildir. Gerçek sürücü/sensör saat ayarı, GPIO + iz + FPC toplam yükü, kenar dalga şekli ve darbe dayanımı doğrulanmadan ikame onaylanamaz. Seri dirençlerin kaynak çıkışına yakınlığı da ayrı yerleşim gereğidir.

## Geometri ve doğrulama

Üretici [lehim alanı çizimindeki](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf) 0201 aralıklarından a=0,35, b=0,85, c=0,30 mm seçildi: iki 0,25 × 0,30 mm pad, merkezler ±0,30 mm. Mevcut küçük direnç çalışmasındaki 0,25 mm montaj payı korundu. Footprint yalnız adaydır; üretim/montaj onayı yoktur.

12 direncin gerçek KiCad pin/net bağlantısı ve sürücü çıkışı okundu. 24 senaryo bağımsız olarak kondansatörün her kenardaki enerji kaybı üzerinden sınandı; hesaplar uyumlu. Üç üretici PDF sayfası görsel olarak incelendi. Kaynak URL, SHA256 ve inceleme kaydı [sources.json](sources.json) içindedir. Aktif kart, firmware ve **233/21 kamera-bypass yerleşimi değişmedi**.

```sh
source scripts/env.sh
python3 scripts/hardware/screen_v11_series_resistors.py
python3 scripts/hardware/check_v11_series_resistors.py
```
