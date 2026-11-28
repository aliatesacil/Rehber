# Pil bağlantısı: güncel kartla esnek devre çakışması

[Yeni KiCad lehim alanı incelemesi](land-review/README.md): üretici katalog51 çiziminden 16/10 bağlantısız alan aktarıldı ve native ölçüler doğrulandı. Güncel53 pin eşleşmesi henüz kesinleşmedi; J2 değiştirilmedi.

**Önceki yükseltilmiş pil esnek devresi, güncel 210/32 PICO-1 yerleşimiyle uyumlu değil.** Eski kontrol, reset gözetim entegresinin eski konumunu kullanıyordu. KiCad dosyasından okunan güncel U202 konumu ile aynı azami montaj zarfı tekrar hesaplandı. Esnek devreyi genişletmek bu yükseklik sorununu çözmüyor.

![Güncel kesit](preview/flex-current-section.png)

## Kanıt

- [Native okuma](reports/native-supervisor.json): TPS3808G33DBVR / U202, ön yüz, gövde koordinatında merkez (33,641; 25,360) mm.
- Projedeki 3,1 × 3,6 × 1,6 mm azami montaj zarfı yeni konuma taşındığında, eski 5 mm genişliğindeki yol ile kesişim **1,25546 mm³**; yeni 8 mm seçenekle **1,68017 mm³**.
- [Bağımsız OpenSCAD/CGAL kontrolü](reports/independent-check.json) 8 mm seçeneği için 1,68018 mm³ verdi. Aradaki fark 0,000013 mm³'ten küçük. Bu, fiziksel numune ölçümü değil, azami montaj zarfının ihlalidir.
- Eski yolun düz bölümünün altında, 0,25 mm taşıyıcı payıyla PCB üzerinde yalnız **0,45 mm** yükseklik kalır. Bu bölüm altında on ön yüz parça alanı bulunur; U202 dışındakilerin kesin yükseklikleri bu çalışmada doğrulanmadı.

[Hesap raporu](reports/flex-screen.json) eski konumda aynı algoritmanın sıfır kesişim verdiğini de gösterir. PCB, şema, pil ve firmware değiştirilmedi. Önceki “çakışma yok” raporu yalnız kendi kayıtlı eski yerleşimi için geçerlidir.

## 35 µm bakırlı seçenek

[Hirose BM25 montaj kılavuzunun](https://www.hirose.com/en/product/document?clcode=CL0677-1201-2-53&documentid=0001443197&documenttype=Guideline&lang=en&productname=BM25-4P%2F2-V%2853%29&series=BM25) 7. sayfası, 35 µm bakırda 1 A başına 1 mm güç yolu genişliği önerir. Projedeki 3,244 A senaryosu için iki güç hattı, bir 0,30 mm sıcaklık hattı, iki 0,25 mm aralık ve iki 0,30 mm kenar payıyla en az 7,888 mm gerekir. **8 mm seçenek**, güç hatlarını ayrı ayrı 3,30 mm tutar. Aralıklar ve toplam 0,15 mm esnek devre kalınlığı proje varsayımıdır.

Önceki 5 mm / 70 µm seçenek reddedilmiş veya onaylanmış sayılmaz: 35 µm kuralını kalınlıkla doğrusal ölçekleyerek üretici onayı çıkarılamaz. Yeni boyutlandırma da ısıl doğrulama değildir. Hesaplanan doğru akım kaybı konektör, daralan pad yolları, pil koruma devresi ve sıcaklık artışını içermez.

[8 mm OpenSCAD inceleme modeli](battery-flex-8mm-review.scad) çakışmayı görünür kılar; bir üretim esnek devresi değildir. BM25-4S/2-V(53) ve BM25-4P/2-V(53) için güncel ürün/doküman kimlikleri bulundu, fakat 2D çizimler indirilemedi. Bu nedenle terminal numaraları, lehim alanı ve eşleşme kutbu kesinleştirilmedi; J2 değiştirilmedi.

## Sonraki somut düzeltme

Önce U202'yi pil yolundan çıkarmak ve altında kalan parçaların yüksekliklerini denetlemek gerekir. [TI TPS3808 veri sayfasında](https://www.ti.com/lit/ds/symlink/tps3808.pdf) TPS3808G33DRVR, 2 × 2 mm WSON ve 0,8 mm azami yükseklik seçeneği bulunur. 0,15 mm lehim payıyla alt yüzdeki 1,4 mm sınırın altında kalabilir; **[WSON devre adayı](../supervisor-drv-candidate/README.md) hazırlandı, tüm karttaki alt yüz yerleşimi henüz bulunamadı**. Sadece paketi küçültüp aynı ön yüz konumunda bırakmak 0,45 mm açıklığı sağlamaz.

DRV pin numaraları DBV ile aynı değildir: RESET 1→6, GND 2→5, MR 3→4, CT 4→3, SENSE 5→2, VDD 6→1; termal pad toprağa bağlanmalıdır. Bu seçenek uygulanırsa şema, netlist, footprint, yerleşim kuralları ve besleme kondansatörü birlikte güncellenmelidir. Doğrudan footprint değiştirmek yanlış bağlantı oluşturur.

## Tekrarlama

```sh
source scripts/env.sh
python3 scripts/hardware/screen_v11_battery_flex_current.py
# trimesh ve OpenSCAD bulunan ortamda:
python3 scripts/hardware/check_v11_battery_flex_current.py
```

Tam devre yerleşimi, bağlantı yolları, pil paketi, FPC uçları, mekanik sabitleme, 60 g ve fiziksel pil süresi hâlâ açık.
