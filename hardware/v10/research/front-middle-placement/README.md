# Ön yüz orta bölge yerleşimi — önceki yakınlık koşulları

**206 gerçek footprint içeride / 48 dışarıda; üretim kartı değildir.** Önceki 205/49 yerleşimine göre net bir parça daha sığdı. 254 geometrinin/netin korunduğu ve içerideki 903 padin kart sınırları içinde olduğu kontrol edildi. Aynı yedi kristal/GNSS, 30 güç, 16 kamera çifti ve altı LTE kondansatörü koşulu sağlanır.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Görünüş](joint-placement/preview.png) · [Native kontrol](joint-placement/readback-check.json) · [Farklar](refinement-check.json).

**Bu sonuç yeni MCU besleme koşullarını sağlamaz.** [Sonraki inceleme](../mcu-bypass-placement/README.md), yedi kondansatörü daha zorunlu yapar. Buradaki dokuz MCU pin çiftinden hiçbiri yeni yakınlık ve aynı yüz koşullarını birlikte karşılamaz. Daha yüksek parça sayısı tam veya çalışır devre kanıtı değildir.

120 saniyelik CP-SAT aramasında 128 giriş sabit, ön yüz orta bölgeye dokunan 28 giriş hareketli tutuldu. 99 yerine 100 ek R/C yerleşti. [Özgün arama ve sabit giriş denetimi](../functional-neighborhood/neighborhood-front-middle-check.json), önceki problem baytlarının değişmediğini kontrol eder. Sonuç FEASIBLE; optimum kanıtlanmadı. Aktif elektrik kartı ve önceki 205/49 incelemesi değiştirilmedi.

Kalan 48 footprint, 45 R/C ve üç kesin arayüz footprint'idir. Kamera/anten/arayüz seçimi, tüm yükseklikler, yollar, 60 g ve fiziksel çalışma açık kalır.
