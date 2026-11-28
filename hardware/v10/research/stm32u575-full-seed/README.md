# Tam 248 parçalı yerleşim başlangıcı

Hedef **47 × 41 × 9,85 mm**, tek 24 mm genişlikli, 55/145 mm kollu asimetrik kordon ve toka dahil **≤60 g**. Bu aşama dış kasa hedefini veya devreyi değiştirmez.

Bütün 248 ürün parçası korunur: 176 yerleşim girdisi içinde 246 hareketli parça ve iki sabit ürün parçası. MCU ve 17 besleme/reset parçası, önceki native denetimli iki yüzlü hücre olarak birlikte hareket eder. Bu dalın başarısız olması, 193 girdili bağımsız kondansatör modelinin sığamayacağını göstermez.

[Ön/arka yüz çizimi](preview/full248-hint.png) yerleşim modelinin ölçekli avlularını ve rezervlerini gösterir. **Geçersiz arama taslağıdır; KiCad PCB’ye uygulanmadı ve bakır yollarını göstermez.** Arka yüz ortak XY ekseninde gösterilir, aynalanmaz.

| Deneme | Model çakışması | Çakışma puanı | Sonuç |
| --- | ---: | ---: | --- |
| Eski ipuçlarını tüm zorunlu kurallara taşıma | 987 | 1639,832091 | Geçersiz başlangıç |
| 120 bağımsız girdiyi yeniden yerleştirme | 186 | 365,106274 | Geçersiz başlangıç |
| C++ arama, seed 47, 120 s | 32 | 47,805053 | Geçersiz ipucu |
| C++ arama, seed 71, 120 s | 28 | 46,112865 | Geçersiz ipucu |
| Bütün 176 girdi serbest, CP-SAT, 180 s | — | — | UNKNOWN; çözüm bulunmadı |

Puanda her çakışmanın sayısı, alanı ve dar eksen uzunluğu kullanılır; DRC sayısı değildir. Son ipucundaki 28 kayıt, parça avluları veya karşı yüz rezervleri arasındaki model çakışmalarıdır.

Bütün seçeneklerde native bakır–kenar sınırları, mekanik sabit rezervler, kamera/FPC, pil FPC, anten ve servis alanları korunur. 66 pin merkezleri arasındaki yansıtılmış L1 yakınlığı, 7 elektriksel aralık ve bakır–kenar kuralları bağımsız Python denetiminden geçti. Karşı yüz yakınlıkları gerçek via/yol/toprak dönüş uzunluğu değildir.

C++ araması her adımda bütün girdileri tutar; kuralları ihlal eden hamleleri reddeder. İki aramada 264 ve 287 kez artımlı çakışma önbelleği baştan hesaplandı. Çıktıların puanları bağımsız Python denetimiyle eşleşti. Çözüm bulunmadan parça düşürmek, kenar payını veya RF mesafelerini azaltmak kabul edilmez.

Kalan çakışmaların başlıca alanı nRF9151 ve karşı yüz toprak rezervi ile 18 parçalı MCU besleme hücresidir. Yalnız bu hücrenin sabit düzenini serbest bırakmak veya üretici verisi doğrulanmış daha küçük kondansatörler kullanmak sonraki adaylarda incelenebilir; bu aşamada BOM veya devre değiştirilmedi.

## KiCad ve yazılım durumu

[Güncel tam KiCad projesi](../stm32u575-placement/full-linked-candidate/rehber-v11-u575-3v3.kicad_pro): **248 parça / 799 pin–ağ / ERC 0 / DRC 262 / 499 açık bağlantı**. Bu değerler önceki tam adaydan korunur; bu araştırma PCB’yi değiştirmez. KiCad için arşivin tamamını çıkarın; göreli kitaplıklar gereklidir.

Önceki 18 parçalı native inceleme kartının DRC 0 / 51 açık sonucu, tam kart sonucu değildir. Yeni STM32 ARM firmware’i yoktur; önceki ESP32/Nordic/Android kaynak ve ikilileri korunur. **Tam yerleşim ve yollar, HDI/yığın, bütün yükseklikler, gerçek kamera-kablo eşleşmesi, operatör/eSIM/IMEI kabulü, fiziksel çalışma, ölçülmüş ≤60 g ve pil ömrü açık.**

## Tekrarlanabilir kanıt

`input-check.json`, `anneal-47-check.json`, `anneal-71-check.json`, `best-full-hint.json`, `seeded-full-check.json`, `preview-check.json` ve `validation.json` kapsamı ve kaynak SHA-256 değerlerini kaydeder. `best-full-hint.json` açıkça INVALID_OVERLAP_HINT ve applied=false içerir. Son tam aramanın model ve parametreleri korunur; UNKNOWN sığmazlık kanıtı değildir.

Kaynaklar `scripts/hardware/prepare_v11_u575_anneal.py`, `anneal_v11_u575_full.cpp`, `check_v11_u575_anneal.py`, `solve_v11_u575_seeded_full.py` ve `render_v11_u575_full_hint.py` içindedir. Zaman sınırlı stokastik aramalar yeniden çalıştırıldığında aynı sonucu garanti etmez; korunmuş çıktıların bağımsız denetimi tekrar yapılabilir. Önceki dondurulmuş kanıt dosyaları değiştirilmez.
