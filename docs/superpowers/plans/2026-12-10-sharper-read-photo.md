# Daha net okuma fotoğrafı — Uygulama planı

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Oku/Sor'da en çok 0,5 s bekleyip en sabit anda çekmek ve kareyi telefon tarzı işlemek (parlaklık, yerel kontrast, hafif keskinlik); işlemenin okumaya etkisini ölçüp yalnız yardım ettiği okuyucuya uygulamak.

**Architecture:** Sabit an beklemesi `Bridge.request_read` içinde, `AutoTrigger`'ın önizleme ölçüleriyle (hareket, netlik, zirve). İşleme ayrı bir modülde (`photo_enhance.py`, OpenCV); `OllamaReader` Gemma'ya ve Tesseract'a giden kareyi iki ayrı bayrakla seçer. Ölçüm betiği yapay loş/düz/yumuşak sayfalarda ham ↔ işlenmiş CER verir.

**Tech Stack:** Python 3.13 (`.tools/placement-python`), OpenCV 5.1 + NumPy, PIL, Ollama (gemma4:e4b-it-q4_K_M), Tesseract (.tools/ocr-debs), unittest.

**Spec:** `docs/superpowers/specs/2026-12-10-sharper-read-photo-design.md`

## Global Constraints
- Sabit an beklemesi en çok 0,5 s (`steady_wait=0.5`); otomatik okuma beklemez (zaten sabitken tetikler).
- İşleme 1600×1200 karede ≤ 150 ms (hedef ~50 ms); firmware değişmez.
- `--no-enhance` işlemeyi kapatır. Sayı doğrulaması (Tesseract) zayıflamaz: Tesseract'a giden kare ancak ölçüm iyileştiriyorsa işlenmiş olur.
- Ölçüm tohumları: bu ölçümün dizisi 40 (ayar), 41 (doğrulama); tabela ölçümü 34 (ham ↔ işlenmiş eşli). Harcanan tohum tekrar kullanılmaz.
- Sayfa metni Türkçe: bekleme etiketi "Sabit tutun…".

## Review Focus
1. Kart önizleme göndermiyorsa (kamera takıldı) sabit an beklemesi 0,5 s'yi aşmamalı → Task 1 testi.
2. Elle okuma beklerken otomatik okuma ikinci bir READ göndermemeli → Task 1 testi.
3. Bozuk JPEG işlemeye girerse çökmemeli, ham kare kullanılmalı → Task 2 testi.
4. Aşırı parlak / zaten iyi kare bozulmamalı (gamma yalnız loşta, CLAHE sınırlı) → Task 2 testi.
5. İşleme başarısızsa okuma yine olur ve sonuçta işlenmediği yazar → Task 4 testi.

---

### Task 1: Sabit an deklanşörü

**Files:**
- Modify: `scripts/hardware/usb_read_bridge.py` (`Bridge.__init__`, `request_read`, `status`, `main` argümanı)
- Modify: `scripts/hardware/bridge_page.html` (`renderState`: aşama `steadying`)
- Test: `tests/poc/usb_read_bridge_test.py` (`BridgeTest`)

**Interfaces:**
- Produces: `Bridge.steady_wait: float = 0.5`; `Bridge.wait_steady(max_wait: float) -> dict` → `{'waited_ms': float, 'steady': bool, 'motion': float|None, 'sharp': float}`; `request_read` sonucunda `out['shutter']` bu sözlük (otomatik okumada `{'waited_ms': 0, 'steady': True, 'skipped': 'auto'}`); `status()['stage'] == 'steadying'` beklerken.
- Kural: sabit = `motion is not None and motion < trigger.still and sharp >= trigger.min_sharp and sharp >= trigger.rel * peak` (AutoTrigger'ın kendi eşikleri). Bekleme `reading=True`'dan ÖNCE yapılır (auto_loop ölçmeye devam etsin); `read_lock` tutulur (otomatik okuma `blocking=False` ile None alır).

- [ ] Step 1: Testler (FakeDevice + `b.trigger.status`'u elle ayarlayarak):
  - `test_steady_scene_is_shot_at_once`: status sabitken `r['shutter']['steady'] is True` ve `waited_ms < 150`.
  - `test_moving_scene_waits_at_most_half_a_second`: hareket hep 20 → `r['shutter'] == {..., 'steady': False}`, `450 <= waited_ms <= 700`.
  - `test_no_preview_frames_do_not_hang_the_shutter`: önizleme kesik → toplam `request_read` süresi bekleme için ≤ 0,7 s ek.
  - `test_auto_read_does_not_wait_and_cannot_cut_in`: `request_read(source='auto')` → `shutter['skipped'] == 'auto'`; elle okuma beklerken `request_read(source='auto', blocking=False)` → `None`.
  - `test_page_sees_the_shutter_wait`: beklerken `status()['stage'] == 'steadying'`.
- [ ] Step 2: Çalıştır, düştüğünü gör: `.tools/placement-python/bin/python -m unittest tests/poc/usb_read_bridge_test.py -k shutter -k steady`.
- [ ] Step 3: Uygula. `--steady-wait` argümanı (varsayılan 0.5, 0 = kapalı). Sayfada `stage === 'steadying'` → etiket "Sabit tutun…" (sarı, `busy`).
- [ ] Step 4: Bütün köprü testleri: `.tools/placement-python/bin/python -W error -m unittest tests/poc/usb_read_bridge_test.py tests/poc/face_registry_test.py` → OK.

### Task 2: Telefon tarzı işleme modülü

**Files:**
- Create: `scripts/hardware/photo_enhance.py`
- Test: `tests/poc/photo_enhance_test.py` (check.sh'a ekle); `scripts/script_paths.py`'a kaydet.

**Interfaces:**
- Produces: `enhance(jpeg: bytes, *, target_mean=118.0, clahe_clip=2.0, clahe_grid=8, sharpen=0.6, sigma=1.2, quality=92) -> tuple[bytes, dict]`; bilgi sözlüğü `{'ok': bool, 'mean_before': float, 'mean_after': float, 'gamma': float, 'ms': float, 'error'?: str}`. Bozuk girdide `(jpeg, {'ok': False, 'error': ...})`.
- Yöntem: LAB'a çevir; L ortalaması `target_mean`'in altındaysa gamma ile yükselt (gamma ≤ 1, en düşük 0.55), değilse gamma 1; L'ye CLAHE; L'ye unsharp mask (`L + sharpen*(L - Gaussian(L, sigma))`); BGR'ye dön, JPEG.

- [ ] Step 1: Testler: loş kare (ortalama ~50) → `mean_after > mean_before + 30`; parlak kare (ortalama ~190) → `gamma == 1.0` ve %99 parlaklık değeri ±5 içinde; çıktı aynı boyutta ve çözülüyor; düz gri + soluk metin karesinde yerel kontrast (Laplace varyansı) artıyor; bozuk JPEG → aynı bayt + `ok False`; 1600×1200'de `ms < 150` (3 denemenin en iyisi).
- [ ] Step 2: Düştüğünü gör. Step 3: Uygula. Step 4: Testler OK.

### Task 3: Ölçüm — işleme okumaya yarıyor mu?

**Files:**
- Create: `scripts/tests/eval_photo_enhance.py` (script_paths'e kaydet)

**Interfaces:**
- Consumes: `photo_enhance.enhance`; `usb_read_bridge.OllamaReader(...).transcribe(jpeg) -> (text, done)`; Tesseract için `OllamaReader._tesseract` yolu (`app.Engine._extract_raw_text`).
- Produces: komut `eval_photo_enhance.py --seed N --pages 48 --out JSON [--params k=v,...]`; çıktı her sayfa için `{'kind', 'truth', 'gemma_raw', 'gemma_enh', 'tess_raw', 'tess_enh', 'cer_*'}` ve özet (ortalama CER, kazanç/kayıp sayısı, bozulma türüne göre). `SPENT_SEEDS` docstring'de.
- Sayfalar: 1600×1200, Türkçe gerçekçi metin (ilaç kutusu, fiyat etiketi, kitap kapağı, duyuru), bozulmalar: loş (parlaklık ×0,3–0,6), düz (kontrast ×0,4–0,7), odak (Gauss σ 1,2–2,5), hareket (çizgi çekirdek 7–15 px), gürültü (σ 3–7), JPEG q 60–80; ayrıca 1/4'ü temiz (zararı görmek için).
- CER: normalleştirilmiş (Türkçe küçük harf, boşluk sıkıştırma) Levenshtein / doğru metin uzunluğu.

- [ ] Step 1: Tohum 40'ta çalıştır, parametreleri ayarla (en çok 3 deneme; her deneme kaydedilir).
- [ ] Step 2: Seçilen parametrelerle tohum 41'de bir kez çalıştır (doğrulama). Karar kuralı: Gemma için işlenmiş ortalama CER ham'dan düşük VE temiz sayfalarda kötüleşme ≤ 0,005 ise `enhance_vlm=True`; Tesseract için ayrı aynı kural.

### Task 4: Okuyucuya bağla, tabela ölçümü, belgeler

**Files:**
- Modify: `scripts/hardware/usb_read_bridge.py` (`OllamaReader.__init__(..., enhance=None, enhance_vlm=<Task 3>, enhance_ocr=<Task 3>)`, `__call__`, `Bridge._answer` "okunan kare", `main` `--no-enhance`)
- Modify: `scripts/tests/eval_sign_look.py` (`--enhance` bayrağı; SPENT_SEEDS'e 34)
- Modify: `firmware/esp32/RehberUsbRead/README.md`, `CHANGELOG.md`, bellek
- Test: `tests/poc/usb_read_bridge_test.py` (`OllamaReaderTest`)

**Interfaces:**
- Consumes: Task 2 `enhance`, Task 3 kararı.
- Produces: sonuçta `result['enhance'] = info` (işlenmediyse `{'ok': False, ...}` ya da None); `result['read_jpeg']` (Gemma'ya giden kare, köprü `last_read_jpeg` yapar, JSON listesinde tutulmaz).

- [ ] Step 1: Testler: `enhance_vlm=True` iken transcribe'a giden görüntü işlenmiş (sahte enhance işaret baytı ekler); `enhance_ocr=False` iken Tesseract ham alır; enhance hata verirse okuma ham kareyle olur ve `result['enhance']['ok'] is False`; `--no-enhance` → `enhance=None`.
- [ ] Step 2: Uygula; Step 3: köprü testleri OK.
- [ ] Step 4: Tabela tohum 34: ham ve `--enhance` (eşli), sonuçlar README'ye.
- [ ] Step 5: Köprüyü yeniden başlat, canlı tek okuma ile `shutter` ve `enhance` alanlarını gör; belgeler ve bellek.
