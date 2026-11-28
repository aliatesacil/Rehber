# Hareketli kamera: düz FPC boynunu sabitleme varsayımı

25 Ekim 2026. Mevcut nominal kamera/menteşe yönünde, **düz 9,2 mm boyun ve kapalı pozdaki sabit kuyruk ucu**, başlıkla birlikte 45° dönen kamera ucuna uzamadan bağlanamaz. Bu belirli uç konumlarının hesabıdır; tüm kamera/FPC mimarilerinin reddi değildir. Gerçek dinamik FPC seçilmedi, soket taşınmadı, alan rezervi küçültülmedi.

![Uç mesafesi alt sınırı](chord-bound.png)

## Kaynak ve varsayımlar

Önceki [Seeed bağlantılı kamera çizimi kaydı](../ov3660-camera/source.json) ve aynı SHA256'lı yerel tek sayfalık PDF görsel olarak yeniden incelendi. Çizim 2016-12-20 tarihlidir; kesin sipariş SKU'su bilinmez. Bu, IADIY modülüyle aynı parça değildir. [Kaynak PDF bağlantısı](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/OV3660_Camera_Module_Specification.pdf).

Çizimdeki düz zarf21,2×12,5mm, başlık8×8mm, takviyeli uç4mm, boyun genişliği6,5mm: aradaki nominal boyun uzunluğu21,2−8−4=9,2mm. Esnek boynun kalınlığı, katmanları, bakır yapısı, izin verilen burulma ve dinamik yarıçap belirtilmemiştir. Uçtaki0,30mm takviye, boyun kalınlığı veya dinamik uygunluk olarak kullanılamaz.

Kamera kutusunun başlangıcı ve menteşe kaynaktan okunur: `[23,5;26,4;4,15]`mm ve menteşeYZ=`[25,1;6,35]`mm. Uzun kamera ekseniX, menteşeX ile paraleldir. İç parçaların konumları, çizimin bu kutuya merkezlenmiş düz yerleşimi varsayımıdır; CAD kutusunun kendisi üretici optik/FPC datumlarını tanımlamaz.

Kuyruk/boyun sınırıX=27,5 sabit tutulur; başlık/boyun sınırıX=36,7 kapakla döner. Aynı filamentin iki ucu başlangıçta aynıY/Z'dedir. Önceden kıvrılmış boşluk, başka soket konumu, kayan uç veya uzama yok varsayılır.

## Sürekli hareket alt sınırı

Başlangıç uç uzaklığı `L=9,2 mm`, menteşeye dik uzaklık `r`, kapak açısı `θ` için:

`uçlar arası en kısa mesafe = sqrt(L² + 4r² sin²(θ/2))`.

Bu mesafe0–45° boyunca r>0 için artar. Her gerçek eğri en az uçlarını bağlayan doğru kadar uzundur. Dolayısıyla başlangıçta düz ve boşluksuzL uzunluğundaki filament, bu uç hareketini uzamadan sağlayamaz. Formül ayrıca iki ucun doğrudan3D rotasyonuyla karşılaştırıldı.

Y=29,4/32,65/35,9 ve yalnız örnek yerleşim düzlemleriZ=4,15/4,45 için45° ek yol alt sınırı **0,678557–3,282041mm**. Bunlar gerçek bakır gerinimi veya gerekli üretim kesim uzunluğu değildir. Z'den bağımsız, bütün bu boyunY aralığı için r≥4,3mm olduğundan en az **0,570936mm** ek yol alt sınırı çıkar. Gerçek minimum bükülme yarıçapı ve montaj payı daha fazla yol/alan isteyebilir.

`filament-chords.csv` örnekleri içerir. Sürekli sonuç yalnız örnek açılara dayanmaz; kapalı formun bu aralıktaki monotonluğuna dayanır. Gerçek3D elastik şekil, katman gerinimi, yıpranma, klips/strain relief ve guard/FPC etkileşimi çözülmedi.

## Basit90° çevirme örneği

Kamera zarfı90° çevrilip arka kenarY=38,9mm ve eskiX merkezi korunursa takviyeli düz uç kutusu `[27,85;17,7;4,15]`–`[40,35;21,7;4,45]`mm olur. Mevcut servo kutusuyla **3,375mm³ rezerv çakışması** vardır. Bu gerçek kontur/radyus malzeme kesişimi ölçümü değildir; bu kutusal adayın mevcut rezervlerle uyuşmadığını gösterir. Başka dönmüş, katlanmış veya kaydırılmış tasarımlar elenmedi.

## Elektrik eşlemesi ve karar

24 mantıksal kamera pini, güncel v25 J701 netlistinde `soket pedi=25−kamera pini` eşlemesiyle denetlendi. Sayısal net eşleşmesi kontak yüzü, açık bakır, pin1 yönü, takviye ve fiziksel soket uyumluluğunu kanıtlamaz. Molex çizimine göre kuyruk/finger uyumluluğu ve kesin kamera kodu hâlâ açık.

Sonraki CAD için sabit soket ve hareketli uç datumları, gerçek boşluklu güzergâh, hareketli/sabit tutucular, uçların düz kalması ve bütün hareket boyunca minimum yarıçap birlikte tanımlanmalı. Ucu aynı noktada bırakıp katalogdaki düz boynu doğrudan hareketli bağlantı saymak kabul edilmez. Özel/uzun FPC veya soket/başlık yönü değişimi seçenekleri, üretici katman/yorgunluk verisi ve kasa alanıyla birlikte sınanmalı.

47×41×9,85mm, batarya/servo/kapalı kamera ana gövdede, tek asimetrik kordon ve≤60g korunur. Native PCB, firmware ve mekanik modeller değişmedi; sıkışma, fiziksel dayanıklılık, kütle, ergonomi ve sağlık ölçümü tamamlanmış değildir.

Tekrar üretme: `python3 scripts/hardware/screen_camera_flex_kinematics.py`; çizim için CairoSVG bulunan Python ile `scripts/hardware/render_camera_flex_kinematics.py`. Sayısal paket tekrarı tam üretici PDF'sini gerektirmez; dosya yerelde varsa SHA ayrıca doğrulanır. PDF yeniden dağıtılmaz.
