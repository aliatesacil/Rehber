# Bilekten nabız ve SpO₂ — yeni gereksinim

22 Ekim 2026: Ergonomi, nabız ve saturasyon kapsamda. Mevcut 310 parçalı native devre incelendi; bu sensörler henüz kartta yok. Önceki servo/kamera, batarya gövdede, tek 24 mm kordon/55–145 mm kollar, 47 × 41 × 9,85 mm ve toplam ≤60 g hedefleri korunur.

Aday eşleşme **MAX86141 + MAX32664C**. Üretici [MAX32664 açıklamasında](https://www.analog.com/en/products/max32664.html) C sürümünü bilekten nabız/SpO₂ için, A sürümünü MAX30101/02 ile parmak uygulaması için ayırır. Tam sipariş kodu, algoritma firmware/lisansı ve referans optik tasarım doğrulanmadan BOM kesinleşmez. Ayrı LED/fotodiyotlar, beslemeler, hub, pasifler ve hareket girdisi de hesaba katılmalı; yalnız iki çipten ibaret değildir.

Bileğe bakan pencere, ışık sızdırmayan optik ayırıcı ve yumuşak temas halkası gerekir. Sabit aşırı sıkılık yerine bileğe göre ayarlanabilir kordon; cilde batan vida/metal kenar ve lokal sıcak nokta olmaması hedeflenir. Basınç, ter, farklı bilek çapları, cilt teması, sensör sinyali ve termal davranış numuneyle doğrulanmalıdır. Sensör uğruna 9,85 mm dışında gizli çıkıntı varsayılmadı.

[requirements.json](requirements.json) içindeki 15 × 6 × 3,5 mm optik alan yalnız araştırma kutusudur. Orada PCB ve diğer parçaların boş olduğu kanıtlanmadı; PCB penceresi/FPC, LED–PD aralığı, ışık yolu ve metal modem kapağıyla birlikte çözülmeli. Native PCB değiştirilmedi; mevcut sığma sorunu sürüyor. Yeni parçalar eklenince ağırlık ve pil bütçesi yeniden hesaplanmalı; önceki 57,4 g pilot bütçesi yeni sağlık donanımını içermez.

[VitalReadingGate.h](../../../../firmware/health/VitalReadingGate.h) üretici algoritmasından gelen sonuçlar için bağımsız geçerlilik katmanıdır. Ölçüm yok, kalitesiz sinyal, temas kaybı, hareket/servo/şarj veya 2 saniyeden eski veri halinde sayıları temizler. 2 saniye bir arayüz politikasıdır; klinik doğruluk ölçütü değildir. Sentetik SpO₂ formülü eklenmedi. Host testi ASan/UBSan ile geçti; LSan ptrace nedeniyle kapalı. Sensör sürücüsü, gerçek algoritma, STM32 ana döngü bağlantısı ve fiziksel ölçüm henüz yoktur.


## KiCad ve optik hacim kontrolü

[KiCad işlevsel bağlantı planı](architecture/wrist-vitals-functional.kicad_pro) yedi blok içerir. Blok port numaraları IC bacak numarası değildir; tamamlanmış şema, BOM veya PCB footprinti olarak kullanılmamalıdır. Kendi sembolleri dosyada gömülüdür ve tüm bloklar PCB/BOM dışında tutulur. Host I²C, hub–AFE SPI, kesme/reset, anahtarlanabilir besleme, üç LED ve iki PD bağlantıları ayrılır. Referans: [MAXREFDES103](https://www.analog.com/en/resources/reference-designs/maxrefdes103.html). AFE ana beslemesi 1,8 V; LED beslemesi 3,1–5,5 V gerektirir: [MAX86141](https://www.analog.com/en/products/max86141.html). Gerçek regülatör, bypass, pinler ve uygun GPIO tahsisi hâlâ tamamlanmalı.

[Optik araştırma kutusu kontrolü](optics-envelope/check.json), önerilen alanın mevcut kasa tabanında90 mm³, PCB düzleminde54 mm³ çakıştığını gösterdi. Batarya/kamera/servo rezerviyle bu kutuda çakışma yoktur. Bu sonuç sensörün bütünüyle sığdığını kanıtlamaz. Kasa optik penceresi ve PCB açıklığı/ayrı sensör kartı birlikte tasarlanmalı; mevcut310parça silinerek boş yer elde edilmedi. Bu kontrolün kapsamı diğer tüm bileşen ve kabloları içermez.

Üreticinin83MB tasarım ZIP dosyası HTTP/2 hatası ve iki HTTP/1.1 zaman aşımı nedeniyle alınamadı; şema/BOM/pinler doğrulanmış sayılmaz. Önceki manifest kontrolünde değişmiş dosyalar integration-audit.json içinde kayıtlıdır; bu aşama o dosyaları geri yazmadı.
