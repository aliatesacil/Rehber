# Devam eden tam parça yerleşim araması

Gövde hedefi **47 × 41 × 9,85 mm**, tek geniş asimetrik kordon/toka dahil **≤60 g**. Önceki doğrulanmış aday [25 çakışma / 22,399417 puan](../stm32u575-radio-flex/README.md); KiCad devresi değiştirilmedi.

Bu deney bütün 193 girdinin konumunu serbest bırakır ve mevcut native yön/yüz seçeneklerini sabit tutar. **246 hareketli parça + 2 sabit ürün parçası = 248 parça** zorunludur. Sabit rezervler, native bakır/kenar sınırları, 66 pin yakınlığı, 7 elektriksel boşluk ve 3 zorunlu çakışmama çifti korunur.

Diğer parça çiftlerinin çakışmaları yalnız araştırma amaçlı optimizasyon maliyeti olarak sayılır. Sıfır olmayan çıktı kabul edilmez ve PCB’ye uygulanmaz. Sabit yön seçenekli bir dalın sonucu genel sığmazlık kanıtı değildir. Çakışma sayısını azaltmak alan puanını artırabilir; ikisi ayrı raporlanacaktır.

**İşlem henüz sona ermedi.** `fixed-options.log` içinde çözücünün son ara amaç değeri **16**; bu adayın konumları henüz işlem sonu raporuna yazılmadı ve bağımsız denetim tamamlanmadı. Bunu doğrulanmış 16 çakışmalı yerleşim veya tam sığma olarak kullanmayın. Yalnız 120 saniyelik istenen arama bütçesine rağmen oturum son durum vermedi; aynı canlı süreç bekleniyor, yeniden başlatılmadı.

Çalıştırılan kaynak: `scripts/hardware/solve_v11_u575_soft_packing.py`. Sonuç sonrası bağımsız kontrol ve çizim kaynakları hazırlanmıştır: `check_v11_u575_soft_packing.py`, `render_v11_u575_soft_packing.py`. Bunların hazır olması kontrolün geçtiği anlamına gelmez. Bu aşama henüz dondurulmuş/teslim ZIP’ine alınmış değildir.

Tam yollar, STM32 uygulaması, HDI üretici kabulü, gerçek montaj/optik/anten uyumu, ağırlık/pil ömrü ve Türkiye IMEI/eSIM/operatör kabulü açık. Fiziksel test yapılmadı.
