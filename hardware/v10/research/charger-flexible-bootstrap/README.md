# Şarj grubunun farklı yerleşimleri ve komşu konnektörle onarım denemesi

**Beş yeni U1 yerleşimi native KiCad geometrisiyle doğrulandı; tam kartta daha iyi bir sonuç henüz elde edilmedi.** 47 × 41 × 9,85 mm kasa, kordon/toka dahil en fazla 60 g, bütün parçalar ve işlemci grubunun çakışmama koşulları korunur.

[KiCad galerisi](u1-shapes-review.kicad_pcb) · [Galeri görseli](u1-shapes-review.png) · [Denetim raporu](validation.json) · [Bütün kart çizimi](whole-board-cp/full-search.png) · [Önceki tam devre projesi](../lte-inductor-2520/rehber-pico1.kicad_pro)

Galeri beş ayrı on parçalı kopya içerir. Tekrarlanan referanslar kasıtlı, UUID'ler benzersizdir. Kırmızı ön yüz parçalarını, mavi C1'in karşı yüzde olduğunu gösterir; iki yüz aynı XY koordinatlarında çizilir. Bu 50 parçalık inceleme dosyası üretim PCB'si veya tam cihaz değildir. Ana PCB, kasa ve yazılım değiştirilmedi.

## Korunan elektriksel koşullar

TI, bootstrap kondansatörünün entegreye göre karşı yüzde bulunmasını; anahtarlama bağlantısının iç katman ve çoklu via ile yapılmasını tarif eder. Bu nedenle C1 karşı yüzde tutuldu. İç katmandaki yollar, dönüş akımları ve via düzeni bu yerleşim çalışmasıyla onaylanmış değildir. [BQ25628/BQ25629 SLUSEG4C, bölüm 11.1, s.76](https://www.ti.com/lit/ds/symlink/bq25628.pdf)

U1, L1, C1–C7 ve C25'in footprint'leri, değerleri, pad-netleri ve önceki 12 sayısal pin mesafesi sınırı aynıdır. C1'in konumu ve grubun diğer parçalarının yerleri/yönleri yeniden aranır. C25'in pozitif pedi, PMID pinine C4'ün pozitif pedinden yakındır. Bu mesafe sınırları proje varsayımıdır; çizilmiş yol uzunluğu veya elektriksel uygunluk garantisi değildir.

| Galeri | Yerel çözüm | Dış dikdörtgen |
|---|---|---:|
| 1 | Serbest C1; daha yatay kutu sınırı | 9,679 × 7,554 mm |
| 2 | C1 sol bölgede | 9,679 × 7,554 mm |
| 3 | C1 alt bölgede | 9,139 × 8,094 mm |
| 4 | C1 sağ bölgede | 9,139 × 8,094 mm |
| 5 | C1 üst bölgede | 9,679 × 7,554 mm |

Bölgeler U1'in yerel merkezine göredir; kullanıcı bileğindeki yönler değildir. On parçanın ayrı courtyard alanları toplamı **56,018820 mm²** olarak kalır. Daha fazla boş alan kazanıldığı iddia edilmez; alternatifler farklı komşu düzenlerine uyabilmek içindir.

İlk altı daha dar kutu denemesi, seçilen 0,01 mm ızgara ve muhafazakâr mesafe modeli altında `INFEASIBLE` döndü. Sonraki beş problem çözüldü. Bu sınırlı sonuçlar bütün cihazın sığmasının imkânsız olduğunu göstermez. Her geçerli çözüm iki yüz ve dört dönüş için native footprint'lerle yeniden oluşturuldu: **40 seçenek, 480 pin kontrolü, aynı yüzde sıfır grup içi çakışma**. Kaydedilen galeri yeniden açılarak 50 footprint'in koordinatları, yüzleri, pin-netleri ve courtyard'larının modele eşitliği doğrulandı; 60 native mesafe de tekrar ölçüldü.

## Bütün kart ve komşu grup denemeleri

183 girdi ve 128 bağımsız gerekli R/C korunur. Yeni model U1 için önceki sekiz seçeneği tutup 40 seçenek ekler; U2'nin 48 seçeneği, sabit engeller, sekiz genel pin yakınlığı ve U201/C201/C202 arasındaki üç zorunlu çakışmama koşulu değişmez.

| Deneme | Sonuç |
|---|---|
| 50 saniye genel arama; 11.971.374 iterasyon | Başlangıç değişmedi: 65 çakışma, 25,820026 mm² kesişim toplamı |
| U1 tek başına; 1.160.440 kritik konum | Bütün kritik konumlar tarandı; mevcut komşular sabitken aynı ceza puanı |
| U1 + J201; 20 öneri, 2.682.176 değerlendirme | Aynı sonuç; iki parça için tüm olası ortak yerleşimler tüketilmedi |

Üçünde de birleşik puan **43,144976** kaldı. U1'in eski 7 numaralı seçeneği korunur; yeni şekillerin tam kart sonucunu iyileştirdiği iddia edilmiyor. Sonuçlar `INVALID_HINT`; PCB'ye uygulanmadı. Bu kanıt, daha fazla komşunun birlikte taşınmasını gerektiren bir sonraki aramayı destekler; genel fiziksel imkânsızlık kanıtı değildir.

Tek grup taraması, her seçenekte sabit engellerden kalan bölgelerin kenarlarını ve diğer parçaların dört kenar hizasını kullanır. Kullanılan çakışma maliyeti için minimum bu bölünmenin kenar/köşelerinde bulunur. **120 küçük problemde, 61.560 konumu tüketen bağımsız tam ızgara taramasıyla aynı minimum elde edildi.** Kapsam tek girdi ve bu maliyet fonksiyonudur; yol çizimi veya bütün kart optimalliği değildir. Pinlerle/hard çiftlerle dışarıya bağlı U201 gibi girdiler iki yerel araç tarafından kod 3 ile reddedilir.

İki grup denemesinde J201 yalnız öneri üretimi sırasında geçici olarak U1'in maliyetinden çıkarılır. Her öneride J201 tekrar yerleştirilir; son değerlendirme bütün 183 girdiyi içerir. U1 ve J201 dışındaki hiçbir girdi değişemez ve ancak toplam maliyeti azaltan sonuç kabul edilir. Hiçbir parça nihai modelden çıkarılmadı.

## Yeniden üretim

Proje kökündeki betikler: `export_v11_flexible_charger.py --group U1`; `solve_v11_flexible_charger.py` (kaydedilen yerel kutu/bölge sınırları `local/shape-*.json` dosyalarında); `build_v11_flexible_charger.py`; `prepare_v11_flexible_charger_search.py`; mevcut `anneal_v11_hard_clusters.cpp`; `check_v11_flexible_charger_search.py`; `preview_v11_flexible_charger_search.py`.

Yerel taramalar: `polish_v11_charger.cpp` ve `joint_v11_charger.cpp`. Her ikisi `whole-board-cp/full-input.txt` okur; girdi sırasındaki U1 indisi 174, J201 indisi 104'tür. Süre argümanı 45 saniyedir. Çıktılar `polish-raw.txt` / `joint-raw.txt`, stderr günlükleri karşılık gelen `*-run.txt` dosyalarıdır. `check_v11_charger_polish.py` ve `check_v11_charger_joint.py` tüm geometrileri, maliyeti, pin koşullarını ve hareket etmeyen girdileri bağımsız denetler. Son native okuma `verify_v11_flexible_charger.py` ile yapılır.

Test kaynağı `tests/placement/charger_critical_sweep.cpp`; sonuç `critical-sweep-test.txt`. Derlemeler C++17 kullanır. Native işlemler KiCad 9.0.2, yerel çözümler OR-Tools 9.14.6206 ile çalıştırıldı. Kaynak hash'leri raporlardadır; zaman sınırlı aramalar birebir aynı koordinatları üretmek zorunda değildir.

Pil ana kasada kalır. Kordona taşıma konusunda önceki kullanıcı sorusu yanıtsız; böyle bir mimari değişiklik yapılmadı. Tam PCB yerleşimi/yolları, batarya, kamera, RF/eSIM, kasa toleransları ve gerçek ağırlık doğrulamaları açık kalır.
