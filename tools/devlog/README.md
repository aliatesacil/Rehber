# Devlog araçları

Masaüstündeki `~/Desktop/devlog` klasörünü üretir.

| Dosya | Ne yapar |
|---|---|
| `build_devlog.py` | Projedeki bütün `.md` ve `.svg` dosyalarını ve belgelerin gösterdiği `.png` önizlemeleri `~/Desktop/devlog` içine kopyalar. Sonra `DEVLOG.md` (tek uzun metin) ve `index.html` (gezilebilir görüntüleyici) dosyalarını yeniden yazar |
| `part1.py`, `template.html` | Belgeleri ayrıştıran kod ve görüntüleyici şablonu. İlk devlog'u kuran aracın geçici klasöründen 6 Kasım 2026'da buraya taşındı |

## Güncelleme

```bash
python3 tools/devlog/build_devlog.py
```

## Not

Eski üretici, iç içe bağlantılı resimlerde (STM32 sürücü lisansı) sayfaya `\x00` baytı bırakıyordu; `part1.py` bunu artık temizliyor.
