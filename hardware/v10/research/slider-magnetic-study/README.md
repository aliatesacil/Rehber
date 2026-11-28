# Servo giriş konumu için manyetik sensör araştırması

Önceki [STM32 sürümü](../stm32u575-clutch-feedback/README.md), kayabilir kavramanın girişini kamera açısından bağımsız ölçmeyi gerektirir. Bu çalışma eksik sensör donanımı için iki Hall sensörlü bir adayın alan ve hata hesabını yapar. **Üretim parçası seçimi, fiziksel doğruluk veya gövdeye yerleşim onayı değildir.** Mevcut KiCad, mekanik ve firmware değiştirilmedi; native parça sayısı354 kalır ve gerçek hareket kapalıdır.

[Hesap çizimi](magnetic-study.png), [ilk tarama](screen.json), [bağımsız büyük mıknatıs denetimi](independent-check.json), [küçük mıknatıs denetimi](small-candidate-check.json), [planlanan bağlantılar](candidate-hardware-plan.json).

Üretici belgelerinden doğrulanan adaylar:

| Aday | Kaynakla doğrulanan özellik | Sınır |
|---|---|---|
| [TMAG3001A1YBGR](https://www.ti.com/lit/ds/symlink/tmag3001.pdf) | YBG6; azami0,824×1,316×0,5 mm;1,65–3,6 V | Paket/aktif eleman konumu ayrı; montaj ve ölçüm doğrulanmadı |
| [S-03-01-N](https://www.supermagnete.de/data_sheet_S-03-01-N.pdf) | Ø3×1 mm,N48,Br1,37–1,42 T,katalog53,7 mg | Karşılaştırma mıknatısı |
| [S-02-0.7-N](https://www.supermagnete.de/data_sheet_S-02-0.7-N.pdf) | Ø2×0,7 mm,N45,Br1,32–1,37 T,katalog16,7 mg | Daha küçük aday; tutucu/kaplama/sızdırmazlık açık |

İki mıknatıs için boyut toleransı±0,1 mm olarak verilir. Kütleler mıknatısın katalog değerleridir; sensör, lehim, kart, tutucu veya bilekliğin toplam kütlesi değildir. TI pin tablosu ve paket/aktif eleman çizimleri görsel olarak incelendi. A1 üst-sol olacak şekilde pinler A1=VCC,A2=ADDR,B1=INT,B2=GND,C1=SDA,C2=SCL'dir. Yerleşimde paket merkezi ile aktif nokta karıştırılmamalıdır.

İdeal modelde mıknatıs giriş koluna bağlı ve ekseni Z yönündedir. Strok−4,5…+4,5 mm; iki sensörün Z aktif noktası X=−2,25/+2,25 mm'dedir. X elemanı her Z elemanından proje yönünde+0,10 mm kaydırılarak ayrıca hesaplandı. Son register işareti ve paket dönüşümü bu geometrik alanlardan farklı olabilir; gelecekteki kalibrasyon/sürücü bunu açıkça dönüştürmelidir. Yön, kuvvet veya gerçek mekanik konum sensörün katalog ölçüsünden türetilmez.

Hesap mıknatısın iki kutup yüzündeki düzgün manyetik yüzey yükünü sayısal olarak bütünler. Çelik, motor, menteşe mıknatısı, nikel kaplama etkisi, gerçek mıknatısın düzensiz mıknatıslanması ve geri tepme geçirgenliği modellenmez. Yüzey hesabı, farklı bir fiziksel ifade olan hacim-dipol integraliyle dört dış noktada ve kapalı eksen formülüyle dört mesafede karşılaştırıldı. Küçük mıknatısta yöntemler arası en büyük fark yaklaşık1,8×10⁻¹⁶ T; bu yalnız sayısal tutarlılıktır, fiziksel alan doğruluğu değildir. Düşük/yüksek quadrature farkları da denetlendi.

İki sensörün alan farkı `ΔBx, ΔBz` alınır. İki aktif noktada aynı olan uniform alan bu farktan çıkar; motor yakınındaki alanın gerçekten uniform olduğu varsayılmaz. Fark alanının açısı9 mm boyunca901 örnekte monoton bulundu. Ters çözüm sabit kalibrasyon dalını kullanır;±180° geçişinde önceki ölçüme veya servo komutuna ihtiyaç duymaz. Örnek sırası karıştırılarak da kontrol edildi. Monoton örnekleme sürekli, gürültülü gerçek sistemin tekil çözüm kanıtı değildir. Kalibrasyon açı aralığı dışındaki değerler geçerli konum sayılmaz; uçlara doyurularak kabul edilmez.

Sonuçlar:

- Ø3×1 mm mıknatıs/3 mm aktif aralık nominalde29,23 mT tepe verir; boyut/yerleşim taramasında38,63 mT görülebilir. Bu yüzden A1'in tipik37 mT doğrusal aralığına nominal bakarak karar verilmedi.
- **Bir sonraki yerleşim çalışması için küçük aday:** iki TMAG3001A1 ve S-02-0.7-N; mıknatıs alt yüzünden Z aktif noktalarına nominal2,5 mm. Nominal tepe17,49 mT; taranan boyut/yerleşim köşelerinde Br üst sınırıyla25,66 mT. Bu tarama bütün toleransları kapsamaz.
- Küçük adayın yalnız tipik rastgele gürültü hesabında en büyük yerel3σ konum değeri yaklaşık0,0074 mm. X/Z için16/9 µT tipik RMS, düşük gürültü ve32 ortalama koşulları kullanıldı. Bu değer toplam hata veya garanti değildir;3σ kesin bir sınır değildir. Ortalama kapalıyken12 ADC biti16-bit sonuç içinde alt dört sıfır bitle taşınır; ortalamalı modun16-bit sonucu ayrı ele alınmalıdır.
- Aynı iki alan bileşenine±0,2 mT ortak ekleme, ideal fark hesabında sayısal hassasiyet içinde iptal olur. Her bileşende±0,05 mT/mm **proje alan gradyanı** ise küçük adayda yaklaşık0,116 mm konum hatasına ulaşır. Motorun gerçek gradyanı ölçülmedi.
- Kalibrasyon yapılmadan, nominal tabloya göre küçük mıknatısın geometri köşeleri yaklaşık0,258 mm; ayrı cihazların kaynakla verilen±0,75 mT ofset köşeleri yaklaşık0,739 mm hataya çıkabilir. Bunlar iki ayrı taramadır; birleşik hata üst sınırı değildir. Bazı örnekler kalibrasyon açı aralığı dışına da çıkar. Proje aralık sapması±0,2 mm ve dizi hizası±0,05 mm, üretici toleransı değildir. Sensör kazanç farkı/sıcaklık, manyetik eksen hatası, hareket sırasında zaman farkı ve metal etkileri bu taramalarda yoktur.

**Kalibrasyonsuz aday, firmware'in0,05 mm başlangıç kayma eşiğine uygun kabul edilmedi.** Bu küçük eşik de insan için güvenli kuvvet veya sensör doğruluğu şartnamesi değildir. Her ünite için PWM uçlarıyla aynı gerçek0–9 mm konum referansı, iki cihazın kazanç/ofset/sıcaklık kalibrasyonu, tam strokta kalıntı hatası ve belirsizlik, zaman damgası/gecikme, arıza algılama, güç çevrimi ve motor enerjili/enerjisiz alan haritası gerekir. Mevcut yazılıma nominal simülasyon LUT'u kalibrasyon diye verilmedi.

Bağlantı planı U1601/U1602 ve iki yerel100 nF kondansatör önerir; bunlar **henüz native referans değildir**. MCU_3V3 ve mevcut PWR_SDA/PWR_SCL kullanılacak; yeni I2C/ADC sahibi oluşturulmayacak. ADDR=GND ile0x34 ve ADDR=SCL ile0x37 planı, mevcut menteşe Hall adresi0x35'ten ayrıdır. Bütün güçlenmiş alt dalların adres/kapasitans denetimi henüz yoktur. ADDR yalnız standby/continuous modunda örneklendiğinden uykuya geçmeden adres yazmacı uygun biçimde sabitlenmelidir. Gelecekteki sürücü tek atımlı dönüşüm, sonuç güncellemesi sırasında okumayı önleme, CRC/sayaç ve iki sensör–Hall zaman eşlemesini nitelendirmelidir. INT'in kullanılmaması ve kesmenin maskelenmesi de devre/sürücü incelemesinde doğrulanacaktır.

Güç açısından iki sensörün düşük gürültülü üç eksenli aktif katalog üst değerleri toplam9,6 mA'dir; bu bilekliğin tüketimi veya iki eksen sürücüsünün ölçümü değildir. Uyku/uyandırma, I2C geri besleme, kaçaklar ve güç sahibi akışı bağlanmadı. Sensörlerle birlikte mıknatısın servo gücü kapalıyken de okunabilmesi gerekir. Aktif çalışma süresi ve gerçek pil ömrü bu çalışmadan çıkarılmaz.

Yeniden hesaplama için depo kökünde `scripts/hardware/study_slider_magnet.py`, `scripts/hardware/audit_slider_magnet.py`, `scripts/hardware/audit_small_slider_magnet.py`, ardından `scripts/hardware/render_slider_magnet.py` çalıştırılır. NumPy gerekir; çizim için CairoSVG de gerekir. ZIP'te normalleştirilmiş kaynak olguları ve kod vardır; tam üretici PDF'i/çizimleri yerel araştırma klasöründe tutulur ve yeniden dağıtılmaz. [Kaynak olguları](part-source-facts.json) indirme hash'ini ve erişim durumunu ayırır; mıknatıs belgeleri resmi web PDF'inden okunmuştur.

Batarya, kamera ve servo ana gövdede kalır. 47×41×9,85 mm/≤60 g hedefi, sıkışma güvenliği, pasif tutma, ömür, ergonomi ve sağlık ölçümleri tamamlanmış değildir. İki sensör ve mıknatısın gerçek yerleşimi, tutucusu ve mevcut bütün elektroniklerle sığması hâlâ yapılmalıdır.
