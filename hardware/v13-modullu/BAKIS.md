# Yol uyarısı ve menü okuma

23 Aralık 2026. **Dönen ayna bırakıldı (kullanıcı kararı, 23 Aralık).** Yazılım saatin ana dizilişiyle, aynasız kullanılır; aynanın hesabı en altta kayıt olarak durur.

**Kullanımı:** Menü okurken elin sırtı menüye çevrilir. Karşıdan karşıya geçmeden önce kaldırımda durulur, elin sırtı karşıya çevrilir ve kamera ışığa bakar. Kol sarkıkken kamera yolu görmez, yani yürürken kendiliğinden uyarı beklenmez.

**Denenmesi gereken:** Kamera tektir ve odağı sabittir. Yakın okumaya ayarlanmazsa 30 cm'deki menü bulanık çıkabilir; ayarlanınca uzak bulanıklaşır. Merceğin ayarlanıp ayarlanmadığı, gelen kamerada denenecek.

## Yol uyarısı

"Yola çıkıyorum", "yürüyüş modunu aç" ya da "tabelaları söyle" deyince açılır; DUR tuşu kapatır. Kapı, merdiven, direk, çukur, tabela, yaya geçidi gibi yeni görünen şeyleri söyler. Yeni kural kırmızı ışıktır: "Kırmızı ışık yanıyor. Kaldırımdaysan bekle." En çok 8 saniyede bir yinelenir.

**Yeşil ışık sorulmadan söylenmez.** Susmak "geç" demek değildir. Bastonun ve kulağın yerine geçmez.

Çizilmiş 36 karede, bir kez (tohum 2001):

| Uzaklık | Kırmızıyı söyledi |
|---|---|
| 6 m | 3/3 |
| 10 m | 3/3 |
| 15 m | 2/3 |
| 20 m | 3/3 |

Bu ölçüm net görüntüyle yapıldı. Kamera yakın okumaya (32 cm) ayarlanınca uzak bulanıklaşır: hesaba göre 10 metrede ≈4 cm. Aynı ölçüm bu bulanıklıkla ayrıca, bir kez yapıldı (tohum 2002): kırmızı 12 karenin 12'sinde söylendi, kırmızı yokken 24 karenin 1'inde "kırmızı" dendi, kendiliğinden "yeşil" 0. İki ölçüm ayrı çizimlerledir; bulanığın netten iyi olduğunu göstermez. Uzak tabelanın yazısı bulanık kareyle ölçülmedi.

Net karelerde:

- Kırmızı yokken 24 karenin 4'ünde "kırmızı" dedi; dördünde de yeşil yanıyordu (güvenli yönde hata).
- Kendiliğinden "yeşil" hiç demedi (0/36).
- Genel canlı bakış gerilemedi (tohum 8): konuşması gereken 10 karenin 10'unda konuştu, susması gereken 11 karenin 10'unda sustu. Açık bir kapıyı acil saymadı, bir direğin yanını yanlış söyledi.
- Bir karenin cevabı ≈1,3 saniye; kareler 3 saniyede bir. Yürüyen biri bu sürede ≈5 m ilerler: aniden çıkan engel için yeterli değildir.
- Dışarıda telefonun internet paylaşımı ve açık bir sunucu gerekir.
- 10 dakikada bir kendiliğinden kapanır ve "Canlı bakış kapandı" der; yeniden açmak gerekir. Saat ısınınca daha önce de kapanır ("Bileklik ısındı…"); hesapta bir saatin ancak ≈%41'inde (25 °C oda) ya da ≈%32'sinde (35 °C oda) açık kalabiliyor ([ısı](README.md#isı)).
- Pil, uyarı kesintisiz çalışsa beklenen 2,5, kötü durumda 1,3 saat gider (hesap, ölçülmedi: [isi-sonuc.json](isi-sonuc.json)).

## Menü okuma

"Menüyü oku" deyince bölümleri sayar: "4 bölüm var: Burgerler, Kebaplar, Salatalar, İçecekler. Hangisini okuyayım?" Sonra "çorbaları oku", "ayran ne kadar", "en ucuz tatlı ne", "hepsini oku" sorulur. Menü 10 dakika bellekte kalır, fotoğraf saklanmaz.

Fiyat ancak iki ayrı okuyucu aynı satırda aynı sayıyı görürse söylenir; yoksa "fiyatından emin değilim" denir.

Çizilmiş, daha önce hiç denenmemiş 12 menüde, bir kez (tohum 221–232), 173 satır:

| Sonuç | Satır |
|---|---|
| Adı ve fiyatı doğru söylendi | 168 |
| "Emin değilim" dendi | 5 |
| Yanlış fiyat söylendi | 0 |
| Atlandı | 0 |

İlk ölçüm (tohum 201–212, 184 satır) 139 doğru, 45 "emin değilim", 0 yanlıştı. İki neden bulunup düzeltildi: noktalı çizgiler ikinci okuyucuyu şaşırtıyordu, benzer adlar ("Kaşarlı", "Kuşbaşılı") karışıyordu. Daha önce de eğik kâğıtta bir alt satırın fiyatı eşleniyordu; kare artık önce düzeltiliyor.

Bunlar çizilmiş menülerdir. Gerçek menü, parlak kaplama, loş ışık, el yazısı, iki sütunlu sayfa ve bilekteki kamera **ölçülmedi**.

## Yeniden üretme

```bash
.tools/placement-python/bin/python scripts/hardware/v13_look.py
.tools/placement-python/bin/python scripts/hardware/v13_look_picture.py
.tools/placement-python/bin/python scripts/tests/eval_menu.py --seeds 241-250
.tools/placement-python/bin/python scripts/tests/eval_red_light.py --seed 2003 --focus-cm 32
```

## Bırakılan deneme: dönen ayna

Yalnız hesap ve ölçekli çizimdir; ayna yapılmadı, parça alınmadı, saatin dizilişi (`dizme.json`) bunun için değişmedi. Hesap, 23 Aralık dizilişine dayanır (`bakis-dizme.json`): pilin şişme payı, ısı anahtarı ve arka kapağın çökmesi sayılmaz. Faydası, kolu kaldırmadan yolu görmek ve iki uzaklığı da net görmekti. Bırakılma nedenleri: menü ve ilaç okumada kullanım değişmiyor, saat 10,6 mm uzuyor, en pahalı hesap 15.000 TL'yi aşıyor, denenmemiş hareketli bir parça ekliyor.

![Yürürken ve okurken kesit](bakis.png)

### Nasıl çalışacaktı

- Kamera saatin içinde yatıktır. Kapağın altındaki 7 × 9 mm'lik ayna kendiliğinden iki konum arasında döner.
- **Yürürken** ayna kapağa yatar; kamera uzun kenardaki pencereden öne bakar. Kol sarkıkken o kenar yola dönüktür.
- **Okurken** ayna 45° iner; kamera üst pencereden, elin sırtının baktığı yöne bakar. Elin sırtı menüye çevrilir.
- Dışarıda hareketli parça ve çıkıntı yoktur. İki pencere de sabittir ve yapıştırılır.
- Konumu ivme sensörü seçer: kol sarkıkken yol, kol kalkınca okuma. Güç kesilirse ayna yola bakar. Bu seçim henüz yazılmadı.

| Ölçü | Değer |
|---|---|
| Dış ölçü | 70,0 × 40,0 × 13,4 mm (o günkü ana diziliş: 59,4 × 40,0; kamera çıkıntısında 18,1. 26 Aralık'ta 14,1 ve 19,8 oldu) |
| Net aralık | yolda 0,8 m ve ötesi; okurken 27–40 cm (üst pencerede 2,5 numara yakın camı) |
| 32,5 cm'den görünen alan | 30 × 22,5 cm: A4 menü tek karede; 2,5 mm harf 17 piksel |
| Aynayı çeviren bobin | elle sarılmış, 377 sarım, 179 mA, gerekenin 1,7 katı güçte |
| Pil, günde 30 okuma | 107 saat (kötü durumda 47); o günkü hesap, arada tam uyku. Yazılımda bu kip yok, bugünkü hesap [README'de](README.md#pil-ve-günlük-şarj) |
| Pil, sürekli yol uyarısı | **2,9 saat (kötü durumda 1,4)**; ortalama akım varsayımdır |

### Bedeli

| | Bu düzenle | Ana diziliş |
|---|---|---|
| Beklenen | **11.119 TL** | 10.051 TL |
| En pahalı hesap | **17.500 TL** | 14.968 TL |

Beklenen bedel 15.000 TL'nin altındadır; **en pahalı hesap sınırı aşar.** Ek parçaların hiçbirinin fiyatı mağazada okunmadı, hepsi tahmindir. Belirsizliğin çoğu uzun kablolu kameradan ve ayar işçiliğinden gelir; ikisine fiyat alınmadan "15 bin TL altı" denemez.

### Riskleri

1. **Önce ayna masada denenmeli.** Elle sarılmış bobin, küçük mıknatıs ve pim yapılmadı; hesap sürtünmeyi içermez.
2. 75 mm kablolu, 24 uçlu kamera bulunmalı ve merceği ölçülmeli. Ayna ve pencereler 60° merceğe göre hesaplandı; daha geniş mercekte büyürler.
3. Ayna önden kaplı ve düz olmalı; sıradan ayna harfleri çift gösterir.
4. Pencerede buğu, parmak izi ve çizik netliği bozar. İki pencerenin yapışması su deneyinden geçmeli; IPX7 yalnız hedeftir.
5. Kol sallanırken görüntü bulanır; kare, kolun yavaşladığı anda çekilmeli. Kol sarkıkken görüntü yan yatar, sunucuya düzeltilip gönderilmeli. Kol, çanta ya da kıyafet pencereyi kapatabilir.
6. Saat 10,6 mm uzar; şarj ucunun yeri değişir. Bu düzen seçilirse şarj istasyonu, kasa ve kayış yeniden çizilir.
7. Yolda sürekli kamera, başkalarının görüntüsünü almak demektir: kareler saklanmaz, ama aydınlatma metni ve "kamera açık" işareti gözden geçirilmeli.
