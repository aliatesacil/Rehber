# Kasa düğmesi, kılavuz ve PCB desteğiyle bağlı yerleşim adayı

**Bütün gerekli parçalarla yeni arama:** [183 girdili çalışma](whole-board-cp/README.md), 128 bağımsız R/C dahil başlangıçtaki 151 rezerv çakışmasını 80’e indirdi. Sekiz yakınlık kuralı korundu. Aday geçersiz olduğu için PCB’ye uygulanmadı; tam yerleşim hâlâ açık.

Bu ayrı inceleme, [OV3660 / 1,5 V tam devre adayını](../camera3660-coherent-candidate/README.md) ve [yeni kasa kontrol arayüzünü](../../../../mechanical/v11/aligned-controls/README.md) aynı READ/STOP koordinatlarına bağlar. **Tam yerleşim ve üretilebilirlik doğrulanmadı.**

[Native KiCad PCB](rehber-controls-review.kicad_pcb) · [Kontrol raporu](check.json) · [Bütün kart modeli](whole-board-cp/problem.json) · [Arama sonucu](whole-board-cp/full-search.json)

SW201 kasa koordinatında 20 / 36,25 mm, 90°; SW202 43 / 22,90 mm, 0° oldu. 241 footprint, 779 bağlı pin-net ve diğer 239 bileşenin native geometri/konumları korundu. Kaynak kartta bakır yollar yoktur; bu hareketler yönlendirilmiş bir PCB'yi güncellemiş sayılmaz. Şema ve BOM değişmedi, kaynak proje üzerinden okunur. Firmware hâlâ `release/firmware/pico1-wlp-ov3660-experimental` profilidir; kod değişikliği yoktur.

Eco2.User dış düğme deliklerini, Dwgs.User kılavuz rezervini, Eco1.User alt destek rezervini gösterir. Büyük 5 mm yüzey yalnız kapağa aittir; anahtar paketi büyütülmedi. Ön yüz rezervi anahtar courtyard'u ile 3,204 mm kılavuz rezervinin muhafazakâr dikdörtgenidir. Alt yüzde 3,204 mm kare destek bölgesine parça konamaz. Bu mekanik bölgeler yalnız çizim değildir: `whole-board-cp/problem.json` içindeki iki anahtar seçeneğine ve sabit merkez bölgelerine işlendi. Diğer 181 yerleşim girdisi, sabit engeller ve elektriksel yakınlık kuralları aynıdır.

Mevcut staged karttaki 11 parça yeni rezervlerle çakışır. READ çevresinde ön yüzde L203/R601, alt yüzde C503/Q602/C11/Y301; STOP çevresinde ön yüzde R305, alt yüzde R106/R202/R307/J301 yeniden yerleşim ister. Çakışmalar gizlenmedi veya devre elemanları kaldırılmadı. Kısmi başlangıç ipucu tam yerleşim değildir ve uygulanmadı.

Bütün 183 girdiyi, 55 zorunlu grubu ve kalan 128 gerekli R/C'yi isteyen yeni 60 saniyelik CP-SAT araması `UNKNOWN` döndü. İki düğme merkezi bu denemede sabittir. Sonuç bu koordinatlarla imkânsızlığı veya genel tasarımın imkânsızlığını kanıtlamaz. Aynı eski problemi yeniden çalıştırmak yerine, kılavuz ve alt destek alanları modele eklenmiştir. Tam çözüm bulunmadan bu inceleme kartı üretime gönderilmez.

Kasa kontrollerinde hizalama düzeldi; ancak tam elektronik montaj, üst kılavuz bağlantılarıyla diğer bileşenlerin Z kontrolü, itici telafisi, yay/tutma ve kuvvet sınırı tamamlanmadı. 47 × 41 × 9,85 mm ve kordon dahil ≤60 g hedef olarak sürer.
