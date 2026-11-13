# Birleşik eSIM / besleme kartı yerleşim adayı

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi **47 × 41 × 9,85 mm**, kordon ve toka dahil kütle sınırı **60 g**. Bu aday bu koşulları değiştirmez; bütün ürünün bunları sağladığı henüz doğrulanmadı.

[KiCad projesi](card/rehber-merged-sim-power-placement.kicad_pro) ve [yerleşim çizimi](preview/merged-placement-review.png).

Mevcut dik eSIM kartındaki yedi bileşen ile besleme prototipindeki sekiz bileşen 16 × 6 × 0,4 mm adayda birleştirildi. 15 bileşen ve iki portun değerleri, alanları, footprint kimlikleri ve 62 pad'in kimlik/pin/ağ sözleşmeleri korundu. Bileşenler F, her iki port B yüzündedir. Sabit eski F-SIM portunu koruyan sonlu 5 µm ızgara aramasında çözüm bulunamadı; bu bütün yerleşimlerin imkânsız olduğu anlamına gelmez.

`unrouted.kicad_pcb`, mekanik kontrolün kullandığı dört katmanlı, bakırsız referanstır. [Bağımsız yerleşim kontrolü](placement-native-check.json): ERC 0, yerleşim DRC 0; **48 açık bağlantı grubu**. Yolsuz kartın DRC 0 sonucu elektriksel tamamlanma değildir. Altı katmanlı 0,4 mm yönlendirme denemeleri araştırmadır; üretici katman yapısı, lazer/gömülü via, dolgu/kapama ve akım kapasitesi onaylanmadı. `attempt-last-partial.kicad_pcb` kabul edilmiş kart değildir; `check_merged_sim_power_native.py` tamamlanmış bakır adayı için ayrı kabul kapısıdır.

[Mekanik raporda](mechanical-check.json) kasa, servo/batarya/sağlık rezervi, kavrama/Hall hareket zarfı, ana karttaki komşu parça rezervleri ve mevcut tutucu için beş nominal kesişim sorgusu boş çıktı. Kullanılan bileşen yüksekliği ekranları üretici toleransları ve lehimle doğrulanmış montaj modeli değildir. Yalnız U3 için mevcut parçanın 0,8 mm üst gövde yüksekliğine varsayımsal 0,05 mm lehim eklendi; diğer kaynak yükseklikleri azaltılmadı. Hareketli rijit kamera zarfına sürekli 0–45° Y ayrımı ve CAD koruyucu sınırı kontrol edildi; beş bobin pozu sonlu örneklerdir. Malzemenin gerçek katlanması, tutma kuvveti ve ömrü ölçülmedi.

Yeni SIM temas yüzeyi eskiye göre X −0,4 mm, Z +2,6 mm kaydı; global Y pin sırası korunur. **Eski F-yüz SIM flexi uymaz; yeni SIM ve besleme flexleri tasarlanmadı.** Ana karttaki sekiz güç parçası henüz bu karta taşınmadı; prototip mevcut sistemin referans sayısına eklenmez. Varsayılan ana inceleme v41 olarak kalır. Ana PCB/kamera hareket çakışması, ana kart yolları ve tam elektronik yerleşimi açık.

Hücre toleransı/şişme payı, montaj/yalıtım, bütün gövde sığması, kütle/dengesi, pil süresi, mekanik güvenlik/dayanıklılık, gerçek sağlık ölçümü, OCR ve Türkiye operatör/IMEI kabulü bu yerel CAD kontrolleriyle doğrulanmaz. Fiziksel numune test edilmedi.
