# Pil / PCB katman seçeneklerinin elenmesi

47 × 41 × **9,85 mm** hedefinde L-kartın boşluğunu kapatmak için iki değişiklik incelendi: pili LTE'nin üstüne almak ve mevcut pilin altına kart eklemek. Mevcut pil, kamera veya aktif PCB değiştirilmedi. Bu çalışma gerekli koşulları hesaplar; yeni yerleşim kanıtı değildir.

[Kesit çizimi](section.png) · [Hesap](screen.json) · [Kaynaklar](sources.json) · [Aritmetik kontrol](check.json)

## LTE üzerine ince pil

Azami gövde ve varsayılan 0,15 mm lehim içeren güncel LTE kutusunun üstü z=5,95 mm, kapağın altı z=8,85 mm. Pilin altında ve üstünde ayrı ayrı **varsayılan 0,20 mm** ayrılınca tüm pil paketi için **2,50 mm** kalır. Koruma, yalıtım, kablo, üretim toleransı ve şişme dahil gerçek paket bu sınırı karşılamalıdır. Bu boşlukların yeterliliği henüz doğrulanmadı.

Mevcut güç senaryosu `(3,8 V × 2 A + 1,5 W) / (3,3 V × 0,85)` ile **3,244 A** hücre akımı verir. Bu ölçüm değil, korunan tasarım senaryosudur. Katalog C oranının sağlanması dahi voltaj çökmesi veya ısınma uygunluğunu kanıtlamaz.

| Kesin katalog varyantı | Katalog akımı | Nominal hücre kalınlığı | Karar |
|---|---:|---:|---|
| [GRP3024038, 250 mAh, 8C](https://www.batteryworkshop.com/battery/Grepow-Curved-shape-GRP3024038-250mAh-lithium-battery.html) | 2,00 A | 3,00 mm | Akım ve kalınlık sınırlarını geçmiyor |
| [GRP3030027, 140 mAh, 15C](https://www.batteryworkshop.com/battery/Grepow-Round-shape-GRP3030027-140mAh-lithium-battery.html) | 2,10 A | 3,00 mm | Akım ve kalınlık sınırlarını geçmiyor |
| [GRP5030036, 420 mAh, 10C](https://www.batteryworkshop.com/battery/Grepow-Rectangular-shape-GRP5030036-420mAh-lithium-battery.html) | 4,20 A | 5,00 mm | Katalog akımı yeterli; kalınlık sığmıyor |

Üretici sayfalarındaki sayısal parametreler doğrudan okundu; parça kodundan boyut çıkarılmadı. Bunlar nominal hücre ölçüleridir. Eğri/yuvarlak biçimlerin tam dış çizgisi, korumalı paket ölçüsü ve toleransları doğrulanmadı. Bu üç varyantın elenmesi, piyasada uygun pil olmadığı anlamına gelmez.

## Mevcut pilin altına kart

Mevcut **7,10 mm varsayılan paket zarfı** korunur. Kapağa 0,20 mm payla pilin altı en fazla `8,85 − 0,20 − 7,10 = 1,55 mm` olabilir. Kasa tabanı 1,00 mm'dir.

0,10 mm taban boşluğu, **üzerinde hiç parça olmayan 0,60 mm kart** ve 0,10 mm pil boşluğu bile pilin altını 1,80 mm'ye çıkarır. 0,25 mm eksik kalır. 0,40 mm kartla da 0,05 mm eksik kalır. Yalnız 0,10 mm çıplak flex nominal olarak geçer; bu, bileşen yerleştirmek için alan kazancı değildir. Alt yüzünde 0,40 mm monte parça bulunan flex seçeneği de bu modelde geçmez.

Ana kartı aşağı kaydırmak ayrıca kontrol edildi: 1,00 mm taban + 1,40 mm alt yüz parçası + 0,20 mm boşluk, mevcut **2,60 mm kart alt düzlemini** zaten kullanır. Bu varsayımları değiştirmeden aşağı kaydırma payı yoktur. İnce bir flex uzantı farklı bağlantı/tutucu mimarisi gerektirir; mevcut L-kartın doğrudan uzatılması değildir.

## Kamera ve sonraki karar

[M0031 üretici sayfası](https://www.arducam.com/arducam-ov2640-camera-module-2mp-mini-ccm-compact-camera-modules-compatible-with-arduino_m0031esp32-esp8266-development-board-with-dvp-24-pin-interface_.html) toplam modül boyutunu bildirir; lens gövdesi, optik eksen ve FPC için ayrı ölçülü çizim elde edilemedi. Bu nedenle mevcut kamera izdüşümünden alan geri alınmadı.

Bu araştırma ilk yapıldığında RF incelemesi 156 içeride / 97 dışarıdaydı. Güncel [modem toleranslı inceleme](../modem-tolerance/README.md) 226/28 sonucundadır; bu kesit hesabı onun tam parça konumlarını temsil etmez. Daha fazla koordinat denemesi yerine, doğrulanmış daha küçük kamera/FPC geometrisi veya parça işlevlerini koruyan devre sadeleştirmesi gerekiyor. Fiziksel numune olmadan mevcut pencere açıklığı, pil şişmesi, ısıl davranış ve anten performansı onaylanamaz. Bu inceleme tek başına 60 g, pil ömrü veya tam sığma kanıtı değildir.

Yeniden hesaplamak için proje kökünde `python3 scripts/mechanical/screen_v11_battery_stack.py`, ardından `python3 scripts/mechanical/check_v11_battery_stack.py` çalıştırılır. Kaynak HTML'leri yeniden dağıtılmaz; URL ve SHA256 denetim kaydı korunur.
