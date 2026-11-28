# v59 — Kamera boş köşede, eşit delik ızgaraları

Tarih: 1 Kasım 2026. İstek: kamerayı boş köşeye al, hoparlör delik sayısını eşit yap.

![v59](preview/rehber-v59-corner-camera.png)

- **Kamera:** v58 kademeli tamburu sağ alt köşeye taşındı (üstten bakış). Tambur X 25,5–43,5, eksen Y 5,9 / Z 7,10; ±45° dönüş, sızdırmazlık ve OV3660 + M5 modülü v58 ile aynı.
- **Servo:** Köşe içeriden servo motorla doluydu. Servo 6,9 mm içeri (Y 10,5–25,5) kaydırıldı; ince çelik tavan yaması da onunla birlikte taşındı. Helisel kamlı sürüş korunuyor, ama artık tamburun öbür tarafında. Kavrama ve Hall geri bildirimi bu yerleşime göre yeniden tasarlanacak.
- **Delikler:** Hoparlör ızgarası (sol üst) ve vent (sol alt) eşit 3 × 3 = 9 delikli ızgaralar oldu. Hoparlör delikleri 1,2 mm aralıklı ve akustik kanalın içinde; vent delikleri 1,3 mm aralıklı ve Gore VE80510'un etkin alanında.
- **Kontroller:** [check_corner_camera_v59.py](../../scripts/hardware/check_corner_camera_v59.py) → [check.json](../../hardware/v10/research/corner-camera-v59/check.json): **15/15 temiz**. Taşınan servonun kasa, güç kartı ve tuş tabakasıyla çakışmadığı da kontrol edildi.

Açık: ana kartta tamburun altında kalan parçaların yüksekliği (≤0,31 mm olmalı), sürüş bağlantısı ve kablo, KiCad/yazılım uyarlaması, fiziksel test.
