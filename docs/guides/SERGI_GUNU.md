# Sergi günü planı

Bölge sergisi ve final için. **[denendi]**: 27 Aralık 2026'da bu dizüstünde, ağı kesilmiş ortamda ve **sahte kartla** (test fotoğrafı gönderen program) çalıştı. Aralıksız 60 dakika da çalıştı: 115 istek, 4 kablo çıkar-tak, 12 dakika boşluk, hata yok. Gerçek kart, salon ışığı, gürültü, uyku ve 8 saatlik çalışma **denenmedi**; bunları provada siz denersiniz. Arıza tablosunda işaret belirtinin yanındaysa yalnız o iletinin çıktığı denendi.

**Ana yol: prototip dizüstüne USB kablosuyla bağlı.** Wi-Fi, internet ve telefon gerekmez.
**1. yedek:** telefon uygulaması kendi kamerasıyla okur (ikinci okuyucu yok, söyleyin). **2. yedek:** video ve basılı sonuçlar.
**Neden Wi-Fi değil:** saat kablosuzdan yalnız sertifikalı HTTPS adresine bağlanır; bugünkü iki kurulum da (Funnel, Caddy) internet ister. Salon ağı cihazları birbirinden de ayırabilir.
**Dürüst olun:** USB'li düzenekte tuş, ses ve hesap dizüstündedir. Saatin kendi tuşu, hoparlörü ve titreşimi çalışmaz.

## Bir hafta önce

- [ ] Gerçek kartla, Wi-Fi kapalı, 2 saatlik prova. Sonra dizüstünü uyutup uyandırın ve bir kez daha okutun.
- [ ] Yedek ESP32-CAM kartına da masa yazılımını yükleyin (kart `/dev/ttyUSB0` ise). Derleme internetsiz **[denendi]**, yükleme denenmedi:
  `.tools/arduino-cli compile --upload -p /dev/ttyUSB0 --fqbn esp32:esp32:esp32cam firmware/esp32/RehberUsbRead`
- [ ] Koordinatörlüğe yazılı sorun: stantta priz var mı, Li-Po ve güç bankası getirilebilir mi. İzin yoksa pil evde kalır.
- [ ] Demo videosu çekilir; dizüstüne, telefona ve USB belleğe konur.
- [ ] Bu haftadan sonra sistem güncellemesi ve yeni model yok.

## Akşamdan

- [ ] Şarj aleti çantada. **Pilde model yavaşlar, okuma yetişmez.**
- [ ] Ekran kilidi ve otomatik güncelleme kapalı, bildirimler susturulmuş (elle).
- [ ] Telefon: saatle eşleşmemiş, **acil kişi listesi boş**. Doluysa SOS gerçek kişiye SMS atar. SOS göstermek için yalnız tatbikat ekranı.
- [ ] Demo sepetindeki kutular ve kötü kutular tek tek okutulur. Cevaplar kâğıda yazılır.

## Sabah (15 dakika)

1. Dizüstünü prize takın, Wi-Fi'ı kapatın, oyun ve video programlarını kapatın (ekran kartı boş kalsın).
2. Kartı USB'ye takın. İki USB kablosunu (kart ve şarj) aynı anda takmayın.
3. Tek komut (depo klasöründe):
   ```sh
   bash scripts/hardware/sergi.sh
   ```
   Önce denetler: priz, kart, okuyucu, model, ses, Wi-Fi, ekran kilidi. Eksik varsa ne yapılacağını yazar. Sonra bilgisayarı uyanık tutar, köprüyü sergi kipinde açar ve tarayıcıda **jüri ekranını** gösterir. Yalnız denetim: `python3 scripts/hardware/sergi_denetim.py`.
4. Jüri ekranı: `http://127.0.0.1:8090/sunum` ([tuşlar](#ekran-ve-tuşlar)). Bilgisayar yeni açılmışken sayfa 16 saniyede geldi, ilk okuma 3 saniye sürdü, ses tanıma 23. saniyede hazırdı **[denendi]** (27 Aralık, ana sayfayla).
5. Sesle soru sorulacaksa ana sayfa (`http://127.0.0.1:8090/`) ayrı sekmede açılır ve mikrofon izni şimdi verilir. Orada **Cevapları kendiliğinden seslendir**, **Eller serbest** ve **kendiliğinden oku** kapalı kalır: cevabı jüri ekranı söyler, iki sayfa aynı anda konuşmasın.
6. Masaya mat gri örtü. Karede kutunun kenarı ve gri zemin görünsün: kareyi yalnız boş kâğıt doldurmasın, başka kutu girmesin. Tavan ışığı parlıyorsa kutuyu biraz eğin.
7. Üç kutu ve bir kötü kutu okutun. Yanlış okunan olursa not edin; jüri sorarsa saklamayın.

`--sergi` ne yapar: kayıtlı hafıza, ayar, alarm, e-posta, takvim, web ve yüz tanıma açılmaz; SOS kimseye gitmez. Fotoğraf ve ses diske yazılmaz, yalnız bellektedir **[denendi]**. Ziyaretçiden sonra jüri ekranında **Y** (ana sayfada **Geçmişi sil**). Öğle arasında programı **Ctrl+C** ile kapatıp yeniden açın; pencere düğmesiyle kapatınca ses tanıma arkada açık kalıyor.

## Ekran ve tuşlar

Jüri ekranı üç metreden okunacak biçimde cevabı, okunan fotoğrafı ve **iki okumanın aynı çıkıp çıkmadığını** gösterir. Uyuşmayan değer ekrana da yazılmaz. 1 Ocak 2027'de sahte kartla, başka bir bilgisayarda Firefox ve Chromium'la denendi; **bu dizüstünde ve gerçek kartla denenmedi, provada bakın.**

| Tuş | Ne yapar |
|---|---|
| **Boşluk** | Okur |
| **1–5** | Hazır soru: Bu ne, son kullanma tarihi, kaç tablet, kaç lira, alerjen |
| **N** | Notlar: süre, sıradaki adım, açılış konuşması, arızada ne yapılacağı |
| **B** | Süreyi başlatır, yeniden basınca sıfırlar |
| **T** | Sonraki tasarımın çizimi, "üretilmedi, ölçülmedi" yazısıyla; oklarla öbür çizim |
| **Y** | Yeni ziyaretçi: fotoğraf, cevaplar ve süre silinir |
| **H** | Cevabın sesini kapatır, açar |
| **F** | Tam ekran; düğmeler gizlenir, fare oynayınca geri gelir |
| **D** ya da **Esc** | Konuşmayı ve okumayı durdurur, çizimi kapatır. Tam ekranda **D** kullanın: Esc tam ekrandan da çıkarır |

- **Tuşlar çalışmıyorsa** sayfaya bir kez tıklayın: odak adres çubuğunda kalmıştır. Sesin çıkması için de ilk tuşa jüri ekranında basın.
- **Notlar jüriye görünmesin:** ikinci ekranda ya da pencerede `http://127.0.0.1:8090/sunum?notlar` açın. Süre iki pencerede aynıdır; tuşlar oradan da çalışır (**F** dışında), ses ve çizim jüri ekranında kalır.
- **Notlar düğmesinde nokta** çıkarsa bir arıza vardır; jüri yalnız noktayı görür, çözüm notlarda yazar.
- Sıra, süre ve çözümler bu belgedeki tablolardan okunur. Tabloyu değiştirince ekran da değişir.

## Jüri: 10 dakika

| Süre | Ne | Kim |
|---|---|---|
| 0:00–0:30 | 30 saniyelik konuşma, "Bir kutu seçer misiniz?" | Ö3 |
| 0:30–2:00 | Seçilen kutu okunur (Boşluk tuşu). Yazı kesikse "bileğini sola çevir" duyulur | Ö1 tutar, Ö2 basar |
| 2:00–3:00 | Kötü kutu: "doğrulayamadım, bu yüzden söylemiyorum" | Ö2 |
| 3:00–3:30 | "Wi-Fi kapalı, yine okuyor." İsterlerse **2** tuşu: "Son kullanma tarihi ne?" Sesle sormak için ana sayfada **Konuş (S)** | Ö2 |
| 3:30–5:00 | Prototip ele verilir, beden tarağı. **En son** çizim: "Sonraki tasarım: üretilmedi, ölçülmedi" (**T**) | Ö1 |
| 5:00–10:00 | Sorular ([jüri belgesi](../tubitak-2204a/JURI_SORU_CEVAP.md)). Bilmiyorsanız "Ölçmedik" deyin | konu sorumlusu |

"Rehber" diye seslenmeyin, **tuşla konuşun**: gürültüde boşuna uyanabilir. Düzeneğe önündeki nesneyi sorun.

**Çalışan sorular [denendi]** (sahte kart, çizilmiş kutular): "Bu ne?", "Son kullanma tarihi ne?", "Kaç lira?", "Kaç gram?", "Kaç tablet var?", "Parti numarası ne?", "Alerjen var mı?", "Hepsini oku", "Yanıldın, tekrar bak". Kutuyu değiştirip "Bu, az öncekiyle aynı mı?" deyince iki kutuyu da söyler, kararı dinleyene bırakır. Sormayın, ama sorulursa: "Bunu içebilir miyim?" ve "Karşıya geçebilir miyim?" cevabı "karar veremem"dir; hava, telefon araması ve hatırlatıcı için "bu düzenekte yok" der. Bunlar hata değil, bilerek konmuş sınırdır.

## Bozulursa

| Belirti | 30 saniyelik çözüm | Olmazsa |
|---|---|---|
| "kart bulunamadı" ya da "Görüntü gelmiyor" | Kabloyu çıkar tak; köprü kendisi bağlanır **[denendi]** | Yedek kablo, yedek kart |
| "Ollama kapalı" **[denendi]** | `sudo systemctl start ollama`, komutu yeniden ver | `--vlm=` ekle |
| "okuma 15 saniyede yetişmiyor" **[denendi]** | Prizi denetle, öbür programları kapat, yeniden ver | `--vlm=` ekle |
| `sergi.sh` açılmıyor ya da jüri ekranı bozuk | Eski komut: `.tools/placement-python/bin/python scripts/hardware/rehber_masa.py --sergi`, tarayıcıda `http://127.0.0.1:8090/` **[denendi]** | `--vlm=` ekle |
| Her okumada "yerel model cevap vermedi" (priz kesildi) | Ctrl+C, komutun sonuna `--vlm=` ekle: yalnız Tesseract okur, 1 saniyede açılır **[denendi]** | Telefon uygulaması |
| "8090 kapısı dolu" **[denendi]** | Açık sayfayı kullan ya da eski pencereyi Ctrl+C ile kapat | `--http 8091` ekle |
| "konuşma tanıma yeniden başlıyor" | 15 saniye bekle, soruyu yazarak sor **[denendi]** | Boşluk ile oku |
| Ses duyulmuyor | Hoparlörü aç; cevap ekranda büyük yazıyor | Kulaklığı jüriye ver |
| Aynı kutuda hep susuyor | "Emin olmadığı için susuyor" de, başka kutu al | |
| Hiçbiri | Video. "Cihazımız şu an çalışmıyor, aynı denemenin videosu bu." | Basılı sonuçlar |

`--vlm=` ile Gemma okumaz: iki Tesseract okuması karşılaştırılır, üçüncü küçük bir okuyucu itiraz edebilir; bunu söyleyin. Parmağınız yazının üstüne gelmesin. **Karenin kenarına değen sayı söylenmez, yön söylenir** (çizilmiş 40 kesik karede yanlış değer 0 **[denendi]**; gerçek kutuyla provada deneyin). Kutunun tamamı karede olsun. Yol tabelası göstermeyin: sayısını çoğu zaman yalnız Gemma görür ve cihaz "emin değilim" der.

## Çanta

Dizüstü ve şarj aleti · prototip · yedek kart · 3 USB **veri** kablosu · uzatma prizi · küçük hoparlör ve kulaklık · demo sepeti (boş kutular) ve kötü kutular · mat gri örtü · beden tarağı · telefon (uygulama, video) · USB bellek (sunum, video) · basılı rapor, sonuçlar ve izin belgeleri · "Deneme prototipidir" etiketi, mıknatıs uyarısı, "Sonraki tasarım" kartı · bant, bez, bu sayfa. **İlaç, izinsiz pil ve güç bankası getirilmez.** Tam liste: [poster belgesi 5.1](../tubitak-2204a/POSTER_VE_SUNUM_TASLAGI.md).
