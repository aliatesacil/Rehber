# Kamera iddialarını çürütme denemesi (25.12.2026)

Bu dosya K01–K42 iddialarının ikinci okumasıdır. Belgeler özgün adreslerinden yeniden alındı, çizimlere gözle bakıldı, hesaplar ayrı bir betikle yeniden yapıldı. Elde modül, konnektör ya da kart yok; hiçbir ölçüm yapılmadı.

**Sonuç:** 41 iddia doğrulandı, 1 iddia (K27) kısmen yanlış. 24 bacağın sırası, temas yüzü, gerilimler ve AF bacakları tuttu. Asıl risk iddialarda değil, aşağıdaki eksiklerde.

## 1. Kartı yanlış yaptırabilecek noktalar

1. **AFC07 konnektöründe numara tuzağı.** Parça listesi AFC07-S24FCA-00'ı (C262567) seçmiş. OZET.md tablosunda bu parça yok; kardeşi C11057 (AFC07-S24FCC-00) var ve orada "n = n" yazıyor. C262567'de üretici çizimi, KiCad ayak izi ve EasyEDA aynı şeyi söylüyor: ağız kuzeydeyken 1. ped **doğuda**, yani alttan temasta **ped n = kamera 25−n**. Parça listesindeki 25−n doğru; OZET.md'nin "Tuzak 1" maddesi de KiCad'in AFC07 ayak izi için uyarıyor. C11057'nin "n = n" satırı bu parçaya uygulanırsa 24 ucun hepsi ters bağlanır. İki parça aynı konnektör; yalnız ambalajı (C tüp, A makara) ve kütüphane numarası farklı. KiCad'in FH12-24S ayak izi de 25−n verir.
2. **RESET.** OZET.md yalnız 10k ile 2V8'e çekiyor. Veri sayfası §2.8 açılışta elle sıfırlamayı şart koşuyor (≥1 ms düşük), §2.7.2 ise DVDD oturduktan ≥6 ms sonra yüksek istiyor. Açık savaklı (open-drain) bir GPIO konmalı; en azından 10k + 100 nF (Seeed, Waveshare, Adafruit böyle). 3,3 V'a çekilmez. PWDN'in GND'de durması serbest (§2.7.2, madde 3).
3. **1,5 V regülatör.** Parça listesi iki LDO'nun CE'sini aynı GPIO'ya bağlıyor ve ısıyı OV3660'ın 64 mA'iyle hesaplamış. OV5640'ta 98/125 mA olur: 3,3 V'tan ≈176/225 mW. ME6211 SOT-23 sınırı 250 mW. Çözüm ST MB1379'da var: 1,5 V LDO'yu 2,8 V çıkışından besle, CE'sini 10k + 100 nF ile geciktir. Isı ≈127/163 mW'a iner, sıra da doğru olur (hesap).
4. **Gücü kesmek AF'yi yavaşlatır.** AF yazılımı (4077 bayt) her açılışta yeniden yüklenir. esp32-camera ve 0015 kitaplığı her baytı önce okuyup sonra yazar; 100 kHz'de ≈3,5 s sürer (hesap). 400 kHz ve çoklu bayt yazmayla ≈0,1 s olabilir (hesap; denenmedi). OmniVision da çoklu yazmayı öneriyor (uygulama notu s. 43).
5. **Mantık düzeyi payı.** DOVDD 2,8 V, ESP32 3,3 V iken kâğıttaki pay 45 mV. İki hat da ±%2 oynarsa −55 mV olur. ESP32 hattı 3,2 V yapılırsa en kötü durumda +22 mV kalır (hesap). Örnek kartlar 2,8/3,3 V ile çalışıyor; bu yalnız kâğıt payıdır.
6. **OV2640 tipi modüllerde 23 = Y1, 24 = Y0 çıkıştır.** AF dirençleri takılıyken böyle bir modül konursa çıkışlar 2,8 V'a ya da toprağa kısa olur.
7. **Görüntünün üstü.** MJY, DCX, 8225N ve OV3660 çizimlerinde görüntünün üstü kablodan uzak kenardır; Supertek'te tersidir. Uzun kenar (57,8°) kabloya diktir. Algılayıcı yalnız ayna ve çevirme yapar, 90° dönüş yapamaz. Kablonun çıkış yönü seçilmeden önce buna bakılmalı.
8. **Yükseklik iki belgede farklı.** Wiki'deki çizim 5,5 / 5,0 / makroda 5,2 mm, ürün sayfasındaki 11 sayfalık belge 5,4 / 4,9 / 5,1 mm yazıyor (aynı model, aynı sürüm). Büyük olan alınmalı: arka yüzeyden cama en az ≈6,1 mm (5,2 + 0,2 + 0,5 sünger + 0,2 pay; hesap).
9. **Kablo taşması.** Kablo dikey olana kadar konnektör ağzından ≈3,4–3,8 mm dışarı çıkar (MJY, iç yarıçap 1,5 mm; hesap). Kutu içine yazılmalı.
10. **Sabit odak durakları (K35) açık çevrimdir.** Duraklar arasında pay yok: mercek 5 µm kayarsa en kötü bulanıklık 3,3 px, 10 µm'de 4,6 px olur (hesap). Yerçekimi merceği kameranın duruşuna göre kaydırır (US 9031393 B2). Bilekte duruş hep değişir.
11. **Isı sınırı.** OV5640'ın çalışma sınırı 70 °C jonksiyon, kararlı görüntü sınırı 50 °C (Tablo 8-2). Seeed'in yazdığı 70 °C üstü değer sınırın dışında, 54 °C de kararlı görüntü bölgesinin dışındadır.
12. **ESP32-S3R8V ve R16V yongalı modüllerde GPIO47 ve GPIO48 1,8 V'tur** (veri sayfası v2.2 s. 18). Kamera HREF ve Y9'u buraya bağlı. Modül N16R8 (3,3 V) olmalı.
13. **SCCB kendi hattında kalmalı.** Kamera gücü kesilince SDA/SCL hattını aşağı çeker; ivme ölçer ya da titreşim sürücüsüyle paylaşılmaz (çıkarım). Sürücü ESP32'nin iç çekme direncini de açıyor (sccb-ng.c); kamera kapalıyken uçlar yüksek empedansa alınmalı.
14. **AGND ile DGND modülün içinde birleşik olmayabilir** (uygulama notu s. 5, not 6). "2–15 ≈0 Ω" ölçümü sağlam modülde de tutmayabilir; AF-GND hem 2'ye hem 15'e göre ölçülmeli. Kartta AGND ve DGND tek noktada birleşmeli.
15. **Üst hat akımı.** Kamera ve AF en çok ≈277 mA çeker (40 + 12 + 125 + 100). 3,3 V kaynağına bu eklenmeli.
16. **Sepet şartı.** Seeed Türkiye'nin en az 100 $ + KDV şartı 24.12.2026 TCMB kuruyla (51,5072) ≈5.151 TL + KDV = 6.181 TL eder. Bu, 15.000 TL'nin %41'i; sitenin kendi kuru bilinmiyor.

Küçük notlar:
- 1. uç MJY ve DCX'te STROBE çıkışıdır; boş kalır, toprağa bağlanmaz.
- PCLK'ye GND'ye 15–22 pF için boş 0402 yeri bırakılmalı (AI-Thinker, Waveshare 15 pF; Adafruit 22 pF).
- XIAO Sense ile gelen OV5640 sabit odaklıdır. AF'li olan ayrı satılan uzun kablolu modüldür (Seeed wiki).
- Yerel 3.3.11 kitaplığı 0x302C'ye 0xC3 (4 kat sürüş) yazıyor, 0x3031'e hiç yazmıyor. İkisi de kamera açıldıktan sonra elle yazılmalı.
- esp32-camera v2.2.0'da elle mercek konumu işlevi boş (hep −1). Duraklar yalnız doğrudan yazmaçla denenebilir.
- D6 (MSK4005) LCSC'de Schottky: 50 V, 0,5 A, 0,49 V (C345957). Seeed kartında AF 2,8 V'un biraz altında demektir.
- 8225N belgesi "0,2 m→∞" yazıyor (s. 2), ama belge kendi içinde çelişkili.

## 2. İddialar

| İddia | Sonuç | Kısa kanıt |
|---|---|---|
| K01 | doğrulandı | 15 belgenin hepsi okundu; Seeed ürün sayfasındaki 11 sayfalık belge de aynı |
| K02 | doğrulandı | MJY5OAF tablosu (iki ayrı belge) ve Seeed v1.0/v1.2 JA1 |
| K03 | doğrulandı | DCX tablosu; Adafruit, Supertek, Waveshare V1 aynı aile |
| K04 | doğrulandı | 8225N s. 1 ve 3, OV3660 çizimi, S3-EYE J4 |
| K05 | doğrulandı | Uygulama notu rev 2.13 s. 5, J1 |
| K06 | doğrulandı | Beş modül çizimi, S3-EYE kart çizimi |
| K07 | doğrulandı | S3-EYE PCB: 1. ped batıda, kafa kuzeyde, mercek yukarıda |
| K08 | doğrulandı | AFC01 ve AFC05 çizimlerinde 1. uç, ağız altta iken solda |
| K09 | doğrulandı | EasyEDA ped yerleri; iki parça yalnız ambalajda farklı |
| K10 | doğrulandı | EasyEDA pedleri; F0502-B Rev A1 "下接, H=1.0", 13,77 mm. Ped boyları farklı |
| K11 | doğrulandı | AFC05 Rev A |
| K12 | doğrulandı | 25−n hesabı |
| K13, K14 | doğrulandı | Tablo 8-3 (v2.03, v2.1; OV3660 v1.3) |
| K15, K16 | doğrulandı | Şemalar; RT9166A-28PXL ve -15PXL Waveshare'de okundu |
| K17 | doğrulandı | §2.7.2, şekil 2-4 |
| K18 | doğrulandı | §2.7; uygulama notu s. 8 (9 değil) |
| K19, K20 | doğrulandı | Tablo 8-3; 392 ve 256,2 mW |
| K21 | doğrulandı | §3.3, Tablo 3-3 |
| K22, K23 | doğrulandı | ESP32-S3 v2.2 Tablo 5-4 s. 65; OV5640 Tablo 8-3 |
| K24 | doğrulandı | Wiki çizimi; ürün sayfası belgesi 5,4 mm yazıyor (madde 8) |
| K25, K26 | doğrulandı | DCX ve OV3660 çizimleri |
| **K27** | **kısmen yanlış** | 10 kat kuralı 0,12–0,15 mm için 1,2–1,5 mm verir, 1,8 değil. 1,5 mm tabandır; JLCPCB yer varsa 2–3 kat pay istiyor |
| K28 | doğrulandı | Geometri yeniden kuruldu |
| K29, K31–K35 | doğrulandı | Ayrı betikle aynı sayılar |
| K30 | doğrulandı | Üç kaynak da okundu; hiçbiri ölçüm değil |
| K36, K38 | doğrulandı | esp32-camera v2.2.0 kaynağı; yerel kitaplık tablosu |
| K37 | doğrulandı | sdkconfig satır 3360; makine kodu 0x106 döndürüyor |
| K39 | doğrulandı | Seeed wiki; madde 11'e bak |
| K40, K41 | doğrulandı | Sayfalar 25.12.2026'da okundu |
| K42 | doğrulandı | Aramada çıkmadı; "yok" demek değil. JLCPCB arama sayfası otomatik okumada var olan parçaya da 0 gösteriyor |

## 3. Bu okumada eklenen kaynaklar

- Seeed 114993115 ürün belgesi, 11 sayfa (14.07.2023), çizim s. 3: https://files.seeedstudio.com/wiki/OV5640_for_ESP32S3_sense/OV5640_Datasheet.pdf
- AFC07-S**F**-** çizimi Rev A (16.09.2011): https://datasheet.lcsc.com/datasheet/pdf/234a2ea6fb642990c9e9d4be320879ff.pdf
- EasyEDA ped verisi: https://easyeda.com/api/products/C262567/components
- ME6211 Ver07 s. 2: https://datasheet.lcsc.com/datasheet/pdf/9d2921049f60470683cf40648b87ef79.pdf
- AF yazılımı yükleme: esp32-camera v2.2.0 `sensors/ov5640_af.c`, `sensors/ov5640.c`; `0015/ESP32-OV5640-AF`
- Mercek ve yerçekimi: https://patents.google.com/patent/US9031393B2/en
- Kur: https://www.tcmb.gov.tr/kurlar/today.xml (24.12.2026, 2026/243)
- SincereFirst: https://www.sincerefirst.com/product/ov5640-cmos-sensor-5mp-autofocus-dvp-camera-module-for-esp32-object-imaging (odak uzunluğunu 0,95 mm yazıyor; 68,7° ile uyuşmuyor, sayfa güvenilir değil)

Hesap betiği: `/tmp/claude-1000/s/308307728502/scratchpad/v14/kamera_curutme/betik/hesap.py`

## 4. Hâlâ bilinmeyen

- Gelecek modülün gerçek 23/24 kutbu, AF motor akımı ve en yakın odağı ölçülmeden bilinmez.
- MJY'nin 2,5 mm temasının seçilen konnektörde tutup tutmadığı denenmedi (AFC05, AFC07 ve F0502-B 3,0 mm istiyor).
- ST ve Waveshare konnektörlerinin temas yüzü okunmadı.
- Kart gönderilmeden önce 1:1 kâğıt maketle ve gerçek modülle uç yönü denetlenmeli.
