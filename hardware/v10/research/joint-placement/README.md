# Bütün parça listesiyle birlikte XY yerleşim denemesi

47 × 41 × 9,85 mm gövdedeki L biçimli kart için 80 deterministik sıralama denendi. En iyi sonuçta **143 gerçek footprint içeride, 109 footprint dışarıda**. 107 parça için yer bulunamadı; J2/J701 için ise yalnız aday kutuları var, aktif footprint'leri ayrıca dışarıda tutuldu. **Tam yerleşim bulunmadı; bu dosya aktif elektrik PCB'sinin yerine geçmez.**

[KiCad inceleme kartı](joint-xy-review.kicad_pcb) · [Görsel](preview.png) · [Alan/yerleşim verisi](joint-xy.json) · [Bağımsız tekrar okuma](readback-check.json).

## Değişen karar

Önceki bağımsız boşluk araması her parçayı ayrı değerlendiriyordu. Bu çalışma parçaları aynı anda yerleştirir, aynı boşluğu iki parçaya vermez. Kamera için 21 × 12,5 mm izdüşümü, modem için mevcut 3 mm komşu parça açıklığı, MCU/GNSS/eSIM konumları korunur. Hoparlör temasları içeri bakacak şekilde 180° çevrilir; bütün pad köşeleri kart içinde kalır. Hoparlör montajı ve akustiği bununla doğrulanmaz.

Kamera soketi için önceki **14,8 × 6,8 mm** FH34SRJ + kablo erişimi aday kutusu, pil için **5,7 × 3,4 mm** BM25 kutusu kullanılır. J1 şarj teması için 6 × 4 mm ve J202 anten arayüzü için 4,35 × 5,05 mm yalnız alan rezervidir. Bu dört arayüzün pinli fiziksel çözümü onaylanmış değildir. Arducam, M0031 için hâlâ [F32R-1A7H1-11024](https://www.arducam.com/arducam-ov2640-camera-module-2mp-mini-ccm-compact-camera-modules-compatible-with-arduino_m0031esp32-esp8266-development-board-with-dvp-24-pin-interface_.html) eş konnektörünü belirtir. [Hirose FH34SRJ](https://www.hirose.com/product/p/CL0580-1255-6-99) 0,3 mm FPC ve 1 mm yükseklik belirtir; bu, M0031 şeridinin uyum kanıtı değildir.

Köşelerdeki pahlar muhafazakâr olarak kare boşaltıldı: kullanılabilir kart alt kümesi yüz başına 970 mm², gerçek kart 976 mm². Sabit kutular sonrası iki yüzün birleşik boş alanı 977,1225 mm²; taşınabilir kutular 1.096,0155 mm² istiyor. **Bu modelde 118,893 mm² açık var.** Bütün pah alanı iyimser olarak geri verilse bile açık en az 106,893 mm². Alanın yeterli olması yerleşimin mümkün olduğunu kanıtlamaz; burada ise kutu modeli alan testini bile geçmiyor.

Bu sayılar fiziksel ürünün imkânsız olduğunu göstermez. Courtyard sınırları ve kamera gövde izdüşümü muhafazakâr kutulardır; gerçek kamera/FPC şekli, onaylanmış montaj açıklıkları, farklı paketler veya katmanlı yapı sonucu değiştirebilir. Ancak yalnız mevcut parçalara başka koordinatlar vererek bitirmeye çalışmak yeterli değildir.

## Sonraki somut tasarım kararı

Mevcut 100 direnç için stok KiCad 0201 footprint'i varsayıldığında geometrik fark yaklaşık 81,5093 mm²; yalnız `100nF 10V` etiketli 31 kondansatörde yaklaşık 22,8711 mm². Bunlar **duyarlılık hesabıdır**: satın alınabilir MPN, tolerans, gerilim/güç, DC bias ve montaj uygunluğu seçilmeden aktif devre küçültülmez. Toplam 104,3804 mm² kazanç, mevcut modelin açığını tek başına kapatmıyor. Önceki DTR kamera çeviricisi adayıyla ve gerçek FPC geometrisiyle birlikte değerlendirilmelidir. Alanın kıl payı eşitlenmesi; yollar, bypass yakınlığı veya RF için yeterli pay olduğu anlamına gelmez.

## Denetim ve sınırlar

- 252 footprint ve bütün numaralı/numarasız ped-net eşleşmeleri korunur. Hiçbir devre elemanı sığdırmak için silinmedi.
- Yerleştirilen 143 elektrik footprint'inin 719 pedinin kutu köşeleri gerçek kart sınırında denetlendi. Ayrılmış montaj kutularında birbirine girme yok. Alan hesabı, arama algoritmasının boşluk listesi kullanılmadan dört ayrık kart dikdörtgeninden bağımsız olarak tekrar hesaplandı.
- Aktif kartın SHA256 özeti değişmedi. İnceleme kopyasındaki önceki konumlara ait yollar/vialar/dolgular kaldırıldı; yeni yollar çizilmedi.
- Sabit modem/hoparlör courtyard taşmaları korunur. Parça yüksekliği, RF, kablo ve mandal erişimi, muhafaza, termal davranış ve titreşim henüz doğrulanmadı.
- Kutular 1 µm çözünürlükte dışarı yuvarlanır; döndürme/aynalama ve KiCad tekrar okuma için taşınabilir kutulara her eksende toplam 4 µm sayısal pay eklenir. Bu montaj toleransı değildir.

Yeniden üretim:

```sh
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --trials 80
python3 scripts/hardware/check_v11_joint.py
python3 scripts/hardware/preview_v11_joint.py
```

Arama MaxRects tarzı dikdörtgen bölme ve kısa kenara en iyi uyum sezgisidir; rastgele sıralamalar sabit seed ile tekrar üretilebilir. Küresel en iyi çözümü kanıtlamaz. Bağımsız tekrar okuma, elde edilen geometriyi ve netlerin korunmasını denetler; üretim DRC'si değildir.
