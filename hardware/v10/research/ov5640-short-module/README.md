# Kısa OV5640 referans profili ve hareketli kablo alanı

**Somut ilerleme:** Kamera başlığını, dar boynu ve kontak ucunu ayrı gösteren bir referans model oluşturuldu. 28 mikrokoaksiyel için önceki dinamik zarf 2,91 mm sağa alındı. Beş kapak açısında yeni kamera profiliyle ve sabit kasayla toplam **10 boş kesişim** var. Eski tam kamera kutusu aynı karşılaştırmada **5 çakışma** üretmeye devam ediyor. Bu, yalnız seçili hacimlerin koşullu hesabıdır; kamera ve kablo takılmış değildir.

[Üstten görünüm](preview/profile-plan.png), [SCAD](../../../../mechanical/v34-short-camera-profile/short_camera_profile.scad), [profil ve varsayımlar](profile.json), [15 OpenSCAD sorgusu](native-check.json), [24 pinin karşılaştırması](conditional-pin-map.csv).

## Referansın kapsamı

Seeed'in [resmî donanım kaynaklarında](https://wiki.seeedstudio.com/xiao_esp32s3_getting_started/#for-seeed-studio-xiao-esp32-s3-sense-camera) yeni modül olarak bağladığı OV5640-8225N-120 belgesinin üç sayfası görsel olarak incelendi. Dosya SHA256'sı profile.json içindedir. Bu, önceki uzun FPC'li MJY5OAF modülü değildir. Çizimdeki model adı **OV5640-8225N-modelHQB**; sipariş edilebilir lens/SKU ve teslim edilecek varyant henüz doğrulanmadı. Otomatik odak varlığı varsayılmadı.

Çizim başlığı ve gövde tablosu farklı yükseklikler verir; model büyük sınır **4,60 mm** kullanır. Boy/başlık/kontak/boyun genişliklerinde ilgili çizim ve tablo üst sınırları kullanıldı. FPC yüksekliği **0,30 mm yalnız proje varsayımıdır**. Lens açısı ve odak bilgileri de çelişir; bu belgeyle OCR mesafesi veya güç tüketimi seçilmedi.

Sayfa1 D9…D2 adlarını, sayfa2/3 D7…D0 byte adlarını kullanır. MSB8-bit yorumu altında pin eşleşmeleri eski devre niyetiyle uyuşur. Bu bir üretici pinout onayı değildir. J701'in daha önceki `kamera n → soket 25−n` ters numara sözleşmesiyle native XML/PCB karşılaştırıldı; NC uçlar bağlı sayılmadı. 2,8 V analog /1,8 V IO /1,5 V core niyeti korunur. Gerçek register modu, reset yönü, güç sıralaması/akımı, iç regülatör modu ve firmware sensör kimliği doğrulanmadı; OV3660 firmware'i OV5640 için etkinleştirilmedi.

## Sonraki yerleşim kararı

Kamera bu hesapta düz durur. **Mevcut J701 B yüzündedir ve bu düz profile bağlanamaz.** 90° döndürülmüş ön yüz soketi için native courtyard 14,55 mm'dir; uç başına 0,30 mm proje kenar payıyla hareketli kartın ilgili boyutu en az **15,15 mm** olur. Mevcut kart yalnız13,60 mm'dir. Kartı aynı ölçüde tutup soketi çevirmek yeterli değildir. Bir sonraki native yerleşim çalışması kart sınırını ve65 parçayı bu mating düzenine göre ele almalıdır; gövdede veya kordon içinde batarya yeri değiştirilmez.

Soket temas yüzü, pin1 yönü, kamera kuyruk takviyesi/kalınlığı, sokete giriş derinliği, mandal erişimi ve sabitleme açık. Kablo uçları, lehim/kontakları, tutucuları ve ana port gövde içi yerleşimi çizilmedi. Önceki 40 mm kablo/güç hesabı halen sadece bütçedir; ana J1702 gövde dışındadır ve mevcut güç kaynağının alt akım sınırı çözülmedi. Beş ayrık açı sürekli hareket, sıkışma veya ömür kanıtı değildir. Kamera–kasa, yeni PCB/taşıyıcı, diğer hareketli parçalar ve üretim toleransları bu15 sorguda tam sınanmadı.

**Ana KiCad v38, kompakt hareketli PCB ve firmware değiştirilmedi.** Eski mekanikler silinmedi; bu model alternatif araştırma olarak kalır. Batarya, servo ve kapalı kamera tamamen ana gövdede;47 ×41 ×9,85 mm ve kordon/toka dahil60 g hedefleri korunur. Tam sığma, ağırlık/denge, dayanıklılık, güvenli hareket, uzun pil, gerçek nabız/SpO₂ ve Türkiye eSIM/IMEI kabulü açık. Hedef tamamlanmadı.

## Tekrar üretim

`build_short_camera_profile.py`, `check_short_camera_profile.py`, `render_short_camera_profile.py` sırası native pin/yerleşim geri okumasını, model üretimini,15 hacim sorgusunu ve çizimi tekrarlar. Python pcbnew9/NumPy/trimesh/CairoSVG, OpenSCAD ve paket scriptindeki çalışma ortamı gerekir. Dondurulmuş paketin kopyasında yalnız bu çalışmanın review-manifest.json dosyası kaldırılır. Küçük araştırma paketi bu kaynak kapanımını içerir; tam KiCad projesi ve önceki paketlerin tümü değildir. Önceki dondurulmuş kaynaklar değiştirilmeden kullanılır.
