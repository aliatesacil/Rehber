# Menteşe/taban bağlantısı ve üstten montaj incelemesi

[Yeni mekanik kaynak ve açıklama](../../../../mechanical/v13-servo-hinge/README.md). Önceki pozitif hacimli iki ayrı sabit CAD parçası, tabana bağlı tek kasa/yatak katısına düzeltildi. Pim/kamera taşıyıcısı için açık üst yatak ve iki ayrı tutucu eklendi; sabit üst kapak sabitlendiğinde nominal olarak tutucular içeride kalır. Montaj elektronik/kablo/kavrama/körük hariç denetlendi.

`assembly-check.json` nihai kapsamdır. 0–45° rijit hareket zarfı korunur; 0,30 mm sağ eksenel ve 0,50 mm sol sektör/yatak nominal aralığı vardır. Açık çatılı kasaya önceden pime geçirilmiş kamera taşıyıcısının düşey montajı için analitik yarım daire/kanal/zarf denetimi ve yedi boş hacim kesişimi vardır. Tolerans, sürtünme, retansiyon kuvveti veya fiziksel montaj/çevrim kanıtı değildir.

Ek nominal polimer+pim kütlesi yaklaşık **0,051350 g**. EOS katalog yoğunluğu ve doğrulanmamış çelik yoğunluk payı kullanıldı; bütçe **56,1 g**, ölçülmüş ağırlık değildir. FPC bükümü için üreticinin 30:1 örneği gerekli geometri taramasına girdi; evrensel minimum/ömrü garanti eden sayı değildir. Gerçek FPC seçilmedi.

Güncel native KiCad **310 parça / önceki ERC 0 / DRC 307 / 783 tamamlanmamış grafik kenarı** olarak değişmeden kalır. Yeni sol destek kart açıklığı native karta uygulanmadı. Eski BAT/servo çakışması, sabit PCB alan eksikliği ve batarya konumu tercihi açık. Yeni mekanik kaynak, firmware veya radyo/anten/batarya tam sığma kanıtı değildir. Kordonun önceki 24 mm / 55–145 mm ölçüleri ve servo tamamen gövdede tercihi korunur.

`validation.json` bütün eski dondurulmuş kaynakların SHA korunmasını; `package-check.json` paket byte eşitliğini kaydeder. [Korunan çalışan-kaynak servo/çekim hedefi](../stm32u575-lid-capture/README.md) 114.588 bayt ARM flash'tır, fiziksel donanımda çalıştırılmadı. Tamamlanmış ürün, sıkışma güvenliği, gerçek kuvvet, dayanıklılık, ölçülmüş kütle/pil süresi iddiası yoktur.
