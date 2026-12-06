# v82 rev8 — PoC kasası ve ilk baskı kontrolleri

Tarih: 26 Kasım 2026. Önceki: [v81](../v81-poc-baski-sonrasi/README.md) (değiştirilmedi). CAD: [poc82.scad](poc82.scad).
- Dilimleme denetimi: [slice_check_poc82.py](../../scripts/mechanical/slice_check_poc82.py) → [slice-check.json](slice-check.json); ayarlar [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini)
- **Birleştirme rehberi:** [PDF](montaj-rehberi/REHBER-PoC-Birlestirme-Rehberi.pdf) · [sayfa ve açıklama](montaj-rehberi/README.md)
- Kontroller: [check_poc82.py](../../scripts/mechanical/check_poc82.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc82.py](../../scripts/mechanical/print_check_poc82.py) → [print-check.json](print-check.json)
- [Alınacaklar (Excel)](../../hardware/v10/research/v74-poc-malzeme/PoC-Alinacaklar.xlsx) · [Tam malzeme ve montaj listesi](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx) · [Montaj PDF](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.pdf)

![Deneme tablası: kapak delikleri, vida direği, mil yuvası ve mil, pim ve raf deliği, kayış kulağı, Micro-USB deliği, tuş başlıkları, tuş plakası](preview/1-fit-test.png)

## Rev8 ilk numune

- Pil tutucusu ve pil, hareket paylarının tamamında MB alt lehimlerinden ve kablo kanallarından ayrı kalır. Kablolu kartı tutucudan sonra indirin.
- Kamera uzatması için 70 mm A tipi FFC kullanılır. Hesaplanan en kısa yol 63,58 mm, 67 mm alt toleransta boy payı 3,42 mm, kapak ile katlanmış şerit arasındaki boşluk 1,10 mm’dir. İlk numunede gerçek şeritle kapalı kapakta tam hareketi deneyin.
- Önce [deneme tablasını](stl/poc82-fit-test.stl) basın. Gerçek yükseltici kartı ve pil ölçülerini doğruladıktan sonra taban ve tutucuyu deneyin. İki kapağı da içeren [tam tabla](stl/poc82-build-plate.stl) dilimleyicide 52,55 g PETG ve 6 sa 29 dk gerektiriyor.

## 1. Dilimleyiciyle denetim

Debian'ın deposundaki **PrusaSlicer 2.9.2** indirildi; sisteme kurulmadan `/tmp`'ye açıldı. Bütün parçalar [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) ayarlarıyla dilimlendi: PETG, 0,4 mm nozül, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, fil ayağı telafisi 0,1 mm, dikiş arkada, tamburda 3 mm brim (rev7'den beri STL'nin içinde).

- **Ağ:** PrusaSlicer'a göre bütün STL'ler kapalı (manifold) ve onarım gerektirmiyor.
- **Uyarı:** PrusaSlicer'ın destek noktası denetimi yalnız **tamburda** sorun buldu: "Detected print stability issues: Floating bridge anchors, Loose extrusions".
  - Tambur dik basılıyor; tabladan uzak ucundaki duvar, iç boşluğun üstünde Ø10,8 mm'lik yuvarlak bir köprü.
  - Aynı ölçüde düz, içi boş bir silindir de bu uyarıyı veriyor; Ø8,8 mm vermiyor.
  - **Düzeltme:** o uç duvarın altına 1,2 mm'lik 45° pah eklendi; köprü Ø8,4 mm. Kamera pahtan 0,8 mm uzakta.
  - Kamera kablosu yarığı (13 mm) da o köprünün içine 0,25 mm giriyordu. Yarık aynı boyda kaldı, tabla tarafındaki uca kaydırıldı.
  - v81'in kendi katman taraması bu köprüyü kabul ediyordu (sınırı 15 mm). Dilimleyici PETG için daha temkinli.
- **Sonuç:** 12/12 tekil STL + `poc82-build-plate.stl` (`200 × 200 mm` tablada 6 mm etekle) uyarı vermeden dilimlendi. Basılan yükseklikler parçalarla tutuyor.

### `v82 rev6`–`rev7` (25 Kasım 2026): incelemede bulunan montaj engelleri
25 Kasım incelemesi rev5'in çizildiği gibi kurulamayacağını gösterdi. Düzeltmeler:
1. **Kart demeti konnektörü kaldırıldı.** Rafta yatan `2 × 5` pin çifti yerinde takılamıyordu: pinlerin 6 mm'lik takılma hareketi önde PAM8403'e (350 mm³), arkada duvar, hoparlör ve 4. direğe (143 mm³) çarpıyordu. Ön uçtaki kabloların PAM8403'e kadar yalnız 0,6 mm yeri vardı ve GPS rafı konnektörün üstünü kapatıyordu. Dokuz kablo artık MB'nin alt yüzünden modüllere doğrudan lehimleniyor. MB (`mb()`) kablolarıyla pilden hemen sonra yerleşiyor. ESP32-CAM (`esp()`) en son ona takılıyor ve servis parçası o. Boşalan raf alanı kablo payı için `WH` kanalı oldu. Bu değişiklikle MB'yi çıkarmak lehim sökmeyi gerektiriyor; ESP32-CAM yine lehimsiz çıkıyor.
2. **Kamera uzatma FFC'si 100 mm → 40 mm (yedek 70 mm).** 100 mm kablonun 64 mm fazlası 0,5 mm bükümle 5–6 kat (4,5–5,9 mm) tutuyordu; kapak altında 4,95 mm var. rev6 yolu soketin ağzını arkaya varsaymıştı. **rev7:** ürün fotoğrafları ve 2,54 mm pin aralığıyla ölçeklenen [Random Nerd Tutorials çizimi](https://randomnerdtutorials.com/esp32-cam-ai-thinker-pinout/) ağzın **öne (microSD ucuna)** baktığını ve ön kenardan **23,5 mm** içeride olduğunu gösteriyor (kamera normalde microSD yuvasının üstünde yatar). Yol artık şöyle: 4524'ün hemen arkasındaki 12,5 mm'lik bantta iki 45° katlama kabloyu 13,25 mm sağa kaydırıyor, kablo sokete önden giriyor. İki katlama yüzü ve pin sırasını değiştirmez; A-Tipi ile pin 1 → pin 1 kalır. 4524 bunun için 0,8 mm öne alındı (ön kenarı kartı 0,8 mm aşıyor) ve banttan sokete 1,3 mm düz pay kalıyor. Yol 34,3 mm: 40 mm kabloda 5,7 mm, 70 mm yedekte 35,7 mm fazla kalıyor; bandın iki şeridi Z katla 46 mm alıyor; kapağa 2,2 mm kalıyor. Kablolar: Özdisan Connfly `DS1057-03-5J24W4L6-40-1A` (40 mm, 74 adet stokta) ve `DS1057-03-5J24W4L8701A` (70 mm, 804 adet); ikisi de "Top On Both Side" (A-Tipi).
3. **Ara raf gerçekten oturuyor.** 1. ve 2. direklerin pim deliği (Ø1,9) direkten (Ø2,0) yalnız 0,05 mm darmış. Direklerin tepesi 0,15 mm genişletildi; raf artık 0,2 mm'lik halkaya oturuyor (TP4056 ve MPU6050 yanından indirildiği için daha fazlası olmuyor). GPS rafının ön ayağının altına 5. direk eklendi (o ayak rafın desteksiz bir yerine basıyordu). Destek denetimi artık en az 0,25 mm³ temas istiyor; eski eşik 0,05 mm'lik halkayı geçiriyordu.
4. **Enerji vermeden önce kamera uzatması ölçülüyor.** Montaj listesindeki masa testi önce kuyruğun ve FFC'nin pin 1 kenarını işaretletiyor. Sonra FFC'nin serbest ucunda 2. ve 15. kontağın GND'ye bip ettiğini, 10. ve 23.'nün etmediğini ölçtürüyor; ters bağlantı kamerayı yakar.
5. **Belgeler:** dış ölçü artık kulak ve kubbe dahil raporlanıyor (`81,6 × 63 × 37,5 mm`; gövde `70 × 63 × 33 mm`). USB deliği Micro-USB olarak adlandırıldı. 4524'ün kilitleri kasanın dışında kapatılıyor (taşıyıcı ayağın altındaki raf köşesi desteksiz). GPS modülü ve taşıyıcı ayak ince (köpüksüz) bantla yapıştırılıyor. 2. 470 µF servo kablosuna paralel bağlanıyor.
6. **rev7 ek kapanışlar:** Tamburun 3 mm brimi STL'nin içinde (tek tabla dosyasında da var; dilimleyicide brim verilmiyor). MB'nin Micro-USB soketi ürün fotoğrafında kart ortasından ≈0,2 mm kayık; delik ±0,40 mm alıyor. Taşıyıcı ayağın altındaki GPS rafı köşesine destek bilerek eklenmedi; nedeni aşağıda, [Sınırlar](#sınırlar) bölümünde.

### Düzeltilen denetim bulguları (`v82 rev2`–`rev5`)
(rev6'da değişen: 4. maddedeki 2 katlı FFC ve kilitli `2 × 5` demet yukarıdaki rev6 ile kaldırıldı.)
1. **GPS rafı kiralitesi ([poc82.scad](poc82.scad)):** `mirror([0,0,1])` yerine doğru katı 180° X dönüşü (`rotate([180,0,0])`, `det = +1`) konuldu; [print_check_poc82.py](../../scripts/mechanical/print_check_poc82.py) hem `poc82-deck.stl` hem `poc82-build-plate.stl` içindeki üç ayağın ters dönüşümle `0,0 mm` hatayla montaj konumuna oturduğunu doğruluyor.
2. **Pil anahtarı kolu montajı:** `sw()` artık `IC206` sürgülü kolunu (`4,6 mm`) da modelliyor ve `sweep_n(4)` yuvanın `5 mm` solundan indirip sağ duvardaki yarığa `+X` yönünde kaydırma hareketini (`0,0 mm³` çakışma) denetliyor.
3. **Kamera şerit kablo yarığı:** `DEND_BED = DEND_FAR = 0,8 mm` ile `13,30 mm` yarık `12,50 mm` kablo ucunu her iki kenarda **±0,40 mm** simetrik boşlukla karşılıyor; `probe 3`, `probe 36` (`±0,35 mm` yanal kayma) ve `probe 37` (`−45°..+45°` hareketli kablo) temiz geçiyor.
4. **SG90 `23,1 mm`, `Adafruit 4524` taşıyıcı ayağı (`poc82-adasup.stl`), `2. 470 µF` (`BST_CAP`) & `v82 rev5` üretim denetim düzeltmeleri:**
   - **Taşıyıcı ayak ve 2 katlı FFC (`poc82-adasup.stl`):** `Adafruit 4524` (`18,3 × 10,3 × 2,0 mm`, açık kulaklarla `13,0 mm`) soketinin `ESP32-CAM` dışına taşan sol `8,9 mm` bölümü için GPS rafına oturan, `Z = 26,4 mm`'de kartla eş düzlemli basılı taşıyıcı ayak (`8,4 × 10,0 × 9,2 mm`, ters basılır; `probes 42, 44, 45, 75, 76`) eklendi. `100 mm A-Tipi` FFC'nin `64,2 mm` fazlası soket arkasında **2 düz akordeon katlamayla** (`≤ 3,0 mm` yükseklik, kapak altında `+1,95 mm` boşluk) modellendi.
   - **2. `470 µF` kondansatör (`BST_CAP`) & 5 V step-up kumpas kapısı:** `5 V` mini step-up çıkış tamponu olan ikinci `470 µF` (`Ø8 × 12 mm`) kondansatör `GY-NEO6MV2` modülünün boş ön şeridine (`[15,0, 20,5, 22,4]`, `GPSA`'dan `+2,0 mm` önde, kapaktan `+1,0 mm` aşağıda; `probe 43`) yerleştirildi. `BST_S = [10,5, 11,8, 6,2]` (alttaki 3 düz pin sökülerek) **zorunlu kumpas kapısı** olarak işaretlendi: satıcı çizimindeki `20 × 20 mm` veya `26 × 18 mm` yedek kart mevcut `70 × 63 × 33 mm` kasaya sığmaz.
   - **Kilitli `2 × 5` kart demeti (`CONN_S = [12,7, 15,4, 5,1]`):** Önceki `11 mm` pin ekseni `15,4 mm`'ye çıkarıldı (`15 mm` erkek `10,5 mm`'ye, dişi bacaklar `2,0 mm`'ye kesilerek eşleşmiş boy `14,5–15,0 mm`), Pin 2 kesik/tıkalı mekanik ters-takma kilidi ve 1–10 numaralı pin dizilimi BOM'a işlendi; `SLOT_A`, `GD_SLOT` ve `GD_LEG 2` (`[38,3, 55,5]`, Pillar 4 üstü) buna göre hizalandı.
   - **Tam ana-ağ kablo erişimi (`WCHG`, `WADS`, `WCAP`) & `TP4056` sırası:** `TP4056`, `ADS1115` ve `BST_CAP` modülleri `TERMS` listesine ve `main` kablo ağına (`gap = 0,10 mm ≤ 0,60 mm`) dahil edildi; yerel `WSP`/`WSP2` dışındaki tüm parçalar yalnız ana ağ üzerinden denetlendi. `TP4056 R_PROG` değişikliği (`10 kΩ ≈ 125 mA` güvenli varsayılan / hücre izniyle `4,7 kΩ`) ve şarj akımı doğrulaması ilk pilli USB testinden **önceye** alındı.
   - **M2 kılavuz deliği (`8,5 mm`) & çıkış kodları:** `PILOT = [1,7, 8,5]` ile `1,6 mm` kapak takılıyken `2,1 mm` alt pay (kapaksız bile `0,5 mm`) bırakıldı ve `Montaj 1` kapak/kupon üzerinden diş açmaya güncellendi; `check_poc82.py`, `print_check_poc82.py` ve `slice_check_poc82.py` artık başarısızlıkta sıfırdan farklı çıkış kodu (`1`) verir.
5. **200 × 200 mm tabla ve etek taşması:** `poc82-build-plate.stl` yerleşimi **158,1 × 153,0 mm**'ye (`11` parça, min. aralık `6,4 mm`) sığdırıldı ve `REHBER-PETG-0.4mm.ini` içinde `elefant_foot_compensation = 0.1` ayarlandı; [slice_check_poc82.py](../../scripts/mechanical/slice_check_poc82.py) `200 × 200 mm` tablada `6 mm` etek dahil G-code sınırlarını **`X: 14,77–185,23 mm`**, **`Y: 17,32–182,67 mm`** (`6 sa 22 dk`, `51,8 g`, 0 uyarı) olarak doğruladı.

## Rev8 baskı süreleri

| Parça | Adet | Süre | PETG |
|---|---|---|---|
| Taban | 1 | 3 sa 40 dk | 32,2 g |
| Kapalı kapak | 1 | 1 sa 3 dk | 7,4 g |
| Geliştirme kapağı | 1 | 24 dk | 3,1 g |
| GPS rafı | 1 | 19 dk | 2,1 g |
| Ara raf | 1 | 17 dk | 1,9 g |
| Servo kubbesi | 2 | 10 dk | 1,4 g |
| Tambur | 1 | 9 dk | 0,9 g |
| Adafruit 4524 ayağı | 1 | 8 dk | 0,8 g |
| Pil tutucusu | 1 | 6 dk | 0,73 g |
| Tuş başlıkları | 1 | 5 dk | 0,5 g |
| Tuş plakası | 1 | 3 dk | 0,3 g |
| **Kasa toplamı (ayrı baskılar)** | | **≈6 sa 33 dk** | **≈52,6 g** |
| Deneme tablası | 1 | 37 dk | 4,1 g |

Süreler, genel bir Marlin yazıcısının hızlarıyla hesaplandı (tek tablada etek dahil `6 sa 29 dk` / `52,55 g`). Sizin yazıcınızda farklı olur.

## 2. Deneme tablası (önce bunu basın)

`stl/poc82-fit-test.stl` (≈37 dk, 4 g). Örnekler kasanın kendi ölçülerinden üretiliyor ve kasadaki baskı yönleriyle basılıyor. Kasada bir ölçü değişirse deneme tablası da değişir.

| Örnek | Ne denenir |
|---|---|
| Kapak parçası (1,6 mm, ters basılır gibi) | Tuş başlığı Ø8,0 deliğinde kendi ağırlığıyla kaymalı; M2 vida 2,6 mm'lik delikten elle geçmeli |
| Vida direği | M2 × 8 vida `1,6 mm` kapak parçası üzerinden `1,7 × 8,5 mm` kılavuz deliğe (`6,4 mm` giriş, `2,1 mm` alt pay) diş açarak girmeli, direk çatlamamalı |
| Mil yatağı ve tambur ucu | Ø3 mil U yuvasına zorlanmadan girmeli, serbest dönmeli |
| Direk pimi ve raf deliği | Raf deliği pime oturmalı |
| Kayış kulağı (duvar parçasıyla) | 22 mm kayış 22,5 × 2,5 mm'lik yuvadan geçmeli |
| Micro-USB deliği (duvar parçası) | Kablo, üstteki 13,8 mm'lik köprüye değmeden girmeli |
| Tuş başlıkları, tuş plakası | Gerçek parçalar: tact butonun bacakları plakadan geçmeli. Başlıklar kapak parçasında denenir, sonra kullanılır |

Biri sıkı ya da bol çıkarsa önce yazıcıyı ayarlayın (akış, fil ayağı telafisi, sıcaklık) ve tabloyu yeniden basın. Hepsi tutunca tabanı basın. Bu yolla bir ayar hatası 37 dakikada görülür, 3 saat 40 dakikalık tabanda değil.

## 3. Kontroller

| Denetim | Sonuç |
|---|---|
| PrusaSlicer: ağ, dilimleme, destek noktası uyarıları, basılan yükseklik | 12/12 tekil dosya + 200 × 200 mm tek tabla (`X: 14,77–185,22`, `Y: 14,32–185,67 mm`), uyarı yok |
| Kasa, kablo, montaj ve tolerans denetimleri | [Güncel CAD sonuçları](check.json) |
| Katman taraması (ince yer, havada başlayan yer, birbirine çok yakın parça, tek gövde); deneme tablası ve `deck` kiralite doğrulaması (`0,0 mm` hata) dahil | 11 kasa STL’si + deneme tablası + tam tabla (13 STL) |
| Önceki sürümde kaydedilmiş yazılım testi | 248 senaryo / 2.394 kontrol ve 32 senaryo / 323 kontrol geçti |

Her geçmenin payı v81 ile aynı ([v81 README](../v81-poc-baski-sonrasi/README.md), bölüm 4): en sıkıları 0,3 mm. Tambur değişikliği yalnızca iç boşluğunu/yarığını ve kayışsız simetriyi ilgilendiriyor (`±0,40 mm`).

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde. Önce `poc82-fit-test.stl`, sonra:

| Dosya | Adet | rev8 baskı notu |
|---|---|---|
| `poc82-base.stl` | 1 | Sol arka kılavuz deliği tam (`Ø1,70 × 8,5 mm`), `SG_L = 23,1 mm`, derinleştirilmiş U yuvası (`±0,75 mm` dikey); rev6: 5. direk, 1–2. direklerin tepesi genişletildi |
| `poc82-drum.stl` | 1 | Simetrik ±0,40 mm kablo yarığı (`DEND_BED = DEND_FAR = 0,8 mm`), 1,2 mm pah. 3 mm brim STL'nin içinde (rev7) |
| `poc82-deck.stl` | 1 | Doğru `rotate([180,0,0])` (`det = +1`), `37,1 × 36,9 mm`, `GD_LEG 2` `[38,3, 55,5]` |
| `poc82-adasup.stl` | 1 | Yeni (`8,4 × 10,0 × 9,2 mm`, ters basılır): `Adafruit 4524` sol `8,9 mm` taşıntısını taşır |
| `poc82-batret.stl` | 1 | 40 × 12 × 1,2 mm pil tutucusu. MB yerleştirilmeden önce her iki dili raylara oturur. |
| `poc82-lid-dev.stl`, `poc82-lid-closed.stl` | 1+1 | Mil tırnağı `+0,45 mm` yükseltildi (`±0,75 mm` dikey pay; toplam yükseklik `3,8 mm`) |
| `poc82-hood.stl` (2), `poc82-shelf.stl`, `poc82-caps.stl`, `poc82-keyplate.stl` | | `poc82-shelf.stl` `SLOT_A` sağa/kısaltıldı (rev5) |

Kasanın hepsi tek tablada: `poc82-build-plate.stl` (**158,1 × 159,0 mm**, `12` baskı kalemi (kubbe iki adet), min. aralık 5,8 mm; rev7'de tamburun brimi eklendi). `200 × 200 mm` tablada 6 mm etekle dahi sığar (`X: 14,77–185,22 mm`, `Y: 14,32–185,67 mm`). Tamburun 3 mm brimi STL'nin içinde; dilimleyicide ayrıca brim vermeyin.

![baskı tablası](preview/build-plate.png)

## Yazıcınızda

1. Kendi yazıcı profilinizi seçin. [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) içindeki baskı ve filament değerlerini (katman, duvar, doluluk, sıcaklıklar, 0,1 mm fil ayağı telafisi, dikiş) aktarın. Başlangıç G-code'u ve geri çekme ayarı sizin yazıcınızın kalsın. Bu dosya PrusaSlicer'da *Dosya → İçe aktar → Yapılandırmayı içe aktar* ile açılır. Başka bir dilimleyicide değerleri elle girin.
2. Dilimlenmiş önizlemeye bir kez bakın: uyarı çıkmamalı.
3. Kuru PETG ile deneme tablasını basın ve deneyin (bölüm 2).
4. 5 V mini yükseltici kartını pinleri sökülmüş halde ölçün (en fazla 10,5 × 11,8 × 6,2 mm). Taban ve pil tutucusunu basın. Enerji bağlantıları ayrılmışken pil, tutucu ve kablolu MB kartını bu sırayla yerleştirin. Tutucunun her iki ucunun yuvada kaldığını kontrol edin ve omzunu ön rayın yanına ince Kapton bantla sabitleyin. Ön grup bileşenlerini yapıştırmadan önce kablolarını kasa dışında lehimleyin. Ayrıntılı sıra montaj dosyasında yer alır.
5. Geri kalanını basın. Excel'deki "Baskı kontrolü" adımıyla parçaları tek tek deneyin. Kapağı önce vidasız oturtun.

## Sınırlar

- **Taşıyıcı ayağın (`poc82-adasup.stl`) altındaki GPS rafı köşesi desteksiz. Bu bilinçli bir karar (25 Kasım 2026).**
  - **Durum:** Ayak, GPS rafının ön-sağ köşesinde duruyor (X 32,8–39,0, Y 20,0–29,8 mm). Rafın orada ayağı ya da duvar çıkıntısı yok. En yakın destekler: 1. raf ayağı ≈24 mm solda, 3. raf ayağı ≈31 mm arkada.
  - **Neden eklenmedi:** Altında boş bir sütun yok. GPS rafının hemen altında, ara rafın üstünde PAM8403 yatıyor; üst yüzü raftan 0,5 mm aşağıda. Ara rafın altında, tabanda MPU6050 yatıyor; üst yüzü raftan 0,5 mm aşağıda. Önde, ara rafın kenarı ile PAM8403 arasında 0,1 mm var; onun önünde de servo kablosunun kanalı (WSV3) geçiyor. GPS rafından inen bir ayak PAM8403'ün üstüne basardı. Tabandan çıkan bir direk MPU6050'nin içinden geçerdi.
  - **Ne gerekirdi:** Yer açmak için PAM8403 ile MPU6050'yi taşımak gerekirdi. O zaman bölme kartının da yeri değişirdi, ama arkasında yer yok (4. direk, 4. vida direği, hoparlör). Bu, bölmenin yeni bir yerleşimi demek: kablo kanalları yeniden çizilir ve bütün geçme/montaj kontrolleri baştan çalıştırılır.
  - **Neden kalabilir:** Kullanımda köşe yalnız Adafruit 4524'ü taşıyor (birkaç gram). Kapak 4524'ün 2,9 mm üstünde, ona hiç değmiyor. Tek gerçek kuvvet 4524'ün kilitlerini kapatmak; bu iş kasanın dışında, parmaklar arasında yapılıyor (malzeme listesi, Montaj 10). Yine de bastırılırsa köşe ≈0,5 mm eğilip PAM8403'e dayanır ve orada durur. Kırılma olmaz ama 4524 eğilir; bu yüzden rafta bastırmayın.
  - **Ne zaman yeniden ele alınmalı:** 4524'ün kasanın içinde sık sık sökülüp takılması gerekirse ya da düşürme denemesinde köşe oynarsa.

- **Fiziksel deneme yapılmadı.** Dilimleme, genel bir yazıcı profiliyle yapıldı; sizin yazıcınızın hızı, soğutması ve akışı sonucu değiştirir. Deneme tablası bu yüzden var.
- Tahmin olan modül ölçüleri v81'deki gibi duruyor: SG90'ın kablo ucu ve yüksekliği, IC206, 470 µF, kamera kablosu, kart yığını, GPS, TP4056, ADS1115. Parçalar gelince ölçülüp `poc82.scad` başına yazılmalı ve kontroller yeniden çalıştırılmalı.
- **Kamera şeridi.** 24 pin, 0,5 mm adımlı, 70 mm A tipi Connfly DS1057-03-5J24W4L8701A kullanılır. Modelde uzatma soketi tarafında 5 mm, kart soketi tarafında 4 mm açık takviye düz kalır. Geri dönüşleri esnek bölüme verin. Gelen kartın soket konumunu ölçün ve kapalı kapakta ±45° hareketi ilk numunede deneyin.
- **Kamera soketinin yönü ürün fotoğraflarından ve çizimden.** Ağız öne bakıyor; parça gelince yine bakın (masa testi adım 1).
- PrusaSlicer bu makinede `.tools/cad-debs/` içindeki Debian paketlerinden `/tmp/rehber-build-tools/kicad`'a açılıyor. Yeniden başlatmadan sonra oradaki komutla yeniden açılmalı.
