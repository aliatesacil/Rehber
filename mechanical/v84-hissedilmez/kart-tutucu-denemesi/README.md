# Kartı gövdede tutan parçalar (deneme)

23 Aralık 2026. **Çizim hesabıdır: parça basılmadı, kart takılmadı, kuvvet ölçülmedi. Ana çizim ([hissedilmez84.scad](../hissedilmez84.scad)) değişmedi.** Düz şarj pedi uçları ([ped-ucu-denemesi](../ped-ucu-denemesi/README.md)) var sayılır.

## Sorun

Gövdede kartı tutan hiçbir şey çizilmemişti. Üç şarj yayı kartı birlikte en az 1,2 N ile yukarı iter. Yaylar ancak kart altı ile ped ucu arası 1,40–1,70 mm iken çalışır; yani kartın yüksekliği ±0,15 mm içinde kalmalıdır.

Yapıştırma bandı düşünülmedi: sürekli çekilen bir bant zamanla gevşer ve kart söküldüğünde yenilenmesi gerekir.

## Çözüm

| Parça | Nerede | İşi |
|---|---|---|
| 2 kanca | Tabanın dirsek tarafındaki duvarında | Kartın üst yüzünü tutar; yüksekliği bunlar belirler |
| 4 dayanak | Tabandan kartın altına | Mikrofon botları kartı aşağı iterken taşır; kartla 0,1 mm ara |
| 2 baskı | Kapaktan kartın üstüne | Kamera tarafının kalkmasını önler; kartla 0,1 mm ara |

**Kancalar neden kapakta değil tabanda?** Ped uçları da tabandadır. Yükseklik aynı parçadan alınınca araya ek yeri bandı ve kapak girmez:

| Yükseklik nereden | Olası sapma (karekök toplamı) | En kötü durum | Yayın payı |
|---|---|---|---|
| Tabandaki kanca | 0,11 mm | 0,18 mm | 0,15 mm |
| Kapaktaki ayak | 0,15 mm | 0,33 mm | 0,15 mm |

**En kötü durum tabanda da payı aşıyor.** En büyük kalem kartın kalınlığıdır (0,80 mm ± %10). Kart sipariş edilirken ±0,05 mm istenmeli ya da gelen kart ölçülüp kanca ona göre düzeltilmelidir.

**Montaj:** vida ve yapıştırıcı yok. Kart 5° eğik tutulur, dirsek kenarı kancaların altına 1,2 mm sürülür, sonra yatırılır. Hoparlör kapağa yapışık olduğu için karttan ayrı gelir.

## Hesap

- **Denge:** her yay 0,39 ya da 1,00 N, her mikrofon botu 0 ya da 0,50 N alındı. 32 birleşimin 32'sinde kart, hoparlör hiç sayılmadan da yerinde kalıyor. Baskılar ya da dayanaklar çıkarılırsa bazı birleşimlerde kart kalkıyor.
- **Oynama:** hoparlör yerindeyken yaylar hizasında kart boşluklardan ötürü kalkamıyor. Hoparlör hiç tutmazsa sağdaki yayda en çok 0,08 mm.
- **Kancanın kökü:** en kötü birleşimde 17 MPa. Polikarbonatın akması ≈60 MPa, ama yük sürekli olduğu için sünme ayrıca denenmelidir.

## Ölçüm: yedi bedende

| Ne | Sonuç |
|---|---|
| Kancalar, dayanaklar ve baskılar x ve y'de 0,15 mm büyütülünce gövdedeki komşularla kesişim | 0,000 mm³ |
| Kartın dokuz duruşta eğilerek yerine konması; taban, piller, pedler ve kancalarla kesişim | 0,000 mm³ |
| Taban ve kapak, tutucularla birlikte | Kapalı ve tek parça |
| Rev A kartında tutucuların 0,2 mm yakınında parça | Yok |
| Bilerek bozma: kanca 0,2 mm alçak; kart eğilmeden konuyor | İkisi de yakalandı (0,47 ve 1,14 mm³) |

İlk çizimde üç hata bu ölçümle bulundu: sağdaki baskı READ tuşunun eteğine giriyordu, soldaki baskı kameranın esnek devresine değecek kadar yakındı, en küçük bedende (3XS) dayanaklar pile çok yaklaşıyordu.

## Bu deneme neyi göstermez

- Yayın en büyük kuvveti (1,00 N), bot kuvveti (0,50 N) ve sapma payları **varsayımdır**; üretici yalnız en az 0,39 N veriyor.
- Düşme ve darbe hesaplanmadı. Sünme, yorulma ve kartın kancaya sürtünmesi denenmedi.
- Kancalar tabanda içe dönük çıkıntıdır: kalıpla üretimde kayar maça ister, 3B baskıda destek ister.
- Kamera, tuş ve anten kablolarının montaj sırasındaki yolu hesaba girmedi. Antenin yeri ve kablosu [ayrı ölçüldü](../anten-yeri-denemesi/README.md).
- Kancanın değdiği yerde kartın üst yüzünden iz geçirilmemesi iyi olur; bu, gerçek kartın kuralı olmalıdır.

Ana çizime öbür gövde düzeltmeleriyle birlikte, tek seferde işlenecek: [liste](../../../docs/architecture/FINAL_URUN.md#gövdenin-bir-sonraki-düzeltmesi-v84ten-sonra).

## Dosyalar

| Dosya | İçerik |
|---|---|
| [kart_tutucu84.scad](kart_tutucu84.scad) | Ana çizimi ve ped denemesini içine alır, tutucuları ekler |
| [sonuc.json](sonuc.json) | Hesaplar ve yedi bedenin ölçümü |

```sh
P=.tools/placement-python/bin/python
$P scripts/mechanical/v84_board_holder.py            # openscad PATH'te
$P scripts/mechanical/v84_board_holder.py --board    # yalnız kart yerleşimi değiştiyse
$P scripts/mechanical/v84_board_holder.py --check    # kayıt güncel mi (OpenSCAD istemez)
```
