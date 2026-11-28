# Modemin azami ölçüsünün kasa modeline aktarılması

**47 × 41 × 9,85 mm dış kasa korunur.** EG800Q kutusu artık 17,9 × 16,0 × 2,6 mm azami gövdeyi ve ayrıca varsayılan 0,15 mm lehim yüksekliğini içerir. Diğer 58 parça kutusu değiştirilmedi; bu kısmi mekanik model son 226/28 KiCad incelemesinin tamamını temsil etmez.

[Kontrol raporu](check.json) · [Patlatılmış görünüş](../preview/exploded.png) · [Azami gövde STL](../stl/modem_max_body.stl) · [Gövde ve lehim zarfı STL](../stl/modem_envelope.stl)

Azami gövde ölçüsü [Quectel V1.1, basılı sayfa 56](https://quectel.com/content/uploads/2024/04/Quectel_EG800Q_Series_Hardware_Design_V1.1.pdf) çiziminden alınmıştır. Lehim yüksekliği üretici tarafından doğrulanmış montaj ölçüsü değildir. Kaynak PDF özeti [kaynak kaydındadır](../../../hardware/v10/research/raised-board/sources.json).

Modelde modem merkezi x=33,85 / y=10,10 mm; gövdenin altı z=3,35 mm, üstü z=5,95 mm'dir. Lehim dahil zarf PCB üstündeki z=3,20 mm düzleminde başlar. XY konumu son KiCad incelemesiyle eşleşir.

| Modeldeki eksen boyunca ayrım | Boşluk |
|---|---:|
| Kapak altına, Z | 2,90 mm |
| Pil kutusuna, X | 2,70 mm |
| SUP kutusuna, Y | 3,50 mm |
| Kamera kutusuna, Y | 8,40 mm |

Modem zarfı gerçek dışa aktarılmış taban/kapak STL'leriyle kesişmez. Zarf her eksende 0,75 mm büyütüldüğünde de kesişim yoktur; 0,80 mm büyütüldüğünde 0,006408 mm³ kesişim oluşur. Bu kontrol **eksenlere paralel kutu genişletmesidir**; Öklid mesafesi, üretim toleransı veya ısıl pay değildir. İki modem STL'sinin sınırları/hacimleri ayrıca denetlendi. Genel mekanik rapordaki 11 STL kapalıdır.

Azami modem yüksekliğiyle [LTE üstündeki pil paketi sınırı](../../../hardware/v10/research/battery-stack/README.md) 2,85 yerine 2,50 mm olur. [Bağlı boşluk hesabı](../acoustic-study/README.md) da yenilendi. Bu sonuçlar eski kaba modelin diğer konumlarına bağlıdır; tüm BOM yükseklikleri, antenler, kablolar, tutucular ve tolerans zinciri henüz birleştirilmedi. Gerçek ağırlık, batarya süresi ve tam cihaz sığması doğrulanmadı.

Yeniden kontrol için proje kökünde OpenSCAD ve trimesh bulunan ortamda `python3 scripts/mechanical/check_v11_modem_envelope.py` çalıştırılır. Geometri önce `scripts/mechanical/build_v11_mechanical.py` ve `scripts/mechanical/render_v11.sh` ile üretilir.
