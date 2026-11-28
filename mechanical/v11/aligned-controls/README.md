# Anahtarlarla hizalı dış düğme ve destek adayı

**47 × 41 × 9,85 mm dış sınır korunur.** Önceki düğme ekseni hatası bu ayrı adayda giderildi: READ ve STOP dış yüzeyi, kasa deliği, kılavuz ve PCB anahtarı aynı koordinatları kullanır. Çalışan itici, geri dönüş ve tutma mekanizması henüz tamamlanmadı; tam elektronik yerleşim ve kordon dahil 60 g doğrulanmış değildir.

[Ölçülü çizim](controls.png) · [OpenSCAD](rehber_controls.scad) · [Taban STL](base.stl) · [Kapak STL](lid.stl) · [KiCad adayı](../../../hardware/v10/research/aligned-controls/rehber-controls-review.kicad_pcb) · [Doğrulama](../../../hardware/v10/research/aligned-controls/check.json)

![Kontrol arayüzü](controls.png)

| Özellik | READ / SW201 | STOP / SW202 |
|---|---:|---:|
| Kasa içi X / Y merkezi | 20 / 36,25 mm | 43 / 22,90 mm |
| Anahtar dönüşü | 90° | 0° |
| Dış düğme çapı | 5 mm | 5 mm |
| Kapak deliği çapı | 5,2 mm | 5,2 mm |
| Delik ile mevcut pencere arası nominal malzeme | 0,5 mm | 0,6 mm |

Kapak altındaki boru kılavuzların dış/iç çapı 3 / 1,4 mm, Z aralığı 4,1–8,85 mm'dir. İki karşılıklı ince bağlantı, kılavuzu kapaktaki deliğin çevresine bağlar. Sol kılavuzun bağlantıları Y, sağ kılavuzunkiler X yönündedir; bu yönler mevcut pencereyi kesmez. Bağlantılar Z=8,55–9,05 mm arasında uzanır. Kılavuzlar kapağın tek bağlı katısının parçasıdır; havada duran ayrı parçalar değildir.

Taban ve kapaktaki değişiklik net 77,18 mm³ ek CAD hacmi oluşturur. Polikarbonat için 1,2 g/cm³ varsayımıyla yaklaşık 0,093 g eder; ölçülmüş ağırlık veya toplam 60 g doğrulaması değildir.

Tabandan PCB altına uzanan 3 mm çaplı destekler Z=1–2,6 mm'dir. Pil destek olarak kullanılmaz. Destekler anahtarın basma ekseninde bulunur; kartın alt yüzünde parça için kullanılamayacak yer ayırır. Montaj yüksekliği, kart eğilmesi ve destek dayanımı fiziksel olarak doğrulanmadı.

Düğme yüzeyi Z=9,25–9,85 mm'de kalır. Bağlantı köprüsüne nominal 0,20 mm hareket alanı vardır; bu, anahtar için güvenli hareket sınırı değildir. Kesitteki kesikli itici çizgisi yalnız kullanılabilecek yolu gösterir. Boy telafisi, dönme/yalpalama kontrolü, geri dönüş yayı, tutucu, kuvvet sınırlama ve anahtarın izin verilen aşırı hareketi çözülmeden bu parçalar çalışan düğme sayılmaz. [Önceki tolerans incelemesi](../button-interface/README.md) geçerlidir. Contalar, su geçirmezlik ve SW1 servis/uyanma erişimi ayrıca açık kalır.

## PCB ile ortak model

[KiCad inceleme](../../../hardware/v10/research/aligned-controls/README.md) 241 parçalı devreyi korur; yalnız SW201/SW202 taşınıp döndürülür. Ön yüzde anahtar çevre kutusu ile kılavuzun 3,204 mm rezervi birlikte ayrılır. Alt yüzde her destek için ayrıca 3,204 × 3,204 mm boşluk istenir. Bu ölçü 3 mm yapıya radyal 0,1 mm montaj payı ve her kenarda 0,002 mm sayısal koruma ekler; üretim toleransı onayı değildir.

İki anahtar için önceki modele göre ön yüzde toplam 5,631 mm², alt yüzde 20,531232 mm² ek rezerv gerekir. Kılavuzun üst bağlantıları da gerçek CAD'de vardır; tüm diğer bileşenlerin üst bağlantı yüksekliğine göre incelendiği bir 3D kontrol henüz yoktur. Dolayısıyla iki yüzlü kutu araması tek başına bütün mekanik montajı kanıtlayamaz.

Sekiz bağımsız OpenSCAD kesişim kontrolü, bu sınırlı modelde düğme/pencere/kapak, kılavuz/PCB/pil/pencere, destek/pil ve 1 mm örnek itici yolunun boş olduğunu doğrular. Taban ve kapak ayrı ayrı tek bağlı, kapalı katıdır; altı STL denetlendi. Gerçek kuvvet, montaj, darbe, ömür veya kullanıcı testi yapılmadı. Ana v11 kasa ve elektrik adayının üzerine yazılmadı.

Yeniden üretim: `source scripts/env.sh`, `python3 scripts/hardware/build_v11_aligned_controls.py`; `source scripts/mechanical/mechanical_env.sh` sonrası OpenSCAD ile `base`, `lid`, `board`, `caps`, `guides`, `supports` parçalarını dışa aktarın. pcbnew, numpy ve trimesh bulunan Python ile `scripts/mechanical/check_v11_aligned_controls.py`; çizim için `scripts/mechanical/preview_v11_aligned_controls.py` ve CairoSVG kullanılır.
