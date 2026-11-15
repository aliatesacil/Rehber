# v82 — Dilimleyiciden geçmiş, basıma hazır sürüm

Tarih: 15 Kasım 2026. Önceki: [v81](../v81-poc-baski-sonrasi/README.md) (değiştirilmedi). CAD: [poc82.scad](poc82.scad).
- Dilimleme denetimi: [slice_check_poc82.py](../../scripts/slice_check_poc82.py) → [slice-check.json](slice-check.json); ayarlar [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini)
- Kontroller: [check_poc82.py](../../scripts/check_poc82.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc82.py](../../scripts/print_check_poc82.py) → [print-check.json](print-check.json)
- Parça listesi: [REHBER-PoC-malzeme-listesi.xlsx](../../hardware/v10/research/v74-poc-malzeme/REHBER-PoC-malzeme-listesi.xlsx)

![Deneme tablası: kapak delikleri, vida direği, mil yuvası ve mil, pim ve raf deliği, kayış kulağı, USB-C deliği, tuş başlıkları, tuş plakası](preview/1-fit-test.png)

**İstek:** Basımdan önce olabildiğince hazır olsun.

v81'e kadar dosyalar hiç dilimleyicide açılmamıştı. Bu sürümde üç şey eklendi: gerçek bir dilimleyiciyle denetim, onun bulduğu tek sorunun düzeltmesi ve uzun baskıdan önce bütün geçmeleri denemek için küçük bir deneme tablası.

## 1. Dilimleyiciyle denetim

Debian'ın deposundaki **PrusaSlicer 2.9.2** indirildi; sisteme kurulmadan `/tmp`'ye açıldı. Bütün parçalar [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) ayarlarıyla dilimlendi: PETG, 0,4 mm nozül, 0,2 mm katman, 3 duvar, %25 gyroid, destek yok, fil ayağı telafisi 0,1 mm, dikiş arkada, tamburda 3 mm brim.

- **Ağ:** PrusaSlicer'a göre bütün STL'ler kapalı (manifold) ve onarım gerektirmiyor.
- **Uyarı:** PrusaSlicer'ın destek noktası denetimi yalnız **tamburda** sorun buldu: "Detected print stability issues: Floating bridge anchors, Loose extrusions".
  - Tambur dik basılıyor; tabladan uzak ucundaki duvar, iç boşluğun üstünde Ø10,8 mm'lik yuvarlak bir köprü.
  - Aynı ölçüde düz, içi boş bir silindir de bu uyarıyı veriyor; Ø8,8 mm vermiyor.
  - **Düzeltme:** o uç duvarın altına 1,2 mm'lik 45° pah eklendi; köprü Ø8,4 mm. Kamera pahtan 0,8 mm uzakta.
  - Kamera kablosu yarığı (13 mm) da o köprünün içine 0,25 mm giriyordu. Yarık aynı boyda kaldı, tabla tarafındaki uca kaydırıldı.
  - v81'in kendi katman taraması bu köprüyü kabul ediyordu (sınırı 15 mm). Dilimleyici PETG için daha temkinli.
- **Sonuç:** 10 dosyanın hiçbirinde uyarı yok. Basılan yükseklikler parçalarla tutuyor.

| Parça | Adet | Süre | PETG |
|---|---|---|---|
| Taban | 1 | 3 sa 40 dk | 32,4 g |
| Kapalı kapak | 1 | 1 sa 3 dk | 7,4 g |
| Geliştirme kapağı | 1 | 24 dk | 3,1 g |
| GPS rafı | 1 | 18 dk | 2,0 g |
| Ara raf | 1 | 16 dk | 1,9 g |
| Servo kubbesi | 2 | 10 dk | 1,4 g |
| Tambur | 1 | 9 dk | 0,9 g |
| Tuş başlıkları | 1 | 5 dk | 0,5 g |
| Tuş plakası | 1 | 3 dk | 0,3 g |
| **Kasa toplamı** | | **≈6 sa 20 dk** | **≈51 g** |
| Deneme tablası | 1 | 37 dk | 4,1 g |

Süreler, genel bir 220 × 220 mm'lik Marlin yazıcısının hızlarıyla hesaplandı. Sizin yazıcınızda farklı olur.

## 2. Deneme tablası (önce bunu basın)

`stl/poc82-fit-test.stl` (≈37 dk, 4 g). Örnekler kasanın kendi ölçülerinden üretiliyor ve kasadaki baskı yönleriyle basılıyor. Kasada bir ölçü değişirse deneme tablası da değişir.

| Örnek | Ne denenir |
|---|---|
| Kapak parçası (1,6 mm, ters basılır gibi) | Tuş başlığı Ø8,0 deliğinde kendi ağırlığıyla kaymalı; M2 vida 2,6 mm'lik delikten elle geçmeli |
| Vida direği | M2 × 8 vida 1,7 mm'lik kılavuz deliğe diş açarak girmeli, direk çatlamamalı |
| Mil yatağı ve tambur ucu | Ø3 mil U yuvasına zorlanmadan girmeli, serbest dönmeli |
| Direk pimi ve raf deliği | Raf deliği pime oturmalı |
| Kayış kulağı (duvar parçasıyla) | 22 mm kayış 22,5 × 2,5 mm'lik yuvadan geçmeli |
| USB-C deliği (duvar parçası) | Kablo, üstteki 13,8 mm'lik köprüye değmeden girmeli |
| Tuş başlıkları, tuş plakası | Gerçek parçalar: tact butonun bacakları plakadan geçmeli. Başlıklar kapak parçasında denenir, sonra kullanılır |

Biri sıkı ya da bol çıkarsa önce yazıcıyı ayarlayın (akış, fil ayağı telafisi, sıcaklık) ve tabloyu yeniden basın. Hepsi tutunca tabanı basın. Bu yolla bir ayar hatası 37 dakikada görülür, 3 saat 40 dakikalık tabanda değil.

## 3. Kontroller

| Denetim | Sonuç |
|---|---|
| PrusaSlicer: ağ, dilimleme, destek noktası uyarıları, basılan yükseklik | 10/10 dosya, uyarı yok |
| Kasa kontrolleri (v81'in hepsi: yerleşim, montaj, sökme, destekler, toleranslar, basılan parça boşlukları, ilk katman, büzülme, kayık kubbe, kablo ağı) | 127/127 |
| Katman taraması (ince yer, havada başlayan yer, birbirine çok yakın parça, tek gövde); deneme tablası dahil | 9/9 parça + deneme tablası + tabla |
| Yazılım testleri (yazılım değişmedi) | 248 senaryo / 2.394 kontrol ve 32 senaryo geçti |

Her geçmenin payı v81 ile aynı ([v81 README](../v81-poc-baski-sonrasi/README.md), bölüm 4): en sıkıları 0,3 mm. Tambur değişikliği yalnız iç boşluğunu ilgilendiriyor.

## Basılacaklar

[stl/](stl/) klasöründe, baskı yönünde. Önce `poc82-fit-test.stl`, sonra:

| Dosya | Adet | v81'e göre |
|---|---|---|
| `poc82-base.stl` | 1 | Aynı |
| `poc82-drum.stl` | 1 | Uç duvarın altında 1,2 mm pah; kablo yarığı tabla tarafına kaydı. 3 mm brim |
| `poc82-lid-dev.stl`, `poc82-lid-closed.stl`, `poc82-hood.stl` (2), `poc82-shelf.stl`, `poc82-deck.stl`, `poc82-caps.stl`, `poc82-keyplate.stl` | | Aynı |

Kasanın hepsi tek tablada: `poc82-build-plate.stl` (199 × 189 mm). Bu dosyada tambur da var; ona brim vermek için dilimleyicide yalnız tambura brim ekleyin ya da tamburu ayrı basın.

![baskı tablası](preview/build-plate.png)

## Yazıcınızda

1. Kendi yazıcı profilinizi seçin. [REHBER-PETG-0.4mm.ini](REHBER-PETG-0.4mm.ini) içindeki baskı ve filament değerlerini (katman, duvar, doluluk, sıcaklıklar, fil ayağı telafisi, dikiş) aktarın. Başlangıç G-code'u ve geri çekme ayarı sizin yazıcınızın kalsın. Bu dosya PrusaSlicer'da *Dosya → İçe aktar → Yapılandırmayı içe aktar* ile açılır. Başka bir dilimleyicide değerleri elle girin.
2. Dilimlenmiş önizlemeye bir kez bakın: uyarı çıkmamalı.
3. Kuru PETG ile deneme tablasını basın ve deneyin (bölüm 2).
4. Tabanı basın. Nabız sensörünü, anahtarı, servoyu ve kartı yerine koyarak deneyin. Kamera kablosunun yolunu 13 mm × 64 mm'lik bir kağıt şeritle deneyin.
5. Geri kalanını basın. Excel'deki "Baskı kontrolü" adımıyla parçaları tek tek deneyin. Kapağı önce vidasız oturtun.

## Sınırlar

- **Fiziksel deneme yapılmadı.** Dilimleme, genel bir yazıcı profiliyle yapıldı; sizin yazıcınızın hızı, soğutması ve akışı sonucu değiştirir. Deneme tablası bu yüzden var.
- Tahmin olan modül ölçüleri v81'deki gibi duruyor: SG90'ın kablo ucu ve yüksekliği, IC206, 470 µF, kamera kablosu, kart yığını, GPS, TP4056, ADS1115. Parçalar gelince ölçülüp `poc82.scad` başına yazılmalı ve kontroller yeniden çalıştırılmalı.
- PrusaSlicer bu makinede `.tools/cad-debs/` içindeki Debian paketlerinden `/tmp/rehber-build-tools/kicad`'a açılıyor. Yeniden başlatmadan sonra oradaki komutla yeniden açılmalı.
