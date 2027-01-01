# Donanım scriptleri

KiCad/PCB, yerleşim, elektrik, güç, kamera ve donanım araştırma denetimleri. Çıktılar `hardware/v10/research/<konu>/` veya `hardware/vXX/` altına yazılır.

Masa köprüsünün (`usb_read_bridge.py` + `bridge_page.html`, [RehberUsbRead](../../firmware/esp32/RehberUsbRead/README.md)) 16 Aralık 2026'da eklenen modülleri (ChatGPT Skydive'ın yerel karşılıkları; hepsi yerel Gemma ile, hiçbiri ağa gitmez):

- `services/ocr/live_look.py` (16 Ara'dan beri sunucuyla ortak; köprü `bridge_tools` üzerinden bulur): canlı bakış: önizleme karelerinde değişeni kısa cümleyle söyler, soru yön verir; panel rehberiyle ortak döngü (`LiveLoop`). Testi `tests/poc/live_look_test.py`.
- `services/ocr/panel_guide.py`: panel rehberi: aranan düğmenin ve parmağın kutusundan yön ve "Şimdi bas". Testi `tests/poc/panel_guide_test.py`, ölçümü `scripts/tests/eval_panel_guide.py`.
- `services/ocr/desk_control.py`: bilgisayarı sesle kullanma (`--desk`, varsayılan kapalı): ekranı anlatma, uygulama açma, düğmeye basma, yazma; her eylem önce sorulur. Testi `tests/poc/desk_control_test.py`.
- `services/ocr/desk_atspi.py`: `desk_control.py`'nin AT-SPI yardımcısı (sistem Python'u + python3-gi, alt süreç): etkin pencereyi okur, adı verilen düğmeye basar, odaktaki alana yazar.
- `services/ocr/bridge_settings.py`: cevap hızı (Dikkatli / Hızlı), kalıcı talimatlar (en çok 5) ve "unut"; dosya `~/.local/share/rehber-kopru/ayarlar.json` (0600). Testi `tests/poc/bridge_settings_test.py`.

24 Aralık 2026'da eklenenler:

- `sergi.sh`: sergi günü tek komut: `sergi_denetim.py` ile denetler, bilgisayarı uyanık tutar, köprüyü sergi kipinde açar, tarayıcıda jüri ekranını gösterir ([SERGI_GUNU.md](../../docs/guides/SERGI_GUNU.md)). Yedek kip: `sergi.sh --vlm=`.
- `sergi_denetim.py`: priz, kart, okuyucu, model, ekran kartı, ses, Wi-Fi, ekran kilidi, disk ve kapıyı 3 saniyede denetler; hiçbir ayarı değiştirmez, eksikse ne yapılacağını yazar. Ölçemediğine ELLE der. DUR varsa 1 ile çıkar.
- `sunum.py`, `sunum.html`: köprünün jüri ekranı (`/sunum`) ve konuşmacının notları (`/sunum?notlar`). Süre, sıra ve arıza çözümleri `SERGI_GUNU.md` tablolarından okunur; `python3 scripts/hardware/sunum.py` ne okuduğunu gösterir. Uyuşmayan değer ekrana yazılmaz.
- `rehber_masa.py`: masa köprüsünü alarm ve sesle siparişle açar; bütün seçenekleri `usb_read_bridge.py` ile aynıdır. Yazıyı saatin sunucusundaki iki okuma kuralıyla baştan sona okur (köprü tek başına en çok üç cümle söyler). "Bunu içebilir miyim?" ve "Karşıya geçebilir miyim?" sorularında karar vermez; arama ve hatırlatıcı gibi yapamadığı işe söz vermez. Alarm bilgisayardan çalar (`services/ocr/desk_alarm.py`, testi `tests/service/desk_alarm_test.py`). `--sergi`: stant kipi; kayıtlı hafıza, hesaplar ve web kapalıdır, SOS kimseye gitmez ([sergi günü](../../docs/guides/SERGI_GUNU.md)).
- `connect_accounts.py shop` ve `shop-login`: siparişin mağazasını, adresini ve tarayıcı profilini kurar.
