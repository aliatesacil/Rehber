# U2 güç grubunun farklı yerleşimleri

47 × 41 × 9,85 mm kasa ve kordon/toka dahil en fazla 60 g hedefi için beş yerel yerleşim seçeneği hazırlandı. **Tam devre yerleşimi çözülmedi.** Güç elektroniği, batarya ve fiziksel çalışma doğrulanmış değildir.

[KiCad inceleme galerisi](u2-shapes-review.kicad_pcb) · [Galeri çizimi](u2-shapes-review.png) · [Doğrulama](validation.json) · [Bütün kart araması](whole-board-cp/full-search.png) · [Önceki 241 parçalı elektrik projesi](../lte-inductor-2520/rehber-pico1.kicad_pro)

Galeri yalnız U2, L2 ve C8–C12'nin beş kopyasını yan yana gösterir. Aynı referansların tekrarlanması kasıtlıdır; bu dosya üretim PCB'si veya devre netlisti değildir. Footprint ve pad kimlikleri dosyada benzersizdir. Ana PCB, kasa ve yazılım değiştirilmedi.

## Yerel sonuç

DFE252012F bobini ve mevcut kondansatörler korunarak 0,01 mm konum ızgarasında, dört dönüş seçeneğiyle beş yerel problem çözüldü. Amaç, seçilen genişlik/yükseklik sınırlarında çevreyi küçültmektir; `OPTIMAL` yalnız bu sınırlı matematiksel modeli ifade eder. Fiziksel en iyi yerleşim veya en kısa güç yolu iddiası değildir.

| Galeri | Grubu çevreleyen dikdörtgen | Dikdörtgen alanı |
|---|---:|---:|
| Önceki düzen | 7,264 × 6,854 mm | 49,787456 mm² |
| S1 | 4,694 × 8,014 mm | 37,617716 mm² |
| S2 | 4,814 × 7,894 mm | 38,001716 mm² |
| S3 | 6,214 × 6,054 mm | 37,619556 mm² |
| S4 | 6,214 × 6,054 mm | 37,619556 mm² |
| S5 | 7,714 × 4,874 mm | 37,598036 mm² |

S3 ve S4 aynı dış ölçülerde farklı kondansatör dağılımlarıdır. Yedi parçanın ayrı courtyard alanları toplamı her seçenekte **34,790496 mm²** olarak kalır. Dış dikdörtgenin küçülmesi ek bakır/yol alanının kazanıldığını kanıtlamaz; tam kart modeli parça dikdörtgenlerini ayrı ayrı kullanır.

Her seçenek iki yüz ve dört dönüş için native KiCad footprint'leriyle yeniden üretildi: **40 seçenek, 280 pin yakınlığı kontrolü**, grup içinde sıfır courtyard çakışması. Yedi pin yakınlığı sınırı önceki tasarımla aynıdır; bunlar proje varsayımıdır, güç döngüsü/kararlılık onayı değildir. Son kaydedilmiş galeri yeniden açılarak 35 footprint'in konumu, yönü, pad-netleri ve courtyard geometrisinin modele eşit olduğu ayrıca denetlendi.

## Bütün kart sonucu

Yeni model önceki sekiz U2 seçeneğini ve diğer tüm girdileri korur; yalnız 40 alternatif eklenir. 183 girdi, 128 bağımsız gerekli R/C ve sekiz genel elektriksel yakınlık kuralı korunur.

| Ölçüt | Başlangıç | 50 saniyelik arama |
|---|---:|---:|
| Çakışma sayısı | 55 | 60 |
| Kesişim alanları toplamı | 30,835174 mm² | 28,812086 mm² |
| Birleşik ceza puanı | 45,763324 | 44,870136 |

12.631.760 iterasyon ve 251 tam önbellek karşılaştırması yapıldı. Bağımsız kontrol, sekiz yakınlık kuralının ve bütün girdilerin korunduğunu doğruladı. Sayı artarken alan ve birleşik puan azaldı. Sonuç **INVALID_HINT**; PCB'ye uygulanmadı. Son ipucunda U2 için eski 7 numaralı seçenek seçildi; yeni şekillerin bu aramada fayda sağladığı iddia edilmiyor. Önceki 55 çakışmalı aday korunur.

Ayrı bir geometrik kontrol, başlangıçtaki diğer 182 girdiyi sabit tutarak 48 U2 seçeneğinin tüm izinli konum bölgelerini çıkardı. Hiçbir seçenek çakışmasız konum bulamadı. Bu sonuç yalnız sabit komşulara bağlıdır; bütün kart için imkânsızlık kanıtı değildir. Komşu grupların birlikte taşınması veya mimari değişiklik gerekir.

## Yeniden üretim

1. KiCad ortamında `scripts/hardware/export_v11_flexible_power.py --group U2` çalıştırılır.
2. OR-Tools ortamında `scripts/common/solve_v11_flexible_power.py local/problem.json --width W --height H --name shape-W-H --seconds 8` kullanılır. Kaydedilmiş sınırlar sırasıyla 5,5/9; 6/8,5; 6,5/8; 7/7,5; 8,5/6 mm'dir. Komutlarda nokta kullanılır; `local/problem.json` bu klasör altındadır.
3. KiCad ortamında `scripts/hardware/build_v11_flexible_power.py`, ardından `scripts/hardware/check_v11_flexible_gallery.py` çalıştırılır. İkinci komut galeri kimliklerini ve etiketlerini düzenler, native geri okuma kontrolü yapar.
4. `scripts/hardware/prepare_v11_flexible_power_search.py`; mevcut `scripts/common/anneal_v11_full.cpp` programına `full-input.txt` yönlendirilerek 50 saniye; ardından `scripts/hardware/check_v11_flexible_power_search.py` ve `scripts/hardware/preview_v11_flexible_power_search.py` çalıştırılır. Çıktılar `whole-board-cp/full-raw.txt` ve `full-run.txt` olarak tutulur.
5. `scripts/hardware/fit_v11_flexible_power_local.py`; son olarak KiCad ortamında `scripts/hardware/verify_v11_flexible_power.py` çalıştırılır. Bu son denetim salt okunurdur; sonuç raporu yazar.

Arama süreleri ve paralel çözücüler nedeniyle yeni koşular birebir aynı koordinatları üretmek zorunda değildir. Kaynak ve model hash'leri raporlardadır. Bobinin önceki güç sınırları, tam yerleşim/yol çizimi, RF, kamera, kasa toleransları ve gerçek ağırlık doğrulaması açık kalır.
