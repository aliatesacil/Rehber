# 0,6 mm ana PCB ve kamera alanı — 30 Ekim 2026

Batarya, servo ve kapalı kamera ana gövdede; 47 × 41 × 9,85 mm ve kordon/toka dahil 60 g hedefleri korunur. Bu çalışma mevcut üretim uyumsuzluğuna karşı daha kalın PCB'yi ve kamera altındaki kart malzemesini denetler. İncelenmiş KiCad dosyaları değiştirilmedi.

![Kontrol çizimi](preview/outline-screen.png)

## Yerel işlemci/kapasitör kontrolü

Gerçek v48 yerleşimindeki 17 parçanın XY pozları, üretici azami gövde ölçüleri ve önceki proje montaj payları korundu. Nominal kart kalınlığı 0,6 mm alındı. Önceki paylara ek toplam ±0,10 mm kalınlık belirsizliği karşı yüze; orta düzlem sabitken yüzlere ±0,05 mm dağıtıldı. Bunlar ihtiyatlı tarama varsayımlarıdır; ölçülmüş üretim yeteneği değildir. Kaynak katmanların yalnız çekirdeği değiştirilse çekirdek 0,354 mm olur; bu sipariş edilebilir/onaylı stack değildir.

| Sabit düzlem | Nominal B/F yüksekliği (mm) | 17 parçanın sabit CAD sorguları | Kamera için yerel ≥0,2 mm pay |
|---|---|---|---|
| Üst yüz | 1,8 / 2,4 | Kasa ile 0,645478 mm³ rezerv örtüşmesi | Geçti |
| Orta düzlem | 1,9 / 2,5 | Dört sorgu boş | Geçti |
| Alt yüz | 2,0 / 2,6 | Dört sorgu boş | Geçti |

17 × 68 × 45 × 3 = 156.060 sürekli kamera aralığı/parça kontrolü yapıldı. Endpoint dikdörtgenlerinin dışbükey zarfı, köşe yayı sapması ve 1 nm ile genişletildi; poligon tamponu dıştan çevreleyecek şekilde ölçeklendi. Sonuçlar [screen-check.json](screen-check.json). Bu yerel sonuç tam kart sığması değildir.

## Ana kart malzemesi yerel kontrolü değiştirdi

KiCad'deki gerçek Edge.Cuts poligonu çıkarıldı. Kaynak 68 hareket rezervinin analitik köşe ekstremumlarından bulunan 9,940573° pozunda CAD kesişimi denendi. Eski 0,4 mm ana kart malzemesi de 15,590249 mm³ örtüşüyor; sorun yalnız yeni kalınlıktan doğmuyor. 0,6 mm üç konumun da bu pozda rezerv kesişimi var. Bu değerler modellenmiş rezervlerin kesişimidir; gerçek donanım çarpışması ölçümü değildir. Kaynak bazı parça yükseklikleri ve kutuları üretici/montaj açısından hâlâ onaysızdır.

Kamera yasak bölgesini ana kart malzemesinden basitçe çıkarmak, üst ve alt bölge arasında yalnız 0,048 mm boyun bırakıyor. 0,15 mm proje kenar payı uygulanınca kullanılabilir alan iki parçaya ayrılıyor. Bu nedenle basit kesim benimsenmedi. [material-check.json](material-check.json) hem eski kartı hem üç yeni yüksekliği içerir.

## Bağlantı köprüsü hipotezi de reddedildi

Batarya X=20,9 mm'de biter. X=21,2…22,8 mm arasında 1,6 mm PCB köprüsü oluşturuldu; kamera altındaki malzeme çıkarıldı ve alt sol bölge korundu. 0,2 mm kenar iç payıyla bile poligon tek parça kalıyor. Ancak:

- Kasa/menteşe desteğiyle CAD örtüşmesi **3,987055 mm³**.
- Sürekli kamera rezervi karşısında hesaplanan en küçük garantili pay **0,123619 mm**; 0,2 mm proje hedefini sağlamıyor.
- Batarya/servo/sağlık, kavrama/Hall ve birleşik kart/tutucu sorguları boş çıktı.

Hipotez KiCad'e uygulanmadı. Kasa desteği kesilmedi ve parçalar sonuçları geçirmek için küçültülmedi. Bütün footprintlerin ve bakırın yeni poligona sığması kontrol edilmiş değildir. [bridge-check.json](bridge-check.json).

Sonraki tasarım adımı: üst ana kart ile alt bölgeyi ayrı kartlar ve sabit esnek bağlantı olarak değerlendirmek; gerçek konektör/bağlantı uçları, montaj sırası, kasa desteği, kamera süpürmesi ve bütün parça/bakır sözleşmelerini birlikte kontrol etmek. Alternatif olarak uyumlu ince HDI stack araştırması sürdürülebilir. Bu çalışma bütün mimarilerin imkânsız olduğunu göstermiyor.

Tekrar çalıştırma (yerel CAD araçları ve Python ortamıyla):

```sh
/tmp/rehber-python scripts/hardware/screen_thicker_main_core_v51.py
/tmp/rehber-python scripts/hardware/check_thicker_main_material_v51.py
/tmp/rehber-python scripts/hardware/screen_main_bridge_outline_v51.py
/tmp/rehber-python scripts/hardware/render_thicker_main_screen_v51.py
```

Fiziksel numune, üretim stack'i, toplam ağırlık/denge, sıkışma kuvveti, kavrama ömrü, pil süresi, kalp atışı/SpO₂ ve tam ürün işlevleri doğrulanmadı. Goal tamamlanmadı.
