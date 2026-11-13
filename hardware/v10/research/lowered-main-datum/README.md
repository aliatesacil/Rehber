# Ana kart alt datumunu düşüren mekanik aday

Batarya, servo ve kapalı kamera ana gövdede kalır; 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri korunur. Yeni fiziksel numune gerektiren ölçümler yapılmış gibi kabul edilmedi.

Ana PCB alt datumunu 2,15 mm’den **2,00 mm**’ye indiren seçenek incelendi. ±0,04 mm montaj konumu yalnız proje varsayımıdır; mesnetler ve üretim toleransı henüz tasarlanıp doğrulanmadı. 0,40 mm nominal kart için önceki üretici taramasındaki ±0,10 mm kalınlık aralığı kullanıldı. Tüm kombinasyonları kapsayan Z zarfı **1,96–2,54 mm**; bu 0,58 mm bir PCB değildir.

Bu zarf, 0,10 mm proje boşluğu ayrıldıktan sonra servo altında **0,31 mm monte parça yüksekliği** bırakır. Önerilen B yüzü nRF modülü için 1,45 mm gövde+lehim ekranı ve 0,37 mm taban yalıtımı üst yüzeyiyle en küçük taban boşluğu **0,14 mm**. Modül/taban/lehim maksimumları üretim lotuyla onaylanmadı. **Gerçek KiCad U901 hâlâ F yüzünde servo altında; arka yüz yerleşimi veya fanout yeniden çizimi yapılmadı.**

Kamera kartının bütün 65 courtyard-yükseklik prizması ve PCB kutusu 0–45° boyunca 1° uç konveks zarfı ve yarıçap*(1−cos(0,5°)) ilavesiyle tarandı; 0,20 mm hareket boşluğu eklendi. Aynı modelde önceki üst tolerans penceresi 292,1423 mm² iken yeni tüm-Z zarfında eski/bilinmeyen J701 yükseklik ekranıyla **226,7064 mm²**. J701’in iki yüksekliği de üretici maksimumu değildir.

Kesimden sonra kalan en büyük poligon **745,5336 mm²**; bağımsız 3,7600 mm² ada yerleşim kapasitesine sayılmadı ve SCAD’den çıkarıldı. Önceki aşamadaki bütün R/RN/TP/bazı çıplak portların 259,0825 mm² talebini bedelsiz silen aşırı iyimser koşullu model, yaklaşık 99,9821 mm² alan payı verir. **Bu gerçek parça sığması değildir:** bu muafiyetlerin yükseklikleri uygun kabul edilemez; 238 ana parça yüksekliği hâlâ bilinmiyor. İnce boyun/kenar/mesnet/rijitlik/yerleşim boşluğu/routing hesabı yok.

`mechanical/v26-lowered-main/lowered_main.scad` yeni kesimli PCB mekanik rezervini üretir. Yeşil görünüm yerleşmiş parçaları göstermez. Şekil **KiCad Edge.Cuts’a aktarılmadı**; native ana 295 + sağlık45 + kamera65 korunur. Güncel KiCad projesi pakette `hardware/v10/research/four-layer-thin-main/rehber-v30-four-layer-main.kicad_pro` içindedir; 181 eski DRC,750 çizilmemiş bağlantı ve165 gövde dışı courtyard sürer.

11 OpenSCAD rezerv kesişimi boş çıktı: kesilmemiş ana kart Z zarfı ile kasa/batarya/sağlık/servo; önerilen arka RF gövdesi ile kasa; kesilmiş ana kart ile kamera elektroniği ve eski taşıyıcı ayrı ayrı 0/22,5/45°. Son altı yalnız örnek açılardır; taşıyıcı için sürekli hareket kanıtı değildir. Ana karta monte bütün parçalar bu hacim kontrolüne dahil değildir. Sürekli zarf yalnız modellenen kamera elektroniğine aittir; eski kamera–taşıyıcı çakışması ve belirsiz FPC ortadan kalkmış sayılmaz.

Bağımsız aralık köşe hesabı 0,31/0,14 mm bütçeleri doğruladı; native PCB’den295 footprint ve U901 F yüzü ayrıca okundu. Fiziksel çakışmasızlık, toplam ağırlık, pil, RF, güvenli sıkışma kuvveti, dayanıklılık, ergonomi veya gerçek nabız/SpO₂ onayı verilmedi. Mevcut firmware değiştirilmedi.
