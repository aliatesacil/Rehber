# v73 — Baskıya hazır PoC kasası

Tarih: 6 Kasım 2026. Önceki: [v72](../v72-poc-stok/README.md) (değiştirilmedi). CAD: [poc73.scad](poc73.scad).
- Kontroller: [check_poc73.py](../../scripts/mechanical/check_poc73.py) → [check.json](check.json)
- Baskı denetimi: [print_check_poc73.py](../../scripts/mechanical/print_check_poc73.py) → [print-check.json](print-check.json)
- Parçalar ve bütçe: [v72-poc-stok](../../hardware/v10/research/v72-poc-stok/README.md)

![v73](preview/rehber-v73-poc-baski.png)

Parçalar ve yerleşim v72 ile aynı: ESP32-CAM seti, 70 × 63 × 28 mm. Bu sürüm parçaların **desteksiz basılabilmesi** ve **takılabilmesi** için düzeltildi.

## v72'de bulunan ve düzeltilen sorunlar

| Sorun (v72) | Nasıl bulundu | Düzeltme (v73) |
|---|---|---|
| Kapak ters basılınca tablaya yalnız servo kubbesi (555 mm²) değiyordu; 70 × 63 mm'lik kapak plakası tabladan 1,7 mm havadaydı | Baskı yönünde tabla teması ve köprü açıklığı ölçüldü: 63 mm köprü | Kubbe ayrı bir **1,7 mm'lik karo** oldu, kapağa yapıştırılıyor. Kapak artık düz yüzüyle tablada |
| Tambur 3 mm'lik milinin üstünde duruyordu (7 mm² temas) | Aynı denetim | Tambur düz servo ucunun üstünde basılıyor (113 mm²). O uçta, servo kolu vidasının başı için 5 mm delik var |
| **Tambur ile servo birlikte takılamıyordu**: mil dikmedeki kapalı deliğe yalnız eksen yönünde girebiliyor; servo kolu ise mile ters yönde takılıyor ve servo yuvasında eksen yönünde boşluk yok | Montaj sırası yazılırken (v68'den beri vardı) | Dikmedeki delik üstten açık **U yuvası** oldu: tambur ve servo birlikte yukarıdan oturuyor. Kapağın altındaki **tırnak** mili 0,3 mm boşlukla yerinde tutuyor (17. kontrol) |
| Yatay delikler (mil yatağı Ø3,3, hoparlör ızgarası Ø1,4) desteksiz basılamıyordu | Baskı denetimi: 45°'den dik yüzeyler | Sivri ucu yukarı bakan **damla kesiti**; deliklerin dairesel kısmı aynı |
| Arka kart rafının altı düz bir çıkıntıydı | — | Altına 45° pah |
| Isıl dişliler stokta yok | Stok taraması | Vida direklerinde **M2 için 1,7 mm kılavuz delik**. M2 × 8 silindir başlı vida (Robotistan, stokta) doğrudan vidalanıyor. Isıl dişli istenirse `FASTEN="insert"` |

## Kontroller

**Yerleşim: 17/17 temiz ([check.json](check.json)).**
- v72'nin 16 kontrolüne bir yenisi eklendi: kapak tırnağı mile, dikmeye ve tuşlara değmiyor.
- Kamera kablosu yetiyor: 15,4 mm artıyor.

**Baskı: 6/6 parça geçti ([print-check.json](print-check.json)).** Her parça baskı yönünde kontrol edildi:
- kapalı yüzey;
- en alt noktası tablada;
- 220 × 220 mm tablaya sığıyor;
- yeterli tabla teması;
- 45°'den dik desteksiz yüzey yok;
- her köprü ≤15 mm. En geniş köprü 10,8 mm (tamburun iç ucu).

Denetim v72'nin kapağını (63 mm köprü) ve tamburunu (tablaya oturmuyor) yakalıyor.

**Sınır:** Bu makinede dilimleyici (slicer) yok; denetim geometriye bakıyor. Basmadan önce dilimleyicide bir kez önizlemeye bakın.

## Basılacaklar

[stl/](stl/) klasöründeki dosyalar baskı yönünde hazır; döndürmeye gerek yok.

| Dosya | Adet | Ölçü (mm) | PETG |
|---|---|---|---|
| `poc73-base.stl` (taban) | 1 | 80 × 63 × 26,4 | 28,9 g |
| `poc73-lid-dev.stl` (pencereli geliştirme kapağı) | 1 | 70 × 63 × 4,2 | 5,5 g |
| `poc73-lid-closed.stl` (kapalı gösterim kapağı) | 1 | 70 × 63 × 4,2 | 7,4 g |
| `poc73-hood.stl` (servo kubbesi; her kapağa bir tane) | **2** | 32 × 17 × 1,7 | 0,9 g |
| `poc73-drum.stl` (kamera tamburu) | 1 | 13 × 13 × 18,7 | 0,9 g |
| `poc73-caps.stl` (READ/STOP başlıkları; READ'de nokta, STOP'ta iki çizgi) | 1 | 17 × 8 × 5 | 0,5 g |
| **Hepsi tek tablada:** `poc73-build-plate.stl` | | 162 × 137 | **≈45 g** |

**Önerilen ayarlar (PETG, 0,4 mm meme):**
- 0,2 mm katman.
- 3 duvar (1,8 mm'lik duvarlar tam dolu çıkar).
- %25 gyroid doluluk.
- **Destek yok.**
- Yalnız tambura 3 mm brim (küçük tabanlı ve 18,7 mm yüksek).
- Meme 235–245 °C, tabla 75–85 °C.

PLA da olur, ama bilekte ve güneşte yumuşayabilir.

## Montaj sırası

1. **Vida delikleri:** Dört M2 × 8 vidayı kapaksız olarak bir kez direklere sonuna kadar vidalayıp çıkarın. Böylece diş açılmış olur.
2. **Servo:**
   - SG90'ın kulaklarını yan keskiyle kesin.
   - Servoyu orta konuma (1.500 µs) getirin.
   - Kolu mile takıp vidalayın, kolu Ø12 mm'ye kesin.
3. **Tambur:**
   - Kamerayı kablosu alt yarıktan çıkacak şekilde tamburun içine yerleştirin. Merceği üst pencereden baksın; bir damla sıcak silikonla sabitleyin.
   - Tamburun düz ucunu kola hızlı yapıştırıcıyla yapıştırın; kamera penceresi yukarı baksın.
4. **Servo ve tambur birlikte:** Servoyu yuvasına, tamburun milini dikmedeki U yuvasına aynı anda yukarıdan oturtun.
5. **Taban:**
   - Nabız sensörünü tabandaki pencerenin üstüne, titreşim motorunu tabana yapıştırın.
   - Pil anahtarını sağ duvardaki cebine takın.
   - Tuş kartını yerine koyun.
6. **Sol bölme**, alttan üste:
   - TP4056 → ADS1115;
   - MPU6050 → PAM8403;
   - arkada pertinaks;
   - üstte GPS modülü, onun üstünde seramik anten (yüzü yukarı).
7. **Arka duvar:** Hoparlörü ızgaranın arkasına yapıştırın.
8. **Kart:**
   - Pili kartın yerine, tabana koyun.
   - ESP32-CAM'i programlayıcıya takın.
   - Kamera kablosunu tamburla kart arasındaki boşluktan geçirip sokete takın.
   - Kart yığınını ön ray ile arka rafa oturtun; USB-C arka duvardaki deliğe gelsin.
9. **Kablo kontrolü:** Kapağı kapatmadan önce servoyu ±45° döndürün ve kablonun takılmadığını görün.
10. **Kapak:**
    - Kubbe karosunu kapağın servo açıklığının üstüne, kenarları kapak kenarıyla aynı hizada olacak şekilde yapıştırın.
    - Tuş başlıklarını takın.
    - Kapağı 4 vidayla kapatın.

## Ölçülmesi gerekenler

Parçalar gelince ölçülüp `poc73.scad` başına yazılacaklar:
- ESP32-CAM + programlayıcı yığınının yüksekliği (16 mm varsayıldı).
- Kamera soketinin yeri.
- USB-C'nin yüksekliği.
- GPS modülü ve anteninin ölçüleri.
- SG90 milinin gövde ucuna uzaklığı.

Sonra `check_poc73.py` ve `print_check_poc73.py` yeniden çalıştırılır. Bu ölçüler tahmin olduğu için, önce tek bir taban basıp parçaları yerine koyarak denemek ucuz bir güvence olur.
