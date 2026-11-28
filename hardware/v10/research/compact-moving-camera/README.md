# Kompakt hareketli kamera: iki yüzlü XY yerleşim adayı

[KiCad proje](rehber-compact-moving-camera.kicad_pro), [PCB](rehber-compact-moving-camera.kicad_pcb), [iki yüz haritası](preview/two-face-map.png). **65 referans korundu;50 F,15 B yüzünde.** Parça sayısı ve270pin–ağ işlevi değişmedi. C703/C706/C709 veC710–C719 olmak üzere13adet100nF için **TDK C0603X5R1A104K030BC** ve yerel0201 land adayı seçildi. [TDK bilgisi](https://product.tdk.com/en/search/capacitor/ceramic/mlcc/info?part_no=C0603X5R1A104K030BC),0,60±0,03 ×0,30±0,03 ×0,30±0,03mm,100nF±%10,10V,X5R verir. Elektriksel etkin C/ESR/DC bias ve montaj yeterliliği kanıtlanmadı; nominal kapasite korunması gerçek bypass yeterliliği değildir.

Yeni XY kart zarfı **21,7 ×13,6mm**, arka sağ1,3mm pah; kalınlık **0,4mm yalnız adaydır**. Kasa47×41×9,85mm, tek asimetrik kordon/toka dahil≤60g hedefi korunur. Batarya/servo/kapalı kamera ana gövdede kalır. Ana kart, eski mekanikler ve firmware değiştirilmedi; bu kart mevcut kapağa monte edilmiş sayılmaz.

## Native XY kanıtı

- 65/65 footprint gerçek KiCad dosyasına yerleştirildi; aynı yüzde çizgi-dahil courtyard kutularında çakışma0. Standart kart kenarı bakır açıklığı0,5mm korunur; direnç kenar rezervi350µm, diğerleri300µm ve pah için ek normal pay kullanılır. İlk denemedeki iki0,475mm kenar ihlali giderildi.
- ERC0 hata/0 uyarı; şema–PCB paritesi0.8geometri ihlali öncekiU704–U707iç padlerde0,1741mm/0,2mm kuralından kalır; waiver yoktur.182çizilmemişkenar,track/via0. Routing, dönüş yolları ve üretilebilirlik doğrulanmadı.
- SoketJ701 B yüzünde, kaynak kütüphanenin+Y girişinin native flip sonrası−Y yönünde olduğu geri okumayla denetlendi.2,5mm proje giriş şeridi diğer B courtyard'larını kesmez ve kapalıXYkasa dikdörtgeninin içinde kalır. Bu şerit tam kamera FPC'si, büküm/aktüatör erişimi, mating veya strain-relief kanıtı değildir.
- ORTools sonucu OPTIMAL bir **salt uygulanabilirlik aramasının** durumudur; ürün optimumu veya3Dfit sonucu değildir. Yükseklikler, bütün kablo erişimi ve kameraLDO/TXU bypass yakınlıklarının tamamı solver'a katılmadı. SiP22uF bulkB yüzünde pin2/3'e1,3915mmL1;100nF bypassF yüzünde0,6625mmL1 yakına alındı. Bypass için via yolu gerekir;bakır tasarlanmadı ve güç bütünlüğü kanıtı yoktur. Eski aynı-yüz şartı bypass için sağlanmış sayılmaz.50saniyelik aynı-yüz denemesi UNKNOWN verdi;bu imkânsızlık kanıtı değildir. Kaydedilmiş çözüm ayrı native süreçte tekrar uygulanabilir. KiCad nesneleri `RemoveNative` ile kaldırılır; solver ile native PCB uygulaması ayrı süreçlerdir.

## Mekanik tarama sonucu: aday henüz kabul edilmedi

[Rezerv CAD'i](../../../../mechanical/v24-moving-pcb/moving_pcb_reservations.scad), eski tam21,2×12,5×5,3mm kamera kutusunu korur. Kart için global[23,25;25,8;2,85]mm başlangıç ve2,85–3,25mm Z aralığı önerilir. Bileşenler gerçek gövde mesh'i yerine courtyard×yükseklik rezervleridir; birçok yükseklik yalnız proje varsayımıdır. J1801/J1802 yalnız çıplak kontak bakırı olarak gösterilir; gerçek kablo/servis donanımı yükseklikleri bilinmiyor.

Sekiz native OpenSCAD pilotu:

|Sorgu|Sonuç|
|---|---|
|Korunan kamera kutusu|Boş rezerv kesişimi|
|Eski kapak taşıyıcısı|10,4582mm³ çözülmemiş rezerv çakışması|
|Sabit native PCB dış çizgisi,mekanik Z adayı;0°|112,8056mm³ çakışma|
|Aynı sabit PCB,22,5°|2,5504mm³ çakışma|
|Aynı sabit PCB,45°|Boş kesişim|
|Kasa,soketin nominal1mm profiliyle|Boş kesişim|
|Kasa,soketin eski2mm bilinmeyen üst-yükseklik taramasıyla|21,3885mm³ çakışma|
|Servo/batarya kapalı konum|Boş kesişim|

Bunlar fiziksel temas veya bütün hareketin güvenliği için ölçüm değildir. Kavrama/yoke/Hall-mıknatıs/muhafaza/dinamik hat ve toleransların tamamı bu8sorguda sınanmadı. Eski taşıyıcı veya sabit PCB çakışmaları fit elde etmek için silinmedi. Native ana PCB XY çizgisi özgün kaynaktan doğrulandı; çizim orijini−100/−100mm taşındı,2,15–2,75mm Z yerleşimi eski mekanik adaydan gelir ve fiziksel olarak doğrulanmadı. Çakışmalar taşıyıcı ve sabit kart mimarisinin değiştirilmesi gerektiğini gösteren rezerv ekranıdır; bu yerleşim ürün olarak seçilmedi.

[Molex katalog kaydı](https://www.molex.com/en-us/products/part-detail/5034802400)1mm mating yüksekliği bildirir; bu maksimum lehimli/açık aktüatör yüksekliği değildir. Eski2mm bilinmeyen yükseklik taraması korunur. Kesin kamera modülü/lens/FPC SKU'su ve mating çizimi yoktur;65kart referansı modülün iç BOM'u değildir. Önceki6g hareketli yük ve57,4g bütçe yeni aktif kart/sağlık için geçerli kabul edilmez. Ağırlık/denge, tutma, sıkışma, dayanıklılık, ergonomi, pil ve gerçek nabız/SpO₂ doğrulanmadı.

## Yeniden üretim

`place_compact_moving_camera.py`: ORTools ortamında native hazırlığı, XY aramasını ve ayrı native uygulamayı çalıştırır. `prepare_compact_moving_native.py` ve `apply_compact_moving_native.py` KiCad9.0.2 pcbnew ile sistemPython'unda çalışır. `check_compact_moving_camera.py` ve `check_compact_access.py` bağımsız native geri okumadır. `screen_compact_moving_height.py` OpenSCAD/trimesh ile8pilotu üretir. CLI/pcbnew/ORTools/OpenSCAD/trimesh dış bağımlılıklardır. Örnek yerel ortam:

```sh
LD_LIBRARY_PATH=/tmp/rehber-build-tools/kicad/usr/lib:/tmp/rehber-build-tools/kicad/usr/lib/x86_64-linux-gnu PYTHONPATH=/tmp/rehber-build-tools/kicad/usr/lib/python3/dist-packages QT_QPA_PLATFORM=offscreen /usr/bin/python3 scripts/hardware/check_compact_moving_camera.py
```

İnceleme paketi kaydedilmiş solver koordinatlarını ayrı kaynak ağacında veZIP'ten yeniden uygulayıp native/erişim/8mekanik pilot denetimini tekrarlar; aramanın aynı koordinatları yeniden bulacağı veya dosya UUID'lerinin byte eşitliği iddia edilmez. Eski dondurulmuş projeler korunur. Üretimlik PCB/stackup, yeni taşıyıcı/sabit kart boşluğu, tam FPC, kamera rail/reset firmware,READ/OCR/TTS ve sağlık entegrasyonu açık; hedef tamamlanmadı.
