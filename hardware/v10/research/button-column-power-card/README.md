# v55 — Güç kartında düğme basma sütunları (yerleşim taraması)

Tarih: 1 Kasım 2026

**Durum: olumsuz sonuç, benimsenen yerleşim yok.** KiCad kartı üretilmedi; v54 ve v53 dosyaları değişmedi.

## Neden

[v54 3B kontrolü](../elevated-power-card/mechanical-check.json), güç kartının ana karttaki iki üstten basmalı düğmenin tam üstüne geldiğini gösterdi:

| Düğme | Görev | Basma noktası (XY mm) | Kart altında kalan alan |
|---|---|---|---|
| SW201 EVPBB1AAE000 | READ / kamera çekimi | 20,00 / 36,25 | 8,77 / 9,19 mm² |
| SW1 B3U-1000P | Ship / wake | 20,48 / 32,63 | 7,10 / 15,44 mm² |

Kart bu iki düğmenin üzerini kapatıyor ve ikisine de basılamıyor. v54 planı yalnız port zarflarını engel olarak almıştı.

## Denenen düzen

[Planlayıcı](../../../../scripts/hardware/plan_elevated_power_card_v55.py), v54 ile aynı 30 parçayı ve aynı yükseklik kurallarını kullanır. Değişenler:

- SW201: Ø2,0 mm karttan geçen delik (Ø1,5 mm pim + 0,25 mm radyal boşluk, proje varsayımı) ve iki yüzde 0,5 mm kenar payı.
- SW1: Kart kenarı x ≥ 19,477 ve y ≤ 34,127 aralığında çentiklendi. U2/L2 anahtarlama bloğu, iç düzeni korunarak 1,05 mm sola kaydırıldı.
- Q1/R7'nin sabit konumu kaldırıldı, çünkü Q1 SW201'in üstündeydi.
- v54'teki F yüzü port zarfı (11,6–20,1 × 35,2–38,7) SW201 basma noktasını kapsıyordu. Aynı 8,5 × 3,5 mm zarf, delik ve U1 dışına (10,0–18,5 × 35,25–38,75) taşındı.
- Her parça isteğe bağlı; çözücü yerleşen parça sayısını en büyüklüyor. Böylece taşan parçalar adıyla raporlanıyor.

## Sonuç (kanıtlanmış en iyi çözümler)

| Senaryo | Yerleşen | Yerleşemeyen | Çıktı |
|---|---|---|---|
| Q1 mevcut SOT-23 (1,2 mm) | 25 / 30 | C10, C11, C6, C8, Q1 | [packing-sot23.json](packing-sot23.json) |
| Q1 varsayımsal 2N7002 sınıfı SOT-883 (≤0,5 mm, hoparlör üstüne inebilir) | 26 / 30 | C501, C6, C8, C9 | [packing-sot883.json](packing-sot883.json) |

Her iki senaryo OPTIMAL çıktı. Bu kısıtlarla mevcut 20,8 × 8,05 mm dış hat, düğme sütunlarını koruyarak 30 parçayı taşıyamıyor.

Tanı sırasında ara bir hata da bulundu. İlk denemede delik engeli eski port zarfıyla çakışıyordu, bu da modelin anında "çözümsüz" demesine yol açıyordu. Port zarfı taşınınca bu çelişki ortadan kalktı.

## Sonraki seçenekler

1. **Ana karttaki düğmeleri taşımak:** SW201/SW1'i kart dış hattının dışına almak. Bunun için v53 ana kartta yer değişikliği ve yeniden yollama gerekir; kasa basma noktaları da buna göre ayarlanmalı.
2. **Kartı büyütmek veya ikinci bir alçak bölge açmak:** Kasa, batarya ve kamera hareket sorguları yeniden yapılmalı.
3. **Pasifleri daraltmak:** C6/C8/C9/C10/C11 (0603, 10–22 µF) yerine 0402 veya alçak profilli muadiller ile Q1 için SOT-883. Bu yol MPN seçimi, gerçek kapasitans/DC-bias kontrolü ve yeni ayak izleri gerektirir. Tek başına yetip yetmediği de doğrulanmadı.
4. **Düğmeyi yandan basmalı bir tipe çevirmek:** Kasa tasarımı gerektirir.

Pim tetikleyici, delik çapı ve SOT-883 parçası tasarlanmış veya seçilmiş parçalar değildir. Fiziksel test yapılmadı.
