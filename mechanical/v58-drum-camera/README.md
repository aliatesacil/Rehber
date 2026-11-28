# v58 — İki yöne dönen sızdırmaz kamera tamburu, köşe tuşları, köşe hoparlörü

Tarih: 1 Kasım 2026. İstekler: düğmeler köşeye yakın olsun, kamera iki yöne dönsün, hoparlör delikleri köşeye yakın olsun, kamerada boşluk az olsun ve toz/su/kum girmesin.

![v58](preview/rehber-v58-drum-camera.png)

**Durum: konsept CAD + kontroller.** KiCad ana kart, yazılım ve fiziksel prototip henüz bu düzene geçirilmedi.

## Neden mimari değişti

Eski menteşeli kapak (v13–v53) yalnız tek yöne (0…45°) açılabiliyordu. Kapağın etrafında geniş bir aralık vardı ve sızdırmazlık için körük gerekiyordu. Körük açılınca gövdede vakum oluşuyor, bu yüzden 2 vent zorunluydu.

Yeni tasarımda kamera, gövdeye gömülü **Ø8,5 mm bir tamburun** içinde. Tambur kendi ekseninde (X) **−45°…+45°** dönüyor:

| | Eski kapak | v58 tambur |
|---|---|---|
| Dönüş | 0…45°, tek yön | **−45…+45°, iki yön** |
| Dış aralık | kapak çevresinde geniş kuyu | **0,10 mm radyal boşluk** + iki LSR silecek dudak |
| Sızdırmazlık | yapıştırmalı körük (hareketli) | uçlarda V-ring + yapıştırmalı PC pencere; silecekler kum/tozu dışarıda tutar |
| Hacim değişimi | 1,9 cm³ (vakum, 8,7 N geri çekme) | **yok**; tek vent yeterli |
| Kapalıyken yükseklik | 9,85 mm | 9,85 mm; tambur sırtı 11,35 mm (1,5 mm çıkıntı, kameranın yerini elle bulmayı da sağlar) |
| Sıkıştırma riski | dışa açılan kapak | yok (dışarı açılan parça yok) |

## Yerleşim (üstten bakışta)

| Öğe | Konum | Not |
|---|---|---|
| READ / STOP tuşları | sağ üst köşe (X 24,4–43,8, Y 31–39,6) | Gömme silikon tuş takımı; 9,0 × 8,6 mm başlıklar, merkezler 10,4 mm aralıklı. READ kubbe, STOP ‖. Kamera tarafı dışında 0,3 mm çerçeve |
| Kamera tamburu | tuşların hemen altı (eksen Y 26,35 / Z 7,10) | Eski kapak kuyusunun geri kalanı kapatıldı |
| Hoparlör ızgarası | sol üst köşe, LS401'in üstü | 8 × Ø0,9 mm delik; LSR akustik kanal + akustik ePTFE |
| Vent | sol alt köşe | 1 × Gore VE80510 (eskiden 2) |
| Güç kartı | tuşların altında (X 23–45,4, Y 30,9–39,7) | READ/STOP anahtarları kartın üst yüzünde |

Not: Önceki önizlemelerde görünen dörtlü delik grupları hoparlör değil, ventti. Gerçek hoparlör LS401'in üstünde v54 güç kartı duruyordu, yani sesin çıkacağı bir yol yoktu. v58'de güç kartı taşındığı için hoparlörün üstü açıldı ve ızgara köşeye kondu.

## Çizim düzeltmeleri (1 Kasım 2026)

- **Tambur uçları açıktı:** Model ince cidarlı açık bir boruydu ve kasa yuvası tamburun tam boyu kadar açılmıştı; uç contaları dışarıda kalıyordu. Tambur artık kademeli: Ø8,5 mm gövde yalnız yuvada (X 25,0–43,0) görünüyor, uçlar 0,5 mm duvarla kapalı, iki uçta 1,4 mm'lik Ø4,0 mm mil bölümleri tavanın 0,15 mm altında kalıyor. Mil contaları ve kamera kablo boşluğu artık sızdırmaz gövdenin içinde. Yuva ve görüş kesiği gövde bölümüyle sınırlandı; kademe yüzlerine birer LSR uç sileceği eklendi.
- **Toka kayıştan kopuktu:** Kısa kolun ucu artık tokanın çerçevesinden geçiyor.
- **Yön ifadeleri tutarsızdı:** Kontrol kaydı tuşları "sağ alt", venti "sol üst" diyordu. Çizimle eşitlendi (üstten bakış, +X sağ, +Y yukarı): tuşlar sağ üst, hoparlör ızgarası sol üst, vent sol alt.

## Kontroller

[check_drum_camera_v58.py](../../scripts/hardware/check_drum_camera_v58.py) → [check.json](../../hardware/v10/research/drum-camera-v58/check.json). **14/14:**
- Tambur −45…+45° boyunca iç gövdelere, kasaya ve ana kart düzlemine çarpmıyor.
- Kamera zarfı tamburun içinde kalıyor.
- Görüş gereksinimi açık: ±45°'de ±15°, ±30°'de ±25°, 0°'da ±30°. Kasa bu konilere göre V-oluk şeklinde açıldı.
- Güç kartı, tuş iticileri, tuş tabakası, hoparlör kanalı ve vent temiz; basılı tuşlar kasaya değmiyor.
- Silecekler tambura yalnız yüzeyden değiyor (gerçekte 0,1 mm sıkılık verilecek).

Güç kartı ([planlayıcı](../../scripts/hardware/plan_power_card_v58.py)): 30 güç parçası + 2 anahtar, **32/32 OPTIMAL**. v54'ün anahtarlama blokları iç düzenini koruyarak +21 mm kaydırıldı.

## Kamera modülü

| | Değer |
|---|---|
| Sensör | OV3660 (1/5", 2048 × 1536, 1,4 µm, CSP3 5,01 × 4,96 × 0,81 mm), sensör içi JPEG |
| Mercek | iadiy CL5P1.6I3.6FL2.9: M5 × 0,35, odak 2,9 mm, F2.8, TTL 3,2 mm, IR-cut; 1000 adette 0,8 $ |
| Görüş açısı (OV3660 üzerinde) | yatay 53°, dikey 41° (dikey taraf tamburun eğim düzleminde) |
| Sabit odak 300 mm | net alan ≈ 23–42 cm (okuma mesafesi) |
| Modül | 6 × 6 mm kart + tutucu, 24 pinli 0,5 mm FPC, harici 1,5 V DVDD |
| Yazılım / devre | Değişmiyor: mevcut OV3660 profili (1600 × 1200 JPEG, 1,5 V çekirdek) |

GC2145 de değerlendirildi; JPEG kodlayıcısı yok ve 1600 × 1200 ham kare ESP32-S3'ün 2 MB PSRAM'ine sığmıyor. Yalnız modül döndüğü için ESP32-S3 köprüsü hareketli karttan ana karta, güç kartının altındaki boş alana taşınabilir; böylece hareketli kart esnek bağlantısı kalkar.

## Bedeller ve açık işler

- **Kamera modülü seçildi** ([camera-selection.json](../../hardware/v10/research/drum-camera-v58/camera-selection.json)): OV3660 sensör + iadiy M5 mercek CL5P1.6I3.6FL2.9 + 6 × 6 mm tutucu; özel ürettirilecek kompakt modül (6,0 × 6,0 × ~4,4 mm). Hazır DVP modüllerin hepsi en az 8 × 8 mm ve tambura sığmıyor. Tambur buna göre R 4,25 mm / cidar 0,45 mm / eksen Z 7,10 oldu; çıkıntı 1,5 mm. Satıcı çizimi ve fiyat teklifi bekleniyor.
- Tamburu süren bağlantı yeniden tasarlanacak: kavramanın eski kapak taşıyıcısına bağlanan çıkışı tambur kamına göre değişecek. Servo stroku ±2,36 mm, D1015 için sorun değil.
- Kamera kablosu: tambur ekseni boyunca saat yayı biçimli ±45° flex.
- KiCad: SW201/SW202 ana karttan güç kartına taşınacak; kamera hareket yasak bölgesi tambur izine küçültülecek; güç kartı netlisti 15 kartlar arası hat.
- Yazılım: `LidReadControl` açıları 0/15/30/45'ten −45…+45'e genişletilecek.
- Tuşlar v53'ün 13 × 12 mm'sinden 9 × 8,6 mm'ye küçüldü. Köşe yerleşimi ve kamera görüşü için verilen bir ödün; yine de 9 mm'nin üstünde.
- Fiziksel: silecek sürtünme torku, kum/toz testi (IP5X/IP6X), IP67, ±45° ömür testi.
