# Pasif parçaların birlikte yerleştirildiği güncel çalışma

47 × 41 × 9,85 mm kasa hedefinde, parça boyutları ve montaj boşlukları korunarak **238 gerçek footprint içeride / 16 dışarıda** sonucu elde edildi. Önceki [motor bölgesi yerleşimi](../motor-egress/README.md) 217/37 idi. Bu ilerleme tam devre yerleşimi veya üretim onayı değildir.

[KiCad projesi](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Görsel](joint-placement/preview.png) · [Bağımsız kontrol](joint-placement/readback-check.json) · [Karşılaştırma](comparison-check.json).

## Arama ve sonuç

Önce motor-egress yerleşimindeki bütün pasif dışı konumlar sabit tutularak 193 direnç/kondansatör birlikte dağıtıldı. Bu [kontrol varyantı](../passive-repack/README.md) 48 denemede 232/22 sonucunu verdi.

Daha sonra 512 ana yerleşim değerlendirildi. Gerekli bütün pasif dışı parçaların yerleşebildiği her adayda 193 pasif, aynı boyuttaki kutular gruplanarak altı farklı puanlama ile yeniden dağıtıldı. Her boş dikdörtgenin dört köşesi denendi; daha kötü sonuç veren düzeltme atıldı. 332 numaralı ana yerleşim seçildi. Bütün şema elemanları korunur; hiçbir parça devreden çıkarılarak yer kazanılmadı. Eşit boyutlu parçaların referans sırası geometrik seçime hizmet eder, elektriksel öncelik değildir.

| İnceleme | İçerideki gerçek footprint | Dışarıdaki gerçek footprint |
|---|---:|---:|
| Motor konum kısıtlı önceki çalışma | 217 | 37 |
| Aynı ana konumlarda pasifleri yeniden dağıtma | 232 | 22 |
| 512 ana yerleşim ve pasifleri birlikte arama | **238** | **16** |

Dışarıda **13 gerekli 100 nF kamera kondansatörü** var: C703, C706, C709–C719. [Tam liste](remaining-passives.csv). Diğer üç footprint J2/J701/U604; bunların yerine yalnız aday alan kutuları bulunuyor, onaylanmış pinli ikameler yok. Mevcut OV2640 elektrik devresi ile OV3660 mekanik kamera adayı arasındaki besleme/firmware uyuşmazlığı sürüyor. Hiçbir bypass kondansatörü isteğe bağlı sayılmadı; bu yerleşim çalışan kamera devresi değildir.

## Bağımsız doğrulama

- 254 footprint’in pad geometrisi, pin/net eşleşmesi ve değerleri önceki KiCad dosyasıyla karşılaştırıldı.
- Yerleşmiş parçaların 967 padinin köşeleri gerçek kart sınırında. Montaj kutuları birbiriyle çakışmıyor.
- 3 karşı yüz RF rezervi, 3 servis deliği boşluğu, 5 üst yüz yükseklik kuralı ve 2 motor bağlantı bölgesi korundu.
- Alan hesabı ve parça boyutları önceki çalışmayla aynı. Güncel motor lehim pedlerinin aralığı ve lehim pastasız oluşu korundu.
- Motor bağlantılarının ilgili kasa çıkışına kuş uçuşu uzaklığı yaklaşık 14,8 / 3,1 mm; [pad kontrolü ve çizimi](egress.png) hazır. Bunlar kablo boyu veya geçişin doğrulanması değildir.
- Eksik zorunlu parça bırakan tek denemelik arama hata verdi ve mevcut dosyaları değiştirmedi; [kontrol kaydı](failed-trial-check.json).

Yerleşim ve motor çizimleri görsel olarak incelendi. Aktif elektrik PCB’si ve firmware değiştirilmedi. İnceleme dosyasında eski yollar kaldırılmıştır; bypass yakınlığı, akım döngüleri, antenler, tam yükseklik, FPC/kablo güzergâhları, kasa basıcıları, mekanik tutma ve tam yönlendirme henüz doğrulanmadı. Kart üretime hazır değildir; 60 g ve pil ömrü hedefleri bu çalışmayla ölçülmüş olmaz.

## Yeniden üretim

```sh
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --passive-pool --trials 512
python3 scripts/hardware/check_v11_joint.py --passive-pool
python3 scripts/hardware/check_v11_passive_repair.py --pool
python3 scripts/hardware/check_v11_motor_egress.py --passive-pool
python3 scripts/hardware/preview_v11_joint.py --passive-pool
```

KiCad proje ayarları ve fp-lib-table, motor-egress incelemesinden korunur. `scripts/common/passive_packing.py` salt tamsayı geometri yardımcısıdır; cihaz kurallarını çağıran paketleyici uygular, ayrı kontrol betiği gerçek KiCad dosyasını geri okur. Önceki çalışma karşılaştırma için tutulur.
