# v38 — modem besleme izleri genişletildi

28 Ekim 2026. **İnceleme adayıdır; besleme, güvenli kullanım veya üretim onayı değildir.** [KiCad projesi](rehber-v38-wider-modem-power.kicad_pro), [PCB](rehber-v38-wider-modem-power.kicad_pcb), [şema](rehber-v38-wider-modem-power.kicad_sch).

Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve tokayla toplam en fazla 60 g. Tam elektronik sığma, gerçek kütle ve pil süresi henüz doğrulanmadı. Firmware değişmedi.

## Değişiklik ve nedeni

v37 direnç taramasında dar iç katman izleri ve uzun besleme yolu dikkat çekti. U3.VOUT–C18–C17–FB901–C903/C904–U901.VDD14 yolundaki mevcut segmentler, parça veya iz merkez çizgisi taşınmadan genişletildi.

**305 segment genişletildi, 42 seçili segment mevcut genişliğinde bırakıldı.** Değişenlerin 278'i 0,50 mm; 12'si 0,30 mm; 8'i 0,35 mm; üçer tanesi 0,40/0,45 mm ve biri 0,25 mm oldu. Ön yüzde 217, arka yüzde 51, In1'de 37 değişen segment var. Dar geçişlerde daha küçük genişlikler korunur. Yeni iz veya via eklenmedi; toplam 794 bakır iz/via öğesi aynı UUID, merkez çizgisi, katman ve ağda kalır.

Üretici betik, farklı ağların pad sınır kutuları ve mevcut bakırlarıyla en az 0,205 mm geometrik payı tarar; iki güç ağı sırayla işlenir, önce genişletilen ağ sonraki ağın engelidir. Ground fill bu maskeye sabit engel olarak alınmaz: **mevcut GND alanları yeni genişliklere göre yeniden doldurulur**. Zone sınırları/kuralları korunur. Native DRC ve bağlantı denetimi ayrıca yapılır; bu tarama üretim toleransı kabulü değildir.

Tüm 297 footprint bloğu ve parça kimlikleri birebir aynı. İnce 26 Ω ferrit alternatifi ve kesilmemiş taban v37'den korunur; ferritin 22 Ω referansının yerine filtre uygunluğu hâlâ açık. [Önceki parça/yerleşim sınırları](../thin-ferrite-candidate/README.md).

## Aynı modelde direnç karşılaştırması

[Direnç raporu](resistance-screen.json), eski native kartı yeni değişken genişlik eşleme yöntemiyle de tekrar hesaplar; eski sonuçla aynı değeri verdiğini doğrular. Değişen kart için gerçek native segment genişlikleri kullanılır. Seçili merkez çizgi grafiğinde, gerçek via noktalarında ideal sıfır dirençli geçişlerle en düşük dirençli yürüyüş bulunur. Ferrit dışında farklı ağlar birbirine bağlanmaz.

| Bakır senaryosu | v37 | v38 |
|---|---:|---:|
| 20 °C, nominal kalınlık | 81,0 mΩ | **57,4 mΩ** |
| 85 °C, nominal kalınlık | 101,7 mΩ | **72,0 mΩ** |
| 85 °C, nominalin %80'i kalınlık | 127,1 mΩ | **90,0 mΩ** |

Seçili bakır yürüyüşünün 20 °C modelinde yaklaşık **%29,1 azalma** var. Bu, ölçülen cihaz direnci veya pil ömrü artışı değildir. 85 °C bir stres taraması noktasıdır; bileğe temas sıcaklığı önerisi değildir. %80 kalınlık bir proje örneğidir, fabrika toleransı değildir.

Model, ağın tam eşdeğer direncini veya AC empedansını çözmez. Paralel yollar ve bazı iç kesişimler/pad yayılması ihmal edilir; via, lehim, yük anahtarı Ron'u, kaynak dönüştürücü beslemesi ve bağlantı dirençleri eklenmez. Ferrit referans DCR'si sıcaklık taramasında sabit tutulur. Dolayısıyla gerçek 0,1 Ω yönlendirme hedefi, geçici yük ve 10–50 kHz PDN hedefleri onaylanmış değildir. [Modelin kaynak ve kapsamı](../thin-ferrite-candidate/README.md).

## Doğrulama ve sınırlar

[Native kontrol](native-check.json), [bağlantı grupları](connectivity-audit.json), [ön yüz](preview/F-native-body.png), [arka yüz](preview/B-native-body.png).

- Şemadaki tüm pin ağları, değerler ve parça alanları aynı. Ana kart 297 referans; sağlık ve hareketli kamera kartlarıyla toplam 407.
- 15 seçili sinyal bağlantısı ve 10 GND dönüşü bağlı. 1.466 ortak pad UUID'si karşılaştırıldığında, kullanılan CAD grafiğinde önceki pad grupları bölünmez.
- Bağlantı grubu modeli doğrudan pad/iz/via temaslarını ve dolu GND bakır bileşenlerini kullanır; via içermeyen doğrudan SMD–düzlem temasları bağımsız modellenmez. AC dönüş yolu/empedansı ve gerçek akım dağılımı doğrulanmış değildir.
- ERC 0 hata / 4 devralınan uyarı, şema–PCB eşleşmesi 0. DRC **159**, öncekiyle aynı ihlal türü/nesne çiftleri. **729 çizilmemiş bağlantı kalır.**
- Genişleyen izlerin önerilen mekanik kesime en küçük bakır kenar payı 1,225 mm. Native Edge.Cuts henüz bu kesime dönüştürülmedi.
- Parça pozları, footprint'ler, PCB stackup ve kasa değişmedi. Önceki sınırlı mekanik kanıtlar bu kapsamda korunur; bu tur yeni tam gövde sığma veya fiziksel test yapılmadı. Daha geniş bakırdan sonra GND dolguları değiştiği için EMI/AC dönüş davranışı ayrıca incelenmelidir.

Kaynak ve ZIP'ten native üretim, bağlantı grupları, karşılaştırmalı direnç taraması ve katman çizimleri tekrarlanır. Üretim, ampacity/ısınma, kalan kart yerleşimi/yönlendirme, kaynak beslemesi, hareketli kamera bağlantısı, servo sıkışma güvenliği, dayanıklılık, gerçek kütle/pil, HR/SpO₂ ve operatör/eSIM/IMEI kabulü açık. Hedef tamamlanmış değildir. Sonraki değişiklikler yeni türevde yapılmalıdır.
