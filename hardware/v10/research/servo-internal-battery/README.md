# Ana gövdede batarya — 310 parçalı elektronik sığma denetimi

Kullanıcı13Ekim2026 tarihinde bataryanın kordon bölmesinde olmasını reddetti. Batarya, servo ve kamera ana gövdede kalacak. [Yeni mekanik ön yerleşim](../../../../mechanical/v14-internal-battery/README.md) önceki BAT/servo çakışmasını rijit zarflar için çözer. Bu sayfa tam kartın aynı düzen içine sığdığını iddia etmez.

[all310-problem.json](all310-problem.json)255girdi/310fiziksel parçanın bütün seçenek ve gölge geometrisini korur.104yakınlık,7ayırma,3zorunlu çakışmama kuralı; nRF9151'in yalnız F yüzü ve tam karşı-yüz toprak gölgesi; kamera/FPC/anten/bağlantı/montaj rezervleri korunur. BAT açıklığı21,3/31,5köşesine değişir; sol destek için ek açıklık vardır; aynı servo rezervi sağa taşınır. STOP alanı35,2..38,954 /19,6..22,804mm olarak yalnız önerilir. **Native KiCad'a uygulanmadı.**

[Alan ve konum alanı denetimi](area-domain-check.json): bağımsız tamsayı dikdörtgen birleşimi ve Shapely sonucu aynı.

| Kontrol | Sonuç |
|---|---|
| Minimum üye + gölge alanı | 1.582,267306mm² |
| İyimser F yüzü alanı | 300,616250mm² |
| İyimser B yüzü alanı | 971,635000mm² |
| İyimser toplam | 1.272,251250mm² |
| Zorunlu eksik alan | **310,016056mm²** |
| Seçenek/alan gevşetmesi | **INFEASIBLE** |
| Bakır kenar payını yok sayan gevşetmede bile konum alanı boş | U901(nRF9151), J701(kamera konnektörü) |

Koordinat araması yapılmadı: gereken alan bile mevcut alanı aşıyor. Parçaları kaydırmak bu sabit iki yüzlü modeli çözemez. Bu, diğer gövde içi mimarilerin imkânsızlığı değildir. Ek kart/katman veya başka paket/batarya mimarisi gerçek yükseklik, interconnect, kapasite/akım, RF ve montaj rezervleriyle yeniden modellenmelidir. 199girdide doğrudan `height_max_mm` kaydı yoktur; başka belgelerde yükseklik bilgisi bulunmadığını iddia etmez.

Yeni sol destek açıklığının J2'nin önceki tam FPC projeksiyonuyla XY örtüşmesi tutulur ve ayrı arayüz riski olarak kayıtlıdır. FPC'nin gerçek Z yolu/mating yeri, kamera hareketli kablo yolu, düğme ağzı ve servo kablosu bu modelde nitelendirilmedi. Bay/PCB kenarları native'e işlenmedi. Modeldeki alan yeterli olsaydı bile bu geometrinin, bakırın, elektriğin veya3D sığmanın kanıtı olmayacaktı.

Güncel310parçalı [KiCad inceleme projesi](../servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pro) korunur: önceki ERC0/DRC307, tamamlanmamış bağlantı grafiği783kenar. Yeni yerleşim/yol/fiziksel test yok. 56,1g bütçe ölçülmüş ağırlık değildir. Parmak sıkışması koruması ve gerçek dayanıklılık hâlâ açık; hedef tamamlanmadı.

Ayrı [KiCad inceleme kopyası](kicad-review/rehber-v12-servo.kicad_pro) aynı310parçayı ve önceki native yerleşim/yol/kenar kayıtlarını korur. Yeni mekanik üst görünüş yalnız `Dwgs.User` üzerinde X400/Y100mm noktasına ayrı çizildi. [Tam byte-kayıt kontrolü](kicad-byte-preservation.json) eski native kayıtların aynen kaldığını ve yalnız14çizim/metin eklendiğini doğrular. Bu çizim PCB açıklığı/keepout/düğme konumu/yerleşimi uygulaması değildir.
