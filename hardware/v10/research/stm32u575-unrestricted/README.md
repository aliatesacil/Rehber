# Tam 248 parçalı, bağımsız MCU besleme yerleşimi

Hedef **47 × 41 × 9,85 mm**, tek 24 mm genişlikli, 55/145 mm kollu asimetrik kordon ve toka dahil **≤60 g**. Bu hedefler fiziksel olarak doğrulanmadı.

Önceki 18 parçalı MCU/besleme/reset hücresinin göreli konumları serbest bırakıldı. **193 girdi / 246 hareketli fiziksel parça / 2 sabit ürün parçası**, toplam 248 parça zorunludur. Buradaki “serbest” yalnız önceki 193 girdili modelin seçenekleri içindir; bütün mimarilerin veya yönlerin araştırıldığı anlamına gelmez.

[Ön/arka yüz çizimi](preview/full248-hint.png), en düşük çakışma puanlı arama ipucudur. **29 model çakışması var; geçersizdir, KiCad PCB’ye uygulanmadı ve yolları göstermez.** Arka yüz ortak XY ekseninde gösterilir, aynalanmaz.

## Başlangıcın doğrulanması

Önceki en iyi 176 girdili ipucundaki 18 parça ayrı girdilere açıldı. 175 diğer girdi konumu aynı kalır. Native hücredeki fiziksel yönler, bağımsız modelin gerçek seçenekleri ve işlevsel pin ankrajlarıyla karşılaştırıldı. Aynalanmış C211 için hücrenin F−90 yönü, eski dört seçenek içinde bulunmuyordu. Yeni yön eklemek yerine yalnız C211, mevcut seçenek ve tam L1 sınırlarına göre yeniden konumlandı. Bu başlangıç 30 çakışma / 48,085984 puan aldı; kabul edilmiş yerleşim değildir.

Bütün 66 pin yakınlığı, 7 elektriksel aralık, 3 zorunlu çakışmama çifti, kamera/FPC/pil/anten/servis ve diğer sabit rezervler, native bakır–kenar sınırları korunur. C++ hamleleri bu zorunlu kuralları ihlal ederse reddedilir. Python denetimi bütün parçalar üzerinde tekrar yapılır. Karşı yüz pin yakınlığı gerçek via/yol/toprak dönüş döngüsü kabulü değildir.

## Tam kapsamlı denemeler

| Deneme | Model çakışmaları | Puan / durum |
| --- | ---: | --- |
| Açılmış başlangıç | 30 | 48,085984 |
| C++ seed 83, 120 s | 27 | 27,674672 |
| C++ seed 97, 120 s | 29 | 24,801512; en düşük puan |
| Bütün 193 girdi serbest, başlangıç ipucuyla, 180 s | — | UNKNOWN |
| Bütün 193 girdi serbest, C++ ipucuyla, 180 s | — | UNKNOWN |
| MCU yalnız alt 31–39 mm şeridinde, diğer 192 girdi serbest, 90 s | — | UNKNOWN |
| 71 çakışma/işlev/aralık girdisi serbest, diğer 122 girdi sabit | — | INFEASIBLE; 2,236 s |

Puan; çakışma sayısı, alanı ve dar eksen uzunluğundan hesaplanır. En iyi ipucu en düşük **puanla** seçildi; en düşük çakışma sayısına sahip değildir. Önceki göreli sabit hücrenin 46,112865 puanına göre 24,801512 puan daha az çakışma yükü gösterir; tam sığma veya DRC sonucu değildir. İki C++ koşusunda 259 ve 270 artımlı önbellek denetimi geçti; son puanlar bağımsız Python hesabıyla eşleşti.

71 girdili dal bütün 29 çakışmanın uçlarını ve bunların işlev/aralık bağlantılarını içerir. Başlangıçta sabit–sabit çakışma yoktur. Diğer 122 konum sabit tutulunca bu dal olanaksızdır; en az bir komşu konumu daha serbest bırakmak veya ayrı bir fiziksel aday değerlendirmek gerekir. **Bu sonuç genel 193 girdili kartın sığamayacağını kanıtlamaz.** UNKNOWN sonuçları da sığmazlık kanıtı değildir. Alt şerit dalı yalnız U201 bölgesini kısıtlar; diğer parça ve kuralları değiştirmez.

[Küçük kondansatör kaynak araştırması](component-leads.md) sonraki fiziksel adayları yönlendirir. Bu aşamada BOM, footprint, değer veya mesafe kuralı değiştirilmedi. Nominal kapasite ve boyut, çekirdek beslemesi için gereken ESR ve etkin kapasite kabulü değildir.

## KiCad, yazılım ve açık işler

[Güncel tam KiCad projesi](../stm32u575-placement/full-linked-candidate/rehber-v11-u575-3v3.kicad_pro) korunur: **248 parça / 799 bağlı pin–ağ / ERC 0 / DRC 262 / 499 açık bağlantı**. Arşivin tamamını çıkarın; göreli kitaplıklar gereklidir. Bu araştırma yerleşimleri PCB’ye uygulanmadı.

Önceki 18 parçalı native kartın DRC 0 / 51 açık sonucu tam kart sonucu değildir. Önceki ESP32/Nordic/Android yazılımı ve derlenmiş ikililer korunur; yeni STM32 ARM portu henüz yoktur. Tam yerleşim/yollar, HDI/yığın/toprak döngüleri, bütün yükseklikler, kamera-kablo eşleşmesi, Türkiye operatör/eSIM/IMEI kabulü, fiziksel çalışma, ölçülmüş ≤60 g ve pil ömrü açık.

## Kanıt ve tekrar kontrol

`expanded-seed.json`, iki `anneal-*-check.json`, `best-full-hint.json`, dört `*-full-check.json` / `conflict-closure-check.json`, `preview-check.json` ve `validation.json` kapsamı/kaynak SHA-256 değerlerini kaydeder. Tam modeller ve parametreler arama raporlarında korunur. Stokastik, zaman sınırlı aramalar aynı sonucu garanti etmez; korunmuş çıktıları denetleyen Python kontrolleri tekrar çalıştırılabilir.

Kaynaklar `scripts/hardware/prepare_v11_u575_unrestricted.py`, `anneal_v11_u575_unrestricted.cpp`, `check_v11_u575_unrestricted_anneal.py`, `solve_v11_u575_unrestricted_*.py` ve `render_v11_u575_unrestricted_hint.py` içindedir. C++ komutu: `g++ -O3 -std=c++17 scripts/common/anneal_v11_u575_unrestricted.cpp -o /tmp/rehber-u575-unrestricted`; girdi `all248-input.txt`, süre 120 saniye, seed 83 veya 97. Önceki dondurulmuş kanıtlar değiştirilmedi.
