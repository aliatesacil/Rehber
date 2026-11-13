# Batarya, servo ve kamera ana gövdede — mekanik ön yerleşim

13 Ekim 2026 kullanıcı kararı: batarya da tamamen ana gövdede; kordon bataryası alternatifi reddedildi. **Bu aşama tam elektronik montaj değildir, üretime hazır değildir.**

[OpenSCAD kaynağı](rehber_internal_battery.scad), [görünüş](preview/internal-macro.png), [geometri denetimi](reports/macro-geometry.json). Kapalı dış sınır 47 × 41 × 9,85 mm; 45° açık yükseklik yaklaşık18,94 mm. Tek24mm kordon,55/145mm kollar ve toka hedefi korunur. `closed_body.stl` farklı parçaların birleşik görüntüsüdür; tek parça baskı dosyası değildir.

| Parça | Yeni konum, mm | Korunan zarf, mm |
|---|---|---|
| BAT, tarihsel GRP6418027 270mAh15C adayı | 1,9 / 3,1 / 1,2 | 19 × 28 × 7,1 |
| AFRC D1015PRO servo gövdesi | 23,8 / 3,6 / 3,0 | 21,2 × 15 × 6 |
| Servo montaj payı | 23,3 / 3,1 / 2,9 | 22,2 × 16 × 6,25 |
| Hareketli kamera/taşıyıcı | Önceki konum ve geometri | Aynı; 0–45° |
| Menteşe pimi | X21,55..46,45; Y25,1; Z6,35 | Ø1,2 × 24,9 |

Batarya zarfı küçültülmedi, katalog kapasitesi270mAh korundu. Bu zarfın paket/koruma devresi/NTC/şişme/tolerans payı hâlâ nitelendirilmedi. Servo gövdesi ve montaj payı küçültülmedi; servo kablosu/çıkış koordinatları/montaj kulakları/stall akımı bilinmiyor. Kamera zarfları önceki aşamayla aynı; bu kutular stok OV3660/FPC'nin eksiksiz3D montajı değildir.

Sol destek tabana bağlıdır; batarya bölmesinden uzaklaştırıldı. Sol kılavuz–BAT nominal X boşluğu0,15mm; sol pin oturma boyu0,65mm. Üst tutucu statik tavanın altında0,15mm nominal payla kalır. Daha kısa pim ve daralan sol destek fiziksel tutma kuvveti/darbe/çevrim/tolerans açısından doğrulanmadı. Üst kapağın güvenilir bağlantısı hâlâ açık. Nominal düşey montaj yolu kapak/tutucular çıkarılmışken denetlenir; elektronik/FPC/körük/servo kablosu bu montaj kanıtında yoktur.

Sabit kasa/destek modeli tek bağlı pozitif katıdır. 47 kesişim kontrolü boş çıktı: batarya/kasa/servo/pim/tutucu, servo/kasa/pim, pim/yatak/tutucu, 5° örnekli0–45° hareket ve yedi düşey montaj adımı. Sürekli0–45° için hareketli kutunun trigonometrik sınırı ayrıca hesaplandı; BAT ile X, servo ile Y ayrılığı korunur. Bu rijit geometri kanıtı insan sıkışma güvenliği veya dayanıklılık kanıtı değildir.

Önceki v13 mekanizmaya göre nominal polimer+pim hesabı yaklaşık0,02218g azalır; PA2200 tipik yoğunluğu0,93g/cm³ ve nitelendirilmemiş çelik payı8g/cm³ kullanılır. **Toplam56,1g sadece geliştirme bütçesidir; tartım değildir.**

[310 parçalı kart denetimi](../../hardware/v10/research/servo-internal-battery/README.md) bu alçak, iki yüzlü PCB mimarisinin sığmadığını gösterir. STOP düğmesinin önceki alanı servo ile çakışır; yeni alan yalnız hesap önerisidir, fiziksel düğme ağzı yapılmadı. Yeni sol destek önceki batarya FPC projeksiyonuyla XY örtüşür; yükseklik/rota/izolasyon kanıtı yoktur. Native KiCad değiştirilmedi.

Gerçek servo–kapak bağlantısı, kavrama, esnek koruyucu körük, kamera dinamik FPC'si, PCB mimarisi, RF/ısı, paket tutma, sızdırmazlık, düğmeler, pil ömrü, kütle dengesi ve bütün cihaz dayanıklılığı devam işidir. Varsayılan servo yazılım profili kapalı kalır.
