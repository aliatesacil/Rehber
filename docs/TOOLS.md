# Yerel araç zinciri (`.tools/`)

`.tools/` git dışındadır ve makineye özel araçları/önbellekleri tutar. Proje kaynağı değildir; silinirse yeniden kurulabilir.

## İçerik

| Yol | Boyut (yaklaşık) | Görev |
|---|---:|---|
| `.tools/android-sdk/` | 2,7 GB | Android SDK ve sistem imajları |
| `.tools/android-avd/` | 1,0 GB | Emülatör diski |
| `.tools/gradle-home/` | 0,8 GB | Gradle önbelleği |
| `.tools/java/` | 0,3 GB | JDK 21 |
| `.tools/placement-python/` | 0,3 GB | OR-Tools/trimesh/shapely sanal ortamı |
| `.tools/build-stm32u575-*` | temizlendi | ARM derleme çıktıları (yeniden üretilir) |
| `.tools/kicad/` | varsa | KiCad CLI ve kütüphaneleri; yoksa `check.sh` ERC/DRC adımını atlar |
| `.tools/stm32-downloads/` | 0,1 GB | ARM toolchain arşivi |
| `.tools/ocr-debs/` | 0,02 GB | Tesseract 5.5 + `tur`/`eng`/`osd` verisi (Debian trixie paketleri `dpkg-deb -x` ile `root/` altına açıldı; kök yetkisi gerekmez). `scripts/tests/benchmark_dual_reader.py` sistemde `tesseract` yoksa bunu kullanır |
| `~/.arduino15/` | ≈5,6 GB | arduino-cli ESP32 çekirdeği 3.3.11; PoC ve deneme taslakları bununla derlenir (`--config-file` yazılmaz). Eski v10/v11 betikleri `.tools/esp32.yaml` ile `/tmp/rehber-v03-tools/`'daki 3.3.2'yi arar; o klasör yeniden başlatmada silinir: `.tools/arduino-cli core install esp32:esp32@3.3.2 --config-file .tools/esp32.yaml` |

## Kullanım

```sh
source scripts/env.sh
```

`scripts/env.sh`; KiCad, JDK, Android SDK, Gradle ve ARM araçlarını PATH'e ekler. Sistem araçları da kullanılabilir; `.tools/` zorunlu değildir.

## Temizlik

```sh
# Yeniden üretilebilir derleme çıktıları
rm -rf .tools/build-*

# Geçici log/tmp/bak dosyaları
find .tools -maxdepth 3 \( -name '*.log' -o -name '*.tmp' -o -name '*.bak' -o -name '*.lck' \) -delete
```

## Taşıma (isteğe bağlı)

`.tools/` proje dışına taşınacaksa `scripts/env.sh` içine `REHBER_TOOLS` değişkeni ve geri düşme yolu eklenmeli. Taşımadan önce Android/KiCad/ARM derlemelerinin çalıştığı doğrulanmalı.

## Git politikası

- `.tools/` asla commit edilmez.
- Yeni büyük ikili dosyalar (STL/PDF/ZIP/PNG) önce `artifacts/` veya ilgili `checks/` klasörüne konur; zorunlu değilse git'e eklenmez.
- Mevcut büyük dosyalar silinmeden önce `git ls-files` ve yedek kontrol edilir.
