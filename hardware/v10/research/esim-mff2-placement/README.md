# Gerçek MFF2 eSIM ile 47 × 41 × 9,85 mm yerleşim incelemesi

PICO-1 devresindeki U604 artık küçük WLCSP alan kutusuyla temsil edilmiyor. Bu ayrı çalışmada mevcut **ST4SIM-200M MFF2 mühendislik footprint’i**, sekiz pedi ve devre bağlantılarıyla hesaba katılır. Devredeki 242 parça korunur; eSIM ailesi, pin eşlemesi veya firmware değiştirilmedi. J2 ve J701 hâlâ kesinleşmemiş arayüz kutularıdır.

[Model kontrolü](whole-board-cp/model-check.json) · [Alan hesabı](whole-board-cp/area-screen.json) · [Kaynak ve varsayımlar](source.json).

## Sonuç: tam yerleşim bulunamadı

Beş kayıtlı arama tamamlandı: 110 saniye eski konumlara bağlı, 160 saniye serbest, 100 saniye yalnız zorunlu parçalar, dar bölge ve 120 saniye geniş bölge. Dört arama `UNKNOWN`; dar bölge araması 1,46 saniyede yalnız kendi sabit konumları altında `INFEASIBLE` döndü. [Arama kayıtları](whole-board-cp/search-history.json) kaynak, başlangıç ve sonuç SHA256 değerlerini içerir. **Hiçbiri uygulanmadı; bu klasörde yeni yerleşmiş PCB yoktur.**

[Önceki görüntülenebilir KiCad PCB’si](../pico1-candidate/joint-placement/rehber-pico1-placement.kicad_pcb), 210 içeride / 32 dışarıda olarak korunur; o sonuçta U604 hâlâ yalnız küçük rezervle temsil edilir. Bu sayı gerçek MFF2’nin yerleştiğini göstermez. Yeni model denetimi 16 yön/pad eşlemesini ve 242 parça kapsamını geçti. [Regresyon kontrolü](regression-check.json), önceki kartın değişmediğini ve eksik parça, yanlış net, kaydırılmış kondansatör ile kapatılmış eSIM bakır yasak bölgesinin denetimde reddedildiğini kaydeder. Yeni MFF2 yerleşiminin pozitif geri okuması, uygulanabilir çözüm olmadığı için çalıştırılmadı.

## Korunan ve eklenen koşullar

190 mevcut girişin geometrisi değişmedi. U604 için iki yüzde dört yön eklendi; C614/C615 yerleşimde zorunlu hale getirildi. Toplam **191 giriş / 57 zorunlu giriş** vardır. Kalan R/C elemanlarının arama algoritmasında isteğe bağlı olması, elektrik devresinden kaldırılabilecekleri anlamına gelmez.

Önceki beş SiP/GNSS yakınlığı, güç/kamera/LTE grupları, montaj alanları, karşı yüz RF/delik boşlukları ve motor çıkış bölgeleri korunur. U604 pin 8 ile C614 pin 1 arasına en fazla 1,5 mm, C615 pin 1 arasına 2,5 mm aynı yüz Manhattan uzaklığı eklendi. Bunlar **proje yerleşim hedefidir**, üreticinin sayısal sınırı değildir; gerçek iz uzunluğu, toprak dönüşü veya elektriksel performans kanıtı sayılmaz.

[ST DB4082 Rev5](https://www.st.com/resource/en/data_brief/st4sim-200m.pdf), basılı 13. sayfa paket için 1,0 mm azami yükseklik verir. Varsayılan 0,15 mm lehim payıyla 1,15 mm; mevcut 1,40 mm alt boşluk hesabında 0,25 mm koşullu pay kalır. Bu, bütün kartın yükseklik denetimi değildir. MFF2 lehim alanları ve merkez metal altında ayrılan bakır yasak bölgesi hâlâ proje mühendislik taslağıdır; üretici/montaj onayı bekler.

Kondansatörler 100 nF + 680 nF olarak korunur. ST’nin 100 nF + 1 µF önerisi ile modemin en fazla 1 µF USIM yükü arasındaki sapma çözülmedi. Seçilen toplam nominal 0,78 µF, pozitif %10 toleransta 0,858 µF’tır; parazitler, etkin kapasite ve açılış davranışı ayrıca doğrulanmalıdır.

## Alan ve arama sınırı

MFF2’nin mevcut courtyard’ı 6,85 × 5,85 mm; kutu yuvarlama payıyla çözücüde 40,123316 mm² yer tutar. Küçük WLCSP rezervi kaldırıldı. İki yüzde sabit alanlardan sonra toplam 1.151,916750 mm², bütün hareketli parça kutuları için gereken asgari toplam 1.093,468540 mm² vardır. Toplam alan yeterliliği, kesintisiz yer veya yol çekme imkânını kanıtlamaz.

[Bağımsız boş dikdörtgen taraması](whole-board-cp/anchor-free-space-screen.json), önceki 54 zorunlu grubun konumu sabit tutulursa U604 gövdesinin dahi sığacağı yer kalmadığını gösterir. Bu yalnız o sabit konumlar için geçerlidir; bütün tasarımın imkânsız olduğu sonucu çıkarılamaz. Süre sınırlı çözücünün `UNKNOWN` sonucu da imkânsızlık kanıtı değildir.

## Tekrar üretme

```bash
source scripts/env.sh
python3 scripts/hardware/prepare_v11_mff2_placement.py
python3 scripts/hardware/check_v11_mff2_model.py
python3 scripts/hardware/screen_v11_mff2_anchors.py
python3 scripts/hardware/seed_v11_mff2_neighborhood.py
```

Çözücü `scripts/common/solve_v11_power_groups.py` üzerinden OR-Tools 9.14.6206 ortamında çalışır. Başarılı çözümü uygulamak için PICO betiklerine `--review-folder esim-mff2-placement` verilir. Eski 254 parçalı applier bu 242 parçalı devreye uygulanmaz. Arama dosyaları ve süreleri sonuç kaydında tutulur.

Operatör profilli kesin eSIM sipariş kodu, aktivasyon altyapısı, Türkiye IMEI/şebeke uygunluğu, tam yerleşim, yollar, kamera/FPC, antenler, pil süresi ve kordon dahil 60 g henüz doğrulanmadı. Küçük paket alternatiflerinin [arayüz araştırması](../compact-esim/interface-research.json) ayrı tutulur.

Yerel arama için alt yüzde U604 ve iki kondansatörü birbirini kesmeyen somut konumlara alındı. Bu alanla kesişen C201, C202, J201, R403, U201 ve U708 girişleri serbest bırakıldı; SiP besleme yakınlıklarının iki ucu birlikte taşınabilir. Diğer zorunlu gruplarla yeni eSIM grubu toplam 52 sabit giriş oluşturur. Bu özel başlangıç, diğer serbest konumların uygun olduğu anlamına gelmez.

İlk dar bölge araması bu sabit konumlar altında `INFEASIBLE` döndü. İkinci bölgesel model, yeni eSIM kutularının çevresindeki 5 mm şeridi de boşaltır: 37 eski girişin konumu serbest bırakılır, yeni eSIM üçlüsü dahil 40 zorunlu giriş sabit kalır. Bu değişiklik geometrileri küçültmez ve yakınlık koşullarını gevşetmez. Ayrı başlangıç dosyaları `neighborhood-margin5000-*` adıyla korunur.
