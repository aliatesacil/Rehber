# Kamera kuyrukları — reddedilen spiral çıkış adayı

25 Ekim 2026. Spiral bölüme hareketli ve sabit kuyruklar, nominal8×8 kamera başlığı, soket rezervi ve taşıyıcı taban cebi eklendi. **Bu aday kabul edilmedi.** Hareketli kuyruk spiral kıvrımıyla beş pozun tamamında kesişiyor; kapalı pozda soket rezervi koruyucu flanşa da giriyor. Kontroller başarılı bir kamera bağlantısı olarak sunulamaz.

[CAD](../../../../mechanical/v24-flex-leads/rehber_camera_flex_leads.scad), [ham geometri](screen.json), [55 native sorgu](native-check.json), [malzeme taraması](material-screen.json).

| Native pilot | Sonuç |
|---|---|
| İki kuyruk / dinamik bölüm / soket rezervi – portlu taşıyıcı | 20 boş kesişim |
| Dinamik bölüm – hareketli kuyruk | **5 pozitif çakışma**,0,0650–0,0760mm³ |
| Dinamik bölüm – sabit kuyruk | 5 yüzey teması; hedef bağlantı arayüzü, üretim kalifikasyonu değil |
| Sabit – hareketli kuyruk | 5 boş kesişim |
| Hareketli kuyruk – hedef başlık | 5 yüzey teması; gerçek kamera bağlantısı değil |
| Sabit kuyruk / soket rezervi – başlık | 10 boş kesişim |
| Bütün aday – sabit parçalar/servo/batarya/pim/kavrama/sensör/guard/kam | Kapalı pozda **0,0110mm³** çakışma; diğer4poz boş |

Toplam55 sorgunun6'sında pozitif hacim vardır. Soket/sonlandırma hacmi yalnız rezervdir; FPC–soket slotu modellenmedi. Başlığın gerçek SKU/azami ölçüleri, üçboyutlu pin/kontak yönü, bakır katmanları, akım/geri dönüşler, tutucular ve strain relief yoktur. Özel kuyruk üretici tarafından kabul edilmedi. Kontak düzlemiZ3,25mm proje varsayımıdır; Molex çiziminden doğrulanmış Z datumu değildir.

## Dayanıklılık için yeni kabul sınırı

[MCL](https://www.mclpcb.com/blog/bend-capabilities/), tekrarlı hareket için yaklaşık100× bitmiş FPC kalınlığı bükülme yarıçapını başlangıç kılavuzu olarak verir. [Minco](https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf), dinamik kullanımda tek katman ve gerçek bükülme/çevrim ayrımını vurgular. Bu tavsiyeler bütün özel malzemeler için evrensel garanti veya değişmez standart hükmü değildir.

Önceki spiral adayı0,10mm varsayılan kalınlık ve örnek minimum1,5443mm nötr yarıçap kullanıyor. İç yüzeyi yarım kalınlık daha içeride sayan konservatif proje yorumunda oran **14,94×**;100× başlangıç kılavuzunu karşılamıyor. Aynı nötr yarıçap korunursa bu tarama toplam kalınlık için≤15,37µm ister. **Bu çok ince bir stack seçildiği veya üretilebildiği anlamına gelmez.** Bakır/kaplama/dielektrik dahil gerçek üretici stack'i, çevrim/direnç testleri ve malzeme istisnası doğrulanmadan dayanıklı kabul edilmeyecek. [Epec](https://blog.epectec.com/tips-for-designing-flex-circuits-for-medical-applications-q-and-a) de çevrim ömrünün gerçek testle belirlenmesini belirtir.

Nötr çizginin sabit uzunluğu veya taşıyıcı portunun boş çıkması, gerçek bakır yorulması sorununu çözmez. Bu nedenle eski v23 kaynakları inceleme geometrisi olarak korunur; kullanılabilir dinamik kamera bağlantısı değildir.

## Sonraki mimari adayı

[Seri kamera köprüsü hesabı](../camera-serial-architecture/README.md), kamera yakalamayı hareketli kapakta yapıp JPEG'i az sayıda iletkenle sabit ana işlemciye aktarmayı değerlendirir. Bu yaklaşım mevcut21 sınır ağını pasifçe dört tele bağlamak değildir; ek aktif kamera işlemcisi, güç/izolasyon ve yeni protokol gerektirir. Seçilmiş veya uygulanmış tasarım değildir.

Aktif358referanslı KiCad, mevcut firmware ve önceki dondurulmuş mekanik kaynaklar değişmedi. Alan/kütle/pil ömrü kazancı yazılmadı.47×41×9,85mm,≤60g, batarya/servo/kapalı kamera gövdede, nabız/SpO₂ koşulları korunur; bütün hedef tamamlanmadı.

Tekrar üretme: `scripts/hardware/build_camera_flex_leads.py`, `scripts/mechanical/check_camera_flex_leads.py`, `scripts/hardware/screen_camera_flex_material.py`. Native sorgular OpenSCAD gerektirir; Python NumPy/trimesh kullanır. Dondurulmuş kaynaklar yalnız ayrı kopyada tekrar üretilir. Pozitif çakışmalar gizlenmez veya izin verilen temas sayılmaz.
