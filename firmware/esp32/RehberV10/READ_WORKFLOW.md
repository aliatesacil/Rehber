# Fiziksel READ ile kamera ve hücresel okuma

Önceden yapılandırılmış cihazda READ düğmesine kısa basıp bırakmak, GPS UTC edinimi veya yakın tarihli oturum saatini kullanma → yerel hazır açıklaması → yeni READ basışını bekleme → GPS kapalıyken kameradan yeni JPEG çekme → kamerayı kapatma → modemi açma → AT/SIM/şebeke/PDP → CA dosyası denetimi/kurulumu → UTC modem saati → TLS ile OCR gönderimi → seslendirme → modem kapanışı sırasını başlatır. Fotoğraf ilk basışla otomatik çekilmez: hazır açıklaması tamamen bittikten sonra kamera yazıya yöneltilir ve READ yeniden basılıp bırakılır. `ReadSession.h` ve sketch içindeki `BoardReadSession` bu sırayı yürütür. USB veya Android komutu gerekmez; ancak [APN, hizmet, token, CA ve GPS saati ön koşulları](CELLULAR_OCR.md) geçerlidir. Paylaşım binary'sindeki boş ayarlar yüzünden varsayılan sürüm fotoğraf çekme/ağ oturumu başlatmayı reddeder. Gerçek cihaz üzerinde uçtan uca kullanım henüz denenmedi.

## Düğme ve geri bildirim

READ 20 ms kararlı örneklerle filtrelenir; kabul edilen kısa basış 30–1.500 ms'dir. İşlem düğme bırakılınca başlar. Açılışta basılı kalan READ, sekme, STOP ile birlikte basış veya saat edinimi, ses veya çekim/aktarım sırasında basış kuyruk oluşturmaz. Yeniden denemek için önce düğme bırakılmalı ve yeni kısa basış yapılmalıdır. Otomatik fotoğraf/ücretli veri tekrarı yoktur.

Boşta ve uygun kaynaklarla READ’e en az 3 saniye basmak kalıcı rotayı başlatır. Başlangıçta iki kısa sol titreşim yalnız isteğin kabulünü bildirir; GPS/yön hazır bilgisi değildir. Başlatma bir kez tüketilir ve bırakınca OCR oluşmaz. Okuma oturumu, çekim onayı bekleme, ses, servis ve STOP sırasında uzun basış rota başlatmaz. [Android aktarımı ve 3.433 host senaryosu](../../../hardware/v10/research/android-usb-route/README.md).

Kabulde sol motor iki 50 ms darbe, hatada sağ motor üç 80 ms darbe verir; darbeler arasında 100 ms boşluk bulunur. STOP bütün titreşimi keser. Tek seferde yalnız bir motor sürülür. Bunlar prototip işaretleridir; motorun 50 ms darbeye tepkisi ve görme engelli kullanıcı tarafından ayırt edilebilirlik henüz ölçülmedi. [Türkçe sesli hata açıklamaları](READ_VOICE.md) dokuz hata kaydıyla eklendi. Bildirim kamera/modem temizliği bittikten ve titreşim tamamlandıktan sonra çalar; STOP konuşmayı da keser. Onuncu kayıt “Hazır. Kamerayı yazıya yöneltin. Çekmek için okuma düğmesine yeniden basın.” açıklamasıdır. Ses bitene kadar yapılan veya basılı tutulan basış çekime dönüşmez. Yeni basış için 30 saniye vardır; süre dolunca oturum kapanır. Bu yönlendirme görüntüye bakarak yazıyı bulmaz veya odak kalitesini ölçmez.

Etkin rota/GNSS, başka ses, servis kamera/modem işlemi veya rota yüklemesi varken yeni okuma kabul edilmez. Rota sırasında hataya ait titreşim yönlendirme deseninin üzerine yazılmaz. Önce STOP ile mevcut işlem durdurulabilir; ardından READ tekrar kullanılır. Rota otomatik sürdürülmez. Etkin başka iş sırasında reddedilen READ için sonradan çalacak ses kuyruğu tutulmaz.

READ basılıyken USB `t`, `w`, `o`, `u/U/F` gibi servis işlemleri yapılabilir. USB'den gelen komut, o basışı servis değiştiricisi olarak tüketir; bırakılması yeni fotoğraf başlatmaz. Fiziksel okuma sürerken yalnız `?`, `s`, `q`, `r` komutları kabul edilir. `s/q` ve fiziksel STOP işlemi iptal eder; `r` ayrıca mevcut reset davranışını uygular. Periferikleri başlatan diğer komutlar işlem boyunca reddedilir.

## Sahiplik ve zaman sınırları

Alt sürücüler tek ana döngü tarafından servis edilmeye devam eder. Üst denetleyici bir turda en fazla bir aşama değiştirir; modem açma, AT denemesi, şebeke başlatma, PDP kabulü ve görüntü gönderimi kabul edildikten sonra aynı eylemi tekrar etmez. Taze şebeke/PDP bilgisi ve seri sorgular arasındaki boşluk beklenir. Çekim onayında oturum saatinin en az 60 saniyelik geçerlilik payı yeniden kontrol edilir; yeterli değilse saat hatasıyla kapanılır. Otomatik GPS yenileme veya çekim yapılmaz. Eski JPEG bırakılıp yeni fotoğraf istenir; kamera kapanmadan modem başlatılmaz.

| Aşama | Üst denetleyici sınırı |
|---|---:|
| GPS UTC edinimi | 120 saniye |
| Hazır açıklamasının beklemesi ve tamamlanması | 30 saniye |
| Yeni çekim basışını bekleme | 30 saniye |
| Kamera yakalama ve kapanışı | 10 saniye |
| Modem güç/başlama | 45 saniye |
| AT denemesi | 3 saniye |
| SIM/şebeke ve PDP isteğinin kabulü | 100 saniye |
| PDP hazırlığı ve TLS işinin kabulü | 160 saniye |
| Yükleme, ses ve modem kapanışı | 440 saniye |

Alt sürücülerin daha kısa süre sınırları ayrıca işler. Ana döngünün 100 ms'den uzun kesilmesi işlem hatasına yol açar; çalışan CPU'nun STOP'u fiziksel olarak kaç milisaniyede işleyeceği ölçülmedi. İşlem tamamlandı durumu hem konuşmanın bitmesini hem modem kapanışını bekler. Önceki denemeden kalan ses hatası, yeni TLS açılışı başlamadan yeni işlemi yanlışlıkla sonlandırmaz.

İptal GPS’i kapatıp oturum saatini temizler; sesi, aktarımı ve modemi durdurur; sonra kamera görevini iptal eder. Kamera görevi çalışırken JPEG serbest bırakılmaz. Görev döndüğünde framebuffer sonucu bırakılır ve kamera güç kapanışı tamamlanır. Bu temizleme bitmeden yeni okuma başlatılamaz. SDK görevi dönmezse denetleyici temizleme durumunda kalır; zaman geçmesi görevin kapandığı varsayılmaz. Fiziksel watchdog/kilitlenme kurtarması henüz doğrulanmadı.

`?` çıktısında `READ session`:0 boşta,1 saat,2 hazır açıklaması,3 çekim onayı bekleme,4 kamera,5 modem,6 AT,7 şebeke,8 PDP,9 aktarım/ses/kapanış,10 temizleme,11 tamamlandı,12 hata. `fault`:0 yok,1 uygun değil,2 saat,3 kamera,4 modem,5 AT,6 şebeke,7 PDP/aktarım başlatma,8 aktarım/ses/kapanış,9 süre sınırı,10 geç döngü,11 iptal,12 hazır açıklaması hatası. [Saatin kullanım sınırları](MODEM_CLOCK.md).

## Doğrulama sınırı

76 host senaryosu ASan/UBSan ile geçti: aşamaların sırası ve tek kabulü, alt eylem hataları, bütün aşamalarda STOP/iptal, gecikmeli kamera temizliği, temizlik bitmeden yeniden başlatmanın reddi, aşama süre sınırları, sayaç taşması, düğme sekmesi, açılışta basılı düğme, USB değiştiricisi ve uzun basış. Bu testte fiziksel alt sürücüler taklittir; gerçek modem/kamera testi değildir.

21 titreşim senaryosu yeni desenlerin tarafını ve darbe sürelerini, önceki yönlendirme desenlerini, iptali ve gecikmeli döngüde çıkışların kapanmasını denetler. 226 hücresel aktarım senaryosu ve kamera/GNSS/rota/ses testleri de geçer. ESP32-S3 / Arduino 3.3.2 hedef derlemesinde gerçek kart adaptörü ve READ denetleyicisi linklenir. Sentetik APN/OCR ayarlı ayrı derleme yalnız kod/ayar yolunu kontrol eder; cihaz flaşlanmaz, fotoğraf gönderilmez.

[READ test raporu](../../../hardware/v10/electrical/reports/read-session-test.txt) · [Titreşim raporu](../../../hardware/v10/electrical/reports/read-haptic-test.txt) · [Hedef derleme](../../../hardware/v10/electrical/reports/target-build.json).

Yerel sesli hata yolu için 62 sahiplik/zaman sınırı senaryosu ve on kaydın gerçek Helix/FFmpeg karşılaştırması eklendi. `?` çıktısında `failedAt` hata aşamasını, `voice` yerel bildirim durumunu, `notice` seçilen açıklamayı gösterir. [Durumlar ve sınırlar](READ_VOICE.md).

17 ek bütünleşik senaryo gerçek `ReadControl`, `ReadSession`, `ReadVoice`, MP3 zamanlayıcısı ve `SessionUtcClock` bileşenlerini birlikte çalıştırır. Ses/kamera çıkışları taklittir. Ses bitmeden yapılan basış, basılı tutma, USB değiştiricisi, kaynak bekleme, ses hatası, STOP, ikinci basışın gelmemesi, sayaç taşması ve beklerken saat payının kaybı denetlenir. [Rapor](../../../hardware/v10/electrical/reports/read-aim-test.txt).
