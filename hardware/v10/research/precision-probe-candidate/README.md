# Küçük prob erişimiyle test temasları adayı

**47 × 41 × 9,85 mm gövde, kordon dahil ≤60 g hedefi için koşullu donanım adayıdır. Tam yerleşim, yollar ve fiziksel uygunluk doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Kart dışında bekleyen parçalar hâlâ vardır.

TP601–TP609'un **1,00 mm bakır çapları, merkezleri ve elektrik bağlantıları korunur**. Prob erişimi için ayrılan çember 2,00 mm'den 1,50 mm'ye iner; çevresindeki baskı halkası kaldırılır, maske açıklığı 1,10 mm yapılır. Lehim pastası yoktur. Çizgi kalınlığı ve koordinat payı dahil yerleşim kutusu 2,054 mm yerine 1,554 mm'dir. Dokuz temasın toplam rezerv farkı **16,236 mm²** olur. Bu değişiklik daha hassas bir üretim test düzeneğine bağlıdır; eski düzeneğin aynen kullanılabileceği iddia edilmez.

241 eleman / **779 bağlı pin-net** şema ve native PCB arasında eşleşir. Diğer **232 footprint** aynı konum, bakır ve geometride kalır. ERC **0 ihlal**. Yazılım ve GPIO'lar değişmedi; ses WLP donanımı için `release/firmware/pico1-wlp-audio6/` gerekir. Önceki `service-pad-candidate` farklı, tarihsel bir çalışmadır; bu aday `precision-probe-candidate` klasöründedir.

![Test erişimi ve kaymış prob ucu](preview/testpad-access.png)

## Üretici ölçüleri ve proje koşulları

[FEINMETALL F05021S050L200, ürün 1000630](https://www.feinmetall.com/en/products/product-finder/1000630) referans probdur. Üretici 0,50 mm uç, 0,78 mm gövde, 1,27 mm temas aralığı, ±0,05 mm uç konum doğruluğu ve 2 N nominal yay kuvveti verir. Nominal hareket 4,3 mm, çıkıntı 8,1 mm; katalog akımı 3 A, tipik temas direnci 20 mΩ'dur. Bu değerler aşağıdaki özel PCB/test düzeneğinin üretici tarafından onaylandığı anlamına gelmez.

| Koşul | Proje bütçesi / sonuç |
|---|---|
| Prob doğruluğu | Muhafazakâr olarak X ve Y'de ayrı ±0,05 mm; radyal katkı √2 × 0,05 mm |
| Düzeneğin karta göre hizalanması | Radyal en fazla 0,075 mm; ölçülmeli |
| PCB hedefinin konum sapması | Radyal en fazla 0,050 mm; üreticiyle doğrulanmalı |
| Toplanan kötü durum bütçesi | 0,195711 mm radyal |
| Tasarım kabul sınırı | En fazla 0,200 mm toplam radyal kaçıklık |
| Ucun tamamen bakırda kalma payı | Kabul sınırında 0,050 mm radyal |
| Prob gövdesi ve kaçıklık zarfı | 1,180 mm; 1,500 mm erişim çemberinden küçük |
| Dokuz probun nominal toplam kuvveti | 18 N |
| Alt destek tasarım yükü | Proje seçimi 1,5 katsayıyla 27 N; dayanım testi değildir |

Bu bütçeler **proje varsayımlarıdır**. Kartın 0,6 mm kalınlığına uygun alt destek, konumlama referansları, prob kılavuzları, bileşenlere erişim, yüzey aşınması ve temas tekrarlanabilirliği henüz üretilip denenmedi. Test düzeneği bilekliğin dışında, pil ve kasa takılmadan kullanılır; prob boyu veya kuvveti giyilen ürüne eklenmez. USB servis temaslarının yüksek hızlı sinyal bütünlüğü de bu geometrik hesapla doğrulanmaz.

## Yerleşim sonucu

Önceki tam devrenin 183 yerleşim girdisi, 55 ana grubu, elektriksel olarak gerekli 128 bağımsız R/C'si, sabit kamera/pil/modem alanları ve sekiz işlevsel yakınlık kuralı korunur. Yeni sabit-engel modelinde 8.429 olası konum bölgesi vardır.

Bütün parçaların zorunlu olduğu 60 saniyelik arama **UNKNOWN** verdi; çözüm bulunmaması imkânsızlık kanıtı değildir. Yalnız ana gruplar için yeniden yerleştirme, aktarılan başlangıçtaki 13 geometrik çakışmayı 12'ye indirdi. Ardından 60 saniyelik sezgisel arama **sekiz geometrik örtüşme ve bir işlevsel yakınlık ihlali** bulunan daha düşük skorlu bir başlangıç üretti. U201:3–C202:1 aralığı 1.501 µm; iki uç için ayrılan koordinat payıyla model sınırı 1.498 µm'dir. Sınır gevşetilmedi. Başlangıç **INVALID_HINT** olarak işaretlidir ve 128 bağımsız R/C'yi içermez.

Çakışan 12 grup serbest, diğer 43 grup sabitken yapılan kesin düzeltme araması **INFEASIBLE** verdi. Bu yalnız o kısıtlı düzenin geçersiz olduğunu gösterir; çevredeki diğer gruplar da hareket ettirilmelidir. Hiçbir arama sonucu native PCB'ye tam yerleşim olarak uygulanmadı.

## Yeniden üretim

Proje kökünde:

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_service_pads.py
kicad-cli sch export netlist --format kicadxml -o hardware/v10/research/precision-probe-candidate/candidate.net.xml hardware/v10/research/precision-probe-candidate/rehber-pico1.kicad_sch
kicad-cli sch erc --format json -o hardware/v10/research/precision-probe-candidate/reports/erc.json hardware/v10/research/precision-probe-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_service_pads.py
python3 scripts/tests/test_v11_insertion_geometry.py
```

Kontroller `reports/`, arama ve geçersiz başlangıç kayıtları `whole-board-cp/` içindedir. Genel tam yerleşim araması `solve_v11_power_groups.py` ile `--fixed-origin-cells --strip-area-cuts --merge-touching-reserves --symmetry-passives --min-passives 128 --seconds 60` seçeneklerini kullandı. Yeni PCB üretiminde UUID/hash değişirse eski aramalar yeni dosyaya ait sayılmamalıdır.

Kasa toleransları, tüm yollar, RF, kamera/kablo, korumalı pil, test düzeneği, eSIM/IMEI, gerçek ağırlık ve pil ömrü hâlâ doğrulanmalıdır.
