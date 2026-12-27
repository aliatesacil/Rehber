# Dışarıda titreşimle yol tarifi

27 Aralık 2026. **Kullanıcı isteği:** "Saat dışarıdayken kullanıcıyı titreşimle yönlendirebilmeli. Sola dönmesi için sola titremeli, sağa dönmesi için sağa. Ücretsiz bir harita API'ından nereye gideceğine ve anlık konumuna bakıp yönlendirebilmeli. Bunu yapay zekâ kendisi yapmak zorunda değil."

Bu istek, 25 Aralık'taki "konum yön bulmada kullanılmaz" kararının yerine geçer. **Karşıya geçme kararı değişmedi:** saat hiçbir zaman "şimdi geç" demez.

Bu belge sunucunun, bilekliğin, telefonun ve donanımın uyduğu tek sözleşmedir. Bir alan burada yoksa yoktur.

## 1. Nasıl çalışır?

1. Kullanıcı "Beni Taksim Meydanı'na götür" der.
2. Sunucu yeri cümleden çıkarır, "Taksim Meydanı için yol arıyorum." der ve `nav=start` yollar.
3. Bileklik konumunu bulur ve `POST /v1/nav/route` ister.
4. Sunucu yeri ücretsiz haritada arar, yaya yolunu alır, sadeleştirir ve tek pakette yollar. Paketteki söz: "Taksim Meydanı, Beyoğlu. 850 metre. Yanlış yerse dur tuşuna bas. Karşıya geçerken bana güvenme."
5. Bileklik yolu **kendisi** izler. Dönüşe yaklaşınca hazırlar, dönüşte o yandan titrer. İnternet yalnız yol alınırken gerekir.
6. Yoldan çıkılırsa bileklik yeni yol ister. Varınca titrer ve durur.

### Neden böyle?

| Yol | Neden seçilmedi / seçildi |
|---|---|
| Her adımı sunucu söyler | Seçilmedi: sokakta internet kopunca kullanıcı yolun ortasında kalır |
| Yönü yapay zekâ söyler | Seçilmedi: model konum ve harita bilmez, uydurabilir |
| **Yolu harita servisi çizer, bileklik izler** | Seçildi: hesap kesin, internet yalnız başta ve yeni yolda gerekir |

Yapay zekâ yalnız cümleden yer adını çıkarmaya yardım edebilir (§3).

## 2. Titreşimler

Yön iki yoldan birden söylenir: **yer** (hangi motor) ve **ritim**. Tek motorlu saatte yalnız ritim kalır.

| Ne | Motor | Ritim | Ne zaman |
|---|---|---|---|
| Hazırlan | dönülecek yan | yumuşak `— —` | dönüşe ≈25 m kala |
| **Sola dön** | **sol** | `. .` | dönüş yerinde |
| **Sağa dön** | **sağ** | `. —` | dönüş yerinde |
| Doğru yöndesin | ana | `.` | dönüşten sonra yeni yöne girince |
| Yoldan çıktın | ana | `— . .` | yeni yol istenirken |
| Konum zayıf | ana | yumuşak `— —`, ardından "Konumunu bulamadım." sözü | güvenilir konum yoksa; sürerse 3 dakikada bir |
| Vardın | ana | `. — .` | hedefin yakınında |

- Sol ve sağ yalnız **sağlam** konumda verilir. Konum zayıfsa bileklik susar ve bunu bildirir. "Hazırlan" ile "konum zayıf" aynı ritimdir, söz ayırır; **sessiz kipte söz yoktur, ikisi ayrılmaz.** Yeni bir ritim eklenmedi: yürürken sözsüz tanınacak sekiz titreşim var, sınır da sekiz (`TactonPerception.h`).
- Yürüyüş yönü yola uymuyorsa (başlangıçta, kaçırılan dönüşte) dönülecek yan en çok 8 saniyede bir yeniden titrer.
- **DUR her şeyi durdurur, yolu da.** "Yola devam et" aynı yere yeniden başlatır.
- Yol kendiliğinden de biter: 10 dakika güvenilir konum yoksa ("Konumunu bulamadım." der), pil çok azalınca (kalanı düşme uyarısı ve SOS'undur) ve saat şarja konunca.
- SOS, düşme sorusu ve alarm yolun önündedir: onlar sürerken yön titreşimi de yolun sözü de gelmez.
- Kamera çekerken motor çalışmaz; bekleyen dönüş titreşimi çekim bitince verilir.
- Sol ve sağ, el öne uzatılıp avuç yere bakarken sol ve sağdır: sol bilekte sol = serçe parmak yanı, sağ = başparmak yanı; sağ bilekte tersi. Motorlar bilek değişince yer değiştirmez: kamera iki bilekte de parmaklara baktığı için saatin aynı yanı hep soldur.
- **İkinci motor** (sağ yan) yazılımda hazırdır ve kapalıdır: `REHBER_POC_TWO_MOTORS=1`, yalnız modüllü saat, GPIO3. Kapalıyken bütün titreşimler tek motordan, yalnız ritimle gelir. Çizimi: [YON_TITRESIMI.md](../../hardware/v13-modullu/YON_TITRESIMI.md). Aynı anda yalnız bir motor çalışır. İki motorlu saatte yol başlarken önce sol, sonra sağ yan birer kez `.` titrer: sağı duymayan kişi kablonun koptuğunu böyle öğrenir, saat bunu anlayamaz.
- **Aynı anda tek kılavuz:** saat yol gösterirken telefon uygulamasının kendi sol/sağ/düz/varış komutları reddedilir (ACK sonucu 1).

## 3. Sunucu

Anahtar: `REHBER_NAV=1`. Kapalıyken saat "Yol tarifi bu sunucuda açık değil." der. `scripts/hardware/run_server.py` kendiliğinden açar.

### 3.1 Sözler ve eylemler

| Söz | Cevap |
|---|---|
| "Beni X'e götür", "X'e nasıl giderim", "X'e yol tarifi", "en yakın eczaneye götür" | `nav=start` |
| "Eve götür" | Kayıtlı evle `nav=start`; ev yoksa nasıl kaydedileceğini söyler |
| "Burayı ev olarak kaydet" / "Ev adresimi sil" | O anki konumu saklar / siler |
| "Yolu bitir", "yönlendirmeyi kapat" | `nav=stop` |
| "Yola devam et" | Son hedefle `nav=start` (3 saat içinde) |
| "Sıradaki dönüş ne", "ne kadar kaldı" | Eylem yok; yolu ve `loc`'u kullanıp söyler: "40 metre sonra sola." |
| "Vardım" (bileklik varınca kendisi yollar) | "X'e geldin. Kapı yakınında olmalı." |

- `X-Device-State` içinde `nav` anahtarı yoksa bileklik yol tarifi bilmiyordur: sunucu `nav=start` yollamaz, bunu söyler.
- Yer adı kesin kalıplarla çıkarılır; kalıp uymazsa yerel Gemma yalnız **adı** çıkarabilir. `nav` eylemi modele sunulmaz.

### 3.2 `POST /v1/nav/route`

Gövdesiz. Ortak başlıklar (TELEFONSUZ_AJAN.md §4) ve:

| Başlık | Değer |
|---|---|
| `X-Nav-Loc` | `enlem,boylam,doğruluk_m`; 6 ondalık, zorunlu |
| `X-Nav-Mode` | `new` (kullanıcı istedi) ya da `again` (yoldan çıktı; aynı hedef) |

Hedefi sunucu belirteç başına **yalnız RAM'de** tutar, en çok 3 saat.

**Cevap** `200`, `Content-Type: application/vnd.rehber.nav`. Gövde: yol paketi, hemen ardından konuşma MP3'ü. İkisi de boş olabilir.

| Başlık | Değer |
|---|---|
| `X-Nav-Status` | `ok` `no_dest` `not_found` `too_far` `no_route` `no_location` `unavailable` |
| `X-Nav-Route` | Yol paketinin baytı; `ok` değilse `0` |
| `X-Audio-Format` | MP3 varsa `mp3_16000_mono` |

`ok` dışında da konuşma gelir ("Bu adda bir yer bulamadım."). Harita servisi cevap vermezse 5xx değil `unavailable` döner. `again` cevabının sözü kısadır: "Yeni yol buldum." Hata: `400` (başlık bozuk), `401`, `503 {"error":"nav_disabled"}`.

`Accept: application/json` JSON döner: `{status, speech, name, distance_m, duration_s, points:[[lat,lon,kind],…]}`.

### 3.3 Yol paketi `RBN1`

Little-endian. Toplam `16 + 9 × N` bayt.

| Bayt | İçerik |
|---|---|
| 0–3 | ASCII `RBN1` |
| 4–5 | uint16 nokta sayısı N, 2–256 |
| 6–7 | 0 |
| 8–11 | uint32 toplam uzunluk, metre, 1–10000 |
| 12… | N × (int32 enlem 1e-7°, int32 boylam 1e-7°, uint8 tür) |
| son 4 | önceki baytların IEEE CRC32'si |

Tür: `0` yolun biçimi, `1` sola dön, `2` sağa dön, `4` varış, `5` geri dön. İlk nokta `0`, son nokta `4`; `4` yalnız sondadır. Komşu noktalar arası 1–2000 m.

Sunucu yolu göndermeden önce:
- 3 m payla sadeleştirir; 256 noktayı aşarsa payı büyütür. Dönüş noktaları hiç silinmez.
- Dönüşün yanını harita servisinin sözünden **ve** yolun kendi açısından hesaplar. İkisi çelişirse açı geçerlidir; açı 30°'den küçükse dönüş değildir.
- 12 metreden yakın iki dönüşü tek dönüşte birleştirir; toplam açı 30°'den küçükse ikisini de atar. Bilekteki konum bunları ayıramaz.
- 5 km'den uzun yolu (`too_far`) ve vapur isteyen yolu (`no_route`) vermez.

### 3.4 Harita servisleri

Hepsi ücretsiz, anahtarsız, OpenStreetMap verisi.

| İş | Önce | Olmazsa |
|---|---|---|
| Yer arama | Photon (`photon.komoot.io`), konuma yakın olan öne | Nominatim |
| Yaya yolu | Valhalla (`valhalla1.openstreetmap.de`) | OSRM yaya (`routing.openstreetmap.de/routed-foot`) |

- Adresler ortam değişkeniyle kendi sunucuna çevrilebilir.
- Servis başına saniyede en çok 1 istek; süre sınırı 6 saniye.
- **Bu servislere yalnız konum ve aranan yer gider.** Ad, belirteç, cihaz numarası gitmez. Konum ve yer adı günlüğe yazılmaz.

## 4. Bileklik

- Eylemler: `nav=start` (akış), `nav=stop` (hemen).
- `X-Device-State`: `nav=0` biliyor ama yol yok, `nav=1` yol gösteriyor.
- Yolu izleyen kod: [`WalkGuide.h`](../../firmware/poc/WalkGuide.h) (donanımsız sınanır). Akış: `PocRuntime.h`.
- Yol gösterirken konum alıcısı açık kalır; bileklik uyumaz.
- Yol istenirken basılan tuş beklemez: istek bırakılır, tuşun işi yapılır, yol sonra yeniden istenir. Kaybolan kişi harita cevabını beklemeden yardım isteyebilir.
- Yoldan çıkınca yeni yol alınamazsa eski yol kalır; nedeni yol boyunca bir kez söylenir.

### 4.1 Konum nereden gelir?

| Saat | Konum |
|---|---|
| v82 prototipi | Kendi GPS'i |
| v14 anakartı | Kendi alıcısı |
| **v13 modüllü saat** | **Telefonun konumu**, Bluetooth'tan (§5): saatte uydu alıcısı yok |

## 5. Telefondan konum (Bluetooth)

Saatte alıcı yoksa saat konumu telefondan ister. Telefon cepte kalır; ekranı açık olmak zorunda değildir.

- **Bluetooth yalnız yol gösterirken açılır.** Günlük kullanımda kapalıdır (bugün de öyle); saat yol başlayınca açar ve duyurur, yol bitince kapatır. Telefon, önceden eşleştiği saati kendiliğinden bulup bağlanmalıdır. 90 saniyede konum gelmezse saat "Konumunu bulamadım." der.

- **Olay 17 `LOCATION_WANTED`** (bileklik → telefon), sonuç baytı `1` iste, `0` bırak. İsterken 20 saniyede bir yinelenir. Telefon 60 saniye yineleme almazsa kendisi durur.
- **LOC karakteristiği** `b87a0004-1e75-4bd0-a6f5-2d7b739a1000`: yanıtlı yazım, şifreli bağ. Telefon istek sürerken saniyede bir yazar. Tam 18 bayt, little-endian:

| Bayt | İçerik |
|---|---|
| 0 | Sürüm `1` |
| 1 | bit0 hız geçerli, bit1 yön geçerli |
| 2–5 | int32 enlem 1e-7° |
| 6–9 | int32 boylam 1e-7° |
| 10–11 | uint16 doğruluk, desimetre |
| 12–13 | uint16 hız, cm/s |
| 14–15 | uint16 yön, 0,1°, 0–3599 |
| 16 | konumun yaşı, 0,1 s (255 = daha eski) |
| 17 | `0xA5 XOR önceki 17 bayt` |

- Telefon konumu yalnız saat isterken okur, saklamaz, başka yere yollamaz.
- Konum izni yoksa telefon hiçbir şey yazmaz; saat "Konumunu bulamadım." der.
- LOC yalnız konumu gerçekten isteyen saatte vardır (`REHBER_POC_PHONE_POS`, modüllü saat). Telefon onu bir kez görünce o saatin Bluetooth'u kapatmasını kopma saymaz ve saati sürekli bekler.
- Yaşı 3 saniyeyi geçen konumu saat kullanmaz.
- **Yolda yalnız önceden eşleşmiş telefon bağlanabilir** (modüllü saat): yabancının bağlantısı kesilir, eşleşmesi silinir. Hiç telefon eşleşmemişse ilk bağlanan kabul edilir. Telefonun kimliğini taklit eden biri yine geçebilir; ekransız eşleştirme bundan fazlasını sağlamaz.
- Yol bitince saat son konumu bellekten siler.

## 6. Sınırlar

- **Gerçek sokakta denenmedi.** Bilgisayarda benzetilmiş yürüyüşle ve gerçek harita servisiyle sınandı.
- Bilekte konum hatası onlarca metre olabilir. Titreşim "buralarda dön" demektir; köşeyi baston bulur.
- Engel, trafik, kazı ve kaldırım durumunu bilmez. Bastonun ve rehber köpeğin yerine geçmez.
- Harita eksik ya da yanlış olabilir. Hedef kapı değil, haritadaki noktadır.
- Bina içinde ve yer altında çalışmaz.
- Modüllü saatte "burayı ev olarak kaydet" yalnız yol sürerken çalışır: saatin kendi alıcısı yok, telefonun konumu yalnız yolda gelir. Evin adresi söylenerek de gidilir.
- Harita verisi © OpenStreetMap katkıda bulunanlar (ODbL). Kaynak bugün yalnız belgelerde yazar; uygulama dağıtılacaksa ekranda da gösterilmelidir.

## 7. İlk gerçek deneme

Bilgisayarda sınanamayan her şey burada. Sıra önemlidir; bir adım geçmezse sonrakine geçilmez. **Saati gören biri takar, yanında ikinci bir kişi yürür. Görme engelli biriyle deneme ancak [izin ve onam](../tubitak-2204a/etik/) tamamlanınca yapılır.**

| # | Nerede | Ne yapılır | Geçti sayılır |
|---|---|---|---|
| 1 | Masada, USB takılı | "Beni … götür" denir, seri günlük izlenir | `ble: start 1` görünür, saat yeniden başlamaz, `nav ble` satırında boş bellek kalır |
| 2 | Masada | Telefon cepte, ekranı kapalıyken 5 dakika beklenir | Konum gelmeye devam eder (`nav=1`, "Konumunu bulamadım." denmez) |
| 3 | Masada | Yol sürerken DUR'a, sonra READ + STOP'a basılır | DUR yolu bitirir; SOS sayımı hissedilir ve duyulur |
| 4 | Boş, trafiksiz alan | 100–200 m uzaktaki bir yere, en az bir sol ve bir sağ dönüşle gidilir | Her dönüşte doğru ritim ve yan gelir |
| 5 | Aynı alan | Bir dönüşte bilerek düz gidilir | 20–30 m içinde doğru yan yeniden titrer ya da `— . .` gelir |
| 6 | Sakin kaldırım | 500 m'lik bir yol, üç kez | Yanlış yandan titreşim **hiç** yok; kaçan dönüş yazılır |

Her denemede yazılır: tarih, yer, telefon, kaç dönüş, kaçında titreşim geldi, dönüşe kaç metre kala geldi, yanlış yan oldu mu. Yanlış yan bir kez bile çıkarsa deneme durur. Yol, harita servisinin çizdiğidir: kaldırımda olmayan ya da geçidi yanlış gösteren yerler de yazılır.
