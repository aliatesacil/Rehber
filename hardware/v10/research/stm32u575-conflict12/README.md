# Kalan12 çakışmanın grup hareketleriyle incelenmesi

Hedef **47 × 41 × 9,85 mm**, tek24mm asimetrik55/145mm kordon ve toka dahil **≤60g**;10,7mm karşılaştırması korunur.

**Yeni arama yerleşimi iyileştirmedi.** Önceki12 çakışma /60,812507 alan puanı korunur. Bütün197 girdinin250 hareketli+2 sabit fiziksel parçası ve304 üye/rezerv şekli,71 pin yakınlığı,7 aralık,3 sert çift, native bakır/kenar ve kamera/FPC/batarya/hoparlör/anten/karşı yüz/servis/düğme/montaj rezervleri korunmuştur. PCB'ye uygulanmadı; üretime uygun değildir.

Çakışma uçları,4000µm geometrik komşuluk ve işlevsel/aralık kapanışıyla103 girdi serbest,94 girdi sabit kaldı.180,021080665s arama **UNKNOWN**,41.320 conflict/346.230 branch/52.837 boolean verdi; hiçbir native seçenek domain'i boş değildir. UNKNOWN çözüm veya sığmazlık kanıtı değildir; sabitlenen94 girdi nedeniyle zaten yalnız koşullu bir dal denendi.

Önceki C++ aramasının yeni fork'u, işlevsel bağlantı gruplarını mevcut yön/yüzleriyle±300/1500µm kaydırma teklifleri ekler. Grubun her girdisi native origin/kenar, bütün pin diamond kuralları, tüm elektriksel aralıklar ve sert çiftlerle yeniden denetlenir. Esnek grubun merkez hedefi çoğunlukla yerel kaydırılır; kalan tekliflerde tam native alan kullanılır. Heuristik maliyet native alan puanı+999,75×çakışma sayısıdır; kabul ölçütü değişmez.

120s /seed47041989 /heat_scale1000 /maxflex96 ile **6,667,773 iterasyon**, **125 bağımsız önbellek denetimi** yapıldı. 333,997 grup kaydırma teklifinden88,718 kuralları sağladı,19,440 kabul edildi. 166,340 esnek tekliften52,955 kuralları sağladı,1,565 kabul edildi. Daha iyi ara kayıt0; final bağımsız denetimde önceki12/60,812507 durumuna eşittir. Sıfır çakışma bulunmadı; minimum12 veya global sığmazlık iddiası yoktur.

Bu deney, yalnız küçük grup kaydırmalarına ağırlık vermenin bu başlangıç/seed/süre altında yeterli olmadığını gösterir. Sonraki araştırma serbest alanı/bağlantılı grupları veya doğrulanmış fiziksel yerleşim mimarisini değiştirmelidir. Radyo karşı yüz rezervi, onaylı toprak/via/ısı alternatifi olmadan küçültülemez; kamera/FPC/batarya rezervleri de keyfî silinemez.

[Tam bağımsız denetim](checkpoint-audit.json), [koordinatlar](selected-full-hint.json), [görünüş](preview/full252-hint.png), [sınırlı dal kaydı](strict12-neighbor-4000-check.json). Giriş veri akışındaki **her** native seçeneğin geometrisi/rotasyonu/pinleri/origin hücreleri/diagonalleri/71çift/7aralık/3sert çift asıl modelle birebir karşılaştırıldı.197girdi/252parça/304şekil ve bütün hard kurallar finalde tekrar denetlendi.

İki arama işi terminalexit0 ile gözlendi; canlısolver bırakılmadı. Önceki4175 benzersiz kaynak hash'i aynen korunur. Native KiCad252parça/809pin-ağ/27sayfa/ERC0/DRC262/499açık bağlantı ve98.180bayt STM32 kamera kontrolü firmware değişmedi. Tam yollar/HDI/3D/yükseklik,≤60g,pilömrü, gerçekkamera/FPC/batarya, ısı/RF/GNSS, USB/flash, Türk eSIM/IMEI ve kamera besleme/JPEG/READ→OCR→ses/tam uyku portu açık; hedef tamamlanmadı.

Kaynaklar scripts/hardware/solve_v11_u575_conflict12_subset.py, scripts/common/anneal_v11_u575_conflict12.cpp, scripts/hardware/prepare_v11_u575_conflict12.py. Denetim `.tools/placement-python/bin/python scripts/hardware/check_v11_u575_conflict12.py`.
