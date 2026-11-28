# v79 — Servo kablosu, servo yüksekliği ve devre yeri düzeltilmiş PoC kasası

> **Yeni sürüm: [v80](../v80-poc-baski-oncesi/README.md).** v80, basılan parçaları birbirine karşı denetledi: kapağın iç dudağı vida direklerine basıyordu. Basmak için v80'i kullanın.

Tarih: 14 Kasım 2026. Önceki: [v78](../v78-poc-kablo-yollari/README.md) (değiştirilmedi). CAD: [poc79.scad](poc79.scad).
- Kontroller: [check_poc79.py](../../scripts/mechanical/check_poc79.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc79.py](../../scripts/mechanical/print_check_poc79.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![v79, tambur ekseninden kesit, önden](preview/2-section.png)

Kesitte soldan sağa: servo ve üstünde yükseltilmiş kubbe; tambur ve altında ön kart ile nabız sensörü; mil yatağı; titreşim sürücüsünün yeri; tuşlar ve anahtar. Kesilen yüzeyler gri.

**İstek:** v77 ve v78'i yeniden kontrol etmek, hata varsa düzeltmek.

v78, v77'nin kablo yollarını düzeltmişti; aşağıdaki sorunlar v78'de de duruyordu. Dış ölçü aynı: 70 × 63 × 33 mm. Kubbe kapağın üstünde 1,7 mm yerine 4,5 mm yükseliyor.

## Bulunan ve düzeltilen hatalar

| # | Sorun (v77 / v78) | Kanıt | Düzeltme (v79) |
|---|---|---|---|
| 1 | **Servo kablosu oluğu yanlış uçtaydı.** v77, kablonun "milin karşısındaki uçtan" çıktığını varsayıp oluğu servonun altına koymuştu | SG90 çiziminde kablo, mile **yakın** uçtan çıkıyor (önceki inceleme çizimi ters okumuş). Kasada bu uç üstte ve kubbenin tavanına 0,4 mm uzaklıktaydı | Kubbenin içi 3,2 mm yükseltildi. Kubbenin arkasında bir kablo bacası ve kapakta ona denk gelen bir çentik var. Kablo servonun üstünden arkasına iniyor, oradan v78'in raf önü kanalına giriyor (yeni kanallar WT1–WT4). Alttaki oluk da duruyor: kablo hangi uçtan çıkarsa çıksın yolu var |
| 2 | **Servo + kol yüksekliği 1 mm kısa modellenmişti** | Çizim, servo tabanından kolun üstüne 31 mm veriyor; model 30,0 mm sayıyordu. Tamburun eksen boyunca payı 0,5 mm'ydi; 1 mm kaydırılınca mil yatağına çarpıyordu | Tambur artık 31 mm'ye göre yerleşiyor ve 1,5 mm kısa (14,5 mm). İki ucunda 1,0 mm pay var; tambur 0,9 mm sola ve sağa kaydırılarak sınandı. Mil yatağı, kapak parmağı ve tuşlar yerinde kaldı |
| 3 | **Küçük devrelere yer yoktu** | Pertinaksa 16 × 13 × 6,9 mm ayrılmıştı (30 delik). Buraya TPS7333, üç elektrolitik kondansatör, BC337, iki diyot ve 13 direnç girmeliydi. Zorunlu 470 µF genellikle Ø8 × 12 mm; rafın altında 7,4 mm var | Devreler bölündü (aşağıdaki tablo). Regülatör için yeni **ön kart**: 7 × 5 delik, nabız sensörünün üstünde, tamburun altında. Bu hacim, kamera kablosu v77'de tamburun arkasına alınınca boşalmıştı. Titreşim sürücüsüne motorun yanında yer ayrıldı |
| 4 | **Tuş başlıkları sıkışabilirdi** | READ başlığının flanşı kapaktaki mil parmağına 0,10 mm, STOP'unki vida direğine 0,16 mm uzaklıktaydı | 0,45 mm ve 0,5 mm. Flanşlar artık tolerans taramasında |
| 5 | **Anahtar kolunun yarığı kısaydı** | Yarık 2,2 × 4,2 mm'ydi. Ürün fotoğrafında kol ≈3,4 mm genişliğinde; 2 mm'lik hareketle ≈5,8 mm gerekir | Yarık 3,2 × 6,5 mm. Anahtarın bükük ayakları arkaya bakacak şekilde modellendi; ön duvar ayaklara 2,5 mm uzakta |
| 6 | **Tek tabla baskı dosyasında taban yoktu** (v76, v77, v78) | `poc78-build-plate.stl` 13,97 cm³; parçaların toplamı 40,99 cm³. Eksik 27 cm³ tabanın hacmi. OpenSCAD, tabanı yeniden içe aktarırken hata verip atlıyordu | Tabla artık parça ağları doğrudan birleştirilerek üretiliyor ve hacmi parçaların toplamıyla karşılaştırılıyor: 10 parça, 41,67 cm³ |

Küçük düzeltmeler:
- Kamera soketi kartın ön kenarından 22 mm içeride (set fotoğrafı yeniden ölçüldü; v77'de 21 mm). Kablo payı 7,2 → 6,4 mm.
- Nabız sensörünün penceresi 8 × 6 → 8 × 7,2 mm: çipin uzun kenarı (5,6 mm) bu yönde ve modülün yuvada 0,35 mm oynama payı var.
- Geliştirme kapağının penceresi 0,8 mm arkadan başlıyor; baca çentiğiyle arasında 2,2 mm kapak kalıyor.

## Devrelerin yeri

| Devre | Yer |
|---|---|
| TPS7333 (dönüştürücü kartıyla), 10 µF giriş, 10 µF + 470 µF çıkış | **Ön kart**, 7 × 5 delik (18 × 13 mm). Nabız sensörünün üstünde, tamburun altında. Kondansatörler yatık; kartın altı dahil en çok 12 mm |
| Ses süzgeci ve bölücüsü (3 × 1 kΩ, 10 kΩ, 2 × 10 nF) | **Bölme kartı**, 6 × 5 delik (16 × 13 mm), rafın altında. Parçalar yatık, en çok 4 mm |
| Tuş merdiveni (10 kΩ yukarı çekme, READ 10 kΩ, STOP 1 kΩ) ve pil bölücüsünün alt 100 kΩ'u | ADS1115 modülünün lehim deliklerinde |
| Pil bölücüsünün üst 100 kΩ'u, 1N5819, 1N4148 | Kablo üstünde, makaron içinde |
| Titreşim sürücüsü (BC337, 1 kΩ, 100 kΩ) | Motorun solunda, makaron içinde |

Ön kartın ve titreşim sürücüsünün hacmi modelde; yerleşim, montaj sırası, tolerans ve kablo ağı kontrollerine girdi. ADS1115'e ve kablolara takılan dirençler modellenmedi.

Listeye **SOP8/SOIC8 → DIP8 dönüştürücü kartı** eklendi (Robotistan, 16,05 TL, 14 Kasım'da stokta): TPS7333'ün bacak aralığı 1,27 mm, pertinaksa doğrudan oturmuyor. **Cihaz maliyeti 3.190 TL.**

## Kontroller: 94/94 temiz

| Grup | Sonuç |
|---|---|
| Yerleşim, erişim, kablo kanallarının boşluğu; **yeni:** servo yüksekliği ±0,9 mm | 19/19 |
| Montaj sırası (ön kart ve titreşim sürücüsü eklendi) | 19/19 |
| Sökme | 8/8 |
| Destekler (ön kart nabız sensörüne basıyor) | 14/14 |
| Baskı toleransı: 0,3 mm büyütülen 19 parça (ön kart, sürücü ve flanşlar eklendi) | 19/19 |
| Kablo ağı: kanallar tek ağ; hoparlör–amfi bağlantısı ayrı | bağlı |
| Her kablolu parça bir kanala değiyor | 14/14 |
| Kamera kablosu: 64 mm kablonun yolu 47,4 mm + dönüş payı 10,2 mm | 6,4 mm artıyor |
| Baskı: desteksiz basılabilir; tek tabla dosyası tam | 9/9 parça + tabla, ≈53 g PETG |

Kontrollerin dışında, sınırları görmek için yapılan sınamalar:
- Servo 3,0 mm yukarı kaldırılınca kubbeye değmiyor, 3,3 mm'de değiyor.
- Flanşlar 0,35 mm büyütülünce kapağa değmiyor, 0,45 mm'de mil parmağına değiyor.
- Tambur 0,95 mm sağa kayınca mil yatağına değmiyor, 1,15 mm'de değiyor.
- Yazılım testleri geçiyor: 248 senaryo / 2.394 kontrol ve 32 senaryo. Yazılım değişmedi.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde hazır. Hepsi tek tablada: `poc79-build-plate.stl` (198 × 189 mm).

| Dosya | Adet | v78'e göre |
|---|---|---|
| `poc79-base.stl` | 1 | Anahtar yarığı, nabız penceresi, tambur açıklığı |
| `poc79-shelf.stl`, `poc79-deck.stl`, `poc79-keyplate.stl` | 1 + 1 + 1 | Aynı |
| `poc79-lid-dev.stl`, `poc79-lid-closed.stl` | 1 + 1 | Baca çentiği, tambur açıklığı |
| `poc79-hood.stl` | 2 | 4,5 mm yüksek, arkasında baca |
| `poc79-drum.stl` | 1 | 1,5 mm kısa |
| `poc79-caps.stl` | 1 | Flanşlar kırpıldı |

v77 ya da v78'i bastıysanız taban, iki kapak, kubbe, tambur ve başlıklar yeniden basılmalı. Baskı ayarları: PETG, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, yalnız tambura 3 mm brim.

![baskı tablası](preview/build-plate.png)

Diğer görünümler: [geliştirme kapağıyla](preview/1-dev-lid.png), [kubbe](preview/3-hood.png), [kablo kanalları](preview/4-wires.png).

## Sınırlar

- **Fiziksel deneme yapılmadı.** Aşağıdakiler parçalar gelince ölçülüp `poc79.scad` başına yazılmalı, sonra iki kontrol yeniden çalıştırılmalı:
  - SG90 kablosunun hangi uçtan çıktığı. Mağaza fotoğrafları net değil; karar çizime dayanıyor. İki uç için de yol var.
  - SG90'ın tabanından kolun üstüne yükseklik (31 mm varsayıldı, ±0,9 mm pay var).
  - IC206'nın kolu (3,5 × 2,6 mm varsayıldı) ve ayaklarının yönü.
  - 470 µF kondansatörün ölçüsü (en çok Ø8 × 12 mm). Mağaza sayfasında ölçü yok.
  - Kamera kablosunun boyu, genişliği ve soketin yeri; v77'deki öbür ölçüler.
- Devrelerin yeri hesapla çıkarıldı; lehimlenip denenmedi. Ön kartta 7 × 5 deliğe regülatör ve üç kondansatör sığıyor, ama yerleşimi sıkı.
- Kamera kablosunun ±45° dönüşteki hareketi modelde yok; kablo sabit çizildi. Montajda dönüş denemesi kapak takılıyken de yapılmalı.
- Taban ağı OpenSCAD'e yeniden aktarılırken hata veriyor, ama kapalı bir ağ (denetimde "watertight"). Dilimleyicide bir kez önizlemeye bakın; bu makinede dilimleyici yok.
- Nabız sensörünün çipi kasanın alt yüzünden ≈1 mm içeride kalıyor. Bilekte okuyup okumadığı masa testinde denenmeli.
