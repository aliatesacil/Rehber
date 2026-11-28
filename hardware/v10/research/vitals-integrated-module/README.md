# Sağlık elektroniğini tek modüle toplamak sığma sorununu çözüyor mu?

**Bu değişim tek başına yeterli değil.** Güncel v25 kartın 44 sağlık parçasının avluları native KiCad dosyasından yeniden okundu. Sağlık donanımının tamamına sıfır alan verip önceki 100 direnci üst karta hiçbir bağlantı bedeli olmadan taşısak bile, devralınmış alt-kart izdüşüm modelinde **22,467964 mm²** açık kalıyor. Bu gerçek bir devre önerisi değildir; bütün sağlık mimarisi küçültmelerinden daha iyimser bir üst sınır denemesidir. Nabız/SpO₂ özelliği kaldırılmadı, KiCad değiştirilmedi.

## Hesap

| Senaryo — aynı devralınmış izdüşüm modeli | Kalan açık, mm² |
|---|---:|
| Güncel 358 referans | 296,601428 |
| AFE + hub + iki PD yerine yalnız nominal modül gövdesi; diğer maliyetler sıfır | 266,074804 |
| Yukarıdaki değişim + 100 direnç için ücretsiz üst kart | 119,745664 |
| 44 sağlık parçasının tamamı yok; yerine hiçbir şey yok + ücretsiz 100 direnç | **22,467964** |
| 44 parçanın tamamı yerine yalnız nominal modül gövdesi + ücretsiz 100 direnç | 40,917964 |

Dört doğrudan karşılık: U1501/U1502/D1552/D1553 avluları toplam48,976624mm². Tüm44 sağlık avlusu127,804324mm². Üst100 direnç için önceki iyimser alan146,329140mm²; bu100 referans ile44 sağlık referansının ayrık olduğu denetlendi. Çizgi kalınlığı, mikron dışa yuvarlama ve4µm arama payı önceki hesapla aynıdır. Decimal aritmetiği kullanılır.

**MAXM86146CFU+** adayının nominal gövdesi4,5×4,1×0,88mm; gövde alanı18,45mm². AFE/hub/ikiPD içerir; hariciLED, ivme girdisi, kristal ve çevre devreleri kalır. Eşzamanlı referans devrede LED çoğullayıcısı da bulunur. [Üretici](https://www.analog.com/en/products/maxm86146.html), [veri sayfası](https://www.analog.com/media/en/technical-documentation/data-sheets/maxm86146.pdf). Bu modül bu aşamada seçilmedi; landpattern/azami paket/montaj/optik düzeneği ve tam yeniden bağlantı doğrulanmadı.

## Kararın kapsamı

Bu sonuç **bütün gövde içi mimarilerin imkânsızlığı değildir**. Önceki model kamera ve katlanmamış FPC rezervlerini taşır. Gerçek dinamik kablo güzergâhı, yükseklik kapılı çok katlı yerleşim, bağlantı ve dönüş yolları birlikte yeniden tasarlanmalıdır. Yalnız sağlık devresini değiştirip aynı koordinat aramasını tekrar çalıştırmak bu modeli çözemez.

0,88mm nominal gövde, batarya üstündeki0,49mm tahsis ile önceki tüm rijit kamera hareketinin altındaki0,80mm tekdüze garantili tahsisi aşar. Bu yerel bir3D imkânsızlık kanıtı değildir; başka bölgelerde yerel boşluk veya optik pencere mümkün olabilir. Paket azamileri, lehim, tolerans ve pencere dahil edilmeden sığma iddia edilemez. Toplam ağırlık/enerji tasarrufu hesaplanmadı.

Batarya, servo ve kapalı kamera tamamen ana gövdede;47×41×9,85mm ve kordon/toka dahil≤60g koşulları korunur. Gerçek kuvvet/koruma/ergonomi/dayanıklılık, toplam sığma, pil ömrü ve sağlık ölçümü açık kalır.

## Tekrar üretme

`python3 scripts/hardware/screen_vitals_integrated_module.py`

Yalnız standart Python ve paket içindeki S-ifade okuyucusu kullanılır. Gerçek v25 PCB, önceki44 avlu CSV'si ve alan/net-kesim raporları girdidir. Native44 avlu yeniden hesaplanır; yeni koordinat araması veya ERC/DRC çalıştırılması değildir. Üretici PDF'sinin yerel indirmesi DNS nedeniyle alınamadı; birincil PDF web üzerinden okundu. PDF pakette yeniden dağıtılmaz.
