# Ana gövdede batarya için RF besleme kolonu araştırması

27 Ekim 2026. Batarya, servo ve kapalı kamera ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; kordon ve tokayla toplam hedef 60 g. Bu çalışma **yeni bir yönlendirilmiş PCB değildir**. Son KiCad inceleme projesi [v33](../vdd-filter-route/rehber-v33-vdd-filter.kicad_pro) olarak kalır.

Mevcut v33 kartından alınan gerçek courtyard sınırlarıyla C903 ve FB901'in ön yüzdeki servo izdüşümü sırasıyla 4,14 ve 3,2175 mm². Bunlar parça hacmi çakışmasının ölçümü değil, çözülmesi gereken yerleşim rezervleridir.

## Kontrol edilen öneri

U901 merkezini X yönünde +0,65 mm kaydırıp arka yüzünde yanına dik bir parça kolonu açmak. C904 yerinde kalır. C903'ü iki adet 22 µF/10 V 0603 kapasitörle değiştirmek ve FB901'i aynı kolona almak araştırıldı. Ek kapasitör için ana kartta boş olduğu kontrol edilen C934 adı kullanıldı.

| Parça | Önerilen merkez XY, mm | Durum |
|---|---|---|
| U901 | 32,65; 11,50 | B yüzü, mevcut modülün +0,65 X kayması |
| FB901 | 25,445; 7,40 | Dik courtyard; katalog yüksekliği henüz doğrulanmadı |
| C904 | 24,60; 9,75 | Mevcut v33 konumu |
| C903 | 25,445; 11,84 | 22 µF/10 V 0603 önerisi |
| C934 | 25,445; 14,95 | İkinci 22 µF/10 V 0603 önerisi |

[Ölçekli XY çizimi](column.svg), [hesap](screen.json), [tekrar çalıştırma betiği](../../../../scripts/hardware/screen_bulk_column.py).

Beş courtyard arasında en az 0,10 mm aralık var; mevcut diğer B yüzü courtyard'larıyla alan kesişimi yok. Bu sonuç yalnızca XY rezerv kontrolüdür. Hat/via, RF anten, kesim kenarı, montaj erişimi veya bütün gövde için geçer sonucu değildir. U901 taşınırsa 36 termal via, ilgili GND alanları ve VDD yolu da yeniden düzenlenmelidir. Native kartta hiçbir şey taşınmadı.

## Katalog yüksekliği ve kasa bedeli

[Murata 22 µF referans belgesi](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM188R61A226ME15-02A.pdf), GRM188R61A226ME15D için 1,6 ±0,2 × 0,8 ±0,2 × 0,8 ±0,2 mm verir. Üst boyutlar 1,8 × 1,0 × 1,0 mm'dir. **1,96 mm kart altı, 0,15 mm proje lehim payı ve 0,37 mm yalıtım üstü varsayımlarıyla** düşey boşluk 0,44 mm hesaplanır. Bu paylar üretici montaj toleransı kabulü değildir.

[Murata 47 µF referans belgesi](https://search.murata.co.jp/Ceramy/image/img/A01X/G101/ENG/GRM21BR61A476ME15-01A.pdf), GRM21BR61A476ME15L için azami 1,45 mm gövde yüksekliği verir. Aynı varsayımlarda düşey boşluk −0,01 mm: **bu parça mevcut arka cepteki bu konum için kabul edilmedi**. C903'ün mevcut genel değerinden bu MPN'nin kartta takılı olduğu sonucu çıkarılmaz.

Yeni 0603 gövdeleri için RF cebinin sol kenarı 25,00'dan 24,75 mm'ye alınmalıdır. Parça ve cep için ayrı ±0,04 mm proje XY payı kullanıldığında kapasitör gövdesinin sol boşluğu 0,115 mm olur. Çelik plaka değişmeden, sol yapışma flanşı 2,00'dan 1,75 mm'ye iner; ilave dikdörtgen cep alanı 3,25 mm². Köşeler, bağ mukavemeti, sızdırmazlık, kart esnemesi ve yalıtım toleransları doğrulanmadı. Bu araştırma kasa dosyasına uygulanmadı.

## Elektriksel kabul verilmedi

İki 22 µF toplam nominal 44 µF eder. ±%20 toleransla yalnızca nominal ölçüm koşullarındaki aralık 35,2–52,8 µF; eski 47 µF için 37,6–56,4 µF. **Aralıkların örtüşmesi eşdeğerlik değildir; alt sınır da düşer.** Gerilim altında etkin kapasite, sıcaklık, yaşlanma, ESR/ESL ve geçici yük tepkisi alınmadan bu değişiklik şemaya/BOM'a kabul edilmedi.

[Nordic VDD kılavuzundaki](https://docs.nordicsemi.com/r/bundle/nwp_056/page/wp/nwp_056/vdd.html) 47 µF + 10 µF yakın bypass, düşük DCR ferrit ve besleme empedansı şartları ayrıca doğrulanmalıdır. Bu çalışma o şartların sağlandığını göstermiyor. Sonraki iş: gerçek kapasitör modelleriyle besleme uygunluğunu değerlendirmek, ferrit yüksekliğini doğrulamak, uygun seçenekle native türev kart ve kasa düzenlemesini yapmak.

Betik kaynak PCB'yi değiştirmeden kontrol eder. Firmware, şema, PCB ve mekanik kaynaklar değişmedi. Tam yerleşim, güvenli hareket, sağlık sensörleri, fiziksel ağırlık ve pil süresi doğrulanmış değildir; hedef tamamlanmadı.
