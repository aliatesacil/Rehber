# Deney A hızlı başlangıç

30 ürün, 270 fotoğraf, üç okuma yolu. Neyin neden ölçüldüğü [DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md) A bölümünde; burada yalnız komutlar var. Ocağa yetişmek için öneri **120 fotoğraf** (2. adım); kararı ekip kuradan önce günlüğe yazar.

**Sıra:** 0 → düzenek → 1 → 2 ürünle prova ([aşağıda](#önce-2-ürünle-prova)) → 2 → 3 → 4 → 5 → 6. Roller: Ö1 donanım, Ö2 yazılım, Ö3 kayıt.

**Kurallar:** Dizüstü prizde olsun. Deney bitene kadar `services/ocr` klasörüne dokunulmaz; değişirse okuma bilerek durur. Fotoğraflar bu bilgisayardan çıkmaz. Her şey `release/deney-a/` altındadır ve git'e girmez: her oturumun sonunda ikinci bir diske kopyalayın.

Bütün komutlar depo klasöründe çalışır. Önce kısaltma (her yeni terminalde bir kez):

```bash
cd ~/Desktop/tübitak
py=.tools/placement-python/bin/python
```

## 0. Ortam denetimi

```bash
$py scripts/tubitak/deney_a_sunucu.py --denetle
```

Dört satır da `[tamam]` olmalı. `SORUN` varsa yanında ne yapılacağı yazar.

## Masa düzeneği

İki sayfayı **%100 ölçekte** basın ("sayfaya sığdır" kapalı) ve üstlerindeki 100 mm çizgisini cetvelle ölçün:

- [masa_sablonu.pdf](duzenek/masa_sablonu.pdf): masaya bantlanır. Merceğin duracağı 15 cm çizgisi ve ürünün ön yüzünün dayanacağı 0°, 20°, 40° çizgileri gerçek boydadır; döner tabla ve açıölçer gerekmez.
- [punto_kartlari.pdf](duzenek/punto_kartlari.pdf): N kartı mercek ayarı içindir (1. adım), K1–K3 punto ölçümü içindir (6. adım).

Kart prototipin içindeyse ya da üstünde başka yazılım varsa önce masa yazılımı yüklenir: [protokol B.4, "Kart tek ise"](DENEY_PROTOKOLLERI.md#b4-prosedür). Kamera kartı dik durmalı ve oynamamalı. En hızlısı, içi doldurulmuş küçük bir karton kutuya paket lastiğiyle bağlayıp kutuyu masaya bantlamak. Yazıcı boşsa [basılabilir tutucu](../../mechanical/deney-a/README.md) da var (≈2 sa 36 dk).

**Kareyi yalnız boş kâğıt doldurmasın.** Kutunun kenarı ya da gri fon her karede görünsün. Sunucunun kontrast ayarı, kareyi dolduran düz beyaz kâğıtta küçük yazıyı silebiliyor (27 Aralık, yapay görüntüde görüldü). Bu yüzden N ve K kartları kesilip kutuya ya da gri fona bantlanır; fatura ve raf etiketinin çevresinde de fon bırakılır.

## 1. Lens netliği — deneyin ilk işi

Terminal 1'de köprü açılır ve açık kalır. **Tarayıcı sayfası kapalı kalsın:** sayfa okuma cevabını gösterir, çekimde sonuç görülmemelidir.

```bash
$py scripts/hardware/usb_read_bridge.py --flash off --no-voice --stt off --memory-file ''
```

Terminal 2'de, **N kartı** 15 cm'de, 0°, ≈300 lx. **Yazı karede düz dursun:** OCR yan ya da ters yazıyı okumaz; gerekirse kartı döndürün ve hep öyle bırakın.

```bash
$py scripts/tubitak/deney_a_cek.py --netlik 5
```

Sonra N kartının 8 ve 10 puntoluk satırları okunabiliyor mu diye bakılır (`<tarih>` yerine komutun yazdığı klasör):

```bash
$py scripts/tubitak/deney_a_netlik.py release/deney-a/netlik/<tarih>/*.jpg --metin "3862 kumaş" --metin "7135 orman" --kaydet
```

- **DEVAM:** mercek işaretlenir, bir daha dokunulmaz.
- **LENSİ AYARLA:** mercek küçük adımla çevrilir, iki komut yinelenir. Kenar yayılması küçülüyorsa yön doğrudur. **DEVAM çıkmadan çekime geçilmez.**

## 2. Altın standart ve kura

```bash
$py scripts/tubitak/deney_a_hazirla.py altin --bos-form
```

Ö1 `altin_form_O1.csv`, Ö2 `altin_form_O2.csv` dosyasını **birbirini görmeden** doldurur. Biçim: `500 mg`, `03/2028` (gün varsa `15.03.2028`), `45.90`; üründe o değer yoksa `yok` (her ürün için üç satır da dolar). LibreOffice ya da Excel açarken sütun türünü **Metin**, ayırıcıyı tek seçin; CSV olarak kaydedin. Tarihi noktayla yazın: program `05.03.2028`'i `03/05/2028` yaparsa betik durur ve sorar. `45.90`'ın `45,9` görünmesi zararsızdır.

```bash
$py scripts/tubitak/deney_a_hazirla.py altin
```

Uyuşmazlık varsa Ö3 ürüne bakıp `uyusmazlik.csv` içinde `karar`, `karar_veren`, `neden` sütunlarını doldurur; aynı komut yinelenir. `Kilitlendi` yazınca:

```bash
$py scripts/tubitak/deney_a_hazirla.py altin --izlenen
$py scripts/tubitak/deney_a_hazirla.py kura --tohum 2027 --isik 50,300 --aci 0,40
```

Bu satır **120 fotoğraf** çeker (2 ışık × 2 açı × 30 ürün). 180 için `--aci 0,40` silinir, 270 için ikisi de silinir. Karar **kuradan önce** günlüğe yazılır; kura bir kez çekilir, araç ikincisine izin vermez. `cekim_listesi.html` yazdırılır.

## 3. Çekim

Köprü açıkken:

```bash
$py scripts/tubitak/deney_a_cek.py --goster
```

Her kare için: ekrandaki ürün ve açı kurulur → lüks yazılır → kare çekilir → fotoğrafa bakılır (**doğru ürün mü**, yazı düz mü, kutunun kenarı ya da fon görünüyor mu, kişisel bilgi var mı) → `e` kabul, `b` bulanık/kaymış, `k` kişisel bilgi var, `q` bırak. Işık ±%20 dışındaysa kare çekilmez. Bırakılınca, kablo çıkınca ya da bilgisayar kapanınca aynı komut kaldığı kareden sürer; onaylanmamış son kare yeniden çekilir. Tek kareyi yenilemek (yalnız okumadan önce): `--yeniden F012`.

**Yanlış ürünü araç yakalayamaz.** Ürünü değiştirmeyi unutursanız bunu yalnız siz görürsünüz; ekrandaki ürün kodunu (ör. `U08`) kutudaki etiketle her karede karşılaştırın.

Çekim bitince:

```bash
$py scripts/tubitak/deney_a_hazirla.py denetle
```

`Denetim temiz` yazmadan okumaya geçilmez. Şimdi `release/deney-a` klasörünü ikinci diske kopyalayın.

## 4. Okuma

Köprü kapatılır (Ctrl+C). Terminal 1'de sunucu açılır, `HAZIR` yazınca açık bırakılır:

```bash
$py scripts/tubitak/deney_a_sunucu.py
```

Terminal 2:

```bash
$py scripts/tubitak/deney_a_calistir.py --kuru
$py scripts/tubitak/deney_a_calistir.py --kim Ö2
```

Satırlar gelir gelmez `veri/deney_a_okumalar.csv` dosyasına yazılır. Ctrl+C, elektrik kesintisi ya da sunucunun kapanması veri kaybettirmez: gerekirse sunucu yeniden açılır, **aynı komut** kaldığı yerden sürer. Okuma bitmeden CSV'yi tablo programında kaydetmeyin.

**Model çalışmıyorsa** yalnız yazı tanıma yolu (Yol 1) ölçülür. İki komuta da `--yollar 1` eklenir; Ollama gerekmez:

```bash
$py scripts/tubitak/deney_a_sunucu.py --yollar 1
$py scripts/tubitak/deney_a_calistir.py --kim Ö2 --yollar 1
```

Model sonradan çalışırsa sunucu `--yollar` olmadan yeniden açılır ve okuma komutu `--yollar` olmadan yinelenir; yalnız eksik yollar okunur. Modelin çalışmayacağına kesin karar verdiyseniz 5. adımdaki `kor-kopya` ve `kor-birlestir` komutlarına da `--yollar 1` eklenir. Emin değilseniz kör değerlendirmeye başlamayın.

## 5. Değerlendirme ve analiz

```bash
$py scripts/tubitak/deney_a_hazirla.py kor-kopya
```

Ö3 yalnız `release/deney-a/kor_degerlendirme.csv` dosyasını açar (sütun türü **Metin**). `okunan_deger` altın değerle aynıysa `dogru_mu` sütununa `1`, değilse `0` yazar. Değerler `[03/2028]` gibi köşeli ayraç içindedir (program tarihe çevirmesin diye); ayraçlara dokunulmaz. Yarım kalırsa dosya kaydedilir, sonra sürer; hepsi dolmadan birleştirme yapılmaz. Yol ve model orada görünmez; asıl tabloya bakmaz. Bitince kararlar işlenir; asıl tablonun yedeği alınır, sorun varsa hiçbir şey yazılmaz:

```bash
$py scripts/tubitak/deney_a_hazirla.py kor-birlestir --kim Ö3
.tools/report-python/bin/python scripts/tubitak/deney_analiz.py a --out release/deney-a/analiz
```

Analiz bu Python ile çalışır; `python3` de aynı tabloları yazar ama ısı haritasını (`deney_a_isi_yanlis.png`) çizmez.

## 6. Punto kartı (dokuz fotoğraf)

Kamera hangi uzaklıkta kaç puntoyu okuyor? Kartlar kesilip boş bir kutunun düz yüzüne bantlanır; çevrelerinde kutu ya da gri fon görünür; ≈300 lx, 0°. Köprü açıkken:

```bash
$py scripts/tubitak/deney_a_punto.py cek --goster
```

Sırayla K1, K2, K3 kartı 10 cm'de, sonra 15 ve 20 cm'de çekilir. Merceğe dokunulmaz: tutucu, şablondaki 10 ve 20 cm çizgilerine taşınır. 10 ve 20 cm'de bulanıklık beklenir, ölçülen şey de budur; kare yalnız kaymışsa ya da kart kadraja sığmamışsa yeniden çekilir. Köprü kapatılıp okuma sunucusu açılınca (4. adımdaki gibi):

```bash
$py scripts/tubitak/deney_a_punto.py oku --kim Ö2
.tools/report-python/bin/python scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a/analiz
```

`oku` 162 satırı bir seferde yazar; tablo doluysa üzerine yazmaz. Fotoğrafta başka kart varsa durur ve hangisi olduğunu söyler.

## Önce 2 ürünle prova

Deneye girmeyen iki ürünle bütün zincir denenir. 2.–4. ve 6. adımlardaki `deney_a_…` komutlarının hepsine `--klasor release/deney-a-prova` ekleyin (`--izlenen` kullanılmaz); satırlar asıl tabloya **yazılmaz**. Formlarda yalnız iki ürünün satırları bırakılır, ötekiler silinir. Provada şuna da bakın: her karede kutunun kenarı ya da gri fon görünüyor mu, ve 1 fotoğraf kaç saniye sürüyor (gün planı buna göre yapılır). Analiz: `python3 scripts/tubitak/deney_analiz.py a release/deney-a-prova/okumalar.csv`.

**Provada 5 dakikalık ek deneme (deneyin parçası değil, sonucu rapora girmez).** Kenarda kesilen ve parmakla kapanan sayı kuralı bugüne dek yalnız çizilmiş etikette denendi. Prova ürünlerinden birinin 10 karesi yeter: 4 tam, 4'ünde fiyat ya da tarih karenin kenarında kesik, 2'sinde ilk rakamın üstünde parmak. Kareleri `release/deney-a-prova/kenar/` klasörüne koyun:

```bash
$py scripts/tests/compare_edge_rule.py release/deney-a-prova/kenar/*.jpg
```

Tam karelerde `aynı`, kesik ve parmaklı karelerde `kurallı` satırında sayının söylenmemesi beklenir. Tam bir kare `FARKLI` çıkarsa ya da kesik karede yanlış sayı söylenirse kural, Deney A'nın ilk fotoğrafından **önce** düzeltilir; sonra `services/ocr` değişmez.

## Sık hatalar

| Ekranda | Yapılacak |
|---|---|
| `Köprüye ulaşılamadı` | Terminal 1'de köprü komutunu çalıştırın. |
| `kart bulunamadı` / `kamera kartı bağlı değil` / `Kamera kare göndermedi` | USB kablosunu çıkarıp takın. |
| `Flaş kapatılamadı` / `flaş yandı` | Köprüyü kapatıp `--flash off` ile yeniden açın. |
| `Ollama yanıt vermiyor` | Ayrı terminalde `ollama serve`. Hiç çalışmıyorsa `--yollar 1` (4. adım). |
| `model yanıt vermiyor` | Ekran kartını kullanan başka programı (köprü, oyun, tarayıcı videosu) kapatıp yineleyin. |
| `services/ocr, sunucu açıldıktan sonra değişmiş`, `başka sunucu sürümünden` | `services/ocr` içindeki her `.py` dosyası sayılır (konuşma dosyaları da). Kodu eski hâline döndürün; başka klasörde git kaydı yapmak okumayı durdurmaz. Bilerek devam edilecekse nedeni günlüğe yazılır ve `--surum-degisti` eklenir. |
| `Altın değer okumadan sonra değişmiş` | `altin --yeniden-kilitle "neden" --izlenen`, sonra okuma komutu; kör kopya yeniden alınır. Değeri siz değiştirmediyseniz okuma tablosu Excel/LibreOffice'te kaydedilmiştir: alt satır. |
| Okuma tablosu tablo programında kaydedilmiş ya da `dogru_mu` zaten dolu | `veri/deney_a_okumalar.csv` dosyasını yedekleyin, asılda yalnız başlık satırını bırakın, okuma komutunu yineleyin. Satırlar ham yanıtlardan yeniden yazılır, model yeniden çalışmaz. Sonra kör kopya. |
| `… kare hiç çekilmemiş` | Çekimi bitirin. Takvim yetmiyorsa (31 Aralık akşamı son gün) okuma komutuna `--eksik-cekim` eklenir: yalnız çekilenler okunur, sonra çekime dönülmez, eksik sayısı günlüğe ve rapora yazılır. |
| `birebir aynı dosya` | İki numara aynı kareyi taşıyor: `deney_a_cek.py --goster --yeniden F012`. |
| `dosyaya yazılamadı … No space left` | Yer açın, aynı komutu yineleyin; yarım satır yazılmaz. |
| `DURDU: …` | Yazılan nedeni giderin, aynı komutu yeniden çalıştırın. |

## Neye dayanıyor

- Zincir 21–22 Aralık 2026'da 8 **sentetik** kareyle uçtan uca denendi (gerçek köprü kodu, sahte kamera kartı; gerçek Tesseract ve Gemma).
- 27 Aralık'ta 120 fotoğraflık yol, bu sayfadaki komutlarla ve 120 **sentetik** kareyle baştan sona yürütüldü (sahte kamera kartı, gerçek Tesseract, sahte model). Kablo çekme, `kill -9`, sunucunun çökmesi, dolu disk ve LibreOffice'te kaydetme denendi. Analizin oran, aralık ve McNemar değerleri ayrı bir kodla yeniden hesaplandı, aynı çıktı. **Gerçek ürün ve kamerayla henüz denenmedi.**
- Netlik kararındaki "karelerin en az %80'i" ve çekimdeki bulanıklık uyarısı **varsayımdır**. Kenar yayılması sınırı (büyük harf yüksekliğinin 0,2 katı) sentetik etikette ölçüldü: `deney_a_netlik.py --olc`.
