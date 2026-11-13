# Ön yüz soketli hareketli kamera kartı — native yerleşim adayı

[KiCad proje](rehber-clearance-moving-camera.kicad_pro), [PCB](rehber-clearance-moving-camera.kicad_pcb), [iki yüz yerleşimi](preview/two-face-map.png), [native denetim](native-check.json), [15 hacim sorgusu](height-check.json).

Kamera soketi **J701 F yüzünde90°** yönüne taşındı. Kart **21,7 ×15,2 ×0,4 mm**, arka sağ pah2,0 mm'dir; önceki hareketli kart13,6 mm idi. Önerilen gövde orijini[23,25;24,6;2,85]mm'dir. Bu ölçü büyümesi bilekliğin47 ×41 ×9,85 mm dış hedefini değiştirmez. Batarya, servo ve kapalı kamera tamamen ana gövdede kalır; tek24 mm asimetrik55/145 mm kordon ve toka dahil60 g sınırı korunur.

**65 referans ve270 pin–işlev düğümü korundu.** Tüm numaralı/numarasız pad UUID'ları, pin ağları, pin işlevleri/tipleri, footprint kimlikleri ve özel alanları kaynakla karşılaştırıldı. J701 değeri yalnız genel `5034802400 / FLAT CAMERA REVIEW` etiketine geçirildi; yeni kamera SKU'su kabul edilmedi. TPS7A20 ortak footprint'inin pin1 dairesi, maske üzerine taşan baskıyı önlemek için yerel kütüphanede ve native kartta Fab katmanında korundu. Pad geometrisi değiştirilmedi. Firmware, ana KiCad v38 ve sağlık kartı değişmedi.

## Yerleşim ve elektrik denetimi

Son çözüm **10 F /55 B** parçadır. Aynı yüz courtyard kutularında çakışma0. Soket için nominal2,5 mm giriş/mandal erişim şeridi ayrıldı; bu tam mating veya gerçek araç erişimi kanıtı değildir. Ön yüzde kablo alanı, beş mikrokoaksiyel zarfının ters kapak pozuna çevrilip3,20–4,00 mm proje yükseklik aralığında üçgen/iki düzlemle kırpılmasından elde edilir. XY birleşim kutusuna her yönde0,15 mm proje payı eklendi. Arka yüz courtyard sonu14,55 mm ile sınırlandı. Bu kurallar örnek hareket ve varsayılan yükseklik içindir, sürekli hareket veya üretici toleransı sertifikası değildir.

Native ERC **0 hata/0 uyarı**; şema–PCB paritesi0. **8 eski clearance ihlalinin tip/UUID çifti çokluğu aynı**, yeni DRC ihlali yok; kural gevşetilmedi. **182 çizilmemiş bağlantı ve0 track/via** sürüyor. Parçaların gerçek bypass/dönüş yolları, MCU besleme bütünlüğü, kameranın üç rail'i ve devrenin işlevi doğrulanmadı. Kaynak SiP/bulk/bypass yakınlık düzeni birlikte0,4 mm sola alındı; karşı yüz bypass via gereksinimi çözülmedi. Solver OPTIMAL sonucu yalnız bir uygulanabilirlik çözümüdür; en iyi ürün tasarımı veya tüm gövdenin sığması değildir.

## Mekanik sonuç ve kalan işler

Tüm parça hacimleri gerçek gövde mesh'i yerine native courtyard × önceki yükseklik varsayımlarıdır. J1801/J1802 yalnız çıplak kontak modelidir; gerçek kablo/servis donanımı yoktur. Kamera için önceki kısa OV5640 referans profili, kablo için henüz sonlandırılmamış28 mikrokoaksiyel zarfı kullanıldı; dinamik bölüm3,56 mm X yönünde taşındı. Gerçek kamera lens/varyantı, çelişkili kaynak pin adları, besleme modu ve FPC/contact profili açık.

|Sorgu|Sonuç|
|---|---|
|Kart/parçalar–kablo;0/11,25/22,5/33,75/45°|Beş boş kesişim|
|Kart/parçalar–sabit kasa;0/22,5/45°|Üç boş kesişim|
|Soket hariç kart/parçalar–koşullu düz kamera;kapalı|Boş kesişim|
|Kart/parçalar–servo/batarya;kapalı|Boş kesişim|
|Eski kapak taşıyıcısı;kapalı|34,518785 mm³ çözülmemiş rezerv çakışması|
|Mevcut native ana kart XY'si,2,00–2,40 mm aday Z slabı;kapalı/22,5°|52,857410 /4,377284 mm³ çözülmemiş rezerv çakışması|
|Aynı ana kart slabı;45°|Boş kesişim|
|Soket kutusu–kamera FPC kutusu;kapalı|14,048750 mm³ örtüşme; gerçek mating geometrisi yok|

Toplam15 sorgunun11'i boş,4'ü örtüşmelidir. **Bu kart mevcut taşıyıcıya monte edilmiş veya mevcut ana kartla sığmış değildir.** Soket/FPC kutu örtüşmesi bir takılma onayı değildir; giriş derinliği, temas yüzü/pin1, mandal, takviye kalınlığı, statik uç yönü ve sabitleme gerçek çizimlerle çözülmelidir. Kablo uçları/tutucuları ve ana gövde içi karşı port çizilmedi; ana J1702 hâlâ gövde dışındadır. Önceki40 mm güç hesabı yalnız bütçedir;380 mA alt akım sınırı sorunu çözülmedi.

İlk başarısız [ön yüz denemesi](../front-socket-moving-camera/README.md) değişmez tanık olarak saklanır. Oradaki üç ön yüz parçasının kabloya, arka köşenin kasaya girişi bu türevde yerleşim/pah değişikliğiyle giderildi; kasa veya eski taşıyıcı silinmedi. Sonraki iş yeni kartı taşıyacak mekanik taşıyıcı ve ana kart kesim/yerleşimini birlikte çözmektir. Kuvvet/kavrama, el sıkışması, dayanıklılık/ergonomi, tam sığma/ağırlık/denge, pil, gerçek HR/SpO₂ ve Türkiye operatör/IMEI kabulü açık. Fiziksel numune yok; hedef tamamlanmadı.

## Tekrar üretim ve paket kapsamı

Tam hareketli KiCad projesi, yerel sembol/footprint kütüphaneleri, kaydedilmiş solver çözümü, ilk deneme tanığı ve kullanılan MCAD kaynak kapanımı pakettedir. Bu paket ana kartın tam KiCad projesini içermez; onu v38 paketinden açın. Native PCB kaynak dosyası karşılaştırma/slab çıkarımı için bulunur.

ZIP denetimi ayrı dizinde `prepare_clearance_moving.py`, `apply_clearance_moving.py`, `check_clearance_moving.py`, `screen_clearance_moving.py`, `render_clearance_moving.py` sırasını çalıştırır. Kaydedilmiş koordinatlar uygulanır; çok iş parçacıklı solver'ın aynı çözümü yeniden bulduğu iddia edilmez. Yeni arama `place_clearance_moving.py` ile yerel çalışma ortamında yapılır. Dondurulmuş kopyada yalnız bu aşamanın review-manifest.json dosyası kaldırılır. KiCad9/pcbnew, OpenSCAD, NumPy/trimesh/ORTools/CairoSVG/Pillow dış çalışma bağımlılıklarıdır. Native dosya UUID/tarihleri yerine pinler, geometri, rapor verileri ve normalize edilmiş katman çizimleri karşılaştırılır.
