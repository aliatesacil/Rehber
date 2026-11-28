# Pili kasada tutan flex katman incelemesi

**Mevcut 1 mm kasa tabanıyla incelenen parça katmanı sığmıyor.** İnce taban varsayımı yalnız kalınlık hesabını geçiyor; mevcut bütün-parçalı yerleşimde bağlantı yolu boş değil. Bu çalışma ana kasayı, pili veya elektrik tasarımını değiştirmedi.

[Ölçekli kesit](section.png) · [SVG](section.svg) · [OpenSCAD inceleme katıları](architecture-review.scad) · [Sayısal rapor](screen.json) · [Koridor taraması](corridor-options.json)

Hedef 47 × 41 × 9,85 mm ve kordon/toka dahil ≤60 g. Pilin mevcut 19 × 28 × 7,1 mm zarfı korunur; kordona pil taşınmadı. Koruma devresi, şişme ve üretim toleransları dahil bu pil zarfının kendisi de henüz onaylanmış değildir.

## Katman hesabı

İki katlı flex için en fazla 0,25 mm bitmiş kalınlık, 0,10 mm lehim payı, 0,10 mm taban açıklığı ve 0,15 mm pil taşıyıcısı/yalıtım bütçesi **tasarım varsayımıdır**. Bu kalınlıkları sağlayan üretim katman yapısı ve taşıyıcı seçilmedi. Alt yüz parçalarının gövde yüksekliği en fazla 0,26 mm olan ERJ1RH dirençleriyle sınırlı tutuldu; diğer parçaların sığdığı varsayılmadı. [Panasonic belge, s.4](https://industrial.panasonic.com/cdbs/www-data/pdf/RDA0000/AOA0000C304.pdf)

| Tabana ilişkin seçenek | Gerekli pil alt yüksekliği | Kapakta 0,20 mm pay sonrası kalan |
|---|---:|---:|
| Mevcut 1,00 mm taban | 1,86 mm | **−0,31 mm; geçmez** |
| Varsayımsal 0,60 mm taban | 1,46 mm | **+0,09 mm; yalnız hesap geçer** |

Bu paylarla taban en fazla **0,69 mm** olabilir. Pil eski 1,20 mm alt yüksekliğinde tutulursa taban sınırı yalnız **0,34 mm** olur. İncelenen 0,60 mm seçenekte pil 0,26 mm yükselir; üst yüz 8,56 mm, kapak içi 8,85 mm'dir. Kalan 0,09 mm gerçek tolerans doğrulaması değildir. Taban esnemesi, darbe dayanımı ve pil yükünü lehimli parçalardan ayıran taşıyıcı henüz çözülmedi. Pilin yükselmesi mevcut üstten çıkan güç flexini de yeniden tasarlamayı gerektirir.

## Bükülme ve bağlantı alanı

İki katlı flex için üreticinin 12 × kalınlık asgari bükülme oranı kullanıldı; bu, özel katman yapımızın onayı değildir. 0,25 mm kalınlıkla iç yarıçap 3 mm seçildi. Ana kartın altına çıkan iki yaylı geçişin yatay ilerlemesi **3,669 mm**; buna 2 mm düz bağlantı alanı ve her yanda 0,15 mm montaj açıklığı eklendi. [Minco tasarım kılavuzu, s.8](https://www.minco.com/wp-content/uploads/Minco-Flex-Circuits-Design-Guide-2019.pdf)

4 mm genişlik de henüz net sayısıyla doğrulanmamış bir varsayımdır. Bükülme ve düz bağlantının **tam izdüşümü**, son 65 çakışmalı aramadaki alt yüz parça ve gölge rezervleriyle karşılaştırıldı. 0,01 mm adımla 2.371 koridor konumunun hiçbirinde boş yol bulunmadı. En az kesişme çıkan konumda J1, R502, R105, J701 ve C607 rezervleri etkileniyor. Bu, seçili yön/bağlantı geometrisi ve mevcut geçersiz yerleşim için sonuçtur; bütün olası flex yollarının imkânsızlığı değildir. Courtyard kesişmesi gerçek 3B gövde çarpışmasıyla aynı sayılmaz; parça yükseklikleri ayrıca kontrol edilmelidir.

Sonraki geçerli deneme, flexe taşınabilecek düşük hızlı devreleri ve gerçek ara bağlantıları seçmeli; yeni koridor rezerviyle **bütün devreyi yeniden yerleştirmelidir**. Bypass, RF, güç döngüsü veya kaynağa yakın seri dirençler sırf alan için uzaklaştırılamaz. Şimdilik taşınan parça **0**, yerleşim çözücüsüne eklenen alan **0 mm²**. Yeni pil ömrü veya 60 g doğrulaması yok.

## İnce pil alternatifleri

[Dört katalog satırının taraması](thin-cell-screen.json), mevcut pil bölmesi, güç hesabı ve kapasiteyi azaltmama hedefini birlikte karşılamadı. Tablo hücre boyutlarıdır; korumalı paket onayı değildir. Bu sınırlı tarama uygun bir pilin hiç bulunmadığını kanıtlamaz. [Padre üretici listesi](https://www.pdbattery.com/high-rate-rc-lipo-battery-cell-list.html)

Yeniden üretim: `python3 scripts/hardware/screen_v11_under_battery_flex.py`. Kesit çizimi koddan üretilir; mevcut kasa dosyasının yerini almaz.
