# Yerel arka cep: nRF9151 için alt yüz yerleşim çalışması

Bu çalışma, batarya/servo/kamera tamamen ana gövdede kalırken nRF9151'in PCB alt yüzüne taşınabilmesi için yerel kasa boşluğu oluşturur. **Tam310 parçalı elektronik montaj, fiziksel güvenlik ve üretime hazır tasarım değildir.**

[OpenSCAD](rehber_nrf_pocket.scad), [kesit görünüşü](preview/rear-pocket.png), [denetim](reports/pocket-geometry.json). Kapalı47 ×41 ×9,85 mm korunur.270mAh/19×28×7,1mm BAT adayı, sağdaki servo ve0–45° hareketli kamera/kapak zarfları v14 ile aynıdır. Servo bağlantısı/kavrama/körük/kamera dinamik FPC'si önceki aşamadaki gibi açıktır.

| Katman | Nominal Z, mm | Kanıt sınırı |
|---|---|---|
| Yerel304L kapak,18×17mm | 0..0,300 | Stok kodu/yüzey/±0,05mm tolerans nitelendirilmedi |
| Flanş yapıştırıcısı9472LE | 0,300..0,432 | 0,132mm tipik; PA2200 yüzey ve tutma kanıtı yok |
| İç yalıtım adayı3M92 | 0,300..0,370 | Üretici0,070±0,019mm; uygulama/delik/kenar/yaşlanma testi yok |
| nRF9151 paket+lehim zarfı | 0,700..2,150 | Paket max1,3mm üretici; lehim0,15mm proje payı |
| Ana PCB yeri | 2,150..2,750 | 0,6mm yığın/yerleştirme toleransı henüz nitelendirilmedi |
| Servo gövdesi | 3,000..9,000 | Aynı21,2×15×6mm aday |

Cep içi X25..39 /Y5..18mm, yapışma flanşı X23..41 /Y3..20mm. Tüm kasa tabanı inceltilmedi: diğer bölgelerde1mm polimer taban korunur. Flanş üzerinde kalan polimer0,568mm nominaldir; üretim/darbe/bond dayanımı doğrulanmadı. Metal kapağın nominal hacmi yaklaşık91,706mm³; tipik yoğunluk7,9g/cm³ ile yaklaşık0,72448g. Çıkarılan polimer yaklaşık0,21908g; iki bant parçasına toplam0,10g **varsayımsal kütle payı** ayrıldı. Net tahmin+0,60540g; yeni toplam **56,8g geliştirme bütçesi**, gerçek tartım değildir. Ek kapak bağlantısı/koruyucu/sızdırmazlık/kablo kütlesi henüz nitelendirilmedi.

Nominal yalıtım–paket boşluğu0,33mm. PCB Z−0,05mm, lehim max0,20mm, metal+0,05mm proje payları ve bant92+0,019mm üretici toleransı senaryosunda0,161mm kalır. Bu senaryo gerçek montaj maksimumu değildir: PCB/düzlük/metal/lehim/yapışma toleransları ve sıcaklık/darbe/yaşlanma kanıtları açık. Nominal tam Z arayüzünde paket-lehim zarfı PCB'ye temas eder. OpenSCAD bu sıfır derinlikli yüzeyi non-manifold olarak ihraç eder; denetim bunun bütün noktalarının Z2,15mm ve hacminin0 olduğunu doğrular. Pozitif hacim çakışması veya basılabilir bir katı gibi yorumlanmaz.

63 pozitif hacim kesişim kontrolü boş; üç ek90/180/270° paket/kasa kontrolü boş. Önceki sürekli0–45° hareket sınırları korunur; yeni arka parçalar hareketli kutunun minimum Z'sinin altındadır. Bu kanıtlar rijit geometri içindir. nRF bypass/anten/RF parçaları, bütün PCB, teller, tape kenarları/retansiyon, metal RF etkisi/ısı/ten temasının uygunluğu ve sızdırmazlık dahil değildir.

[Üretici kaynakları](sources/provenance.json): Outokumpu Core304L/4307 fiziksel özellikleri,3M9472LE ve3M92.5413 maskeleme/ayırma bandı ayrıca okundu, nitelendirilmiş kalıcı yalıtım olarak seçilmedi. Malzeme modül/yoğunluk değerleri tüm kasa darbe/çevrim/tutma ispatı değildir; `E*t³` yalnız aynı açıklıkta bir malzeme-kalınlık göstergesidir.

[KiCad alt yüz seçenekleri ve310 parça sınırı](../../hardware/v10/research/servo-nrf-pocket/README.md). Modemin büyük alt yüz zarfı için yer açılır; mevcut tek kartın bütün parçaları hâlâ sığmaz. Varsayılan servo profili kapalı kalır; fiziksel kalibrasyon olmadan etkinleştirilmez.

`closed_body.stl` montaj görüntüsüdür, tek parça baskı değildir. `nrf_pcb_collision.stl` yalnız sıfır derinlikli arayüz denetim yüzeyidir; üretim/baskı parçası değildir.
