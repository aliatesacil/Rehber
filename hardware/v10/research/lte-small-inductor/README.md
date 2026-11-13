# Küçük LTE bobini: bağlantıları korunmuş KiCad adayı

**Tam yerleşim bulunmadı; bobin elektriksel olarak onaylanmadı.** Bu ayrı çalışma, L2'yi DFE201612E-R47M=P2 ile değiştirmenin alan etkisini gösterir. Mevcut üretim adayı ve firmware değiştirilmedi. Kasa hedefi 47 × 41 × 9,85 mm, kordon/toka dahil ağırlık hedefi 60 g olarak kalır.

[KiCad projesi](rehber-pico1.kicad_pro) · [PCB](rehber-pico1.kicad_pcb) · [Şema](rehber-pico1.kicad_sch) · [Doğrulama](reports/candidate-check.json) · [Güç incelemesi](reports/power-screen.json) · [Tam arama çizimi](whole-board-cp/full-search.png)

## Yapılan değişiklik

L2'nin 0,47 µH değeri, merkez konumu, yönü ve iki bağlantı ağı korundu. Coilcraft XFL4012 footprint'i, üreticinin önerdiği lehim alanlarını kullanan mevcut Murata aile footprint'iyle değiştirildi. 241 parça / 779 mantıksal pin-net eşleşir; diğer 240 footprint'in geometrisi değişmez. Şema ERC sonucu sıfır ihlaldir. Güç grubunun yedi yerel pin mesafesi ve sekiz yön/yüz seçeneği denetlendi.

Murata belgesinde en büyük gövde 2,2 × 1,8 × 1,2 mm, lehim alanları 0,8 × 1,8 mm, aralarındaki boşluk 0,8 mm'dir. Bobin altındaki çekirdek bölgesi için footprint'in bakır/via yasağı korundu. R47 satırı 5,5 A'da %30 endüktans azalması ve üreticinin altı katlı test kartında 4,5 A'da 40 °C sıcaklık artışı belirtir. Bunlar bileklik üzerindeki sıcaklık veya arıza dayanımı ölçümü değildir. Kaynak: [Murata J(E)TE243A-0006D-01, s.1/2/5/7](https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0006_PDF_INDUCTOR?lastModifiedDatetime=20250708072023); daha önce alınmış PDF'nin SHA-256 değeri raporda korunur. Güncel doğrudan indirme 403 döndü; yeni sürüm alındığı iddia edilmez.

| Rezerv alanı | Önce | Aday |
|---|---:|---:|
| U2 güç grubu, yedi parça | 49,114896 mm² | 32,507296 mm² |
| Azalma | — | **16,607600 mm²** |

Bu, modeldeki parça/monte etme rezervlerinin toplamıdır; kullanılabilir kesintisiz yol alanı değildir. Lehim, yollar, iç katmanlar ve termal alan ayrıca doğrulanmalı. Bobinin üretici tipik kütlesi 18,8 mg; bütün bilekliğin 60 g hedefi bu veriyle doğrulanmaz.

## Güç açısından neden koşullu?

TPS63811 için üretici 0,47 µH önerir ve hesaplanan tepe akıma göre en az %20 doyma payı ister. İncelemede 3,8 V ayarın üst doğruluk payı dahil 3,933 V çıkış ve 2 A yük kullanıldı. Frekans/verim/akım altında endüktans değerleri ölçülmedi. [TI SLVSEK4C, s.4/5/26](https://www.ti.com/lit/ds/symlink/tps63810.pdf)

| Varsayımsal durum | Hesaplanan tepe | %20 payla gereken doyma akımı |
|---|---:|---:|
| 3,3 V giriş, %90 verim, 2 MHz, nominal L | 2,931 A | 3,517 A |
| 3,3 V, %85, 2 MHz; −%20 tolerans ve −%30 L | 3,309 A | 3,971 A |
| 3,1 V, %80, 1,5 MHz; aynı L azalması | 4,003 A | 4,804 A |
| 2,5 V düşük giriş örneği; aynı varsayımlar | 5,087 A | **6,104 A — 5,5 A sınırını aşar** |

Ayrıca TI'nin belirtilen boost test koşulunda anahtar akım limiti en çok 6,5 A olabilir; bu, küçük bobinin %30 azalma değerinden yüksektir. Yazılımın 3,3 V altında kapatması, kısa süreli gerilim çöküşü ve arıza akımını donanım düzeyinde sınırladığını kanıtlamaz.

0,47 µH ±%20, sıfır DC akımda bile 376–564 nH aralığı verir; TI tablosunun 390–560 nH aralığıyla tolerans uçlarının nasıl değerlendirileceği ve akım altındaki kararlılık açık. Bu tolerans konusu eski ±%20 bobin için de geçerlidir. Hesaplanan DC bakır kaybı toplam bobin kaybı değildir; AC/çekirdek kaybını kapsamaz. **Bu inceleme L2 değişimini üretim BOM'una taşımak için yeterli değildir.**

## Bütün parçalarla arama

128 bağımsız R/C dahil 183 yerleşim girdisinin hepsi korundu. Sabit düğme/kılavuz/destek bölgeleri, sınırlar ve sekiz elektriksel yakınlık koşulu değişmedi.

| Aşama | Çakışma | Kesişim alanları toplamı |
|---|---:|---:|
| Önceki büyük bobinli tam aday | 80 | 34,985197 mm² |
| Yalnız küçük bobin geometrisinin aktarılması | 78 | 34,368953 mm² |
| Yeni modelle 60 saniyelik arama | **57** | **28,904509 mm²** |

15.051.696 iterasyon ve 299 tam önbellek denetimi yapıldı. Son sonuç farklı Python hesabıyla denetlendi; çakışmalar hata olarak korunur. Bu iyileşme, elektriksel açıdan onaylanmamış küçük bobine bağlıdır. Arama sonucu PCB'ye uygulanmadı; native PCB yalnız L2 footprint değişimini içerir. Tam Z kontrolü, yollar, RF ve fiziksel kullanım hâlâ açık.

Yeniden üretim: `build_v11_small_inductor.py`; KiCad netlist/ERC dışa aktarımı; `prepare_v11_small_inductor_search.py`; `anneal_v11_full.cpp` derlenerek `60` argümanı ve `full-input.txt` girdisiyle çalıştırma; `check_v11_small_inductor_search.py`; `check_v11_small_inductor.py`; `preview_v11_small_inductor_search.py`. Arama süresi nedeniyle bit düzeyinde aynı sonuç garanti edilmez. Hazırlama/doğrulama/çizim betikleri önceki tam arama betiklerinden ayrı kopyalandı; eski kanıt dosyaları değişmedi.

Bir sonraki anlamlı inceleme, daha yüksek akım payı olan **DFE252012F-R47M=P2** olabilir. Üretici [aile belgesindeki](https://search.murata.co.jp/Ceramy/image/img/P02/J%28E%29TE243A-0017.pdf) 6,7 A / 4,9 A değerleri bir araştırma başlangıcıdır; footprint, sıcaklık, DC eğrileri ve toleranslar bu çalışmada doğrulanmadı. Otomatik parça değişimi yapılmamalı.
