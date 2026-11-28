# v61 — İzole kamera sürüşü, iç titreşim motoru, sızdırmaz tambur kutusu

Tarih: 2 Kasım 2026. Ayrıntılar ve test sonuçları: [v61 kaydı](../../hardware/v10/research/v61-drive-haptics-vitals/README.md).

![v61](preview/rehber-v61-isolated-drive.png)

- **Sürüş:**
  - Ø6 mm vidalı mikro adım motoru, sol mildeki helisel kamı somun pimiyle çevirir (2,0 mm = 45°).
  - Motor, vida, ray, somun ve tambur tek alüminyum çerçevede; çerçeve 4 jel takozla karta bağlı (fn ≈ 98 Hz).
- **Tambur:** Gövde X 31,8–42,1 aralığına kısaldı (pencere 8,5 mm). Etrafına tavandan karta inen sabit duvarlı bir kutu eklendi; hareketli contalar yalnız iki mil V-ring'i.
- **Kullanıcı motoru:** Tek 307-105 ERM, servonun boşalttığı yerde karta yapışık.
- **Kaldırılanlar:** servo, çelik tavan yaması.
- **Kontroller:** [check_isolated_drive_v61.py](../../scripts/firmware/check_isolated_drive_v61.py) → [cad-check.json](../../hardware/v10/research/v61-drive-haptics-vitals/cad-check.json): **25/25 beklendiği gibi**. v59'un 14 sorgusu ve 11 yeni sorgu: kam/pim süpürmesi, izolasyon boşluğu, takozlar, V-ring, ERM, Hall sensörü.

**Senkronizasyon (5 Kasım 2026):** v64'ün CAD değişiklikleri bir süre bu klasördeki `drive61.scad` içine yazılmıştı. Bunlar [v64](../v64-esp32-host/README.md) klasörüne taşındı ve `drive61.scad` v61 hâline geri getirildi: ERM X 34,0–43,8 / Y 20,6–27,7, `flex52` duruyor, sorgu 32–37 yok. v61 kontrolü yeniden çalıştırıldı; 25/25 geçti, hacimler eski kayıtla aynı.

Önizleme: `openscad -D part="device" -D case_stl=true [-D cutaway=true] drive61.scad`
