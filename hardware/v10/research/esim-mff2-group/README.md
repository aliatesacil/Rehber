# Gerçek eSIM ve iki kondansatörün birlikte yerleşimi

Hedef **47 × 41 × 9,85 mm ve kordon dahil en fazla 60 g**. Bu çalışma, [önceki gerçek MFF2 modelini](../esim-mff2-placement/README.md) değişmeyen devreyle daha küçük bir arama problemine dönüştürür. U604, C614 ve C615 aynı grup içinde taşınır. **Geçerli bütün kart yerleşimi bulunmadı; yeni PCB uygulanmadı.** Önceki [210 içeride / 32 dışarıda KiCad dosyası](../pico1-candidate/joint-placement/rehber-pico1-placement.kicad_pcb) korunur; o dosyada U604 hâlâ küçük kutuyla temsil edilir.

[Model denetimi](whole-board-cp/model-check.json) · [Bölge taraması](whole-board-cp/pocket-screen.json) · [Gerekli boşluk kontrolü](whole-board-cp/pocket-necessary-check.json) · [Kısmi konum kontrolleri](whole-board-cp/seed-check.json) · [Arama sonuçları](whole-board-cp/search-history.json) · [Önceki kartın kontrolü](baseline-regression.json).

## Devre ve geometri

242 parça korunur; üç parça tek giriş olduğundan modelde **189 giriş / 55 zorunlu giriş** vardır. Diğer 188 giriş, sabit alanlar, montaj/yüz sınırları, karşı yüz RF/delik boşlukları, motor bölgeleri ve yedi pin yakınlığı kuralı aynıdır. Hiçbir courtyard küçültülmedi. Kalan R/C elemanları yalnız arama açısından isteğe bağlıdır; tam elektrik devresi için gereklidir.

Her yüz için dört yön, toplam sekiz seçenek oluşturuldu. **24 gerçek parça/yön ve pin ofseti** bağımsız olarak tekrar hesaplandı. Grubun dış kutusu yönüne göre 8,802 × 5,854 mm'dir; iç boşlukların diğer parçalara kapatıldığı varsayılmaz. U604 pin 8 ile C614 pin 1 uzaklığı 1,164 mm, C615 pin 1 uzaklığı 2,138 mm'dir. Aynı yüz Manhattan uzaklıkları, önceki 1,5/2,5 mm proje sınırlarını korur; bakır iz veya elektriksel performans doğrulaması değildir. Bu grup, kondansatörlerin tüm olası konumlarını kapsamaz.

ST besleme kapasitesi sapması, eSIM profil/sipariş kodu, Türkiye uygunluğu ve lehim alanı onayı önceki modeldeki gibi açık kalır. Bütün kart yüksekliği, kamera/FPC, antenler, yollar, pil süresi ve gerçek ağırlık doğrulanmadı.

## Arama neyi gösterdi?

500 µm adımlı konumlar ve uzak kenar sınırlarıyla **35.552 yer**, sabit engellere takılmayan 5.239 konum ve 248 farklı taşınacak grup kümesi bulundu. En az toplam parça alanını yerinden çıkaran sekiz küme seçildi. Bu tarama sürekli uzayı veya bütün çözümleri kapsamaz.

- Beş adayda, yerinden çıkan tek dikdörtgenli parçaların geri sığacağı boşluk yoktu. Bağımsız serbest dikdörtgen hesabı, yalnız bu sabit konumları eledi.
- Kalan `pocket-02`, `pocket-04`, `pocket-06` konumlarında bütün zorunlu parçaları arayan çözücü `INFEASIBLE` verdi. Bu da yalnız ilgili sabit konumlar için geçerlidir.
- Yerinden çıkan parçaları sırayla yeni konumlara taşıyan ayrı denemelerde motor bölgeleri sabit tutuldu. İkinci, dördüncü ve sekizinci adım konumları da kısıtlı aramada elendi. Kaydedilmiş 16 kısmi konum kümesinin kendi kutuları, bölgeleri, karşı yüz boşlukları ve mevcut pin çiftleri çakışmasızdır; eksik grupların geri sığdığı anlamına gelmez.
- Esas modelde ve 100 µm konum ızgarasında 120'şer saniyelik serbest zorunlu-parça aramaları sonuç bulamadı (`UNKNOWN`). Bu durum olanaksızlık veya optimum kanıtı değildir.

Toplam **10 çözücü çalışması terminal durumda**: dört `UNKNOWN`, altı kısıtlı `INFEASIBLE`. Hiçbiri kart dosyasına uygulanmadı. Önceki 242 parça/909 pad denetimi tekrar geçti; önceki PCB'lerin SHA256 değerleri aynı kaldı. Grup modeliyle yeni kart geri okuması, geçerli çözüm bulunmadığı için yapılmadı.

## Modem/GPS birleşimi araştırması

[Kaynaklı kayıt](integrated-modem-screen.json) üç alternatifi ayrı tutar. [Nordic nRF9151](https://docs.nordicsemi.com/r/bundle/ps_nrf9151/page/nrf9151_html5_keyfeatures.html) GPS ve LTE-M/NB-IoT içerir; Cat-1 modem değildir. [Turkcell'in NB-IoT hizmet açıklaması](https://www.turkcell.com.tr/kurumsal/dijital-is-servisleri/iot-nesnelerin-interneti/nb-iot) ortalama 10 kbit/s yükleme ve 10 saniyeye ulaşabilen gecikmeden söz eder. Bu hızda örnek 100.000 bayt JPEG için yalnız veri aktarımı 80 saniyedir; ölçüm değildir ve diğer süreleri içermez. Bu nedenle mevcut bulut yazı okuma deneyiminin yeterliliği varsayılmadı; Türkiye LTE-M ve profilli eSIM doğrulanmadı.

[EG800AK-EU V1.0 belgesi](https://www.quectel.com/content/uploads/2025/12/Quectel_EG800AK-EUEG800AK-LAEG800AK-GL_LTE_Standard_Module_Specification_V1.0.pdf) benzer nominal 17,7 × 15,8 × 2,4 mm gövdede isteğe bağlı GNSS listeler; yıldız dipnotu geliştirme aşaması anlamındadır. Hazır ve GNSS etkin kesin SKU/firmware doğrulanmadan mevcut GPS kaldırılmadı. [EG800K-EU hakkındaki tarihli üretici forum yanıtı](https://forums.quectel.com/t/800-series-and-gnss/39929) da aile başlığındaki genel GNSS ifadesinin EU varyantına otomatik uygulanamayacağını gösterir. Hiçbir alternatif aktif devreye alınmadı.

## Tekrar üretme

```bash
source scripts/env.sh
python3 scripts/hardware/prepare_v11_mff2_group.py
python3 scripts/hardware/check_v11_mff2_group.py
python3 scripts/hardware/seed_v11_mff2_group.py
python3 scripts/hardware/screen_v11_mff2_pockets.py
python3 scripts/hardware/seed_v11_mff2_rehome.py --steps 8
python3 scripts/hardware/check_v11_mff2_seeds.py
```

OR-Tools 9.14.6206 kullanan `solve_v11_power_groups.py` komutlarının süre, ızgara, başlangıç ve sabit konum hash'leri sonuçlarda kayıtlıdır. Yeni geçerli çözüm bulunursa PICO apply/check/preview betikleri `--review-folder esim-mff2-group` ile kullanılabilir. Şimdiki sonuç dosyaları uygulama için uygun değildir.

Sonraki çalışma aynı dar konumları tekrar denememeli. Gerçek kamera/pil arayüzleri ve servis/test temaslarının bütün montaj alanını çözmek ya da gerekçeli farklı grup şekli/serbest bölge oluşturmak gerekir. Üretici açıklıklarını veya gerekli devre elemanlarını sessizce küçültmek geçerli bir çözüm sayılmaz.
