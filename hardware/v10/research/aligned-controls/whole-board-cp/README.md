# Bütün gerekli parçalarla yerleşim araması

**Geçerli tam yerleşim bulunmadı.** Bu çalışma, önceki yalnız 55 zorunlu gruplu ipuçlarından farklı olarak 128 bağımsız R/C dahil bütün **183 yerleşim girdisini** aynı anda taşır. Hiçbir gerekli parça kaldırılmaz. Son adayda 80 rezerv çakışması kalır; KiCad PCB’sine uygulanmadı.

[İki yüzün çizimi](full-search.png) · [Bağımsız doğrulama](full-search-check.json) · [Son sayısal aday](full-repaired.json) · [Düğmeyle çakışan parçaların devre grupları](control-conflict-groups.json)

| Aşama | Girdi sayısı | Rezerv çakışması | Çakışma alanlarının toplamı |
|---|---:|---:|---:|
| Bütün parçalı başlangıç | 183 | 151 | 101,424199 mm² |
| Alan ağırlıklı arama, 60 s | 183 | 229 | 36,412830 mm² |
| Çakışma sayısını da cezalandıran arama, 90 s | 183 | 81 | 34,995025 mm² |
| Tam boş bölgeye tek/çift grup yerleştirme | 183 | 80 | 34,985197 mm² |

İlk yöntem toplam alanı küçültürken çok sayıda küçük çakışma bıraktı. İkinci yöntemde her çakışan rezerv çiftine ayrıca 0,25 ceza eklendi. Bu sayı fiziksel açıklık veya üretim toleransı değildir; aramanın tercih ölçütüdür. Farklı yöntemlerin ham skorları birbirleriyle karşılaştırılmaz. Tablodaki alan, kesişimlerin toplamıdır; ortak üçlü alanlar birden fazla sayılabilir.

Son adayın 183 girdisi, tüm sınırlar, engeller, sabit READ/STOP merkezleri, kılavuz/destek rezervleri ve sekiz elektriksel yakınlık kuralı bağımsız Python koduyla kontrol edildi. Çakışmalar doğrulamada hata olarak korunur. Yerleşim girdilerinin hepsinin listede olması, 241 native footprint’in sığdığı veya yolların çizildiği anlamına gelmez.

Yeni C++ araması sadece hareket eden girdilerin çakışma hesabını günceller. Tam yeniden hesapla karşılaştırma ilk çalışmada 293, ikinci çalışmada 436 kez geçti. Son skor ayrıca farklı Python koduyla özgün geometriden hesaplandı. `runs/area-only` ilk çalışmanın kaynak/girdi/çıktı anlık görüntülerini saklar. İlk günlükteki eski `initial_score` etiketi terminaldeki geçici durumun enerjisini gösterir; doğru başlangıç ölçümleri tabloda ve bağımsız rapordadır. Güncel kod başlangıç ve terminal değerlerini ayırır.

## Kesin onarım denemeleri

İlk CP-SAT onarımında çakışan 83 girdi serbest, çakışmayan 100 girdi sabitti. Sonuç `INFEASIBLE`: yalnız bu 100 sabit konumla çözüm yoktur; genel tasarımın imkânsızlığı kanıtlanmış değildir. Ardından çakışan bölgelerin 0,1 mm yakınındaki komşular da serbest bırakıldı. 154 serbest / 29 sabit girdili deneme 45 saniyede `UNKNOWN` döndü. Her iki deneme 128 R/C’nin tamamını ister. 0,1 mm yalnız komşu seçme eşiğidir; fiziksel paylar azaltılmadı.

Ön/arka yüzde sabit engeller çıkarıldıktan sonra model alanı toplam 1.083,39675 mm²’dir. Girdilerin tek tek en küçük uygun seçenekleri toplam 1.055,720888 mm² ister; yalnız alana göre 27,675862 mm² kalır. Bu alt sınır, seçeneklerin birlikte yerleşebildiğini veya bağlantı yolları için yeterli alan bulunduğunu kanıtlamaz.

En büyük kalan kesişimler işlemci/bypass kondansatörü, sol düğme/kamera çeviricisi, şarj grubu ve destek rezervleri çevresindedir. Bağlı grupların farklı ortak konum/yönleri veya doğrulanmış daha küçük devre mimarisi gerekiyor. Aynı problemi aynı başlangıç ve ayarlarla tekrar çalıştırmak yerine bu kanıt kullanılmalı.

Yeniden üretim sırası: `scripts/hardware/prepare_v11_full_anneal.py --hint count-seed.json`, `scripts/common/anneal_v11_full.cpp` derlemesi ve `full-input.txt` ile çalıştırma, `scripts/hardware/check_v11_full_anneal.py`, `scripts/hardware/repair_v11_full.py --pairs --seconds 60`, `scripts/hardware/prepare_v11_full_repair.py`, kesin onarım; ardından `scripts/hardware/prepare_v11_full_neighbors.py` ve komşu onarımı. Bütün raporları `scripts/hardware/check_v11_full_search.py` denetler. Süreye bağlı arama aynı dosyalardan birebir aynı yerleşimi üretmek zorunda değildir. Görselleştirme `scripts/hardware/preview_v11_full_search.py` ile yapılır.

Düğme mekanizması, tam Z kontrolü, RF, kamera modülü/soketi, eSIM/Türkiye operatör kabulü ve fiziksel denemeler bu aramanın kapsamı dışındadır. 47 × 41 × 9,85 mm ve kordon dahil 60 g hedef olarak sürer.
