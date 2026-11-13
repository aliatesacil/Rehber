# v34 — arka yüzde paralel modem kapasitör bankası

27 Ekim 2026. **İnceleme adayıdır; üretim veya besleme uygunluğu onayı değildir.** [KiCad projesi](rehber-v34-parallel-bulk.kicad_pro), [PCB](rehber-v34-parallel-bulk.kicad_pcb), [şema](rehber-v34-parallel-bulk.kicad_sch).

Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm, tek asimetrik kordon ve tokayla toplam hedef 60 g. Bu hedeflerin tamamı henüz doğrulanmadı.

## Değişiklik

C903'ün 47 µF/10 V 0805 genel kapasitörünü, arka yüzde üç adet 22 µF/10 V 0402 adayıyla değiştirdik: C903, C934 ve C935. Aday MPN **Murata GRM158R61A226ME15D**. [Üretici referans belgesi](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM158R61A226ME15-01A.pdf) üst gövde boyutlarını 1,2 × 0,7 × 0,8 mm verir; parça mobil cihaz kapsamındadır. Tedarikçi onay belgesi ve gerçek montaj toleransları alınmadı.

Toplam nominal kapasite 66 µF; yalnızca ±%20 toleransı dikkate alan aralık 52,8–79,2 µF. Bu seçim önceki iki adet 22 µF araştırmasındaki nominal kapasite düşüşünü önler. **DC gerilim, sıcaklık, yaşlanma ve ESR/ESL altında eşdeğerlik kanıtlanmış değildir.** [Nordic VDD kılavuzunun](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/vdd.html) yakın bypass, düşük DCR ferrit ve empedans hedefleri hâlâ doğrulanmalıdır. SimSurfing model indirme ekranında lisans kabulü istendi; sözleşme kabul edilmedi ve model/kurva verisi alınmadı.

FB901 de arka kolona alındı. Ferritin mevcut genel 22 Ω/100 MHz, 6 A, 8 mΩ değeri korunur; somut MPN, azami yükseklik ve akım altında empedansı henüz doğrulanmadı. U901 +0,40 mm X kaydırıldı; 36 termal via ve iki RF GND alanı birlikte taşındı. +0,65 mm kayma denemesi yeni keepout/bakır ihlalleri doğurduğu için kullanılmadı. Mevcut C904 konumu korunur.

| Parça | Merkez XY, mm | Yüz / dönüş |
|---|---|---|
| U901 | 32,40; 11,50 | B / 0° |
| FB901 | 25,18; 7,40 | B / 90° |
| C903 | 25,445; 11,30 | B / 90° |
| C934 | 25,445; 13,30 | B / 90° |
| C935 | 25,445; 15,30 | B / 90° |
| C904 | 24,60; 9,75 | B / 180° |

Önceki v33 filtre yolları çıkarılıp yeni pad konumlarına göre çizildi. Önceki GND dönüş/ekran alanları korunup yeniden dolduruldu. C17–ferrit beslemesi için bir geçiş via'sı; kapasitörler için ayrı In2–B GND mikrovia dönüşleri kullanıldı. C904–VDD14 izi 1,705 mm; ferrit–ilk bank kapasitörü yolu 5,808 mm. Hatların uzunluğu, akım taşıma veya RF uygunluğu onayı değildir.

## Kontrol sonuçları ve sınırları

[Native kontrol](native-check.json), [katalog yüksekliği ve hacim kontrolü](geometry-check.json), [üretici/varsayım kaydı](manufacturer-evidence.json), [görseller](preview/B-native-body.png).

- Ana kart 297 referans; sağlık ve hareketli kamera kartlarıyla toplam 407. Önceki pin ağları korunur, iki paralel kapasitörden dört yeni pin düğümü eklenir.
- 14 sinyal çifti gerçek pad/iz/via bağlantı grafiğinde bağlı. 10 GND dönüşü, dolu iç bakır bileşenlerini de içeren grafikte RF toprak via'sına ulaşıyor. Bu kontrol empedans/akım ölçümü değildir.
- ERC: 0 hata, devralınan 4 uyarı. Şema–PCB eşleşmesi: 0 sorun. DRC: 159 ihlal; v33'e göre yeni tür/nesne çifti yok. **730 çizilmemiş bağlantı kalıyor; v33'te 729 idi.** Tam kart yönlendirmesi bitmedi.
- Değişen altı parçanın courtyard aralığı en az 0,12 mm; mevcut diğer B yüzü courtyard'larıyla alan kesişimi yok. Anten, üretim, montaj ve bütün kart yerleşimi bununla doğrulanmış olmaz.
- Üç yeni kapasitörün kasa, kaydırılmış RF gövdesi, servo, batarya ve sağlık kartı rezervleriyle; ayrıca kaydırılmış RF gövdesinin kasayla toplam altı sınırlı hacim kesişimi boş. Bu sorgular ferrit yüksekliğini ve tam elektronik hacmini kapsamaz.
- Kapasitörler için 0,15 mm proje lehim payı ve alt kart datumu varsayımlarıyla yalıtıma düşey boşluk 0,64 mm. Sol cep kenarında iki ayrı ±0,04 mm proje payından sonra **yalnızca 0,015 mm** kalır. Bu yatay pay sağlam üretim toleransı kabulü değildir. Kasa cebi ve yapışma flanşı değiştirilmedi.

Native Edge.Cuts önceki kartın kesimini korur; önerilen mekanik kesim uygulanmadı. Tüm parçaların gerçek azami yükseklikleri, hareketli kablo, montaj, pil şişme payı, güvenli servo hareketi, dayanıklılık, gerçek ağırlık, pil süresi ve gerçek HR/SpO₂ ölçümü açık. Firmware değişmedi. Hedef tamamlanmadı.

Üreticiden gerçek ferrit/kapasitör modelleri ve toleransları edinmek, besleme ve başlangıç geçici rejimini değerlendirmek, küçük cep payını çözmek ve kalan yerleşim/yönlendirmeyi tamamlamak sonraki işlerdir. Kaynaklar dondurulur; sonraki değişiklikler yeni türevde yapılmalıdır.
