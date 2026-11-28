# Doğrulama ve ilk prototip kabul planı

Tarih: 1 Ekim 2026, v0.2 GPS güncellemesi. Bu rapor **tasarım ve derleme doğrulamasıdır**; fiziksel bir bilekliğin çalıştığını göstermez.

## Bu ortamda tamamlananlar

| Kontrol | Sonuç / kanıt |
|---|---|
| KiCad 9.0.2 şema okuma/ERC | İki kartta 0 hata, 0 uyarı — `hardware/v02/erc.txt`, `hardware/v02/gnss/erc.txt` |
| KiCad PCB okuma/DRC | İki kartta 0 ihlal, 0 bağlantısız pad, 0 footprint hatası — ilgili klasörlerde `drc.txt` |
| Şema netlisti ↔ PCB | Ana kart 73, GPS kartı 40 pin-net ataması eşleşti — `scripts/hardware/verify_netlist.py` |
| Üretim çıktıları | Gerber ve PTH/NPTH Excellon üretildi, `hardware/v02/gerbers/` ve `hardware/v02/gnss/gerbers/` |
| Görsel kontrol | Gerçek KiCad SVG çıktıları PNG'ye çevrilip şema ve PCB incelendi |
| Firmware | Seeeduino:nrf52:xiaonRF52840, çekirdek 1.1.13; HEX/DFU ZIP üretildi |
| Firmware bellek | 135.736 bayt flash (%16); 16.568 bayt global RAM (%6); son derleme raporu teslimattadır |
| Firmware mantık testi | g++ C++17 ile geçti; paket, tekrar, hız sınırı, motor zamanlaması, kesinti, kilit, millis taşması |
| GPS/rota C++ | UBX bozulma/tampon sınırı/zaman aşımı/rastgele akış, CRC, rota geçersizliği, eski/tekrar konum, rota dışı, varış, hafta/millis taşması, bekleme deseni; ASan/UBSan ile geçti |
| USB rota aracı Python | 5 test; C++ ile aynı ikili dosya, bozuk koordinat/mesafe/komut ve denetlenmemiş rota reddi |
| Gerçek sketch + sahte I/O | GPS açılış gecikmesi, konum ilerleme, BLE kopması, STOP ayrımı, USB/düşük pil, alım zaman aşımı ve flash kayıt/iptal/commit hatası geçti; fiziksel donanım testi değildir |
| Android | AGP 8.7.3 / Gradle 8.9 / SDK35; debug APK üretildi |
| Android testleri | 7 test, 0 hata: konum yaşı/doğruluğu, tekrar ölçüm, rota dışı, hız, geçersiz rota, varış, paket biçimi |
| Android lint | 0 hata; yerelleştirme, sabit sürüm tercihleri ve arayüz/manifest tavsiyeleri uyarıları korunur; `release/reports/android-lint.txt` |

APK geliştirici debug anahtarıyla imzalanmıştır. Test sonuçları kaynakla birlikte teslim edilir. Paket, gerçek telefona kurulmadı; Android emülatöründe UI, BLE veya kamera testi yapılmadı. Kasa basılmadı. Sahada rota/OCR erişilebilirlik denemesi ve insan katılımcı testi yapılmadı.

## Kart gelince — sırayla yapılacak işler

1. **Enerjisiz denetim:** büyüteçle lehim köprüleri, diyot/MOSFET/LDO yönü, pil polaritesi. J1–J2 hatlarını anahtarın her konumunda ölç. Anahtar açıkken batarya artısının GND'ye kısa olmadığı doğrulanmalı. Modül takılmadan J2 ile 3V3/5V pedleri arasında yanlış kablo bulunmamalı.
2. **Akım sınırlı ilk güç:** USB ve pil bağlı değilken laboratuvar kaynağını J1'e 3,7 V, 50 mA akım sınırıyla bağla. Önce motorsuz başlat. Anormal akım/ısınma varsa kes. VMOTOR nominal 3,0 V, modül çıkışı nominal 3,3 V olmalı. Sonra motor testinde sınırı ihtiyaca göre 200 mA'ye çıkar. Aynı anda başka güç kaynağı bağlama.
3. **Pin/işlev:** D0 yalnız J3'ü, D1 yalnız J4'ü sürmeli. SW2 D2'yi, SW3 D8'i GND'ye çekmeli. Güç/başlatma/reset sırasında istemsiz motor çalışması olmamalı. Düşük pil ve USB kilidinde komutlar motor çalıştırmamalı.
4. **Motor/gerilim geçişi:** osiloskopla 3,0 V ve 3,3 V raylarını kontrol et. En yüksek pil 4,2 V ve düşük pil sınırında dene. Başlangıç akımı tek motorda <200 mA olmalı; MCU resetlememeli; uzun FIND desenlerinde LDO/motor sıcaklığı ölçülmeli. Gerekirse motor ve regülatör seçimini değiştir, sadece yazılıma güvenme.
5. **Pil kalibrasyonu:** 4,2 / 3,7 / 3,3 V girişlerde uygulama gerilimini multimetreyle karşılaştır. Hedef ±50 mV; divider çarpanı gerekiyorsa kalibre edilir. 3,3 V altı kilit ve 3,5 V üzeri çözülme gözlenir. Neden düşük voltaj oluştuğunu bilmeden hücreyi aşırı deşarj ettirme.
6. **Şarj:** korumalı pil ile, gövdeden çıkarılmış cihazda, USB-C/ON konumunda şarj akımını, son gerilimi, şarj sonlandırmayı ve sıcaklığı ölç. Yaklaşık 50 mA seçiminin fiilen gerçekleştiğini doğrula; 4,2 V hücre sınırı aşılmamalı. Bileklik yükünün şarj sonlandırmasını engellemediğini test et. OFF durumunda pilin şarj olmadığını kontrol et. Kullanıcıya gözetimsiz şarj önermeden önce tamamlanmalı.
7. **Güç bütçesi:** USB çıkarılmışken BLE bağlı/bağlı değil, ekran açık/arka planda, 300 yön uyarısı/gün ve ağır titreşim senaryolarında en az 24 saat coulomb/current kaydı. 500 mAh × %80 ile 72 saat hedefi, ortalama <5,56 mA gerektirir. Soğukta/yaşlanmış pilde tekrar ölç. Hedef geçmezse gerçek ölçümü yayınla; MCU uyku, BLE/flash, pil kapasitesi veya kullanım profilini yeniden tasarla.
8. **Bluetooth:** en az iki farklı Android telefon; izin reddi/geri verilmesi, eşleştirme iptali, eski bond, telefon Bluetooth kapatma, uzaklaşma, uygulamayı sonlandırma, telefon yeniden başlatma. Eski komut tekrar titreşim üretmemeli; telefonlu mod bağlantı kaybında durmalı; bağımsız mod ise sürmeli, sadece GPS/rota koşullarıyla duraklamalı. Firmware watchdog denemesi motoru açık tutan kilitlenmede en geç yaklaşık 8 s sonra resetlemeli.
9. **Android/OCR:** gerçek kamera, belge seçici, büyük/bozuk resim, kamera iptali, ekran döndürme/aktivite yeniden yaratma, Türkçe TTS paketi eksikliği. İnternet kapalıyken basılı Türkçe metin okuma testi. OCR doğruluğunu farklı ışık/açı/puntoyla ölç; kullanıcıya yanlış okuma olasılığını öğret.
10. **Erişilebilirlik ve kontrollü rota:** TalkBack açıkken bağlantıdan okumaya tüm akışı dene; büyük yazı ve büyütme kullan. Görme engelli katılımcıların açık rızası ve bir refakatçiyle trafiğe kapalı alanda titreşim ayırt etme/rota takibi çalışması yap. Sol/sağ motor ayrımını ve düğme basma kuvvetini ölç. GPS yanlış yönlendirmelerini kaydet. Trafik, basamak ve çukur güvenliği için bu prototipe dayanma.

## Tasarımın açık mühendislik sınırları

- Kart genel PCB kurallarıyla denetlendi; EMC/ESD, RF anten performansı, termal/şarj güvenliği ve tedarik edilen parçaların gerçek toleransları doğrulanmadı.
- RF modülündeki sertifikalar bu yeni giyilebilir ürünün tamamını otomatik olarak sertifikalandırmaz.
- MCU/motor bağlantıları kontrollü prototiptir; pil girişinde ters kutup bağlanmasına karşı aktif koruma yoktur. Sigorta ters kutup koruması değildir. Lehimli pil bağlantısı polarite ölçümüyle yapılmalı.
- Just Works eşleştirmesi MITM korumalı değildir; fiziksel etkinleştirme ek bir kullanım kontrolüdür. Tek-sahip bağ politikası/erişilebilir güvenli eşleştirme üretim sürümünde tasarlanmalı.
- GPS 12 m hata eşiği ve iki ölçüm koşulu, noktanın gerçekte doğru olduğunu kanıtlamaz. Şehir kanyonu, kapalı alan, yakın paralel yollar ve kısa dönüş aralıkları desteklenen kullanımın dışındadır.
- Kasa/şarj düzeni ve bileğe temas malzemeleri mühendislik örneğidir; fiziksel prototip olmadan “kullanıma hazır” denemez.

## GPS kartına özel, henüz yapılmamış fiziksel testler

- Pil 3,3–4,2 V aralığında GPS rayı, EN kapalı tüketimi ve UART üzerinden geri besleme ölçümü. Modülün başlangıç akımı ve güç açılış rampası; AP2112 çıkış kararlılığı.
- USB ile rota yükleme, normal güç kesip açma, yükleme sırasında düğme bırakma ve güç kesintisinde eski rotanın korunması. Telefon kapalıyken kayıtlı rota ile başlangıç/ilerleme/varış.
- Açık alan, bilekte gölgelenme, GPS kapağı takılı/açık, BLE ve motor etkin/kapalı koşullarında ilk konum süresi ve konum sapmaları. Tekrar gelen NAV-PVT, kablo çıkması, sinyal kaybı ve üç dakikalık kapanma.
- Günde 0/2/4/24 saat GPS kullanımında gerçek pil süresi; taban ve UART akımı ayrı ölçülür. GPS’in kapanmasıyla bekleme akımı düşmeli.

C++/Python testleri gerçek uydudan veri alındığını veya flash’ın fiziksel güç kesintisinde sınandığını göstermez. ASan/UBSan testinde bu ortamın ptrace kısıtı nedeniyle yalnız LeakSanitizer kapatıldı; adres ve tanımsız davranış denetimleri açıktı. GPS tasarımı, test cihazı elde edilene kadar elektronik/firmware prototipidir.
