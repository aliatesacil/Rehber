# 310 parçalı gövde içi servo: tam kapsam alan ve hacim incelemesi

Servo kullanıcının seçtiği gibi **tamamen ana gövdede** kalır. Kapalı hedef **47 × 41 × 9,85 mm**, tek 24 mm asimetrik kordon ve toka dahil sınır **60 g**. Bu aşama sığma iddiasını denetler; yeni native PCB veya üretilmiş montaj değildir.

![Zarf karşılaştırması](fit-review.png)

## Mevcut yerleşimde doğrulanan sorun

Eski mekanik BAT zarfı `[3,2; 2; 1,2] → [22,2; 30; 8,3] mm`; servo zarfı `[2,8; 2,4; 3] → [24; 17,4; 9] mm`. Pozitif hacim kesişimi **19 × 15 × 5,3 = 1.510,5 mm³**. Önceki servo CAD kontrolü bataryayı içermediğinden tüm montajın sığdığını kanıtlamıyordu. BAT ölçüsü eski katalog hücresi üzerine doğrulanmamış paket/tolerans payıdır; yeni 310 parçalı BOM'un ölçülmüş 3D modeli değildir.

310 native PCB parçasının tamamı modelde: **255 yerleşim girdisi, 308 hareketli fiziksel parça + 2 sabit fiziksel parça**. Önceki 71 elektrik yakınlık kuralı, 7 ayırma kuralı, 3 zorunlu çakışmama kuralı, kamera/FPC/anten/montaj rezervleri ve nRF'nin tam karşı-yüz gölgesi korunur. 58 yeni servo destek parçasının gerçek courtyard ve numaralı bakır pad zarfları eklenir; 33 yerel devre yakınlık kuralıyla toplam **104** olur. Mesafe sınırları proje varsayımıdır; gerçek yol uzunluğu/geri dönüş/PDN uygunluğu değildir.

| Sabit mimari | İyimser toplam kullanılabilir alan | Parça ve gölgelerin en az alanı | Gerekli alan payı | Sonuç |
|---|---:|---:|---:|---|
| Eski BAT/PCB + mevcut servo bölmesi | 1.523,996250 mm² | 1.582,267306 mm² | −58,271056 mm² | Bu sabit model sığamaz |
| Eski BAT/PCB, servo bölmesi tamamen yok sayılsa | 1.547,846250 mm² | 1.582,267306 mm² | −34,421056 mm² | Bu sabit model yine sığamaz |
| Seçilmemiş kordon bataryası, yeni servo kesiti | 2.041,755625 mm² | 1.582,267306 mm² | +459,488319 mm² | Yalnızca gerekli alan kontrolü geçti |

Alan kontrolü; her seçeneğin iki yüzdeki gerçek dikdörtgen birleşim alanını, sabit rezervlerin birleşiminden kalan **iyimser** alanla karşılaştırır. Konum, yakınlık, kesik köşe, bakır kenar boşluğu ve tam yükseklik bu gevşetilmiş hesabı daha zorlaştırabilir. Negatif pay bu **belirli modelin** imkânsızlığını kanıtlar; bütün 47 × 41 × 9,85 mm cihaz tasarımlarının imkânsızlığı değildir. Pozitif pay hiçbir şekilde tam yerleşim kanıtı değildir.

## Henüz seçilmemiş alternatif

Batarya kapasitesi azaltılmadan uzun kordon kolundaki korumalı, esnemeyen bir bölme inceleniyor. Kullanıcı tercihi bekleniyor; batarya taşınmadı, yeni bir hücre seçilmedi. Ana gövdede servo korunur; eski BAT kesiti yerine `[2; 2] → [24,5; 17,3] mm` PCB kesiti varsayılır. Servo Y konumu 0,6 mm azalır; gövde `[2,8; 1,8; 3] → [24; 16,8; 9] mm`. STOP düğmesinin mevcut yeri, aynı destek gölgesi ve diğer üç yer kısıtı korunur. Bölme/STOP nominal payı yalnızca 0,098 mm; tolerans, bağlantı ve duvar dayanımı onayı değildir.

Eski batarya FPC ve karşı-yüz montaj rezervi de ihtiyatla korunur. **Bu FPC'nin kordon bataryasına uyumlu olduğu iddia edilmez.** Kordon hücre/PCM/NTC/çıkış şekli, bilek esnemesinden ayrılmış bağlantı, bükülme ömrü, darbe/ter koruması, tutma ve kalınlık çalışılmalıdır. Önceki 56 g bütçesine ek bölme/kablo kütlesi dahil değildir; ek kütle ve toplam ölçülmüş ağırlık bilinmiyor.

Bu alternatifte her zorunlu girdinin en az bir yasal tekil konum alanı var. **Bütün 255 girdiyi / 310 parçayı birlikte**, bütün 104 yakınlık/7 ayırma/3 çakışmama kuralıyla arayan 60 saniyelik CP-SAT çalışması **UNKNOWN** döndürdü. Süre sınırı, sığma veya imkânsızlık sonucu değildir. Yerleşim üretilmedi ve KiCad'a uygulanmadı.

## Yükseklik ve tamamlanma sınırları

197 eski girdi ve J1401/J1402 için bu birleşik modelde doğrudan `height_max_mm` kaydı yok; toplam **199 girdinin yükseklik kaydı eksik**. Bu, diğer belgelerde hiç yükseklik bilgisi olmadığı anlamına gelmez. Yeni 58 parçanın iki yüz serbestliği yalnızca 2D araştırma içindir. Önerilen PCB alt açıklığı eski 1,4 mm yerine 1,0 mm olur; nRF zaten F yüzünde kalır, fakat tüm diğer parçaların yüksekliği, lehimi, kablosu ve toleransı yeniden denetlenmelidir. Hareketli kamera/FPC/körük/kavrama/servo montajının tam 3D uygunluğu ve sıkışma kuvveti ölçülmedi.

Güncel native devre değişmedi: **310 parça / ERC 0 / DRC 307 / 783 tamamlanmamış grafik kenarı**. Bunlar önceki devre aşamasının sonuçlarıdır; bu aşamada ERC/DRC yeniden çalıştırılmadı. [KiCad projesi](../servo-camera-circuit/full-candidate/rehber-v12-servo.kicad_pro), [STM32 servo kaynağı ve ARM kanıtı](../stm32u575-lid-control/README.md) korunur. Güvenli fiziksel ürün, tam yerleşim veya hedef pil süresi tamamlandı sayılmaz.

## Dosyalar ve tekrar çalışma

- `full310-problem.json`: mevcut sabit mimarinin tam 310 parça modeli.
- `volume-area-audit.json`: alan yetersizliği ve eski BAT/servo hacim kesişimi.
- `architecture-screen.json`: üç mimarinin gerekli alan kontrolü ve tüm tekil konum alanları.
- `unselected-strap-battery-problem.json`: seçilmemiş alternatif; native PCB değişikliği değildir.
- `unselected-study-solve.json`: tüm parçaların 60 saniyelik araması, UNKNOWN.
- `fit-review.svg` / `.png`: incelenmiş teknik çizim.
- `native-area-check.json` / `validation.json`: bağımsız tam parça/alan/kural denetimi ve kaynak SHA kayıtları.

Bu aşamanın çıktıları dondurulduktan sonra yeni araştırmayı ayrı dizine yazın. Yeniden oluşturma komutları bu dizini değiştirir: `build_v12_servo_full310.py` KiCad 9 pcbnew gerektirir; `audit_v12_servo_volume_area.py`, `study_v12_servo_battery_architecture.py` ve `solve_v12_servo_architecture_study.py` OR-Tools/Shapely ortamında çalışır. Mevcut dondurulmuş aşamaları üzerine yazmayın.

Kaynak kapsamı: BAT için [eski arşivlenmiş mekanik arayüz](../../../../mechanical/v11/interface.json) ve üretici onayı olmayan paket zarfı kullanıldı. Servo nominal gövde boyutları ve kablosuz 1,5 g katalog kütlesi [AFRC üretici sayfasında](https://www.hk-afrc.com/products/afrc-d1015pro-large-stroke-15g-super-micro-digital-linear-servo) yer alır; bu ölçüler kablo, montaj, PWM, akım ve dayanıklılık doğrulaması sağlamaz. Bu aşamada servo sipariş edilmedi veya çalıştırılmadı.
