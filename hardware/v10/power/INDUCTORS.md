# Üç güç bobini — montaj çizimleri ve açık doğrulamalar

Üç bobinin kesin sipariş kodları korunarak üretici çizimlerine dayanan footprint'leri eklendi. Bunlar yerleşim adaylarıdır; çalışma akımı, sıcaklık ve tam kasa uyumu ölçülmedi. Yeni devre ve footprint'ler ortak v10/electrical projesindedir; hem 10,7 mm alternatif hem güncel 9,85 mm mekanik çalışma için kullanılacaktır.

| Ref | Sipariş kodu | Değer | Azami gövde, mm | Pad ölçüsü ve merkez aralığı, mm |
|---|---|---:|---|---|
| L1 | XGL3512-102MEC | 1 µH | 3,35 × 3,65 × 1,20 | 0,81 × 3,20; 1,80 |
| L2 | XFL4012-471MEC | 0,47 µH | 4,30 × 4,30 × 1,20 | 0,98 × 3,40; 2,37 |
| L3 | DFE201612E-2R2M=P2 | 2,2 µH | 2,20 × 1,80 × 1,20 | 0,80 × 1,80; 1,60 |

[Coilcraft XGL3512 çizimi](https://www.coilcraft.com/getmedia/224873f4-ad46-4ca9-b3ca-8ee48be0a630/xgl3512.pdf) 19 Şubat 2026 revizyonudur. XGL3512-102 için 25 °C DCR üst sınırı 32,2 mΩ; endüktansın %10/%20/%30 düşme akımları 1,9/3,2/4,5 A'dır. İşaretli kısa sargı ucu footprint pin1 olarak CHG_SW'ye bağlanır. Bu yön seçimi EMI önerisini takip eder; polarite zorunluluğu değildir.

[Coilcraft XFL4012 çizimi](https://www.coilcraft.com/getmedia/2d7c4d90-1677-4c05-9569-33b6dc7153e7/xfl4012.pdf) 10 Mart 2026 revizyonudur. 471 varyantında DCR üst sınırı 15,48 mΩ, aynı düşme eşikleri 3,2/5,5/6,7 A'dır. Pin1 BB_LX1'e bağlanır; buck-boost devresinde iki uç da anahtarlanır. TPS63811 referansındaki XFL4015 ile aynı parça değildir. 1,2 mm boy seçimi korunur; tolerans ve DC bias altında etkin endüktans hâlâ değerlendirilmelidir.

[Murata J(E)TE243A-0006D-01](https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0006_PDF_INDUCTOR?lastModifiedDatetime=20250708072023) sayfa 1/5/7 gövdeyi, land pattern'i ve montaj kısıtını verir. L3'te DCR en fazla 116 mΩ, %30 endüktans düşme akımı 2,4 A, 40 °C yükselme akımı 1,8 A'dır. Gövde işaretsizdir. Düşük izolasyonlu çekirdeğin altında elektrot bağlantıları dışında bakır/via olmamalıdır. Footprint'in elektrotlar arasındaki 0,8 × 1,8 mm bölgesinde yüzey bakırı, pad, yol ve via yasak alanı vardır. İç katmanlar ve kalan elektrot çevresi son yerleşimde ayrıca incelenmeli; bu kural tüm katmanların tamamlandığı anlamına gelmez.

Footprint Fab sınırları nominal gövde yerine tolerans dahil azami gövdeyi temsil eder. Lehim kalınlığı ve montaj payı 1,2 mm gövde yüksekliğine ayrıca eklenmelidir. Kesin pasta/maske ve montaj prosesi onaylanmadı.

`scripts/hardware/v10_power_limits.py` içindeki yeni hesaplar duyarlılık örnekleridir. L1 hesabı 5,25 V giriş, 3,3 V SYS, 1,35 MHz varsayımı ve %20 tolerans + %20 bias düşüşü kullanır. Harici giriş akım sınırından çıkarılan ortalama yük, geçici akımı veya OTG modunu sınırlayan bir garanti değildir; R5 şarj ARM hâlâ DNP'dir. L3'ün katalog akımı, TPS62840'ın 1,4 A azami belirtilen anahtar akım limitinden yüksektir; gecikme taşması ve sıcaklık etkisi doğrulanmadı. Modem hattının önceki düşük endüktans ve termal uyarıları korunur.

`scripts/hardware/check_v10_inductors.py` üretici ölçü noktalarını, maksimum gövde rezervlerini, yasak alan ayarlarını ve altı pad-net bağlantısını kontrol eder. KiCad DRC, L3 yasak alanına kasıtlı eklenen deneme yolunu da reddetti; deneme yalnız geçici kartta yapıldı. Tam PCB hâlâ yönlendirilmemiştir.

İncelenen PDF kimlikleri [inductor-sources.json](inductor-sources.json), hesaplar [power-limits.json](reports/power-limits.json), bağlantı kontrolü [inductor-connectivity.json](../electrical/reports/inductor-connectivity.json) içindedir.
