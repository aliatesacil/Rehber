# Muhafaza dudağı ve hareketli örtü flanşları — pilot

Yeni model [rehber_collar_flanges.scad](rehber_collar_flanges.scad), önceki kör uç muhafazalarının örtü kenarına eksik desteğini düzeltmek için hazırlanıyor. 72 sonuçlu pilot ve bağımsız kontrol tamamlandı; kaynak ve çıktılar nihai üretim tasarımı değildir.

Sol muhafaza iç yüzü X23,00; sağ muhafaza iç yüzü X45,20 mm. Taşıyıcı yanları X23,15..45,05 aralığına alındı; her iki yanda nominal0,15mm eksenel boşluk hedeflenir. X eksenli dönme bu eksenel boşluğu değiştirmez; tolerans/esneme buna dahil değildir. Kamera ve optik cam, batarya, servo, pim ve tutucuların geometrileri taşınmadı. Taşıyıcıdan çıkarılan malzeme ve yeni yuvalar saklanmadan modellenir.

Örtüye hareketli flanşlar eklendi. Taşıyıcıda karşılık gelen yuvalar açılır; böylece yalnız örtüyü taşıyıcıdan uzaklaştırarak bir bağlantı boşluğu bırakılması çözüm sayılmaz. Önceki0,05mm tahmini geri çekildi: farklıY konumlarındaki ölçülerin X farkı gerçek duvar kesiti değildi. GerçekSTL üzerinde30kesitte60yan duvar değeri kontrol edildi; bu örneklerde en az0,30mm bulundu. Bu örnekleme tüm parçanın en ince noktasını kanıtlamaz. Bu özellik üretilebilir veya dayanıklı kabul edilmez; güçlendirme/malzeme/üretim yöntemi ve gerçek tutma bağlantısı ileride çözülmelidir. Yapışma kimyası, kuvvet, yorulma ve sızdırmazlık yoktur.

`unbacked_edge`, önceki aynı dış örtü kenarı sorusunu test eder: bütün yeni flanşların bağlanmasını veya korunmuş tüm açıklıkların fiziksel güvenliğini kanıtlamaz. `unintended_fixed_contact` yalnız belirli muhafaza eksen aralıklarında R3,35..3,45mm annüler bağlantı bölgesini izinli sayar. Diğer tüm temaslar hata olarak korunur; pim, sektör, kamera, batarya ve servo parçası gizlenmez.

Pilot açılar0°,15°,30°,45°; bu dört açıda desteksiz dış kenar veya izinli annüler bağ dışında pozitif temas kalmadı; ayrıca pim/taşıyıcı indirme yolu, parçaların ayrılığı ve kapalı47×41×9,85mm sınırı kontrol edilir. `geometry-pilot-check.json` ancak üretici işlem tamamlandığında yazılır. İşlem kaydı veya eski süreç numarası tek başına hâlâ çalıştığının kanıtı değildir; devam ederken gerçek araç tanıtıcısı yeniden yoklanmalıdır.

Nabız/SpO₂ donanımı bu modele veya ağırlığa eklenmedi. Bütün310parçalıPCB, gerçek servo kablosu/kavrama/tutma, dinamik kameraFPC, ergonomi, kuvvet ve dayanıklılık doğrulaması hâlâ açıktır. Geçerli bir insan sıkışma güvenliği sonucu veya bitmiş bileklik iddiası yoktur.


[Son inceleme çizimi](preview/collar-flanges.png) ve [bağımsız kontrol](../../hardware/v10/research/servo-collar-flanges/independent-check.json). Taşıyıcı tek bağlı kapalı katı olarak kaldı. İncelenen60yan duvar değeri en az0,30mm; bu yalnız örneklenmiş kesit sonucu, bütün parça kalınlık veya dayanım sınırı değildir. Eski0,05mm varsayımı geri çekildi.

Kapalı zarf47×41×9,85mm; pilot kütle bütçesi57,4g (tartım değil). Bu bütçe yeni nabız/SpO₂ devresini içermez. Yeni muhafazalar için diğer bütün PCB bileşenlerinin yükseklik/rezerv denetimi yapılmadı. Gerçek servo aktarımı/kavrama, enerjisiz tutma, kamera dinamikFPC, bütün örtü bağlarının tutması, elastomerin kütle koruyan katlanması/kendi teması, toleranslar, ara açılar, ergonomi, kuvvet ve çevrim testleri açık kalır. Örtünün yalnız dış muhafaza kenarı için0,01mm radyal tanık bölgesinin desteklenmesi, bütün flanşların fiziksel olarak yapıştığını kanıtlamaz.

İnceleme paketi CAD'ı açmak için üst model kaynaklarını içerir; bütün eski doğrulayıcıların tekrar çalışması tam çalışma alanını gerektirir. Prototip/üretim veya insan sıkışma güvenliği onayı değildir.
