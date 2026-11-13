# İşlemci grubunda çakışmayı engelleyen yerleşim araması

**U201 işlemcisi, C201 ve C202 artık arama sırasında birbirinin üstüne yerleşemiyor.** Mevcut parça geometrileri ve elektriksel yakınlık sınırları korunur. Bu çalışma 47 × 41 × 9,85 mm ve kordon/toka dahil en fazla 60 g hedefinin bir adımıdır; tam devre yerleşimi hâlâ çözülmedi.

[KiCad karşılaştırma galerisi](mcu-cluster-review.kicad_pcb) · [Görsel](mcu-cluster-review.png) · [Doğrulama raporu](validation.json) · [Bütün kart çizimi](whole-board-cp/full-search.png)

Galeri solda eski ipucundaki U201/C202 çakışmasını, ortada düzeltilmiş başlangıcı, sağda arama sonucunun işlemci grubunu gösterir. Üç ayrı kopya nedeniyle referanslar tekrarlanır; native UUID'ler benzersizdir. Bu dokuz parçalı karşılaştırma dosyası tam elektrik PCB'si değildir. Ana kart ve yazılım değiştirilmedi.

## Değişiklik

Önceki arama, işlemci besleme pinleriyle kondansatörleri yakın tutuyor, ancak parçaların kesişmesini yalnız ceza puanıyla azaltıyordu. Yeni sürümde grubun üç parça çifti için çakışmama zorunlu hâle geldi. Tek parça hareketlerinde izinli konum bölgeleri komşu parçalar çıkarılarak hesaplanır; bunlar pinlerin mevcut L1 mesafe sınırlarıyla kesiştirilir. Birlikte taşıma, dönüş ve yer değiştirme sonrasında koşul yeniden denetlenir.

Başlangıçtaki bir iç çakışma OR-Tools ile giderildi. Parça yönleri korunarak C201 0,343 mm sola, C202 0,507 mm yukarı, U201 0,507 mm sağa taşındı. Toplam konum değişimi 1,357 mm; bu yerel konum onarımının optimumudur, bütün kart için optimum değildir. Onarım diğer gruplarla yeni çakışmalar oluşturabilir; aşağıdaki tabloda bunlar da sayılır.

Native KiCad'da yeniden oluşturulan üç görünümün her biri tekrar açılarak kontrol edildi: dokuz footprint'in pad-netleri korunur, courtyard'lar modele eşittir ve besleme pinlerinin koordinatları modelle en fazla 0,5 µm yuvarlama farkıyla eşleşir. Dokuz native pad mesafesi de sınırları sağlar. Bu kontrol güç/sinyal yollarının çizildiği veya donanımın çalıştığı anlamına gelmez.

## Sonuç

183 girdi, 128 bağımsız gerekli R/C, sekiz elektriksel yakınlık kuralı ve önceki 48 U2 seçeneği korunur. Geometri, sabit engeller veya mesafe sınırları küçültülmedi.

| Aşama | Toplam çakışma | Kesişim alanları toplamı | İşlemci grubunda çakışma |
|---|---:|---:|---:|
| Önceki ipucu | 55 | 30,835174 mm² | 1 |
| Düzeltilmiş başlangıç | 58 | 33,732122 mm² | 0 |
| 50 saniyelik arama | 65 | 25,820026 mm² | 0 |

11.898.027 iterasyon ve 236 tam önbellek karşılaştırması kaydedildi. Birleşik ceza puanı onarılmış başlangıçtaki 49,479522'den 43,144976'ya indi; sayı artarken kesişim alanı azaldı. Bu kez U2 için önceki galerinin S4 seçeneği (`shape-7-7.5`, 6,214 × 6,054 mm) seçildi. Sekiz yakınlık kuralı ve üç zorunlu çakışmama koşulu geçti. **Sonuç INVALID_HINT; tam sığma kanıtlanmadı ve arama ana PCB'ye uygulanmadı.** Önceki 55 çakışmalı aday karşılaştırma için korunur.

Kalan büyük kesişimler C4/J201, C25/STOP desteği, C9/U603, U201/J701 ve işlemci/şarj bobini çevresinde toplanır. Bunlar komşu grupların birlikte yeniden yerleşmesini gerektirir. Yeni işlemci kuralı kaldırılarak düşük puan elde etmek geçerli çözüm sayılmamalı.

## Denetim ve yeniden üretim

- `seed_v11_hard_clusters.py`: aynı parça modelleri üzerinde yerel OR-Tools onarımı; yalnız zorunlu parça çiftlerini ekler.
- `prepare_v11_hard_clusters_search.py`: 183 girdiyi ve üç zorunlu çifti C++ girdisine aktarır.
- `anneal_v11_hard_clusters.cpp`: 50 saniyelik arama; `full-input.txt` girdisi, `full-raw.txt` standart çıktısı ve `full-run.txt` günlüğü.
- `check_v11_hard_clusters_search.py`: kaynak hash'leri, bütün parçalar, geometri, sekiz mesafe ve üç zorunlu çifti bağımsız denetler.
- `tests/placement/hard_clusters.cpp`: gerçek C++ konum hesaplayıcısını bağımsız ayrık hücre doluluk yöntemiyle karşılaştırır. **35.280 konum/bölge kontrolü** geçti; bu sayı fiziksel donanım testi değildir. Kenarların değmesi, iki yüz, birden çok komşu ve pin mesafesi birlikte sınanır.
- `input-guard-check.json`: çakışmalı eski girdi kod 4 ile reddedildi, onarılmış girdi kabul edildi.
- `build_v11_hard_cluster_gallery.py` ve `verify_v11_hard_clusters.py`: KiCad galerisini oluşturur; kaydedilmiş dosyayı, pin koordinatlarını, korunmuş modeli ve kaynak zincirini denetler.

Betikler proje kökündeki `scripts` klasöründedir. Native işlemler `source scripts/env.sh` ortamını, yerel onarım OR-Tools kurulu Python'u kullanır. Galeri B.Cu/F.Cu, courtyard ve Dwgs.User katmanlarıyla dışa aktarılabilir. Arama zaman sınırı nedeniyle birebir aynı koordinatları yeniden üretmek zorunda değildir.

Pili kordonun sabit bir bölümüne taşımanın kabul edilip edilmeyeceği kullanıcıya soruldu; yanıt gelmeden bu mimari değişiklik yapılmadı. Güncel model pili ana kasada tutar. Bobinin güç uygunluğu, kamera/RF/eSIM, tüm yollar, fiziksel kasa ve gerçek ağırlık doğrulamaları açık kalır.
