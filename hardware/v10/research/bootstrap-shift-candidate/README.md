# Kamera boşluğu için şarj devresi yerleşim adayı

**Hedef 47 × 41 × 9,85 mm; kordon ve toka dahil ≤60 g. Tam sığma, üretim ve fiziksel çalışma doğrulanmadı.** KiCad 9 ile `rehber-pico1.kicad_pro` açılır. Bu dosya 241 parçalı devreyi içerir; yeni tam yerleşim bulunmadığı için kart dışında bekleyen parçalar vardır.

Önceki `audio-wlp-candidate` devresinde yalnız **C1, 47 nF / 10 V / 0402** kondansatörü native PCB koordinatında **+0,40 mm Y** kaydırıldı. Diğer 240 footprint, bütün değerler, padler, netler ve şema sayfaları aynı kaldı. 779 bağlı pin-net eşleşir; ERC **0 ihlal**. Firmware değişmez; WLP ses donanımı için `release/firmware/pico1-wlp-audio6/` gerekir.

C1, BQ25628 şarj entegresinin BTST–SW bootstrap kondansatörüdür ve entegreye karşı yüzde kalır. [TI BQ25628 veri sayfası](https://www.ti.com/lit/ds/symlink/bq25628.pdf), bölüm 11.1 madde 6 karşı yüz ve BTST/SW geçişlerini tarif eder. Bağlantılar henüz çizilmedi; bu değişiklik üreticinin bütün yerleşim önerilerinin karşılandığını göstermez.

30 güç devresi yakınlık kontrolü geçti. C1'in en yakın ilgili pad merkezine uzaklığı BTST için **0,2074 mm**, SW için **0,2992 mm** oldu. Bunlar projenin 1,2 mm geometrik sınırının altındadır; bu sınır üreticinin verdiği bir elektriksel performans limiti değildir. Gerçek akım döngüsü ve via uygulanabilirliği ayrıca incelenmelidir.

![Kamera koridoruyla önceki ve yeni C1 montaj alanları](preview/bootstrap-camera.png)

Şarj grubunun kayıtlı başlangıç konumunda kamera boyun rezerviyle önceki **0,30 mm örtüşme** kalkar; yeni nominal rezerv aralığı **0,10 mm** olur. Bu, tolerans analizi veya fiziksel kamera/kablo sığma kanıtı değildir. Sekiz ön/arka yüz ve dönüş seçeneği güncellendi. Grubun dış kutusu ve toplam rezerv alanı değişmedi; burada ek alan tasarrufu iddia edilmez.

## Tüm kart araması

Model 183 yerleşim girdisi, 55 zorunlu grup ve elektriksel olarak gerekli 128 bağımsız R/C içerir. Sekiz işlevsel yakınlık kuralı, kamera, pil, LTE, GNSS ve diğer sabit boşluklar korunur.

| Deneme | Kapsam | Sonuç |
|---|---|---|
| Yedi grup sabit | Yalnız 55 ana grup, 60 saniye | UNKNOWN |
| 39 eski grup sabit | Yalnız ana gruplar | INFEASIBLE |
| 37 eski grup sabit | U201 ile C201/C202 serbest, yalnız ana gruplar | INFEASIBLE |
| Bütün konumlar serbest | 55 grup + 128 R/C'nin tamamı, 60 saniye sınırı | UNKNOWN |

Sabit konumlu iki sonucun anlamı yalnız o kısıtlı düzenlerin çalışmamasıdır. Serbest arama tam çözüm bulamadı; genel imkânsızlık kanıtlanmadı. Hiçbir sonuç PCB'ye tam yerleşim olarak uygulanmadı. Başlangıç dosyasında 39 çakışmasız ana grup ipucu bulunması kalan parçaların sığacağını göstermez.

Arama modelinde bitişik boşluk kutuları fiziksel alan değiştirilmeden birleştirildi; dinamik dikdörtgen seçenekleri 1504'ten 1132'ye indi. Eş geometrili pasiflerin konum sıralaması da tekrarlı aramayı azaltır; parça değerleri veya elektriksel işlevler birbirinin yerine geçirilmez. Önceki aday üzerindeki 408 örnek ve 768 seçenek için tam alan eşdeğerliği, dört sınıftaki 127 pasif için 800 yeniden sıralama kontrolü `../audio-wlp-candidate/whole-board-cp/` raporlarındadır. Yeni aday yalnız C1 kutusunun çevirisini değiştirir.

## Yeniden üretim

### Sabit boşluklar ve yeni arama yöntemi

2026-10-04 devam çalışmasında, her grubun sabit engellerle çakışmadan hareket edebileceği **8.411 tam sayılı konum bölgesi** çıkarıldı. 768 yerleşim seçeneğinden 13'ünün hiç geçerli konumu yoktur: U201'in dört ön yüz seçeneği, U1'in dört ön yüz ve bir arka yüz seçeneği, U2 ve U604'ün ikişer ön yüz dönüşü. Boşluklar azaltılmadı. 250 küçük modelin bütün koordinatları ve gerçek modelin **661.256 sınır bölgesi**, eski çakışma koşullarıyla karşılaştırıldı.

Sabit rezervler çıktıktan sonra ön yüzde **193,35125 mm²**, arka yüzde **890,0455 mm²** kullanılabilir alan kalır. Ön yüzün Y=2…21,125 mm aralığında serbest alan yoktur. Bölgesel alan alt sınırlarını kullanan 57 koşullu gevşetilmiş hesap mümkün çıktı; bu sonuç parçaların birlikte yerleştiğini göstermez. Arama modeline on bölgesel alan koşulu da eklenmiştir. Bu alt sınırlar, her parça için farklı konumlarda elde edilebildiğinden yalnız gerekli koşullardır. 400 alan birleşimi ve 800 bölgesel minimum örneği bağımsız tam koordinat taramasıyla kontrol edildi.

Yeni tam konum bölgeleriyle ana grupların 60 saniyelik araması, bölgesel sınırlarla ana grupların 120 saniyelik araması ve **128 bağımsız R/C dahil tam devrenin 120 saniyelik araması UNKNOWN** verdi. Hiçbiri imkânsızlık kanıtı değildir.

Ayrı C++ yer değiştirme denemesi 60 saniyede **55 ana grup için sekiz işlevsel yakınlık koşulunu sağlayan**, fakat **14 örtüşme içeren** bir başlangıç üretti. Örtüşmelerin alan toplamı 4,418402 mm²; bu toplam fiziksel eksik alan veya gereken kasa büyümesi değildir. Bu sonuç açıkça **INVALID_HINT** işaretlidir; ayrıca 128 bağımsız R/C henüz içinde yoktur. Orijinal modelin sabit boşlukları, sınırları, tüm grup kutuları, işlevsel koşulları ve sezgisel skor bağımsız Python koduyla kontrol edildi. Dokuz büyük grubu bu başlangıçtaki konumlarında sabitleyen düzeltme araması da 60 saniyede UNKNOWN verdi. Sonraki denemeler ve hash'leri `whole-board-cp/search-history.json` içindedir.

Bu turda KiCad kartı, parça listesi ve firmware değişmedi. Araştırma kodları `placement_origins.py`, `placement_capacity.py`, `anneal_v11_placement.cpp`; bağımsız kontroller ve tüm ham sonuçlar pakete dahildir. Geçersiz başlangıç hiçbir native karta uygulanmadı.

Proje kökünde:

```sh
source scripts/env.sh
python3 scripts/hardware/build_v11_bootstrap_shift.py
python3 scripts/hardware/seed_v11_audio_layout.py
kicad-cli sch erc --format json -o hardware/v10/research/bootstrap-shift-candidate/reports/erc.json hardware/v10/research/bootstrap-shift-candidate/rehber-pico1.kicad_sch
python3 scripts/hardware/check_v11_bootstrap_shift.py
python3 scripts/hardware/preview_v11_bootstrap_shift.py
```

Tam arama OR-Tools 9.14 ile `solve_v11_power_groups.py`, `--merge-touching-reserves --symmetry-passives --min-passives 128 --seconds 60` seçenekleriyle yapıldı. Yeni native dosya üretildiğinde hash değişebilir; eski arama kayıtları yeni dosyanın doğrulaması olarak kullanılmamalıdır. Kasa toleransları, yollar, RF, kamera kablosu, korumalı pil, eSIM/IMEI, gerçek ağırlık ve pil ömrü açık kalır.
