# Motor kablolarının kasa duvarından geçişi

**Kasa modeline iki geçiş açıklığı eklendi.** Önceki kordon kanalları kasa yan duvarlarına ulaşıyor, fakat duvarları geçemiyordu. Açıklıklar 2 mm genişliğinde ve 1 mm yüksekliğindedir; iki kordon kanalının mevcut Y/Z konumları korunur. Gövde sınırı 47 × 41 × 9,85 mm kalır.

- [Güncel kasa STL'si](../stl/base.stl), [OpenSCAD kaynak](../rehber_mini.scad), [ölçüler](../interface.json).
- [Kesit](sections.png), [bağımsız kontrol](check.json), [önceki kapalı duvarlı taban](base-before-ports.stl).

Her açıklıkta önceki duvarın 2 mm³ malzemesi geçişi kapatıyordu. Yeni modelde geçişlerin içi, kordonlar dahil OpenSCAD kesişim kontrolünde boştur. Sınırda çakışan sıfır kalınlıklı yüzeyleri dışlamak için açıklık içinden 0,001 mm pay alınır. STL hacim farkı toplam 4 mm³; dış sınırlar değişmez. Kapalı bir STL ağı olması, kasanın su geçirmez olduğu anlamına gelmez.

Kart üzerindeki M501/M502 alanları motor gövdesi değil, iki kablo lehim pedidir. Bunlar küçültülmedi veya taşınmadı. [Motor veri sayfası](https://precisionmicrodrives.com/cdn/catalog_product/396d1ea7-4702-4e8e-9a74-30515124a196/307-105-datasheet.pdf) 32 AWG kablo, 100 ±3 mm uzunluk ve 1,5 ±0,5 mm soyulmuş uç belirtir. Sayfa 5'in çizimi görsel olarak incelendi; kesin yalıtımlı kablo çapı ve izin verilen büküm yarıçapı verilmediğinden bunlar varsayılarak pad küçültülmedi.

**Bu, tamamlanmış kablo bağlantısı değildir.** Sol açıklığın içinde pil dönüş alanını sınırlar. Kablo yolları, kordonun kasaya tespiti, çekme yükünün lehimden alınması, esneme ömrü ve conta/kapama ayrıca tasarlanmalıdır. Açıklıkların kablo toleranslarını karşıladığı veya sızdırmaz olduğu iddia edilmez. Sonraki [PCB bağlantı konumu incelemesi](../../../hardware/v10/research/motor-egress/README.md) pedleri ilgili kenarlara taşır; açıklıkların ölçüsünü değiştirmez.

```bash
python3 scripts/mechanical/build_v11_mechanical.py
source scripts/mechanical/mechanical_env.sh
openscad -o mechanical/v11/stl/base.stl -D 'part="base"' mechanical/v11/rehber_mini.scad
# numpy ve trimesh içeren Python ortamında:
python3 scripts/hardware/check_v11_motor_passages.py
python3 scripts/mechanical/check_v11.py
python3 scripts/mechanical/preview_v11_motor_passages.py
```

Önceki taban STL'si karşılaştırma kaydıdır; üretim dosyası olarak kullanılmamalıdır. Fiziksel numune testi yapılmadı.

Güncel yerleşim referansı: [pasif-pool KiCad çalışması](../../../hardware/v10/research/passive-pool/README.md), 238/16. `check.json` içindeki motor ped konumları bu rapora göre güncellendi; kasa geometrisi ve geçişler değişmedi. Tam kablo yolu hâlâ doğrulanmadı.
