# Kayabilir kavrama için bağımsız servo giriş konumu — STM32 adayı

Kamera açısı kavramanın **çıkışını**, servo komutu ise **girişini** anlatır. Kavrama kayınca veya enerji kesikken iki taraf ayrı hareket edince bunların sıfır noktaları ayrılabilir. Önceki yazılım kamera açısını doğrudan servo strokuna dönüştürüyordu. Bu sürüm her hareket öncesi iki tarafın gerçek konumundan yeni bir ilişki kurar. [Yeni hedef](../../../../firmware/stm32u575/RehberU575ClutchFeedback/LidMotion.h), [konum veri sözleşmesi](../../../../firmware/stm32u575/RehberU575ClutchFeedback/LidSliderFeedback.h).

Önceki hedef değiştirilmedi. Eski gerçek kontrolcüyle taklit testte kamera 0° iken varsayılan bağımsız giriş 6 mm alındı: eski ilk PWM 1000 µs (0 mm), aynı taklit 1000/2000 µs uç profiliyle doğru başlangıç yaklaşık1667 µs (6 mm) olmalıydı. Bu elektriksel veya fiziksel ölçüm değildir; kontrolcünün başlangıç varsayımını gösteren bir karşı örnektir. Eski hedefte de gerçek hareket varsayılan kapalıdır.

Yeni davranış:

- İlk PWM, bağımsız ölçülen giriş konumuna karşılık gelir; kamera Hall ölçümünden veya son komuttan üretilmez.
- Motor kapalıyken gözlenen çift `giriş₀, açı₀` için hedef giriş `giriş₀ + 3 mm/rad × (hedef açı − açı₀)` olur. Tüm doğrusal yol 0–9 mm dışına çıkacaksa PWM/REG/RUN/ARM başlamadan reddedilir. Uç dayamaya giderek otomatik referanslama yapılmaz.
- Giriş verisinin geçerliliği, 0–9 mm sınırı, yaşı ve Hall ölçümüyle zaman farkı denetlenir. Proje sınırları en fazla20 ms yaş ve10 ms farktır; sensör doğruluğu veya güvenli tepki süresi garantisi değildir.
- Her yeni örnekle giriş–çıkış farkındaki değişim kontrol edilir. Varsayılan0,15 mm fark eşiği aşılırsa motor kesilir. ARM öncesinde iki taraftan herhangi birinde varsayılan0,05 mm eşdeğer kayma da reddedilir. Bunlar kuvvet eşiği değildir; gerçek mekanik gecikme/esneme/histerezis ve sensör hatasıyla ölçülerek nitelendirilmelidir.
- Veri kaybında kesme ve deşarj akışı başlar. Deşarj/bırakma için eksik konum sensörü beklenmez; mevcut elektriksel deşarj kanıtı yine zorunludur. Hata sonrası otomatik deneme veya otomatik homing yoktur.
- Kamera izni için giriş verisi de taze olmalıdır. Önceki pasif tutma, Hall, ADC, koruma, kavrama ve PWM doğrulama koşulları korunur.

**Fiziksel konum sensörü henüz seçilmedi, bağlanmadı veya kalibre edilmedi.** `Rehber_LidSliderRead` gerçek hedefte false döndürür. ARM kodunda da bunun `MOVS r0,0; BX lr` olduğu bağımsız denetlendi. Bu, tamamlanmış sensör sürücüsü değildir. Yeni `SliderProfile.verified` false başlar; yapay olarak true verilse bile veri gelmediğinden motor açılmaz. Sensör, servo enerjisi kesikken de gerçek giriş konumunu görebilmeli ve ölçüm zamanını korumalıdır. PWM/komut/Hall kaynaklı sentetik geri bildirim kabul edilmez. Mevcut354 parçalı KiCad'e sensör, mıknatıs veya yeni bağlantı eklenmedi; ek yerleşim/akım/ağırlık bütçesi açıktır.

Başarılı iki taraflı gözlem sonraki bağımsız hareket için yeni ofset kurabilir; bu, kayma sonrası otomatik hareket izni değildir. Etkin hareket/Ready durumunda kayma hatası Held'e gider ve `begin` ile yeniden denenemez. Güvenli servis, sensör hatası algılama ve fiziksel kalibrasyon yöntemi tamamlanmadı. Mevcut giriş ofsetinde istenen kamera açısına erişim mümkün olmayabilir; yazılım bunu dayamaya sürerek düzeltmez.

Doğrulama:

- Gerçek kontrolcüyle824 regresyon senaryosu ve766 işlem hata noktası.
- İki taraflı taklit mekanizmayla199 senaryo:108 farklı ofset/yön/hedef bileşiminden84 uygulanabilir oturum,24 hareket aralığı reddi; sensör kaybı, gelecekteki/eski zaman damgası, NaN/sonsuz/sınır dışı değer, zaman taşması, ARM öncesi hareket ve bloke kamera.
- Gerçek düşük seviye GPIO/TIM3 koduyla48 taklit senaryo; mevcut sensör sağlayıcısının hiçbir ölçüm uydurmadığı da kontrol edildi.
- Gerçek STM32 adaptörüyle8 grup: ölçüm ve zaman damgasını aynen iletme, kayıp veri, kaybedilen güç sahibi izni. Fiziksel sağlayıcı bu testte taklittir.
- ASan/UBSan geçti; LSan ortam nedeniyle kapalı. Toplam1079 senaryo ve ayrıca eski başlangıç karşı örneği vardır. `main.cpp` host testte yürütülmedi; gerçek Hall/ADC/servo/RF/kamera etkileri ölçülmedi.
- Cortex-M33 için **128888 bayt BIN**; ELF/HEX/BIN eşitliği,58 GPIO–güncel netlist eşleşmesi, kamera bellek alanları, gerçek ARM sağlayıcı ve kamera izin çağrıları denetlendi. Önceki80 hedef dosyasının76'sı aynıdır;4 dosya değişti,1 başlık eklendi. Ortak I2C1/ADC1 sahipliği korunur. Kaynaklar aynıyken derleme ve test hash'leri doğrulandı.

[Test raporu](read-test-check.json), [ARM incelemesi](native-check.json), [derleme raporu](target-build-check.json). Host yeniden deneme komutu depo kökünde `.tools/placement-python/bin/python scripts/tests/test_u575_clutch_feedback.py`; ARM derlemesi `scripts/firmware/build_u575_clutch_feedback.py` ile yapılır. ARM için depodaki sabitlenmiş ST SDK kaynakları ve hash'i doğrulanmış GNU13.3 toolchain gerekir; tam SDK/toolchain arşivi bu pakette dağıtılmaz. Kaynak yolu veya derleyici değişirse mevcut derleme kanıtı yeniden kullanılmaz.

**Tam ürün tamamlanmadı.** v21 kavrama hâlâ ölçülmemiş bir CAD adayıdır; sürtünme hassasiyet taraması tutma ve kuvvet hedefini birlikte sağlamaz. Bu yazılım insan üzerinde sıkışma güvenliğini, pasif tutmayı veya dayanıklılığı kanıtlamaz. Batarya, servo ve kamera ana gövdede kalır; 47×41×9,85 mm/≤60 g hedefi, tüm elektroniklerin sığması, gerçek pil ömrü, sağlık ölçümü ve ergonomi henüz doğrulanmamıştır. Bu çalışma KiCad'i veya mekanik modeli değiştirmez.
