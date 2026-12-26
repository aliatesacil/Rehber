# Şarj pedi uçlarının düz kesimi (deneme)

23 Aralık 2026. **Çizim hesabıdır: parça basılmadı, yay alınmadı, temas ölçülmedi. Ana çizim ([hissedilmez84.scad](../hissedilmez84.scad)) değişmedi.**

## Sorun

Kart düz, taban eğri. Tabana gömülü üç şarj pedinin iç ucu bugün tabanın eğrisini izliyor. Kart altıyla arası ortada 1,60 mm, yanlarda bedene göre 1,84–2,08 mm. Seçilen yay (Harwin S7271-45R) 1,40–1,70 mm'de çalışır, serbest boyu 2,00 mm'dir. Yan yaylar küçük bedenlerde değmez, büyüklerde yeterli kuvvetle basmaz.

## Çözüm

Üç pedin iç ucu aynı düzlemde, z = 1,05 mm'de biter. Kart altıyla arası her bedende ve üç temasta **1,55 mm** olur.

- Yan pedler 0,29–0,53 mm uzar, ortadaki 0,05 mm.
- Cilde bakan yüz, pedin başı ve tabanın kalınlığı aynı kalır.
- Ortadaki uç bu hâliyle nabız körüğünün yapışma bandına 0,00 mm kalırdı (bağımsız incelemenin bulgusu). O kenar kırpıldı; arada 0,2 mm var.

## Ölçüm: yedi bedende

| Ne | Sonuç |
|---|---|
| Ana çizimin ped ve yay geçen üç probu (4, 5, 20) | en çok 0,00022 mm³ (değen yüzlerin yuvarlama artığı; ana çizimde de aynı) |
| Rev A kartının parçaları, yaylar dahil | pedlerle kesişmiyor, 0,2 mm'den yakın parça yok |
| Üç ped ve taban | kapalı gövdeler; ped 3 parça, taban tek parça |
| Eski pedden eksilen hacim | 0,000 mm³: ped yalnız içeri doğru uzuyor |
| Yayın değdiği nokta | uç yüzeyinin kenarından en az 0,4 mm içeride |
| Bilerek bozma: ped 0,20 mm uzun, yay 0,20 mm alçak | ikisi de yakalandı, hacim beklenen değerde |

Yay, üreticinin 3,50 × 1,50 mm gövdesi kadar **dolu bir kutu** olarak alındı; gerçek yay daha az yer tutar.

## Bu deneme neyi göstermez

- **Kartı yükseklikte tutan parça bu denemede yok**; [ayrı denemede](../kart-tutucu-denemesi/README.md) çizildi. Üç yay kartı birlikte en az 1,2 N ile yukarı iter. 1,55 mm ancak kart z = 2,60'ta sabitlenirse geçerlidir; çalışma payı ±0,15 mm'dir.
- Kuvvet, aşınma, ter ve korozyon denenmedi.
- Ped, taban ve kart anma ölçüsüyle alındı; üretim payı yok.

Ana çizime öbür gövde düzeltmeleriyle birlikte, tek seferde işlenecek: [liste](../../../docs/architecture/FINAL_URUN.md#gövdenin-bir-sonraki-düzeltmesi-v84ten-sonra).

## Dosyalar

| Dosya | İçerik |
|---|---|
| [ped_ucu84.scad](ped_ucu84.scad) | Ana çizimi içine alır, ped ve yay modüllerini değiştirir |
| [sonuc.json](sonuc.json) | Yedi bedenin ölçümü |

```sh
P=.tools/placement-python/bin/python
$P scripts/mechanical/v84_pad_tips.py            # openscad PATH'te; 16 çekirdekte ≈30 dakika
$P scripts/mechanical/v84_pad_tips.py --board    # yalnız kart yerleşimi değiştiyse, ≈1 dakika
$P scripts/mechanical/v84_pad_tips.py --check    # kayıt güncel mi (OpenSCAD istemez)
```
