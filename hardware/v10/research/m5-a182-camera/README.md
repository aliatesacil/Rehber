# Sipariş kodu belirli kamera adayı — M5Stack A182

**Karar: koşullu aday; aktif kamera ve PCB değiştirilmedi.** Önceki Seeed çiziminin kesin satın alma kodu belirsizdi. [A182 üretici kaydı](https://docs.m5stack.com/en/stamp/Stamp-AddOn_Cam3660) ve [satış sayfası](https://shop.m5stack.com/products/stamp-addon-cam-ov3660-for-stamp-s3bat) bu boşluğu gideren farklı bir modül tanımlar. Stok veya Türkiye teslimatı garantisi verilmez.

![Alan ve optik karşılaştırması](screen.svg)

[Kaynak verisi](source.json), [hesap](screen.json) ve [24 uç eşlemesi](pin-reconciliation.csv) ayrı tutulur. Güncel ayrı yerleşim [düğme yüksekliği düzeltilmiş çalışmadır](../switch-clearance/README.md); A182 bu karta geçirilmedi.

## Bağlantı kararı

Kamera ve [Stamp-S3Bat](https://docs.m5stack.com/en/core/Stamp-S3Bat) belgelerinin uç numaraları aynı değildir. İki tablonun sinyallerini karşılaştırınca komşu tek/çift numaraların değiştiği görülür: örneğin kamera 1 → anakart 2; kamera 22 → anakart 21. Hesap bütün 24 satırı, ayrıca [üretici örnek yazılımındaki](https://docs.m5stack.com/en/arduino/projects/stamp/stamp_addon_cam3660) 16 GPIO eşlemesini kontrol eder. Bu bir **belgeler arası çıkarımdır**; özel PCB için doğrulanmış pad numaralandırması değildir.

Anakart soketinin kesin kodu ve [üretici çizimi](https://m5stack-doc.oss-cn-shenzhen.aliyuncs.com/1222/BTB0.408-XPLBDR-M41.pdf) bulundu. Çizimde pin 1 tanımı yok; kamera tarafındaki eş parça ve mekanik montaj yönü açık. Bu nedenle bağlantısı tahmin edilmiş bir footprint oluşturulmadı. Mevcut 24 uçlu FFC soketiyle değiştirilerek kullanılamaz.

Mevcut [güç duyarlılık hesabının](../../power/reports/power-limits.json) 3,3 V SYS varsayımı, modülün belirtilen 3,7–5 V SYS_VBUS aralığının altındadır; doğrudan besleme onaylanmadı. Bu varsayım doğrulanmış bir SYS gerilim sınırı değildir. Modül şeması, akımı, gerçek lojik gerilimi ve kapanma davranışı görülmeden regülatör/çeviriciler kaldırılmaz. Aktif firmware'in 0x30/8 bit SCCB yolu da bu kamerayı çalıştırmaz. Referans kartın GPIO numaraları REHBER yazılımına kopyalanmamalıdır.

## Yerleşim ve optik kararı

Katalogdaki tüm modül kutusu boş kasanın iç dikdörtgenine sığabilir; mevcut kamera rezervine sığmaz. L biçimli FPC'nin ölçülü çizimi, optik merkez, metal tutucu ve eşleşmiş soket yüksekliği olmadan tam PCB yerleşimine alan kazancı yazılmadı. Katalog modül kalınlığı ile soket yüksekliği, ölçüm referansları bilinmeden toplanamaz. Metal tutucunun antenlere açıklığı da çözülmeli.

Optik hesap, belirtilmeyen görüş açısı ekseni için iki varsayımı ayrı verir. Sonuç netlik veya OCR başarısı değildir; odak, pencere, hareket ve kırpma etkileri hesaba katılmadı. 15 cm çekim, üreticinin verdiği aralığın dışındadır. Önce 20–40 cm mesafede gerçek metin görüntüsü ve OCR doğruluğu değerlendirilmelidir.

Seeed OV5640 AF alternatifi de incelendi: [modül çizimi](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/new-res/OV5640_Camera_Module_Specification.pdf) 70,5 mm düz uzunluk ve 100 cm–sonsuz odak aralığı gösteriyor. Ürünün AF etiketi yakın metin başarısını tek başına kanıtlamaz; katlama ve yakın odak açıklığa kavuşmadan geçiş yapılmadı. Bu, tüm OV5640 modüllerinin elendiği anlamına gelmez.

Yeniden hesaplama: `python3 scripts/hardware/screen_v11_m5_camera.py`. Fiziksel numune testi yapılmadı; bütün ürünün 9,85 mm içine sığdığı veya 60 g altında olduğu hâlâ doğrulanmış değildir.
