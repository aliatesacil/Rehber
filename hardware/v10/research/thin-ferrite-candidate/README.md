# v37 — ince ferrit alternatifi ve modem iz direnci taraması

28 Ekim 2026. **Alternatif inceleme adayıdır; çalışan cihaz, filtre eşdeğerliği veya üretim onayı değildir.** [KiCad projesi](rehber-v37-thin-ferrite.kicad_pro), [PCB](rehber-v37-thin-ferrite.kicad_pcb), [şema](rehber-v37-thin-ferrite.kicad_sch), [seçili parçalar](selected-parts.csv).

Batarya, servo ve kapalı kamera ana gövdede kalır. Hedef kapalı gövde 47 × 41 × 9,85 mm, tek asimetrik kordon ve tokayla toplam en fazla 60 g. Tam sığma, gerçek ağırlık ve pil süresi henüz doğrulanmadı. Firmware değişmedi.

## Tabanı oymadan yerleşen alternatif

FB901, **Murata BLM18SG260TN1D** olarak ayrı adayda seçildi. [Üretici referansı](https://www.murata.com/products/productdata/8796738650142/ENFA0003.pdf), JENF243A_0003AM-01 bölüm 3/5, üst gövdeyi 1,75 × 0,95 × 0,65 mm; empedansı 100 MHz'de 26 Ω ±%25; ilk DCR sınırını 7 mΩ verir. Akım tablosu 85 °C'de 6 A, 125 °C'de 1 A'dır. Önceki 22 Ω BLM18SD parçasıyla frekans/akım davranışının eşdeğerliği kanıtlanmadı. [Kaynak ve belirsizlikler](manufacturer-evidence.json).

Parça konumu ve footprint değişmez; yalnızca FB901'in değeri ve kimliği değişir. Diğer 296 footprint bloğu ve bütün bakır/zone blokları korunur. Kapasitörlerin v36'da düzeltilen PCB kimlik alanları aynıdır.

0,15 mm proje lehim payı, ±0,04 mm proje XY payı ve kart altı datumu ile ferrit zarfı Z=1,16 mm'den başlar. Mevcut 1,00 mm tabanın ayrıca +0,04 mm proje yüksekliğinde bile hesaplanan boşluk **0,12 mm**. Bu seçenek **v36 yerel taban oyuğunu kullanmaz**; [SCAD](../../../../mechanical/v32-thin-ferrite/thin_ferrite.scad) önceki kesilmemiş `fixed25()` gövdesini korur. Arka recess üstündeki polimer nominal 0,568 mm; iki proje yüksekliği payıyla alt hesap 0,488 mm'dir. Bu değerler üretici tolerans kabulü veya dayanıklılık ölçümü değildir.

Yedi sınırlı hacim sorgusu boş: ince ferritin nominal kasa, yerel üst taban payı, RF, servo, batarya ve sağlık rezervleriyle; ayrıca üç bank kapasitörü/RF rezervlerinin kasayla kesişimi. C904 ve diğer bütün parçaların fabrika montaj toleransları bu yedi sorguyla doğrulanmış olmaz. [Hacim raporu](geometry-check.json).

## Besleme izlerinin direnç bütçesi

[Direnç taraması](resistance-screen.json), U3.VOUT → C18 → C17 → FB901 → C903/C904 → U901.VDD14 için önceki üretici rota kayıtlarını **mevcut native track geometrileriyle eşleştirir**. Katman kalınlıkları gerçek aday PCB stackup'ından alınır: dış 35 µm, iç 18 µm. Bunlar henüz üretici tarafından kabul edilmiş kalınlıklar değildir. Bakır modeli [NBS/NIST Copper Wire Tables](https://nvlpubs.nist.gov/nistpubs/Legacy/hb/nbshandbook100.pdf) referansına dayanır.

Rota uzunluklarını doğrudan toplamak, altı ortak segmenti yeniden sayıyordu. Seçili merkez çizgilerinin grafiğinde gerçek native via noktalarında ideal sıfır dirençli geçişlerle bulunan en düşük dirençli yürüyüş ayrıca hesaplandı:

| Bakır senaryosu | Yalnız seçili yürüyüşün bakırı |
|---|---|
| 20 °C, nominal kalınlık | yaklaşık **81,0 mΩ** |
| 85 °C, nominal kalınlık | yaklaşık **101,7 mΩ** |
| 85 °C, nominalin %80'i kalınlık | yaklaşık **127,1 mΩ** |

85 °C bir hassasiyet taraması noktasıdır; bileğe temas kullanım sıcaklığı önerisi değildir. %80 kalınlık, proje örneğidir; üretici toleransı olduğu iddia edilmez. Ferritin katalog ilk DCR sınırını sabit eklemek 20 °C örneğini yaklaşık 88,0 mΩ yapar; gerçek ferrit sıcaklık/akım etkisi burada modellenmez.

**Bu, ağın eşdeğer DC direnci veya PDN empedansı değildir.** Paralel yollar, seçili çizgilerin iç kesişimleri/pad yayılması ve tüm kart ağı çözülmez. Via, lehim, kaynak dönüştürücü beslemesi, yük anahtarı Ron'u ve bağlantı direnci ihmal edilir. Paralel yollar sonucu düşürebilir; ihmal edilen seri etkiler artırabilir. [Nordic'in](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/vdd.html) 0,1 Ω yönlendirme hedefinin gerçek tasarımda sağlandığı sonucuna varılmaz. Tarama, özellikle dar iç katman besleme izlerinin ve uzun kaynağın sonraki düzenlemede değerlendirilmesi gerektiğini gösterir. Etkin kapasitans, akım altında ferrit empedansı ve geçici rejim hâlâ eksik.

## Native kontrol ve kalan işler

[Kontrol raporu](native-check.json): 297 ana kart referansı, sağlık/kamera kartlarıyla toplam 407; önceki tüm pin ağları ve geometriler aynı. 15 seçili sinyal ve 10 GND dönüşü bağlı. ERC 0 hata / 4 devralınan uyarı, şema–PCB eşleşmesi 0, DRC 159 ve öncekiyle aynı ihlal çiftleri. **729 çizilmemiş bağlantı kalır.** Native Edge.Cuts önceki kesimi korur.

İnce alternatifin gerçek filtre uygunluğu, montaj/footprint, kalan elektronik yerleşimi ve yönlendirme, hareketli bağlantı, servo sıkışma güvenliği, dayanıklılık, gerçek kütle/pil, HR/SpO₂ ölçümü ve operatör/eSIM/IMEI kabulü tamamlanmadı. Hedef tamamlanmış değildir. Sonraki değişiklikler yeni türevde yapılmalıdır.
