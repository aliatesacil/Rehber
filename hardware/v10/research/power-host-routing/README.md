# Üst ana kartın yerel güç bağlantıları

[KiCad projesi](host/rehber-v46-power-host.kicad_pro) · [bağımsız native kontrol](native-check.json) · [temizlik](cleanup-check.json) · [adacık incelemesi](orphan-check.json).

v45'te taşınan sekiz bileşenin ardından oluşan sarkık uçlar 59 turda temizlendi. **163 eski bakır öğesi** kaldırıldı; her turda yeniden dolgu ve 284 ana kart footprint'inin bütün pad bağlantı grupları tekrar karşılaştırıldı, değişiklik kabul edilmedi. Ardından hiçbir mevcut pad'e bağlanmayan ve kaynakta taşınmış bileşenlere bağlı olduğu kanıtlanan 35 PRE + 38 REQ = **73 bakır öğesi** kaldırıldı. GND için adacık varsayımıyla silme yapılmadı. Başlangıçtaki 704 öğeden kalan 468 öğenin kimliği, geometrisi, genişliği, katmanı ve ağı aynıdır.

Yeni **29 iz + 15 via** ile üst bölgede şu yerel bağlantılar kuruldu:

- J2101 PRE pin 1/2 → sağlık-host J1901 pin 3.
- J2101 OUT pin 5/6 → FB901 ferritinin pin 1 girişi.
- J2101'in altı GND pini ve J1901'in dört GND pini → mevcut RF bölümünün GND referansı.
- J2101 PG pin 11 → yerel R13 pull-up direnci.

Ana kart 284 footprint, 1444 pad ve 512 iz/via öğesi içerir. Schematic pin/ağ/tür/alan sözleşmeleri, footprint pozları, PCB kenarları ve keepout/zone sınırları korundu. Proje ve özel `.kicad_dru` kuralları değiştirilmedi. Bütün eski pad grupları yeni bakırda korunur; yalnız amaçlanan aynı-ağ birleşmeleri oluşur.

Yeni bakırın tamamı `--all-track-errors` ile kontrol edildi; yeni iz/via kimliklerine ait native ihlal yok. Ayrı katman geometrisi kontrolünde yeni bakırın yabancı pad/iz/via ile en küçük mesafesi yaklaşık **0,285 mm**, yeni deliklerin diğer deliklerle en küçük aralığı **0,322 mm**. Yeni bakırın native kart / footprint track-via keepout mesafesi en az **0,223 mm**; bu alanlar ayrıca geometrik olarak incelenir. J1901 pin 15 dönüşü, J901 RF keepout'undan uzaklaşacak şekilde şaşırtıldı. Bu değerler üretim, RF veya akım yeterliliği değildir.

İki gerçek kopukluk örneği kontrol edildi: PRE'nin iç katman besleme izi kaldırılınca sağlık portu ayrılır; ortak güç dönüş via'sı kaldırılınca J2101 GND pin 3/4 RF referansından ayrılır. Kaynak 715 ratsnest değeri bu örneklerde 716 / 717 olur. Net adlarının eşitliği fiziksel bağlantı yerine kullanılmadı.

**Bütün ana kart hâlâ tamamlanmadı.** ERC 0 hata / aynı 4 eski uyarı; raporlanan DRC kayıtları 366 → 334, native ratsnest 735 → 715. DRC JSON içindeki açık bağlantı kayıtlarının sayısı, native ratsnest ile aynı ölçüt değildir. Birleşik 17 referanslı kartın yerel ERC/DRC/kopukluk 0 sonucu korunur; ana kart için bu sonuç iddia edilmez.

U201 PD4 / PD5 bağlantıları hâlâ gövde dışında, sırasıyla X = 77,7 / 77,3 mm'dedir. REQ ve PG'nin MCU uçları bağlı değildir. Alt soldaki U2 buck çıkışı da üst PRE koluna bağlı değildir; sağlık portuna gerçek çalışan pil beslemesi sağlandığı iddia edilmez. Önce bu ana yerleşim ve besleme geçişi çözülmelidir. Fiziksel SIM/güç flexi, veri bağlantıları, ana PCB/kamera hareket çakışması, RF/PDN, termal ve üretim doğrulaması açık.

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır; kapalı hedef 47 × 41 × 9,85 mm, kordon/toka dahil en fazla 60 g. Mevcut bileşen pozları korunur; bu, eski mekanik çakışmaların giderildiği veya yeni deliklerin kart dayanımının ölçüldüğü anlamına gelmez. Tam sığma, kütle/dengesi, güvenli kuvvet/ömür, pil süresi, gerçek sağlık/OCR işlevleri ve Türkiye operatör/IMEI kabulü doğrulanmadı. Firmware değiştirilmedi; fiziksel numune test edilmedi.
