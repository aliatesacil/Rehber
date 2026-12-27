# Scriptler

1.485 script, çıktı alanına göre sekiz kategoriye ayrılmıştır. `script_paths.py` bütün adları ve yeni yollarını tutar; eski düz `scripts/<ad>` çağrıları bu modülle çözülür.

| Klasör | Yaklaşık adet | Kapsam |
|---|---:|---|
| `hardware/` | 936 | KiCad, PCB, yerleşim, elektrik, güç, kamera, araştırma denetimleri |
| `mechanical/` | 119 | OpenSCAD, STL, baskı, dilimleme, montaj ve PoC kasa denetimleri |
| `release/` | 150 | Paketleme, release denetimi ve teslim zip'leri |
| `common/` | 87 | Birden fazla alana hizmet eden çözücü/yardımcılar |
| `firmware/` | 74 | ARM/ESP32/nRF derleme ve firmware denetimleri |
| `tests/` | 100 | Test derleyip çalıştıran scriptler |
| `android/` | 2 | Android kaynak/APK denetimleri |
| `tubitak/` | 15 | TÜBİTAK 2204-A rapor şekilleri, DOCX/PDF üretimi, EK BELGELER PDF'i, biçim denetimi, Deney A yürütücüsü, deney analizi |
| Kök | — | `env.sh`, `check.sh`, `script_paths.py` |

## Kullanım

```sh
source scripts/env.sh
python3 scripts/hardware/check_poc82.py
python3 scripts/mechanical/check_poc82.py
python3 scripts/tests/test_u575_input_park.py
```

Script kökü:

```python
R = Path(__file__).resolve().parents[2]
```

Başka bir scripti çağırma:

```python
str(R / 'scripts' / _script_path('check_poc82.py'))
```

`_script_path`, `scripts/script_paths.py` içindeki eşlemeyi kullanır. Yeni script eklerken `SCRIPT_BUCKETS` sözlüğüne kaydını ekleyin.

## Kategoriler

- **hardware:** çıktısı `hardware/` altına giden PCB/elektrik/yerleşim işleri.
- **mechanical:** çıktısı `mechanical/` altına giden CAD/baskı işleri.
- **firmware:** derleme, flash ve hedef firmware denetimleri.
- **release:** zip/paket üretimi ve paket doğrulaması.
- **tests:** test derleyip çalıştıran giriş noktaları.
- **common:** birden fazla kategori tarafından kullanılan çözücüler.
- **android:** Android kaynağı/APK denetimleri.
- **tubitak:** 2204-A raporu ve deney analizleri; ayrıntı `docs/tubitak-2204a/README.md`.

## Notlar

- Bazı scriptler birden fazla alana dokunur; sınıflandırma birincil çıktıya göre yapılmıştır.
- `release/` ve `.tools/` git dışıdır; scriptler buraya yazabilir.
- Fiziksel ölçüm/üretim yapılmadı; script çıktıları yazılım/CAD kanıtıdır.
- Tam liste: `scripts/INDEX.md`.
