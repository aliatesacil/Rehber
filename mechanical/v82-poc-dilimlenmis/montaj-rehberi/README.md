# v82 rev8 — PoC kasası birleştirme rehberi

30 Kasım 2026. Basılmış parçalardan çalışan cihaza 8 hazırlık ve 22 montaj adımı, 114 çizim.

- **[REHBER-PoC-Birlestirme-Rehberi.pdf](REHBER-PoC-Birlestirme-Rehberi.pdf)** — yazdırmak için (40 sayfa, A4 yatay)
- **[index.html](index.html)** — tarayıcı ve telefon için; “Bitti” kutuları o tarayıcıda saklanır
- `page.html` — aynı sayfanın yayımlanan gövdesi, `img/` — çizimler

Basılan parçalar `poc82.scad`'in kendi ağlarıdır. Modüller tanınsın diye temsili çizildi; yerleri ve dış ölçüleri CAD'dendir. Adım sırası CAD'deki 23 adımın (`part_n`) ve malzeme listesinin *Montaj* sayfasının sırasıdır.

## Yeniden üretme

```bash
OPENSCAD=<klasör>/usr/bin/openscad .tools/placement-python/bin/python scripts/mechanical/guide_poc82/build_guide_poc82.py
```

Ölçü değişince çizimler kendiliğinden güncellenir. Metin: [content.py](../../../scripts/mechanical/guide_poc82/content.py). `gcc`, `firefox` ve `gs` gerekir.

## Kaynaklardan farkı

- **Kubbe öne alındı:** Malzeme listesinde Montaj 12'de yapıştırılıyor. Burada hazırlıkta yapıştırılıyor; ±45° denemesi kubbeli kapakla yapılabiliyor.
- **±45° denemesi pille:** Servo `Pil_SW`'den besleniyor, yalnız USB ile dönmez. Program USB'den yüklenir, deneme USB çıkarılıp anahtar açılarak yapılır.
- **Pil ne zaman bağlanır:** Malzeme listesi ve CAD bunu ve pil fişinin yerini tanımlamıyor. Rehber, pili GPS rafından hemen önce (adım 9), anahtar kapalıyken bağlatıyor. İlk numunede denenmeli.
- **Pin sıralarının yönü çizilmedi:** Sıra içindeki pin düzeni verildi; hangi sıranın solda kaldığı kaynaklarda kesin olmadığı için her kablo süreklilik ölçümüyle doğrulatılıyor.
