"""Okuma karesini telefonlardaki gibi işlemek: loş kareyi aydınlatma, yerel kontrast, hafif keskinlik.

Kullanıcı isteği (10 Aralık 2026): "use software that renders the picture more clearly. most phones use similar stuff".
Masa köprüsünde okuma en çok ~0,5 s uzayabilir; bu işlem 1600×1200 karede onlarca milisaniye sürer. Telefonların
çoklu kare birleştirmesi (burst) bu kartta her ek tam kare için ~1 s kablo süresi ister, bu yüzden yok.

Adımlar, yalnız parlaklık kanalında (LAB'ın L'si; renkler kaymaz):
1. Loşsa aydınlatma: L ortalaması hedefin altındaysa gamma (< 1) ile yükseltilir; parlak karede gamma 1 kalır, ışıklı
   yerler patlamaz.
2. Yerel kontrast: CLAHE (sınırlı uyarlamalı histogram eşitleme) — soluk yazıyı kâğıttan ayırır.
3. Hafif keskinlik: unsharp mask, L + miktar × (L − Gauss bulanığı).

Hangi okuyucunun (Gemma, Tesseract) işlenmiş kareyi alacağına ölçüm karar verir: scripts/tests/eval_photo_enhance.py.
Bozuk kare işlenmez, olduğu gibi döner.
"""
import time

import cv2
import numpy as np

MIN_GAMMA = 0.55   # at most this much lift: noise in very dark frames would otherwise turn into grain


def enhance(jpeg, *, target_mean=118.0, clahe_clip=2.0, clahe_grid=8, sharpen=0.6, sigma=1.2, quality=92):
    """(yeni JPEG, bilgi). Bilgi: ok, mean_before, mean_after, gamma, ms; hata olursa ok=False, error ve özgün bayt."""
    t0 = time.perf_counter()
    try:
        img = cv2.imdecode(np.frombuffer(jpeg, np.uint8), cv2.IMREAD_COLOR) if jpeg else None
    except cv2.error as e:
        return jpeg, {'ok': False, 'error': f'çözülemedi: {e}'}
    if img is None:
        return jpeg, {'ok': False, 'error': 'çözülemedi'}
    lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
    lum = lab[:, :, 0]
    mean_before = float(lum.mean())
    gamma = 1.0
    if mean_before < target_mean:
        # mean^gamma lands near the target: solve on the normalised mean, clamp the lift
        m = max(mean_before, 1.0) / 255.0
        gamma = max(MIN_GAMMA, float(np.log(target_mean / 255.0) / np.log(m)))
        lut = np.clip(((np.arange(256) / 255.0) ** gamma) * 255.0, 0, 255).astype(np.uint8)
        lum = cv2.LUT(lum, lut)
    if gamma == 1.0 and clahe_clip <= 0 and sharpen <= 0:   # nothing to do: no re-encoding, the very same bytes
        return jpeg, {'ok': True, 'mean_before': round(mean_before, 1), 'mean_after': round(mean_before, 1),
                      'gamma': 1.0, 'ms': round((time.perf_counter() - t0) * 1000, 1)}
    if clahe_clip > 0:
        lum = cv2.createCLAHE(clipLimit=clahe_clip, tileGridSize=(clahe_grid, clahe_grid)).apply(lum)
    if sharpen > 0:
        blur = cv2.GaussianBlur(lum, (0, 0), sigma)
        lum = cv2.addWeighted(lum, 1.0 + sharpen, blur, -sharpen, 0)
    lab[:, :, 0] = lum
    out = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)
    ok, enc = cv2.imencode('.jpg', out, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        return jpeg, {'ok': False, 'error': 'kodlanamadı'}
    return enc.tobytes(), {'ok': True, 'mean_before': round(mean_before, 1), 'mean_after': round(float(lum.mean()), 1),
                           'gamma': round(gamma, 3), 'ms': round((time.perf_counter() - t0) * 1000, 1)}
