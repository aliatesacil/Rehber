# Üç küçük LDO çıkış kondansatörüyle bütün kart yerleşimi

**Güncel inceleme: 232 gerçek footprint içeride / 22 dışarıda.** Önceki modem toleranslı çalışma 226/28 idi. Üç koşullu 0402 adayın sağladığı alan yeni aramada kullanıldı; tam devre sığması veya elektriksel çalışma kanıtlanmadı.

[KiCad proje](joint-placement/joint-xy-review.kicad_pro) · [PCB](joint-placement/joint-xy-review.kicad_pcb) · [Yerleşim](joint-placement/preview.png) · [Kamera bakır görünüşü](closeup.png) · [Dışarıdaki ayak izleri](remaining-passives.csv)

## Değişiklik ve arama

[C702/C705/C708 adayı](../camera-ldo-caps/README.md) için giriş kondansatörleri eski boyutta bırakıldı. Sekiz kamera entegresi ve 16 besleme kondansatörü yine birlikte taşınır. LDO çıkış padine olan mesafe korunacak şekilde küçük çıkış kondansatörlerinin yerel konumu değişti. İki yüz ve iki açı için toplam **32 şablon** hazırlandı. Sayısal yakınlık hedefleri üretici garantisi değil, önceki tasarım koşullarıdır.

512 deterministik denemede 412 numaralı yerleşim **231/23** verdi. Sonra 177 bağımsız R/C ayak izi, diğer 80 yerleşim kutusu ve RF/delik engelleri sabitken OR-Tools CP-SAT ile 120 saniye arandı. Yerleşen bağımsız R/C sayısı **157 → 158**, toplam gerçek footprint sayısı **231 → 232** oldu. Durum `FEASIBLE`; optimum bulunmuş veya bütün olası yerleşimler elenmiş değildir. Dört iş parçacıklı süre sınırlı aramada sonraki çalıştırmalar aynı sonucu vermeyebilir.

Çözücü girişindeki engellerin birleşimi her yüzde çakışmayan dikdörtgenlere bölünür. Değişkenler yalnız R/C kutularının yüzü, 0/90° yönü ve tam mikrometre koordinatlarıdır. Önce parça sayısı, eşitlikte kaplanan alan eniyilenir. **Bu öncelik elektriksel önem sırası değildir.** Sonuç bağımsız kutu/sınır denetiminden sonra KiCad'a uygulanır; iyileşme veya çözüm yoksa eski kart korunur. Çizilmemiş ve dışarıda kalmış elemanlar devreden silinmez.

Üç adayın fiziksel montaj kutusu farkı 7,8603 mm²'dir. Yerleştiricinin yuvarlama ve 4 µm ek çevre payını içeren hesabında fark 7,8804 mm² olur. Bu değerler kesintisiz boş alan, bakır yönlendirme alanı veya üretim için onaylı kazanç değildir. Etkin kapasite, ESR, yaşlanma ve yük geçişleri hâlâ doğrulanmalıdır.

## Kontroller

- [Bütün kart geri okuması](joint-placement/readback-check.json): 254 referans/pin-net eşleşmesi, 955 yerleşmiş padin köşeleri, montaj kutuları, üç karşı yüz RF alanı, üç delik bölgesi, beş yükseklik kuralı ve iki motor bağlantı bölgesi geçti.
- [Kamera kontrolü](bypass-check.json): 16 besleme çifti aynı yüzde; çevirici/LDO/SCCB pad mesafeleri yaklaşık 1,153 / 1,271 / 1,395 mm.
- [Modem kontrolü](tolerance-check.json): azami gövde çevresinde 3 mm montaj sınırı ve 109 mutlak pad konumu korunur.
- [Çözücü sonrası bağımsız kontrol](solver-readback-check.json): 74 sabit gerçek footprint'in konum/padları, 80 engel kutusu, tüm 254 pad/net geometrisi ve on yerel kütüphane yolu denetlendi.
- [Başarısız tek deneme kontrolü](failed-trial-check.json), çözücü öncesi geçerli kart/raporun korunmasını doğrular. Kayıttaki özetler o ara sürüme aittir.

Sonraki çözücü adımında C703/C706/C709 içeri alınırken C102 ve C17 dışarı çıktı; yalnız sayıyı artırmak devrenin hazır olduğunu göstermez. Dışarıdaki 19 kondansatör ayak izi [listede](remaining-passives.csv); C604/C605 DNP RF ayar konumlarıdır ve alanları korunur. J2/J701/U604 yalnız aday kutularıyla temsil edilir; gerçek bağlantılı footprint'leri dışarıdadır.

Aktif elektrik PCB'si, şema, firmware ve kasa bu tur değiştirilmedi. Kamera OV3660 şekil adayıyla aktif OV2640 besleme/firmware uyumsuzluğu; tüm yükseklikler, antenler, kablolar, toprak/ısı/akım yolları, pil paketi ve kasa toleransları açık. 47 × 41 × 9,85 mm ve kordon dahil ≤60 g hedefleri korunur; gerçek ağırlık ve pil süresi ölçülmedi.

## Yeniden çalıştırma

```sh
source scripts/env.sh
python3 scripts/hardware/prepare_v11_ldo_packing.py
python3 scripts/hardware/build_v11_camera_cells.py --ldo-caps
python3 scripts/hardware/pack_v11_joint.py --ldo-caps --trials 512
python3 scripts/hardware/check_v11_joint.py --ldo-caps
python3 scripts/hardware/check_v11_camera_cells.py --ldo-caps
python3 scripts/hardware/check_v11_modem_tolerance.py --ldo-caps
python3 scripts/hardware/prepare_v11_passive_solver.py
```

CP-SAT için ayrı Python ortamına [solver-requirements.txt](solver-requirements.txt) kurulmalıdır. `scripts/common/solve_v11_passives.py hardware/v10/research/camera-ldo-packing/cp-sat/problem.json --seconds 120` bu ortamda çalışır; KiCad modülüne ihtiyaç duymaz. Ardından KiCad ortamında `scripts/hardware/apply_v11_passive_solver.py` çalıştırılır. İyileşme uygulanırsa üç ortak kontrol yeniden çalıştırılır ve `scripts/hardware/check_v11_ldo_packing.py` sabit parçaları eski kartla karşılaştırır.

[Problem](cp-sat/problem.json), [çözücü sonucu](cp-sat/solver-result.json), [uygulama denetimi](cp-sat/apply-check.json) ve [önceki kart/rapor](cp-sat/baseline) saklanmıştır. `solver-result.json` içindeki `applied:false`, çözüm üreticisinin PCB yazmadığını belirtir; gerçek uygulama durumu `apply-check.json` dosyasındadır. Kaynak özetleri uyuşmadan sonuç başka karta uygulanmaz. Paket geçici çözücü ortamını içermez.
