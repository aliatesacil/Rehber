# Mutlak giriş konumu için kalibrasyon tablosu bileşeni

[SliderCalibration.h](../../../../firmware/sensors/SliderCalibration.h), iki TMAG3001A1 ham X/Z örneğini, **ileride fiziksel ölçümlerle oluşturulacak bir tablo** üzerinden 0–9 mm giriş konumuna çevirecek matematik katmanıdır. Üretim kalibrasyon tablosu yoktur; güncel STM32 hedefi ve false dönen gerçek konum sağlayıcısı değiştirilmedi. Hareket etkinleştirilmedi.

## İşleyiş

Her cihaz için iki eksenli affine dönüşüm ve offset uygulanır. Düzeltilmiş alanların farkından `atan2(ΔX, ΔZ)` hesaplanır. Açı, tablonun sabit aralık orta noktasına göre tek dala alınır; önceki ölçüme, PWM komutuna, zamanla tahmin edilen konuma veya temporal unwrap'a bağlı değildir. Bu, kavrama kayması sonrası ilk bağımsız örneğin eski konuma göre yanlış açılmasını önlemeyi amaçlar.

3–129 düğümlü, pozisyonu kesin artan 0–9 mm tablo; açıda kesin artış veya kesin azalış kabul edilir. Düğüm aralığı toplamı 0,1 ile `2π−0,05` rad arasında olmalıdır. Binary search ve doğrusal interpolasyon kullanılır; aralık dışı açıya konum verilmez, clamp/ekstrapolasyon yapılmaz. Düğümlerdeki kabul edilebilir diferansiyel alan genliği alt/üst sınırları da interpolasyonla denetlenir. Yapılandırma iç kopyaya alınır; çağıranın tablo belleğini değiştirmesi etkin tabloyu değiştirmez. Başarısız yeniden yapılandırma eski profili kapatır.

Boş/eksik tablo; NaN/sonsuzluk, tekil/aşırı affine değerler, bozuk adres sırası (0x34/0x37), acquisition revision veya mekanizma kimliği uyuşmazlığı reddedilir. Ham çiftin `valid` işareti, iki örneğin ayrı ayrı en çok 20 ms yaşı, doğru sıra ve en çok 5 ms tetikleme farkı, sayaç 0–7, ham kanal mutlak değeri <30000 ve diferansiyel genlik denetlenir. Çıktı zamanı daha erken olan ilk tetikleme zamanıdır; gerçek ölçüm anını daha yeni göstermez. Her reddetmede çıktı temizlenir.

## Kalifikasyon sınırı

`physicalVerified` varsayılan false'tur. Sıfır olmayan kalibrasyon/mekanizma kimliği, doğru kayıt biçimi ve `(0; 0,01] mm` beyan edilmiş en büyük hata istenir. **Bunlar çağıranın beyanlarıdır; yazılım fiziksel doğruluğu kanıtlamaz.** 0,01 mm hata bütçesi, genlik sınırları, affine katsayı sınırları, açı alanı ve ham 30000 sayım sınırı proje seçimleridir; üretici veya insan güvenliği sınırları değildir. Çıktıdaki `errorBoundMm` bu beyanı taşır, bağımsız ölçülmüş garanti değildir.

Fiziksel tablo; gerçek servo/çelik/menteşe/mıknatıs ve paket yönleriyle, doğru sensör sırasıyla, bağımsız ölçülmüş PWM 0/9 mm referanslarıyla oluşturulmalı ve ayrı ölçüm verileriyle doğrulanmalıdır. Offset, gain, sıcaklık, çevresel manyetik alan, gürültü, aşınma, hareket hızı ve sensörler arası zaman farkı hata bütçesinde bulunmalıdır. Sensör sırası metadata ile denetlenir; kendisine yanlış sırada sunulan isimsiz ham değerlerin kaynağını bu bileşen teşhis edemez. Gerçek sürücünün 0x34/0x37 sırası korunmalıdır.

Canlı sıcaklık/çevre ölçümü bu API'ye bağlı değildir; çalışma koşullarının kalibrasyon zarfında kaldığını çağıran sistem ayrıca sağlamalıdır. Genlik kontrolü bütün alan bozunumlarını yakalamaz. `atan2` ve interpolasyon tek başına sıkışma güvenliği veya gerçek kalibrasyon kanıtı değildir. Güvenlik açısından tamamlanmış konum sağlayıcısı olarak kullanılmamalıdır.

## Doğrulama

`python3 scripts/tests/test_slider_calibration.py`

**2119 sentetik senaryo**, ASan/UBSan: 2002 karışık sıralı konum örneği; iki monoton yön, sabit dalda ±2π kayması, 3/129 düğüm sınırları, uç örnekler, yapılandırma hataları, kimlik/adres/biçim, NaN/sonsuzluk, bozuk genlik, geçersiz ham çift, zaman taşması/yaş/skew, işaretli alan ve bilinen eksen dönüşümü. Sentetik doğruluk örneklerinin testi <0,001 mm interpolasyon farkı ister; bu gerçek cihaz hata sınırı değildir. Testteki `physicalVerified=true` profilleri yalnız matematik test fixture'larıdır; ürün tablosu değildir.

Aynı kaynak Cortex-M33 için **1768 bayt `.text` nesnesi** olarak derlendi. Bu nesne son firmware'e bağlanmadı; `atan2/hypot/remainder` için son linkte libm gerekir. Heap tahsis bağımlılığı yok; tablo RAM kopyası gerekir. Tam firmware büyüklüğü veya toplam stack tüketimi bu nesne büyüklüğünden çıkarılamaz.

Tam 358 parça yerleşimi, fiziksel koruma/kuvvet/dayanıklılık, toplam kütle, pil ömrü, ergonomi ve sağlık ölçümü açık kalır.
