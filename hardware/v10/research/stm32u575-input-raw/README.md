# STM32: iki giriş sensöründen gerçek HAL üzerinden ham ölçüm adayı

Yeni hedef: `firmware/stm32u575/RehberU575InputRaw`. **133208 bayt ARM ikilisi**, ELF/HEX/BIN tutarlılığı ve 58 GPIO'nun güncel KiCad netlerine eşleşmesi doğrulandı. Önceki InputPark hedefinin 81 dosyası aynen korundu; üç dosya değişti, üç başlık eklendi. Batarya, servo, kamera ve mevcut PCB değiştirilmedi.

Bu hedef, önceki ham ölçüm bileşenini gerçek **aynı I2C1 HAL nesnesine**, mevcut `lidTransaction` bayrağına ve ana foreground döngüsüne bağlar. Yeni HAL/bus/ADC sahibi veya motor izni eklemez. **Hareket sırasında kullanılacak milimetre konum sağlayıcısı henüz bağlı değildir; mevcut sağlayıcı false, fiziksel hareket/koruma/kalibrasyon profilleri kapalı kalır.**

## Kullanım

[InputRawApi.h](../../../../firmware/stm32u575/RehberU575InputRaw/InputRawApi.h) içindeki üç foreground prototipi:

- `Rehber_InputRawRequest()`: yalnız açık istekle başlar. Açılış parkları başarılı, düğmeler bırakılmış, USB kablosu yok, kapak Disabled, kamera/READ/sağlık güç/ADC servisleri boşta, modem servisi hazır, titreşim motoru sağlıklı ve donanım sessiz olmalıdır.
- `Rehber_InputRawCancel()`: yayımlanmış veya bekleyen veriyi geçersizleştirir; sürmekteki ölçümü temizleme yoluna geçirir.
- `Rehber_InputRawTake(TmagRawPair*)`: ancak oturum grant'i bırakıldıktan sonra ve her iki örnek de 20 ms sınırındaysa ham X/Z çifti verir. Başarısızlıkta çıktı temizlenir. STOP/USB/ISR bağlamında verilmez. Veriler milimetre değildir.

Prototipler firmware'de tutulur ve ELF sembolleriyle denetlenir; READ düğmesine, Android'e veya USB komutuna bağlanmadı. Otomatik ölçüm başlamaz. Ana döngü bir `poll()` adımı çalıştırır; READ/STOP/kablo, sessiz kamera durumunun kaybı veya titreşim motoru hatası ölçümü iptal eder. `rehber_input_raw_status` debugger durum kaydı hata, sahiplik ve uyku ACK maskelerini içerir.

## Sahiplik ve hata temizleme

Ham oturumun grant'i varken kamera register erişimi, genel IOX register erişimi, sağlık hareket bus'ı, eski giriş-park erişimi ve yeni kapak transport grant'i reddedilir. Ham read/write yalnız iki sensör adresine ve sürücünün sabit komutlarına açıktır. HAL timeout aktarım başına 2 ms; ISR/PRIMASK/BASEPRI/FAULTMASK, bus READY/BUSY, sessiz servo ve diğer transaction bayrakları erişim öncesi/sonrası denetlenir. Okuma geçici yedi bayt tamponuna yapılır; hata veya grant/koşul kaybında çağıranın çıktısı değişmez. Başka bir aktarım sırasında grant bırakılamaz.

Uyuyan sensöre ilk erişimin NACK döndürüp cihazı uyandırabildiği ihtiyatlı cihaz modelinde, ölçüm başlamadan iptal edilen uyku yazması tek başına yeterli değildir. Çekirdeğin uyku ACK maskesi eksikse dış oturum her sensöre bir uyanma erişimi, en az 1 ms bekleme ve ayrı uyku yazması uygular. Bu ek onarımın toplam proje bütçesi 50 ms'dir; en çok bir IO aktarımı/poll yapılır. Ölçüm yeniden denenmez, başarısız veri yeniden geçerli sayılmaz. İlk cihazdaki NACK ikinci denemeyi atlatmaz. Bus açılmazsa maskeler denenemeyen/ACK alınamayan sensörü gösterir. Onarımda tekrar iptal bütçeyi uzatmaz. Grant bırakılamıyorsa oturum busy kalır ve veri verilmez.

**ACK kalıcı uyku veya ölçülmüş düşük akım değildir.** Hatalı/missing cihazda veya erişilemeyen bus'ta sensörün uyuduğu garanti edilmez. Gerçek kimlik/adres/reset/uyku/akım davranışı fiziksel olarak doğrulanmalıdır.

## Doğrulama ve sınırlar

```sh
python3 scripts/tests/test_u575_input_raw.py
python3 scripts/firmware/build_u575_input_raw.py
python3 scripts/hardware/check_u575_input_raw_native.py
```

- 23 yeni ortak transport/oturum grubu; gerçek transport CPP + adaptör + oturum + ham sürücü çalıştırılır. Karşılıklı izin reddi, reentrant çağrı, hata çıktısının korunması, kısmi çift, iptal/onarım, tek cihaz NACK, onarım bus timeout ve grant bırakılamaması kapsanır.
- Önceki 163 ham sürücü senaryosu ve 18 eski transport grubu yeni hedefle geçti. ASan/UBSan açık; HAL/cihaz/saat/donanım etkileri taklittir. 8388608 yazma izni kombinasyonu ayrı sayılır; fiziksel senaryo sayısı değildir.
- Gerçek `main.cpp` host üzerinde yürütülmedi. Kaynak arayüz/çağrı sırası incelendi; ARM'de request/cancel/take sembolleri ve main→oturum poll çağrısı doğrulandı. Bu, bütün runtime etkileşimlerini kanıtlamaz.
- Tam firmware gerçek Cortex-M33 hard-float hedefi için derlendi; flaşa yazılmadı. SDK/toolchain pakete dahil değil. Host testleri kaynak ve stub'larla tekrar çalıştırılabilir; paket kopyasındaki manifest kaldırılmalıdır, asıl dondurulmuş klasör değiştirilmemelidir.

Standart CRC kapalı format kullanılır; veri yolu bit hatası koruması veya alternatif çerçeve kurtarma yoktur. Sürekli hareket örneklemesi ve yeterli tazelik hızı, milimetre kalibrasyonu, gerçek motor/çelik manyetik alanları, kuvvet/sıkışma güvenliği, enerjisiz tutma, tam 358 parça sığması, kütle, pil süresi ve sağlık ölçümü açık kalır.
