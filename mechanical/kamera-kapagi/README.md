# 1. prototip için takılıp çıkarılan kamera kapağı

22 Aralık 2026 · **Çizildi ve dilimlendi; basılmadı, kasaya takılıp denenmedi.** İsteğe bağlıdır, Deney A–E için gerekmez.

![Kapak takılı, kapak kaldırılmış ve baskı yönü](preview/kapak.png)

**Neden:** 1. prototipte ([v82](../v82-poc-dilimlenmis/README.md)) kamerayı örten bir parça yok; tambur kamerayı kapatmaz. Bu kapak takılıyken mercek yalnız kapağın içini görür. Kasada hiçbir şey değişmez, daha önce basılmış kasaya da takılır.

## Basma ve takma

| Dosya | Malzeme | Doluluk | Kütle | Süre |
|---|---|---|---|---|
| [stl/kamera-kapagi.stl](stl/kamera-kapagi.stl) | PETG, [REHBER-PETG-0.4mm.ini](../v82-poc-dilimlenmis/REHBER-PETG-0.4mm.ini), desteksiz, dosyadaki yönde | %40 | 1,29 g | 15m 59s |

Kütle ve süre dilimleyicinin hesabıdır. **Koyu renk filament kullanın;** açık renk ışık geçirebilir.

1. Kapağı tamburun üstünden, ön yüzü kasanın ön yüzüyle aynı hizada, aşağı bastırın. İki yandaki dil kasanın çentiğine yaylanarak oturur.
2. Çıkarmak için arka çıkıntıyı tırnakla kaldırın.
3. Arkadaki Ø1,6 mm deliğe ince bir ip geçirip kayış kulağına bağlayın; kapak kaybolmaz.

**Elle tanıma:** üstünde tek kalın çubuk var. READ'de bir nokta, STOP'ta iki çizgi olduğu için karışmaz.

Sıkı gelirse dillerin yan tümseklerini hafifçe zımparalayın. Gevşek gelirse [kamera_kapagi.scad](kamera_kapagi.scad) içindeki `SIKMA` değerini 0,2'den 0,3'e çıkarıp yeniden üretin.

## Denetim ([check.json](check.json))

- Kapak; kasaya (kapalı ve açık üst kapakla), tambura, şerit kabloya, tuşlara, servoya, karta ve vidalara değmiyor. Tambur −45° ile +45° arasında ve boşluklarının uçlarında denendi. Aynı denetim, 2 mm aşağı indirilmiş kapakta çarpışmayı yakalıyor.
- Yalnız iki dilin tümseği çentiğin yan yüzlerine 0,2 mm biniyor; kapağı tutan budur.
- Mercekten 40° yarım açılı koniye çizilen doğruların hepsi −45°, 0° ve +45°'de kapağa çarpıyor. Modülün gerçek görüş açısı ölçülmedi; yazılım 54° × 41° varsayıyor.
- Dilimleyici uyarı vermedi.

## Sınırlar

- **Yazılım kapağı bilmez.** Kapak takılıyken okuma istenirse bileklik büyük olasılıkla "Ortam çok karanlık. Işığı açın" der. Okumadan önce kapağı çıkarın.
- Tutma kuvveti ve dillerin kaç kez takılıp çıkarılmaya dayandığı bilinmiyor.
- **Basılıp denenmeden rapora, postere ya da jüri cevabına "kapak var" diye yazılmaz.** Final gövdede ([v84](../v84-hissedilmez/README.md)) kapak sürgülüdür ve kapalı olduğunu Hall algılayıcı bildirir; bu parça onun yerini tutmaz.

Üretici: [kamera_kapagi.py](../../scripts/mechanical/kamera_kapagi.py), test: [kamera_kapagi_test.py](../../tests/placement/kamera_kapagi_test.py).
