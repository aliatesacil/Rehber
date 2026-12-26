# Çok eksenli kamera: yazıya kilitlenen iki eksenli kamera

8 Aralık 2026. **Durum: prototip.** Denetim kodu host'ta test edildi ve benzetimle ölçüldü. Masa düzeneği ESP32-CAM için derlendi ama donanımda çalıştırılmadı. Bilek hareketi genlikleri varsayımdır, ölçülmedi.

## Ne için

Kullanıcı kamerayı görmeden hedefliyor. İlk nişan sapıyor ve yazı kenarda kesiliyor. Bugün kadraj koçu bunu söyleyerek çözüyor ("bileğini biraz sağa çevir", `X-Aim`); kullanıcı bileğini oynatıp yeniden okutuyor.

İki eksenli kamerada bu iş cihaza geçer:
- Sunucu yazının karedeki yerini söyler (`X-Aim-Center`), kamera oraya kendisi döner.
- Bilek oynarken IMU ile aynı yere bakmaya devam eder.

## Neden iki eksen

Bir bakış yönünün iki serbestlik derecesi var. Bu yüzden iki servo, menzilleri içinde optik ekseni her yöne çevirebilir. Üçüncü eksen yalnız resmi optik eksen etrafında döndürür; OCR sunucusu dönük yazıyı zaten okuyor. Okuma için üçüncü eksen bir şey kazandırmaz.

| Eksen | Nerede | Ne yapar |
|---|---|---|
| İç (eğme) | PoC'nin mevcut tamburu, çipin −X'i (kasanın X'i, önkolun enine) | Kamerayı ele ya da dirseğe eğer |
| Dış (yuvarlanma), **yeni** | Önkolun kendisi, çipin +Y'si (ele doğru) | Tamburu ve kamerayı önkol ekseni etrafında döndürür; iç ekseni taşır |

Kamera → gövde = R(dış, a) · R(iç, b) · M0. M0, `CameraMount.h`'deki sabit kamera yerleşimidir. Dış açı 0 iken sonuç `CameraMount.h`'nin tambur açısıyla birebir aynıdır (testli). Cam taraması ve bu çalışma aynı eksen tanımlarını kullanır.

**Ters kinematik.** e1 = iç eksen, e3 = optik eksen, e2 = e3 × e1 olsun. Hedef d bu tabanda (d1, d2, d3) ise:
- a = atan2(d1, d3); a menzile kırpılır.
- Kırpılmış a için en iyi b = atan2(−d2, sin a·d1 + cos a·d3).

Bir eksenle a = 0, eksensiz a = b = 0 alınır. Erişilemeyen kısım "artık açı" olarak raporlanır (`reachable`). Ters montajlı servo yalnız işaret değiştirir.

## Denetim

Kod: [`firmware/sensors/GimbalAim.h`](../../firmware/sensors/GimbalAim.h). Saf C++17, Arduino'suz, yığın belleksiz.

1. **Hızlı döngü (bileklikte, 50 Hz).** MPU6050 → `AttitudeFilter` (mevcut, cam taramasında da kullanılıyor) → hedef yönü gövde çerçevesine → ters kinematik → hız sınırı (300°/s) → iki servo darbesi.
   - Duran bir komut ancak ölü banttan (0,7°) fazla saparsa kımıldar. IMU gürültüsü servoyu vızıldatmaz.
   - Kımıldayınca hedefe varana kadar gider.
2. **Yavaş döngü (sunucu).** Her kare çekilirken o anki kamera → dünya duruşu kaydedilir (duruş etiketi).
   - Sunucunun cevabı ~1 s sonra gelir. Bilek o arada oynamıştır; bu yüzden yazı merkezi o karenin etiketiyle dünyaya çevrilir, şimdiki duruşla değil (`lockOnImagePoint`).
3. **Çekim zamanı.** `steady()`: komutlar 20°/s'den yavaş ve nişan hatası 2°'den az, en az 100 ms boyunca. PoC'nin `LoadArbiter` kuralı gibi pozlama sırasında servo durdurulur.

**Sunucu.** `/v1/read` ve aynı yolu kullanan cevaplar artık `X-Aim-Center: cx,cy` başlığını taşır:
- 0..1 aralığında, x sağa, y aşağı, 3 ondalık.
- Güvenilir kelimelerin kapsayan kutusunun merkezidir. Kadraj koçuyla aynı geçişte ve döndürülmemiş görüntüde hesaplanır.
- JSON'da `framing.center` ve `framing.extent` olarak da gelir.
- Yazı yoksa başlık gelmez.

Test: [framing_test.py](../../tests/service/framing_test.py).

## Sonuçlar (benzetim)

[gimbal_aim_test.cpp](../../tests/media/gimbal_aim_test.cpp), `scripts/check.sh`'ta çalışır. Doğruluk değerleri double hassasiyetle hesaplanır. Denetleyici yalnız gürültülü, sapmalı ve ±500°/s'de kırpılan 50 Hz IMU örneklerini görür.

Servo modeli:
- SG90: 450°/s, 0,9° ölü bant, bir darbe periyodu (20 ms) gecikme.
- "Dijital": 600°/s ve 0,2° ölü bant; varsayılan rakamlar.

Bilek hareketi her eksende üç sinüsün toplamıdır (0,15–1,6 Hz), üstüne 8–11 Hz titreme ve öteleme eklenir. Her kip aynı hareketi görür. Her hücre 6 × 20 s'dir.

Ölçütler:
- **kadrajda:** bütün yazı bloğu karenin içinde.
- **sapma:** yazı merkezinin görüntü merkezinden ortalama açısı.

| Senaryo | Sabit | Tambur (1 eksen) | 2 eksen | 2 eksen + görüntü |
|---|---|---|---|---|
| Uzak küçük etiket (6×3 cm, 25 cm), sakin | %100, sapma 6,0° | %100 | %100 | %100, sapma **1,6°** |
| Yakın (8×4 cm, 15 cm), sakin, nişan hatası ≤ 12° | %99,0, sapma 8,2° | %99,1 | %100 | %100, sapma **2,4°** |
| Yakın, arıyor (eğme 8°, yuvarlanma 12°, yön 6°), nişan hatası ≤ 15° | %69,9 | %78,7 | %89,7 | **%100** |
| Yakın, kayıyor (öteleme 2,5 cm) | %85,2 | %85,2 | %85,0 | %86,5 |

Satırlar masaya bakan duruştandır. İleri bakan duruş aynı sırayı veriyor: arıyor %69,7 / %78,4 / %94,8 / %100.

**İlk nişan ne kadar saparsa?** Sakin bilek, 8×4 cm yazı; kadrajda geçen zaman:

| Lens, uzaklık | Nişan hatası | Sabit | Tambur + görüntü | 2 eksen + görüntü |
|---|---|---|---|---|
| Stok 54°, 15 cm | 10° | %99,5 | %99,5 | %100 |
| Stok 54°, 15 cm | 20° | %45,3 | %58,7 | **%96,9** |
| Stok 54°, 15 cm | 30° | %3,7 | %33,3 | **%93,7** |
| Dar 35°, 25 cm | 20° | %5,9 | %32,9 | **%92,9** |
| Dar 35°, 25 cm | 30° | %0 | %0 | %31,2 |

Dar lens 25 cm'den, stok lensin 15 cm'den verdiği kadar piksel verir (~101–105 px/cm, 1600 px genişlik). Yani yazıdan daha uzakta durmayı sağlar, ama kameranın kendisi hedeflemesi gerekir.

### Ne çıktı, ne çıkmadı

- **Çürüyen ilk hipotez.** "İki eksen yazıyı sabit kameradan çok daha sık kadrajda tutar" stok lensle ve küçük nişan hatasıyla doğru değil. 54° × 41° görüş açısı küçük bir etiketi zaten tutuyor (%99–100). Bu sonuç test dosyasında not olarak duruyor.
- **Asıl kazanç iki yerde:**
  1. Kör nişan 20–30° saptığında sunucunun yazı merkezine dönmek: %3,7 → %93,7.
  2. Yakında büyük bilek hareketinde tutmak: %69,9 → %100.
  Tambur tek başına ikisinde de yarım kalıyor: önkolun dönüşü (yuvarlanma) en büyük hareket ve tambur onu göremez.
- **Bulanıklığı azaltmıyor.** Okunur oranı (kadrajda ve görüntü hareketi < 5°/s) hiçbir kipte düzelmedi. Dijital servoyla biraz kötüleşti. Neden: ölü bantlı konum servosu hatayı ölü bant kadar biriktirip sıçrayarak düzeltiyor; aradaki zamanda görüntü bileğin hızıyla akıyor.
  - Bulanıklık için çekimde servoyu durdurmak, kısa pozlama ve ışık gerekir.
  - Sürekli hız eşleme için fırçasız gimbal motoru (FOC) gerekir. Bileklik boyutunda bu ayrı bir mekanik iştir.
- **Öteleme düzelmiyor.** IMU kaymayı görmüyor. Saniyede bir gelen ve 1,2 s gecikmeli sunucu cevabı 0,15–1,6 Hz'lik kaymaya yetişemiyor: %85,2 → %86,5. Bunun için cihazda hızlı bir yazı/yüz bulucu gerekir (ESP32-S3'te ESP-DL gibi).

## Masa prototipi

[firmware/esp32/RehberGimbalTest](../../firmware/esp32/RehberGimbalTest/README.md): ESP32-CAM, MPU6050 ve hazır bir SG90 pan-tilt braketi.
- İç servo GPIO4'te (PoC tamburu), dış servo GPIO13'te.
- Web sayfasında canlı görüntü, kilit ve 0/1/2 eksen kipleri var. Resme dokununca kamera oraya döner.
- [scripts/hardware/gimbal_bench_loop.py](../../scripts/hardware/gimbal_bench_loop.py) döngüyü kapatır: sabit kare → yerel Tesseract ya da REHBER sunucusu → yazı merkezi → `/aim`. Testi [gimbal_bench_loop_test.py](../../tests/poc/gimbal_bench_loop_test.py) sahte cihaz/sunucuyla ve gerçek Tesseract'la uçtan uca.
- 50 Hz CSV kaydı gerçek bilek hareketini toplar. Benzetimin varsayılan genlikleri bunlarla değiştirilmeli.

## PoC'ye ve v84'e geçiş (açık)

- **Pin.** GPS'li PoC'de GPIO13 GPS RX, mikrofonlu PoC'de mikrofon saati. İkinci servo için boş pin yok. Seçenekler:
  - I²C PWM sürücüsü (ör. PCA9685; adres 0x40 çakışmıyor ama modül büyük).
  - GPS'i bırakmak (mikrofonlu PoC zaten bırakıyor, ama GPIO13'ü mikrofona veriyor).
- **Kasa.** v82/v85'te tambur tek eksenli. Dış eksen için tambur taşıyıcısının önkol ekseni etrafında dönmesi gerekir; bu, kasa hacmi ve kablo (FPC) işidir, denetlenmedi.
- **v84.** Kamera sabit, servo yok (v83'ün step motoru kabuğa sığmamıştı). Bu çalışma v84'ü değiştirmez. v84'te sunucunun yazı merkezi yalnız yön titreşimine (`dir`) çevrilebilir.
- **Cihaz yazılımı.** `PocNet`, `X-Aim-Center` başlığını okuyup `GimbalAim::lockOnImagePoint`'e vermeli. Okuma akışında da ilk kareden sonra bir düzeltme ve yeniden çekim olmalı. İkisi yapılmadı.
- **Yüz.** Aynı yol yüz için de çalışır: yüz bulucunun kutu merkezi `X-Aim-Center` yerine geçer. Yüz tanıma ayrı bir iştir; KVKK açısından yalnız rızası alınmış kişiler kaydedilmeli.

## Ölçülmeyenler

Hiçbiri yapılmadı:
- Gerçek bilek hareketi genlikleri ve titreme.
- Servo yönleri ve eksen işaretleri (`REHBER_POC_DRUM_SIGN`, `GIMBAL_OUTER_SIGN`).
- İki SG90'ın güç çekişi ve ESP32-CAM'in resetlenip resetlenmediği.
- Servo titreşiminin bilekte hissedilmesi.
- Servo sesinin ses tanımaya etkisi.
- Sunucu gecikmesi.
- Kullanıcıyla deneme.
