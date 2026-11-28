# Hoparlör haznesi için bağlı boşluk incelemesi

47 × 41 × 9,85 mm kaba kasa modelinde küçük hoparlörün yanından erişilebilen hava hacmi incelendi. **Kapalı ses haznesi tasarlanmış veya tam cihaz yerleşimi doğrulanmış değildir.**

[Kesitler](sections.png) · [Hesap girdileri ve sonuçları](space.json) · [Bağımsız katı model kontrolü](solid-check.json) · [OpenSCAD modeli](space.scad)

## Sonuç

| Her yüzeyde geometri payı | Toplam boşluk, cm³ | Bağlı bölge sayısı | Hoparlör yanındaki noktaya bağlı hacim, cm³ |
|---|---:|---:|---:|
| 0 mm | 4,1088 | 1 | 4,1088 |
| 0,25 mm | 2,7702 | 1 | 2,7702 |
| 0,50 mm | 1,8606 | 2 | 0,5580 |
| 0,75 mm | 1,2340 | 2 | 0,3248 |

[PUI hoparlör adayının](../../../hardware/v10/research/compact-speaker/README.md) katalog ölçümünde kullanılan 2 cm³, 0,25 mm modelinde sayısal olarak bulunabiliyor. Ancak 0,50 mm payda bağlantı kopuyor ve yan noktaya bağlı hacim 0,558 cm³ kalıyor. Dar geçişlere duyarlılık nedeniyle 2 cm³ hazneyi mevcut tasarımda ayrılmış sayamayız. Bu sonuç daha küçük haznenin işe yaramadığını veya cihazın kesinlikle sığmayacağını da kanıtlamaz; akustik tepki hesaplanmadı ve ölçülmedi.

## Modelin kapsamı

Modem azami gövde + lehim zarfı güncellemesi bu hesaba dahildir. Kaynak `mechanical/v11/interface.json`; dosya özeti sonuç JSON'unda kayıtlıdır. Ön yüz iç hacmi x=1..46, y=1..40, z=3,2..8,85 mm dikdörtgenidir. Bu hacme giren mevcut parça kutuları çıkarıldı; eski SPK yerine x=5,1..18,1, y=31..39, z=3,2..7,2 mm küçük hoparlör rezervi kullanıldı. Pil esnek bağlantısının ve taşıyıcısının x=22,2..38,85, y=21,25..26,25, z=3,65..8,45 mm çevre kutusu da engeldir.

Her pay denemesinde iç kutu o miktarda küçültülür, engeller her yöne o miktarda büyütülür. Bu işlem bir geometrik duyarlılık incelemesidir; duvar kalınlığı veya garantili kanal çapı değildir. Hava hücreleri ortak yüzleri üzerinden bağlanır. x=19, y=34, z=5 mm beyaz nokta yalnız hoparlörün yanındaki serbest hacmi seçer; **gerçek arka menfez değildir**. Hoparlör rezervi PCB yüzeyine oturur; gerçek arka menfezden bu hacme kanal henüz tanımlanmadı.

Bu çalışma son birleşik KiCad yerleşimiyle aynı parça konumlarını kullanmaz. İki inceleme birleştirilerek tam cihaz kanıtı çıkarılamaz. Tam BOM yükseklikleri, antenler, kablolar, yapıştırıcılar, contalar, tutucular ve ısıl ihtiyaçlar eksiktir. Dikdörtgen iç köşeler gerçek yuvarlatmalara göre fazla hacim sayar; FPC çevre kutusu ve rezervler ise gerçek bazı boşlukları kapatabilir. Dolayısıyla değerler gerçek ürün için garantili üst veya alt sınır değil, yalnız belirtilen modelin sonuçlarıdır. Parçalar arasındaki serbest hava kendiliğinden kapalı akustik hazne oluşturmaz.

## Doğrulama ve yeniden üretme

0,25 ve 0,50 mm denemeleri ayrıca OpenSCAD fark işlemiyle STL olarak üretildi. Kapalı ağ hacimleri hücre hesabıyla 0,000001 cm³ tolerans içinde eşleşti. STL'nin ortak kenarlarla bağlı yüzleri bağımsız olarak sayıldı: sırasıyla bir ve iki katı bileşen; ayrı bileşen hacimleri de eşleşti. Bu, yalnız hesap geometrisinin kontrolüdür.

Python için NumPy ve trimesh gerekir; PNG dönüşümü için CairoSVG kullanılır.

```bash
python3 scripts/mechanical/analyze_v11_acoustic_space.py
source scripts/mechanical/mechanical_env.sh
openscad -D clearance=0.25 -o mechanical/v11/acoustic-study/free-space-025.stl mechanical/v11/acoustic-study/space.scad
openscad -D clearance=0.5 -o mechanical/v11/acoustic-study/free-space-050.stl mechanical/v11/acoustic-study/space.scad
python3 scripts/mechanical/check_v11_acoustic_space.py
python3 scripts/mechanical/preview_v11_acoustic_space.py
```

Sonraki mekanik karar için gerçek hoparlör arka menfezi, conta ve tutucu çizimi; bütün elektroniklerin konum/yüksekliği; gerçek kapalı hazne ve bağlantı kanalı gerekir. Ses yeterliliği numunede doğrulanmalıdır. Aktif elektrik PCB'si ve firmware bu incelemede değiştirilmedi.
