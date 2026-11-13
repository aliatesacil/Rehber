# Gövde içindeki işlemci adayı — v47

Ana KiCad adayı: [rehber-v47-mcu-inside.kicad_pro](host/rehber-v47-mcu-inside.kicad_pro). [Gerçek B katmanı çizimi](preview/host-mcu-inside.png).

Bu aşamada ana KiCad adayında yalnız **U201** taşındı: önceki gövde dışı XY 78 / 4 mm konumundan, **B yüzü XY 37,5 / 21,2 mm** konumuna. 90 bakır ball ve 180 mask/paste açıklığı korunur. Diğer 283 footprint, tüm 1444 pad sözleşmesi ve 512 bakır öğesi korunur. İşlemciye önceki konumunda bağlı iz/via yoktu; eski pad gruplarında bölünme yok.

İşlemci için ayrıntılı native DRC 0; **bütün ana kartta 334 DRC ve 715 native ratsnest** var. Şema eşleşmesinde sorun raporlanmadı. Kurallar, stack, keepout, zone sınırları ve kart kenarları gevşetilmedi. En küçük aynı yüz courtyard aralığı 0,122 mm; işlemci B padlerinin yabancı bakıra konservatif aralığı 1,6145 mm.

Kasa, servo/batarya/sağlık kartı, kavrama/Hall ve birleşik kart/tutucuya karşı dört nominal rezervasyon sorgusu boş. Kaynakta modellenmiş 68 rijit kamera/taşıyıcı hacmin 0–45° sürekli hareketi analitik uç değerlerle kontrol edildi; işlemcinin konservatif rezervasyonuna ayırıcı eksende en küçük aralık **0,6259 mm**. Bu kontrol esnek kablo, koruyucu katlanması veya fiziksel sıkışma kuvveti deneyi değildir.

ST [DS13737 Rev 10](https://www.st.com/resource/en/datasheet/stm32u575qi.pdf), tablo 157: WLCSP90 nominal 4,20 × 3,95 mm, paket yüksekliği en fazla 0,59 mm. CAD taramasında ayrıca 0,10 mm **proje varsayımı** kullanıldı; B düzlemi 1,96–2,04 mm için rezervasyon Z 1,27–2,04 mm. Bu pay lehim/proses yeterliliği değildir.

## Kapasitör kümesinin ayrı XY çalışması

Eski 16 kapasitör footprinti, sabit MCU 37,5 / 21,2 mm konumu, 0,2 mm aday ızgarası, iki yüz ve dört dönüş, padler arasında projeksiyon L1 ≤1,498 mm, courtyard ≥0,05 mm ve yabancı bakır ≥0,201 mm koşullarında **INFEASIBLE** bulundu. Bu, bütün tasarım seçeneklerinin imkânsız olduğuna dair kanıt değildir.

Aynı taramada 12 adet 100 nF için 0201 geometrisi, iki adet 2,2 µF için 0402 geometrisi kullanıldığında 16 parçanın birlikte yerleşimi bulundu. İki adet 1 µF 0402 geometrisi korundu. Bağımsız native koordinat/rect/capsule kontrolünde en küçük courtyard aralığı 0,05 mm, yabancı pad/iz/via aralığı 0,2041 mm. 16 pin/kapasitör çiftinin her biri proje projeksiyon sınırı içinde; bu gerçek iz uzunluğu veya besleme döngüsü kontrolü değildir.

**Bu plan ana KiCad adayına uygulanmadı.** `cap-probes/*HYPOTHESIS*` ve `XY-ONLY-selected-0201-plan.kicad_pcb` yalnız geometri deneyleridir: eski FPID/Fab/şema/BOM bilgileri üretime uygun kabul edilmemeli. Native tam DRC, üretici land diyagramı, mask/paste, yükseklik, DC bias/etkin kapasite, ESR, HDI çıkışları ve güç dağıtımı bu hipotezde doğrulanmadı.

Üretici adayları: [TDK C0603X5R1C104K030BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1C104K030BC), 100 nF / 16 V / 0201, nominal 0,60 × 0,30 × 0,30 mm ve ±0,03 mm boyut toleransı; [TDK C1005X5R1A225K050BC](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C1005X5R1A225K050BC), 2,2 µF / 10 V / 0402, nominal 1,00 × 0,50 × 0,50 mm ve ±0,05 mm boyut toleransı. Üretici sayfaları 30 Ekim 2026 tarihinde incelendi. Bunlar henüz şema/BOM seçimi veya elektriksel yeterlilik onayı değildir.

Kanıtlar: [işlemci native ve bağımsız kontrol](independent-check.json), [nominal mekanik sorgular](mechanical-check.json), [eski footprintlerin sınırlı taraması](cap-cluster-screen.json), [küçük paketlerle bulunan plan](cap-probes/mcu37p5-bypass0201.json), [planın bağımsız geometri kontrolü](cap-plan-independent-check.json).

## Açık işler

Üreticiye dayalı 0201/0402 ayak izlerini ve şema/MPN/BOM değişimini ayrı bir adayda uygulamak; MCU ve 16 kapasitörü birlikte yerleştirip yükseklik/native DRC/şema eşleşmesini kontrol etmek; ardından gerçek besleme/NRST/REQ/PG ve HDI çıkışlarını yönlendirmek gerekiyor. Alt buck beslemesi, fiziksel SIM/güç flexi ve diğer ana yollar da açık.

Batarya, servo ve kapalı kamera tamamen ana gövdede; hedef 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g. Bu çalışma bütün kartı gövdeye sığdırmış değildir. Tam mekanik sığma, kütle, ergonomi, sıkışma kuvveti, dayanım/ömür, pil süresi, gerçek HR/SpO₂, OCR, GNSS ve Türkiye operatör/eSIM/IMEI kullanımı henüz doğrulanmadı. Varsayılan v41 incelemesi değiştirilmedi; hedef aktif.
