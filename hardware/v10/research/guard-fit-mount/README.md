# Öne alınan kamera montajı ve koruyucu zar araştırması

Batarya, servo ve kapalı kamera tamamen ana gövdede kalır. Kapalı gövde hedefi 47 × 41 × 9,85 mm; tek asimetrik kordon ve toka dahil hedef en fazla 60 g. Bu çalışma hedefleri doğrulamış bir üretim tasarımı değildir.

[Önce/sonra çizimi](preview/guard-fit-layout.png) · [OpenSCAD montaj incelemesi](../../../../mechanical/v38-guard-fit-mount/assembly_review.scad)

Hareketli kamera kartının native KiCad dosyası değiştirilmedi. Mekanik montaj kart ve kamerayı Y yönünde 0,65 mm öne taşır; kart başlangıcı [23,25; 23,95; 2,85] mm olur. Kamera, v34 referansından ayrıca X yönünde 0,0625 mm kaydırılır. Çevre taşıyıcı tabanı geri getirildi; destek merkezleri [31,8;28,8], [31,8;38,2], [44;36,8] mm. Gerçek kart kenarı, ön yüz pad sınırları ve courtyard alanlarıyla destek kontrolü yapıldı. Geometrik merkez kontrolü kütle merkezi kanıtı değildir.

Taşıyıcıda ayrı polimer, 0,20 mm metal, 0,05 mm yalıtkan, bağ filmleri ve üç destek vardır. Malzeme cinsi, yapışma kuvveti ve yorulma seçilmedi. Yerel nominal 0,1875 mm yan duvar ile mikrokoaks portundaki yaklaşık 0,1603 mm radyal pay üretim/tolerans onayı değildir; minimum duvar kalınlığı olarak yorumlanamaz.

Eski zar yüzeyi çıkarılmadı; birleşim boyunca R0,055 mm ve iki alt arka köşeye R0,08 mm yerel malzeme eklendi. Eski zar eksi yeni zar sorguları üç açıda boş. Üç zar pozu kapalı ve tutarlı STL olarak üretildi. Bununla birlikte poz hacimleri yaklaşık 37,35 / 14,39 / 28,89 mm³: bu model malzeme hacmini koruyan gerçek bir körük hareketi değildir. Katlanma, gerinim, parmak sıkışması, su geçirmezlik ve kullanım ömrü doğrulanmadı.

Kontroller: sekiz taşıyıcı parça dışa aktarımı, üç zar pozu ve toplam 53 sorgu. Sorguların 43'ü boş; üçü ana kartla pozitif kesişim; üçü tam taşıyıcı/zar arayüzünde nonmanifold yüzey teması nedeniyle hacim olarak kabul edilmedi; biri bağ alanı vekili, üçü eklenen zar malzemesi hacmi. Kart–zar kontrolü 0°, 11,25°, 22,5°, 33,75° ve 45° örneklerinde boş. Bu örnekleme sürekli hareket veya fiziksel güvenlik kanıtı değildir.

Tam taşıyıcı/zar temasları açık kalır. Önceden tanımlı hareketli bağ bölgesi + 0,02 mm dışındaki beş sorgu ve sabit halka bağ bölgesi dışındaki üç sorgu boş; bu bölgeler dayanım veya güvenlik sertifikası değildir. Destek kaybı tanığı ve menteşe çekirdeği farkı boş çıktı. Donmuş önceki mikrokoaks profilinin 93 poz hesabı değiştirilmeden girdi olarak kullanıldı; gerçek kablo ve ana karta ulaşan bağlantı henüz doğrulanmadı.

**Çözülmemiş ana kart kesişimleri:** gerçek native XY sınırının aday Z=2,00…2,40 mm rezerviyle 0°: 53,321040 mm³; 22,5°: 6,762382 mm³; 45°: 0,061570 mm³. Ana kart kesimi, bileşenlerin tamamının gövdeye yerleşmesi ve bakır yönlendirme tamamlanmadı. Kamera/FPC/soket eşleşmesi ve besleme rayları da onaylı değil. Ana kartın 729, hareketli kartın 182 çizilmemiş bağlantısı sürüyor.

Bu küçük kaynak paketi tam KiCad projesi değildir. Güncel ana proje `wider-modem-power/rehber-v38-wider-modem-power.kicad_pro`, hareketli proje `front-socket-clearance-moving/rehber-clearance-moving-camera.kicad_pro` olarak korunur. Firmware değiştirilmedi. Numune yok; toplam ağırlık, denge, pil süresi, gerçek OCR/yönlendirme, sağlık ölçümleri ve Türkiye eSIM/IMEI/operatör kabulü doğrulanmış değil.

Paket betiği, ZIP içinden altı betiği yeniden çalıştırır; kaynak hashlerini, sayısal sonuçları ve çizimin SVG çıktısını karşılaştırır. Bu tekrar üretilebilirlik kontrolü fiziksel uygunluk onayı değildir. Montaj görüntüleyicisinin üç açıda CSG derlenmesi de katı cisim/üretim kabulü sayılmaz.
