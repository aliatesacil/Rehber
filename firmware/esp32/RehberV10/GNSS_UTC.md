# GPS UTC zamanı — örnek denetimi

`GnssUtc.h`, mevcut NAV-PVT alıcısına bağlandı. GPS açıkken USB `n` komutu konumun yanında kabul edilmiş UTC örneğinin Unix milisaniyesini, yaşını ve alıcının hata tahminini gösterir. `GnssReceiver::utc()` konum geçerliliğinden bağımsızdır: zaman kabul edilmesi rota için geçerli konum bulunduğu anlamına gelmez.

Bu veri artık [OCR modem saati hazırlığına](MODEM_CLOCK.md) bağlıdır. Oturum kaydı ve modem geri okuması ayrı katmanda uygulanır; CA kurulumu hâlâ gereklidir. Kaydedilen zaman navigasyon örneğinin zamanıdır; seri alım anındaki tam sistem saati değildir. Seri gecikmesi alıcının `tAcc` tahminine dahil sayılmaz.

## Kabul koşulları

Yalnız checksum'u doğrulanmış 92 bayt NAV-PVT işlenir. UTC tarih, saat ve saniye çözüm bayraklarının üçü de gereklidir. Ek doğrulama bilgisi ilan edilmişse tarih ve saat onayı birlikte aranır; `confirmedAvai` alanı her protokol sürümünde desteklenmediğinden zorunlu tutulmaz. `authTime` yalnız alıcının bildirdiği bir tanı bayrağı olarak sunulur; yazılım kriptografik zaman doğrulaması yapmaz.

Takvim 2000–2099, geçerli ay/gün ve 0–59 saniye ile sınırlıdır. Artık saniye `60` sırasında örnek reddedilir; ardından iki ilerleyen örnekle yeniden edinim gerekir. `nano` işaretli çözümlenir ve negatif milisaniye altı değerler aşağı yuvarlanır. Normalize edilen zaman desteklenen yüzyılın dışına çıkamaz.

Proje eşikleri: `tAcc` en fazla 100 ms, örnek yaşı 2,5 saniyeden az. İki ilerleyen GPS haftası zamanı ve UTC zamanı birlikte denetlenir. UTC artışı ile GPS zamanı artışı arasında en çok 250 ms, yerel alım aralığı ile GPS zamanı arasında en çok 1,5 saniye fark kabul edilir. Yerel örnek aralığı en az 300 ms olmalıdır. Bunlar tasarım filtreleridir; gerçek saat doğruluğu garantisi değildir.

Aynı örnek tekrar geldiğinde yaş yenilenmez. Aynı GPS zamanı farklı UTC ile gelirse zincir temizlenir. Hatalı çerçeve, geçersiz takvim, zaman sıçraması, durdurma, güç kesimi veya geciken alıcı servisi önceki zamanı kullanılır bırakmaz. Bu alıcı filtresi kalıcı saat tutmaz. Ayrı `SessionUtcClock`, kabul edilmiş örneği yalnız beş dakikalık RAM oturumu için ilerletir.

## Kontroller ve sonraki bağlama

[40 UTC senaryosu](../../../tests/app/gnss_utc_v10_test.cpp) ASan/UBSan altında geçti. libc takvimiyle bağımsız karşılaştırmada 36.525 gün kontrol edildi. Negatif nanosaniye, tekrar, hafta ve yerel sayaç taşması, geçersiz bayraklar, checksum, alıcı durdurma ve gecikme kapsanır. Eski 40 GPS alıcı, 16 UART ve rota testleri de geçti. GPS ve modem donanımında çalıştırılmadı.

Modem yazma/geri okuma ve READ bağlantısı [MODEM_CLOCK.md](MODEM_CLOCK.md) içinde açıklanır. Uzun süreli saat tutma, kapalı alanda ilk edinim ve CA dosyası yükleme hâlâ açık işlerdir.

Kaynaklar: [u-blox M10 SPG5.10 UBX-21035062 R03, NAV-PVT ve protokol sürümü](https://content.u-blox.com/sites/default/files/u-blox-M10-SPG-5.10_InterfaceDescription_UBX-21035062.pdf); sonraki modem adımı için [Quectel AT kılavuzu, CTZU ve CCLK](https://quectel.com/content/uploads/2024/02/Quectel_EG800Q-EUEG915Q-NA_AT_Commands_Manual_V1.0.pdf).
