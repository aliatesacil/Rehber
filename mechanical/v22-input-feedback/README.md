# v22 — Ana gövde içinde giriş konumu geri bildirimi adayı

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kordon bataryası yoktur. Kapalı dış sınır **47 × 41 × 9,85 mm**, kordon ve toka dahil kütle hedefi **≤60 g** olarak korunur; toplam sığma ve kütle henüz doğrulanmadı.

[OpenSCAD kaynak](rehber_input_feedback.scad), [yerel kontrol raporu](../../hardware/v10/research/input-feedback-fit/check.json), [bağımsız geometrik denetim](../../hardware/v10/research/input-feedback-fit/independent-check.json), [güncel KiCad projesi](../../hardware/v10/research/slider-feedback-circuit/rehber-v25-slider-feedback.kicad_pro).

![Gerçek STL kesiti](../../hardware/v10/research/input-feedback-fit/section.png)

## Bu aşamada eklenenler

- Önceki v21 kayabilir kavrama giriş kolunun altına iki parçalı, kapalı mıknatıs tutucusu adayı. Nominal mıknatıs S-02-0.7-N: Ø2 × 0,7 mm; üretici boyut toleransından oluşturulan zarf Ø2,1 × 0,8 mm.
- Tutucu dış çapı 2,6 mm, alt Z=5,20 mm. Alt kap duvarı ve tabanı nominal 0,20 mm; üst bağlantı yapışma hacmi Z=7,35–7,50 mm. Montaj: mıknatıs ve dolgu alt kaba, kılavuz boyunlu kapak çevre bağıyla kapanır; üst bağ giriş kolunun altına gelir. Bağ/dolgu malzemesi ve işlem seçilmedi.
- İki TMAG3001A1 sensörü için Z aktif noktaları X=32,75 ve 37,25; Y=20,40; Z=3,00 mm proje referansı. Her nokta çevresinde 2,3 × 2,3 × 0,5 mm konservatif paket rezervi; PCB üstü Z=2,75 mm. İki kondansatör için 1,4 × 1,4 × 0,5 mm rezerv.
- Nominal mıknatıs altı Z=5,50 mm: proje aktif düzlemine uzaklık **2,50 mm**. En büyük mıknatıs zarfı altı Z=5,45 mm: **2,45 mm**. Aktif noktanın gerçek konumu ve montaj toleransları doğrulanmadı.

Sensör rezervinin 1,15 mm yarı genişliği, maksimum paket yarı köşegenini ve nominal aktif nokta kaymasını her XY dönüşünde kapsar. Bu, sensörün gerçek die/paket yönünü veya aktif nokta toleransını belirlemez. İdeal manyetik çalışmadaki 4,5 mm aktif nokta ayrımı korunur; gerçek kart merkezleri ayrıca dönüştürülmelidir. **KiCad ayak izleri taşınmadı:** 358 parçalı kartın dört yeni parçası hâlâ gövde dışında inceleme yerleşimindedir.

## Kontrollerin kapsamı

10 kapalı, tutarlı normal yönlü STL; pozitif hacim/yüz alanı kontrolü. 40 native OpenSCAD kesişim sorgusu: tam 9 mm bağımsız giriş stroku için konservatif tutucu süpürmesi ile sabit parçalar, servo, batarya, pim, giriş/çıkış süpürmeleri ve rezervler; hareketli kamera/koruma için 0°, 11,25°, 22,5°, 33,75°, 45° örnekleri. Yalnız açıkça belirtilen düzlemsel yapışma arayüzleri izinlidir; pozitif malzeme çakışması kabul edilmez. Ayrıntılı sonuç `check.json` içindedir. Guard/FPC için sürekli hareket veya tolerans kanıtı yoktur.

Bağımsız denetim, 48 kenarlı yerel silindirlerin hacimlerini ayrı formüllerle, mıknatıs boşluklarını STL sınırlarıyla ve tutucu içeriğinin süpürme zarfına dahil oluşunu kontrol eder. ASCII STL koordinat yuvarlaması için 0,0001 mm sayısal tolerans kullanılır; bu üretim toleransı değildir. Önceki sürekli rijit kamera minimum Z=3,65 mm kanıtı koşuluyla, Z=3,25 mm rezerv üstüne nominal 0,40 mm kalır. Yeni tutucu ile rezervler arasında nominal Z boşluğu 1,95 mm'dir.

## Açık kalan işler

Tam 358 parça/PCB/RF/toprak dönüşleri/FPC/kablolar/montaj yerleşimi çözülmedi. Önceki gerekli alan sınırı bu eklemeyle düzelmez. Tutucu üretim yöntemi, malzeme, yapışma yüzeyi, dolgu kürlenmesi/çekmesi, titreşim/darbe/ter/sızdırmazlık ve mıknatısın tutulması doğrulanmadı. 0,01 mm nominal kılavuz radyal aralığı üretilebilirlik kanıtı değildir; tolerans tasarımı gerektirir.

Servo demiri ve v21 soğuk işlenmiş 11R51 çelik yay/çerçeve gerçek manyetik alanı ve kuvvetleri etkileyebilir. Önceki serbest alan modeli bunları içermez. Kalibrasyon, sensör ham veri sürücüsü ve gerçek konum sağlayıcısı tamamlanmadı; yazılım hareket izinleri kapalı kalır. Fiziksel sıkışma güvenliği, enerjisiz tutma, toplam ağırlık, ergonomi ve pil ömrü doğrulanmadı. Mıknatısın katalog kütlesi 0,0167 g'dır; tutucu veya tüm cihaz kütlesi değildir.

## Tekrar üretme

Proje kökünden, NumPy/trimesh/CairoSVG bulunan Python ve OpenSCAD ile:

```sh
.tools/placement-python/bin/python scripts/hardware/build_input_feedback_fit.py
.tools/placement-python/bin/python scripts/mechanical/check_input_feedback_fit.py
.tools/placement-python/bin/python scripts/hardware/audit_input_feedback_fit.py
.tools/placement-python/bin/python scripts/mechanical/render_input_feedback_fit.py
```

Betikler bu çalışma alanındaki `/tmp/rehber-build-tools/kicad` çalışma zamanını kullanır. Dondurulmuş inceleme klasöründe yeniden üretim için paketi ayrı bir dizine çıkarın ve o kopyadaki inceleme manifestini kaldırın; asıl dondurulmuş kaynakları değiştirmeyin. `angle=0..45` nominal bağlı hareketi, `drive_x=30.5..39.5` bağımsız giriş konumunu seçer. Kapak açıkken kamera kapalı gövde zarfını aşar.
