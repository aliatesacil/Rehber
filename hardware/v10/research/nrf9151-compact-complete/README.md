# 47 × 41 × 9,85 mm — toprak mikrovia seçeneği ve 88 konum

Güncel hedef **47 × 41 × 9,85 mm; tek geniş, asimetrik kordon ve toka dahil ≤60 g**. Kamera, bağımsız GNSS, eSIM internetiyle OCR ve Android kaynakları korunur. Bu çalışma tam donanım veya fiziksel uyum doğrulaması değildir.

[238 parçalı KiCad projesi](full-candidate/rehber-v11-ground-microvia.kicad_pro) · [PCB](full-candidate/rehber-v11-ground-microvia.kicad_pcb) · [26 sayfalı şema](full-candidate/rehber-v11-ground-microvia.kicad_sch) · [88 parçalık ayrı tanı kartı](native-88/compact-ground-88.kicad_pro) · [Gerçek KiCad alt yüz / In4 görünüşü](native-88/preview.png).

Önceki 82 parça konumu değiştirilmeden **U501 TPS7A02, C501/C502; U708 TCA9406, C718/C719** için alt yüzde altı konum eklendi. Tam aday bütün **238 parçayı ve 770 pin–ağ eşleşmesini** korur. Şema ile gerçek bakır pedleri bağımsız karşılaştırıldı; **ERC 0**. Tam aday **DRC 286 / 499 bağlantısız öğe** içerir; **150 parça hâlâ taslak konumda**. Bu dosya üretim kartı değildir.

88 parçalık alt kartta **DRC 0 / 220 bağlantısız öğe** var. Bu alt kart, kalan 150 parçayı içermez; DRC 0 tamamlanmış devre anlamına gelmez. Yeni iki devrenin yerel bypass yolları, toplam **14 yüzey yolu ve altı GND mikrovia** aktarıldı. Kart boşluğunun etrafından geçen **dört 0,25 mm In4 GND yolu**, iki yeni yerel dolguyu mevcut nRF toprak ağına bağlar. Önceki 36 geçişli toprak via’sı ve iki dolgu korunur.

[Bağımsız bakır bağlantı denetimi](native-check.json), yedi yeni GND padinin ve nRF’nin dokuz merkezi GND padinin aynı **57 öğelik gerçek bakır/dolgu kümesine** ulaştığını doğrular. Yalnız aynı GND etiketi taşımaları yeterli sayılmadı. Güç/sinyal yollarının tamamı, motor yükü, SCCB haberleşmesi, akım/ısınma, EMI/RF, montaj ve fiziksel çalışma doğrulanmış değildir.

## Neden mikrovia?

Önceki modelde bu iki üçlü grubun üçer 0,40/0,20 mm geçişli GND via’sı karşı yüzde de alan ayırıyordu. 82 konum sabitken her iki grubun yerleşim alanı boştu. [Geometrik çakışma çekirdekleri](geometry-core.json), bu koşuldaki engeli gösterir; genel fiziksel imkânsızlık iddiası değildir.

[Dört ayrı gerçek KiCad denemesinde](ground-microvias/native-check.json), iki devre üst ve alt yüzde aynı pad, ağ, bypass parçaları ve yüzey yollarıyla korundu. Her birinde üç via **0,25 mm çap / 0,10 mm laser delik / 0,075 mm halka** ile yalnız yüzeyden bitişik iç katmana gider: F→In1 veya In4→B. İç GND dolgusu gerçek via uçlarına temas eder. Her deneme **DRC 0 / açık 0** aldı; dış besleme, yük ve SCCB hatları bu yerel denemelerde çizilmedi.

[On kasıtlı bozuk deneme](ground-microvias/rules-check.json), halka/çap istisnasının yalnız GND + mikrovia + adlandırılmış gruba uygulanmasını kontrol eder. Geçişli via, başka ağ/grup ve ince yol reddedildi. İki yerel devre, tam adayın mevcut proje/netclass/özel kurallarıyla da **DRC 0** aldı. Başka padler, yol açıklığı, delik ve kenar kuralları gevşetilmedi.

Üreticiye bağlı koşul: altı katmanlı PCB nominal **0,60 mm**, laser via’nın geçtiği dış dielektrik **en fazla 0,10 mm**, dolgulu/düzlenmiş via prosesi gerekir. [JLCPCB HDI açıklaması](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq) 0,10 mm laser delik, en az 0,075 mm halka ve en fazla 1:1 kör via oranını destekler. Bu kaynak, bizim kesin katman yapımızın, toleransların veya montajın kabulü değildir; üretici onayı alınmadı.

## Tam yerleşim hesabının sonucu

[Model farkı](ground-model-delta.json) her iki yüzün dört dönüşünde, toplam 16 seçenekte, gerçek dönüştürülmüş via merkezlerini eski kutularla karşılaştırır. **Yalnız bu altı via’nın karşı yüz rezervleri** kaldırılır. Yüzey montaj kutuları, bypass koridorları, diğer 181 girdi, kamera/kablo/pil/hoparlör rezervleri, kenar ve elektriksel yakınlık koşulları aynıdır. Eski tam modelin tarihsel firmware etiketi değiştirilmedi; güncel gerçek firmware derlemesi [ayrı kayıttadır](../nrf9151-compact-io-target/README.md).

Önceki geçişli via modelinde U501/U708 için sıfır olası alan vardı; mikrovia modelinde sırasıyla **8 ve 30** olası hücre bulundu. Hücre sayısı fiziksel çözüm sayısı değildir. Yalnız iki grubun eklenmesini isteyen [alt küme araması](reports/micro-six-part-extension.json) çözüm verdi; gerçek KiCad’a aktarılan altı yeni konum bundan gelir.

Bütün **183 girdi / 236 üye + iki sabit parça rezervi** için iki yeni arama **60 ve 120 saniyede `UNKNOWN`** kaldı. İkinci aramada 21 eski grup serbest bırakıldı; kamera soketi ve güç devreleri birlikte yeniden aranabildi. `UNKNOWN`, sığma veya sığmama kanıtı değildir. Önceki 50 µm kafesli aramalardaki `INFEASIBLE` yalnız o daha dar koşullu dala aittir. Eski tam-arama raporlarının `frozen_refs` ve `released_checked_entries` alanları sabit/serbest konumları belirler; ilk çalıştırıcıdaki “all82 frozen” metni, serbest bırakılan girdileri anlatmaz.

Tam yerleşim ve yollar, kesin kamera/FPC eşleşmesi, antenler, HDI katman yapısı, gerçek kordon/toka dahil ağırlık ve pil ömrü hâlâ açıktır. **Gövde ve 60 g hedefi değiştirilmedi; tamamlandığı iddia edilmez.** Türkiye IMEI/eSIM ve operatör kabulü önceki incelemenin açık koşullarıyla sürer. Numune üretilmedi; önceki 10,7 mm karşılaştırma paketi ve tüm doğrulama kayıtları korunur.
