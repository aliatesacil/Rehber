# Doğrusal servo → helisel kam → kamera kapağı

24 Ekim 2026. [OpenSCAD kaynağı](rehber_helical_drive.scad), mevcut v19 taşıyıcısına küçük bir helisel kam ve giriş köprüsü ekleyen **nominal aktarım adayıdır**. Kamera ve cam aynı taşıyıcıyla0–45° döner; servo, batarya, menteşe pimi ve sabit korumalar taşınmadı. Kapalı47×41×9,85mm koşulu korunur. Tam elektronik yerleşimi, üretim veya insan sıkışma güvenliği kanıtı değildir.

`part="assembly"; angle=0..45` hareketi gösterir. `cam`, `yoke`, `carrier` ayrı geometrilerdir. `stl/carrier-final.stl` adı bu aşamanın hesap çıktısını belirtir; üretime onaylı parça değildir. Kaynakta taşıyıcının girişi geçirmek üzere kesilmesi açıkça modellenir; hareketli parçaları birbirinden uzaklaştırarak bağlantı koparılmadı.

## Hareket bağıntısı

Servonun doğrusal ekseni ile menteşe ekseni paraleldir. Eski90° dönen itme-çekme kablosu fikri yerine, kapakla dönen kam üzerindeki helisel kanal ve eksen boyunca kayan sabit açılı bir takipçi kullanılır. Proje bağıntısı:

`x = 34 mm + 3 mm/rad × θ`

45° için giriş stroku **2,356194mm** olur. Bu, [üreticinin D1015PRO için verdiği9mm strokun](https://www.hk-afrc.com/products/afrc-d1015pro-large-stroke-15g-super-micro-digital-linear-servo) içindedir. Bu karşılaştırma; gerçek slider başlangıç konumu, kalibrasyon, tolerans veya kullanılabilir uç payı kanıtı değildir. PWM hareket profili değiştirilmedi ve fiziksel doğrulama olmadan etkinleştirilmedi.

Kam dış yarıçapı1,15mm, pim deliği yarıçapı0,70mm, kanal nominal çapı0,34mm; takipçi nominal çapı0,25mm'dir. Kanal,−5°..50° aralığında2,5° adımlı radyal kesicilerin dışbükey zarflarıyla açılır. Uç payları proje seçimidir. Uçlardaki16 yüzlü flanşların taşıyıcıda karşılığı vardır; cep için0,025mm nominal boşluk bırakılır. Boşluk, tutma/geri boşluk ve yük altında temas henüz nitelendirilmedi. Takipçi bağlı metal köprü ve kam tutucuları için gerçek birleştirme/üretim yöntemi gereklidir.

Köprünün servo tarafındaki `Y8/Z9,45mm` düzlemi **proje giriş referansıdır**; OEM slider'ın ölçülmüş bağlantısı değildir. Üretici görseli18,4×11,8mm montaj deliği merkezlerini veØ1,2mm delikleri gösterir; slider bağlantısının tam geometrisini vermez. Aynı görsel333Hz/1520µs bilgisini ve yükseklik okunda6,5mm'yi gösterir; metindeki6mm ile fark nedeniyle6,5mm ihtiyatlı zarf korunur. Görsellerin yerel kaydı ve kökeni `hardware/v10/research/helical-drive/sources/` altındadır; bağımsız mekanik ölçüm değildir.

## Kontrollerin kapsamı

[Pilot raporu](../../hardware/v10/research/helical-drive/pilot-check.json),0/11,25/22,5/33,75/45° için55 native OpenSCAD Boolean kontrolünü içerir: köprü–kam/taşıyıcı/kamera/kasa/koruma/servo/pim ve kam–kamera/kasa/pim/taşıyıcı. Servo zarfıyla üst köprü arasında **beş sıfır kalınlıklı referans temas yüzeyi** vardır. Bunlar kapalı katı veya bitmiş slider bağlantısı değildir; yalnız bu tanımlı düzlemsel tanıklar için OpenSCAD'in2-manifold uyarısı ayrı kaydedilir. Diğer uyarı/hatalar kabul edilmez. Native pozitif çakışma sonuçları raporda saklanır.

Kam, köprü ve kesilmiş taşıyıcı ayrı kapalı, tek bağlı ağlar olarak denetlenir. Rijit hareket için iki sürekli geometrik sınır da hesaplanır: helis örneklemesinin kiriş sapması, kanal ile takipçi arasındaki boşluğu tüketmez; takipçinin taşıyıcıya göre ters hareket zarfı, kiriş sapması ve0,05mm proje açıklığı dahil kesilmiş portun içinde kalır. Bunlar bütün parçaların sürekli hareket/kuvvet/yorulma veya tolerans ispatı değildir. Kasa, koruma ve kamera ile çakışma kontrolleri belirtilen beş pilot açıdır.

Kanal/takipçi için hesaplanan sürekli nominal boşluk alt sınırı0,027679mm; port için0,064116mm'dir. Bunlar imalat toleransından sonraki boşluk değildir. Bağımsız denetleyici, kullanılan native küre çokyüzlülerinin gerçek iç yarıçaplarını ve başlangıç noktasını içerdiğini de kontrol eder. Yaklaşım katsayısı varsayılıp bırakılmadı.

Eski taşıyıcıdan STL dışa aktarımında gelen eşdoğrusal, sıfır alanlı üçgenler CAD'a geri almayı bozuyordu. Komşu yüzey yeniden üçgenlenerek beş yerel işlem yapıldı; hiçbir köşe taşınmadı, dış sınır ve hacim değişmedi. Düzeltilmiş STL native Boolean testlerinde yeniden açıldı. Bu bir boyut küçültmesi veya çakışma silme işlemi değildir. [Temizlik kanıtı](../../hardware/v10/research/helical-drive/STL-cleanup.json) ve ham STL saklanır.

Yeni port yalnız köprünün menteşeye yakın kısmıyla hesaplanır. Dışarıda bırakılan üç köprü bölgesinin bütün0–45° ters hareketindeki en büyükY koordinatı23,934mm'dir; eski taşıyıcı en az24,05mm'de başlar. Bu nedenle portu hızlandırmak için atılan parçalar gizli bir taşıyıcı çakışmasını örtmez. Açıklık zarfı dışbükey tutulur; aşırı malzeme çıkarılmasının dayanım etkisi incelenmelidir. Önceki v19 yan duvar örnekleri yeni ön açıklığın dayanımını kanıtlamaz.

## Kuvvet, tutma ve ağırlık açıkları

İdeal, kayıpsız bağıntıda `T = F × 3mm/rad` olur. Önceki0,25N giriş kuvvet sınırlama hedefi,0,75mNm kapak torkuna karşılık gelir.6g/7,15mm yerçekimi tasarım durumunun0,420705mNm torku, yalnız ideal durumda0,140235N giriş tutma kuvveti ister. Kalan0,329295mNm; yatak/kanal sürtünmesi, FPC, örtü, ivme ve diğer kayıplar için doğrulanmış pay değildir. Bu tasarım sabit bir menteşe sürtünme frenini motorla sürekli aşmayı gerektirmez; **gerçek servonun güçsüz tutması yine ölçülmelidir**. Vida mekanizması kendiliğinden kilitleniyor varsayılmadı.

Kuvvet sınırlayıcı bu CAD'da uygulanmadı;0,25N yalnız proje hedefidir ve insan güvenliği eşiği değildir. Gerçek slider bağlantısı, takipçi piminin tutması, kamın eksenel sabitlenmesi, aşınma, boşluk, yapıştırma/bağlama, darbe ve çevrim ömrü açık. Üst köprü ile iç çatı arasında nominal yalnız0,08mm bulunur; üretim toleransı, eğilme ve izolasyonla nitelendirilmedi.

Rapor, kam/köprü hacimlerini ve8g/cm³ varsayımsal metal yoğunluğuyla yerel kütle tahminini verir. Bu seçilmiş malzeme veya tartım değildir; eski mekanizma payıyla çift sayımı gidermeden toplam kütle bütçesine eklenmez. Nabız/SpO₂ donanımı ve354 parçalı kartın ağırlık/yerleşim hesabı hâlâ tamamlanmadı. Aynı alt-kart izdüşüm modelinin289,132764mm² açığı bu çalışma ile giderilmiş sayılmaz. Batarya kordonlara taşınmadı.

Kam ve köprü için bu varsayımla yaklaşık0,1102g hesaplanır; taşıyıcıdan12,7104mm³ malzeme çıkarılmıştır. Bunlardan tüm bilekliğin tartılmış ağırlığı türetilmez.

## Yeniden üretme

Proje kökünde `.tools/placement-python/bin/python scripts/mechanical/export_helical_drive.py --out /tmp/rehber-helical-yeni` komutu, henüz var olmayan bir klasörde üç STL'yi yeniden derler ve eşdoğrusal yüzey onarımını uygular. Var olan inceleme çıktıları üzerine yazmaz. Yeni bir klasördeki tekrar dışa aktarımın geometrisi ayrıca karşılaştırılır; üçgen/yazım sırası nedeniyle byte özdeşliği varsayılmaz. OpenSCAD yolu ve bağımlılıklar bu çalışma alanındaki yerel araç kurulumunu gerektirir.
