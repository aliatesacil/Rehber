# Tam 252 parça ve 304 şekille ortak konum/yön/yüz araması

Hedef **47 × 41 × 9,85 mm**, tek asimetrik24 mm kordonun55/145 mm kolları ve toka dahil **≤60 g**. [Görünüş](preview/full252-hint.png), [bağımsız denetim](checkpoint-audit.json), [seçilen aday](selected-full-hint.json). **13 çakışmalı model GEÇERSİZ; PCB’ye uygulanmadı.** Bu görsel bakır yolları ve tam3D montajı göstermez.

Önceki14 çakışmalı tam252 aday yeniden okundu; 3777 korunmuş dosyanın hash’i eşleşti. Tek parça hareketi için18 yerel dal, ardından2–8 değişken girdili6 geometrik grup denendi. INFEASIBLE/INFEASIBLE_EMPTY_DOMAIN; diğer parçalar sabitken çözüm yok. Bütün252 parça ve197 konum kayıtlarında korunur. Bu sınırlı sonuçlar tam ürünün sığmazlık kanıtı değildir. Etkilenmeyen parçaların çakışmaları her kayıtta açıkça geçersiz kalır.

Yeni tam yön/yüz modelinin ilk iki deneyinde aynı isme sahip bazı yol rezervleri dictionary anahtarında birleşti. **304 şekilden37 yol rezervi** (U401:15,U501:7,U708:15) eksik modellenmişti. Bağımsız denetim45 gerçek çakışmayı34 hedef fonksiyonuyla karşılaştırıp adayı reddetti. [Kök neden denetimi](encoding-defect-check.json). Bu deneyler yalnız hata tanısı olarak saklanır ve seçimden çıkarıldı; hiçbir PCB/üretim/uyum kanıtı değildir. Önceki fizikselmodel, nativePCB, firmware ve14 kaydı değişmedi.

Düzeltilmiş model her şekli tür+index+ref ile ayrı tutar; **250 hareketli fiziksel üye +54 karşı yüz/yol/via rezervi =304 şekil**, buna2 sabit ürün parçası eklenince252 fiziksel parça. Her çözümde modelin304 koordinat ve yüzü native seçeneklerin asıl şekilleriyle karşılaştırılır, ardından bağımsız tam geometri/pin/aralık/bakır–kenar denetimi yapılır. Hiçbir parça isteğe bağlı değildir. Kamera/FPC/batarya/hoparlör/anten/radyo karşı yüz/servis/düğme/montaj rezervleri küçültülmedi.

**197 girdinin konumu, native yön/yüz seçimi birlikte değişken**; orijinal region ve izinli yüzler yine bağlayıcıdır. İlk tam arama FEASIBLE/120,189 s,20 callback, final15 çakışma77,023722; önceki14 daha iyi.14 hedef fonksiyonu üst sınırı eklenen ayrı dal120,084 s UNKNOWN. Bu üst sınır doğrulanmış başlangıç14’ten kötü adayları dışlar, daha iyi/sıfır adayları korur; bir yön/yüz sabitlemesi değildir.

İki ayrı sabit-hint probe,304 şekilli modelin önceki14 başlangıcıyla OPTIMAL olduğunu gösterdi. Bu yalnız sabit başlangıç denetimidir; genel model optimumu değildir. İkinciden **276805 adlandırılmış değişkenin** tam başlangıç ataması kaydedildi. Sonraki aramada bu değerler yalnız hint olarak kullanılır; değişkenler sabitlenmez. Tüm native seçimler/konumlar değişken, hedef fonksiyonu≤14.

Son dal FEASIBLE/120,143 s; **iki atomik callback ve final** bağımsız denetlendi. **Seçilen checkpoint002: 13 çakışma/64.217027 özgün puan**. Önceki14/62,677185’e göre sayı azalırken alan puanı arttı; seçim önce sayı, sonra alan. **18 native seçenek,133 origin değişti.** Alt sınır0; global optimum/sığmazlık kanıtı yok. FEASIBLE, yumuşak çakışmalı optimizasyonun sonucu; sıfır çakışma kabul koşulu korunur.

[Alan ön kontrolü](area-screen.json) sadece gerekli alan sınırıdır. Parça bazında union toplamları, mevcut parçalar arasındaki çakışmayı çift sayabilir; oranlar gerçek kaplama ve matematiksel alan farkı kullanılabilir kesintisiz boşluk değildir. Bu kayıt yollar/ısı/HDI/3D sığma kanıtı vermez.

**71 pin yakınlığı/7 elektriksel aralık/3 sert çift korunur.** [Native KiCad](../stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro) hâlâ252 parça/809 pin–ağ/27 sheet/ERC0/DRC262/499 açık.13 taslağı uygulanmadı; üretime hazır değil. [Korunan USB/Android rota yazılımı](../stm32u575-usb-cdc/README.md) değişmedi; USB1209:0001 yalnız özel kurum içi test.

Tam native yerleşim/yollar/HDI/3D montaj, STM32 kamera/OCR/audio/hücresel ayar/güç portu, Türkiye eSIM/IMEI/operatör, ürün USB kimliği ve fiziksel GNSS/USB/ısı/kordon/≤60g/pil testleri açık. Kasa dışCAD sınırları hedef ölçüdedir; elektroniklerin tam sığdığı, ölçülmüş60g veya pil ömrü doğrulanmadı.10,7 mm karşılaştırma paketi korunur. **Hedef tamamlanmadı.**
