# Deney veri şablonları

Bu klasörde [DENEY_PROTOKOLLERI.md](../DENEY_PROTOKOLLERI.md) içindeki deneylerin boş kayıt şablonları var. Deney dosyalarında yalnız başlık satırı bulunur. **Şu an hiçbir dosyada ölçüm yok.** Satırlar ölçüm yapıldıkça doldurulur.

> **Deney D ve E bu klasöre yazılmaz.** Kişi başına satır tuttukları için bu depoya girmezler. Boş şablon depo dışındaki şifreli klasöre kopyalanır, oraya yazılır ve analiz betiğine yolu verilir: `deney_analiz.py d <yol>/deney_d_pilot.csv --anket <yol>/deney_d_anket.csv`, `deney_analiz.py e <yol>/deney_e_takton.csv` ([kural](../etik/VERI_YONETIMI_VE_KVKK.md)). Depoya yalnız toplu sonuç konur.

Analiz: [scripts/tubitak/deney_analiz.py](../../../scripts/tubitak/deney_analiz.py) (yalnız Python standart kütüphanesi). Örnek: `python3 scripts/tubitak/deney_analiz.py a --punto docs/tubitak-2204a/veri/deney_a_punto.csv --out release/deney-a`. Betik boş şablonda "veri satırı yok" der ve durur.

| Dosya | Deney | Bir satır = | İnsan katılımcı |
|---|---|---|---|
| `deney_a_okumalar.csv` | A | bir fotoğraftaki bir kritik değerin bir okuma yolundaki sonucu | Yok |
| `deney_a_altin.csv` + `deney_a_altin_kilit.json` | A | bir ürünün bir kritik değerinin doğrusu; çekimden önce kilitlenir. **Henüz yok:** formlar doldurulunca `deney_a_hazirla.py altin --izlenen` oluşturur | Yok |
| `deney_a_punto.csv` | A (ek) | bir punto kartı satırının bir mesafede bir yoldaki okunuşu | Yok |
| `deney_b_tezgah.csv` | B | bir ölçümün bir tekrarı | Yok |
| `deney_c_kalibrasyon.csv` | C | bir FSR'nin bir bilinen yükteki okuması | Yok |
| `deney_c_basinc.csv` | C | bir ölçümde bir FSR'nin okuması | Yok |
| `deney_d_pilot.csv` | D | bir katılımcının bir koşulda bir nesne denemesi | **Var — yalnız izin + onam sonrası** |
| `deney_d_anket.csv` | D | bir katılımcının bir koşul sonundaki SUS ve NASA-TLX yanıtları | **Var — yalnız izin + onam sonrası** |
| `deney_e_takton.csv` | E | bir titreşim denemesi | **Var — yalnız izin + onam sonrası** |
| `ekip_beyani.csv` | — (ölçüm değil) | ekibin rapordaki bir beyanı; yalnız `cevap` sütunu doldurulur, isim yazılmaz ([kural](../OLCUM_YETISMEZSE.md#3-yalnız-ekibin-kapatabileceği-12-yer)) | Yok |

## Genel doldurma kuralları

1. **Uydurma yok.** Yalnız ölçülen değer yazılır. Ölçülmeyen hücre boş kalır. Boş yerine `0`, `NA` ya da tahmin yazılmaz.
2. **Önce kâğıt, sonra CSV.** Ölçüm anında kâğıt forma (ya da telefona) yazılır. Aynı gün CSV'ye geçirilir. Kâğıt formlar saklanır.
3. **Ondalık:** virgülle ayrılmış dosyada nokta kullanın (`4.3`). Türkçe Excel/LibreOffice dosyayı noktalı virgülle (`;`) kaydederse ondalık virgül (`4,3`) olur; betik ikisini de okur. Binlik ayırıcı kullanmayın (`1000`, `1.000` değil).
4. **0/1 sütunları:** `1` = evet, `0` = hayır.
5. **Tarih:** `YYYY-AA-GG` (ör. `2026-12-20`).
6. **`kim`:** rol kodu (`Ö1`, `Ö2`, `Ö3`, `D` = danışman). İsim yazılmaz.
7. **Düzeltme:** Yanlış girilen değer düzeltilir; eski değer, neden ve düzelten kişi `not` sütununa yazılır (`düzeltildi: eski=…; neden=…; Ö3`).
8. **Atılan ölçüm:** Ölçüm bozulursa (ör. FSR kablosu koptu) CSV'ye girmez, ama nedeniyle birlikte kâğıt forma ve proje günlüğüne yazılır. Raporda "N ölçüm şu nedenle atıldı" diye verilir. Sonuca bakarak ölçüm atılmaz.
9. **Hesap sütunu yok.** Oran, ortalama, kPa gibi türetilmiş değerleri betik hesaplar; elle yazılmaz.
10. **Excel ve LibreOffice uyarısı:** Program `03/2028`'i tarihe, `05.03.2028`'i `03/05/2028`'e çevirebilir. Dosyayı açarken bütün sütunları "Metin" seçin ve tek bir ayırıcı işaretleyin (virgül ile noktalı virgül birlikte seçilirse hücreler bölünür). `deney_a_okumalar.csv`, `deney_a_altin.csv` ve `fotolar.csv` tablo programında **kaydedilmez**: bunları betikler yazar, bakmak için kopyasını açın.
    - Okuma tablosu kaydedildiyse: yedeğini alın, asılda yalnız başlık satırını bırakın, `deney_a_calistir.py` komutunu yineleyin. Satırlar ham yanıtlardan yeniden yazılır; kör kopya yeniden alınır.
11. **Ham çıktılar:** Fotoğraflar ve sunucunun JSON yanıtları git'e konmaz (`release/` altında, git dışı) ve ikinci bir diske yedeklenir. CSV yalnız onların özetidir.

## Katılımcı kodu kuralı (Deney D, E ve görüşmeler)

Kural [etik/VERI_YONETIMI_VE_KVKK.md](../etik/VERI_YONETIMI_VE_KVKK.md) ile aynıdır; çelişki olursa o belge geçerlidir.

- Kod biçimi: harf + tire + iki haneli sıra, katılım sırasına göre verilir.
  - `G-01`, `G-02` … gören gönüllü (Deney D'de gözü bağlı; Deney E)
  - `E-01` … görme engelli birey (Deney D, Deney E, görüşmeler)
  - `U-01` … uzman (görüşme)
- Aynı kişi birden çok çalışmaya katılırsa aynı kodu kullanır; çalışma, dosyanın adından anlaşılır (`deney_d_…`, `deney_e_…`).
- Görme durumu grubu (`G` / `E`) sağlıkla ilgili bilgi sayılabilir; yalnız katılımcının ayrı onayı ve kendi beyanıyla yazılır.
- **Kod ↔ kişi listesi yalnız kâğıtta** tutulur, ayrı bir zarfta danışmanın kilitli dolabında durur. İmzalı onam formuna kod **yazılmaz.** Depoya, buluta, mesajlaşma uygulamasına ve yapay zekâ araçlarına girmez. Onam formunda yazan süre sonunda imha edilir.
- CSV'de ad, soyad, baş harf, doğum tarihi, okul, sınıf, telefon, fotoğraf, ses ya da video **yoktur**. Yaş grubu ve görme durumu gibi demografik bilgiler ayrı kâğıt formdadır; rapora yalnız toplu hâlde girer (ör. "12 katılımcı, 15–17 yaş").
- Katılımcı verisi içeren CSV'ler yapay zekâ sohbetlerine yapıştırılmaz. Analiz yerel bilgisayarda betikle yapılır.

## Sütun sözlüğü

### `deney_a_okumalar.csv`

Her fotoğraf × kritik değer için **üç satır** vardır (yol 1, 2, 3). Eşleştirme anahtarı `foto_id` + `deger_id`.

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `foto_id` | Fotoğraf kodu | `F001`–`F270` (Karar 1'de koşul azaltıldıysa daha az) |
| `urun_id` | Ürün kodu | `U01`–`U30` |
| `kategori` | Ürün türü | `ilac`, `gida`, `raf` (raf etiketi/fatura) |
| `deger_id` | Değer kodu: ürün + değer türü | ör. `U07-skt` |
| `deger_turu` | Kritik değer türü | `doz`, `skt`, `fiyat` |
| `altin_deger` | Altın standart değer (iki kişi bağımsız yazdı, uyuşmazlıkta üçüncü kişi karar verdi) | Biçim: doz `500 mg`, `0.5 mg`; SKT `03/2028` (gün varsa `15.03.2028`); fiyat `45.90` (TL yazılmaz) |
| `isik_hedef_lx` | Işık düzeyi (hedef) | `50`, `300`, `1000` |
| `isik_lx` | Çekimden hemen önce etiket yüzeyinde ölçülen ışık | lx (telefon uygulaması, yaklaşık) |
| `aci_derece` | Kamera ekseni ile etiket normali arasındaki açı | `0`, `20`, `40` |
| `mesafe_cm` | Mercekten etiket merkezine uzaklık | cm (`15`) |
| `yol` | Okuma yolu | `1` yalnız OCR, `2` yalnız model, `3` çift okuyucu |
| `okunan_deger` | O yolun bu değer için verdiği değer. Dozda yalnız güç (`500 mg`): sunucunun aynı alana yazdığı kullanım satırı ("Günde 2 kez 1 tablet") alınmaz ve ölçülmez | `altin_deger` ile aynı biçim; değer yoksa boş |
| `seslendirildi_mi` | Yol 1 ve 2: okuyucu bir değer verdi mi (tek okuyucu onu doğrudan söylerdi). Yol 3: değerin sayısı konuşma metninde geçiyor mu, rakamla ya da yazıyla ("Eylül iki bin yirmi sekiz") | 0/1 (Yol 3'te çekinceli söylense de `1`; "söylemiyorum" ise `0`) |
| `cekinceli` | Değer "gibi görünüyor ama doğrulayamadım", "emin değilim" ya da "iki okumada farklı çıktı" gibi bir çekinceyle mi söylendi | 0/1 |
| `dogru_mu` | `okunan_deger` altın değere eşit mi | 0/1; boş bırakılırsa betik değeri türüne göre karşılaştırır (`12.2027` = `12/2027`; gün yazmıyorsa ayın son günü) ve kaç satırda yaptığını yazar |
| `dogrulama_durumu` | Yalnız yol 3: sunucunun kararı | `verified`, `unconfirmed`, `conflict`, model değeri vermediyse `yok` |
| `cevrimdisi_denetim` | Yalnız yol 1, bilgi amaçlı: ürünün ikinci OCR okuması açık olsaydı Yol 1'in okuduğu bu değer söylenir miydi. Aynı kareyle ayrı bir sunucu örneğine sorulur. Yol 1'in tanımını değiştirmez | `agree` (söylenirdi), `differ` / `missing` (söylenmezdi); değer yoksa boş. Değer varken boşsa `not` nedenini söyler |
| `urunde_olmayan` | O yolun bu **fotoğrafta** söylediği, üründe hiç bulunmayan değer türleri (altın standart formunda "yok"). Aynı fotoğraf × yolun bütün satırlarında aynıdır; ana sonuçlara katılmaz, betik ayrıca sayar | `yok` ya da `skt=09.11.2026`; birden çoksa `\|` ile ayrılır |
| `tekrar_cek` | Yanıt yeniden çekim istedi mi. Yol 1'de yalnız OCR değer bulamadıysa `1` olabilir | 0/1 |
| `kadraj_ipucu` | Yalnız yol 1: `X-Aim` başlığı ya da JSON `aim` alanı | `ok`, `left`, `right`, `up`, `down`, `closer`, `farther` |
| `sure_s` | İsteğin gönderilmesinden yanıtın tamamının gelmesine kadar geçen süre (Yol 1'de denetim isteği hariç) | s (`deney_a_calistir.py` ölçer) |
| `sunucu_durumu` | Yol 2–3: `vlm_status`; hata olursa HTTP kodu. Yol 1'de OCR yazı bulamazsa `422` | metin |
| `model_kimligi` | Yol 2–3: yanıttaki `vlm_model` | metin |
| `yazilim_surumu` | Git kısa özeti (kaydedilmemiş değişiklik varsa `+değişik`) ve sunucu kodunun içerik özeti | ör. `7de769f+değişik ocr:0123456789ab` |
| `tarih`, `kim`, `not` | Genel. Yol 2–3'te değer model listesinde yokken konuşmada geçtiyse `not` "konuşmadan alındı" der | |

Yol başına `okunan_deger` nereden alınır:
- **Yol 1:** `/v1/ask` yanıtındaki `highlights` içinde o türün değeri (`dosage` / `expiry` / `price`), yani **tek** OCR okuması. Sunucunun bu örneğinde görsel dil modeli, karekod okuyucu ve ikinci OCR okuması kapalıdır (ikinci okuma açıkken sunucu, onaylamadığı değeri yanıttan siler). Değer varsa `seslendirildi_mi = 1`.
- **Yol 2:** `/v1/describe` (yerel Gemma) yanıtındaki `critical_values` dizisinde o türün `value` alanı. Tek okuyuculu sistem modelin söylediğini doğrudan seslendirirdi; bu yüzden değer varsa `seslendirildi_mi = 1`.
- **Yol 3:** Aynı `/v1/describe` yanıtı. `okunan_deger` yine `value`; `seslendirildi_mi` ise `speech` metnine bakılarak belirlenir.

`dogru_mu` kararını, `yol` sütunu gizlenmiş bir kopyada, okumayı çalıştırandan farklı bir ekip üyesi verir: `deney_a_hazirla.py kor-kopya`, ardından `kor-birlestir`. `okunan_deger` boşsa karar sorulmaz ve hücre boş kalır; değer söylenmemiş sayılır.

### `deney_a_altin.csv`

`urun_id`, `kategori`, `deger_id`, `deger_turu`, `altin_deger`: anlamları yukarıdaki tabloyla aynıdır. Okuma sonuçları görülmeden kilitlenir; kilit dosyası içeriğin özetini tutar. Üründe bulunan ama plana göre ölçülmeyen türler (ör. ilaç kutusundaki fiyat etiketi) kilit dosyasında `kapsam_disi` altındadır.

`deney_a_okumalar.csv` satırları altın değeri kopya olarak taşır. Okuma, kör kopya ve analiz betikleri bu kopyayı listeyle karşılaştırır; farklıysa durur ve ne yapılacağını yazar. Listeyi elle değiştirmeyin: `deney_a_hazirla.py altin --yeniden-kilitle "neden" --izlenen`.

### `deney_a_punto.csv`

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `kart_id` | Basılı punto kartı | `K1`–`K3` (her kartta farklı rastgele metin; [liste](../duzenek/punto_kartlari.csv)) |
| `mesafe_cm` | Mercek–kart uzaklığı | `10`, `15`, `20` |
| `punto` | Satırın punto boyu | `6`, `7`, `8`, `9`, `10`, `11`, `12`, `14`, `16` |
| `yol` | `1` OCR tam metin, `2` modelin `visible_text` alanı | |
| `isik_lx` | Ölçülen ışık | lx |
| `altin_metin` | Kartta basılı satır | ör. `2974 kiraz` |
| `okunan_metin` | Çıktıda o satıra karşılık gelen metin; bulunamazsa boş | |
| `tam_dogru` | Satır tam doğru mu (fazla boşluk ve büyük/küçük harf yok sayılır) | 0/1; boşsa betik karakter karşılaştırmasıyla karar verir |

### `deney_b_tezgah.csv`

Uzun biçim: her tekrar bir satır.

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `olcum_turu` | Ne ölçüldü | `kutle_cihaz`, `kutle_kasa`, `boyut_x`, `boyut_y`, `boyut_z`, `akim_bosta`, `akim_okuma_maks`, `okuma_basina_yuk`, `pil_suresi`, `sicaklik_alt_yuz`, `sicaklik_ust_yuz`, `sicaklik_kamera`, `ortam_sicakligi`, `tambur_acilma`, `tambur_sesi`, `gecikme_ilk_geri_bildirim`, `gecikme_cevap`, `fantom_cokme_<fantom>` (Deney C için fantom sertliği) |
| `kosul` | Koşul | ör. `usb`, `pil`, `t30` (30. dakika), `K1_300lx`, `K2_50lx`, `200g` |
| `tekrar_no` | Tekrar sırası | 1, 2, … |
| `deger` | Ölçülen değer | `birim` sütunundaki birimde |
| `birim` | Birim | `g`, `mm`, `mA`, `mAh`, `dk`, `C`, `s`, `dBA` |
| `arka_plan` | Yalnız ses: aynı yerde, cihaz susarken ölçülen düzey | dBA |
| `model_degeri` | Karşılaştırılacak CAD/hesap değeri (varsa) | aynı birim |
| `alet` | Kullanılan alet | ör. `terazi_0.1g`, `kumpas`, `usb_olcer`, `ir_termometre`, `telefon_ses` |
| `ortam_C` | Ortam sıcaklığı | °C |

Biçim örneği (`…` yerine ölçülen değer gelir; bunlar ölçüm değildir):

```
kutle_cihaz,tam_cihaz,1,…,g,,120,terazi_0.1g,,2026-12-27,Ö1,
boyut_x,tam_cihaz,1,…,mm,,81.6,kumpas,,2026-12-27,Ö1,
akim_bosta,usb_pil_dolu,1,…,mA,,,usb_olcer,,2026-12-27,Ö1,kamera kartı ve algılayıcılar; ses ve tambur beslenmiyor
sicaklik_alt_yuz,t30,1,…,C,,,ir_termometre,…,2026-12-27,Ö1,
gecikme_ilk_geri_bildirim,K1_300lx,1,…,s,,,video,,2026-12-27,Ö1,
gecikme_cevap,K1_300lx,1,…,s,,,video,,2026-12-27,Ö1,
```

Aynı ölçüm iki aletle yapıldıysa (ör. `video` ve `seri_gunluk_ttfa`) analiz iki aleti ayrı satırda verir, birbirine katmaz.

### `deney_c_kalibrasyon.csv`

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `fsr_id` | FSR kodu (her FSR'nin üstüne yazılır) | `FSR1`, `FSR2`, `FSR3` |
| `kutle_g` | Ağırlık + yük diski kütlesi (terazide tartılmış) | g |
| `okuma` | Yük konduktan 60 s sonra okuma | `okuma_birimi` cinsinden |
| `okuma_birimi` | `ohm` (multimetre), `kohm` ya da `adc` (bölücü + ADC) | |
| `tekrar_no` | Tekrar | 1–3 |

### `deney_c_basinc.csv`

Her ölçüm (`olcum_id`) için **üç satır** vardır (orta, sağ, sol FSR).

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `olcum_id` | Ölçüm kodu | `C001`… |
| `fantom` | Bilek fantomu | `F_P50`, `M_P50`, `M_P95` |
| `govde` | Maket | `v84` (bedene uygun 2. kuşak gövde), `duz_taban` |
| `beden` | v84 bedeni | `S`, `M`, `L`; düz tabanda boş |
| `govde_kutle_g` | Maketin tartılan kütlesi | g |
| `kayis` | Kayış koşulu | `rahat`, `siki` |
| `kayis_gerginlik_N` | Asılan ağırlıkla verilen gerginlik | N (`1.5`, `3.0`) |
| `tekrar_no` | Takıp çıkarma tekrarı | 1–5 |
| `fsr_konum` | FSR'nin yeri | `orta`, `sag`, `sol` (orta ± 15 mm) |
| `fsr_id` | Hangi FSR | `FSR1`–`FSR3` |
| `okuma` | Kayış gerildikten 60 s sonra okuma | `okuma_birimi` cinsinden |
| `okuma_birimi` | `ohm`, `kohm` ya da `adc` (kalibrasyonla aynı) | |
| `model_tepe_kPa` | Modelin aynı gövde/fantom/kayış için tepe basıncı | kPa; `mechanical/v84-hissedilmez/wear-comfort.json` → `designs` → `v84_<beden>` ya da `v83_normal` → `by_wrist` → `<fantom>` → `rahat`/`siki` → `p_peak_kPa` |

### `deney_d_pilot.csv` — İZİN VE ONAM OLMADAN DOLDURULMAZ

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `katilimci_kodu` | Katılımcı kodu | `G-01`…, `E-01`… |
| `grup` | `G` gözü bağlı gören, `E` görme engelli | |
| `sira` | Latin kare sırası | ör. `T-B0-B1` |
| `kosul` | `T` telefon, `B0` bileklik koçsuz, `B1` bileklik koçlu | |
| `nesne_seti` | Eşdeğer nesne seti | `S1`, `S2`, `S3` |
| `deneme_no` | Setteki eşdeğer nesne sırası | 1–6 |
| `nesne_id` | Nesne kodu | |
| `deger_turu` | İstenen bilgi | `doz`, `skt`, `fiyat` |
| `ilk_deneme_basari` | İlk çekimde doğru değer seslendi mi | 0/1 |
| `sure_s` | "Başla"dan doğru değerin seslenmesine kadar | s; süre dolduysa sınır değeri (`120`) |
| `deneme_sayisi` | Çekim (READ ya da telefon çekimi) sayısı | adet |
| `sonuc` | Son durum | `dogru`, `yanlis_duydu`, `sure_doldu`, `vazgecti` |
| `seslenen_deger` | Sistemin söylediği son değer | `altin_deger` biçiminde |

### `deney_d_anket.csv` — İZİN VE ONAM OLMADAN DOLDURULMAZ

Her katılımcı × koşul için bir satır. `sus_1`–`sus_10`: 1 (kesinlikle katılmıyorum) – 5 (kesinlikle katılıyorum), maddeler özgün sırasında. `tlx_*`: 0–100 (5'lik adımlarla); `tlx_performans` ölçeğinde 0 = çok başarılı, 100 = başarısız.

### `deney_e_takton.csv` — İZİN VE ONAM OLMADAN DOLDURULMAZ

| Sütun | Anlam | Birim / değerler |
|---|---|---|
| `katilimci_kodu` | | `G-01`…, `E-01`… |
| `durus` | | `oturarak`, `yururken` |
| `blok_sirasi` | Bu duruş katılımcının kaçıncı bloğuydu | 1, 2 |
| `deneme_no` | Blok içindeki sıra | 1–50 |
| `takton_gercek` | Çalınan takton | sözlükteki ad (ör. `sol`) |
| `takton_yanit` | Katılımcının söylediği; yanıt yoksa boş | aynı adlar |
| `tepki_s` | İsteğe bağlı tepki süresi | s |
