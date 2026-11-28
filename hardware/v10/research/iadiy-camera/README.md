# IADIY DCM3M120M7 — sipariş ailesi bulunan OV3660 adayı

**21 mm kablolu seçenek araştırma adayıdır; satın alma veya PCB değişimi yapılmadı.** Önceki Seeed çiziminin sipariş kodu eksikliğine alternatif bulundu. Bu ürün, o çizimle aynı modül kabul edilmez. Lens varyantı, besleme bağlantısı ve kontrollü çizimi çözülmeden mevcut yerleşime alınamaz.

[Kaynak kaydı](source.json) · [Hesap ve 24 pin karşılaştırması](screen.json) · [Deneysel 1,5 V KiCad devresi](../ov3660-profile/ov3660-core.kicad_sch).

Üreticinin [ürün sayfası](https://www.iadiy.com/dvp-esp32-camera-module-ov3660) DCM3M120M7 ailesini, 21/75 mm kablo seçeneklerini, 8,5 × 8,5 mm gövdeyi ve 24 pin / 0,5 mm bağlantıyı bildiriyor. Çekirdek 1,5 V, analog 2,8 V, IO ise 1,8 veya 2,8 V olarak listelenmiş. Bildirilen 98 mA'nın raylara dağılımı yok; bu değerden pil ömrü hesaplanmadı.

## Seçim öncesi çözülmesi gereken belge farkları

Üreticinin [v0.9 PDF'sinde](https://www.iadiy.com/image/catalog/IADIY/products/camera-module/fpc-dvp-camera-module/DCM3M120M7/fpc-dvp-camera-sensor-module-DCM3M120M7.pdf?_t=1744598574) çözünürlük tablosu 1280 × 800, diğer bölümler 2048 × 1536 diyor. Standart lens 80° **köşegen**; çizimde 65° açı geçiyor. Çizim metni gövdeyi 8 × 8 mm, yüksekliği 4,25 ± 0,10 mm ve pin 11'i DOVDD 2,8 V gösteriyor. Bunlar mevcut 8,5 mm ve 1,8 V bilgileriyle açıklığa kavuşturulmalı.

PDF metni okunabildi; ekran görüntüsü araçtan incelenebilir görsel olarak dönmedi ve doğrudan dosya indirme bağlantıları başarısız oldu. Bu nedenle çizim ölçüleri **görsel doğrulanmış değildir** ve üretim geometrisine aktarılmadı. Sayısal pin işlevleri mevcut J701'in 24 mantıksal işleviyle eşleşiyor; kontak yüzü, yönü, kablo kalınlığı ve soket uyumu bundan çıkarılamaz. Harici DVDD için modül içindeki regülatör bağlantısı da bilinmiyor.

## Kasaya uygulanabilir sınırlar

Aşağıdaki sonuçlar kendi tasarım hesabımızdır; üretici onayı değildir:

- Mevcut kaba CAD'de PCB üstü 3,20 mm, kapak altı 8,85 mm. Önerilen 0,20 mm montaj ve 0,30 mm kapak açıklığı ayrılınca **modülün tolerans dahil yüksekliği en çok 5,15 mm** olmalı. Bu yerel sınır, kapak eğilmesi/üretim toleransı ve tüm cihaz için sığma kanıtı değildir.
- Ürün sayfasındaki 8,5 mm gövdeye varsayımsal 0,10 mm toplam boyut toleransı ve her yana 0,25 mm montaj payı eklenince **9,10 × 9,10 mm** gerekir. Önceki kamera gövdesi rezervi 8,70 × 8,70 mm: olduğu gibi kullanılamaz. Bu fark doğrulanmadan 210/44 yerleşimine alan kazancı yazılmadı.
- 80° köşegen açı, ideal 4:3 görüntüde yaklaşık 67,75° yatay açıya karşılık gelir. 150 mm mesafede 3 mm örnek ayrıntı, 1600 piksel genişlikte yaklaşık 24 piksel olur. Bu yalnız perspektif hesabıdır; odak, hareket, pencere, lens bozulması veya OCR başarısı testi değildir. Görüş açısını yatay sanmak farklı bir sonuç verir.

## Somut tedarik tanımı — henüz gönderilmedi

Talep edilecek varyant: **DCM3M120M7, 21 mm FPC**, kesin lens kodu üretici cevabıyla belirlenecek. Hedef 100–250 mm okuma mesafesinde odaklanabilen lens; tolerans dahil toplam yükseklik ≤5,15 mm. Üreticiden tek revizyon altında lens/FPC/maksimum zarf çizimi, pin 1 ve kontak yüzü, takviye ve açık bakır ölçüleri, soket kodu, 1,8 V IO çalışması, harici 1,5 V çekirdek modu ve ray başına akım istenecek. Bu koşulları karşılayan stok varyantı veya özel üretim mevcut olduğu henüz doğrulanmadı. Tedarikçiye mesaj gönderilmedi.

Yazılımda OV3660/1500 mV deneysel profil derlenmiş durumda; kaynakları önceki host raporunun SHA-256 değerleriyle tekrar eşleştirildi. Bu yeni modülle test yapılmadı. Aktif kart ve genel firmware hâlâ OV2640/1300 mV. Kesin kamera/soket, tam PCB yolları, antenler, 60 g ve çalışma süresi açık.

Yeniden hesaplama: `python3 scripts/hardware/screen_v11_iadiy_camera.py`.
