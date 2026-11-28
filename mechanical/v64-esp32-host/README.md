# v64 — ESP32-S3 ana kart ile mekanik

Tarih: 3 Kasım 2026 (ayrı klasöre taşındı: 5 Kasım 2026). Kart kaydı: [v64 ana kart](../../hardware/v10/research/v64-esp32-host/README.md).

![v64 kesit](preview/1-cutaway.png)

[v61](../v61-isolated-drive/README.md) mekaniği aynen alındı. Yalnız üç şey değişti:

- **Ana kart parçaları:** Her ayak izi, courtyard × yükseklik kutusu olarak CAD'e eklendi: [host64_bodies.scad](host64_bodies.scad). Dosya [check_v64_host_mech.py](../../scripts/mechanical/check_v64_host_mech.py) ile KiCad kartından üretiliyor.
- **Kullanıcı titreşim motoru (ERM):** nRF9151'in soluna taşındı: X 23,4–30,5, Y 20,2–30,0; uzun ekseni Y yönünde (kırmızı kutu).
- **v48 sabit esnek kablosu (`flex52`) kaldırıldı.** Sağlık kartına giden bağlantı, kısa bir 8 pinli FFC (`ffc64`).

Modül adları v61'deki gibi kaldı (`drum61`, `case61` …); bu üç nokta dışında geometri v61 ile aynı.

## Kontroller

[mechanical-check.json](mechanical-check.json): **31/31 beklendiği gibi** (5 Kasım 2026'da OpenSCAD 2021.01 ile yeniden çalıştırıldı).
- 6 yeni sorgu (32–37), hepsi boş:
  - Üst yüz parçaları ile kasa, gövdeler, güç kartı, tuş tabakası, hoparlör kanalı, vent
  - ±45°'deki sürücü modülü
  - Alt yüz ile kasa tabanı, pil ve sağlık kartı
  - Sağlık FFC'si
  - Yeni yerindeki ERM
  - Tambur süpürmesi
- v61'in 25 sorgusu (1–31) bu geometriyle de geçiyor.

Çalıştırma:
```
OPENSCAD=/yol/openscad python3 scripts/mechanical/check_v64_host_mech.py
```
KiCad'in `pcbnew` modülü yoksa `host64_bodies.scad` yeniden üretilmez, mevcut dosya kullanılır.

Önizleme (bu klasörden):
```
openscad -D part="device" -D case_stl=true [-D cutaway=true] drive64.scad
```

![üstten kesit](preview/2-cutaway-top.png)

## Sonraki sürüm

[v66](../v66-ucuz-yapim/README.md): ucuz yapım. Jenerik ERM yuvası kontrol edildi; kamera modülü ve hoparlör henüz modellenmedi.
