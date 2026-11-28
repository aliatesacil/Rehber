# LTE dönüştürücüsü kaldırılabilir mi?

**Şimdiki devrede hayır.** 47 × 41 × 9,85 mm hedefinde alan kazanmak için U2/L2 grubunu kaldırma seçeneği incelendi; mevcut devreye uygulanmadı. [Sayısal rapor](report.json) ve [kaynaklı girdiler](inputs.json) yeniden üretilebilir: `python3 scripts/hardware/check_v11_direct_battery.py`.

Mevcut pil adayı 4,35 V'a ulaşırken EG800Q beslemesi 3,3–4,3 V aralığında kalmalı ve kaynak en az 2 A sağlayabilmeli. Düşük yükte anahtar üzerinde yeterli gerilim düşümü oluşacağı varsayılamaz. Modem tarafındaki etkin bypass kapasitesi de korunmalıdır. [Quectel, V1.1, s.27](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf)

## İki farklı bağlantı

| Yol | Sonuç |
|---|---|
| Şimdiki: BQ25628 SYS → TPS63811 → TPS22992 → LTE | Değiştirilmedi; yerleşim, endüktör ve gerçek güç doğrulaması hâlâ açık. |
| Olası: korumalı 4,2 V pil/BAT → TPS22992 → LTE | Nitelikli pil, gerilim koruması ve şarj/yük etkileşimi çözülmeden değişim yapılamaz. |
| Olası: BQ25628 SYS → TPS22992 → LTE | SYS'in en kötü durum üst gerilimi kanıtlanmadı. Tipik değer yeterli değil. |

4,2 V şarj ayarı, BQ25628'in −10…85 °C'deki ±%0,4 doğruluğuyla statik olarak 4,2168 V üst değer verir. Bu hesap ani yükselmeleri kapsamaz. Şarj kapalıyken belirtilen SYS–BAT farkı **tipik 50 mV**; aynı satırda garantili üst sınır verilmez. Tipik farkı ekleyerek bulunan 4,2668 V, uyumluluk kanıtı değildir. [TI veri sayfası, Rev C, s.9](https://www.ti.com/lit/ds/symlink/bq25628.pdf)

BAT ucuna eklenen modem yükü, hücreyle birlikte şarj entegresinin BAT akım yolunu kullanır. Dolayısıyla ölçülen/denetlenen akım hücre akımından ayrışır; şarj sonlandırma ve aynı anda çalışma yeniden ele alınmalıdır. Ayrıca bu bağlantı SYS BATFET'inin kapatma işlevini dolaşır. Bunlar mevcut bağlantıdan çıkarılan devre sonuçlarıdır; fiziksel test sonucu değildir. TI ek yüklerin SYS'e bağlanmasını önerir. [TI uygulama desteği](https://e2e.ti.com/support/power-management-group/power-management/f/power-management-forum/1243321/bq25628-inquiry-regarding-bq25628-ic-configuration)

## Pil taraması

Mevcut kaba pil hacmi 19 × 28 × 7,1 mm. Aşağıdaki pozitif toleranslı **hücre** boyutları koruma kartı, NTC, flex, yapıştırıcı ve şişme payını doğrulamaz. Aynı kodla iki kapasite verilmesi çözümlenmedi; yüksek olan kapasite seçilerek sorun kapatılmadı. Üretici kataloğu tam şarj gerilimini bu satırlarda doğrulamıyor. [Padre katalog tablosu](https://www.pdbattery.com/high-rate-rc-lipo-battery-cell-list.html)

| Katalog satırı / kod | Kapasite | Toleranslı en × boy × kalınlık | Katalog akımı | Kaba hacim |
|---|---:|---:|---:|---|
| 16 / PD551522H20 | 100 mAh | 15,5 × 22,5 × 5,7 mm | 2 A | Hücre sığıyor; akım bütçesi yetersiz |
| 35 / PD651723H15 | 150 mAh | 17,5 × 23,5 × 6,7 mm | 2,25 A | Hücre sığıyor; akım bütçesi yetersiz |
| 54 / aynı kod | 180 mAh | 17,5 × 23,5 × 6,7 mm | 2,7 A | Yalnız katalog akımı geçiyor; kod çelişkili |
| 58 / PD602025H15 | 195 mAh | 20,5 × 25,5 × 6,2 mm | 2,925 A | En fazla; sığmıyor |
| 74 / aynı kod | 220 mAh | 20,5 × 25,5 × 6,2 mm | 3,3 A | En fazla; sığmıyor |

Tarama, 2 A modem ve mevcut rapordan korunan **varsayımsal** 1,5 W diğer pil yükü ile 3,3 V'ta toplam 2,455 A kullanır. 180 mAh satırının akım payı yalnız 0,245 A; C oranı gerilim düşümünü, soğukta davranışı veya ısınmayı kanıtlamaz. Bu liste bütün pazarın tarandığı anlamına gelmez.

## Gerilim düşümü ve alan hesabı

Örnek DC hesabı: ortak hücre/koruma/flex direncinden toplam akım, LTE dalındaki anahtar ve izlerden 2 A geçer. Anahtar için 15 mΩ, diğer dal için 25 mΩ, geçici olay/ölçüm için 50 mV pay kullanıldı. TPS22992'nin 15 mΩ üst değeri 3,3 V VIN/VBIAS ve −40…125 °C koşuluna aittir; bütün pil gerilimleri için doğrulanmış sınır olarak kullanılmadı. Şimdiki TPS22992RXPR, kısa devre sınırlamalı S çeşidi değildir. [TI veri sayfası, Rev A, s.7](https://www.ti.com/lit/ds/symlink/tps22992.pdf)

| Varsayımsal ortak direnç | Modem pinine kadar DC düşüm | Bu senaryodaki asgari yüksüz hücre gerilimi |
|---:|---:|---:|
| 50 mΩ | 0,203 V | 3,553 V |
| 100 mΩ | 0,325 V | 3,675 V |
| 200 mΩ | 0,571 V | 3,921 V |

Bu değerler yazılıma yüklenmiş eşik değildir. Kondansatörlerin dinamik davranışı, hücre deşarj eğrisi ve gerçek dirençler ölçülmediği için kullanılabilir enerji veya çalışma saati verilmedi. Dönüştürücü kaybının kalkmasıyla düşük gerilimde kullanılamayan enerji birlikte değerlendirilmelidir.

183 girdili yerleşim modelinde U2, L2 ve beş kondansatörün toplam rezervi **49,114896 mm²**; yalnız U2 ve L2 **29,036836 mm²**. İlk sayı, bütün grubun silinmesi halinde teorik üst sınırdır. Bazı kondansatörler korunabilir veya yenileri gerekebilir; eklenecek koruma/kontrol devresi de alan ister. **Net kazanç hesaplanmadı ve parça silerek geçerli yerleşim ilan edilmedi.**

Mevcut yazılım 0x75 adresindeki TPS63811'i programlayıp denetliyor ve 3,95 V üstünde hata veriyor. Doğrudan pil profili, sabit 3,8 V denetiminin yerine uygun gerilim/şarj denetimi ve eşleşen kart kimliği gerektirir. PCB, firmware ve APK değiştirilmedi.

Sonraki güç alanı araştırmasında dönüştürücüyü koruyup daha küçük L2 seçmek ayrıca değerlendirilebilir. Henüz incelenmemiş üretici adayı Murata DFE201612E-R47M=P2'dir; yalnız isim benzerliği veya dağıtıcı akım değeriyle mevcut parçanın yerine konulmamalıdır. Etkin endüktans, anahtar tepe akımı, sıcaklık, gövde/land ve montaj yüksekliği birlikte doğrulanmalıdır.
