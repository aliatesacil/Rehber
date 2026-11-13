# Kamera arayüzünde alan azaltma elemesi

3 Ekim 2026 incelemesinde iki yol otomatik uygulanmadı:

- **Çeviricileri kaldırmak:** [OV2640 V2.2](https://dl.espressif.com/dl/schematics/Camera_OV2640.pdf), sayfa 10, VOH alt sınırını 1,62 V verir. [ESP32-S3 V2.2](https://documentation.espressif.com/esp32_s3_datasheet_en.pdf), tablo 5-4, VIH için 0,75 × VDD ister: nominal 3,3 V'da 2,475 V. Mevcut 1,8 V kamera IO'su doğrudan bağlanamaz. Kamera DOVDD aralığının 3,3 V'a uzanması, VOH satırını kendiliğinden 0,9 × DOVDD olarak yeniden yazma hakkı vermez. Yükseltilmiş IO rayında garanti edilmiş çıkış seviyesi, kapalı besleme davranışı ve zamanlama kanıtı eksiktir.
- **İki sekiz kanallı çevirici:** [SN74AXC8T245 Rev. C](https://www.ti.com/lit/ds/symlink/sn74axc8t245.pdf) RJW gövdesi 4 × 2 mm'dir; iki gövde 16 mm², mevcut dört DTR adayı toplam 6,8 mm²'dir. Daha az bypass ile toplam yerleşimin nasıl değişeceği ayrıca hesaplanmalıdır; yalnız entegre sayısını azaltmak alan kazancı kanıtı sayılmadı. [TXV0108 Rev. A](https://www.ti.com/lit/ds/symlink/txv0108.pdf) 5,5 × 3,5 mm gövdesiyle bu alan hedefinde önceliklendirilmedi. Bunlar tamamlanmış pin eşlemesi veya elektriksel uygunluk incelemeleri değildir.

Bu nedenle mevcut işlevleri koruyan LDO çıkış kondansatörü adayı KiCad karşılaştırmasına alındı. Hiçbir kamera sinyal yolu veya gerilim alanı kaldırılmadı.
