# İki bağımsız direnç dizili KiCad adayı

[KiCad projesini aç](rehber-pico1.kicad_pro) · [Şema](rehber-pico1.kicad_sch) · [PCB](rehber-pico1.kicad_pcb) · [BOM](bom.csv) · [Ölçekli karşılaştırma](preview/comparison.png)

47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g hedefi için sekiz ayrı 100 kΩ direnç, iki **EXB18V104JX** paketinde toplandı. Paket sayısı **237 → 231**, ayrı pin–ağ bağlantısı **771**; sekiz direnç kolunun nominal değeri ve bağlantısı korunur. Önceki [237 parçalı aday](../bias-consolidation/rehber-pico1.kicad_pro) yerinde durur.

| Yeni paket | İçindeki dört eski direnç | Bağlantı çiftleri |
|---|---|---|
| RN101 | R102, R103, R104, R105 | 1–8, 2–7, 3–6, 4–5 |
| RN102 | R101, R108, R112, R604 | 1–8, 2–7, 3–6, 4–5 |

RN101 pin 6 **MCU_3V3** hattına gider; bu parça ortak uçlu bir direnç ağı değildir. Diğer kolların toprağa bağlanması, bu uçla kısa devre oluşturmamalıdır. Özel sembol ve sekiz pedli footprint proje kitaplıklarına eklendi. Yeni direnç sayfası şema ağacında 24. sayfadır.

## Alan, yükseklik ve ağırlık

Üreticinin EXB18V gövdesi nominal 1,40 × 0,60 × 0,35 mm; en büyük zarfı 1,50 × 0,70 × 0,45 mm. Üretici ped çiziminden `a=0,25`, `b=c=0,20`, `f=0,90`, `P=0,40 mm` seçildi: pedler 0,20 × 0,325 mm, sıra merkezleri ±0,2875 mm. [Paket ve devre çizimi](https://industrial.panasonic.com/cdbs/www-data/pdf/AOC0000/AOC0000C14.pdf), [lehim pedi çizimi](https://industrial.panasonic.com/cdbs/www-data/pdf/RDM0000/DMM0000COL17.pdf), [parça sayfası](https://industrial.panasonic.com/ww/products/pt/resistor-network-array/models/EXB18V104JX).

Native avlu dış sınırı 2,00 × 1,40 mm; yerleşim aramasında önceki parçalarla aynı ek 4 µm payla 2,004 × 1,404 mm ayrıldı. Sekiz eski rezervin toplamı 10,153728 mm², iki yeni rezervin toplamı 5,627232 mm²: **4,526496 mm² azalma**. Bu, tamamlanmış yolların veya serbest kullanılabilir kart alanının ölçümü değildir. Yan yana bakır ped aralığı 0,20 mm; seçilmiş 0,025 mm maske açılımıyla maske köprüsü 0,15 mm. Üretim toleransları henüz onaylı değildir.

0,15 mm varsayımsal lehim payıyla paket yüksekliği 0,60 mm olur; tam kasa katman/tolerans denetimi yapılmadı. Katalog tipik kütleleriyle iki dizi 2 mg, sekiz eski direnç yaklaşık 1,2 mg: **yaklaşık 0,8 mg artış**. Bu değişiklik ağırlık veya pil ömrü kazancı olarak sayılmaz. Nominal 100 kΩ değerleri değişmedi.

## Elektriksel sınırlar

Önceki ERJ1RHD1003C seçimi 0,5% / 50 ppm/K; yeni dizi 5% / 200 ppm/K. [Hesap dosyası](electrical-screen.json) tolerans, ±2% sıcaklık payı ve ilave ±5% mühendislik payını çarparak 88,445–112,455 kΩ aralığı kullanır. Sekiz durgun durum bütçesi bu varsayımlarla geçer. En büyük hesap eleman gücü yaklaşık 0,147 mW; 85 °C için veri sayfasındaki azaltılmış eleman güç sınırı yaklaşık 22,55 mW. Bu sıcaklık yalnız elektriksel hesap içindir.

**Tam elektriksel uygunluk henüz yok.** TPS7A20'nin 6 V testindeki EN kaçak değeri düşük durum için varsayım olarak kullanıldı. TXU çeviricilerinin tek besleme kapalıyken OE kaçak sınırı, besleme geçişleri ve TCA9539'un test noktaları arasındaki davranışı bu hesapla kanıtlanmaz. Beş yüzde ek pay bir ömür garantisi değildir. Açılış/kapanış, şarj ve kamera geçişleri fiziksel olarak veya üretici doğrulamasıyla sınanmalıdır. Firmware ve Android bu çalışmada değişmedi.

## Kontrol sonucu ve açık işler

[Denetim](reports/check.json): 231 paket, 771 ayrı pin–ağ eşleşmesi, sekiz eski direnç koluyla eşdeğer nominal bağlantı, BOM/şema/PCB uyumu ve **ERC 0 ihlal**. İlgisiz PCB tokenları ve şema öğeleri korundu. Her yeni paketin iki yüz / iki dönüşü native KiCad geometrisinden yeniden okunarak sekiz seçenek doğrulandı; bütün gerçek footprint'ler yerleşim modelinde yer alır.

[Tam kart araması](all-required.json) bütün **173 zorunlu yerleşim girdisini**, sekiz işlevsel yakınlık kuralını ve üç zorunlu çakışmama çiftini içerir. Düzeltilmiş native sınırlarla 120 saniyelik sonuç `UNKNOWN`: ne geçerli çözüm ne de imkânsızlık kanıtı. Yeni paketleri başlangıç noktasına koyan sayısal adayda **65 kesişim / 27,245457 mm²** vardır; konumlar native PCB'ye uygulanmadı. Native kart hâlâ inceleme için dağınık konumlarda ve **sıfır çizilmiş yolladır**. Önceki 62 kesişimli tasarım ayrı tutulur.

[Ayrı ped kontrol kartı](reports/array-land-check.kicad_pcb) 0,20 mm açıklık kuralıyla DRC 0 ihlal verir. Her ped ayrı bir tek-ped ağına bağlıdır; bu yalnız paket içindeki bakır/maske geometrisini denetler, yolları veya bütün kartı doğrulamaz.

İlk ön denemede avlu çizgi kalınlığının sınırı büyüttüğü yakalandı; [bu eski deneme](reports/superseded-reservation/status.json) sığma kanıtı olarak kullanılmaz. Native dış sınır ve arama payı düzeltildikten sonra yukarıdaki sekiz geometri kontrolü ve yeni arama yapıldı.

![Paket alanı karşılaştırması](preview/comparison.png)

47 × 41 × 9,85 mm tam sığma, ≤60 g ölçülmüş toplam kütle, uzun pil ömrü, anten/RF, kamera modülü/soketi, aktif operatör eSIM profili ve Türkiye IMEI uygunluğu halen doğrulanmış değildir. Şema denetiminin geçmesi, üretime hazır kart anlamına gelmez.

Yeniden denetlemek için proje kökünde `source scripts/env.sh` ardından `python3 scripts/hardware/check_v11_resistor_arrays.py` çalıştırılır. `scripts/hardware/build_v11_resistor_arrays.py` native adayı kurar; `scripts/hardware/solve_v11_resistor_arrays.py` OR-Tools ortamı gerektirir. Kaynak veri sayfalarının indirme özetleri ve görsel inceleme sayfaları `sources/` ve `electrical-screen.json` içindedir.
