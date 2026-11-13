# Dört katmanlı ince ana kart — üretime kabul edilmemiş inceleme adayı

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde 47 × 41 × 9,85 mm; tek asimetrik 24 mm kordon ve toka dahil 60 g hedefi korunur. Kordonda batarya yoktur.

KiCad: `rehber-v30-four-layer-main.kicad_pro`. Ana kart 295, batarya altı sağlık kartı 45, hareketli kamera kartı 65 referans içerir. Sağlık ve kamera projeleri pakette kendi klasörlerindedir. Mevcut firmware bu değişiklikle değiştirilmedi.

İki boş iç bakır katmanı kaldırıldı; dolu eski In4.Cu yeni In2.Cu oldu. Mevcut 60 bakır nesnesi, pad netleri, dolu alan geometrisi, 1522 pad/iz nesnesinin doğrudan bağlantı komşulukları ve iki konnektörün katman yasakları denetlendi. 293 footprint bloğu aynı; ikisinin yalnız keepout katman listeleri daraldı. Via uçları eşleme altında aynı. Bu topoloji kontrolü RF, empedans veya güç bütünlüğü onayı değildir.

Aday kalınlık 0,40 mm: dış bakırlar 35 µm, iç bakırlar 18 µm; dielektrikler 60/154/60 µm, iki maske 10 µm. KiCad dört bakır katmanını ve dokuz fiziksel katman girişini kaydedip geri okuyabiliyor. **Kesin malzeme, bitmiş kalınlık tanımı, kör/gömülü vialar, sertlik ve üretilebilirlik üretici tarafından onaylanmadı.**

[PCBWay](https://www.pcbway.com/capabilities.html) ve [JLCPCB](https://jlcpcb.com/capabilities/pcb-capabilities/) ince kartlar için ±0,10 mm kalınlık toleransı yayımlıyor. Genel tablolar bu özel istifin kabulü değildir. Önceki altı katmanlı 0,40 mm v29 ve onun +0,04 mm hesabı yalnız aday/varsayım olarak korunur; üretime seçilmedi. Ayrıntılar `manufacturing-screen.json` içindedir. Firmaya mesaj, dosya yükleme veya sipariş yapılmadı.

Aynı 2,15 mm alt datumunda 0,40 mm nominal kart, servo altında 0,10 mm proje boşluğu sonrası 0,30 mm monte parça yüksekliği bırakır. Yayımlanan +0,10 mm üst kalınlık ekranında bu bütçe **0,20 mm** olur. Sürekli 0–45° kamera taramasında konservatif pencere 225,88 mm² nominalden **292,14 mm²** üst ekrana büyür. Bütün R/RN/TP ve bazı çıplak portların toplam 259,08 mm² courtyard alanını bedelsiz silen aşırı iyimser koşullu modelde bile üst ekranda **23,37 mm² alan açığı** kalır. Bu, kullanılan sabit düzlem/servo rezerv modelinin sınırıdır; genel üç boyutlu imkânsızlık kanıtı değildir. Kart alt datumunun montaj toleransı bu hesaba dahil değildir.

`headroom-check.json` altı senaryo ve 53460 ara açı uygulama denetimini kaydeder. `all295-height-audit.csv` tüm ana referansları içerir: 57 eski, henüz yeterli olmayan yükseklik tahmini; **238 bilinmeyen yükseklik**. Ref önekleri gerçek yükseklik kanıtı sayılmaz. Görsel `preview/coupled-headroom.png` bakır görüntüsü değil, rezerv projeksiyonudur.

ERC hata 0, eski uyarı 4; şematik–PCB paritesi 0. **181 eski DRC ihlali ve 750 çizilmemiş bağlantı var.** U901 hâlâ F yüzünde servo izdüşümüne girer; yüz değiştirme/fanout yeniden çizimi yapılmadı. 165 ana courtyard gövde dışında kalır; pencere kesilmedi ve tam yerleşim yapılmadı. Bu PCB üretim dosyası değildir.

Tam sığma, kordonla 60 g, ağırlık dengesi, pil ömrü, Türkiye operatörü/IMEI kabulü, FPC, sıkışma kuvveti, dayanıklılık, ergonomi ve gerçek nabız/SpO₂ doğrulanmadı. Fiziksel numune yok. İnce kart tek başına bu hedefleri tamamlamıyor.
