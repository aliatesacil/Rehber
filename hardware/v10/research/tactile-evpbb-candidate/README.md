# Okuma ve Durdurma için küçük anahtar adayı

**Sonraki uyumluluk düzeltmesi:** [OV3660 / 1,5 V birleşik aday](../camera3660-coherent-candidate/README.md), bu modelin OV3660 mekanik zarfı ile OV2640 besleme/yazılımı arasındaki farkı giderir. Bu klasör tarihsel OV2640 elektrik adayı olarak korunur; kamera zarfı aynı modülün doğrulanmış ölçüsü değildir.

Hedef kasa **47 × 41 × 9,85 mm**, kordon ve toka dahil **≤60 g**. Bu klasör, tam devreyi koruyan bir KiCad araştırma adayıdır. Bütün parçaların yerleşimi ve yolları bitmedi; ürünün ölçüsü, ağırlığı ve fiziksel çalışması doğrulanmadı.

[KiCad projesi](rehber-pico1.kicad_pro) · [PCB](rehber-pico1.kicad_pcb) · [Şema](rehber-pico1.kicad_sch) · [BOM](bom.csv) · [Bağımsız denetim](reports/candidate-check.json)

![Ayak izi incelemesi](footprint-review.png)

SW201 (Okuma) ve SW202 (Durdurma), Panasonic **EVPBB1AAE000** oldu. SW1 uyanma anahtarı ve diğer 239 fiziksel bileşen önceki hassas prob adayındaki konum, yön, ayak izi ve bağlantılarını korur. Devre 241 parçadır; JSON envanteri, şema XML'i ve kaydedilen PCB'deki 779 bağlı mantıksal pin-net eşleşir. ERC sıfır ihlal verdi. Bu kontrol, tamamlanmış PCB yönlendirmesi veya fiziksel deneme anlamına gelmez.

Yeni anahtar 2,6 × 1,6 mm nominal gövde, 0,5 ± 0,1 mm yükseklik, 1 N basma kuvveti ve 0,08 mm hareket kullanır. Dört lehim bacağı iki elektrik kontağını oluşturur: soldaki A/A′ pin 1, sağdaki B/B′ pin 2. Üreticinin Temmuz 2025 çizimindeki referans bakır ve pasta ölçüleri kullanıldı. Bakır pedler 0,55 mm kare; merkezler X=±1,325 ve Y=±0,375 mm. Pasta 0,45 mm kare; önerilen stencil 0,08 ± 0,01 mm. Kartın diğer parçalarıyla ortak stencil süreci ayrıca doğrulanmalı.

Gövde toleransı ve film/çapak için ayrılan payla, çizgi ve sayısal koruma dahil yerleşim rezervi **3,754 × 2,454 mm** oldu. Önceki 4,754 × 3,254 mm rezervden iki anahtarda **12,5144 mm²** kazanıldı. Bu alan hesabı bakır yönlendirme, anten performansı veya toplam kasaya sığma kanıtı değildir. Merkezdeki 2 × 1,6 mm bölgede üst yüz açık bakır, lehim ve via bulunmaz; KiCad yasak bölgesi üst bakır izleri, pedleri ve dolguyu da önler.

10 kΩ çekme ve 330 Ω seri dirençler korundu. Nominal basılı kontak akımı yaklaşık 0,32 mA; 3,6 V ve −%1 seri direnç varsayımında ilk kondansatör boşalma akımı 11,02 mA'den küçüktür. Üreticinin dirençli yük aralığı 10 µA / 2 V–20 mA / 15 V'dur. Anahtarın en fazla 10 ms kontak sıçramasına karşı mevcut READ yazılımı 20 ms kararlılık arar. STOP ilk algılamada durdurur ve bırakıldıktan sonra 20 ms engelleme uygular. Firmware değişmedi; bu donanım zinciri için **release/firmware/pico1-wlp-audio6** kullanılır.

Kullanıcının bastığı dış düğme yüzeyi küçültülmeyecek. Alçalan anahtar için büyük yüzeyli, yönlendirilmiş bir kasa iticisi; aşırı basmayı sınırlayan mekanik dayanak ve conta tasarlanıp denenmeli. Kasa CAD'inde bu itici henüz uygulanmadı. Üreticinin IP67 değeri yalnız anahtara aittir; bilekliğe aktarılmaz. Uyanma düğmesinin düşük akımlı kontağı bu çalışmada değiştirilmedi. Fiziksel erişilebilirlik, dayanıklılık ve gerçek tedarik doğrulanmadı.

Kaynak: [Panasonic resmi katalog](https://industry.panasonic.com/ac/cdn/e/control/switch/light-touch/catalog/sw_lt_eng_2616s.pdf), ANCTB13E202507, PDF sayfa 2–3 (basılı 1–2). [Yerel kaynak PDF](sources/panasonic-evpbb.pdf). Sayfa 3'te ayak izi, devre ve toleranslar görsel olarak kontrol edildi. Courtyard ve maske payları proje varsayımıdır; üreticinin üretim onayı değildir.

Yerleşim aramalarının sonuçları `whole-board-cp` altındadır. 55 zorunlu grup için kısmi ipuçları, kalan 128 bağımsız R/C'yi kasaya yerleştirmez. Geçersiz veya eksik ipuçları bu PCB'ye uygulanmaz. Dosyada pek çok parça halen çalışma alanında bekler.

Son arama: bütün 183 yerleşim girdisini (128 bağımsız R/C dahil) isteyen 60 saniyelik arama `UNKNOWN` döndü. Yalnız 55 zorunlu gruplu ayrı aramada beş çakışma kaldı; sekiz işlevsel yakınlık kuralı geçti. Ardından tek/çift grup onarımı bu sonucu iyileştirmedi. Bu kısmi ipucu PCB'ye uygulanmadı. [Arama özeti](whole-board-cp/search-history.json).
