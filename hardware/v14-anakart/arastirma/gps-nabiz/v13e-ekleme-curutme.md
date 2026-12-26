# Çürütme denemesi: v13'e GPS ve nabız

25 Aralık 2026. `OZET.md` ve `veriler.json` içindeki 25 iddia baştan sınandı: belgeler ve sayfalar yeniden açıldı, hesaplar yeniden yapıldı. **Hiçbir parça alınmadı, hiçbir şey ölçülmedi.** Projede hiçbir dosya değiştirilmedi. "Hesap", "tahmin" ve "çıkarım" ayrıca yazıldı; öteki sayılar belgeden ya da sayfadan okundu.

## Sonuç

- **Ana öneri ayakta kaldı.** L86 v13'e konmaz; nabız kartı yalnız masada denenecek bir seçenektir.
- **Sayılar sağlam.** 14 iddia doğru, 11'i kısmen doğru, bütünüyle yanlış olan yok.
- **Ama öneri bu hâliyle uygulanırsa saat bozulabilir.** En ağır üçü:
  1. J3'ü kesmek istasyon algısını düzeltmez.
  2. Nabız kartı açılınca düşme alarmı da okuma da susabilir.
  3. Satılan karttaki yonga MAX30102 olmayabilir; o zaman yazılım onu hiç başlatmaz.
- **GPS'ten vazgeçmek kullanıcının kararıdır.** İstek ikisini birden istiyordu; özet bunu karar gibi değil, onay bekleyen öneri gibi sunmalı.

## Önce düzeltilecekler

### 1. J3'ü kesmek yetmez (iddia 11)

> **Düzeltildi (25 Aralık, öğleden sonra), aşağıdakinden başka bir yolla:** tuşlar GPIO8 ve 9'a, algı GPIO1'e, okuma ışığı GPIO2'ye alındı. J3 **kesilmez**, GPIO3 boş kalır. Güncel bağlantı: [v13 bağlantı tablosu](../../../v13-modullu/README.md#bağlantı-tablosu).

Sense kartının şemasında R4 (GPIO8), R5 (GPIO9, okuma ışığı) ve R6 (GPIO21) **aynı noktada** birleşir; J3 yalnız o noktayı 3,3 V'a bağlar. J3 kesilince GPIO8, 9,4 kΩ üzerinden okuma ışığının bacağına bağlı kalır. (Kaynak: S1, S2; 2023 ve 2026 baskılarında aynı.)

HIGH sınırı 2,475 V, LOW sınırı 0,825 V (S3, Tablo 5-4, s. 65). Gerilimler hesaptır:

| Durum | Gerilim | Kod ne sanır |
|---|---:|---|
| J3 kapalı, istasyon dışında | 2,99 V | istasyonda (iddia 11'deki hata) |
| J3 kesik, ışık kapalı, istasyon dışında | 0,56 V | istasyonda değil (doğru) |
| J3 kesik, **okuma ışığı açık**, istasyon dışında | 2,73 V | **istasyonda (yanlış)** |
| J3 kesik, istasyonda, bölücü 100k/100k | 0,77 V | **istasyonda değil (yanlış)** |
| J3 kesik, istasyonda, bölücü 10k/15k | 1,81 V | belirsiz |
| J3 kesik, istasyonda, bölücü 1,0k/1,5k | 2,79 V | istasyonda; 2 mA çeker |
| **Algı GPIO3'te**, istasyonda, bölücü 10k/20k | 2,90 V (hat 4,6 V ise 2,67 V) | istasyonda (doğru) |
| Algı GPIO3'te, istasyon dışında | 0 V | istasyonda değil (doğru) |
| Algı GPIO3'te, istasyonda, bölücü 100k/100k | 1,18 V | belirsiz (45 kΩ iç direnç yüzünden) |

- **Karanlıkta her okumada** saat "Şarj başladı" diyebilir ve düşme algılama o an sıfırlanır (150 ms gecikme: `firmware/system/ChargeFeedback.h:25`; `PocRuntime.h:3180-3183`).
- **Çare:** algıyı GPIO3'e taşımak, bölücüyü 10k/20k yapmak, `XiaoS3Board.h` içindeki `DOCK` ve `pinFree()` satırlarını değiştirmek (aynı değişiklik `dizme.json`'a da işlenir; test ikisini karşılaştırıyor). GPS konmayacaksa GPIO3 zaten boştur. İkinci yol R4'ü sökmektir.
- **J3 yine kesilmeli:** kapalıyken okuma ışığının bacağından sürekli 0,70 mA akar (hesap) ve ışık açılışta kısa süre yanabilir (çıkarım).
- Bölücünün değeri projede hiçbir yerde yazmıyor.

### 2. Nabız kartı saatin iki ana işini susturabilir (öneride yok)

Dördüncü adım yalnız "`RehberPoc.ino:1013` açılır" diyor. O satır açılınca iki koruma da devreye girer:

- **Düşme alarmı.** `REHBER_POC_WEAR_GATE` varsayılan 1'dir. Kızılötesi yansıma 4 saniye %6'nın altında kalırsa saat "bilekte değil" der ve düşme alarmı durur (`WearFitMonitor.h:45-48`, `PocRuntime.h:3195` ve `2026`, `FallDetector.h:89,97,105`). `Config.h:194-200` bu tehlikeyi kendisi yazıyor; eşikler ölçülmedi.
- **Okuma.** Sensör 40 °C okursa yeni kamera işi reddedilir (`PocRuntime.h:637`, `3223-3245`). Bu, `WEAR_GATE` 0 olsa da çalışır. Okunan değer cilt değil **yonganın kendi sıcaklığıdır**, ±1 °C (S4, s. 4 ve 9). Kapalı kasada kaç derece okuyacağı bilinmiyor. Özetin "cilt sıcaklığı" sözü de bu yüzden fazladır.
- **Ortak hat.** Hareket sensörü ile nabız kartı aynı iki teli kullanır. Hat çalışırken takılırsa ölçüm sessizce kesilir; uyarı veren kod bulamadım (`RehberPoc.ino:568-583`, `PocRuntime.h:850`; parça denetimi yalnız açılışta, `RehberPoc.ino:1080`). Bu kart ailesinde hattın takıldığını yazan bir kullanıcı var (S5; tek anlatım, başka işlemci).

**Çare:** ölçülene kadar `REHBER_POC_WEAR_GATE 0`; sıcaklık okumayla birlikte ölçülmeden kamera koruması açılmaz; hareket ölçümü kesilirse saat bunu söyler.

### 3. Kartın yongası ve dirençleri (iddia 12, 13)

- **Yonga kuşkulu.** Mağazanın fotoğrafında kartın yanından çıkan bacaklar ve yuvarlak mercek var. Bu, MAX30100'ün görünüşüdür; gerçek MAX30102 düz camlı ve yan bacaksızdır (S6). Çıkarımdır, fotoğraf temsilî olabilir. Yazılım yalnız 0x15 kimliğini kabul eder (`Max30102Wear.h:40,60`); MAX30100 0x11 verir (S7). Kart gelince **önce kimlik okunmalı**, iade hakkı saklanmalı.
- **2,28 V senaryosu bizim karta uymuyor.** `maliyet.json`'daki GY-521'in mağaza fotoğrafında dirençlerin üstünde "222" (2,2 kΩ) okunuyor (S8): hat 2,82 V olur, sınırın üstündedir (hesap). Özet bu değeri "bilinmiyor" sayıyor. Gelen kart farklı çıkabilir.
- **Dirençler yine sökülmeli, ama başka bir sebeple.** Sensör uyurken 3,3 V'luk hattan 1,8 V hattına akım sızar: hat 2,2 V'a çıktığında bile ≈0,32 mA (hesap). Uyuyan sensör en çok 0,01 mA çeker (S4, s. 2); doğrusal regülatör de akım yutamaz (varsayım). Hat, sensörün dayandığı en çok 2,2 V'u (S4, s. 2) aşabilir. Yalnız **SDA ve SCL** dirençleri sökülür; INT bağlanmadığı için üçüncüsü kalabilir. Kart GY-521 ile aynı hatta **bundan sonra** bağlanır.

### 4. XIAO'nun geleceği belli değil (iddia 15)

Seeed Türkiye'deki "stokta", yurt dışından siparişe açık demektir (teslim 3–4 hafta). Üreticinin kendi mağazasında XIAO ESP32S3 Sense **üç depoda da tükenmiş**: Çin 18,90 $, ABD 19,99 $, Almanya 18,90 $ (S9, 25 Aralık'ta okundu). Yani 3–4 hafta güvenilir değildir. Bu parça olmadan v13'ün hiçbir biçimi yapılamaz.

### 5. "Yanındaysa telefondan konum" diye bir yol yok (öneri 1)

Saat konumu yalnız GPS modülünden alır (`RehberPoc.ino:620`). Günlük kullanımda Bluetooth kapalıdır (`RehberPoc.ino:1005-1007`). Telefondan konum almak yeni yazılım ister; özetten çıkarılmalı ya da "yapılacak iş" diye yazılmalı.

### 6. Boyut hesabında söylenmeyen bir kural var (iddia 1, 2)

"Bu kurallarla daha küçüğü yok" sözü, **"kamera yükselmesin"** kuralıyla doğrudur. Bu kural projede yok; yalnız `veriler.json` içinde (`sigma.yontem`) geçiyor. Kural kalkınca (hesap; projenin kutu, su ve istasyon denetleyicileri hatasız):

| Nabız kartı, mm | Özetteki sonuç (en 40) | Kamera yükselebilirse | Kameranın olduğu yer |
|---|---:|---:|---:|
| 12 × 10 × 1 | 14,4 | **13,4 (bugünküyle aynı)** | 18,1 → 19,4 |
| 12,7 × 12,7 (içeride 2,6) | 16,0 | 14,9 | 18,1 → 21,0 |
| 18,5 × 14 (içeride 2,6) | 16,0 | 15,5 | 18,1 → 21,6 |

Demek ki "v13 dolu" sözü küçük bir kart için doğru değil ve kartın gerçek ölçüsü sonucu değiştirir.

### 7. İki GPS modülü bakılmadan elendi (iddia 7, 9)

İkisi de `veriler.json` içinde "ölçü okunmadı, çıplak modül" diye elenmiş. L86 da çıplak modüldür. Belgeleri okudum:

| | L86 | SAM-M10Q-00B (S10) | L96-M33 (S11) |
|---|---|---|---|
| Ölçü, mm | 18,4 × 18,4 × 6,95 | 15,5 × 15,5 × 6,3 (en çok 15,9 × 6,8; s. 15) | 14,0 × 9,6 × 2,0 (s. 8, 10) |
| Saatin kalınlığı, mm (hesap, en 40) | 17,2 | 16,6 | **13,6** |
| Nabızla, en 44,1 (hesap) | 17,2 | 16,7 | 15,2 |
| Yeni bacak | 2 | **0** (I²C, s. 14; yazılımla uyku 46 µA, s. 13) | 2 (I²C yalnız "SC" sürümünde, s. 10) |
| Gerilim uyumu | en kötüde 0,075 V eksik | sorun yok (3,3 V'ta en az 2,9 V; s. 12) | L86 ile aynı eksik (s. 14) |
| İstediği toprak düzlemi | 30 × 30 mm (s. 32) | en iyi 50 × 50 mm (s. 7) | en az 45 × 20 mm, kenardan 10 mm (s. 37) |
| Fiyat, KDV dahil | 588,46 TL, yerli stok 18 | 1.062,34 TL, yurt dışı | 1.020,11 TL, yurt dışı |

- **Öneri yine değişmez:** hiçbirinin istediği toprak düzlemi v13'te yok; uydu görüp görmeyecekleri bilinmiyor. SAM-M10Q'nun bacakları alttadır, küçük bir taşıyıcı kart ister.
- Değişen şey gerekçedir: "GPS saati en az 17,2 mm yapar" ve "GPS en az iki bacak ister" sözleri yalnız L86 için doğru.
- L86 seçilirse V_BCKP bacağı ayrıca beslenmelidir (S12, s. 15); yoksa güç her kesildiğinde ilk konum baştan aranır. Bağlantı planında yok.

### 8. Pil satırı yanlış durumu gösteriyor (iddia 21)

- 113 / 49 saat, düşme algılamanın **çalışmadığı** derin uyku içindir (`hardware/v13-modullu/README.md:202`). Bugünkü yazılımda o kip yok; yalnız hafif uyku var (`RehberPoc.ino:840`). Sensörler açıkken süre **35 / 19 saattir** (README:203). *26 Aralık'ta yeniden hesaplandı: bilek günde 8 (kötü 14) saat kıpırdarsa ≈20 / 4,9 saat.*
- Özet nabız kartının asıl kazancını "takılı mı" diye anlatıyor. O iş için süre 109 / 47 değil, **55 / 29 saattir** (hesap). Özet 55'i (e) bölümünde yazıyor, tabloda yazmıyor.

### 9. Parada üçüncü bir yol var (iddia 19)

Projenin maliyet dosyası "kendimiz yaparsak" yolunu da hesaplıyor. İşçilik ödenmez ve aletler zaten eldeyse (elde olup olmadığı bilinmiyor), beklenen … en çok, TL (hesap):

| | Aletler elde | Aletler yeni alınır |
|---|---:|---:|
| Nabız | 8.058 … **11.461** | 11.418 … 15.661 |
| İkisi | 8.890 … **12.539** | 12.250 … 16.739 |

- Seeed'in en az sepeti sayılırsa bunlara 4.620 … 4.329 TL eklenir: nabız 12.678 … 15.790, ikisi 13.510 … 16.868 TL.
- XIAO Robotistan'dan alınabilirse sepet 1.500 TL'yi geçer ve kargosu düşer: nabız en çok 14.678, L86 15.029 TL (yine 29 TL fazla).

## 25 iddia

| No | Karar | Neden, doğrusu ne |
|---:|---|---|
| 1 | kısmen | 14,4 ve 44,1 mm yeniden çıktı, ama yalnız "kamera yükselmesin" kuralıyla. Kural kalkınca 12 × 10 × 1 mm kart saati büyütmez (40,0 × 13,4; kamera 19,4). |
| 2 | kısmen | 44,1 ve 16,0 mm doğru. Kamera yükselebilirse 15,5 (18,5 × 14 kart) ve 14,9 (12,7 × 12,7 kart): "sonuç aynı" sözü düşer. |
| 3 | doğru | 17,2 ve 19,7 yeniden çıktı. En büyük üretim payıyla 17,4; yandan lehimlenirse 16,4 mm. |
| 4 | doğru | 17,2, 18,7 ve 20,1 yeniden çıktı. Kamera yükselebilirse en 40'ta 18,3 (kamera 23,8). |
| 5 | kısmen | 6,95 doğru. Gösterilen s. 41'deki çizimde pay **±0,2**; ±0,1 s. 10'daki tabloda. Kasa için büyüğü alınmalı. |
| 6 | doğru | 5 mm s. 31; 10 mm ve 30 × 30 mm s. 32; kamera, Wi-Fi ve 3 mm s. 33. 0,3 ve 1,9 mm yeniden çıktı. |
| 7 | kısmen | Beş kalınlık aynen çıktı. Ama L80RE (16,7) L86'dan (17,2) **daha ince**; SAM-M10Q 16,6 ve L96 13,6 mm hiç hesaplanmamış. |
| 8 | doğru | 2026 baskısı şemada da R11 takılı değil. Tablo 3-5, s. 35. |
| 9 | kısmen | Nabız bölümü ve 0,58 / 0,30 / 0,21 V doğru. "GPS en az 2 bacak ister" yalnız seri hatlı modüller için; SAM-M10Q I²C ile yeni bacak istemez. Algı GPIO3'e taşınırsa L86'nın veri bacağı da kalmaz. |
| 10 | doğru | L86 belgesi s. 13; ESP32-S3 Tablo 5-4, s. 65. |
| 11 | kısmen | Hata gerçek, 2,99 V ve 8,5 saat doğru. **Çare eksik:** bölüm 1. |
| 12 | kısmen | Gerilimler doğru, ama bizim GY-521'de 2,2 kΩ görünüyor: 2,82 V. Sökülecek iki direnç yeter; asıl sebep 1,8 V hattının yükselmesi. |
| 13 | kısmen | Fiyat, stok ve kod doğru. Yonganın MAX30102 olduğu kanıtlı değil. |
| 14 | doğru | Sayfadaki veri: 588,46 TL, 18 adet, 15098. |
| 15 | kısmen | Sayılar doğru (6.190 TL dahil). "Stokta" yanıltıcı: üretici üç depoda da tükenmiş. |
| 16 | doğru | Betik yeniden koşuldu, çıktı aynı. |
| 17 | doğru | Pay 58,3; nabız kartı 177, L86 883 TL. |
| 18 | doğru | 14.632 … 19.270; 15.318; 15.699; 16.390; fark 4.620 TL. |
| 19 | kısmen | Sayılar doğru; üçüncü yol eksik (bölüm 9). İşçilik yolu yalnız Seeed sepeti sayılmazsa geçerli. |
| 20 | doğru | Bugün 8 açıklık; pencere 0,0058 mm çöker (hesap). |
| 21 | kısmen | Sayılar aynen çıktı; karşılaştırılan durum yanlış (bölüm 8). |
| 22 | doğru | Ek: Google yer değiştiren noktaları ve yerel yönetilen adresleri saymaz (S13). Cepteki 4G modem ve telefon paylaşımı işe yaramaz; **iki sabit nokta** gerekir. Sunucu bunları süzmüyor (`sos.py:385-393`). |
| 23 | doğru | Ek: cepte 4G modem varsa saat bağlıdır; o zaman GPS, çevrede iki sabit Wi-Fi noktası olmayan yerde SOS'a konum verebilirdi. |
| 24 | doğru | MAX30102 660 ve 880 nm (S4). "En az 10 dB" 6 sağlıklı kişiyle ölçülmüş (PMC6387309). |
| 25 | doğru | `RehberPoc.ino:1013`; `JURI_SORU_CEVAP.md:395, 558`; `POSTER_VE_SUNUM_TASLAGI.md:40, 497`. |

## Düzeltilmiş sıra

1. XIAO'nun gerçekten gelip gelmeyeceği öğrenilir (satıcıya sormak kullanıcı onayı ister).
2. İstasyon algısı GPIO3'e taşınır, bölücü 10k/20k yapılır, J3 kesilir. Masada dört durum ölçülür: istasyonda ve dışında, okuma ışığı açık ve kapalı.
3. Nabız kartı alınır. **Önce kimliği (0x15) okunur**, sonra SDA ve SCL dirençleri sökülür, 1,8 V hattı ölçülür.
4. İki sensör aynı hatta uzun süre birlikte denenir. Hareket ölçümü kesilirse uyarı veren kod eklenir.
5. `RehberPoc.ino:1013`, `REHBER_POC_WEAR_GATE 0` ile açılır. Bilekte kızılötesi düzeyi ve okuma sırasındaki sıcaklık ölçülür.
6. Eşikler ölçülünce "takılı mı" bilgisi düşme alarmına bağlanır. Sinyal yetmezse nabız bırakılır.
7. Kasa ondan sonra çizilir. Üç biçim karşılaştırılır: 44,1 mm en, 16,0 mm kalınlık, yükselen kamera. Pencere kayışın geçtiği yere rastlar (hesap: iç x 31,8–50,3; kayış ortada sayılırsa 16,7–38,7 mm): iki parçalı kayış gerekir. İstasyon 40 mm ene göre çizili; 44,1 mm için yeniden çizilir ve basılır.

**Nabız sayısı bu sıranın içinde değil.** v13 yazılımında onu hesaplayan bir yol yok: `Max30102Wear.h` "No heart rate here" diyor. `firmware/health/PpgVitals.h` hazır, ama saniyede 100 kesintisiz örnek ister ve bağlı değil. Süresi ve parası da hesaba katılmamış.

## Kullanıcıya kalan karar

İstek GPS'i de nabzı da içeriyordu. Kullanıcıya üç seçenek sunulmalı: (a) ikisi de v13'te yok; (b) yalnız nabız, deneme olarak; (c) ikisi birden: L86 ile 59,4 × 44,0 × 17,2 mm ve ücretli montajla en çok 17.699 TL, uydu göreceği belli değil.

## Okunamayan ve bilinmeyen

- MAX30100'ün üretici belgesi okunamadı (sunucu hata verdi); kimlik değeri açık bir kitaplığın başlık dosyasından alındı.
- Satılan nabız kartının yongası, regülatörü ve direnç yeri; gelecek GY-521'in dirençleri.
- L96 ve SAM-M10Q'nun bu gövdede uydu görüp görmeyeceği; bunların saat toplamına etkisi hesaplanmadı.
- Bilekte sinyal, sensör sıcaklığı, bütün akımlar ve gerilimler ölçülmedi.

## Kaynaklar

- **S1** Seeed, XIAO ESP32S3 Expansion Board v1.0 şeması, 2023-03-24, s. 1: https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_ExpBoard_v1.0_SCH.pdf
- **S2** Aynı kartın v1.2 şeması, 2026-08-10, s. 1: https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/XIAO_ESP32S3_Exp_Board_v1.2_SCH_PDF_260810.pdf
- **S3** Espressif, ESP32-S3 Series Datasheet v2.2: https://documentation.espressif.com/esp32-s3_datasheet_en.pdf
- **S4** Maxim, MAX30102, 19-7740 Rev 1, 10/18 (LCSC kopyası): https://datasheet.lcsc.com/datasheet/pdf/a62b5a296b0076434015ebf0217823ac.pdf?productCode=C6454833
- **S5** Arduino Forum, 9 Mart 2026: https://forum.arduino.cc/t/intermittent-i2c-bus-hang-data-corruption-on-max30102-hw-605/1434528
- **S6** Fotoğraflar: Direnc.net DSTK6587 sayfası (https://www.direnc.net/arduino-kalp-hizi-nabiz-sensoru-max30102) ve LCSC C6454833 ürün fotoğrafı
- **S7** Arduino-MAX30100 kitaplığı, `src/MAX30100.h:33`: https://raw.githubusercontent.com/oxullo/Arduino-MAX30100/master/src/MAX30100.h
- **S8** Robotistan, GY-521 (MPU6050), kod 13094; 25 Aralık'ta 212,05 TL, stok 217: https://www.robotistan.com/mpu6050-6-eksen-ivme-ve-gyro-sensoru-6-dof-3-axis-accelerometer-and-gyros
- **S9** Seeed Studio mağazası: https://www.seeedstudio.com/XIAO-ESP32S3-Sense-p-5639.html
- **S10** u-blox, SAM-M10Q Data sheet, UBX-22013293 R04: https://content.u-blox.com/sites/default/files/documents/SAM-M10Q_DataSheet_UBX-22013293.pdf ; fiyat: https://www.e-komponent.com/rf-receiver-galileo-glonass-gps-sam-m10q-00b
- **S11** Quectel, L96 Hardware Design V1.2, 2018-02-13 (51 s.): https://cdn.shopify.com/s/files/1/0067/0249/7890/files/Quectel_L96_Hardware_Design_V1.2.pdf ; fiyat: https://www.e-komponent.com/rf-transceiver-l96-m33
- **S12** Quectel, L86 Hardware Design V1.3, 2020-04-29 (51 s.): https://www.evelta.com/content/datasheets/Quectel_L86_Hardware_Design_V1.3.pdf
- **S13** Google, Geolocation request and response, "WiFi access point objects" (güncelleme 2026-12-17): https://developers.google.com/maps/documentation/geolocation/requests-geolocation

## Kanıt dosyaları

Hepsi `/tmp/claude-1000/s/308307728502/scratchpad/v14/gps_nabiz/v13-ek-curutme/` altında:

- `is/j3_dugum.py`: J3 tablosu.
- `is/i2c.py`, `is/hat_1v8.py`: ortak hattın ve 1,8 V hattının gerilimi.
- `is/gevset.py`, `is/gevset_gps.py`, `is/gevset_gps2.py`, `is/ikisi_kucuk.py`: dizilimler; `is/karsi_ornek.py`: projenin denetleyicileriyle sınama; sonuçlar `sonuc/`.
- `is/para_yollari.py`, `is/para_kendimiz.py`, `yeniden/`: para ve pil hesaplarının yeniden koşumu.
- `img/exp12_sd.png` (J3 çevresi), `img/cip_karsilastirma.png` (iki yonga), `img/gy521_direnc.png` ("222" yazısı), `img/l86_p42-42.png` (±0,2 payı).
