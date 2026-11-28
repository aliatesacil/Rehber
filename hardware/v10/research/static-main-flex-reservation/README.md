# Ana gövdede sabit esnek bağlantı rezervi — 30 Ekim 2026

Üst ana kart ile alt kart bölgesi arasına sabit bir FPC için geometrik güzergâh bulundu. **Bu bir elektriksel bağlantı, tamamlanmış kart ayrımı veya üretim onayı değildir.** Batarya, servo ve kapalı kamera ana gövdede; dış hedef 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g olarak korunur.

![Rezerv modeli](preview/static-flex-reservation.png)

## Gerçek karttan çıkarılan sınır

Değişmeyen v49 ana kartın 284 referansı okundu. Mevcut merkez konumlarına göre alt bölgede 27 referans var; bunların kartın geri kalanına uzanan **26 ayrı neti** bulunuyor. [partition-inventory.json](partition-inventory.json), kaynak pad UUID'lerini ve her netin iki taraftaki pinlerini saklar. Merkeze göre bu ilk ayrım işlevsel olarak benimsenmiş değildir. Örneğin MCU kapasitörü/BOOT direnci ve ses seri direncinin yeri işlevsel kümeye göre yeniden ele alınmalıdır. Hiçbir parça kopyalanmış veya taşınmış sayılmıyor.

Bu 26 net: ADC_SYS, AUDIO_LRCLK, BAT_NTC, BB_EN, BUTTON_READ_CONTACT, BUTTON_STOP, CHARGE_5V, CHG_ARM_DRAIN, CHG_CE_N, CHG_INT, CHG_QON, GND, I2S_LRCLK, MCU_3V3, MCU_BOOT0, MOTOR_3V0, MOTOR_L_RETURN, MOTOR_R_GATE, MOTOR_R_RETURN, PRE_3V8, PWR_SCL, PWR_SDA, SPK_N, SPK_P, SYS, TS_BIAS.

## Güzergâh ve batarya

Önceki rijit köprü kasa/menteşe desteğiyle kesişiyordu. Yeni rezerv batarya yanından dik bir şerit olarak geçer; iki bağımsız uç kanadı kartların alt yüzlerine açılır. Desteğe kanal açılmadı.

- FPC rezerv kalınlığı 0,10 mm, dik şerit genişliği 5 mm, nötr büküm yarıçapı 1 mm.
- Batarya ve alt tepsisi yalnız bu CAD adayında X'te −0,35 mm, Y'de +0,20 mm ötelenir. Hücre başlangıcı [1,55; 3,10; 1,81] mm, boyutu 19 × 28 × 7,1 mm; ana gövdede kalır.
- Hücre sağ sınırı X=20,55 mm; dik FPC rezervi X=20,75…20,85 mm. Aradaki nominal pay 0,20 mm. Hücre/üretim toleransı ve şişme için doğrulanmış pay değildir.
- FPC kanatlarının Z rezervi 1,75…1,85 mm. Yeni kartlar ve gerçek pad/montaj düzlemleri henüz türetilmedi.
- İnce CAD yüzeylerinde sayısal kopmayı önlemek için teğet birleşimlerde 0,01 mm bindirme kullanıldı; üretim toleransı veya fiziksel yapıştırıcı kalınlığı değildir.

İlk denemede şerit kasa duvarına yalnız yüzeyden temas etti; kapalı/uygun katı sayılmadı. Sonraki yalnız sola öteleme hücrenin köşesini kasayla 0,014906 mm³ örtüştürdü; [attempts/left-only-cell-overlap](attempts/left-only-cell-overlap) altında reddedilmiş deneme saklanır. +0,20 mm Y düzeltmesinden sonra mevcut yedi CAD sorgusu boş çıktı.

## Kapsamlı fakat yerel doğrulama

[screen-check.json](screen-check.json) şunları kapsar:

1. FPC–kasa, FPC–servo/batarya/sağlık kartı, FPC–kavrama/Hall, FPC–birleşik kart/tutucu.
2. Ötelenmiş batarya/tepsi–kasa, –sağlık kartı, –servo. Yedi sorguda kesişim yok.
3. Kaynak 68 kamera rezervinin 0…45° hareketi; beş dıştan çevreleyen FPC kutusuyla 15.300 sürekli aralık kontrolü. Endpoint YZ zarfı analitik köşe yayı sapması +1 nm ile genişletildi. En küçük hesaplanan garantili pay **1,049809 mm**.

[STL](static-flex-reservation.stl) güncel SCAD'den yeniden üretildi; ağ kapalı ve tek bağlı bileşen. Hacmi 18,308523 mm³. Bu katı rezervin hacmidir; gerçek bakır/PI/coverlay katmanları veya gerçek kütle değildir. [render-check.json](render-check.json) CAD, STL ve kaynak hash'lerini saklar.

## Tamamlanması gereken elektrik/montaj işleri

FPC kanatları, değişmeyen B yüzünde **16 footprint courtyard alanıyla örtüşüyor**: üstte U101, R403, C1107; altta M501, C501, C10, C8, L2, R2, C502, C12, U2, U501, J1, R3, R203. Bu bir XY yerleşim çatışması taramasıdır; gerçek gövde temasına ilişkin ölçüm değildir. Şimdiki parça konumları korunarak uygulanmış bağlantı iddia edilmiyor.

İşlevsel üst/alt kart ayrımı, bu parçaların yerleşimi, gerçek FPC uçları/padleri ve 26 netin gerekli olanlarının aktarımı açık. FPC katman yapısı, 1 mm bükümde gerinim, iz/via genişlikleri, akım/ısı, sinyal bütünlüğü, yalıtım ve montaj/tutma henüz doğrulanmadı. Bu 5 mm şeridin mevcut bütün güç/sinyal gereksinimlerini taşıdığı iddia edilmiyor. Alt/üst kartın malzemesi ve 0,6 mm kalınlığın yüzey-datum toleransları ayrıca birlikte çözülmeli; önceki muhafazakâr kalınlık kontrolü tam sığma kanıtı değildir.

Kaynak v49 KiCad, sağlık sensörleri, kasa ve menteşe desteği değiştirilmedi. Güvenli sıkışma kuvveti, servo/kavrama ömrü, ergonomi, toplam ağırlık/denge, pil ömrü ve gerçek sensör/bağlantı işlevleri fiziksel olarak doğrulanmadı.

Tekrar çalıştırma:

```sh
/tmp/rehber-python scripts/hardware/screen_static_main_flex_v52.py
/tmp/rehber-python scripts/hardware/render_static_main_flex_v52.py
```

CAD: [static_main_flex.scad](../../../../mechanical/v48-static-main-flex-reservation/static_main_flex.scad). Goal aktif; ürün tamamlanmadı.
