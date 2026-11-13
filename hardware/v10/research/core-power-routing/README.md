# Yerel VDD11 beslemesi ve kapasitör dönüşleri — v49

[KiCad projesi](host/rehber-v49-core-power.kicad_pro) · [İç katman çizimi](preview/core-power-routing.png) · [Bağımsız kontrol](native-check.json) · [HDI gereksinimleri](hdi-process-requirements.json).

U201'in **A17/K2 VDD11 uçları ve C1111–C1114 kapasitörlerinin birinci uçları** aynı gerçek bakır ağda bağlandı. Dört kapasitörün toprak dönüşleri RF toprağı U901.105 referansına bağlı. Bu, MCU'nun giriş beslemesini veya çalıştığını doğrulamaz.

21 iz ve 12 via eklendi: 8 dış lazer, 3 In1–In2 gömülü, 1 tam geçişli. 512 eski bakır öğesi aynen kaldı; toplam 545. 284 footprint, 1444 pad sözleşmesi, bütün parça konumları ve alanları korundu. Dört katman / 0,4 mm kart ve mevcut kurallar değiştirilmedi.

## Kontroller

Yeni bakırda ayrıntılı native DRC **0**. Kaynağın 334 DRC ihlalinin tür/nesne UUID imzaları aynen kaldı. Bütün ana kart **334 DRC / 705 native ratsnest** içeriyor; tamamlanmış değil. ERC **0 hata / 4 eski uyarı**, şema eşleşmesi **0**. Eski fiziksel pad UUID bağlantı gruplarında bölünme yok. Grafikte iz bakırının, delikleri korunmuş doldurulmuş GND poligonlarıyla teması da kullanılır.

Bağımsız en küçük paylar: yabancı bakır **0,208478 mm**, delik kenarları **0,261411 mm**, uygulanabilir iz/via keepout **0,207989 mm**, dış via halkası–azami gövde + XY yerleşim payı **0,204989 mm**, dış via halkası–paste **0,207944 mm**. Diğer parçaların courtyard'larıyla halka örtüşmesi yok. MCU için üretici azami 4,21 × 3,97 mm gövdeye 0,05 mm XY payı kullanıldı. Gömülü vialar dış katmana çıkmaz. Üretici DFM ve gerçek montaj henüz doğrulanmadı.

İki gerçek CAD hata denemesi yapıldı ve doldurma tekrarlandı: A17 besleme izi silindiğinde uç ayrılır; C1113 toprak dönüşündeki tam geçişli via B–In2 lazer via'ya çevrildiğinde toprak referansından ayrılır. Her ikisinde native ratsnest **705 → 706**. Bu fiziksel arıza güvenliği testi değildir.

## Kısa yerel yollar ve üretim sınırı

Uzak ortak geçişe dolanan ilk aday yerine üç yerel gömülü geçiş kullanıldı. Çizilmiş iz merkezlerinden A17→yakın 2,2 µF yolu **2,702 mm**, K2→yakın 2,2 µF yolu **3,331 mm**; 100 nF yolları **1,407 / 3,560 mm**. Via yüksekliği eklenmedi; grafikte uçlar 1 µm'de eşleştirildi. Bu ölçü parazitik empedans veya regülatör kararlılığı sonucu değildir.

Önerilen proses dış lazer geçişleri ve iç çekirdek gömülü viaları olan **1+2+1 HDI**. Lazer pad/drill 0,3/0,1 mm; gömülü ve tam geçişli pad/drill 0,5/0,3 mm. Mevcut min. bakır aralığı 0,2 mm, delik aralığı 0,25 mm ve halka 0,1 mm korunur. [JLCPCB HDI kılavuzu](https://jlcpcb.com/help/article/hdi-pcb-capabilities-faq), [PCBWay HDI yetenekleri](https://www.pcbway.com/hdi-pcb.html) ve [TechCI gömülü via açıklaması](https://www.techci.fr/en/pcb-typology/hdi-multisequences) genel proses dayanağıdır; **bu 0,4 mm stack için üretici kabulü değildir**. Dielektrik/prepreg kalınlıkları, dolgu/planarizasyon, lamination sırası ve DFM açık. Etkin kapasite, DC bias/sıcaklık, ESR, güç dağıtımı ve gerçek regülatör kararlılığı da doğrulanmadı.

## Kalan iş

MCU'nun 3,3 V girişi, diğer GND uçları, NRST, REQ/PG ve kalan sinyaller tamamlanmadı. İç BGA ball kaçışları için üreticiye dayalı filled/capped mikrovia prosesi seçilmeli; mevcut pad-pair istisnası iz/via çıkışını tek başına çözmez. Alt buck beslemesi, fiziksel SIM/güç flexi, diğer ana kart parçalarının gövde içi yerleşimi ve PCB/kamera çakışmaları açık.

Batarya, servo ve kapalı kamera tamamen ana gövdede; hedef 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g. V48'in 17 gövde rezervasyonu ve 0,224447 mm modellenmiş sürekli kamera payı aynı parça konumlarına aittir. Yeni deliklerden sonraki kart dayanımı/üretim ayrıca doğrulanmalı. Tam sığma, sıkışma kuvveti/koruyucu katlanması, ömür/ergonomi, pil, HR/SpO₂, OCR, GNSS ve Türkiye operatör/eSIM/IMEI kullanımı doğrulanmadı. Fiziksel test yok; hedef aktif. Varsayılan v41 tam inceleme projesi değiştirilmedi. `attempts` ve `faults` dosyaları üretim adayı değildir.
