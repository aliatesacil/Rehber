# 47 × 41 × 9,85 mm için küçük kontrol entegresi incelemesi

**Ana 238 parçalı devre değiştirilmedi.** Bu ayrı KiCad kartı, mevcut TCA9539RTWR ile PCAL6416AEX1Z'nin gerçek lehim alanlarını ve işlevsel pin eşlemesini karşılaştırır. Üretime hazır bir devre değildir.

[KiCad projesi](compact-io-review.kicad_pro), [PCB](compact-io-review.kicad_pcb), [pad–işlev–ağ eşlemesi ve kontrol sonuçları](review.json), [görünüş](preview.png).

NXP SOT1895-1'in 3. sayfasına göre 0,4 mm adım, 0,25 × 0,25 mm bakır/pasta alanları ve 0,32 × 0,32 mm maske açıklıkları işlendi. Veri sayfasının 5. sayfasındaki **EX1** üstten görünüş kullanıldı; EV BGA pin dizilişi farklıdır. B2 boştur. İki besleme pedi MCU_3V3'e, ADDR toprağa eşlenir. 16 GPIO'nun işlevi korunur; kullanılmayan üç çıkışta mevcut düşük tutma davranışı gereklidir.

KiCad ile 24 yeni padin ölçüsü ve ağ eşlemesi kontrol edildi. Kartın DRC sonucu 0 ihlal / 5 açık bağlantıdır; **yol çizilmedi**. Sadece U101'in kendi pad çiftlerine 0,15 mm aralık tanıyan koşullu kural vardır; yolların/viaların kuralları gevşetilmedi. Courtyard kutuları arasındaki fark yaklaşık 17,9 mm²'dir. Bu hesaba kaçış viaları, yakın bypass kondansatörleri veya yolların ayırdığı alan dahil değildir.

**Seçim için açık işler:** iç padlerden kaçış, 0,08 mm maske köprüsü için üretim kabulü ve C101/C102 yakın besleme yerleşimi. Mevcut 0,6/0,3 mm çap/delik viaları 0,4 mm pad dizisinin ortasına uygun değildir. HDI veya daha ince yollar değerlendirilmeden tam sığma çıkarımı yapılamaz.

**Mevcut firmware bu adaya uygun değildir.** Eski I²C adresi 0x74, adayın toprağa bağlı ADDR adresi 0x20'dir. NrfBoardPins, NrfExpander ve Esp32NrfBoard adres denetimleri birlikte değişmelidir. Temel 0–7 yazmaçları aynı işlevleri taşır; ek Agile I/O yazmaçları da başlangıçta ve arıza denetiminde ele alınmalıdır. Açılış/reset sonrası yönler giriş, çıkış latch'leri 0xFF, polarite 0x00; dahili pull'lar kapalı, çıkış modu push-pull, kesmeler maskelidir. Güvenli latch yönlerden önce yazılmalı; I²C hatasında dış RESET düşükte tutulmalıdır. Bu varyant için firmware/gerçek donanım testi yapılmadı.

Kaynaklar: [NXP veri sayfası Rev7.1](https://www.nxp.com/docs/en/data-sheet/PCAL6416A.pdf), [SOT1895-1 paket ve lehim alanı](https://www.nxp.com/docs/en/package-information/SOT1895-1.pdf), [güncel ürün sayfası](https://www.nxp.com/products/PCAL6416A). Paket sayfa 2–3 ve pin dizilişi sayfa 5 görsel olarak incelendi. Fiyat/stok, pil tasarrufu veya fiziksel üretim kabulü iddia edilmez.
