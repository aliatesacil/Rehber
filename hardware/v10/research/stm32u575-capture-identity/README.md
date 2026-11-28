# Kalıcı kamera çekim kimliği — 27 Ekim 2026

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde 47 × 41 × 9,85 mm, tek asimetrik kordon ve toka dahil en fazla 60 g hedefi korunur. Bu aşama elektronik yerleşimini değiştirmez; tam sığma, ağırlık ve pil süresi doğrulanmadı.

Yeni `firmware/stm32u575/RehberU575CaptureIdentity` hedefinde çekim epoch/ticket değerlerini artık dış çağıran sağlamaz. `Rehber_SerialCaptureRequest()` parametresizdir. İlk uygun boşta döngüde ayrılan flash kaydı epoch'u, aynı açılıştaki artan 32 bit sayaç ticket'ı sağlar. Başarısız çekim isteği de ticket tüketir. Eski elle kimlik alan API ile kaynak uyumlu değildir. Kamera güç açma isteği kalıcı kimlik hazır olana kadar reddedilir. Kimlik hatası cihazın bütün işlevlerini durdurmaz; kamera izni kapalı kalır.

## Flash sınırı ve hata politikası

Yalnız 2 MiB STM32U575, TZEN=0, banka değişimi kapalı ve cache'ler kapalı hedef desteklenir. Banka 2 sayfa 110–125, **0x081DC000–0x081FBFFF**, 128 KiB ayrıldı. 8192 adet 16 bayt kayıt vardır. Linker kod/data yüklerini bu alanın önünde sınırlar. Mevcut rota sayfa 126/127, **0x081FC000–0x081FFFFF** adresinde korunur. Rota slot 2 üzerinden kimlik alanına erişilemez; kimlik API'sinde erase işlemi bulunmaz.

Her kayıtta RCI1, kayıt indeksi, indeksin tersi ve CRC bulunur. Tarama sırasında içeriğin doğruluğundan bağımsız olarak FF dışı veya ECC bozuk her konum tüketilmiş sayılır; en son dolu konumun ilerisine yazılır. Böylece bozuk son kayıt yüzünden eski epoch'a geri dönülmez. Okuma I/O hatası, program hatası, geri okuma hatası veya tam byte eşleşmemesi kimlik yayımlamaz. Her program öncesi kayıt FF kontrolü yapılır. Kayıt ancak başarılı programlama ve tam geri okumadan sonra kullanılabilir.

**Silme, rollover ve otomatik geri kazanım yoktur.** Alan en fazla 8192 açılış rezervasyonu sağlar; yarım kayıtlar da kapasite tüketebilir. Dolunca kamera kapanır; ayrı servis/rekey politikası uygulanmadı. Her açılışta mutlaka rezervasyon yapılmaz: rota geri yüklemesi tamamlanmış, girişler park edilmiş, uygulama boşta, UART sessiz ve köprü gücü kapalı olmalıdır. Kimlik yazma izni yalnız bu özel başlangıç kapsamındadır. Fiziksel READ butonu çekim başlatmaya hâlâ bağlı değildir.

Flash verisi FF görünürken gizli ECC alanı programlanmış olabilir. Bu modelde sonraki yazma hata verip kapalı kalabilir; her güç kesintisinden toparlanma veya fiziksel olarak dokunulmuş her quadword'e yeniden yazmayı önleme iddiası yoktur. Programlama/mass erase, bozuk veri saklama, flash geri alma veya firmware güncellemesinde rezervin silinmesi kimlik garantisini kaldırır. Bu kriptografik rollback koruması değildir. Ürün güncelleyicisinin alanı koruması henüz uygulanmadı. Gerçek brownout/ECC/veri saklama testleri yapılmadı.

## Denetim ve tekrar

- 91 günlük kimlik senaryosu: 17 kesilme noktası × görünür/gizli ECC modeli, tarama/geri okuma hataları, bozuk kayıtlar, 8192 son kayıt sınırı ve sayaç dolumu. Sayaç sınırı testte 3'e indirilir; üretim UINT32_MAX kullanır.
- Gerçek flash adaptörü kaynağı 46 taklit MMIO/HAL/ECC/NMI senaryosunda yürütüldü. Rota ve kimlik aralıkları, son kayıt, izinsiz yazma, ortak hata kilidi ve yabancı NMI kapsandı. HAL program etkileri taklittir.
- 35 birleşik seri çekim senaryosu kalıcı bellek modeliyle ayrı açılış epoch'ları kullanır; 2.998.116 kontrol. 72 GPIO/ADC ve 52 UART regresyonu, 1000 eşzamanlı TX frame'i geçti. ASan/UBSan açık; LSan ve TSan kanıtı yoktur. Gerçek main hostta yürütülmedi.
- 97 hedef dosyası: önceki 96 dosyanın 92'si aynı, 4'ü değişik, 1 yeni adaptör başlığı. Tam ST HAL/CMSIS ARM BIN 139252 bayt; tek 512 KiB görüntü SRAM'i ve sıfır DCMI node korunur. Minimum 4096 bayt heap/stack rezervinden sonra 157908 bayt ana RAM payı vardır; ölçülmüş stack kanıtı değildir.

`python3 scripts/firmware/build_u575_capture_identity.py`, `test_u575_capture_identity.py` ve `check_u575_capture_identity_native.py` derleme, taklit donanım testleri ve ELF/HEX/BIN denetimini üretir. `package_u575_capture_identity.py` önce ayrı kaynak ağacında bunları tekrarlar; başarıdan sonra manifesti dondurur ve ZIP'ten tekrar çalıştırır. ARM toolchain haricidir; sabitlenmiş ST kaynakları/lisansları pakete alınır. Rapor ve BIN eşitliği kontrol edilir; debug ELF/MAP hash eşitliği iddia edilmez.

Güç/ADC kalibrasyonu boş, UART/güç yeterlilikleri varsayılan false. Gerçek ESP32 kamera kaynağı, optik kare, bulut OCR/TTS/eSIM, gerçek kapak konum kalibrasyonu ve sağlık ölçümü bu aşamada tamamlanmadı. KiCad v26 hâlâ 384 referans, 328 DRC ve 984 çizilmemiş kenar içerir. Hareketli kamera bağlantısı, tam sığma/60 g, sıkışma kuvveti, dayanıklılık ve ergonomi açık. Donanıma firmware yüklenmedi; hedef tamamlanmış sayılmaz.
