# Daha yüksek akım payıyla küçük L2 adayı

**241 parçalı ayrı KiCad projesi hazır; tam sığma ve elektriksel uygunluk henüz doğrulanmadı.** DFE252012F-R47M=P2, önceki 2016 boyutlu bobinden biraz büyük; akım ve direnç değerleri daha elverişli. Mevcut ana PCB, kasa, firmware ve APK değiştirilmedi. Hedef 47 × 41 × 9,85 mm ve kordon/toka dahil en fazla 60 g.

[KiCad projesi](rehber-pico1.kicad_pro) · [Şema](rehber-pico1.kicad_sch) · [PCB](rehber-pico1.kicad_pcb) · [Üretici kaynak kaydı](source.json) · [Güç hesabı](reports/power-screen.json) · [Bağlantı kontrolü](reports/candidate-check.json) · [Yerleşim çizimi](whole-board-cp/full-search.png)

## Parça ve footprint

Üreticinin J(E)TE243A-0017D-01 referans PDF'si indirildi; gövde, değer tablosu ve lehim çizimi görsel olarak incelendi. En büyük gövde 2,7 × 2,2 × 1,2 mm; önerilen iki lehim alanı 0,8 × 2 mm, araları 1,2 mm'dir. R47 satırında %30 endüktans azalması için 6,7 A, altı katlı test kartında 40 °C artış için 4,9 A ve en çok 23 mΩ direnç belirtilir. Sürekli izin verilen akım bu iki akım değerinin küçüğüne bağlıdır. Tipik kütle 33,1 mg'dır. [Murata referans belgesi](https://pim.murata.com/asset/pim4/inductor/J(E)TE243A-0017_PDF_INDUCTOR)

Yeni yerel KiCad kütüphanesi, üretici lehim alanlarını ve çekirdek altı bakır/via yasağını içerir. L2'nin konumu, yönü ve iki ağı korunur; diğer 240 footprint değişmez. 779 mantıksal pin-net ve şema/PCB değer eşleşmesi kontrol edildi; şema ERC sıfır ihlal verdi. Yedi yerel güç bağlantısı mesafesi ve sekiz grup yönü/yüzü de geçti.

[Üç küçük DRC deneyi](reports/keepout-check.json), boş çekirdek alanında yasak ihlali üretmedi; alana eklenen iz ve geçişli via ayrı ayrı `items_not_allowed` hatası üretti. Bunlar tam kart DRC'si değildir. Deneylerde standart proje ayarına göre 0,6 mm referans yazısı için `text_height` uyarısı da bulunur; negatif iz deneyinde ayrıca kasıtlı açık uç uyarısı vardır.

| U2 grubunun yedi parçası | Rezerv alanı |
|---|---:|
| İlk XFL4012 bobini | 49,114896 mm² |
| Önceki küçük DFE201612E | 32,507296 mm² |
| Yeni DFE252012F | **34,790496 mm²** |

İlk seçeneğe göre azalma **14,3244 mm²**. Bu geometrik rezerv kazancıdır; boş bağlantı koridoru veya tam kasa uyumu kanıtı değildir. Yükseklik için 1,2 mm gövde sınırı korunur; montaj toleransları ve tüm parçaların Z kontrolü açık.

## Elektriksel sınırlar

TI'nin tepe akım formülü, 2 A çıkış ve 3,8 V ayarın üst doğruluk payı dahil 3,933 V ile uygulandı. Nominal ve düşük endüktans/verim/frekans senaryoları varsayımdır. %20 doyma payı, üreticinin önerdiği seçim payıdır. [TPS63811 veri sayfası, s.4/5/26](https://www.ti.com/lit/ds/symlink/tps63810.pdf)

| Varsayımsal giriş durumu | %20 payla gereken akım | 6,7 A karşılaştırması |
|---|---:|---|
| 3,3 V; nominal L, %90, 2 MHz | 3,517 A | Geçer |
| 3,3 V; tolerans ve %30 L azalması, %85, 2 MHz | 3,971 A | Geçer |
| 3,1 V; azalmış L, %80, 1,5 MHz | 4,804 A | Geçer |
| 2,5 V; aynı varsayımlar | 6,104 A | Geçer |
| 2,2 V dönüştürücü giriş alt sınırı; aynı varsayımlar | 6,836 A | **Geçmez** |

Yazılımın normal çalışmada 3,3 V altında kapatması, ani gerilim çöküşünü zamanında sınırladığını kanıtlamaz. 6,7 A değeri, TI'nin belirtilen boost koşulundaki 6,5 A üst akım limitinden yalnız 0,2 A büyüktür; sıcaklık, aşım ve arıza dayanımı için yeterli kanıt değildir. 0,47 µH ±%20'nin 376–564 nH uçları, TI'nin 390–560 nH tablosuyla birlikte değerlendirilmeli; etkin L, kararlılık ve termal davranış hâlâ açık. Bu tolerans konusu eski bobin için de geçerliydi.

## Bütün parçalarla yerleşim

183 girdi ve 128 bağımsız R/C korunur; hiçbir gerekli parça çıkarılmadı. Önceki küçük bobinli 57 çakışmalı ipucu, yeni gövdeye uyarlanarak başlangıç olarak kullanıldı.

| Aşama | Çakışma | Kesişim alanları toplamı |
|---|---:|---:|
| Yeni boyuta uyarlanmış başlangıç | 62 | 30,095033 mm² |
| 60 saniyelik arama | **55** | **30,835174 mm²** |

Arama hem çakışma sayısını hem alanını cezalandırır: sayı azalırken toplam kesişim alanı biraz arttı. 14.995.112 iterasyon, 295 tam hesap karşılaştırması ve bağımsız Python denetimi kaydedildi. Sekiz elektriksel yakınlık koşulu geçer. Sonuç **INVALID_HINT**, PCB'ye uygulanmadı. Native PCB yalnız L2 değişikliğini içerir ve yollar tamamlanmış değildir.

Yeniden üretim: `build_v11_inductor_2520.py`; KiCad XML netlist/ERC dışa aktarımı; `prepare_v11_inductor_2520_search.py`; `anneal_v11_full.cpp` ile 60 saniye; `check_v11_inductor_2520_search.py`; `check_v11_inductor_2520.py`; `check_v11_inductor_2520_keepout.py`; `preview_v11_inductor_2520_search.py`. Kaynak hash'leri raporlardadır. Arama süresine bağlı sonuçlar bit düzeyinde aynı olmak zorunda değildir.

Sonraki yerleşim çalışması bu adayın daha yüksek akım payını koruyarak devam edebilir. Giriş gerilimi/arıza davranışı, etkin endüktans, güç yolları ve sıcaklık çözülmeden bu seçim üretim BOM'u kabul edilmemeli. Aynı aramayı değişiklik yapmadan tekrarlamak yerine büyük kalan U101/J601, U2/U704 ve şarj/işlemci kesişimlerinin grup geometrileri ele alınmalı.
