# Firmware scriptleri

ESP32, nRF52, nRF91 ve STM32U575 derleme/flash/denetim scriptleri. Çıktılar `firmware/` veya `release/firmware/` altına yazılır.

- `build_poc.sh [ses|v82|modullu]`: bileklik yazılımını üç kart için derler, bölüme ve IRAM'e sığdığını denetler. Karta yazmaz. ESP32 çekirdeği yoksa 3 ile çıkar.
- `firmware_release.py anahtar|paket|kablo`: modüllü saatin kablosuz güncelleme paketini derler ve imzalar. İmza anahtarı `~/.config/rehber/saat-guncelleme.pem`; yedeği alınmalı, depoya konmamalı. Karta yazmaz.
- `poc_prompt_clips.py`: bilekliğin kendi cümlelerini seslendirir ve tek pakete koyar. `--check-only` Whisper'a geri dinletir, `--only 48:3,121` yalnız seçilen cümleleri yeniden üretir.
