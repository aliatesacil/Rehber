# Batarya gövdede / HDI üretim kontrolü — 30 Ekim 2026

Batarya, servo ve kapalı kamera tamamen ana gövdede kalacak. Kapalı gövde hedefi 47 × 41 × 9,85 mm, kordon ve toka dahil ağırlık sınırı 60 g. Kordona batarya taşınması kabul edilmiyor.

Mevcut batarya CAD rezervi 19 × 28 × 7,1 mm; konumu [1,9; 2,9; 1,81] mm. Dış gövde kutusunun içinde kalır ve üstü Z=8,91 mm'dir. Dış Z sınırına kalan 0,94 mm; kapak, hücre şişmesi, yalıtım veya montaj için doğrulanmış boşluk değildir. Hücre üreticisinin azami ölçüleri, şişme payı ve tam montaj kontrolü açık.

## Üretim kararı

[v49 KiCad](../core-power-routing/host/rehber-v49-core-power.kicad_pro) ve incelenmiş geometri değiştirilmedi. Kart elektriksel araştırma adayı olarak korunur; üretime hazır değildir.

[JLCPCB'nin özel HDI tablosu](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq) bitmiş kart için en az 0,5 mm, gömülü via iç çekirdeği için en az 0,30 mm bildiriyor. Mevcut native kart 0,4 mm; çekirdeği 0,154 mm. İki sınırı da sağlamıyor. Genel FR4 sayfasındaki 0,4 mm seçeneği bu HDI yapısının üretim onayı sayılamaz.

Native tanımdaki diğer kalınlıklar korunup yalnız çekirdek 0,30 mm yapılırsa katman toplamı 0,546 mm olur. Bu yalnız aritmetik kontroldür; sipariş verilebilir stack değildir. PCB kalınlığını değiştirmek, önceki mekanik kontrollerin geçerliliğini kaldırır. Gövde sessizce büyütülmedi; 0,25/0,10 mm via için yerel kurallar uygulanmadı.

[Hiberxen sayfası](https://hiberxen.com/hdi-pcb-capabilities/) dört katmanda 0,4 mm listeliyor; ancak tablo başlığı Rigid-Flex, mevcut laser/gömülü via/dolgu birleşimine açık onay yok. [Juehui arama sonucu](https://www.szjhpcba.com/en/proview-59.html) ince HDI adayı gösterdi; asıl sayfa alınamadığı için doğrulanmış üretim kapasitesi kabul edilmedi. İnce HDI'nin her üreticide imkânsız olduğu sonucuna varılmıyor.

Bir sonraki PCB adımı uyumlu ince HDI stack bulmak veya daha kalın kartla yeni bir mekanik aday türetmek. Batarya gövdede tutulacak. Bütün ürünün sığması, 60 g, pil ömrü ve fiziksel işlevleri henüz doğrulanmadı.

Hesap ve kaynak hash'leri: [audit.json](audit.json). Tekrar çalıştırma: `python3 scripts/hardware/audit_body_battery_hdi_v50.py`. v49 checkpoint'inin sekiz teslim/rapor dosyası hash ile kontrol edildi; bu adımda bütün arşivin yeniden üretimi iddia edilmiyor.
