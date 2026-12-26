# Su geçirmez mikrofon ve hoparlör deliği

25 Aralık 2026. Üretici belgeleri okundu, üstüne hesap yapıldı. **Hiçbir şey ölçülmedi.** Aynı kurallar makine için `kurallar.json` dosyasında.

## Karara en çok etki edenler

1. **Hoparlör dışarıda sanıldığından çok daha kısık.** "1 W, 95 dB" sinüs içindir. Projenin kendi seslendirme dosyalarıyla hesap: 10 cm'de 69 dBA. Alt kesme ve sınırlayıcı eklenince 79 dBA. Bu hâliyle bile ana caddede ancak 10–18 cm'den, ara sokakta 37–67 cm'den anlaşılır.
2. **Geçirimsiz PU film (v13) yerine gözenekli PTFE zar (ePTFE).** Geçirimsiz film basıncı eşitlemez, hoparlörde cızırtı yapabilir, tuş ve baston sesini büyütür.
3. **Mikrofon: tek, alt delikli, tek ses delikli, IP57** (örnek: Infineon IM67D128B). Ses deliği kasanın kenarında, hoparlörden en az 4 cm uzakta.
4. **Konuşurken dinlememe, tuşla konuşma için yeter; tehlike sesi için yetmez.** Saat konuşurken korna, siren ve "dur" sözü duyulmaz. Sözü tuş kesmeli.
5. **Kasaya ayrı bir basınç eşitleme zarı.** Kapalı kasa soğuk suda 15,8 kPa, uçakta 25,7 kPa fark görür.
6. **Kartta:** PDM saati 2,048 MHz, DATA'ya ≈100 Ω, mikrofon I2S0'da, yükselteç I2S1'de.

## Kurallar (kural: değer (kaynak))

Güven: **B** belgede okundu, **2** iki kaynakta okundu, **D** dolaylı (hesap ya da özet), **T** tahmin.


### 1. Ses yolu (kasa deliğinden mikrofona)

- **Y1 · Kasa deliği çapı:** 1,0–1,2 mm (seçim: 1,2) (ESP-MIK (>1 mm); MICROSOFT (0,8–1,0 mm); GORE-152 s.5 (genelde ≤1 mm)) [D]
  Üreticiler çelişiyor: büyük delik sesi, küçük delik sivri cisme karşı zarı korur. 1,2 mm bizim orta yolumuz.
- **Y2 · Delik boyu / delik çapı:** 2'den küçük (ESP-MIK; MICROSOFT) [2]
  Ø1,2 delikte duvar en çok 2,4 mm. Espressif 1 mm duvar istiyor: 2,0 mm duvarı o noktada dıştan sığ çanakla incelt.
- **Y3 · Ses yolunun rezonansı:** 10 kHz üstü; 9 kHz altı kabul değil (GORE-152 s.8 (>10 kHz); ESP-MIK (>9 kHz)) [2]
  16 kHz örneklemede kullanılan bant 8 kHz'te biter.
- **Y4 · Rezonans formülü:** f0 = (c/2π)·√(S/(V·L′)); 3 mm'den uzun yolda cot(k·L′) = k·V/S (HESAP mikrofon_deligi.py; ST-AN4427 Tablo 1–3 ve GORE-152 s.8 ile karşılaştırıldı) [D]
  c=343 m/s, S delik kesiti, L′=boy+0,6·yarıçap (ST'ye en iyi uyan 0,4'tü; 0,6 temkinli), V delikle mikrofon arasındaki hava (mikrofonun içi ≈0,34 mm³ dahil). ST'nin 9 noktasında etkin sapma %2,4, uydurmada kullanılmayan 3 biçimde en çok %3. GORE'un iki noktası V=3,05 mm³ uydurulunca %2 içinde.
- **Y5 · 10 kHz için en büyük hava hacmi V:** Ø1,2 mm delik: yol 3 mm → 8,7 mm³; 4 mm → 6,0; 6 mm → 2,6 (Ø1,0: 6,2 / 4,2 / 1,9) (HESAP en_buyuk_hacim.py) [D]
  Conta deliğini büyütmek ya da mikrofon önünde oda bırakmak bu sınırı aşar.
- **Y6 · Mikrofonun hemen önünde geniş oda:** yasak: aynı yolda rezonansı 16,6 kHz'ten 7,5 kHz'e indirir (ST-AN4427 Tablo 3 s.12; GORE-152 s.9 (oda Ø4→Ø6 mm: 6→4 kHz)) [2]
  Genişleme gerekiyorsa dışta olsun (ST: dışta geniş 22,7 kHz).
- **Y7 · 90° dönüş:** zararsız: 16,6 → 15,6 kHz (ST-AN4427 Tablo 3 s.12) [B]
  Yan duvara dönen silikon kanal kullanılabilir.
- **Y8 · Conta malzemesi:** yumuşak silikon/kauçuk: tepe 14,5 dB; sert plastik 22,0 dB (ST-AN4427 Tablo 5 s.14) [B]
  Basılı sert boru kullanma; silikon manşon, kısa ve sıkı geçme.
- **Y9 · Köpük conta sıkışması:** %25–40 (0,4 mm köpükte 0,10–0,16 mm) (GORE-152 s.20) [B]
  Fazlası zarı buruşturur, azı sızdırır. Microsoft "%70 üstü" yazıyor ama oranı tanımlamıyor.
- **Y10 · Alt delikli / üst delikli:** alt delikli seç: rezonansı genelde >20 kHz (GORE-152 s.10; ST-AN4426 s.5–6) [2]
  Tek yüzü dizili kartta alt delik, kartın boş ve düz yüzüne açılır: conta oraya düz oturur, parça yüksekliği işe karışmaz. Bedeli: kart kalınlığı ön hacme eklenir, lehim pastası deliğe kaçabilir. Bulunamazsa üst delikli de sınırı geçer (hesap ≈30 kHz).
- **Y11 · Karttaki ses deliği:** mikrofonun belgesindeki çap: IM67D128B için 0,375 mm, kaplamasız (IM67D128B s.16; PUI-REHBER s.4 (kaplamasız; kendi parçaları için ≥0,5 mm)) [B]
  Çap parçaya özeldir (IM69D127: 0,8 mm). Çevresinde kesintisiz lehim halkası.
- **Y12 · Sızdırmazlık sınaması:** delik kapatılınca en az 25 dB (öneri 30 dB) zayıflama, 100 Hz–8 kHz (ESP-MIK) [B]
  Gürültü kaynağı 0,5 m, mikrofonda 90 dB. İlk prototipte önce bu ölçülür; zar kaybı ve dalış sonrası düzey ayrıca ölçülmeli.
- **Y13 · Önerilen dizi (hesap):** duvar Ø1,2×1,2 → zar iç Ø1,6 → silikon Ø1,2×0,6 → kart Ø0,375×1,0: yol 3,1 mm, rezonans 24 kHz (HESAP oneri_dizi.py) [D]
  Yan duvara 4 mm'lik 90° kanalla: yol 6,5 mm, 13,6 kHz; o da sınırı geçer. Zarın kütlesi hesaba katılmadı, yapışkan kalınlığı varsayıldı (0,15 mm).

### 2. Su geçirmez zar

- **Z1 · Zar kaybı, iç çap 1,6 mm (1 kHz / 3 kHz):** GAW342: 0,6 / 0,5 dB; GAW337: 0,5 / 0,3; GAW348: 0,5 / 1,6; GAW334: 1,4 / 1,0; GAW344: 2,9 / 2,1 (GORE-219 s.8 (eğriden sayısallaştırıldı); GORE-152 s.17 Şekil 19 (1 kHz)) [B]
  Kayıp konuşma için önemsiz; koruma ve bulunabilirlik seçtirir. İlk seçim GAW342, yedek GAW334.
- **Z2 · Zarın iç çapı:** en az 1,6 mm: iç çap 1,0 mm olunca GAW337/342/333/334/344 1 kHz'te 3–12 dB kaybettirir (GAW348: 1 dB) (GORE-152 s.17 Şekil 19) [B]
  Kasa içinde Ø3,2 mm düz yer ayır (dış çap 3,2). Bedeli Z6'da: geniş zar derin dalıştan sonra daha çok bozuluyor.
- **Z3 · Yapışkan halka genişliği:** öneri ≥1 mm, en az 0,7 mm (GORE-152 s.12) [B]
  Ø1,6/3,2 parçada halka 0,8 mm: sınırda. Yer varsa kasada Ø3,6–4 düzlük bırak.
- **Z4 · Zarla mikrofon arası:** olabildiğince kısa (hedef ≤2 mm): 10 mm kanalın dış ucunda kayıp ≈4–5 dB, mikrofon yanında ≈1 dB (GORE-152 s.9 Şekil 6 (grafikten okundu)) [B]
  Su sınırı kasada kalsın diye zar iç duvara, mikrofon hemen arkasına.
- **Z5 · Koruma sınıfı:** GAW348: IP67 (1 m, 30 dk); GAW333/334/337: IP68 (2 m, 60 dk); GAW342: IP68 (5 m, 30 dk) (GORE-219 s.5–6) [B]
  Bu, zarın sınıfı; saatin sınıfı değil. Suya dayanıklılık (hedef IPX7) yine deneyle gösterilir.
- **Z6 · Dalıştan sonra kalıcı kayıp:** iç çap 1,6 mm GAW337, 3 m/30 dk: 24 saat sonra +8 dB; iç çap 1,0 mm: değişmedi (GORE-152 s.15 Şekil 16) [B]
  1 m için sayı yazmıyor. Dalış deneyinden sonra mikrofon düzeyi yeniden ölçülmeli.
- **Z7 · Islak zar:** rezonans ≈2 kHz'e iner, üstü duyulmaz; ≈30 dakikada düzelir (GORE-152 s.10) [B]
  Yazılım: ıslanınca ses komutu zayıflar, tuş yolu her zaman çalışmalı.
- **Z8 · Zar arkası hava hacmi:** ≈1–1,5 mm³; 1 m suda hava %8,8 sıkışır (GORE-152 s.9 (küçük tut); HESAP hesap.py) [D]
  Küçük hacim hem kaybı hem dalışta zarın çökmesini azaltır.
- **Z9 · Geçirimsiz film (PU, silikon, PET):** kullanma: basıncı eşitlemez; hoparlör önünde 4 µm PET film "cızırtılı", bozulma %96,7 (cızırtısız gözenekli örneklerde %22–60) (GORE-088 s.1; NITTO Tablo 1) [B]
  v13'teki 0,025 mm PU film bu sınıfta; kaybı ve cızırtısı ölçülmedi. PET'in 1 kHz kaybı küçüktü (0,74 dB): sorun düzey değil, bozulma ve basınç. ePTFE'ye geç ya da önce dene.
- **Z10 · Kapalı kasada basınç farkı:** 33→15 °C: -6,0 kPa; 1 m su: 9,8; ikisi: 15,8; 1000 m yükseklik: -11,5; uçak kabini: -25,7 kPa (HESAP hesap.py; GORE-088 s.1 (ayrı basınç zarı gerekir)) [D]
  Kasaya ses zarından ayrı küçük bir basınç eşitleme zarı koy. Su altında eşitleme durur: 15,8 kPa yükü yine taşınmalı.
- **Z11 · Zar montajı:** düz (kavisli değil) ve düşey yüzey; pürüz VDI 15–21; 5–10 N, 5–10 sn; 24 saat bekle (GORE-129; GORE-152 s.19; GORE-144) [B]
  Basılı kasanın iç yüzü o noktada zımpara/pürüzsüz olmalı.
- **Z12 · İkinci su engeli: IP57 mikrofon:** IM67D128B: 1 m, 30 dk (6 saat sonra sınandı); 3×2×0,98 mm, alt delikli, 67 dB(A) (IM67D128B s.1, s.20) [B]
  Zar delinirse mikrofon ikinci engeldir; kasaya su girmesini ise yalnız conta ve lehim halkası tutar. Saati IP67 yapmaz: toz basamağı 5.

### 3. Rüzgâr ve giysi kolu

- **R1 · Mikrofon türü:** tek delikli (yönsüz); iki delikli yönlü mikrofon değil (KNOWLES s.3 (rüzgâr); TITRESIM Şekil 6 (titreşim)) [B]
  Yönlü mikrofon rüzgârda (Knowles) ve titreşimde (Doyon-D'Amour) daha kötü.
- **R2 · Rüzgâr alan kenarların yarıçapı:** >2 mm, tercihen 4 mm (KNOWLES s.3) [B]
  Delik çevresinde keskin kenar yok.
- **R3 · Korunmuş bölge:** deliğin rüzgâr yönünde en az 2 mm (tercihen 4 mm) önünden başlasın (KNOWLES s.4) [B]
  Delik geniş ve sığ bir çanağın ortasına: Ø5–9 mm.
- **R4 · Yol uzunluğu:** her iki katında rüzgâr 6 dB azalır, ≈4 mm'ye kadar (KNOWLES s.5) [B]
  Toplam yol 3–4 mm iyi denge: rezonans sınırı da tutuyor.
- **R5 · Deliğin yeri:** yan duvar ya da kapağın 45° kenar pahı; düz üst yüz değil (GORE-144 (düz ve düşey yüzey); APPLE; giysi için sayı bulunamadı) [D]
  El tarafına bakan kenar kola en az sürtünür (öneri, denenmedi). Yan duvarda 90° kanal gerekir.
- **R6 · Mikrofon sayısı:** bir (Tasarım seçimi; ESP-AFE (S3, tek çekirdek, çift yönlü kip: 1 mikrofon %47,6, 2 mikrofon %89,4)) [D]
  İkinci delik ikinci sızıntı yeri ve iki kata yakın işlem yükü. Kartta aynı DATA hattına boş yer ayrılabilir.
- **R9 · İkinci mikrofon konursa aralık:** en az 40 mm (Microsoft 40; Espressif 40–65) (MICROSOFT; ESP-MIK) [2]
  Kart ≈55 mm: iki uca konursa sığar, ama biri hoparlöre yakın kalır.
- **R7 · Kol hışırtısı:** ≈74–79 dB (koşu/yavaş koşu, giysi–gövde sürtünmesi) (ARAMA: Fibers and Polymers 2009, doi 10.1007/s12221-009-0557-z (yayıncı sayfası 503 verdi)) [D]
  Deliğe değen kumaş yazılımla silinmez; delik içe çekik olmalı.
- **R8 · Alt kesme süzgeci:** 200–300 Hz, yazılımda (S3'ün PDM girişinde donanım alt kesmesi yok) (IDF-BASLIK; ESP-I2S (alt kesme ayarı yalnız çıkışta); KNOWLES s.2 (anlaşılırlık öndeyse alt kesme yükseltilebilir; telefon bandı 300 Hz–4 kHz)) [2]
  300 Hz 4. derece: 100 Hz'te −38 dB, 50 Hz'te −62 dB (hesap). Konuşma tanımaya etkisi ölçülmedi; önce ham sesle karşılaştır.

### 4. Hoparlörden mikrofona kaçak

- **E1 · Hoparlörün mikrofondaki düzeyi:** ≤102 dB (1 kHz) → aralık en az 4 cm (ESP-MIK; PUI-24 eğrisi (1 kHz'te 94 dB, 10 cm, 0,8 W); HESAP) [D]
  Kabaca saatin iki ucu demek. Aynı yüzde üst sınır hesabıdır; ayrı yüzde kaçak azalır.
- **E2 · Yerleşim:** mikrofon ve hoparlör ayrı uçta, mümkünse ayrı yüzde (APPLE (Watch Series 4'te mikrofon yankıyı azaltmak için taşındı; yeni yeri bültende yazmıyor); E1) [D]
  Hoparlör bir uçta, mikrofon karşı uçta.
- **E3 · Ayrı hacim:** mikrofonun ön yolu kasa havasına açılmaz; tam çevre conta (PUI-REHBER s.4 (yankının sık nedeni sızdıran conta); ESP-MIK (≥25 dB)) [2]
  Kasanın içi hoparlörün arka hacmi olabilir, yeter ki mikrofon yolu ondan ayrı olsun.
- **E4 · Konuşurken dinlememe:** tuşla konuşmada yeter, siren/korna uyarısında yetmez: saatin sesi 4 cm'de 87 dBA, kullanıcınınki 30 cm'de 70 dBA; bitince 200 ms bekle (HESAP; ISO9921 Tablo 1; firmware/sensors/SoundAlertDetector.h satır 909 (kEchoTailMuteMs=200)) [D]
  Saat konuşurken "dur" sözünü, siren ve korna sesini duymaz; yazılım bugün de böyle. Sözü tuş kesmeli, sokakta cümleler kısa olmalı.
- **E5 · İleride söz kesme istenirse:** Espressif yankı giderici, S3, 1 mikrofon: tek çekirdeğin %47,6'sı, 46 KB iç bellek, 936 KB PSRAM; oynatma sesi başvuru kanalı olarak ister (ESP-AFE) [B]
  N16R8 modülde (8 MB PSRAM) yer var; donanım değişmez. Microsoft hoparlörlü aygıtta yankı gidermeyi zorunlu sayıyor; dinleme susturulduğu için şimdilik gerekmiyor.

### 5. Gövdeden iletilen ses (tuş, motor, baston)

- **T1 · Titreşimin mikrofondaki karşılığı:** 1 g ≈ 67 dB SPL (eşitlikten hesap, 45 mPa/g); ölçülen ≈0,04–0,1 Pa/g = 66–74 dB SPL (TITRESIM eşitlik 1, Şekil 6 (grafikten okundu)) [D]
  Tek delikli mikrofonda frekansa bağlı değil. Yan eksen ölçümü eksendekinden yüksek. Yazarlar tek delikli ölçümün fazla çıkmış olabileceğini söylüyor.
- **T2 · Kanal boyu ve zar ağırlığı:** kanalın her mm'si +11,8 mPa/g; zarın her 1 g/m²'si en çok +9,8 mPa/g; 0,025 mm PU filmle 1 g ≈ 85 dB (HESAP (TITRESIM eşitlik 1'den türetildi)) [D]
  Ağır film tuş ve baston sesini 17 dB'ye kadar büyütür: hafif ePTFE seç.
- **T3 · Bastonun bilekteki darbesi:** tepe 17–50 m/s² (1,8–5,1 g); çoğu 100 Hz altında; saniyede 1,5–2 vuruş (BASTON Tablo 4 (s.187), Şekil 9, s.184) [B]
  Mikrofonda tepe 72–81 dB SPL (hesap; yan eksende 7 dB fazla olabilir). 100 Hz altını alt kesme azaltır, üst bandı kalır. Tek kişiyle ölçülmüş.
- **T4 · İki delikli mikrofon bilekte:** kullanma: 50 Hz'te 12,9 Pa/g → baston darbesi 130 dB SPL tepe (TITRESIM eşitlik 13 ve Şekil 6; HESAP) [D]
  Karşılaştırma: IM67D128B'nin taşma sınırı 128 dB SPL.
- **T5 · Titreşim motoru:** titreşirken ve bittikten sonra 300 ms dinleme yok (frensiz sürüşte 100 ms'de yalnız 8 dB söner, −20 dB için 266 ms) (MOTOR s.5 (1,0–1,8 g, 100 g kalıpta; ivmenin yarıya inmesi en çok 80 ms; 10 cm'de ≤50 dB(A)); HESAP) [D]
  Mikrofonda 67–72 dB SPL (hesap). Yazılım bugün ses modelinde 300 ms, kural algılayıcılarında 200 ms susuyor: 300'e eşitle. Frenleyen sürücüyle kısalabilir, ölçülmeli.
- **T6 · Yerleşim:** mikrofon anten, yükselteç, motor ve beslemeden uzak; hoparlör yaylı temasla ya da yüzey montajla mikrofonun kartında olmasın (PUI-REHBER s.3) [B]
  Hoparlörü telle bağla. Öneri: motor kasa tabanına yapışık ve mikrofonun karşı ucunda; mikrofon kasaya yalnız silikonla değsin.
- **T7 · Tuş sesi:** üretici sayısı bulunamadı; basıştan sonra 100–150 ms yok say (bulunamadı) [T]
  Tuş ile mikrofon ayrı kenarda; düşük kuvvetli tuş daha sessiz (E-Switch yazısı, sayı vermiyor).

### 6. PDM bağlantısı

- **P1 · İki mikrofon tek DATA hattında:** olur: birinin L/R ucu GND, ötekinin VDD; saat ortak (ST-AN5027 s.8–10; IM67D128B s.13) [2]
  İkinci mikrofon yeri bacak harcamaz.
- **P2 · Saat:** 2,048 MHz (16 kHz × 128) (ESP-I2S (DSR_16S = 128×); IM67D128B s.9 (1,91–2,09 MHz bandı)) [B]
  Her mikrofon bu saati almaz: IM69D127'nin bantlarında 1,024 ve 2,048 MHz yok; MP34DT05-A en az 1,2 MHz ister.
- **P3 · Seri direnç:** ≈100 Ω, her mikrofonun DATA çıkışında, mikrofona yakın (IM67D128B s.13; IM69D127 s.10 (aynı üretici)) [B]
  Belge "eklenebilir" diyor: yerini koy. Saat hattında da 0–47 Ω yeri bırak (tahmin).
- **P4 · Hat yükü ve ayırma:** DATA ≤100 pF; VDD'ye 1 µF, bacağa bitişik (IM67D128B s.10, s.13; ST-MP34 s.3, s.6 (ayrıca 100 nF)) [2]
  6 cm iz bu sınırın çok altında kalır.
- **P5 · İz uzunluğu:** ≈15 cm'ye kadar dirençsiz de çalışır; uzunsa saat çıkışına 20–100 Ω (ARAMA: InvenSense AN-1003 (site 503 verdi)) [D]
  Saat kartında sorun değil; izi antenden ve yükselteç çıkışından uzak tut.
- **P6 · ESP32-S3 PDM girişi:** stereo var: hat başına 2 yuva, 4 hat, en çok 8 mikrofon; PCM'e çevirme yalnız I2S0'da; 16 bit (ESP-I2S; IDF-BASLIK) [2]
  Hoparlör yükselteci I2S1'e bağlanır.
- **P7 · Kamera ile çakışma:** yok: ESP32-S3'te kamera LCD_CAM birimini kullanır, I2S0 mikrofona kalır (IDF-BASLIK satır 35–36; firmware/esp32/RehberPoc/PocCamera.cpp satır 709) [B]
  Eski ESP32'de ikisi I2S0'ı paylaşıyordu. Ana kartta kamera çekerken mikrofon açık kalabilir; kartta denenmedi.

### 7. Hoparlör

- **H1 · 24×15 mm sınıfının düzeyi:** 95 ± 3 dB (0,8 W sinüs, 10 cm); f0 850 Hz; 500 Hz'te 81 dB (PUI-24 s.1–2) [B]
  v13'teki parçanın belgesi yok; bu, aynı boyda belgeli bir örnek.
- **H2 · Yükselteç gücü (8 Ω):** 3,7 V: 0,77 W; 5 V: 1,4 W (%1 bozulma) (MAX98357A, Electrical Characteristics) [B]
  Pilden beslemek yeter; 5 V yalnız ≈2,6 dB kazandırır.
- **H3 · Konuşmada gerçek düzey:** 10 cm'de 69 dBA (0,77 W'lık yükselteçle bile) (HESAP konusma_karsilastir.py: projenin 12 seslendirme dosyası × PUI-24 eğrisi) [D]
  Konuşmanın tepesi ortalamasından 16–18 dB yüksek; ortalama güç yalnız ≈25–40 mW (hesap).
- **H4 · Bedava kazanç:** 400 Hz alt kesme + 14 dB sınırlayıcı: 79 dBA (+10 dB) (HESAP konusma_karsilastir.py) [D]
  Yazılımda yapılır, parça istemez. Anlaşılırlık dinlenerek denenmeli.
- **H5 · Dışarıda gereken düzey:** kulakta ortam gürültüsü + 2 dBA (en az); anons kuralı +10 dB ve ≥65 dBA (ISO9921 §5.6 ve §6.3 (konuşma − SIL ≥10 dB, SIL ≈ gürültü − 8 dB); NTI) [B]
  Görme engelli yaya için 2–5 dB üstü yeter; fazlası trafik sesini örter (ACCESS).
- **H6 · Sokak gürültüsü:** ara sokak 60, ana cadde 72 dBA (gündüz ortalaması) (TORONTO Tablo 2 (3,5–4 m yükseklikte)) [B]
  Kulakta gereken: 62 ve 74 dBA.
- **H7 · Duyulma uzaklığı:** ana cadde 10–18 cm; ara sokak 37–67 cm (HESAP hesap.py (H4 ile; alt uç 5 dB kasa+zar kaybı varsayar)) [D]
  Ana caddede saat kulağa yaklaştırılmalı. Yazılım konuşmadan önce gürültüyü ölçüp bunu titreşimle istemeli.
- **H8 · Arka hacim:** üretici 24×15 için hacim yazmıyor; başlangıç ≈3,7 cm³ (gövdenin 3 katı), derinlik ≈ çap (ARAMA: Same Sky blogu; CUI) [D]
  Ayrı kutu yerine kasanın bütün havası kullanılabilir. PUI'nin 12 mm'liği 2 cm³ kutuda ölçülmüş.
- **H9 · Ön açıklık:** hoparlör alanının en az %20'si: Ø3 delikten en az 9 (v13'te 8 → %18); koni ile kapak arası 1–2 mm (CUI; HESAP) [B]
  v13'te film ile hoparlör arası 0,6 mm; koninin gövde içindeki derinliği bilinmediği için yetip yetmediği söylenemez.
- **H10 · Hoparlör zarı:** gözenekli PTFE (≥2 cm³/cm²/sn): kayıp 0,5–0,8 dB (1 kHz, Ø13 mm açıklık), cızırtı yok; 50 kPa su giriş basınçlı örnek 0,66 dB (NITTO Tablo 1) [B]
  Gereken yük 15,8 kPa (Z10): 5 ve 8 kPa'lık açık zarlar yetmez, 50 kPa'lık sınıfı iste. Hava geçirgenliği 2'nin altındakiler cızırdıyor.
- **H11 · GORE hoparlör zarı (Series 412):** iç/dış Ø 6,5/13, 9/19, 13/25, 20/29 mm; IPx8 (2 m, 30 dk); ses kaybı yazmıyor (GORE-137 s.2–3) [B]
  15 mm genişliğe sığan tek boy 6,5/13; açıklığı hoparlör alanının %11'i (öneri ≥%20). Özel kesim levha ya da kapakta Ø19 mm düz yer (9/19: %20) gerekir.
- **H12 · Kendisi su geçirmez hoparlör:** PUI AS01208MS-SC12-WP-R: IPX8, 12×5,5×3,1 mm, 0,3 W; konuşmada 5–7 dB daha kısık (hesap) (PUI-12 s.1–3; HESAP) [D]
  Zar istemez ve az yer tutar; ama 10 cm'de 71–74 dBA (hesap, kasa kaybı yok sayıldı), ana caddede gereken 74 dBA'nın altında ya da tam sınırında. 24×15 + ePTFE daha iyi.

## Hesaplar nasıl sınandı

- Mikrofon deliği modeli: ST'nin 9 simülasyon değerinde etkin sapma %2,4 (en çok %5,5); uydurmada kullanılmayan 3 biçimde en çok %3; GORE'un iki değeri tek serbest V ile %2 içinde (bağımsız sınama sayılmaz).
- Konuşma düzeyi: 4 sinüste eğriyle aynı; A ağırlığı 4 noktada 0,1 dB içinde.
- GORE eğrilerinin sayısallaştırılması: 1 kHz'te basılı 21 değerin 19'uyla 0,12 dB içinde. Ayrık ikisi: GAW350 (0,34 dB) ve GAW346 (0,28 dB); nedeni bilinmiyor, ikisi de önerilmiyor.
- Bunlar modelin hesabı doğru yaptığını gösterir; gerçek kasada ne çıkacağını göstermez.

## Bilinmeyenler

- Hiçbir şey ölçülmedi, prototip yok. "Hesap" yazan satırlar model sonucudur.
- Kullanılacak 24×15 hoparlörün (v13'teki mağaza ürünü) belgesi yok; sayılar aynı boydaki PUI AS02408MO'nundur. Parça başına ±3 dB yazıyor.
- Kasa, kapalı arka hacim ve hoparlör zarının toplam kaybı bilinmiyor; 5 dB varsayıldı. GORE hoparlör zarının kaybını yazmıyor.
- Hoparlörün gerçekten istediği arka hacim bulunamadı ("gövdenin 3 katı" yalnız arama özetinde görüldü).
- Kol sürtünmesi ve tuş tıkı için mikrofonda ölçülmüş üretici sayısı bulunamadı. Deliğin el tarafında olması öneridir, denenmedi.
- Baston değeri tek kişiyle, 1998'de ölçülmüş; kayışla bağlı saatte farklı olabilir. Darbenin mikrofondaki düzeyi hesaptır.
- v13'teki 0,025 mm PU filmin ses kaybı ve cızırtısı ölçülmedi. Nitto deneyi PET ile ve Ø13 mm açıklıktadır; Ø3 mm deliklerde daha iyi çıkabilir.
- GAW342/GAW334 zarlarının ve IM67D128B mikrofonun adetli fiyatı, stoğu ve Türkiye'ye gelişi bu çalışmada aranmadı.
- Motorun sönmesi üstel varsayıldı; frenleyen sürücüyle ne kadar kısaldığı ölçülmedi.
- v12'nin aday mikrofonu (MEMSensing MSM261D3526H1CPM) üst deliklidir; 2,048 MHz'te çalışıp çalışmadığına bu çalışmada bakılmadı.
- ISO 9921-1:1996 eski baskıdır ve yalnız örnek sayfaları okundu. Toronto ölçümleri direkte, 3,5–4 m yüksektedir; kaldırımda daha gürültülü olabilir.
- Açılamayan belgeler: InvenSense AN-1003 ve AN-1124 (503), Infineon AN557 (giriş istiyor), Knowles SiSonic rehberi (404), Nitto ürün belgesi (yok). Yerlerine patent ya da başka üretici kullanıldı.
- 2,048 MHz PDM alımı ve yazılım süzgeci kartta denenmedi; yalnız ESP-IDF belgesi ve başlığı okundu.

## Kaynaklar

- **ST-AN4427**: ST AN4427 Rev 2 (Aralık 2016), conta tasarımı. https://www.st.com/resource/en/application_note/dm00103201-gasket-design-for-optimal-acoustic-performance-in-mems-microphones-stmicroelectronics.pdf
- **ST-AN4426**: ST AN4426 Rev 2 (Şubat 2017). https://st.com/resource/en/application_note/an4426-digital-mems-microphones-in-beamforming-applications-stmicroelectronics.pdf
- **ST-AN5027**: ST AN5027 Rev 2 (2019), PDM bağlantısı. https://www.st.com/resource/en/application_note/dm00380469-interfacing-pdm-digital-microphones-using-stm32-mcus-and-mpus-stmicroelectronics.pdf
- **ST-MP34**: ST MP34DT05-A veri sayfası DS12239 Rev 5. https://st.com/resource/en/datasheet/mp34dt05-a.pdf
- **GORE-152**: GORE akustik zar tasarım rehberi PEV-152-R4 (Ekim 2026). https://www.gore.com/sites/default/files/resources/pdf/2026-11/gore-elec-pev-152-acoustic-design-guide-tech-en.pdf
- **GORE-219**: GORE zar ürün çizelgesi PEV-219-TEC-R2 (Ağustos 2024). https://www.gore.com/sites/default/files/resources/pdf/2025-07/gore-acoustic-vents-portfolio-datasheet-en.pdf
- **GORE-129**: GORE montaj rehberi PEV-129-R3 (Eylül 2023). https://www.gore.com/sites/default/files/resources/pdf/2026-11/gore-pev-adhesive-vents-installation-guidelines-tech-us.pdf
- **GORE-088**: GORE taşınabilir aygıt zarları PEV-088-R3 (Mart 2023). https://www.gore.com/sites/default/files/resources/pdf/2026-11/gore-portable-electronic-vents-tech-us.pdf
- **GORE-137**: GORE hoparlör zarları PTV-137-R2 (Ocak 2026). https://www.gore.com/sites/default/files/resources/pdf/2026-11/gore-ptv-acoustic-speakers-datasheet-en.pdf
- **GORE-144**: GORE sanayi zarı montajı PTV-144 (Mart 2021). https://www.gore.com/sites/default/files/resources/pdf/2025-09/gore-acoustic-vents-installation-guidelines-tech-en.pdf
- **KNOWLES**: Knowles AN-21 Rev B (2018), rüzgâr gürültüsü. https://www.knowles.com/docs/default-source/default-document-library/an-21-microphone-wind-noise.pdf
- **IM67D128B**: Infineon IM67D128B veri sayfası v1.1 (3 Aralık 2025). https://www.infineon.com/assets/row/public/documents/24/49/infineon-im67d128b-datasheet-en.pdf
- **IM69D127**: Infineon IM69D127 veri sayfası v01_10 (15 Mart 2022). https://www.infineon.com/assets/row/public/documents/24/49/infineon-im69d127-datasheet-en.pdf
- **ESP-MIK**: Espressif mikrofon tasarım rehberi (ESP-SR belgesi, son sürüm). https://docs.espressif.com/projects/esp-sr/en/latest/audio_front_end/Espressif_Microphone_Design_Guidelines.html
- **ESP-AFE**: Espressif ses ön işleme belgesi (ESP-SR, son sürüm), kaynak çizelgesi. https://docs.espressif.com/projects/esp-sr/en/latest/audio_front_end/README.html
- **ESP-I2S**: ESP-IDF I2S belgesi (ESP32-S3, kararlı sürüm). https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/i2s.html
- **IDF-BASLIK**: Diskteki ESP-IDF 5.5.5 başlığı soc_caps.h, satır 228–240. /home/garipadam/.arduino15/packages/esp32/tools/esp32s3-libs/3.3.11/include/soc/esp32s3/include/soc/soc_caps.h
- **MICROSOFT**: Microsoft Speech SDK mikrofon dizisi önerileri (16 Aralık 2026). https://learn.microsoft.com/en-us/azure/ai-services/speech-service/speech-sdk-microphone
- **PUI-REHBER**: PUI Audio geniş bant MEMS rehberi (Aralık 2021). https://puiaudio.com/wp-content/uploads/2022/08/Wide-BandMEMSMicrophonesApplicationGuide.pdf
- **PUI-24**: PUI AS02408MO-LW50-R veri sayfası Rev B (24 Temmuz 2023). https://api.puiaudio.com/filename/AS02408MO-LW50-R.pdf
- **PUI-12**: PUI AS01208MS-SC12-WP-R veri sayfası Rev B (17 Ekim 2022). https://api.puiaudio.com/filename/AS01208MS-SC12-WP-R.pdf
- **MAX98357A**: MAX98357A/B veri sayfası 19-6779 Rev 7 (Şubat 2016). https://community.nxp.com/pwmxy87654/attachments/pwmxy87654/kinetis/62892/1/MAX98357A-MAX98357B.pdf
- **ISO9921**: ISO 9921-1:1996 örnek sayfaları (eski baskı; taranmış, yerel OCR ile okundu). https://cdn.standards.iteh.ai/samples/17805/fe19a3e1eded411886fcf28a29aad0e7/ISO-9921-1-1996.pdf
- **NTI**: NTi Audio, anons sistemi kabul ölçümü sayfası. https://www.nti-audio.com/en/applications/evacuation-systems/commissioning-inspection
- **ACCESS**: U.S. Access Board, sesli yaya sinyali kurulum sorunları. https://www.access-board.gov/research/prow/common-problems-aps-installation/installation-issues/
- **TORONTO**: Toronto çevre gürültüsü çalışması (Nisan 2017). https://www.toronto.ca/wp-content/uploads/2017/11/8f4d-tph-Environmental-Noise-Study-2017.pdf
- **TITRESIM**: Doyon-D'Amour ve ark., tek ve iki delikli MEMS mikrofonların titreşim duyarlılığı, arXiv 2403.13643v1 (2024). https://arxiv.org/pdf/2403.13643
- **BASTON**: Morioka ve Maeda, uzun baston titreşimi, Industrial Health 36 (1998) 179–190. https://www.jstage.jst.go.jp/article/indhealth1963/36/2/36_2_179/_pdf
- **NITTO**: Nitto Denko, US 10,368,153 B2 (taranmış, yerel OCR ile okundu). https://image-ppubs.uspto.gov/dirsearch-public/print/downloadPdf/10368153
- **APPLE**: Apple basın bülteni, Watch Series 4 (12 Eylül 2018). https://www.apple.com/uk/newsroom/2018/09/redesigned-apple-watch-series-4-revolutionizes-communication-fitness-and-health
- **MOTOR**: Vybronics VG0832012 veri sayfası. https://www.vybronics.com/wp-content/uploads/datasheet-files/Vybronics-VG0832012-datasheet.pdf
- **CUI**: CUI Devices yazısı, Electronic Specifier (2018). https://www.electronicspecifier.com/blog/how-to-design-with-mini-speakers-for-the-best-sound-and-reliability
- **HESAP**: Bu klasördeki hesap betikleri (ölçüm değil). /tmp/claude-1000/s/308307728502/scratchpad/v14/akustik/betik/
- **ARAMA**: Yalnız arama özeti; belge açılamadı. -

## Dosyalar

- `kurallar.json`: kurallar, kaynaklar, bilinmeyenler
- `hesap.json`, `rezonans.json`, `oneri_dizi.json`, `konusma_duzeyi.json`: hesap sonuçları
- `gore_kayip_egrileri.json`, `pui_as02408mo_egri.json`, `pui_as01208ms_egri.json`: belgelerden okunan eğriler
- `betik/`: hesaplar (`python3 betik/mikrofon_deligi.py` rezonans; `hesap.py` titreşim, basınç, düzey)
- `kaynak/`: okunan belgelerin metinleri
