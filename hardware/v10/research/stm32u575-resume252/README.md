# Tam 252 parçalı yerleşimin yeniden aranması

Güncel gövde hedefi **47 × 41 × 9,85 mm**, tek asimetrik 24 mm kordonun 55/145 mm kolları ve toka dahil **≤60 g**. Önceki 10,7 mm çalışma korunur. [Yeni görünüş](preview/full252-hint.png), [bağımsız denetim](checkpoint-audit.json), [seçilen koordinatlar](selected-full-hint.json).

**Çakışma sayısı 13 → 12; özgün alan puanı 64,217027 → 60,812507.** Seçilen kayıt anneal/checkpoint-10.json'dur. Önceki adaya göre 91 native yön/yüz seçimi ve 189 konum değişti. **12 çakışma geçersizdir; PCB'ye uygulanmadı.** Bu görünüş bakır yollarını, tam 3D montajı veya fiziksel sığmayı göstermez.

Model 197 zorunlu girdiyi, 250 hareketli ve iki sabit ürün parçasını içerir. **304 parça/rezerv şekli**, aynı isimli yol rezervleri dahil ayrı korunur. Kamera, FPC, batarya, hoparlör, anten, radyo karşı yüz, servis, düğme ve montaj rezervleri küçültülmedi. 71 pin yakınlığı, 7 elektriksel aralık, 3 sert çift ve native bakır–kenar kuralları bütün adaylarda korundu.

İlk 13 çakışmalı başlangıç sabit-hint probunda denetlendi; OPTIMAL/13 yalnız bu sabit durum için geçerlidir. 276.805 adlandırılmış değişkenin tam ataması kaydedildi. Sonraki tam modelde bu değerler hint olarak kullanıldı; konumlar ve native seçenekler sabitlenmedi. Çakışma üst sınırı13, daha kötü adayları dışlar ve bütün daha iyi adayları korur. Dört worker ile LNS araması 240,656 saniyede FEASIBLE/12 verdi; iki callback ve final ayrı denetlendi. Sonucun özgün alan puanı62,470883.

12 çakışmalı callback için ayrı sabit-hint probu OPTIMAL/12 verdi; genel optimum değildir. Tam atama ile dört worker/300,367 saniyelik ikinci arama FEASIBLE/12, özgün alan64,437616 verdi. İkinci sonuç önceki12 kaydından daha iyi değildir. İki tam aramanın alt sınırı0; sıfır çakışmalı çözüm bulunamadı. Global sığmazlık veya minimum12 kanıtı yoktur.

Parça düzeyindeki C++ araması, ilk tam aramanın12 çakışmalı final durumundan başladı. Bütün197 konum/native seçenek hareket edebilir; bir çakışmaya1000 ağırlık verildi. Bu yaklaşık amaç, bağımsız kabul ölçütünü değiştirmez. 120 saniye, seed47041988, heat_scale1000 ve maksimum96 girdilik esnek grup ile **8.248.696 iterasyon**, 160 önbellek denetimi ve10 ara kayıt üretildi. 412.151 esnek teklifin35.386'sı geometrik/elektriksel kontrollerden geçti,8'i kabul edildi. Her ara kayıt ve final bağımsız Python denetiminden geçti. Seçim önce çakışma sayısı, sonra özgün alan puanı üzerinden yapıldı; yalnız ağırlıklı C++ maliyetine güvenilmedi.

C++ girişindeki **her native seçeneğin bütün parça/rezerv dikdörtgenleri**, origin hücreleri, kenar diagonalleri, geçerli rotasyonlar ve pin noktaları asıl modelle karşılaştırıldı. 71 pin çifti/7 aralık/3 sert çift ve seçilen304 şekil veri akışında da birebir denetlendi. CP callback'lerinde304 şeklin koordinat/yüzü native seçeneğin asıl geometrisiyle eşleşmek zorundadır; daha önce tanımlanan isim birleştirme hatası burada kabul edilmez.

12 çakışmalı başlangıçtan çakışma uçları, geometrik komşular ve işlevsel/aralık bağlantıları birlikte serbest bırakıldı. 88 serbest/109 sabit girdi dalı INFEASIBLE/111,789 saniye; 105 serbest/92 sabit dal UNKNOWN/150,027 saniye. Bütün252 parça her dalda bulunur. INFEASIBLE yalnız belirtilen sabit konumlar altında geçerlidir; UNKNOWN bir karar değildir. Bu dallar genel ürünün sığmazlık kanıtı sayılmaz.

[Native KiCad](../stm32u575-usb-vbus/full-candidate/rehber-v11-u575-usb-vbus.kicad_pro) değişmedi: **252 parça / 809 pin–ağ / 27 sayfa / ERC0 / DRC262 / 499 açık bağlantı**. [98.180 baytlık STM32 kamera kontrolü hedefi](../stm32u575-camera-control/README.md), önceki DMA ve USB/Android kaynakları korunur. Kamera besleme/JPEG ayarları/READ→OCR→ses ve tam düşük güç portu hâlâ açıktır. USB1209:0001 yalnız özel kurum içi testtir.

Tüm işler terminal durumuyla denetlendi; canlı solver bırakılmadı. Önceki4.108 benzersiz hash korunur. Tam yollar/HDI/3D/yükseklik, gerçek kamera/FPC/batarya seçimi, ısı/RF/GNSS, fiziksel USB/flash/cihaz, Türkiye eSIM/IMEI, ürün kimliği, ≤60 g ve pil ömrü doğrulanmadı. Hedef tamamlanmış değildir.

Arama komutları ve parametreler solver-check.json kayıtlarında; kaynaklar scripts/hardware/search_v11_u575_resume252.py, scripts/hardware/solve_v11_u575_resume252_subset.py, scripts/hardware/prepare_v11_u575_resume252.py ve scripts/common/anneal_v11_u575_resume252.cpp'dedir. Denetim: `.tools/placement-python/bin/python scripts/hardware/check_v11_u575_resume252.py`; görünüş: `.tools/placement-python/bin/python scripts/hardware/render_v11_u575_resume252.py`.

[OR-Tools9.14 parametre kaynağı](https://github.com/google/or-tools/blob/v9.14/ortools/sat/sat_parameters.proto), use_lns_only seçeneğini deneysel olarak tanımlar. Burada search mode olarak kullanılması optimum veya fiziksel uygunluk iddiası sağlamaz.
