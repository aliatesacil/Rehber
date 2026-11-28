# Fiziksel READ/STOP ile kapak ve kamera kontrolü

Yeni **RehberU575LidReadControl** hedefi, dondurulmuş LidCapture hedefinden ayrı bir kopyadır. **117.380 bayt ARM flash**, 2.072 bayt veri + 8 bayt yapıcı tablosu, 10.832 bayt sıfırlanan BSS; aynı 512 KiB görüntü SRAM3 ve 576 bayt sonlu DMA tanımı korunur. Firmware fiziksel cihaza yüklenmedi.

## Kullanıcı davranışı

**Doğrulanmış motor/Hall/ADC/koruma/kavrama ve kamera/warmup profilleri olmadan kapak hareketi ve çekim başlamaz.** Başlangıçta bu profiller kapalıdır. Profil bayraklarını testte `true` yapmak fiziksel doğrulama değildir.

| Durum ve hareket | Yazılım davranışı |
|---|---|
| Boşta kısa READ basıp bırakma | Kapağı kontrollü 30° nişan konumuna götürür; hazır olduğunda iki kısa sol titreşim verir. |
| Nişan sırasında kısa READ basıp bırakma | Güncel güçsüz konum onayıyla warmup ve son kare çekimini başlatır. |
| Nişan sırasında READ'i ≥3 saniye tutup bırakma | Açıyı 30° → 45° → 0° → 15° → 30° döngüsünde değiştirir. Hareket bırakma sonrası başlar; **0° kapanma açık bir kullanıcı komutudur**. |
| Boşta READ'i ≥3 saniye tutma | Önceden yüklenmiş rota varsa mevcut navigasyon isteğini başlatır; kapak hareketi başlatmaz. |
| STOP / USB kablosu | Kapak hareketini durdurur, çekimi iptal eder; otomatik kapanma yoktur. |

Kısa basış kabul aralığı 30–1.500 ms; düğme debounce 20 ms. Nişan açısı değiştirme için 3–10 saniyelik basış **bırakılınca** kabul edilir; ara süreler ve aşırı uzun basış tüketilir. Açılışta basılı düğme, hareket/çekim/geri bildirim sırasında yapılmış basış veya USB/STOP sonrası elde kalmış basış komuta dönüşmez. Yeni, kararlı bırakma gerekir; komut kuyruğu yoktur.

İki kısa sol titreşim **nişan hazır**; üç kısa sağ titreşim **reddedildi/hata**; dört dönüşümlü titreşim **görüntü çekildi** anlamına gelir. Son sinyal OCR veya sesin tamamlandığı anlamına gelmez. Mevcut uygulamanın **aynı tek HapticCues motor sahibi** kullanılır; ikinci titreşim motor sürücüsü eklenmedi. Geri bildirim motoru/haptic durumunda hata varsa READ hareketi engellenir. Sinyaller gerçek bilekte ölçülmedi.

Nişan bekleme süresi ve tüketiciye verilmemiş görüntü süresi 30 saniyedir. Süre dolunca hareket/capture temizlenir, kapak kendi kendine kapanmaz. Kapağın önceki bağımsız Ready süresi de 30 saniyedir. İzin yaşlanır veya konum kayarsa çekim reddedilir.

## Tek düğme sahibi ve navigasyon

Üretim hedefinin `main.cpp` döngüsü READ'i yeni `LidReadControl` sahibine verir. Mevcut NrfHostApplication'ın eski kısa-basış GPS tanılama sahibi bu hedefte `externalReadOwner=true` ile engellenir; iki aktif düğme yorumlayıcısı yoktur. Boşta uzun basış, açık `requestNavigation()` çağrısıyla mevcut rota/nRF/GNSS/titreşim koduna gider. Kalıcı rota/USB/servis kaynakları korunur.

Fiziksel kısa READ artık yalnız GPS tanılaması değildir; kapak nişan/çekim akışına bağlanmıştır. Servis/probe, manuel hareket/çekim ve rota kaydetme, yeni READ işlemi sırasında engellenir. Manuel servis yürürken boşta READ onu kesmez; STOP ve kablo global iptali korunur. USB hâlâ rota/servis bağlantısıdır; Android'den USB üzerinden motor hareketi eklenmedi.

## Görüntü tüketicisi ve iptal

`LidReadApi.h`: `Rehber_ReadBorrowImage`, `Rehber_ReadImageCancelled(ticket)`, `Rehber_ReadFinishImage(ticket)`, `Rehber_ReadBusy`. Tek foreground tüketici, yalnız final JPEG ve ters kamera kapatma sonrası yayımlanmış görünümü ödünç alır. Yanlış/eski bilet, ikinci tüketici veya iptal edilmiş yeni ödünç alma reddedilir. Tüketici pointer'ı kullanmayı **FinishImage çağrısından önce** bırakmalıdır.

STOP/kablo/scheduler hatasında servo kesilir ve işlem iptal işaretlenir; **ödünç görüntünün belleği tüketici bırakana kadar boşaltılmaz/yeniden kullanılmaz**. Ana döngü, borrowed görünüm varken capture iptalini erteler; kamera zaten güçsüz ve DMA sakindir. Canlı STOP/kablo kontrolü, iptal getter'ında da vardır. Tüketici iade ettiğinde mevcut capture biletini bırakır ve sensör/kapak durumu temizlenir; otomatik hareket yoktur.

Ödünç frame sırasında tüketicinin modem gibi diğer hizmetleri kullanması belleği erken serbest bırakmaz. Ancak burada **gerçek Nordic upload/OCR/audio veya Android tüketicisi bağlanmadı**. Bu, tek foreground çağırıcı sözleşmesidir; ISR/eşzamanlı/debugger müdahalesi desteklenmez. Eski manuel görüntü servisleri READ işlemi sırasında kullanılmaz; düşük seviye DMA/data/release API'leri bu sahibi atlamamalıdır.

Basılı STOP'un `LidMotion::Stopping` zamanını tekrar tekrar başlatma hatası düzeltildi. Kapanış idempotenttir; post-rail sakinlik kanıtı 500 ms içinde gelmezse eski kilit koruma durumu uygulanır. RUN/REG/PWM kesme ve kamera güç sıralaması korunur.

## Kanıt

- **48 yeni kontrol senaryosu / 279 denetim**: boot basılı READ, debounce/süre aralıkları, hazır/çekim/manuel açı/navigasyon ayrımı, STOP/kablo/servis-gecikmesi, kuyruğa dönüşmeyen basışlar, görüntü ödünç/iade/yanlış bilet/erken serbest bırakmama. IO etkileri taklit.
- **812 hareket senaryosu / 501.890 denetim**: 811 önceki senaryo yeni başlıkla tekrarlandı; basılı STOP ve sıkışmış post-rail kapanış zaman aşımı eklendi. 766 IO hata noktası korunur.
- **33 gerçek uygulama senaryosu / 18.926 denetim**: 27 önceki kalıcı rota/gesture/GNSS/IOX senaryosu + 6 yeni tek haptic/harici READ sahibi testi. Motor/HAL/seri eş etkileri taklit.
- **1.426 capture/consumer senaryosu / 680.564 denetim**: 1.423 önceki config/power/DMA/JPEG/owner senaryosu + 3 yeni READ tüketici entegrasyonu. Gerçek sonlu DMA state machine belleğinde sentetik JPEG, STOP/kablo/50 ms gecikme boyunca korunur; matching-ticket finish sonrası bırakılır. Hareket/konum/haptic/C donanım kancaları taklit.

Toplam **2.319 çalıştırılmış senaryo**; bunların 58'i yeni, 2.261'i değiştirilmiş hedefte tekrar çalıştırılan senaryolardır. ASan/UBSan açık, ptrace nedeniyle LSan kapalı. Gerçek `main.cpp` ve native DMA donanım sürücüsü host testinde çalıştırılmadı; SDK ile ARM derlendi, görüntü gate çağrıları ve READ tüketici API sembolleri denetlendi. Gövde üzerindeki fiziksel düğme, titreşim, servo veya sensör denenmedi.

ELF/HEX/BIN, vektör/flash/SRAM sınırları, 51 GPIO + donanım NRST, aynı tek I²C1/ADC1 ve interrupt dışında heartbeat kontrolü geçti. Önceki hedefin dört dosyası değişti: `main.cpp`, `NrfHostApplication.h`, `LidMotion.h`, `STM32U575.ld`; iki başlık eklendi. Diğer eski hedef dosyaları byte olarak korunur.

## Tamamlanma sınırı

Servo tamamen gövdede ve kapalı 47 × 41 × 9,85 mm / ≤60 g hedefi sürer. [Son mekanik çalışma](../../../../mechanical/v13-servo-hinge/README.md) 56,1 g yalnız bütçe, yaklaşık 0,051350 g ek nominal kütle ve koşullu montaj gösterir. Native **310 parça / eski ERC 0 / DRC 307 / 783 tamamlanmamış grafik kenarı** değişmedi. Eski BAT/servo hacim çakışması ve sabit PCB alan eksikliği çözülmedi; batarya konumu tercihi beklenir.

Gerçek guard/kavrama/FPC/körük/çatı/pim/servo PWM/current/magnet/clock/rail ölçümü, dayanıklılık, fiziksel sıkışma güvenliği, toplam tartım ve pil süresi yoktur. OCR/ağ/ses/Android portu açık. Bu hedef tamamlanmış cihaz değildir; doğrulanmış profil/numune olmadan kullanıma hazır sayılmaz.

Kaynak `firmware/stm32u575/RehberU575LidReadControl`, ARM `release/firmware/stm32u575-lid-read-control`; kanıtlar `read-test-check.json`, `native-check.json`, `target-build-check.json`, `validation.json` içindedir. Dondurulduktan sonra bu dizine yazan build/test/check scriptlerini yeniden çalıştırmayın; yeni hedef dizinine ilerleyin.
