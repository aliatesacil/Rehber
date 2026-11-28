# Kasa düğmesi ile gerçek PCB anahtarının hizalanması

**Mevcut dış düğmeler gerçek SW201/SW202 anahtarlarına basmıyor.** Bu inceleme, 47 × 41 × 9,85 mm hedefindeki önemli bir mekanik bağlantı eksikliğini görünür hale getirir. Dış kasa veya elektrik PCB konumları değiştirilmedi; yeni itici üretime hazır olarak sunulmaz.

[KiCad inceleme kartı](button-registration-review.kicad_pcb) · [Ölçüm raporu](check.json) · [Bağımsız katı model kontrolü](solid-check.json) · [3D teşhis modeli](registration.scad)

![Düğme ve anahtar konumları](registration.png)

KiCad inceleme kartında güncel OV3660 adayının 241 footprint'i ve pad/netleri korunur. Yalnız Eco2.User katmanına eski dış düğmeler, gerçek anahtar merkezleri, 5 mm yüzey izdüşümleri ve eksen farkları çizilir. Koordinatlar native PCB’den okunur; PCB dış çizgisi 100,100 mm datumuyla mekanik L biçimli sınırla karşılaştırılır. Bu kart bir yerleşim önerisi değildir.

| İşlev | Kasa düğmesi X/Y | Gerçek anahtar X/Y | Eksen uzaklığı |
|---|---|---|---:|
| READ / SW201 | 12 / 8 mm | 20,477 / 35,881 mm | 29,141 mm |
| STOP / SW202 | 12 / 17 mm | 43,327 / 25,623 mm | 32,492 mm |

İki eski dış düğmenin altında L PCB’nin kesilmiş bölgesi vardır. Bu merkezlerde 1 mm çaplı düz bir itici için incelenen Z=3,8–9,25 mm yol, mevcut kaba pil zarfını keser. Bu çap seçilmiş bir üretim parçası değildir; dar bir yolun bile engellendiğini gösteren taramadır. Düğmeleri doğrudan anahtarların üstüne taşımak da tek başına çözmez: SW202 eksenindeki 5 mm dış düğme mevcut pencereyi keser. SW201 için aynı pencere kontrolü boş döner; bu, tam itici, kılavuz veya komşu devre uygunluğu anlamına gelmez.

## Hareket ve tolerans

[Panasonic EVPBB1AAE000](https://industry.panasonic.com/global/en/products/control/switch/light-touch/number/evpbb1aae000) nominal 1 N ve 0,08 mm hareketlidir. Yerel üretici çiziminde H=0,5 ±0,1 mm bulunur. Bu 0,2 mm aralık, kısa hareketli anahtar için sabit uzunlukta itici tasarlarken hesaba katılmalıdır; izin verilen aşırı hareket bu incelemede bilinmiyor.

Yalnız anahtar yüksekliğiyle yapılan örnekte, nominal anahtar üstünden 0,03 mm boşluklu rijit uç ve 0,11 mm dış hareket seçilirse, 0,4 mm anahtarda basış sonunda hâlâ 0,02 mm boşluk kalır. 0,6 mm anahtarda ise bırakılmış durumda 0,07 mm ön basma oluşur. Diğer montaj toleransları henüz dahil değildir. Her anahtarda en az 0,03 mm bırakma boşluğu ve 0,08 mm nominal basışı korumak için örnek rijit düzende en az 0,31 mm dış hareket gerekir; yüksek anahtarda hesaplanan 0,28 mm sıkıştırmanın güvenli olduğu kanıtlanmamıştır. Bu değerler önerilen çalışma ayarı değildir.

Bu nedenle sonraki tasarımda PCB üzerindeki anahtar konumları, dış erişilebilir yüzeyler, kamera penceresi ve dikey kılavuz alanı birlikte yerleştirilmeli. Düğme dönüşü, tolerans telafisi, aşırı kuvveti kasaya aktaran dayanak ve PCB desteği ayrıca tasarlanmalıdır. Pil yük taşıyan dayanak olarak kullanılamaz. Şimdiki teşhis modeli esnek itici, yay, conta veya IP derecesi doğrulamaz.

## Yeniden üretim ve kapsam

`source scripts/env.sh` ardından `python3 scripts/mechanical/check_v11_button_reach.py` native kartı ve mevcut kasa kodunu okur; JSON, SVG, KiCad ve SCAD üretir. SCAD’in `switches` ve `direct_paths` parçaları iki kapalı STL olarak dışa aktarılır. SVG, CairoSVG ile PNG’ye çevrilir. `source scripts/mechanical/mechanical_env.sh` ve trimesh bulunan Python ile `scripts/mechanical/check_v11_button_solids.py` altı bağımsız OpenSCAD kesişimini denetler. `scripts/mechanical/check_v11.py` artık bu hizalama raporunu da yeniler ve sonucu genel mekanik rapora ekler.

Altı CSG sorgusu rapordaki boş/dolu sonuçlarını yeniden üretir; bu testlerin geçmesi ürünün mekanik kabulü değildir. Kaba pil/pencere geometrisi ve staged PCB koordinatları kullanılmıştır. Gerçek PCB montaj yüksekliği, lehim, kılavuz toleransı, sızdırmazlık, erişilebilirlik ve kullanım ömrü fiziksel numune ile doğrulanmadı. Tam yerleşimdeki beş çakışma ve henüz yerleşmeyen 128 R/C devam ediyor.
