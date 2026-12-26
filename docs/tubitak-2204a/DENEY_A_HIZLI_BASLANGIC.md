# Deney A hızlı başlangıç

30 ürün, 270 fotoğraf, üç okuma yolu. Neyin neden ölçüldüğü [DENEY_PROTOKOLLERI.md](DENEY_PROTOKOLLERI.md) A bölümünde; burada yalnız komutlar var.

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

Kamera kartı dik durmalı ve oynamamalı. En hızlısı, içi doldurulmuş küçük bir karton kutuya paket lastiğiyle bağlayıp kutuyu masaya bantlamak. Yazıcı boşsa [basılabilir tutucu](../../mechanical/deney-a/README.md) da var (≈2 sa 36 dk).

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

Ö1 `altin_form_O1.csv`, Ö2 `altin_form_O2.csv` dosyasını **birbirini görmeden** doldurur. Biçim: `500 mg`, `03/2028` (gün varsa `15.03.2028`), `45.90`; üründe o değer yoksa `yok` (her ürün için üç satır da dolar). LibreOffice açarken sütun türünü **Metin** seçin, CSV olarak kaydedin.

```bash
$py scripts/tubitak/deney_a_hazirla.py altin
```

Uyuşmazlık varsa Ö3 ürüne bakıp `uyusmazlik.csv` içinde `karar`, `karar_veren`, `neden` sütunlarını doldurur; aynı komut yinelenir. `Kilitlendi` yazınca:

```bash
$py scripts/tubitak/deney_a_hazirla.py altin --izlenen
$py scripts/tubitak/deney_a_hazirla.py kura --tohum 2027
```

`cekim_listesi.html` yazdırılır. Zaman yetmeyecekse koşul **kuradan önce** azaltılır ve günlüğe yazılır: `--isik 50,300` (180 fotoğraf), `--isik 50,300 --aci 0,40` (120 fotoğraf).

## 3. Çekim

Köprü açıkken:

```bash
$py scripts/tubitak/deney_a_cek.py --goster
```

Her kare için: ekrandaki ürün ve açı kurulur → lüks yazılır → kare çekilir → fotoğrafa bakılır (yazı düz mü, kişisel bilgi var mı) → `e` kabul, `b` bulanık/kaymış, `k` kişisel bilgi var, `q` bırak. Işık ±%20 dışındaysa kare çekilmez. Bırakılınca aynı komut kaldığı kareden sürer. Tek kareyi yenilemek (yalnız okumadan önce): `--yeniden F012`.

Çekim bitince:

```bash
$py scripts/tubitak/deney_a_hazirla.py denetle
```

`Denetim temiz` yazmadan okumaya geçilmez.

## 4. Okuma

Köprü kapatılır (Ctrl+C). Terminal 1'de sunucu açılır, `HAZIR` yazınca açık bırakılır:

```bash
$py scripts/tubitak/deney_a_sunucu.py
```

Terminal 2:

```bash
$py scripts/tubitak/deney_a_calistir.py --kuru
$py scripts/tubitak/deney_a_calistir.py --kim Ö1
```

Satırlar gelir gelmez `veri/deney_a_okumalar.csv` dosyasına yazılır. Ctrl+C, elektrik kesintisi ya da sunucunun kapanması veri kaybettirmez: gerekirse sunucu yeniden açılır, **aynı komut** kaldığı yerden sürer. Okuma bitmeden CSV'yi tablo programında kaydetmeyin.

**Model çalışmıyorsa** yalnız yazı tanıma yolu (Yol 1) ölçülür. İki komuta da `--yollar 1` eklenir; Ollama gerekmez:

```bash
$py scripts/tubitak/deney_a_sunucu.py --yollar 1
$py scripts/tubitak/deney_a_calistir.py --kim Ö1 --yollar 1
```

Model sonradan çalışırsa sunucu `--yollar` olmadan yeniden açılır ve okuma komutu `--yollar` olmadan yinelenir; yalnız eksik yollar okunur.

## 5. Değerlendirme ve analiz

```bash
$py scripts/tubitak/deney_a_hazirla.py kor-kopya
```

Ö3 yalnız `release/deney-a/kor_degerlendirme.csv` dosyasını açar (sütun türü **Metin**). `okunan_deger` altın değerle aynıysa `dogru_mu` sütununa `1`, değilse `0` yazar. Yol ve model orada görünmez; asıl tabloya bakmaz. Bitince kararlar işlenir; asıl tablonun yedeği alınır, sorun varsa hiçbir şey yazılmaz:

```bash
$py scripts/tubitak/deney_a_hazirla.py kor-birlestir --kim Ö3
python3 scripts/tubitak/deney_analiz.py a --out release/deney-a/analiz
```

## 6. Punto kartı (30 Aralık; dokuz fotoğraf)

Kamera hangi uzaklıkta kaç puntoyu okuyor? Kartlar boş bir kutunun düz yüzüne bantlanır; ≈300 lx, 0°. Köprü açıkken:

```bash
$py scripts/tubitak/deney_a_punto.py cek --goster
```

Sırayla K1, K2, K3 kartı 10 cm'de, sonra 15 ve 20 cm'de çekilir. Merceğe dokunulmaz: tutucu, şablondaki 10 ve 20 cm çizgilerine taşınır. 10 ve 20 cm'de bulanıklık beklenir, ölçülen şey de budur; kare yalnız kaymışsa ya da kart kadraja sığmamışsa yeniden çekilir. Köprü kapatılıp okuma sunucusu açılınca (4. adımdaki gibi):

```bash
$py scripts/tubitak/deney_a_punto.py oku --kim Ö1
python3 scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a/analiz
```

`oku` 162 satırı bir seferde yazar; tablo doluysa üzerine yazmaz. Fotoğrafta başka kart varsa durur ve hangisi olduğunu söyler.

## Önce 2 ürünle prova

Deneye girmeyen iki ürünle bütün zincir denenir. 2.–4. ve 6. adımlardaki `deney_a_…` komutlarının hepsine `--klasor release/deney-a-prova` ekleyin (`--izlenen` kullanılmaz); satırlar asıl tabloya **yazılmaz**. Formlarda yalnız iki ürünün satırları bırakılır, ötekiler silinir. Analiz: `python3 scripts/tubitak/deney_analiz.py a release/deney-a-prova/okumalar.csv`.

## Sık hatalar

| Ekranda | Yapılacak |
|---|---|
| `Köprüye ulaşılamadı` | Terminal 1'de köprü komutunu çalıştırın. |
| `kart bulunamadı` / `kamera kartı bağlı değil` / `Kamera kare göndermedi` | USB kablosunu çıkarıp takın. |
| `Flaş kapatılamadı` / `flaş yandı` | Köprüyü kapatıp `--flash off` ile yeniden açın. |
| `Ollama yanıt vermiyor` | Ayrı terminalde `ollama serve`. Hiç çalışmıyorsa `--yollar 1` (4. adım). |
| `model yanıt vermiyor` | Ekran kartını kullanan başka programı (köprü, oyun, tarayıcı videosu) kapatıp yineleyin. |
| `services/ocr, sunucu açıldıktan sonra değişmiş`, `başka sunucu sürümünden` | Kodu eski hâline döndürün. Bilerek devam edilecekse nedeni günlüğe yazılır ve `--surum-degisti` eklenir. |
| `Altın değer okumadan sonra değişmiş` | `altin --yeniden-kilitle "neden" --izlenen`, sonra okuma komutu; kör kopya yeniden alınır. |
| `DURDU: …` | Yazılan nedeni giderin, aynı komutu yeniden çalıştırın. |

## Neye dayanıyor

- Zincir 21–22 Aralık 2026'da 8 **sentetik** kareyle uçtan uca denendi (gerçek köprü kodu, sahte kamera kartı; gerçek Tesseract ve Gemma). Gerçek ürün ve kamerayla henüz denenmedi.
- Netlik kararındaki "karelerin en az %80'i" ve çekimdeki bulanıklık uyarısı **varsayımdır**. Kenar yayılması sınırı (büyük harf yüksekliğinin 0,2 katı) sentetik etikette ölçüldü: `deney_a_netlik.py --olc`.
