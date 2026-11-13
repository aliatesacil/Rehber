# Tam 248 parçalı yerleşim: her aday kaydedilerek yeni arama

Hedef **47 × 41 × 9,85 mm**, kordon/toka dahil **≤60 g**. [Ön/arka taslak](preview/full248-hint.png), [bağımsız denetim](checkpoint-audit.json), [sonuç](fixed-options-check.json).

Önceki 97427 oturumu bu turda araç tarafından `Unknown process id` döndürdü. Sonuç dosyası oluşmadı; eski logdaki 16 amaç değerinin konumları bulunmuyor ve doğrulanmış sonuç sayılmıyor. Bu ayrı arama son doğrulanmış 25 çakışmalı adaydan başladı. Her callback anında 193 girdinin konumlarını, bağımsız denetimini ve kaynak hashlerini atomik kaydetti. Yeni oturum 79728 terminal exit 0; FEASIBLE, 120,0668 s solver / 120,1516 s solve toplamı. Dış 160 s sınırı işlemi sonlandırmadı. 2 worker, seed 47041985, repair_hint=false, hint_conflict_limit=100. Önceki başarısız oturumun durma nedeni bilinmiyor; yeni ayarlara nedensel başarı atfedilmiyor.

**Tüm 248 parça zorunlu:** 246 hareketli parça / 193 serbest origin ve 2 sabit ürün parçası; önceki native seçenekler sabit. 66 pin yakınlığı, 7 elektriksel aralık, 3 sert çakışmazlık çifti, kenar/bakır sınırları, kamera/FPC/batarya/hoparlör/radyo karşı yüz rezervleri korunur. Parça eksiltilmedi; bağlantı, ayak izi veya KiCad bakırı değiştirilmedi. Bu bir üretim/3D/RF veya global sığmazlık kanıtı değildir.

9 callback, final sonuç ve best-checkpoint yeniden bağımsız denetlendi. Solver amaç değişkeni gerçek çakışma sayısını bazen fazla sayabilir; her saved adayın gerçek çakışmaları ayrıca hesaplanır. Seçim önce gerçek çakışma sayısı, sonra aynı sayıda daha düşük alan puanıdır. **checkpoint-009: 16 çakışma / 45,699244 puan**. Final da 16 çakışmalı, fakat 48,410163 puan; bu nedenle callback seçildi. Başlangıç **25 / 22,399417**. **Sayı azaldı, alan puanı kötüleşti; genel olarak daha iyi veya sığan bir tasarım olduğu iddia edilmez.** Eski düşük alanlı 25 aday korunur.

Modelin sıfır çakışmalı kabul koşulu korunur. Yeni 16 çakışmalı aday **GEÇERSİZ; PCB'ye uygulanmadı**. [Güncel KiCad](../stm32u575-neighbor-release/full-candidate/rehber-v11-u575-3v3.kicad_pro) 248 parça / 799 pin–ağ / ERC 0 / DRC 262 / 499 açık durumunda. Renderer bütün 246 hareketli parçayı, 2 sabit parçayı, karşı yüz rezervlerini ve 16 çakışmayı gösterir; ortak XY görünüşünde arka yüz aynalanmaz, yollar çizilmez.

Bu kaydedilmiş aday, sonraki yerleşim iyileştirmesinde konumları ve çakışan komşuları incelemeyi sağlar. Sıfır çakışma, native yollar/HDI, tüm 3D montaj, fiziksel toplam ağırlık/pil ömrü ve tam yardımcı bileklik yazılımı hâlâ açık. Önceki STM32 modem/GPS, ESP32/Nordic/Android kaynak ve derlemeleri korunur.
