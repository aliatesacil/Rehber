# Bütün parçalı ortak yerleşim düzeltmesi

**Tam yerleşim hâlâ çözülemedi; 65 çakışma ve 25,820026 mm² toplam kesişim alanı korunuyor.** Bu çalışma yeni alan eklemez, hiçbir parçayı veya boşluk payını küçültmez. Hedef 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g olarak kalır.

[Bağımsız denetim](validation.json) · [Alan incelemesi](area-screen.json) · [Tüm girdilerin serbest olduğu sonuç](all-required-cp.json) · [Güncel native KiCad projesi](../speaker-metadata-corrected/rehber-pico1.kicad_pro)

## Ortak çözüm denemeleri

183 yerleşim girdisinin tamamı, bunların içindeki 128 bağımsız gerekli R/C, U1/U2 için 48'er seçenek, sekiz pin yakınlık koşulu ve üç zorunlu işlemci grubu çakışmama koşulu korundu. Çakışma ve işlevsel bağlantı grafiği 22 sorunlu gruba ayrıldı. En büyük grup 16 girdiden oluşuyor.

| Deneme | Serbest bırakılanlar | Sonuç |
|---|---|---|
| 22 grup | Çakışan grubun tüm girdileri | 22 `INFEASIBLE` |
| 22 genişletilmiş grup | Aynı grup + 0,3 mm içindeki komşular + işlevsel eşleri | 11 `INFEASIBLE`, 11 boş konum alanı |
| Tam devre, 50 s bütçe | **183 girdinin tamamı** | `UNKNOWN`; 50,84 s çözücü süresi |

İlk iki satırın sonuçları **yalnız diğer girdilerin sabitlendiği kısıtlı denemeler** için geçerlidir. Son satırda sabitlenmiş hareketli girdi yoktur; modem, kamera, mekanik boşluklar gibi tasarımın asıl sabit rezervleri korunur. `UNKNOWN` çözüm veya imkânsızlık kanıtı değildir. Hiçbir öneri kabul edilmedi, hiçbir konum değişmedi; aynı aramalar değişiklik yapmadan tekrarlanmamalı.

Yeni yöntem her serbest grubu hem diğer serbest gruplarla birlikte hem de sabit bırakılanların tamamına karşı kontrol eder. Sabit bırakılmış iki girdinin eski çakışması, serbest grubun çözümünü yapay olarak engelleyen bir kısıta dönüştürülmez; bu eski çakışmalar **tam sonuçta yine raporlanır**. Bir yerel çözüm, tüm kart sığmış gibi sunulamaz.

40 küçük örnekte 38.856 ortak konum doğrudan birim hücrelerle tarandı; sonuçlar çözücüyle eşleşti. Üç ek örnek, karşı yüzlere yerleşmenin mümkün olduğu durumu, aynı yüze zorlandığında imkânsız olan durumu ve tamamen kapalı konum alanını sınadı. Toplam **43 kontrol geçti**. Bağımsız tam-model denetimi, üç mevcut adayın aynı 183 girdiyi, aynı 65 çakışmayı, sekiz pin koşulunu ve üç işlemci koşulunu koruduğunu doğrular. Bu testler fiziksel kart doğrulaması değildir.

## Alan neden sıkışıyor?

Sabit ve yasak alanların birleşimi çıkarıldığında serbest alan ön yüzde **193,35125 mm²**, arka yüzde **890,04550 mm²**. Mevcut hareketli parça/gölge rezervlerinin toplamı sırasıyla **181,73356** ve **859,662928 mm²**; oranlar yaklaşık %94 ve %97'dir. Bunlar tekil dolu bakır alanı değil, çakışmaları hâlâ içeren **rezerv toplamlarıdır**.

Konum ve bağlantı yollarını yok sayan iyimser alan modelinde bile iki yüzün en yüksek doluluk oranı için bulunan en iyi değer yaklaşık **%96,1233** olur. Bu modelin seçenek tanığı kaydedildi ve alanları geri hesaplandı. Alan toplamının geçmesi, kutuların sığmasını veya kartın yönlendirilebilmesini kanıtlamaz. Mevcut biçimleri birkaç parça oynatarak rahatlatmak için çok az pay bulunuyor.

## İncelenen devre değişiklikleri

[Kaynaklı ön eleme](architecture-leads.json) iki olası küçültme yolunu kaydeder:

- **OV3660 → ESP32 doğrudan kamera verisi:** OV3660 belgesindeki 1,8 V çalışma koşulunda yüksek çıkış sınırı 1,62 V; ESP32-PICO'nun nominal 3,3 V giriş eşiği 2,475 V'tur. Kameranın 2,8 V çalışabilmesi, 2,9 V için garantili çıkış seviyesi ve zamanlama hesabı değildir. Sabit 1,62 V değerini gerilim oranıyla ölçekleyerek garanti üretmedim. Modül, kapalı beslemeye geri akım ve zamanlama çözülmediği için U704–U706 kaldırılmadı. [OV3660 üretici belgesi, s.154–155](https://files.seeedstudio.com/wiki/SeeedStudio-XIAO-ESP32S3/res/OV3660_datasheet.pdf), [Espressif PICO veri sayfası, s.38](https://www.espressif.com/sites/default/files/documentation/esp32-pico_series_datasheet_en.pdf).
- **BQ25188 küçük doğrusal şarj entegresi:** 1,6 × 1,1 mm nominal gövdesi ve bobinsiz yapısı araştırıldı. Ancak 3 A BAT→SYS sınırı mevcut 3,244 A tasarım senaryosunun altında; ayrıca SYS için 2 A DC ve 20 ms'den kısa darbelerde 3 A koşulları var. Yeni güç profili, ısı, NTC/uyandırma ve register uyumu doğrulanmadan BQ25628'in yerine konulamaz. Alan veya pil ömrü kazancı yazılmadı. [TI veri sayfası, s.1/5/6](https://www.ti.com/lit/ds/symlink/bq25188.pdf).

Yeni native kart, firmware veya APK üretilmedi. Güncel KiCad giriş noktası hoparlör bilgileri düzeltilmiş projedir; son arama modelinin geometrisi değişmedi. Bir sonraki çalışma farklı devre/ara bağlantı geometrisi veya daha geniş eşzamanlı yerleşim yöntemi getirmeli; başarısız aramaları tekrar başlatmak yeterli değil.

Yeniden üretim: `solve_v11_neighborhoods.py --seconds 2 --name components`; `--input components.json --seconds 3 --expand-um 300 --max-free 70 --name neighbors300`; `solve_v11_all_required.py --seconds 50`; `screen_v11_placement_area.py`; `tests/placement/neighborhood_oracle.py`; `verify_v11_neighborhoods.py`. OR-Tools ortamı gerekir. Çok iş parçacıklı süre sınırlı aramalar bit düzeyinde aynı sonucu garanti etmez; kaynak hash'leri raporlardadır.
