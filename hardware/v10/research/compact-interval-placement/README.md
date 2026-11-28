# Bütün parçaları koruyan daha küçük yerleşim modeli

Gövde hedefi **47 × 41 × 9,85 mm**, kordon/toka dahil ağırlık hedefi **en fazla 60 g**. Bu çalışma [237 parçalı KiCad adayının](../bias-consolidation/rehber-pico1.kicad_pro) sayısal yerleşim aramasını değiştirir. Devrede, parça ölçülerinde, boşluklarda veya pil konumunda değişiklik yapılmadı.

## Değişen hesaplama

Önceki model aynı parçanın her yön/yüz seçeneği için ayrı çakışma kutuları oluşturuyordu. Yeni model her fiziksel parça ve karşı yüz rezervi için bir kutu kullanır; kutunun konumu, boyutu ve yüzü hâlâ seçilen özgün seçeneğe bağlıdır. Bir seçenekte bulunmayan rezerv o seçenekte etkinleşmez; bulunan hiçbir parça veya boşluk rezervi atılmaz.

Geçerli seçeneklerin çakışma kutusu sayısı **1.836 → 542** oldu. Bu, fiziksel parça sayısının veya gereken alanın azalması değildir. **179 yerleşim girdisinin tamamı**, bunların içindeki 124 bağımsız R/C, sekiz pin yakınlık kuralı ve üç zorunlu çakışmama çifti korunur. Ön/arka yüz bilgisi önceki turda düzeltilen `0/1` veya `F/B` dönüşümünden geçer. Aynı geometrili bağımsız R/C için önceki sekiz sıralama grubu korunur.

İkinci deneme sabit pil, anten, kasa ve dondurulmuş parça rezervlerinin birleşimini de doğrudan çakışma modeline ekler. Bu alanlar ilk modelde de izinli konum aralıklarından çıkarılıyordu. Birleşim ayrık dikdörtgenlere bölündüğü için üst üste gelen sabit rezervler birbirleriyle yapay çakışma üretmez. Yeni alan yasağı veya azaltılmış üretim boşluğu yoktur.

## Kontroller

[Ölçekli iki yüz görünüşü](seed-overlaps.png), değişmeyen başlangıç adayının 62 çakışmasını kırmızı gösterir. Parça avluları ve rezervler çizilir; bu görünüş bakır yolları veya gerçek gövde boyutlarını gösteren native PCB değildir. Modem çevresi gibi montaj rezervleri dış sınıra taşabilir.

| Kontrol | Sonuç ve kapsam |
|---|---|
| Gerçek seçenek geometrisi | 179 gerçek girdi + bir özel örnekte 835 seçenek çözümleyiciden geri okundu; 2.179 kutu oluşumu ve 419 karşı yüz rezervi kaynakla aynı |
| Ön/arka yüz kuralları | Sayısal, metin ve karma kodlama; hareketli/sabit/dondurulmuş pinler: 27 senaryo geçti |
| Bağımsız küçük yerleşimler | 43 örnek, 38.856 olasılık; dondurulmuş parçaların kendi aralarındaki çakışmaları dahil |
| R/C sıralaması | 7.849 yerleşim içindeki 1.998 geçerli durum temsilci çözümünü korur |
| Karşı yüz rezervi | Altı senaryo: rezerv parçayı engeller, seçenekte yoksa alanı boşaltır, gövde aynı yüze geçerse tekrar engeller |
| Sabit rezerv birleşimi | 400 örnekte hücre hücre tam eşitlik ve üretilen kutuların ayrıklığı |

Raporlar [reports](reports) klasöründedir. Küçük sınamalar büyük kartın yerleştiğinin kanıtı değildir. [Tam arama](all-required.json) ve [sabit rezervleri açıkça içeren arama](with-fixed-union.json), sonucun kapsamını ve kullanılan kaynakların SHA256 değerlerini içerir. İlk denemedeki iki betiğin tam tarihsel kopyası [source-snapshots](source-snapshots) altında korunur; güncel betikler ikinci seçeneği de destekler.

`UNKNOWN`, süre sınırında ne geçerli yerleşim ne de imkânsızlık kanıtı bulunduğu anlamına gelir. Başlangıç adayının **62 çakışması**, ancak yeni bir çözüm bağımsız bütün-kart denetiminden geçerse giderilmiş sayılabilir. PCB'ye konum uygulanması, bakır yönlendirme, yükseklik, pil/anten uygunluğu ve gerçek ağırlık ayrı işlerdir.

6 Ekim sonuçları:

| Arama | Hareketli kutu | Sabit birleşim kutusu | Süre | Sonuç |
|---|---:|---:|---:|---|
| Önceki seçenek başına model | 1.836 | Dolaylı konum kısıtları | 120,09 s | `UNKNOWN` |
| Parça başına değişken kutu | 542 | Dolaylı konum kısıtları | 180,10 s | `UNKNOWN` |
| Değişken kutu + açık sabit birleşim | 542 | 37 | 180,10 s | `UNKNOWN` |

Model daha az kutu içerir; bu denemeler daha hızlı çözüm veya fiziksel alan kazancı göstermedi. Hiçbir geçerli çözüm üretilmediği için native KiCad kartı değiştirilmedi.

## Yeniden çalıştırma

OR-Tools 9.14.6206 içeren Python ile depo kökünde:

```bash
python3 tests/placement/interval_geometry_oracle.py
python3 tests/placement/shadow_interval_regression.py
python3 tests/placement/fixed_union_oracle.py
python3 tests/placement/face_encoding_regression.py --compact --fixed-intervals
python3 tests/placement/neighborhood_oracle.py --compact --fixed-intervals
python3 tests/placement/symmetry_oracle.py --compact --fixed-intervals
python3 scripts/hardware/solve_v11_compact_intervals.py --seconds 180
python3 scripts/hardware/solve_v11_compact_intervals.py --seconds 180 --fixed-intervals
```

Üretilebilirlik, çalışan fiziksel bileklik ve 60 g doğrulaması iddia edilmez. Değişmeyen firmware ve Android APK önceki derlemelerdir; bu turda yazılım işlevi eklenmedi.
