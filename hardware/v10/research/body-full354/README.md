# Güncel354 parçayla gövde alanı ve kamera altı boşluk

24 Ekim 2026. Bu çalışma, v24 kristal eklenmiş **gerçek354 referanslı devreyi**, önceki310 parçalı yerleşim modeline taşır. Alan eksikliği hesabının yalnız310 parçaya dayanması düzeltilmiştir. [Elektrik projesi](../wrist-vitals/crystal/rehber-v24-health-crystal.kicad_pro) ve mekanik parçalar değiştirilmedi. Kapalı47×41×9,85mm, kordon/toka dahil60g; batarya/servo/kamera ana gövdede koşulları korunur.

## Alan sonucu

| Aynı devralınmış alt-kart izdüşüm modeli | Alan |
|---|---:|
| Eski310 elemanın minimum üye + gölge alanı | 1582,267306mm² |
| Yeni44 sağlık elemanının native avlu alanı | 127,804324mm² |
| Güncel354 için minimum toplam | 1710,071630mm² |
| İyimser alt-kart F+B alanı | 1272,251250mm² |
| Korunan nRF toprak gölgesinin servo bakır alanıyla koşullu paylaşımı | 148,687616mm² |
| Gerekli alan açığı | **289,132764mm²** |
| Önceki100 dirençli üst-kart çalışmasının iyimser taşınabilir alanı | 146,329140mm² |
| Üst kart/bağlantı alanını ücretsiz saysak bile kalan açık | **142,803624mm²** |

OR-Tools alan gevşetmesi **INFEASIBLE**. Yerleşim koordinatı araması yapılmadı; bu devralınmış modelin koordinatlarını kaydırmak yeterli değildir. Yeni44 avlu, KiCad'dan çizgi kalınlığı dahil okunmuş, dışa mikron yuvarlaması ve önceki4µm arama payı uygulanmıştır. İkinci denetleyici native dosyanın S-ifadelerinden aynı ölçüleri bağımsız hesaplar. `health-reservations.csv` parça bazında ölçüleri içerir.

Eski255 grup/girdi, bütün104 yakınlık/7ayırma/3sert kural, sabit rezervler ve nRF'nin tam gölgesi korunur;44 yeni girdiyle299 girdi vardır. Yeni sağlık parçalarına, yalnız bu **iyimser alan gevşetmesinde**, her iki yüz ve iki dönüş izni verilir; yeni yükseklik/optik pencere/yerel yollar/gölgeler iyimser biçimde eksik bırakılır. Buna rağmen açık kalır. Bu seçenekler fiziksel yerleşim izni veya tamamlanmış koordinat modeli değildir.

**Sonuç bütün olası gövde içi mimarilerin imkânsız olduğu anlamına gelmez.** Model halen tarihsel katlanmamış kamera/FPC izdüşümlerini taşır. Gerçek katlanma,3D istif veya farklı bağlantı/servo mimarisi bu alanları değiştirebilir. Bu nedenle289mm², bitmiş cihazın ölçülmüş boşluk açığı değildir; belirtilen izdüşüm modelinin gerekli alan açığıdır.

## Üst kartın gerçek elektrik sınırı

`upper-resistor-netlist-cut.json`, önceki çalışmanın100 aday direncini güncel netlistte ayırır. Üst ve alt devre arasında **126 farklı galvanik ağ** kesilir. Ek çoğullayıcı/izolasyon olmadan en az126 ayrı iletken gerekir; besleme/toprak için akım kapasitesi veya yedek pinler bunun üzerine gelebilir. Bu sayı hazır konnektör seçimi değildir. Tam uç listeleri dosyadadır; bağımsız denetleyici her iki taraftaki referans/pin kümelerini yeniden karşılaştırır.

Bu100 direncin aynı-yüz yakınlık grafiğine uyması, taşınmalarının sinyal bütünlüğüne uygun olduğunu kanıtlamaz. Seri sonlandırma, reset/enable/ADC gürültüsü, kaçaklar ve kaynak yakınlığı ayrıca incelenmelidir. Ne üst karta parça taşındı ne126 hatlık FPC/konnektör/dönüş yolu/tutucu alanı kazançtan düşülmeden tasarım tamamlandı sayıldı.

## Kameranın altındaki3D alan

Güncelv19 `moving.stl` ağının tüm köşeleri için menteşe etrafındaki z(θ) ifadesinin uçları ve analitik türev sıfırları denetlendi. Z, üçgen üzerinde doğrusal olduğundan **0–45° sürekli aralığındaki rijit ağın** alt sınırı3,65mm'dir; yalnız dört örnek açı kontrol edilmedi. Mevcut PCB referans yamasının üstü2,75mm'dir. Arada0,90mm bulunur;0,10mm nominal açıklıkla, lehim dahil en çok0,80mm yüksek bir parça bu rijit hareketli ağın altında kalabilir.

Bu küresel z sınırı, parçanın kasa duvarları/sabit desteklerle çakışmadığını, optik işlevi veya tam kartın oradan geçtiğini kanıtlamaz. Esnek koruma/kablo, servo aktarması, tutma, tolerans, esneme ve montaj halen ayrı kontrol gerektirir. Kamera/FPC rezervleri bu kanıtla otomatik silinmedi.

İzdüşümden yalnız `CAM_BODY` rezervinin tamamen çıkarılması, en fazla75,34mm² koşullu alan açar. Üst direnç alanını ve bu75,34mm²'yi ücretsiz saysak bile67,463624mm² açık kalır. Üç kamera/FPC rezervinin tümünün çıkarılmasının tavanı198,93375mm²'dir; **bu işlem uygulanmadı ve kablo tasarımı olmadan uygulanmamalıdır**.

## Servo seçeneği ve sonraki tasarım kararı

[Üretici PA030120-01 sayfası](https://en.pz-servos.com/products_detail1/7.html),13,5×6,2×16mm/1,7g ve2,8–4,2V bir döner servo listeler. Nominal düz yatırılmış gövde izdüşümü216mm², mevcut lineer servo gövdesi318mm²'dir. Aradaki102mm² fark; mil, kol, bağlantı, koruma ve kabloların kapladığı alanı içermez, elde edilmiş kart alanı değildir. Yeni servo seçilmedi; üreticinin ölçü çizimi sertifika hatası nedeniyle doğrudan alınamadı.333Hz desteği, montaj toleransları, aktarma, enerjisiz tutma ve sıkışma kuvveti bilinmiyor. Mevcut servo firmware profili bu parçaya uygulanmadı.

Bir sonraki yerleşimin önkoşulları: gerçek dinamik kamera-FPC yolu ve sabit bağlantı yeri; yükseklik kapılı kart bölgeleri; üst-kart için kesin net/bağlantı/sinyal planı; montajı doğrulanmış küçük servo/aktarma seçimi. Bunlar çözülmeden aynı alt-kart koordinat aramasını tekrarlamak veya avluları keyfen küçültmek hedefi karşılamaz. Fiziksel sıkışma güvenliği, dayanıklılık, ergonomi, toplam kütle, pil ömrü ve gerçek nabız/SpO₂ ölçümü tamamlanmış değildir.
