# BM25 lehim alanı incelemesi

[KiCad proje](bm25-land-review.kicad_pro) · [PCB](bm25-land-review.kicad_pcb) · [Native kontrol](native-check.json).

![Native KiCad geometrisi](land-review.png)

Hirose'nin [üretici kataloğunun dağıtıcı kopyası](https://static.chipdip.ru/lib/253/DOC060253785.pdf) indirildi; 3. sayfadaki ana kart soketi ve esnek devre fişi çizimleri görsel olarak incelendi. PDF'nin metadata tarihi ve sayfa damgası Şubat 2025'tir; tablolarda **BM25-4S/2-V(51)** ve **BM25-4P/2-V(51)** bulunur. Bu tarih, yeni bir elektriksel revizyonun yayımlandığını kanıtlamaz.

Ana kart soketinde 16, fişte 10 bakır lehim alanı çizildi. Her iki tarafta dört sinyal alanı vardır; kalan alanlar güç kontaklarına aittir. Lehim alanlarının sayısı, bağımsız elektriksel uç sayısı değildir. **Üretici pin numaraları ve eşleşme yönü bu katalogda verilmediğinden hiçbir pad numaralandırılmadı veya bir nete bağlanmadı.**

| Kontrol | Ana kart soketi | Fiş |
|---|---:|---:|
| Sinyal alanı adımı | 0,40 mm | 0,40 mm |
| Bakır alanların nominal dış sınırı | 4,92 × 2,90 mm | 3,85 × 2,90 mm |
| Nominal gövde | 5,00 × 2,60 mm | 3,93 × 2,60 mm |
| Lehim alanı sayısı | 16 | 10 |

Native dosyadan okunan konumlar, simetri, pad boyutları ve bakır dış sınırları ayrı betikle denetlendi. Katalogdaki üretim toleransları, güncel çizimdeki gövde toleransları ve maske/pasta prosesi henüz birleştirilmedi. F.Mask nominal bakır boyutuyla yalnız görselleştirme içindir; F.Paste üretilmedi. Katalogda gösterilen yalıtım alanı için üretim kuralı veya bağlantı yolları oluşturulmadı.

Mevcut ana kart modelindeki J2 rezervi 5,70 × 3,40 mm'dir. Katalog51 nominal gövdesi ve bakır sınırı bunun içinde kalır. Ancak karşılaştırma yalnız nominal ölçüdür; güncel53 eşdeğerliği, toleranslar, fikstür/montaj erişimi, yalıtım bölgesi, FPC çıkışı ve ana kart bağlantı yolları doğrulanmadığından mevcut rezerv onaylanmış sayılmaz. İnceleme footprint'inin courtyard merkez çizgisi ve çizgi kalınlığı da doğrudan gerçek montaj sınırı kabul edilmemelidir.

Güncel [soket](https://www.hirose.com/en/product/p/CL0677-1200-0-53) ve [fiş](https://www.hirose.com/en/product/p/CL0677-1201-2-53) ürün kayıtları53 son ekini taşır. Doğrudan kontrollü çizimlere erişim sağlanamadı.51/53 aynı aileden olsa da pin, gövde ve lehim alanı eşdeğerliği varsayılmadı. Ana devre ve J2 DF65 footprint'i korunur; bu iki bağlantısız footprint ana PCB'nin yerine geçmez.

Gerekli sonraki kanıt: seçilecek kesin51/53 SKU için kontrollü 2D çizim, fiziksel kontakların lehim alanlarıyla gruplanması ve iki parçanın eşleşme görünüşü. Bu geldikten sonra VBAT/GND/NTC terminal eşlemesi, sembol/footprint ve pil esnek devresi birlikte oluşturulabilir. Tam yerleşim, 9,85 mm katman yapısı, pil akımı ve 60 g hedefi doğrulanmış değildir.

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_bm25_land_review.py
python3 scripts/hardware/check_v11_bm25_land_review.py
```
