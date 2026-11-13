# Tam 252 parçalı modelde yeni yön/yüz seçenekleri

Hedef **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordonun 55/145 mm kolları ve toka dahil **≤60 g**. [Son model görünüşü](final-preview/full252-hint.png), [son bağımsız denetim](refinement-count-audit.json), [ilk dal denetimi](checkpoint-audit.json), [üretici toprak/ısı incelemesi](manufacturer-ground-review.md).

Önceki tam252 modelindeki 22 çakışmadan sonra, çakışma uçları ve elektriksel komşuların native yön/yüz seçenekleri birlikte serbest bırakıldı. **81 değişken girdi /116 sabit** dal INFEASIBLE (35,634 s); geometrik komşular da eklenince **100 değişken/97 sabit** dal UNKNOWN (119,968 s). Bütün252 parçalar her iki dalda zorunludur. Sonuçlar sınırlı dal sonuçlarıdır; tüm ürünün sığmazlık kanıtı değildir.

Tüm197 girdi için native seçenekli C++ arama 22 →32 çakışma, 82,498717 →36,552751 alan puanı verdi. Alan iyileşirken sayı arttığı için bu aday seçilmedi. Seçenekleri bu adaydan sabitlenen ayrı CP araması bütün197 origin’i serbest bıraktı: **12 anında kaydedilen callback**, FEASIBLE/120,0335 s; seçilen checkpoint012 **19 çakışma/44,626449 puan**. Final19/44,997085; daha iyi callback korundu.

İkinci native seçenekli C++ aramada çakışma başına ağırlık 0,25 →10 olarak değiştirildi; üretim/geometri kuralları aynı kaldı. Ağırlıklı maliyet özgün puan +9,75×çakışma sayısıdır; puanlar karıştırılmaz. Sonuç **16 çakışma/55,149215 özgün puan**. Her C++ adayında tüm197 girdi/250 hareketli fiziksel üye tutuldu, cache/blame audit ve pin/aralık/kenar denetimleri geçti. Sadece amaç fonksiyonu değişti.

Bu16 adayının native seçenekleri sabit, tüm197 origin serbest CP devamı **FEASIBLE**; üç callback, final ve önceki adaylar bağımsız denetlendi. Seçilen **refine-count/checkpoint003: 14 çakışma / 62.677185 puan**. Final14/65,515427; daha iyi callback korundu. **22 →14 çakışma**, özgün puan82,498717 →62,677185.19 çakışmalı ayrı adayın alan puanı daha düşük; seçim önce çakışma sayısı, sonra alan puanıdır. FEASIBLE yumuşak çakışma amaçlı modelin sonucu; PCB sığması değildir.

**252 ürün parçası =250 hareketli üye +2 sabit parça;197 girdi/71 pin yakınlığı/7 elektriksel aralık/3 sert çift korundu.** Kamera/FPC/batarya/hoparlör/anten/servis/montaj rezervleri ve native bakır–kenar kuralları küçültülmedi. nRF9151 tam karşı yüz rezervi proje varsayımıdır; üretici zorunluluğu olarak sunulmaz. Katman/via/ısı alternatifi doğrulanmadan korunur.

**14 çakışmalı taslak GEÇERSİZ; KiCad’e uygulanmadı.** [Güncel native KiCad projesi](../stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro) ve elektriksel/copper geometri değişmedi: **252 parça/809 pin–ağ/27 sheet/ERC0/DRC262/499 açık**. Bu görseller bakır yolları veya 3D tam montaj değildir. Önceki 248 parçalı16 taslak ile tam252 model karıştırılmaz.

[STM32 USB/Android rota yazılımı](../stm32u575-usb-cdc/README.md) korunur; VID/PID1209:0001 sadece özel kurum içi test. Kamera/OCR/audio/hücresel ayar/güç portu, ürün USB kimliği, tam native yerleşim/yollar/HDI, Türkiye eSIM/IMEI/operatör, fiziksel GNSS/USB/ısı/kordon/ağırlık/pil testleri açık. Kasa dış CAD sınırları hedef ölçüdedir; tam elektronik uyumu/ölçülmüş60g/pil süresi doğrulanmadı. **Hedef tamamlanmadı.**
