# Motor lehim bağlantıları sol ve sağ kenarda

Sonraki [pasifleri birlikte yerleştirme çalışması](../passive-pool/README.md) aynı boyut ve motor bölgesi kurallarıyla 238/16 sonucunu verdi. Aşağıdaki 217/37 yerleşim, karşılaştırma kaydı olarak korunur.

**Güncel inceleme: 217 gerçek footprint içeride, 37 dışarıda.** Sol motor M501'in lehim pedleri sol PCB koluna, sağ motor M502'ninkiler sağ kenara taşındı. Motor gövdeleri kordon köklerinde kalır. 47 × 41 × 9,85 mm gövde hedefi korunur.

- [KiCad projesi](joint-placement/joint-xy-review.kicad_pro), [PCB](joint-placement/joint-xy-review.kicad_pcb), [tüm yerleşim](joint-placement/preview.png).
- [Önce/sonra bağlantı görünüşü](egress.png), [gerçek pad okuma raporu](egress-check.json), [yerleşim bölgeleri](constraints.json).
- [Net, pad, alan kontrolü](joint-placement/readback-check.json), [beş yükseklik ve servis deliği kontrolü](before-after.json).

Önceki 223/31 araştırmasında her iki kablo bağlantısı da kartın sağ tarafındaydı. Yeni konum kısıtı sol motor kablosunun bütün kartı dolaşmasını azaltmayı hedefler. İki pad merkezinin ortasından ilgili kasa çıkışına kuş uçuşu uzaklık solda 42,1 → 14,4 mm, sağda 11,7 → 4,2 mm oldu. Bu değerler gerçek kablo boyu değildir; aradaki engeller hesaba katılarak bir güzergâh henüz çizilmedi.

Alt yüzdeki iki bağlantı dikey pad sütunlarıdır. Mevcut 1,5 × 2 mm lehim alanları, 2,5 mm merkez aralığı, pasta bulunmaması ve dört pin/net eşleşmesi korunur. Sol/sağ motor dönüş hatları birbirine karıştırılmaz. Seçilen bölgeler bizim yerleşim kısıtımızdır; üretici montaj onayı değildir.

160 denemede 116 numaralı sonuç seçildi. 925 padin köşeleri kart sınırına göre kontrol edildi. Bütün entegre, düğme ve arayüz rezervleri içeride tutulur; dışarıdaki 37 footprint'in 34'ü pasifler, üçü ise hâlâ yalnız aday kutuyla temsil edilen J2/J701/U604'tür. Hiçbir devre parçası silinmedi. Önceki incelemeye göre altı ek pasif dışarıda kaldı; yeni kablo bağlantısı kısıtının bu aramadaki alan maliyeti saklanmadı. Bu, en iyi mümkün yerleşim veya fiziksel imkânsızlık kanıtı değildir.

Beş üst yüz yüksekliği kuralı, üç RF rezervi ve servis bağlantısının üç karşı yüz delik rezervi korunur. Ana elektrik PCB'si ve firmware değişmedi. Bu KiCad kopyası yolsuz yerleşim araştırmasıdır; üretim kartı değildir.

Tam kablo yolu, yalıtımlı dış çap, büküm yarıçapı, lehim yüksekliği, çekme tutucusu ve kasa/kordon tespiti açık kalır. Özellikle sol kablonun pilin yanından ve PCB koluna girişinden geçişi ayrıca ayrılmalıdır. [Kasadaki açıklıklar](../../../../mechanical/v11/motor-leads/README.md) bu işlerin tamamlandığı anlamına gelmez. Gerçek ağırlık, pil ömrü veya fiziksel numune testi yoktur.

```bash
source scripts/env.sh
python3 scripts/hardware/pack_v11_joint.py --motor-egress --trials 160
python3 scripts/hardware/check_v11_joint.py --motor-egress
python3 scripts/hardware/check_v11_assembly_clearance.py --motor-egress
python3 scripts/hardware/check_v11_motor_egress.py
python3 scripts/hardware/preview_v11_joint.py --motor-egress
```

Arama bütün zorunlu entegre/düğme/bağlantıları yerleştiremezse artık mevcut geçerli inceleme dosyalarını değiştirmeden hata verir. Bir denemelik başarısız aramayla bu davranış kontrol edildi.
